import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { manifestErrors, mediaErrors, editorialErrors, inspectBundle } from './quality.mjs';

const script = 'An original explanation of why the sky appears blue during daytime, with a specific comparison of how molecules scatter wavelengths.';
const asset = (role) => ({ path: role + '.dat', role, rights: 'owned', evidence: 'fixture only', sha256: '0'.repeat(64) });
const manifest = () => ({ version: 1, format: 'short', title: 'Why the sky appears blue',
  description: 'Original explanation.', language: 'en', producer: 'producer-1', script,
  originalContribution: 'An illustrated explanation of wavelength-dependent scattering.',
  media: 'video.mp4', syntheticDisclosure: false, madeForKids: false,
  claims: [{ claim: 'Short wavelengths are scattered more strongly.', evidence: 'Physics reference checked by editor.' }],
  assets: ['visual', 'narration', 'captions'].map(asset) });
const probe = () => ({ streams: [
  { codec_type: 'video', width: 1080, height: 1920, codec_name: 'h264', pix_fmt: 'yuv420p', avg_frame_rate: '30/1' },
  { codec_type: 'audio', codec_name: 'aac', duration: '32.0' },
], format: { format_name: 'mov,mp4', duration: '32.0' } });
const review = () => ({
  kind: 'human', reviewer: 'editor-2', fingerprint: 'digest-1', verdict: 'approve', notes: 'Watched full video.',
  scores: Object.fromEntries(['originality', 'factualAccuracy', 'narrative', 'visuals', 'audio', 'captions', 'metadata', 'rights'].map(d => [d, 4])),
  acknowledgedWarnings: [],
});

test('accepts a structurally valid original-content manifest', () => assert.deepEqual(manifestErrors(manifest()), []));
test('fails closed on missing source evidence and a reused asset without rights', () => {
  const m = manifest(); m.claims = []; m.assets[0].rights = 'downloaded';
  assert.equal(manifestErrors(m).length, 2);
});
test('requires caption, narration, disclosure decision and long-video thumbnail', () => {
  const m = manifest(); m.format = 'long'; m.assets = [m.assets[0]]; delete m.syntheticDisclosure;
  assert.equal(manifestErrors(m).length, 4);
});
test('checks correct format, duration, codec and audio synchronisation', () => {
  assert.deepEqual(mediaErrors(manifest(), probe()), []);
  const p = probe(); p.streams[0].height = 1080; p.streams[1].duration = '5.0'; p.streams[1].codec_name = 'opus';
  assert.equal(mediaErrors(manifest(), p).length, 3);
});
test('rejects video without narration stream', () => {
  const p = probe(); p.streams.pop();
  assert.match(mediaErrors(manifest(), p)[0], /audio stream/);
});
test('rejects a stale review, same reviewer, bad score and unreviewed warning', () => {
  assert.deepEqual(editorialErrors(review(), 'digest-1', 'producer-1'), []);
  assert.match(editorialErrors(review(), 'different', 'producer-1')[0], /stale/);
  const r = review(); r.reviewer = 'producer-1'; r.scores.visuals = 2;
  assert.equal(editorialErrors(r, 'digest-1', 'producer-1', ['black section']).length, 3);
});
test('integrated preflight fails closed on tampering or invalid media', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'yt-pilot-'));
  try {
    const m = manifest();
    for (const a of m.assets) {
      const fixture = Buffer.from('asset fixture: ' + a.role);
      await writeFile(join(dir, a.path), fixture);
      a.sha256 = createHash('sha256').update(fixture).digest('hex');
    }
    await writeFile(join(dir, 'manifest.json'), JSON.stringify(m));
    await writeFile(join(dir, m.media), 'not an MP4');
    const invalid = await inspectBundle(dir, review());
    assert.equal(invalid.readyForPublicUpload, false);
    assert.equal(invalid.readyForPrivateUpload, false);
    assert.ok(invalid.technicalErrors.length);
    await writeFile(join(dir, m.assets[0].path), 'changed');
    const tampered = await inspectBundle(dir);
    assert.ok(tampered.technicalErrors.some(e => e.includes('hash differs')));
  } finally { await rm(dir, { recursive: true, force: true }); }
});
test('real FFmpeg visual fixture cannot pass as a narrated video', async (t) => {
  if (spawnSync('ffmpeg', ['-version']).status !== 0 || spawnSync('ffprobe', ['-version']).status !== 0) {
    t.skip('FFmpeg not installed'); return;
  }
  const dir = await mkdtemp(join(tmpdir(), 'yt-visual-'));
  try {
    const m = manifest();
    for (const a of m.assets) {
      const bytes = Buffer.from('fixture only: ' + a.role);
      await writeFile(join(dir, a.path), bytes);
      a.sha256 = createHash('sha256').update(bytes).digest('hex');
    }
    await writeFile(join(dir, 'manifest.json'), JSON.stringify(m));
    const rendered = spawnSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=black:s=320x240:r=24',
      '-t', '1', '-an', '-c:v', 'libx264', join(dir, m.media)], { timeout: 10000 });
    assert.equal(rendered.status, 0, String(rendered.stderr));
    const result = await inspectBundle(dir);
    assert.match(result.technicalErrors.join(' '), /audio stream/);
    assert.equal(result.readyForPrivateUpload, false);
    assert.equal(result.readyForPublicUpload, false);
  } finally { await rm(dir, { recursive: true, force: true }); }
});
test('rejects traversal outside the bundle', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'yt-path-'));
  try {
    const m = manifest(); m.assets[0].path = '../outside';
    await writeFile(join(dir, 'manifest.json'), JSON.stringify(m));
    const result = await inspectBundle(dir);
    assert.match(result.technicalErrors.join(' '), /unsafe bundle path/);
  } finally { await rm(dir, { recursive: true, force: true }); }
});
