# SkillSentinel v0.5.1 — developer and test documentation

**English** | [Українська](TESTING.uk.md)

**Test candidate 1 — not a published GitHub Release.** The current public release remains v0.4.1. Windows GUI and end-to-end testing are pending. This branch is intended for code review and acceptance testing before promotion.

## Source layout

| Path | Responsibility |
| --- | --- |
| [src/launcher.py](src/launcher.py) | Python/Tkinter GUI, engine installation, discovery, scheduling, reporting and archive management |
| [scripts/build_test.py](scripts/build_test.py) | Repackage the historical launcher with the reviewed Python source |
| [tests/test_launcher.py](tests/test_launcher.py) | Focused tests for report archiving, management scope and coverage |
| [test-builds/](test-builds/) | Experimental executable, not a stable release |
| [archive/](archive/) | Original historical executables, unchanged |

The launcher is an orchestration layer around NVIDIA SkillSpector, not an independent malware detection engine. The reviewed source is in one module; use the following function names to navigate it.

## Execution and data flow

```text
GUI (main)
  -> install / single skill scan / bulk scan
  -> discover_skills
  -> build_precheck (optional duplicate detection)
  -> parallel_schedule
       -> run_one_target -> capture_json -> external scanner
  -> coverage_summary + summary.txt
  -> archive_report
  -> Manage scans
```

### Engine lifecycle

- `install_paths` resolves the per-user installation beneath `%LOCALAPPDATA%\AIWorkflow\SkillSpector`.
- `choose_python` locates Python 3.12 or 3.13; `install` creates or validates an isolated environment, then installs the pinned SkillSpector 2.14.0 package. Internet access is needed for installation.
- `installed_ok` checks the installed package version before scanning; `run` launches explicitly selected programs using argument lists instead of a shell, with standard input disabled.
- `scan` handles a single ZIP or SKILL.md. It uses static inspection and strict engine result gates. It does not activate the skill.
- The GUI asks for confirmation before installing the engine. A version pin is not a complete dependency supply-chain verification.

### Discovery and precheck

- `discover_skills` recursively identifies skill folders, recognized variant manifests and ZIPs containing skill manifests. ZIP discovery reads directory metadata rather than extracting the archive in the launcher.
- Cache/dependency directories, linked entries, inaccessible paths and unsupported archives are excluded or recorded in discovery diagnostics. An exclusion is not a successful inspection.
- `review_kind` classifies additional files for review. These are inventory records, not independent scanner verdicts.
- `fingerprint_target` calculates a deterministic content fingerprint using file contents and relative paths. An unreadable, changing, linked or resource-limited input cannot establish duplicate identity.
- `build_precheck` associates eligible exact-content folder matches with their first candidate. Full-scan mode bypasses duplicate reuse.

### Scheduling and results

- `parallel_schedule` manages a bounded worker pool and flushes individual outcomes to summary.csv as work finishes. Unrelated jobs may run while duplicate candidates wait for their canonical result.
- `run_one_target` runs one scanner process, measures duration and constructs a result record. `capture_json` captures stdout and stderr separately, retains invalid/raw stdout for review, and uses an app-created working directory.
- A reusable canonical result requires a successful strict scan, valid report, explicit successful execution and complete coverage, and matching fingerprints. Current content is rechecked before a duplicate result is referenced.
- The Stop control stops scheduling new work and allows active processes to finish. A recognized configuration error also stops new jobs; a worker failure becomes a review-required record. There is no general per-process timeout or forced cancellation in this candidate.
- Worker activity and estimated remaining time are provided to the GUI; ETA is a rough throughput estimate, not a deadline.

### Coverage and report interpretation

`coverage_summary` reads scanner JSON without rewriting the original report. The output separates risk severity/score from coverage and includes the reason codes supplied by the engine.

| Coverage state | Meaning |
| --- | --- |
| complete | Engine explicitly reports completion and successful execution |
| complete_with_caveats | Engine reports completion with caveats; review the caveats |
| partial | Engine reports incomplete coverage |
| unknown | Coverage cannot be reliably established from available data |
| duplicate-not-independent | Result references another target; no independent inspection took place |

These states describe reported inspection coverage, not whether a skill is safe. Unprocessed targets are counted separately in summary.txt. The independent-scan column distinguishes duplicate reuse from other recorded outcomes; it does not certify that an attempted scan succeeded.

### Local reports and archive lifecycle

Test storage: `%LOCALAPPDATA%\AIWorkflow\SkillSpector\bulk-reports-test-0.5.1`.

| Output | Contents |
| --- | --- |
| discovery.txt | Targets and discovery exclusions |
| precheck.csv | Input IDs, fingerprints and duplicate candidates |
| additional_review.csv | Inventory of files requiring further review |
| summary.csv | Per-target outcome, status, exit code, duration and report/log reference |
| coverage.csv | Scanner-reported risk and separate coverage classification |
| summary.txt | Batch totals, unprocessed targets, exclusions and stop reason |
| Numbered JSON/log/raw stdout | Individual engine findings and diagnostics |
| session-logs/ | Operation-level logs, stored outside batch archives |

`report_snapshot` records real directories and regular files and rejects linked or special entries. `archive_report` requires summary.txt and summary.csv, writes a temporary ZIP, verifies entry names, ZIP integrity and each file's SHA-256, then confirms the original snapshot is unchanged. The archive is published without overwriting an existing archive before the original directory is removed. If verification or publication fails, the original directory is retained; a deletion failure can leave both the ZIP and original contents. The underlying filesystem must support the exclusive publication operation.

A batch that stops normally can also produce a ZIP containing partial results; always read the stop reason and unprocessed count. An operation that fails before finalization can leave an uncompressed directory.

`managed_reports` lists timestamp-named ZIP files in the test report root, excluding links. The GUI rechecks eligibility before opening or deleting selected files and requests explicit permanent-deletion confirmation. It does not manage historical production reports or session logs. Filename eligibility is not itself a full archive integrity check.

### GUI and threading

`main` constructs the Tkinter interface and uses a background thread for long operations. Worker callbacks write events to a queue; `drain` handles those events on the GUI thread. `tick` updates elapsed-time displays. `append` persists operation logs while bounding the visible log length. The interface disables operation controls while busy and prevents normal closure during an active operation.

The legacy named-build helper and embedded skill have been removed from the candidate. The artifact is not a standalone PyInstaller build.

## Windows acceptance testing

Use [SkillSentinel-v0.5.1-test.exe](test-builds/SkillSentinel-v0.5.1-test.exe). SHA-256: `6ff6bdc0e93bc4320ce45c68b83bcfac07ae2f180d23d6fff14b6dd846db2ff7`.

Use controlled benign fixtures rather than executing untrusted skills. Record the Windows version, Python and engine versions, worker count, artifact hash, observations and pass/fail for each check.

- [ ] GUI launches under a standard Windows user; test branding is visible.
- [ ] Existing engine is recognized; installation and failure messages work if required.
- [ ] Single-file and bulk inspection complete on trusted fixtures.
- [ ] Parallel worker dropdown, progress, ETA, log viewing and stop behavior work.
- [ ] Full-scan mode and duplicate-result reporting match expectations.
- [ ] Missing or incomplete coverage remains distinguishable from low reported risk.
- [ ] ZIP contents, summaries and diagnostics are readable after archiving.
- [ ] Existing archive collisions and archive failures do not overwrite data.
- [ ] Manage scans confirms deletion and leaves unrelated/production data intact.
- [ ] Stopped scans clearly record unprocessed targets and retained results.

## Automated tests and build

Twenty-one focused unit tests passed under Python 3.12 on Linux, including four report-draft tests and six quality workflow tests using mocked subprocesses. They check archive integrity, non-overwriting publication, missing-summary rejection, linked-file rejection, management scope and separation of coverage from risk. They do not prove all scanner paths, concurrent scheduling, Windows-specific filesystem behavior or the GUI work.

From the branch root, run developer tests:

```text
PYTHONPATH=src python -m unittest discover -s tests -v
```

On Windows PowerShell, set the module path before running tests:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

Rebuild from a fresh checkout with `python scripts/build_test.py`. The script verifies the historical v0.4.1 base SHA-256, preserves the launcher prefix and distlib license, includes the GPLv3 license and new entry point, omits the legacy embedded skill, and verifies ZIP integrity and the embedded source. The build refuses to overwrite an existing output. Python syntax checks and the test suite run separately. Windows runtime verification and complete dependency licensing review remain pending.

## Ongoing code review

Before approving subsequent changes, review:

- Input validation and failure reporting at discovery and engine boundaries.
- Whether coverage, findings and unprocessed-target counts remain independent and accurate.
- Duplicate eligibility and changes to source files during inspection.
- Report archive and deletion scope, especially Windows links and filesystem behavior.
- GUI concurrency, cancellation behavior and error handling.
- Sensitive data in logs/reports and provenance of bundled launcher contents.
- Dependencies, packaging integrity and applicable third-party license notices.
- Regression tests for every altered behavior.

Resource-limited scan retries, contextual AI, independent analyzers, expanded configuration auditing, false-positive/negative benchmarking and a validated standalone Windows distribution remain future work. Local and external AI integration is an unconfirmed proposal, not part of this test build.

Do not promote this candidate to Latest until reviewed and approved by the owner.

## v0.5.1 usability, reporting and updates

- **How to use**: read the bilingual first-use guide.
- **Prepare report draft**: select a completed batch report ZIP, select a scan result, review the conservative status and edit the draft. Only the bounded CSV summary is read; the ZIP is not extracted. Source, logs, local paths and credentials are not automatically copied. The user manually verifies the maintainer and sends the report privately if appropriate. No automatic GitHub issue submission or accusation is made.
- **Check for updates**: confirms before opening the official GitHub releases page; compare the installed version and install manually. No automatic download, installation or execution.

Additional Windows acceptance checks:
- [ ] Help dialog displays both languages correctly.
- [ ] Valid summary opens, invalid summary is rejected; report draft omits source, paths and logs.
- [ ] Update button opens only the official release page, and cancellation does not open it.
- [ ] Controls fit at typical Windows display scaling.

## NVIDIA SkillEvaluator quality workflow

The optional **Check skill quality** action is based on NVIDIA's [offline quickstart](https://docs.nvidia.com/skills/skillevaluator/quickstart). The owner selects the trusted installed CLI and one authorized folder with `SKILL.md`; no installer or live-agent evaluation is launched. The planner checks path separation, rejects linked paths and entries, and bounds the tree to 10,000 entries / 100 MiB. The worker starts only the quality stage without a shell, from a separate report directory, with a 120-second timeout. The program stores output locally under `quality-checks` in the test report root; this is separate from the bulk security ZIP archive management. Nonzero exit, timeout or missing result are not verified; a produced report is not a quality pass or a security verdict. No automatic external sharing, report parsing into a security score, or HTML opening is performed. The trusted external tool is separately installed and not bundled; this wrapper is not a network sandbox.

### Additional acceptance tests (pending)
- [ ] Install the official NVIDIA CLI independently and verify compatible version and licensing.
- [ ] Launch the Windows test executable, select the CLI and a harmless owned example skill; confirm report and local diagnostics are produced.
- [ ] Cancel both dialogs; confirm no execution occurs.
- [ ] Test malformed paths, missing CLI, failure and timeout; verify no security verdict changes.
- [ ] Check the actual evaluator performs the offline quality-only stage; no agent activation or external model calls.

The six added Python tests use a mock executable and a mocked subprocess. They verify path guards and wrapper behavior, not NVIDIA's CLI or actual evaluation accuracy. Full Windows testing is pending.

## Extension metadata check (v0.5.1)

The local inventory recognizes the portable `plugin.json`, `.codex-plugin/plugin.json`, and `.claude-plugin/plugin.json` layouts, plus fixed MCP, hook and app configuration paths. Each JSON file is checked as an object, with a 256 KiB read limit, and plugin name presence is noted. Links are rejected; configuration values, referenced paths and command bodies are not exported or followed. No extension is installed, activated, or executed. Local metadata reports are isolated in `extension-checks`. This inventories formats, not complete schema or actual runtime compatibility. Test five cases: recognized layouts, malformed or missing name, private values not exported, linked file, oversized file. Windows GUI and real plugin compatibility remain pending. ZIP extension packages and deeper compatibility remain future work.
