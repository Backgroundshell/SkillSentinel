# Changelog

**English** | [Українська](CHANGELOG.uk.md)

## Repository initialization
All five historical executables archived and published as releases (originally prereleases). Original asset hashes verified; historical source recovery and full Windows test coverage remain pending.

## Historical versions
- v0.1.0: initial folder scanner; Windows report-output incompatibility.
- v0.2.0: stdout report capture workaround.
- v0.3.0: folder fingerprint deduplication and additional-review inventory.
- v0.4.0: parallel workers, progress and ETA.
- v0.4.1: UI refinements, worker dropdown and log access.
- v0.4.2: test candidate on the separate development branch; Windows validation pending. See ROADMAP.md.

## v0.4.3 test candidate
- Bilingual in-app onboarding, two-row controls, local editable report drafts with conservative statuses, and a manual release-page update option.
- Legacy embedded skill and named-build helper removed from the new candidate; historical artifacts unchanged.
- Ten focused tests passed on Linux; Windows runtime validation pending. Not a published release.

## v0.5.0 test candidate
- Optional NVIDIA SkillEvaluator offline quality-check integration for a single authorized skill folder and a separately installed trusted evaluator. Local reports are separate from security findings.
- No live agent evaluations, model calls, automatic dependency installation or publication.
- 16 focused Python tests passed on Linux; CLI/Windows runtime validation pending.

## v0.5.1 test candidate
- Local Codex / Claude / portable extension manifest inventory and separate metadata report; no activation, no runtime compatibility guarantee.
- 21 unit tests passed; actual compatibility and Windows runtime pending.

## v0.5.2 test candidate
- Reviewed-source PowerShell installer, official pinned and SHA-256-verified NVIDIA wheels, separate versioned environments, desktop shortcut, Check/Repair modes and bilingual guides. Optional EXE with corrected relative ZIP offsets; not a standalone installer. 22 Python unit tests passed; PowerShell and Windows runtime unverified.
