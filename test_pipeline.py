from unittest import TestCase
from pipeline import local_passages,check_docs,check_graph,document_id
from candidate import score
from ranking import PaperIndex
from ablate import no_links
from engine import passages
from dataset import fetch

class SourceTests(TestCase):
    def test_unicode_offsets_and_digest(self):
        text="Title 🧪\nRESULTS\nDifference was 13%.\nDiscussion\nRead carefully."
        ps=local_passages(text)
        self.assertEqual(ps[2]['section'],'BODY.RESULTS')
        self.assertEqual(ps[-1]['section'],'BODY.DISCUSSION')
        self.assertNotEqual(document_id(text),document_id(text+' '))
        doc=dict(**ps[2],index=2)
        check_docs(text,[doc])
        for docs in [[],[doc,doc],[dict(doc,start=doc['start']+1)]]:
            with self.assertRaises(ValueError):check_docs(text,docs)

    def test_trial_not_resegmented(self):
        text=fetch('txt_files/PMC4815882.txt').read_text(encoding='utf8')
        self.assertEqual(local_passages(text),passages(text))

    def test_reject_damaged_graph(self):
        ps=passages('One\nTwo')
        for g in [{'section:TITLE':{0}}, {'section:TITLE':{0,1,2}}, {'section:WRONG':{0,1}}]:
            with self.assertRaises(ValueError):check_graph(ps,g)
        with self.assertRaises(ValueError):PaperIndex(ps,{'entity:x':{0,1}})

    def test_acronym_hop(self):
        ps=passages('Measure disease control rate (DCR)\nBODY.RESULTS:\nOther 40%\nOther 20%\nOther 30%\nDCR 20%')
        g={'section:TITLE':{0},'section:BODY.RESULTS':{1,2,3,4},'entity:dcr':{0,4}}
        q=dict(Intervention='A',Comparator='B',Outcome='disease control rate')
        docs=PaperIndex(ps,g).retrieve(q)
        self.assertIn('passage 0 -> DCR -> 4',docs[0]['path'])
        self.assertNotIn(4,[d['index'] for d in no_links(ps).retrieve(q,links=False)])

    def test_evidence_threshold(self):
        a=dict(docs=[dict(start=1,end=10)],pred=0)
        score(a,0,[(9,19)])
        self.assertTrue(a['hit'])
        self.assertFalse(a['majority_span'])
        score(a,1,[(5,15)])
        self.assertTrue(a['majority_span'])
        self.assertFalse(a['correct'])
        score(a,0,[])
        self.assertIsNone(a['majority_span'])

class ImportTests(TestCase):
    def test_pdf_reader(self):
        from live import pdf_text
        from io import BytesIO
        from pypdf import PdfWriter
        from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
        writer=PdfWriter()
        page=writer.add_blank_page(width=612,height=792)
        font=DictionaryObject({NameObject('/'+k):NameObject('/'+v)
            for k,v in [('Type','Font'),('Subtype','Type1'),('BaseFont','Helvetica')]})
        page[NameObject('/Resources')]=DictionaryObject({
            NameObject('/Font'):DictionaryObject({NameObject('/F1'):font})})
        stream=DecodedStreamObject()
        stream.set_data(b'BT /F1 11 Tf 40 750 Td '+b'(Trial text on the first page.) Tj 0 -15 Td '*10+b'ET')
        page[NameObject('/Contents')]=stream
        output=BytesIO()
        writer.write(output)
        text=pdf_text(output.getvalue())
        self.assertTrue(text.startswith('Page 1'))
        self.assertEqual(text.count('Trial text'),10)
        writer.encrypt('test')
        output=BytesIO()
        writer.write(output)
        with self.assertRaises(ValueError):pdf_text(output.getvalue())

    def test_short_paper_fails_before_inference(self):
        from live import run
        with self.assertRaises(ValueError):
            run(dict(source='too short',Intervention='A',Comparator='B',Outcome='C'))
