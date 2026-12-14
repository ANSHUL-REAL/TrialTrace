from unittest import TestCase
import json,re
from pathlib import Path
from viewer import application
from dataset import fetch

class SiteTests(TestCase):
    def test_shared_navigation(self):
        html=application().decode('utf8')
        self.assertEqual(html.count('<nav '),1)
        self.assertEqual(html.count('shadowrootmode="open"'),5)
        self.assertNotIn('<!--desk-->',html)
        for path in ('/','/workspace','/live','/review','/benchmark','/atlas'):
            self.assertIn('href="'+path+'"',html)
        self.assertNotIn('<base target="_blank"',html)
        self.assertEqual(html.count('<header '),1)

    def test_overview_excerpts(self):
        source=fetch('txt_files/PMC4815882.txt').read_text(encoding='utf8')
        offsets=json.loads(Path('assets/offsets.json').read_text())
        quotes=re.findall('“([^”]+)”',Path('assets/app.js').read_text(encoding='utf8'))
        self.assertEqual(len(quotes),3)
        for index,quote in zip([24,35,36],quotes):
            a,b=offsets[index]
            self.assertIn(quote,source[a:b])
