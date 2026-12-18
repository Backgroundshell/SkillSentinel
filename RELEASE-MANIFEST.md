# Historical release manifest

**English** | [Українська](RELEASE-MANIFEST.uk.md)

These are the original historical launcher artifacts, mapped to SkillSentinel's semantic versioning. The files passed PE header and embedded ZIP integrity checks. They have not been independently security-certified or fully retested on Windows. All five [GitHub releases](https://github.com/Backgroundshell/SkillSentinel/releases) have been published; each asset digest was verified against this manifest. v0.4.1 is marked as Latest for sidebar visibility; the older four retain prerelease status.

| Tag | Original filename | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| v0.1.0 | SkillSpector_Folder_Scanner.exe | 123837 | `1a4c672e9cacc6380df7eb70940c2ce6cefcd3db9290b4ee1793eb0954808cf7` |
| v0.2.0 | SkillSpector_Folder_Scanner_v2.exe | 124597 | `a581a90bcbe8c3dc3a9b39eb9219d0b8f31f1c4b0ecf49d677ff0b42be533f71` |
| v0.3.0 | SkillSpector_Folder_Scanner_v3.exe | 127742 | `a99cbd4c9c92e43ff3bb17242bbd4be7ea42e4dc7da3c9783ef95c5f8619f3d0` |
| v0.4.0 | AI_Skill_Scanner_v4_Launcher.exe | 131751 | `ff986f762309bc417d15ef7d3d4ccf916dcbe7f4738770652f5f4ed749ad62c3` |
| v0.4.1 | AI_Skill_Scanner_v4.1_Launcher.exe | 131965 | `64094a0b6d83af18baa6a5cae12d0813665e08c12a11305f75bc04a8d81063cc` |

## Release notes

- **v0.1.0:** Initial folder scanning launcher; known historical report-output compatibility problems.
- **v0.2.0:** Report capture workaround.
- **v0.3.0:** Exact-content deduplication and additional review inventory.
- **v0.4.0:** Parallel scanning, worker activity and progress. A historical user scan completed, but some inspections were incomplete.
- **v0.4.1:** Read-only worker dropdown, dynamic ETA, operation-log viewing, removed animated activity indicator and GUI build button. Windows GUI validation pending.

Use original executable names so archived artifacts remain identifiable. Never execute untrusted skills or treat clean static analysis as a safety guarantee. Historical source and executable association must be documented separately. Do not attach personal scan reports or secrets.
