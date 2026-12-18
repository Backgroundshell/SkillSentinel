# SkillSentinel v0.5.2 TEST — Windows installation

[Українська](INSTALLATION.uk.md) | English

## Before installing
- Use a normal Windows account. Internet access is needed for setup; scans are not configured to use external AI APIs.
- Review the [source](https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.5.2), the installer, and applicable [license](LICENSE) and NVIDIA dependency notices. This is a test candidate, not an independently verified Windows build.
- Download the [branch source ZIP](https://github.com/Backgroundshell/SkillSentinel/archive/refs/heads/test/v0.5.2.zip) and extract it. Open PowerShell in the extracted folder containing `Install-SkillSentinel.ps1` and `src`. Do not run downloaded scripts blindly. If your organization's execution policy blocks it, ask your administrator; this guide does not change policy.

## Install

```powershell
Clear-Host
.\Install-SkillSentinel.ps1
```

Confirm setup. If Python 3.12/3.13 with Tkinter is missing, setup asks separately before invoking Windows Package Manager to install Python 3.13 for the current user. If it cannot detect Python after installation, reopen PowerShell and retry. Alternatively install Python from [python.org](https://www.python.org/downloads/windows/) with Tcl/Tk support.

Setup downloads the official pinned NVIDIA release wheels and compares their SHA-256 digests before delegating dependency installation to pip with wheel-only packages from PyPI. It installs SkillSpector 2.14.0 and lightweight SkillEvaluator 1.5.0 into separate user-local virtual environments; no live-agent extras or external AI providers are configured. It then copies the reviewed launcher, verifies installed package versions, CLI version checks and dependency consistency, and creates the desktop shortcut **SkillSentinel v0.5.2 TEST**. No downloads run when you launch the shortcut. Python's windowed interpreter runs the source directly, rather than the historical self-extracting launcher.

## Check or repair

```powershell
.\Install-SkillSentinel.ps1 -Mode Check
```

```powershell
.\Install-SkillSentinel.ps1 -Mode Repair
```

Check verifies local package metadata and dependency consistency without installing. Repair asks permission and reinstalls pinned wheels and their dependencies in the version-specific environments. If a dependency has no compatible wheel or a CLI version check fails, setup stops and reports the error. It does not erase existing scan reports or other versions. Repair is not transactional; retry after resolving errors.

## Verification and limitations

- 22 Python tests passed on Linux; the actual PowerShell installer, Windows shortcut, NVIDIA wheels and Windows runtime have not been tested end-to-end.
- NVIDIA documents Windows SkillEvaluator installation as untested. Quality checks do not prove security or compatibility.
- The two top-level wheels are pinned and verified against GitHub release digests; transitive dependencies are selected by pip and not fully hash-locked.
- This is an unsigned source-based test installation. Installation is online; no automatic update or skill activation. The wrapper is not a network sandbox.
- [SkillSpector v2.14.0](https://github.com/NVIDIA/SkillSpector/releases/tag/v2.14.0) and [SkillEvaluator v1.5.0](https://github.com/NVIDIA/SkillEvaluator/releases/tag/v1.5.0).

Optional test launcher: [SkillSentinel-v0.5.2-test.exe](test-builds/SkillSentinel-v0.5.2-test.exe). Run setup first; the launcher requires installed Python and the two NVIDIA environments. Prefer the desktop shortcut if the launcher fails. Windows launch remains unverified. SHA-256: `cb440eb057353d755b673ee047e61fc5de2882114402cc3800f6540699bcb868`.
