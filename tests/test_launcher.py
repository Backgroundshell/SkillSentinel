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

class ReportDraftTests(unittest.TestCase):
    def make_archive(self, path, text):
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('summary.csv', text)
            archive.writestr('0001.log', 'private credential and source')
    def test_summary_draft_does_not_export_paths_or_logs(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / 'scan.zip'
            self.make_archive(path, 'number,target,exit_code,duplicate_of\n1,private-path,1,\n2,other,0,first\n')
            rows = launcher.report_draft_rows(path)
            self.assertEqual(len(rows), 2)
            draft = launcher.make_report_draft(rows[0][2])
            self.assertIn('Findings or incomplete inspection', draft)
            self.assertNotIn('private-path', draft)
            self.assertNotIn('private credential', draft)
            self.assertIn('Duplicate', rows[1][2])
    def test_unknown_status_cannot_be_injected(self):
        with self.assertRaises(ValueError):
            launcher.make_report_draft('some private content')
    def test_missing_summary_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / 'scan.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('other.csv', 'x')
            with self.assertRaises(ValueError):
                launcher.report_draft_rows(path)
    def test_malformed_summary_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / 'scan.zip'
            self.make_archive(path, 'wrong,columns\n1,2\n')
            with self.assertRaises(ValueError):
                launcher.report_draft_rows(path)

if __name__=='__main__': unittest.main()

