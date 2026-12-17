import csv
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import launcher

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = self.root / '20261218-123456-123456'
        self.folder.mkdir()
        (self.folder/'summary.txt').write_text('summary')
        (self.folder/'summary.csv').write_text('summary,values')
        (self.folder/'001.log').write_text('log')
    def test_verified_zip(self):
        expected = launcher.report_snapshot(self.folder)
        archive = launcher.archive_report(self.folder)
        self.assertFalse(self.folder.exists())
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(set(z.namelist()),set(expected))
            self.assertEqual(z.read('001.log'),b'log')
        self.assertEqual(launcher.managed_reports(self.root),[archive])
    def test_no_overwrite(self):
        archive = self.folder.with_suffix('.zip'); archive.write_bytes(b'old')
        with self.assertRaises(FileExistsError): launcher.archive_report(self.folder)
        self.assertTrue(self.folder.exists()); self.assertEqual(archive.read_bytes(),b'old')
    def test_missing_summary(self):
        (self.folder/'summary.txt').unlink()
        with self.assertRaises(ValueError): launcher.archive_report(self.folder)
        self.assertTrue(self.folder.exists())
    def test_symlink_rejected(self):
        target=self.root/'outside.txt'; target.write_text('keep')
        (self.folder/'link').symlink_to(target)
        with self.assertRaises(ValueError): launcher.archive_report(self.folder)
        self.assertTrue(self.folder.exists()); self.assertEqual(target.read_text(),'keep')
    def test_manage_scope(self):
        (self.root/'personal.zip').write_bytes(b'keep')
        self.assertEqual(launcher.managed_reports(self.root),[])

class CoverageTests(unittest.TestCase):
    def test_separate_risk_and_coverage(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); report={'risk_assessment':{'severity':'LOW','score':0},'execution_successful':True,'analysis_completeness':{'status':'partial','is_complete':False,'coverage_percent':70,'ledger_exceptions':[{'reason_code':'runtime_limit'}]}}
            (root/'0001.json').write_text(json.dumps(report))
            rows=[{'number':1,'target':'test','duplicate_of':'','report':'0001.json'},{'number':2,'target':'duplicate','duplicate_of':'test','report':'0001.json'},{'number':3,'target':'missing','duplicate_of':'','report':'missing.json'}]
            c=launcher.coverage_summary(root,rows); self.assertEqual(c['partial'],1);self.assertEqual(c['unknown'],1);self.assertEqual(c['duplicate-not-independent'],1)
            with (root/'coverage.csv').open(encoding='utf-8-sig',newline='') as f: r=list(csv.DictReader(f));self.assertEqual(r[0]['severity'],'LOW');self.assertEqual(r[0]['reason_codes'],'runtime_limit')
            self.assertEqual(json.loads((root/'0001.json').read_text()),report)

if __name__=='__main__': unittest.main()
