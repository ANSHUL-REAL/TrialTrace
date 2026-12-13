from unittest import TestCase
from dataset import load,fetch
from engine import passages,expand
from evaluate import summary
import numpy as np

class TrialTests(TestCase):
    def test_split(self):
        dev,d=load('validation')
        test,t=load('test')
        self.assertFalse(set(dev)&set(test))
        self.assertFalse(set(d)&set(t))
        self.assertEqual((len(d),len(t)),(1237,1224))
        for qs in (dev,test):
            for items in qs.values():
                for q in items:
                    self.assertEqual(set(q),{'PromptID','PMCID','Intervention','Comparator','Outcome'})

    def test_spans(self):
        paper="TITLE: a\nBODY.RESULTS:\n  Group A scored lower than group B. "*2
        for p in passages(paper):
            self.assertTrue(p['text'].strip())
            self.assertEqual(paper[p['start']:p['end']],p['text'])

    def test_corpus_exception(self):
        t=fetch('txt_files/PMC2206488.txt').read_text(encoding='utf8')
        self.assertTrue(t[1612:1708].startswith('There was no significant difference'))

    def test_traversal(self):
        ps=[{'text':'Score (SCORE)'}]+[{'text':'SCORE'}]*9
        g={'entity:score':{0,8},'section:BODY.RESULTS':{8},'arm:a':{8}}
        s,paths=expand(ps,np.array([.6]+[.4]*9),g,dict(Intervention='Group A',Comparator='Group B',Outcome='Score'))
        self.assertEqual(np.argmax(s),8)
        self.assertIn('passage 0 -> entity:score -> 8',paths[8])
        self.assertNotIn('arm:a',paths[2])

    def test_metrics(self):
        def arm(pred):
            return dict(pred=pred,hit=None,tokens=24,seconds=1,correct=pred==0)
        m=summary([dict(gold=0,arms=dict(graph=arm(0),vector=arm(1)))])
        self.assertEqual(m['graph_only'],1)
        self.assertIsNone(m['vector']['evidence_hit_at_3'])
        self.assertEqual(m['graph']['accuracy'],1)
