import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase, mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import check_cues
import run_demo as demo
import voice


class Workflow(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.base=Path(cls.temp.name)
        cls.src=cls.base/'mock.wav'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                        'anoisesrc=color=pink:seed=76:duration=8:sample_rate=48000',
                        '-ac','1', str(cls.src)],check=True)
        cls.ref=cls.base/'reference.wav'
        voice.prepare(cls.src,cls.ref,[(0.1,3.1),(4,7)])
        cls.text=cls.base/'test.txt'
        cls.text.write_text('三十元。',encoding='utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_reference_and_presets(self):
        root=ROOT/'voices'/'shiyizhi'
        data=json.loads((root/'profile.json').read_text(encoding='utf-8'))
        self.assertEqual(demo.digest(root/data['reference']),data['sha256'])
        self.assertAlmostEqual(sum(t['end_s']-t['start_s'] for t in data['segments']),10.5)
        self.assertEqual(voice.probe(root/data['reference'])['seconds'],10.5)
        for name in ['shiyizhi','wenyu']:
            profile=json.loads((ROOT/'voices'/name/'profile.json').read_text(encoding='utf-8'))
            params=profile['generation']
            self.assertEqual(demo.payload('a','b','c')['data'][3:],
                             [params[k] for k in ('use_prompt_text','prompt_text','cfg','do_normalize','denoise')])
            for style in profile['styles']:
                args=['run_demo.py','--voice',name,'--style',style,'--text',str(self.text)]
                with mock.patch.object(sys,'argv',args), mock.patch.object(demo,'schema') as schema:
                    demo.main()
                    schema.assert_not_called()

    def test_no_wenyu_substitution(self):
        args=['run_demo.py','--voice','wenyu','--text',str(self.text),'--allow-upload']
        with mock.patch.object(sys,'argv',args), mock.patch.object(demo,'digest',return_value='wrong'), mock.patch.object(demo,'upload') as send, self.assertRaises(SystemExit) as stopped:
            demo.main()
        self.assertEqual(stopped.exception.code,2)
        send.assert_not_called()

    def test_wenyu_audio_and_two_distinct_profiles(self):
        root=ROOT/'voices'/'wenyu'
        data=json.loads((root/'profile.json').read_text(encoding='utf-8'))
        self.assertEqual(demo.digest(root/data['reference']),data['sha256'])
        self.assertNotEqual(data['sha256'],demo.digest(ROOT/'voices'/'shiyizhi'/'reference.wav'))
        info=voice.measure(root/data['reference'])
        self.assertEqual(info['seconds'],15.0)
        self.assertEqual(voice.issues(info,'ref'),[])

    def test_cuts_and_qc(self):
        info=voice.measure(self.ref)
        self.assertEqual((info['rate'],info['seconds'],info['channels']),(16000,6,1))
        self.assertEqual(voice.issues(info,'ref'),[])
        with self.assertRaises(ValueError):
            voice.prepare(self.src,self.base/'bad.wav',[(1,10)])
        self.assertTrue(voice.issues(info,'any',6.1))

    def test_filter(self):
        result=self.base/'final.wav'
        voice.wav(self.ref,result,48000,['-map','0:a:0','-af',voice.DEPOP])
        info=voice.measure(result)
        self.assertEqual((info['rate'],info['channels'],info['codec']),(48000,1,'pcm_s16le'))
        self.assertLessEqual(info['dbtp'],-1.5)

    def test_preflight_is_offline(self):
        args=['run_demo.py','--ref',str(self.ref),'--text',str(self.text)]
        with mock.patch.object(sys,'argv',args), mock.patch.object(demo,'schema') as s, mock.patch.object(demo,'upload') as u:
            demo.main()
            s.assert_not_called()
            u.assert_not_called()

    def test_parameter_order(self):
        self.assertEqual(demo.payload('稿','要求','音')['data'],['稿','要求','音',False,'',2.0,False,True])
        with mock.patch.object(demo,'urlopen') as op:
            op.return_value.__enter__.return_value.read.return_value=b'{"named_endpoints":{"/generate":{"parameters":[]}}}'
            with self.assertRaises(ValueError):
                demo.schema()

    def test_queue(self):
        with mock.patch.object(demo,'curl',side_effect=[b'busy\n503',b'{"event_id":"abc"}\n200']), mock.patch.object(demo.time,'sleep') as wait:
            self.assertEqual(demo.submit({}),'abc')
            wait.assert_called_once_with(15)
        with mock.patch.object(demo,'urlopen') as op:
            op.return_value.__enter__.return_value=[b'event: error',b'data: "backend busy"']
            with self.assertRaises(demo.Busy):
                demo.result('abc')

    def test_full_mock_generation_resume_and_changed_text(self):
        folder=self.base/'run'
        args=['run_demo.py','--allow-upload','--ref',str(self.ref),'--text',str(self.text),'--out',str(folder)]
        def download(cmd,timeout):
            Path(cmd[cmd.index('-o')+1]).write_bytes(self.src.read_bytes())
        with mock.patch.object(sys,'argv',args), mock.patch.object(demo,'schema'), \
             mock.patch.object(demo,'upload',return_value='ref') as send, \
             mock.patch.object(demo,'submit',return_value='x'), \
             mock.patch.object(demo,'result',side_effect=[demo.Busy(),[{'path':'/tmp/t.wav'}]]), \
             mock.patch.object(demo,'curl',side_effect=download),mock.patch.object(demo.time,'sleep') as wait:
            demo.main()
            demo.main()
            wait.assert_called_once_with(90)
            send.assert_called_once()
        for ref,script,control in [(self.ref,'十五元。',demo.DEFAULT),(self.src,'三十元。',demo.DEFAULT),(self.ref,'三十元。','轻声')]:
            self.assertIsNone(demo.plan(folder,ref,script,control)[2])
        next(folder.glob('*.wav')).write_bytes(b'broken')
        with self.assertRaises(ValueError):
            demo.plan(folder,self.ref,'三十元。',demo.DEFAULT)

    def test_external_url_rejected(self):
        with self.assertRaises(ValueError):
            demo.file_url([{'url':'https://example.org/out.wav'}])

    def test_cue_bounds(self):
        cues=check_cues.parse('1\n00:00:00,000 --> 00:00:02,000\n开头\n\n2\n00:00:04,000 --> 00:00:07,000\n结尾')
        rows=list(check_cues.report(self.ref,cues,-42))
        self.assertEqual(len(rows),2)
        self.assertIn('时间超出音轨',rows[1][-2])
        with self.assertRaises(ValueError):
            check_cues.parse('1\n00:00:02,000 --> 00:00:01,000\n倒序')
