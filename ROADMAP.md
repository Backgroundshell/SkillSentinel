# v4.2 (planned)

**English** | [Українська](ROADMAP.uk.md)

- SkillSentinel branding and named Windows executable.
- Manage previous scans with deletion confirmation; ZIP completed reports and verify integrity before removing originals.
- Preserve all security checks, findings and logs.
- Detect incomplete coverage; retry resource-limited scans with fewer workers and supported limits.
- Separate severity, confidence and coverage; contextual analysis must not suppress original findings.
- Evaluate independent static analyzers, dependency audits, secret detection.
- Audit hooks, manifests and MCP configuration without executing untrusted skills.
- Benchmark false positives and false negatives using controlled fixtures.
- No telemetry or automatic report uploads.
- Preserve historical builds and source where recoverable; verify Windows builds before release.

## Optional AI integration — proposal only (unconfirmed)

**Status: Under consideration. Not approved, implemented, or committed to any release version.**

- Evaluate optional user-configured local AI models and external AI APIs for secondary code review alongside NVIDIA SkillSpector.
- Keep original static-analysis findings intact; present AI observations separately and treat them as advisory.
- Disable AI by default; require explicit opt-in before transmitting source content to an external provider.
- Clearly communicate third-party privacy policies, data retention, potential API costs, and model limitations.
- Protect API credentials and exclude them from logs, reports, and version control.
- Evaluate accuracy against controlled fixtures before considering release.
- Document user responsibility for selecting models and providers and independently reviewing their outputs.

See [README.md](README.md) for the proposed integration and limitations.


## Broader NVIDIA SkillEvaluator integration — exploratory proposal (unconfirmed)

**Status: Beyond the v0.5.0 quality-only candidate, under consideration only. No further implementation or release commitment.**

Investigate NVIDIA's skill evaluation tooling as a possible optional add-on or separate evaluation module alongside SkillSpector. First verify the tool's identity, functionality, requirements, license, privacy implications and whether its results provide useful complementary evidence. Evaluate its reliability on controlled, benign test fixtures before deciding whether integration is worthwhile. The evaluation must not replace existing security checks or be interpreted as proof of safety. No broader integration is approved until the project owner reviews the findings.

## v0.4.3 — planned

- Improve usability with clearer interface labels, explanations of scan modes and results, and a concise first-run guide in English and Ukrainian.
- Investigate an optional **Report a skill** action from scan results. Prepare a local report draft with the relevant finding summary and sanitized diagnostic details. Let the user review and edit it, verify the intended repository and choose an appropriate GitHub reporting channel; sensitive security findings should be disclosed privately to maintainers. Do not automatically publish findings, upload raw source code or full logs, or include credentials, personal paths or secrets. Require the user's explicit approval before any sharing.

## v0.5.0 — optional quality evaluation candidate

The offline quality-only wrapper is implemented on the test branch. Confirm actual CLI and Windows behavior before stable release. Live agent evaluation, harness/overlap checks and any external AI remain separate unapproved proposals.

## v0.5.1 — extension compatibility

Initial local manifest inventory implemented. Deeper compatibility, archive handling and real-world verification remain planned. See TESTING.md.

## v0.5.2 — PowerShell setup
Source-based installer implemented in the test branch. Windows acceptance and transitive dependency lock/audit remain pending; portable package/standalone installer remain future proposals.
