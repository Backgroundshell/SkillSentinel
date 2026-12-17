# v4.2 (planned)

- SkillSentinel branding and named Windows executable.
- Manage previous scans with deletion confirmation; ZIP completed reports and verify integrity before removing originals.
- Preserve all security checks, findings and logs.
- Detect incomplete coverage; retry resource-limited scans with fewer workers and supported limits.
- Separate severity, confidence and coverage; contextual analysis must not suppress original findings.
- Evaluate independent static analyzers, dependency audits, secret detection and optional local AI.
- Audit hooks, manifests and MCP configuration without executing untrusted skills.
- Benchmark false positives and false negatives using controlled fixtures.
- No telemetry or automatic report uploads; external AI opt-in.
- Preserve historical builds and source where recoverable; verify Windows builds before release.
