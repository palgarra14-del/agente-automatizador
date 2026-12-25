import unittest
from native_engine import technical_errors,PROFILES

class TestGate(unittest.TestCase):
    def setUp(self):
        self.meta={'streams':[{'codec_type':'video','width':540,'height':960,'avg_frame_rate':'24/1','nb_frames':'192','codec_name':'h264','pix_fmt':'yuv420p'},{'codec_type':'audio'}],'format':{'duration':'8.00'}}
    def test_correct_draft(self):self.assertEqual(technical_errors(self.meta,PROFILES['asmr_sand']),[])
    def test_missing_asmr_sound(self):
        self.meta['streams'].pop();self.assertIn('ASMR sound missing',technical_errors(self.meta,PROFILES['asmr_sand']))
    def test_silent_math_draft(self):
        self.meta['streams'].pop();self.assertEqual(technical_errors(self.meta,PROFILES['math_tusi']),[])
    def test_bad_aspect(self):
        self.meta['streams'][0]['height']=720;self.assertTrue(technical_errors(self.meta,PROFILES['math_tusi']))
    def test_bad_frame_count(self):
        self.meta['streams'][0]['nb_frames']='12';self.assertTrue(technical_errors(self.meta,PROFILES['math_tusi']))
if __name__=='__main__':unittest.main()
