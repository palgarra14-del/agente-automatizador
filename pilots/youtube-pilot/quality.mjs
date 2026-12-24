/**
 * Isolated, read-only media preflight. It cannot publish, access credentials,
 * call an AI provider, or fetch remote assets. Review is an evidence gate, not
 * a proof of identity or legal clearance.
 */
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readFile, realpath, stat } from 'node:fs/promises';
import { resolve, relative, isAbsolute, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

const positive = (v) => Number.isFinite(v) && v > 0;
const text = (v) => typeof v === 'string' && v.trim().length > 0;
const hash = (v) => typeof v === 'string' && /^[a-f0-9]{64}$/.test(v);
const rights = new Set(['owned', 'generated', 'public-domain', 'licensed']);
const roles = new Set(['visual', 'narration', 'captions', 'music', 'effect', 'thumbnail']);
const dimensions = ['originality', 'factualAccuracy', 'narrative', 'visuals', 'audio', 'captions', 'metadata', 'rights'];
const digest = (v) => createHash('sha256').update(v).digest('hex');
const maxMediaBytes = 500 * 1024 * 1024;

export function manifestErrors(m) {
  const issues = [];
  if (!m || typeof m !== 'object') return ['manifest must be an object'];
  if (m.version !== 1) issues.push('unsupported manifest version');
  if (!['short', 'long'].includes(m.format)) issues.push('format must be short or long');
  if (!text(m.title) || m.title.length > 100) issues.push('invalid title');
  if (!text(m.description) || m.description.length > 5000) issues.push('invalid description');
  if (!text(m.language)) issues.push('language required');
  if (!text(m.producer)) issues.push('producer required');
  if (!text(m.script) || m.script.trim().split(/\s+/).length < 20) issues.push('substantive script required');
  if (!text(m.originalContribution)) issues.push('explain original contribution');
  if (!text(m.media)) issues.push('media path required');
  if (typeof m.syntheticDisclosure !== 'boolean') issues.push('explicit synthetic-content disclosure decision required');
  if (typeof m.madeForKids !== 'boolean') issues.push('explicit audience classification required');
  if (!Array.isArray(m.claims) || !m.claims.length || m.claims.some(c =>
    !text(c?.claim) || !text(c?.evidence))) issues.push('claim/evidence ledger required');
  if (!Array.isArray(m.assets) || !m.assets.length) return [...issues, 'asset ledger required'];
  const paths = new Set();
  for (const [i, a] of m.assets.entries()) {
    if (!a || !text(a.path) || !roles.has(a.role) || !rights.has(a.rights)
        || !text(a.evidence) || !hash(a.sha256)) {
      issues.push('asset ' + i + ': missing valid path, role, rights, evidence or SHA-256');
      continue;
    }
    if (paths.has(a.path) || a.path === m.media) issues.push('duplicate or circular asset path: ' + a.path);
    paths.add(a.path);
  }
  for (const role of ['visual', 'narration', 'captions']) {
    if (!m.assets.some(a => a?.role === role)) issues.push('missing asset role: ' + role);
  }
  if (m.format === 'long' && !m.assets.some(a => a?.role === 'thumbnail')) issues.push('long video requires thumbnail');
  return issues;
}

export function mediaErrors(m, probe) {
  const issues = [];
  const streams = probe?.streams ?? [];
  const v = streams.filter(s => s.codec_type === 'video' && !s.disposition?.attached_pic);
  const a = streams.filter(s => s.codec_type === 'audio');
  if (v.length !== 1 || a.length !== 1) return ['expected exactly one video and one audio stream'];
  const [width, height] = m.format === 'short' ? [1080, 1920] : [1920, 1080];
  if (v[0].width !== width || v[0].height !== height) issues.push('unexpected resolution/aspect ratio');
  if (v[0].codec_name !== 'h264' || v[0].pix_fmt !== 'yuv420p') issues.push('use H.264 / yuv420p');
  if (a[0].codec_name !== 'aac') issues.push('use AAC audio');
  if (!String(probe.format?.format_name ?? '').split(',').includes('mp4')) issues.push('MP4 container required');
  const duration = Number(probe.format?.duration);
  const [min, max] = m.format === 'short' ? [20, 60] : [240, 720];
  if (!positive(duration) || duration < min || duration > max) issues.push('duration outside pilot limits');
  const rate = String(v[0].avg_frame_rate ?? '').split('/').map(Number);
  const fps = rate[0] / rate[1];
  if (!Number.isFinite(fps) || fps < 24 || fps > 60) issues.push('frame rate outside 24–60 fps');
  const audioDuration = Number(a[0].duration);
  if (!positive(audioDuration) || !positive(duration) || Math.abs(audioDuration - duration) > 0.6)
    issues.push('audio/video duration mismatch');
  return issues;
}

export function editorialErrors(review, fingerprint, producer, warnings = []) {
  const issues = [];
  if (!review || review.fingerprint !== fingerprint) return ['missing or stale review of this exact bundle'];
  if (review.kind !== 'human' || !text(review.reviewer) || review.reviewer === producer)
    issues.push('independent human reviewer required for pilot');
  if (review.verdict !== 'approve') issues.push('editorial verdict is not approve');
  for (const d of dimensions) {
    if (!Number.isInteger(review.scores?.[d]) || review.scores[d] < 4 || review.scores[d] > 5)
      issues.push('review score below 4/5: ' + d);
  }
  if (!text(review.notes)) issues.push('review notes required');
  for (const warning of warnings) {
    if (!review.acknowledgedWarnings?.includes(warning)) issues.push('unreviewed technical warning: ' + warning);
  }
  return issues;
}

/** Resolve local regular files without following escapes, and bind their bytes. */
async function localFile(root, name) {
  if (!text(name) || isAbsolute(name) || name.includes('\\') || name.split('/').includes('..'))
    throw new Error('unsafe bundle path: ' + name);
  const actual = await realpath(resolve(root, name));
  const rel = relative(root, actual);
  if (!rel || rel === '..' || rel.startsWith('..' + sep) || isAbsolute(rel))
    throw new Error('bundle path escapes root: ' + name);
  const info = await stat(actual);
  if (!info.isFile() || info.size === 0 || info.size > maxMediaBytes) throw new Error('invalid file: ' + name);
  return actual;
}

async function fileDigest(path) {
  const h = createHash('sha256');
  for await (const chunk of createReadStream(path)) h.update(chunk);
  return h.digest('hex');
}

function command(bin, args, timeout = 120000) {
  const result = spawnSync(bin, args, { encoding: 'utf8', timeout, maxBuffer: 8 * 1024 * 1024 });
  if (result.error || result.status !== 0) throw new Error(bin + ' failed: ' + (result.error?.message ?? result.status));
  return result;
}

export async function inspectBundle(bundle, review = null) {
  const report = { phase: 'preflight', technicalErrors: [], warnings: [], editorialErrors: [],
    fingerprint: null, readyForPrivateUpload: false, readyForPublicUpload: false };
  try {
    const root = await realpath(bundle);
    const manifestFile = await localFile(root, 'manifest.json');
    if ((await stat(manifestFile)).size > 128 * 1024) throw new Error('manifest too large');
    const raw = await readFile(manifestFile);
    const m = JSON.parse(raw.toString('utf8'));
    report.technicalErrors.push(...manifestErrors(m));
    if (report.technicalErrors.length) return report;
    const assetDigests = [];
    const assetFiles = [];
    let totalBytes = 0;
    for (const a of m.assets) {
      const file = await localFile(root, a.path);
      totalBytes += (await stat(file)).size;
      if (totalBytes > maxMediaBytes) throw new Error('asset bundle too large');
      const actual = await fileDigest(file);
      if (actual !== a.sha256) report.technicalErrors.push('asset hash differs: ' + a.path);
      assetDigests.push(actual);
      assetFiles.push(file);
    }
    const media = await localFile(root, m.media);
    const videoDigest = await fileDigest(media);
    report.fingerprint = digest(JSON.stringify([digest(raw), videoDigest, ...assetDigests]));
    const probe = JSON.parse(command('ffprobe', ['-v', 'error', '-protocol_whitelist', 'file,pipe', '-show_streams', '-show_format', '-of', 'json', media]).stdout);
    report.technicalErrors.push(...mediaErrors(m, probe));
    if (report.technicalErrors.length) return report;
    const decode = command('ffmpeg', ['-nostdin', '-hide_banner', '-xerror', '-v', 'info', '-threads', '1', '-filter_threads', '1', '-protocol_whitelist', 'file,pipe',
      '-i', media, '-map', '0:v:0', '-map', '0:a:0', '-vf', 'blackdetect=d=1:pix_th=0.1',
      '-af', 'silencedetect=n=-40dB:d=3,volumedetect', '-f', 'null', '-'], 300000);
    const log = decode.stderr;
    if (/black_start:/.test(log)) report.warnings.push('black section of at least one second');
    if (/silence_start:/.test(log)) report.warnings.push('silence of at least three seconds');
    const avg = Number(log.match(/mean_volume:\s*(-?[\d.]+) dB/)?.[1]);
    const peak = Number(log.match(/max_volume:\s*(-?[\d.]+) dB/)?.[1]);
    if (!Number.isFinite(avg) || avg < -30 || avg > -8) report.technicalErrors.push('mean audio level outside pilot range');
    if (!Number.isFinite(peak) || peak >= 0) report.technicalErrors.push('invalid/clipping audio peak');
    if (await fileDigest(media) !== videoDigest) report.technicalErrors.push('media changed during inspection');
    if (digest(await readFile(manifestFile)) !== digest(raw)) report.technicalErrors.push('manifest changed during inspection');
    for (const [i, file] of assetFiles.entries()) {
      if (await fileDigest(file) !== assetDigests[i]) report.technicalErrors.push('asset changed during inspection: ' + m.assets[i].path);
    }
    report.editorialErrors = editorialErrors(review, report.fingerprint, m.producer, report.warnings);
    report.readyForPrivateUpload = !report.technicalErrors.length && !report.editorialErrors.length;
    return report;
  } catch (error) {
    report.technicalErrors.push(error.message);
    return report;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    const review = process.argv[3] ? JSON.parse(await readFile(process.argv[3], 'utf8')) : null;
    const result = await inspectBundle(process.argv[2] ?? '.', review);
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.readyForPrivateUpload ? 0 : 1;
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
