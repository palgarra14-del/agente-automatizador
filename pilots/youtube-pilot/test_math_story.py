import math
import unittest
import numpy as np
from render_math_story import DURATION,SIDE,SRC,START_ANGLE,START_TIMES,END_TIMES,DEST,area,triangle,piece_pose,frame,square

class StoryTest(unittest.TestCase):
    def test_four_pieces_are_rigid_and_equal(self):
        for t in np.linspace(8.9,17.9,75):
            for i in range(4):
                ps=triangle(*piece_pose(i,t));self.assertAlmostEqual(area(ps),SIDE**2/2,places=7)
                lengths=sorted(math.dist(a,b) for a,b in zip(ps,ps[1:]+ps[:1]))
                np.testing.assert_allclose(lengths,[SIDE,SIDE,SIDE*math.sqrt(2)],atol=1e-8)
    def test_source_pieces_cover_two_unit_squares(self):
        for i in (0,2):
            ps=triangle(SRC[i],START_ANGLE[i])+triangle(SRC[i+1],START_ANGLE[i+1])
            corners={(round(x,7),round(y,7)) for x,y in ps}
            canonical={(round(x,7),round(y,7)) for x,y in square((SRC[i][0]+SIDE/2,SRC[i][1]+SIDE/2),SIDE)}
            self.assertEqual(corners,canonical)
    def test_final_square_area_and_side(self):
        ps=[pt for i in range(4) for pt in triangle(*piece_pose(i,15.0))]
        xs=[v[0] for v in ps];ys=[v[1] for v in ps]
        self.assertAlmostEqual(max(xs)-min(xs),math.sqrt(2)*SIDE)
        self.assertAlmostEqual(max(ys)-min(ys),math.sqrt(2)*SIDE)
        self.assertAlmostEqual((max(xs)-min(xs))*(max(ys)-min(ys)),2*SIDE**2)
    def test_pose_continuity_at_cues(self):
        for t in START_TIMES+END_TIMES+[12.85,14.45]:
            for i in range(4):
                a,b=piece_pose(i,t-.00001);c,d=piece_pose(i,t+.00001)
                self.assertLess(math.dist(a,c),.02);self.assertLess(abs(b-d),.001)
    def test_story_frames_at_boundaries(self):
        for t in (0.,1.35,3.42,4.62,5.55,6.30,7.05,7.78,8.50,8.90,9.75,10.70,11.65,12.60,12.85,14.45,17.95):
            im=frame(t,270);self.assertEqual(im.size,(270,480));self.assertEqual(im.mode,'RGB')
if __name__=='__main__':unittest.main()
