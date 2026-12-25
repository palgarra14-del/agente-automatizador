import math
import unittest
import numpy as np
from granular_heightfield import BedConfig,GranularBed,tool_pose
from math_geometry import tusi_point

class TestBed(unittest.TestCase):
    def test_persistent_deformation_and_volume(self):
        b=GranularBed();initial=b.height.copy()
        for t in np.linspace(0,8,121): b.step(float(t))
        self.assertAlmostEqual(b.volume,b.initial_volume,places=9)
        self.assertGreater(float(np.max(initial-b.height)),.10)
        self.assertGreater(float(np.max(b.height-initial)),.02)
        self.assertTrue(np.all(np.isfinite(b.height)))
    def test_no_interpenetration_at_contact(self):
        b=GranularBed();t=1.0;b.step(t)
        x,y,z=tool_pose(t);rr=np.hypot(b.x-x,b.z-z);m=rr<b.c.radius
        cap=y-np.sqrt(np.maximum(b.c.radius**2-rr*rr,0.))
        self.assertLess(float(np.max((b.height-cap)[m])),1e-10)
    def test_avalanche_mass_and_slope(self):
        b=GranularBed();b.height[60:70,40:50]+=.20;v=b.volume
        before=float(np.max(abs(np.diff(b.height,axis=0))))
        b.avalanche(100)
        self.assertAlmostEqual(b.volume,v,places=9)
        self.assertLess(float(np.max(abs(np.diff(b.height,axis=0)))),before*.5)
    def test_reproducibility(self):
        a,b=GranularBed(seed=4),GranularBed(seed=4)
        for t in (0,.5,1.5,2.5):a.step(t);b.step(t)
        np.testing.assert_array_equal(a.height,b.height)
    def test_foley_requires_motion(self):
        from granular_audio import synthesize
        silent=synthesize(np.zeros((12,2)),24)
        self.assertEqual(float(np.abs(silent).max()),0.)
        sound=synthesize(np.ones((12,2)),24)
        self.assertEqual(sound.shape,(24000,2))
        self.assertGreater(float(np.abs(sound).max()),.01)
        self.assertLess(float(np.abs(sound).max()),.71)
    def test_math_locus(self):
        for t in np.linspace(0,2*math.pi,61):
            center,p=tusi_point(t)
            self.assertAlmostEqual(math.hypot(*center),1.)
            self.assertAlmostEqual(math.dist(center,p),1.)
            self.assertAlmostEqual(p[1],0.)
            self.assertAlmostEqual(p[0],2*math.cos(t))

if __name__=='__main__':unittest.main()
