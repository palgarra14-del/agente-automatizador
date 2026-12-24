"""Small tests of the editorial structure; no ffmpeg rendering."""
import tempfile
from pathlib import Path
import unittest
from PIL import Image
import render_earth_rank as r

class EditorialStructureTests(unittest.TestCase):
    def test_timeline(self):
        r.validate()
        self.assertEqual(round(sum(b-a for a,b,*_ in r.SHOTS),6),29)
        self.assertLessEqual(r.SHOTS[0][1],1.1)
        self.assertLessEqual(max(b-a for a,b,*_ in r.SHOTS),4.0)
    def test_sources_and_cues(self):
        self.assertEqual(len(r.CREDITS),4)
        for _,(credit,source,rights) in r.CREDITS.items():
            self.assertTrue(credit and source.startswith("https://"))
            self.assertIn(rights,("public-domain","licensed"))
        self.assertTrue(any("creativecommons.org/licenses/by/2.0" in s for _,s,_ in r.CREDITS.values()))
    def test_graphics_dimensions(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"overlay.png"
            for shot in (r.SHOTS[0],r.SHOTS[3],r.SHOTS[4],r.SHOTS[-2]):
                r.overlay(shot,path)
                with Image.open(path) as im:
                    self.assertEqual(im.size,(1080,1920))
                    self.assertEqual(im.mode,"RGBA")
    def test_caption_formats(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);r.write_subtitles(p)
            self.assertEqual((p/"captions.ass").read_text().count("Dialogue:"),len(r.CUES))
            self.assertEqual((p/"captions.srt").read_text().count("-->"),len(r.CUES))
            self.assertEqual(r.srt_time(28.35),"00:00:28,350")
if __name__=="__main__":
    unittest.main()
