import math
import unittest
from PIL import Image,ImageDraw
import motion_design as m
import render_track_race as r

class NativeMotionTests(unittest.TestCase):
    def test_smooth_easing_bounded(self):
        self.assertEqual([m.ease(-1),m.ease(0),m.ease(.5),m.ease(1),m.ease(2)],[0,0,.5,1,1])

    def test_race_physics(self):
        self.assertEqual(r.A[0],r.B[0])
        self.assertEqual(r.A[-1],r.B[-1])
        self.assertLess(r.finish(r.B),r.finish(r.A))
        for path in (r.A,r.B):
            self.assertEqual(r.position(path,0),path[0])
            self.assertEqual(r.position(path,99),path[-1])
            for start,dt,_,end,*_ in r.segments(path):
                x,y=r.position(path,start+dt)
                self.assertAlmostEqual(x,end[0],places=7)
                self.assertAlmostEqual(y,end[1],places=7)
            positions=[r.position(path,r.finish(path)*i/100) for i in range(101)]
            self.assertTrue(all(x<=xx and y<=yy for (x,y),(xx,yy) in zip(positions,positions[1:])))
    
    def test_visual_frames(self):
        for t in (0,2.4,6.1,7.0,9.0,12.9):
            self.assertEqual(r.frame(t).size,(1080,1920))
        self.assertNotEqual(r.frame(2.4).tobytes(),r.frame(3.1).tobytes())
        self.assertNotEqual(r.frame(7).tobytes(),r.frame(9).tobytes())

    def test_readability_guard(self):
        d=ImageDraw.Draw(Image.new('RGB',(1080,1920)))
        self.assertGreaterEqual(m.text(d,"READY?",(110,150),60,max_width=300),24)
        with self.assertRaises(ValueError): m.text(d,"X"*400,(110,150),60,max_width=200)
