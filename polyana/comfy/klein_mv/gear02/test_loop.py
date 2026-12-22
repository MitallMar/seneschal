"""Dry checks on copies of prior successful and rejected cases. No submission."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import loop as g

class Budget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.api=g.check_inputs()
        cls.good=g.read(Path('outputs/vision05-first/answer.json'))
        cls.bad=g.read(Path('outputs/vision05-defects/answer.json'))
        cls.plan={'source':0,'front':'NEW','method':'KLEIN'}
        cls.work=Path(sys.argv[1])
        cls.work.mkdir()

    def simulate(self,i,accept):
        sent=[]
        made=[]
        def fake(j,n,folder):
            sent.append(n)
            return dict(audit=self.good if n==accept else self.bad,best=n,plan=self.plan)
        def create(folder,n,p,seed):
            made.append(n)
            (folder/f'v{n}').mkdir()
        r=g.process(i,self.rows[i-1],self.api,fake,create,self.work)
        expected=accept or 3
        self.assertEqual(sent,list(range(expected+1)))
        self.assertEqual(made,list(range(1,expected+1)))
        self.assertEqual(r['route'],'ACCEPT' if accept else 'REBUILD')
        self.assertEqual(r['generated'],expected)
    def test_limit(self):self.simulate(1,None)
    def test_early(self):self.simulate(2,1)
    def test_late(self):self.simulate(3,3)
    def test_bad(self):
        for bad in [dict(source=1),dict(source=-1),dict(source=True),dict(method='PATCH'),
                    dict(method='exec'),dict(front='cmd'),dict(path='other')]:
            with self.assertRaises(ValueError):g.validate(self.plan|bad,0,'REBUILD',self.rows[0],None)
        with self.assertRaises(ValueError):g.validate(self.plan,3,'REBUILD',self.rows[0],None)
        with self.assertRaises(ValueError):g.decode('{"plan":null,"plan":{}}')
        self.assertEqual(g.decide({'audit':{}},1,self.api)[0],'RECHECK')
    def test_templates(self):
        for mode in ('NEW','EDIT','MV'):g.template(mode,'test',42,'input','file.png')
        for graph in [g.klein_turn.make(8193,'file.png','test',42,['L','B','R']),
                      g.hybrid.make(8193,'file.png','test','prompt',42,'F',False)]:
            g.verify(*graph)
            self.assertTrue(any(x['inputs'].get('filename_prefix')=='test/Sheet' for x in graph[1].values()))

if __name__=='__main__':unittest.main(argv=[sys.argv[0]],verbosity=2)
