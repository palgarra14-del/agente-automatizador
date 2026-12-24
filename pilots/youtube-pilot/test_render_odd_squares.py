"""Small deterministic tests: no render loop or external audio/model calls."""
import unittest
from PIL import ImageColor
import render_odd_squares as r

class GeometryTests(unittest.TestCase):
    def test_completed_layers_form_exact_squares(self):
        for t,n in [(2,1),(8,2),(12,3),(18,4),(31,5)]:
            image=r.frame(t)
            self.assertEqual(image.size,(1080,1920))
            count=0
            for row in range(5):
                for col in range(5):
                    p=image.getpixel((158+col*140+64,492+row*140+64))
                    active=p in [ImageColor.getrgb(c) for c in r.COLORS]
                    self.assertEqual(active,row<n and col<n)
                    count+=active
            self.assertEqual(count,n*n)
    def test_timing_nonoverlapping(self):
        for i,(start,end,caption) in enumerate(r.CUES):
            self.assertTrue(0<=start<end<=r.DURATION)
            self.assertTrue(caption.strip())
            if i:
                self.assertGreaterEqual(start,r.CUES[i-1][1])
    def test_next_layer_count(self):
        self.assertEqual([n*n-(n-1)*(n-1) for _,n,_,_ in r.STAGES],[1,3,5,7,9])
    def test_timecode(self):
        self.assertEqual(r.timecode(31.32),"00:00:31,320")
if __name__=="__main__":
    unittest.main()
