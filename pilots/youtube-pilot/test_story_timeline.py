import copy
import json
import unittest
from pathlib import Path
from story_timeline import StoryTimeline

class TimelineTest(unittest.TestCase):
    def setUp(self):self.data=json.loads(Path(__file__).with_name('math_story_plan.json').read_text())
    def test_exact_cues(self):
        p=StoryTimeline(self.data);self.assertEqual(p.beat_at(5.55).id,'duplicate');self.assertEqual(len(p.tracks),4)
        self.assertAlmostEqual(p.tracks['piece3'].end,12.60)
        self.assertTrue(any(abs(s.start-p.tracks['piece3'].end)<1e-8 and s.kind=='tap' for s in p.sounds))
    def test_gaps_duplicates_and_invalid_sound(self):
        for mutate in (lambda d:d['beats'][1].update(start=1.5),lambda d:d['beats'][1].update(id='approach'),lambda d:d['sound_events'][0].update(anchor='missing'),lambda d:d['sound_events'][0].update(length=99),lambda d:d['rigid_tracks'][1].update(offset=.2)):
            d=copy.deepcopy(self.data);mutate(d)
            with self.assertRaises((ValueError,KeyError)):StoryTimeline(d)
    def test_retime_moves_floating_foley(self):
        d=copy.deepcopy(self.data);d['rigid_tracks'][0]['offset']=.05;p=StoryTimeline(d)
        self.assertAlmostEqual(p.tracks['piece0'].start,8.95);self.assertTrue(any(abs(s.start-8.95)<1e-8 and s.kind=='swish' for s in p.sounds))
    def test_frame_time_outside(self):
        p=StoryTimeline(self.data)
        with self.assertRaises(ValueError):p.beat_at(18)
if __name__=='__main__':unittest.main()
