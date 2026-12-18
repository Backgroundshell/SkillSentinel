# SkillSentinel v0.5.0

- Optional NVIDIA SkillEvaluator offline quality workflow for one authorized local skill (separate trusted installation required).
- Security analysis remains separate; quality is not evidence of safety or live effectiveness.
- Previous improvements: bilingual onboarding, scan ZIP management, report drafts, manual update link and progress reporting.
- 16/16 automated Python tests passed on Linux; evaluator subprocess was mocked. Actual evaluator and Windows GUI/runtime testing are pending. Unsigned Windows launcher requires Python. No live agent evaluation or automatic installation/updates.
- v0.5.1 extension compatibility is not included.

Release executable: [SkillSentinel-v0.5.0.exe](release-builds/SkillSentinel-v0.5.0.exe)

SHA-256: `1359236e7a150952faf0ea56a8e5aec05649755bdd7bff7a0bc5ac0d80098efc`

## Launcher packaging correction
The original launcher can fail with `Failed to find shebang`. The corrected build uses a standalone ZIP with relative archive offsets appended to the launcher. 16 tests passed and the ZIP layout was checked; Windows runtime remains unverified. Prefer [SkillSentinel-v0.5.0-launcher-fix.exe](release-builds/SkillSentinel-v0.5.0-launcher-fix.exe). SHA-256: `0dd995e0ae623ee2f83003992f944bdfc9716a17c0578812f0d2a7bb5906b54c`.
