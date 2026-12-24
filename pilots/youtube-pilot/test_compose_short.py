"""Contract checks for the reusable, clip-first assembler."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import compose_short as c


def plan():
    return dict(version=1, title="Example", description="Original test only",
                language="en", producer="test", script=" ".join(["word"]*25),
                originalContribution="Test explanation", syntheticDisclosure=True, madeForKids=False,
                claims=[dict(claim="Fixture",evidence="Test")],
                assets=[dict(path="clip.mp4",role="visual",rights="owned",evidence="Local test"),
                        dict(path="voice.wav",role="narration",rights="generated",evidence="Local test")],
                narration="voice.wav", scenes=[dict(path="clip.mp4",start=0,duration=25,purpose="Test motion",
                                                   focus=[.2,.7])],
                captions=[dict(start=0,end=2,text="Test caption")])

class ClipAssemblerTests(unittest.TestCase):
    def test_plan_and_crop(self):
        ledger, frames = c.validate(plan())
        self.assertEqual(frames,750)
        self.assertEqual(set(ledger),{"clip.mp4","voice.wav"})
        self.assertIn("(iw-ow)*0.2000:(ih-oh)*0.7000",c.crop_filter([.2,.7]))
        self.assertIn("crop=1080:1920",c.crop_filter([.2,.7]))

    def test_fail_closed_missing_rights_or_unused_asset(self):
        for bad in ("rights","evidence"):
            p=plan(); del p["assets"][0][bad]
            with self.assertRaises(ValueError): c.validate(p)
        p=plan(); p["assets"].append(dict(path="extra.mp3",role="music",rights="licensed",evidence="Test"))
        with self.assertRaises(ValueError): c.validate(p)

    def test_reject_bad_scene_timing_or_focus(self):
        for field,value in (("duration",19),("start",-1),("focus",[1.3,0])):
            p=plan(); p["scenes"][0][field]=value
            with self.assertRaises(ValueError): c.validate(p)

    def test_caption_and_audio_layers(self):
        p=plan(); p["captions"].append(dict(start=1,end=3,text="Overlap"))
        with self.assertRaises(ValueError): c.validate(p)
        p=plan(); p["captions"][0]["text"]="x"*29
        with self.assertRaises(ValueError): c.validate(p)
        p=plan(); p["audioLayers"]=[dict(path="unlicensed.mp3",start=0,gainDb=-15)]
        with self.assertRaises(ValueError): c.validate(p)
        p=plan(); p["assets"].append(dict(path="effect.wav",role="effect",rights="generated",evidence="Test"))
        p["audioLayers"]=[dict(path="effect.wav",start=1,gainDb=1)]
        with self.assertRaises(ValueError): c.validate(p)
        p["audioLayers"][0]["gainDb"]=-15
        c.validate(p)

    def test_containment(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            file=root/"clip.mp4"; file.write_bytes(b"fixture")
            self.assertEqual(c.contained(root,"clip.mp4"),file)
            for path in ("/etc/passwd","../anything","clip.mp4\n"):
                with self.assertRaises(ValueError): c.contained(root,path)

    def test_motion_gate_precedes_render(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for filename in ("clip.mp4","voice.wav"): (root/filename).write_bytes(b"fixture")
            def probe(path):
                return dict(format={"duration":"25"}, streams=[
                    dict(codec_type="video",width=720,height=720) if path.suffix==".mp4"
                    else dict(codec_type="audio")])
            with patch.object(c,"ffprobe",side_effect=probe), patch.object(c,"visual_motion",return_value=0):
                with self.assertRaisesRegex(ValueError,"low-motion"): c.inspect_inputs(plan(),root)
                p=plan(); p["scenes"][0]["staticReason"]="Deliberate still"
                with self.assertRaisesRegex(ValueError,"70%"): c.inspect_inputs(p,root)
                output=root/"output"
                with self.assertRaises(ValueError): c.compose(p,root,output)
                self.assertFalse(output.exists())
            with patch.object(c,"ffprobe",side_effect=probe), patch.object(c,"visual_motion",return_value=3):
                _,report=c.inspect_inputs(plan(),root)
                self.assertEqual(report["sampledMovingFraction"],1.0)
                self.assertFalse(report["editorialApproval"])

if __name__ == "__main__":
    unittest.main()
