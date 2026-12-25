"""Small tests of the editorial structure; no ffmpeg rendering."""
import tempfile
import re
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
    def test_cinematic_caption_words_and_fit(self):
        f=r.display_font(68)
        for _,_,caption in r.CUES:
            styled=r.cinematic_caption(caption)
            lines=re.sub(r"\{[^}]*\}","",styled).split(r"\N")
            self.assertEqual(" ".join(lines)," ".join(caption.split()))
            self.assertLessEqual(len(lines),2)
            for line in lines: self.assertLessEqual(f.getlength(line)+14,816)
        self.assertIn(r"\c&H78D0FF&",r.cinematic_caption("is about 125 metres deep."))
    def test_cinematic_captions_preserve_srt(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            r.write_subtitles(p)
            original=(p/"captions.srt").read_bytes()
            r.write_subtitles(p,"cinematic")
            self.assertEqual((p/"captions.srt").read_bytes(),original)
            self.assertIn("DejaVu Sans Condensed,68",(p/"captions.ass").read_text())
    def test_cinematic_overlays_all_shots(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"overlay.png"
            for shot in r.SHOTS:
                r.overlay(shot,p,"cinematic")
                with Image.open(p) as im:
                    self.assertEqual(im.size,(1080,1920))
                    self.assertEqual(im.mode,"RGBA")
            with self.assertRaises(ValueError): r.overlay(r.SHOTS[0],p,"unknown")
    def test_timed_reveal_layers(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)
            for shot in r.SHOTS:
                a,b,*_,detail=shot
                if detail not in r.REVEAL_AT: continue
                self.assertGreater(r.REVEAL_AT[detail],a)
                self.assertLess(r.REVEAL_AT[detail]+.16,b)
                self.assertIn(r.REVEAL_AT[detail],[start for start,_,_ in r.CUES])
                r.overlay(shot,p/"base.png","cinematic",p/"reveal.png")
                with Image.open(p/"reveal.png") as im:
                    x0,y0,x1,y1=im.getchannel("A").getbbox()
                    self.assertGreater(y0,1000)
                    self.assertLess(y1,1350)
                    self.assertLess(x1,920)
if __name__=="__main__":
    unittest.main()
