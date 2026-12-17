# SkillSentinel v0.4.2 — test candidate 1

Not published as a GitHub Release. Main and Latest v0.4.1 are unchanged.

## Windows testing

Use [SkillSentinel-v0.4.2-test.exe](test-builds/SkillSentinel-v0.4.2-test.exe) from this branch. SHA-256: `1a979c13209c98f151136604a0bcb681d6b36e1883ad5af5145967286d7a5396`.

This is the original Python-based launcher format, not a newly compiled standalone executable. Existing SkillSpector 2.14.0 installation is reused; if absent, use Install SkillSpector. Test on a trusted sample first. Test report storage is isolated in `bulk-reports-test-0.4.2`, leaving legacy reports untouched. Completed bulk runs generate verified ZIPs; Manage scans opens and deletes selected completed test ZIPs after explicit confirmation. Session logs and incomplete runs are retained separately. The coverage CSV separately records inspection completeness and scanner-reported risk; original findings remain intact. Missing coverage remains unknown; incomplete reports are not eligible for duplicate reuse.

## Verification

Six local unit tests passed (ZIP integrity, collision protection, missing summary, symlink rejection, archive scope, independent coverage). Python syntax and embedded ZIP integrity passed. Windows GUI and end-to-end scan testing pending. Run developer tests from root: `PYTHONPATH=src python -m unittest discover -s tests -v`. Rebuild on a fresh checkout with `python scripts/build_test.py`.

## Not yet implemented

Automatic resource-limited rescans, contextual AI, independent analyzers, and expanded dependency, hook and MCP audits are planned. Full false-positive/negative benchmarking and Windows standalone build remain pending. A clean static report does not prove safety.

Do not promote to Latest until reviewed and approved by the owner.
