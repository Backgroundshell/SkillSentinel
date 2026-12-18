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

class QualityCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.skill = self.root / "my-skill"
        self.skill.mkdir()
        (self.skill / "SKILL.md").write_text("---\nname: example\n---\n# Example")
        self.exe = self.root / "skillevaluator.exe"
        self.exe.write_bytes(b"mock; never executed")
        self.reports = self.root / "reports"

    def test_valid_plan(self):
        exe, skill, reports = launcher.quality_check_plan(self.exe, self.skill, self.reports)
        self.assertEqual(exe, self.exe.resolve())
        self.assertEqual(skill, self.skill.resolve())
        self.assertEqual(reports, self.reports.resolve())

    def test_reject_executable_inside_skill(self):
        exe = self.skill / "skillevaluator.exe"
        exe.write_bytes(b"never run")
        with self.assertRaises(ValueError):
            launcher.quality_check_plan(exe, self.skill, self.reports)

    def test_reject_overlapping_reports(self):
        with self.assertRaises(ValueError):
            launcher.quality_check_plan(self.exe, self.skill, self.skill / "reports")

    def test_reject_link_in_skill(self):
        (self.skill / "linked.md").symlink_to(self.exe)
        with self.assertRaises(ValueError):
            launcher.quality_check_plan(self.exe, self.skill, self.reports)

    def test_invokes_only_quality_stage(self):
        from unittest.mock import patch
        import subprocess
        def fake_run(args, **kw):
            self.assertEqual(args[1], "quality-check")
            self.assertFalse(kw["shell"])
            self.assertEqual(kw["timeout"], 120)
            self.assertNotEqual(kw["cwd"], self.skill)
            (Path(args[-1]) / "skillevaluator-quality.json").write_text("{}")
            return subprocess.CompletedProcess(args, 0)
        with patch.object(launcher, "report_root", return_value=self.reports), patch.object(launcher.subprocess, "run", side_effect=fake_run):
            self.assertIn("Quality report created", launcher.run_quality_check(self.exe, self.skill, lambda _: None))

    def test_missing_report_is_not_verified(self):
        from unittest.mock import patch
        import subprocess
        with patch.object(launcher, "report_root", return_value=self.reports), patch.object(launcher.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)):
            self.assertIn("not verified", launcher.run_quality_check(self.exe, self.skill, lambda _: None))


class ExtensionInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
    def write(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(data, encoding="utf-8")
    def test_supported_manifest_layouts(self):
        for name in ("plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/plugin.json"):
            self.write(name, '{"name":"example"}')
        report = launcher.extension_inventory(self.root)
        self.assertEqual(set(report["manifests"].values()), {"JSON object readable"})
        self.assertEqual(report["compatibility"], "not established")
    def test_invalid_and_missing_name(self):
        self.write(".codex-plugin/plugin.json", "{")
        self.write(".claude-plugin/plugin.json", "{}")
        report = launcher.extension_inventory(self.root)
        self.assertEqual(report["manifests"]["codex"], "unreadable or invalid JSON")
        self.assertEqual(report["manifests"]["claude"], "readable; missing non-empty name")
    def test_configuration_values_not_exposed(self):
        self.write(".mcp.json", '{"mcpServers":{"private-secret":{"command":"untrusted"}}}')
        report = launcher.extension_inventory(self.root)
        self.assertEqual(report["configuration_files"]["MCP"], "JSON object readable")
        self.assertNotIn("private-secret", json.dumps(report))
        self.assertNotIn("untrusted", json.dumps(report))
    def test_manifest_symlink_not_read(self):
        self.write("elsewhere.json", '{"name":"secret"}')
        (self.root / "plugin.json").symlink_to(self.root / "elsewhere.json")
        self.assertEqual(launcher.extension_inventory(self.root)["manifests"]["portable"], "linked; not read")
    def test_oversized_manifest(self):
        self.write("plugin.json", "x" * (256 * 1024 + 1))
        self.assertEqual(launcher.extension_inventory(self.root)["manifests"]["portable"], "unsupported size or type")


class SetupLayoutTests(unittest.TestCase):
    def test_scanner_and_evaluator_separate_versioned_environments(self):
        from unittest.mock import patch
        import os
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}):
            root, scanner_env, scanner_py, scanner_exe = launcher.install_paths()
            evaluator_py, evaluator_exe = launcher.evaluator_paths()
            self.assertEqual(scanner_env, root / "setup-v0.5.2" / "skillspector-2.14.0")
            self.assertEqual(evaluator_py.parent.parent, root / "setup-v0.5.2" / "skillevaluator-1.5.0")
            self.assertNotEqual(scanner_py.parent, evaluator_py.parent)
            self.assertEqual(scanner_exe.name, "skillspector.exe")
            self.assertEqual(evaluator_exe.name, "skillevaluator.exe")


if __name__=='__main__': unittest.main()

