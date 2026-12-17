# SkillSentinel

**Current version: [Latest release](https://github.com/Backgroundshell/SkillSentinel/releases/latest)**

[Current Windows launcher](https://github.com/Backgroundshell/SkillSentinel/releases/latest) | [All versions and release history](https://github.com/Backgroundshell/SkillSentinel/releases)

SkillSentinel is a private security scanner for AI agent skills, powered by NVIDIA SkillSpector. Designed for comprehensive threat detection, parallel scanning, contextual analysis, and minimizing false positives and negatives without compromising security or privacy.

## AI development disclosure

SkillSentinel was created using AI under the project owner's direction.

## Status
The original five Windows launchers (v0.1.0 through v0.4.1) are preserved in private GitHub [releases](https://github.com/Backgroundshell/SkillSentinel/releases). Their executable SHA-256 digests match the original builds. The [latest release](https://github.com/Backgroundshell/SkillSentinel/releases/latest) link always follows GitHub's latest non-prerelease designation. Check release notes for testing status; Latest does not imply stable or security-certified. See [RELEASE-MANIFEST.md](RELEASE-MANIFEST.md) for hashes. Historical build source snapshots have not yet been imported.

## Usage (historical v4 workflow)
1. Install Python for Windows with Tkinter and the trusted SkillSpector 2.14.0 engine.
2. Obtain the corresponding original executable from the private Releases page and launch it.
3. Select the skills directory and worker count. Enable full scan for fresh inspection.
4. Start scanning and review the summary, individual JSON reports, logs and additional-review inventory.
5. Treat incomplete inspection as inconclusive. Never execute untrusted skills to test them.

Static scanning is not proof of safety. Historical launchers are unsigned and require Windows verification before distribution.

## Version policy
Preserve original versions, source where recoverable, checksums and test results. Use version tags and private releases where supported. Never rewrite historical releases or commit personal scan reports or credentials.

See [ROADMAP.md](ROADMAP.md), [SECURITY.md](SECURITY.md) and [CHANGELOG.md](CHANGELOG.md).
