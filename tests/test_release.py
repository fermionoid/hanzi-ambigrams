"""Offline smoke tests including checksum, transform and fixed-image replay."""
import unittest,json,hashlib,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from ambigram import Pair,parameters,database,saved
from stroke import paths,transform
from multi import csvrows

class TestRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.db=database()
    def test_coverage(self):
        self.assertEqual(len(self.db),9574)
        rows=csvrows(ROOT/'results/challenge.csv')
        self.assertEqual(len(rows),750)
        letters=''.join(r['x']+r['y'] for r in rows)
        self.assertEqual(len(set(letters)),1500)
        self.assertEqual(Counter(r['arm']for r in rows),{'read':300,'near':300,'random':150})
    def test_geometry(self):
        s=[[[0,900],[1024,-124]]]
        for t,first in [('mirrorH',[1,0]),('mirrorV',[0,1]),('rot180',[1,1])]:
            np.testing.assert_allclose(paths(s,t)[0,0],first)
            im=Image.fromarray(np.arange(49,dtype=np.uint8).reshape(7,7))
            np.testing.assert_array_equal(np.array(im),np.asarray(transform(transform(im,t),t)))
    def test_parameters(self):
        p=[r for r in parameters() if r['id']>=0]
        hashes={int(r['id']):r['sha256'] for r in csvrows(ROOT/'results/main_pixel_hashes.csv')}
        for r in p[::31]:
            g=Pair(self.db,r['x'],r['y'],r['T'])
            im=g.raster(np.asarray(r['z']))
            self.assertEqual(im.size,(160,160))
            self.assertGreater(np.ptp(np.array(im)),64)
            if Image.__version__=='12.2.0':self.assertEqual(hashlib.sha256(im.tobytes()).hexdigest(),hashes[r['id']])
    def test_signature(self):
        rows=csvrows(ROOT/'results/dual.csv')
        for label,n in [('joint_pp',236),('sweep_pp',282),('joint_cnn',225),('sweep_cnn',189),('joint_both',127),('sweep_both',116)]:
            self.assertEqual(sum(int(q[label]) for q in rows),n)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            cmd=[sys.executable,str(ROOT/'ambigram.py'),'水','火','-t','mirrorV','--out',d]
            subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
            upright,turned=[np.array(Image.open(next(Path(d).glob('*_'+k+'.png'))))for k in ['upright','turned']]
            np.testing.assert_array_equal(turned,upright[::-1])
            self.assertIn('svg',ET.parse(next(Path(d).glob('*.svg'))).getroot().tag)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
    def test_history(self):
        subprocess.run([sys.executable,str(ROOT/'history/verify_demo.py')],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':unittest.main()
