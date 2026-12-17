# v4.2 (planned)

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
