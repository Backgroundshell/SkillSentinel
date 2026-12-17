"""Repackage the archived original launcher without running it or embedded skills."""
from pathlib import Path
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'archive/v0.4.1/AI_Skill_Scanner_v4.1_Launcher.exe'
SOURCE = ROOT / 'src/launcher.py'
OUT = ROOT / 'build/SkillSentinel-v0.4.2-test.exe'
assert hashlib.sha256(BASE.read_bytes()).hexdigest() == '64094a0b6d83af18baa6a5cae12d0813665e08c12a11305f75bc04a8d81063cc'
OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(BASE) as old:
    prefix = BASE.read_bytes()[:min(i.header_offset for i in old.infolist())]
    with OUT.open('xb') as f:
        f.write(prefix)
    with zipfile.ZipFile(OUT, 'a', zipfile.ZIP_DEFLATED) as out:
        for name in old.namelist():
            info = old.getinfo(name)
            # Fixed ZIP metadata from the original ensures deterministic repackaging.
            out.writestr(info, SOURCE.read_bytes() if name == '__main__.py' else old.read(name))
with zipfile.ZipFile(OUT) as z:
    assert z.testzip() is None
    compile(z.read('__main__.py'), '__main__.py', 'exec')
print(hashlib.sha256(OUT.read_bytes()).hexdigest(), OUT)
