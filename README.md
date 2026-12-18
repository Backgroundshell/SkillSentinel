# SkillSentinel

**English** | [Українська](README.uk.md)


**Current version: [Latest release](https://github.com/Backgroundshell/SkillSentinel/releases/latest)**

[Current Windows launcher](https://github.com/Backgroundshell/SkillSentinel/releases/latest) | [All versions and release history](https://github.com/Backgroundshell/SkillSentinel/releases) | [Development test branch](https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.5.0)

SkillSentinel is a Windows security-scanning frontend for AI agent skills, powered by NVIDIA SkillSpector. It provides bulk discovery, parallel static inspection, structured reports, and mechanisms for distinguishing findings from incomplete analysis. Its goal is to reduce missed threats and unnecessary false alarms, without treating any automated verdict as proof of safety.

## AI development disclosure

SkillSentinel was created using AI under the project owner's direction.

## Project status

The five original Windows launchers (v0.1.0 through v0.4.1) are preserved in GitHub [releases](https://github.com/Backgroundshell/SkillSentinel/releases). Their executable SHA-256 digests match the original builds. The [latest release](https://github.com/Backgroundshell/SkillSentinel/releases/latest) link follows GitHub's latest non-prerelease designation automatically. Latest does not imply stable, fully tested, or security-certified.

The v0.5.0 test build is maintained separately from the release channel. Historical launchers are unsigned; full Windows GUI validation remains pending. See [RELEASE-MANIFEST.md](RELEASE-MANIFEST.md) for artifact hashes and historical build details.

## System requirements

| Component | Requirement |
| --- | --- |
| Operating system | Windows |
| Runtime | Python with Tcl/Tk (Python 3.12 or 3.13 preferred) |
| Analysis engine | SkillSpector 2.14.0 |
| Permissions | Standard user; administrator privileges are not required for normal scanning |
| Storage | Space for source files, generated reports and local engine installation |
| Network | Required for installing dependencies when not already installed; no LLM is configured in the current static scanning mode |

The executable is a Python-based launcher, not a fully self-contained runtime. The launcher can install the pinned engine in a per-user virtual environment. Consult the corresponding release notes for differences between historical builds.

## Technical architecture

SkillSentinel orchestrates the external SkillSpector engine rather than replacing it with its own detection engine.

1. **Discovery:** Locate skill folders and supported skill inputs. Generate an inventory of related manifests, dependencies, hooks and MCP configurations for additional review.
2. **Precheck:** Identify inputs, record scan metadata and check for potential duplicate content.
3. **Scheduling:** Process independent scan jobs using a configurable worker pool.
4. **Inspection:** Run the pinned engine in static-analysis mode, without automatically activating or executing the skills being inspected.
5. **Collection:** Preserve engine findings, diagnostic output, exit status, duration and input identity.
6. **Reporting:** Aggregate individual results into summaries; distinguish errors, findings, and incomplete or duplicate inspections.

Exact-content deduplication can reuse an eligible result only when content and the original result meet the relevant validation conditions. A duplicate is not an independent analysis. Inventory entries are not equivalent to completed security inspections.

## Features (v0.4.1)

- Recursive skill discovery and bulk scanning.
- Parallel workers selected using a dropdown, with a CPU-dependent upper limit.
- Dynamic progress and estimated completion time.
- Full-scan option for fresh inspection.
- Exact-content duplicate detection.
- Individual JSON results and diagnostic logs.
- Operation-log viewer.
- Additional-review inventory for related security-sensitive files.
- Local report storage.

## Usage

1. Install Python for Windows with Tkinter available.
2. Open the [latest release](https://github.com/Backgroundshell/SkillSentinel/releases/latest) and obtain the corresponding original Windows executable.
3. Launch SkillSentinel and install the pinned SkillSpector dependency if required.
4. Select the skills input directory and desired worker count. Enable full scan when a fresh inspection is required.
5. Start scanning and review the summary, individual findings, diagnostic logs and additional-review inventory.

## Report structure

Bulk reports in v0.4.1 are stored under:

```text
%LOCALAPPDATA%\AIWorkflow\SkillSpector\bulk-reports\
```

Each scan uses a separate timestamped directory.

| Artifact | Purpose |
| --- | --- |
| `summary.txt` | Human-readable scan overview |
| `summary.csv` | Per-input results, paths, duration and status |
| `precheck.csv` | Input precheck and identification data |
| `discovery.txt` | Discovery diagnostics |
| `additional_review.csv` | Files and configurations requiring further review |
| Numbered `.json` files | Individual structured engine findings |
| Numbered `.log` files | Individual scan diagnostics |

Raw output and session-level diagnostics may also be retained. Reports may contain sensitive local paths, source content or other project information.

## Security model and interpretation

- Static analysis examines available content without intentionally executing untrusted skills.
- A successful engine exit is not evidence that the inspected code is harmless.
- A finding can be a genuine threat, a false positive, or an observation requiring context.
- An incomplete scan, malformed report, or engine failure is inconclusive, not clean.
- An exact-content duplicate is not additional independent evidence.
- Original findings and diagnostic information should remain available for review.

SkillSentinel cannot guarantee detection of all malicious behavior, vulnerabilities, hidden dependencies, or novel threats. It is not a substitute for independent security review.

## Development and testing

The [v0.5.0 test branch](https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.5.0) is separate from the current release and contains the experimental launcher, source, build tooling and focused tests.

Changes under testing include:

- SkillSentinel branding and a named test executable.
- Verified ZIP archives of completed scan reports.
- Scan-history management with explicit deletion confirmation.
- Separate test report storage to avoid modifying historical production reports.
- Explicit inspection-coverage reporting and more conservative duplicate-result handling.

Initial automated checks passed, but Windows GUI and end-to-end testing remain pending. Test builds are not automatically promoted to stable releases.

## Proposed AI integration (not confirmed)

An optional, user-configured AI model is being considered as a secondary code-review layer alongside NVIDIA SkillSpector. This feature is **not implemented or approved for release**.

Two integration options are under consideration:

- **Local AI:** Connect to a user-selected model running on their own machine.
- **External AI API:** Connect to a user-selected remote AI provider using their own API credentials and model configuration.

The proposed approach would retain original static-analysis results and present AI observations separately, allowing contextual review of suspicious code and possible false positives without automatically suppressing findings or declaring code safe.

AI integration would be disabled by default. Local operation is intended to keep review data on the user's machine; actual privacy and behavior would depend on the selected model, runtime and configuration. External API use would require explicit opt-in and informed consent before source content is sent to a third party. Provider usage charges, data retention and privacy policies may apply. Credentials must be stored securely and excluded from reports, logs and version control. Sensitive files and secrets must not be submitted without authorization.

**AI limitations and responsibility:** User-selected AI models and API services can hallucinate, misinterpret code, overlook malicious behavior, produce false positives, or be influenced by untrusted content. Their output must be treated as advisory and independently reviewed. SkillSentinel does not certify third-party models or providers, warrant the accuracy of their outputs, or assume responsibility for errors attributable to user-selected AI services or decisions based solely on their responses. Use any future AI integration mindfully, with awareness of the model's limitations. This notice does not override applicable legal rights or obligations.

## Roadmap

Further improvements under consideration include resource-limited scan retries, independent static analyzers, dependency and secret review, broader configuration auditing, controlled false-positive and false-negative benchmarks, and a standalone Windows distribution. These are development goals, not current guarantees.

See [ROADMAP.md](ROADMAP.md) for additional details.

## Version and distribution policy

Preserve original executables, checksums, release notes, and source snapshots where recoverable. Historical build source snapshots have not yet been independently imported and verified for each tag. Development builds are kept separate from published releases until testing is completed.

Never commit credentials or personal scan reports. Review access permissions before sharing reports or builds.

## Documentation

- [Changelog](CHANGELOG.md)
- [Release manifest and SHA-256 checksums](RELEASE-MANIFEST.md)
- [Security policy](SECURITY.md)
- [Roadmap](ROADMAP.md)
- [Test branch documentation](https://github.com/Backgroundshell/SkillSentinel/blob/test/v0.5.0/TESTING.md)

## License

SkillSentinel's own code is licensed under the GNU General Public License, version 3 (GPL-3.0-only). See [LICENSE](LICENSE).

Third-party components retain their original licenses. NVIDIA SkillSpector is licensed separately under [Apache License 2.0](https://github.com/NVIDIA/SkillSpector/blob/main/LICENSE). Preserve all applicable third-party copyright and license notices when redistributing components. The project license does not relicense third-party material.

Historical executables and bundled components still require verification of their third-party notices and corresponding source before further distribution; the presence of this license alone does not establish full distribution compliance.

## Using v0.5.0

Get the current published executable from [GitHub Releases](https://github.com/Backgroundshell/SkillSentinel/releases/latest). See [RELEASE-NOTES-v0.5.0.md](RELEASE-NOTES-v0.5.0.md) for v0.5.0 verification and limitations. Select **How to use** for step-by-step English and Ukrainian instructions. **Prepare report draft** opens a completed scan ZIP and prepares a local, editable review request. It does not upload code, raw logs or paths; verify the maintainer and report sensitive findings privately. **Check for updates** opens the official release page after confirmation; installation remains manual. The [v0.4.2 test branch](https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.4.2) is preserved.

## Optional skill quality evaluation (v0.5.0 test)

[Official NVIDIA SkillEvaluator documentation](https://docs.nvidia.com/skills/skillevaluator/quickstart) describes the offline quality stage. Install the trusted NVIDIA CLI separately. In SkillSentinel, choose **Check skill quality**, select the installed `skillevaluator.exe` (outside the skill), then choose one skill folder you own or are authorized to review. After confirming, the quality-only result and diagnostics are saved locally in `quality-checks` under the test report root. Use **Open reports** to find them. A completed report does not mean the skill is secure, effective or approved. Security inspection remains separate. Live agents, external AI, bulk quality checks and automatic installation are not part of this candidate. Actual CLI and Windows runtime validation remain pending.

[Previous v0.4.3 test branch](https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.4.3).

## v0.5.0 release preparation

The release-branded executable and notes are in this branch. Publication status is represented by GitHub's Latest release link, not by this source branch. Windows runtime and actual SkillEvaluator integration verification remain pending. Test v0.5.1 extension compatibility stays separate.
