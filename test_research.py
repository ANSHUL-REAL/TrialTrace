import unittest
from types import SimpleNamespace
from unittest.mock import patch
from research import bridge_rows, conclusion, cautions, select, run, terms
from pipeline import document_id
from ranking import PaperIndex

class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.q=dict(Intervention='Medicine',Comparator='Placebo',Outcome='pain')
        self.text='Medicine versus placebo combinations significantly lowered pain.'
        self.source=self.article(self.text)

    def article(self,text):
        ps=[dict(section='BODY.RESULTS',text=text,start=0,end=len(text))]
        return SimpleNamespace(text=text,digest=document_id(text),ranker=PaperIndex(ps,{'section:BODY.RESULTS':{0}}))

    def test_shared_term_separate_passage(self):
        other=self.article('Pain after placebo.')
        rows=bridge_rows([self.source,other],{'pain'})
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['tid'],rows[1]['tid'])
        self.assertNotEqual(rows[0]['pid'],rows[1]['pid'])

    def test_missing_outcome_abstains(self):
        hits={t:{self.source.digest:{0}} for t in terms(self.text)}
        docs,missing=select(self.source,self.q,hits)
        self.assertFalse(missing)
        self.assertTrue(cautions(self.q,docs))
        _,missing=select(self.source,dict(self.q,Outcome='survival'),hits)
        self.assertIn('Outcome',missing)

    def test_different_significance_is_not_opposite(self):
        def result(*preds):return conclusion([dict(pred=p) for p in preds])
        self.assertIn('Mixed significance',result(0,-1))
        self.assertIn('Possible contradiction',result(1,-1))
        self.assertIn('Insufficient',result(None,None))
        self.assertIn('One candidate',result(None,1))

    @patch('research.connect')
    def test_duplicate_papers_fail_before_graph(self,connect):
        with self.assertRaises(ValueError):
            run(dict(texts=[self.text*5]*2,fields=self.q))
        connect.assert_not_called()
