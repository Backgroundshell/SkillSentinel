# SkillSentinel v0.5.2 — developer and acceptance testing

[Українська](TESTING.uk.md) | English

**Test branch, not published.** See [installation](INSTALLATION.md). Prior v0.5.1 implementation details and checks are preserved in [its test documentation](https://github.com/Backgroundshell/SkillSentinel/blob/test/v0.5.1/TESTING.md).

## Setup-specific acceptance
- [ ] Review installer source, release-wheel checksums and licensing.
- [ ] Fresh Windows 11 standard user: setup with Python 3.13 already installed.
- [ ] Python absent: decline installation and verify no environments created; retry and confirm user-scope installation.
- [ ] Validate shortcut, first launch and version branding; no historical launcher error.
- [ ] Run Check; run Repair, then Check again.
- [ ] Verify a benign, owned skill can be reviewed using each installed engine separately.
- [ ] Verify v0.5.0/v0.5.1 reports and installations remain intact.
- [ ] Check interrupted downloads, hash mismatch, missing wheel and dependency failure; failures must not be reported as success.

22 Python unit tests passed on Linux, including a new versioned environment separation test. The actual PowerShell script and dependency installation have not been executed or syntax-parsed on Windows. Do not mark the candidate verified until the checklist passes. The optional EXE was built using relative ZIP offsets; ZIP integrity, entry point and shebang layout were checked. It is not a standalone bundle.

Optional test launcher: [SkillSentinel-v0.5.2-test.exe](test-builds/SkillSentinel-v0.5.2-test.exe). Run setup first; the launcher requires installed Python and the two NVIDIA environments. Prefer the desktop shortcut if the launcher fails. Windows launch remains unverified. SHA-256: `cb440eb057353d755b673ee047e61fc5de2882114402cc3800f6540699bcb868`.

- [ ] Launch the optional EXE after setup on Windows; verify it opens without the shebang error.
