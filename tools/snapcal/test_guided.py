import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import numpy as np
from guided import Guide, STEPS, translation
from test_snapwifi import Mock


class Guided(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.screen=Mock()
        self.addCleanup(self.screen.close)
        self.screen.pending=0
        self.g=Guide(self.tmp.name,lambda _:self.screen.client())
        self.state=self.g.run(dict(action='start',ip='192.168.1.50'))
        p=patch('snapwifi.time.sleep')
        p.start()
        self.addCleanup(p.stop)

    def send(self,action,confirm=True):
        self.state=self.g.run(dict(action=action,token=self.state['token'],
                                   version=self.state['version'],confirm=confirm))
        return self.state

    def test_all(self):
        for step in STEPS:
            self.send(step)
        r=self.send('finish')
        self.assertTrue(r['finished'])
        self.assertEqual(len(r['frames']),10)
        self.assertEqual(len(list(self.g.folder.glob('*.jpg'))),10)
        evidence=(self.g.folder/'session.json').read_text()
        self.assertNotIn('test-secret',evidence)
        self.assertTrue(all(a['release_confirmed'] for a in json.loads(evidence)['attempts']))
        self.assertIn('unknown',r['frames'][-1]['shift'])

    def test_consent_and_replay(self):
        for action,consent in [('paper',True),('diagnose',False)]:
            with self.assertRaises(ValueError):
                self.send(action,consent)
        self.assertFalse(self.screen.calls)
        old=self.state
        self.send('diagnose')
        self.state=old
        with self.assertRaises(ValueError):
            self.send('paper')

    def test_motion(self):
        self.send('diagnose')
        self.screen.moving_after=True
        self.assertTrue(self.send('paper')['locked'])
        with self.assertRaises(ValueError):
            self.send('paper')
        self.assertEqual(self.screen.calls.count(('POST','/api/v1/camera_take_photo')),1)

    def test_changed_reference(self):
        for step in STEPS[:3]:
            self.send(step)
        self.screen.status['x']+=1
        self.assertEqual(self.send('repeat')['step'],3)
        self.assertEqual(len(self.state['frames']),2)

    def test_interrupt(self):
        for step in STEPS[:3]:
            self.send(step)
        orig=self.g.factory
        def factory(ip):
            c=orig(ip)
            capture=c.capture
            def once(**kw):
                self.g.cancel.set()
                return capture(**kw)
            c.capture=once
            return c
        self.g.factory=factory
        self.assertEqual(self.send('repeat')['step'],3)
        self.assertEqual(len(self.state['frames']),3)

    def test_registration(self):
        a=Path(self.tmp.name)/'a.png'
        b=Path(self.tmp.name)/'b.png'
        v=np.random.default_rng(2).integers(0,256,(300,400),dtype='uint8')
        Image.fromarray(v).save(a)
        Image.fromarray(np.roll(v,(4,-7),axis=(0,1))).save(b)
        t=translation(a,b)
        self.assertEqual((t['dx'],t['dy']),(-7,4))
        Image.new('L',(400,300)).save(a)
        self.assertIn('unknown',translation(a,b))
