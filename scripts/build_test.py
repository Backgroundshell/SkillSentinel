"""Repackage the verified historical Windows launcher, without executing it."""
from pathlib import Path
import hashlib
import io
import struct
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "archive/v0.4.1/AI_Skill_Scanner_v4.1_Launcher.exe"
SOURCE = ROOT / "src/launcher.py"
OUT = ROOT / "build/SkillSentinel-v0.5.2-test.exe"
base = BASE.read_bytes()
if hashlib.sha256(base).hexdigest() != "64094a0b6d83af18baa6a5cae12d0813665e08c12a11305f75bc04a8d81063cc":
    raise ValueError("Unexpected base launcher")
OUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(BASE) as old:
    prefix = base[:min(i.header_offset for i in old.infolist())]
    if not prefix.endswith(b"#!pyw.exe -3\n"):
        raise ValueError("Unexpected launcher shebang")
    # distlib requires a standalone ZIP with relative directory offsets.
    # Appending entries directly to the EXE rewrites those offsets as absolute.
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
        out.writestr(old.getinfo("__main__.py"), SOURCE.read_bytes())
        out.writestr(old.getinfo("DISTLIB-LICENSE.txt"), old.read("DISTLIB-LICENSE.txt"))
        for name, content in (
            ("LICENSE", (ROOT / "LICENSE").read_bytes()),
            ("README.txt", b"SkillSentinel v0.5.2 TEST. Run the PowerShell installer first; Python is required. Windows runtime verification is pending. Source: https://github.com/Backgroundshell/SkillSentinel/tree/test/v0.5.2\n"),
        ):
            info = zipfile.ZipInfo(name, (2026, 12, 18, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            out.writestr(info, content)
    payload = buffer.getvalue()
    end = payload.rfind(b"PK\x05\x06")
    if end < 0:
        raise ValueError("Missing ZIP directory")
    size, offset = struct.unpack_from("<II", payload, end + 12)
    if end - size - offset != 0:
        raise ValueError("ZIP must use its own relative offsets")
    with OUT.open("xb") as f:
        f.write(prefix)
        f.write(payload)
# Check launcher-compatible boundaries, not only Python's tolerant ZIP reader.
data = OUT.read_bytes()
end = data.rfind(b"PK\x05\x06")
size, offset = struct.unpack_from("<II", data, end + 12)
start = end - size - offset
if start != len(prefix) or data[start:start+4] != b"PK\x03\x04" or not data[:start].endswith(b"#!pyw.exe -3\n"):
    raise ValueError("Invalid launcher/archive layout")
with zipfile.ZipFile(OUT) as z:
    if z.testzip() is not None or z.read("__main__.py") != SOURCE.read_bytes():
        raise ValueError("Artifact verification failed")
    if set(z.namelist()) != {"__main__.py", "DISTLIB-LICENSE.txt", "LICENSE", "README.txt"}:
        raise ValueError("Unexpected archive contents")
print(hashlib.sha256(OUT.read_bytes()).hexdigest(), OUT.name)
