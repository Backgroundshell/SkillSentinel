"""One-file Windows GUI entry point for the optional SkillSpector setup."""
import os
import sys
import shutil
import subprocess
import threading
import queue
import tempfile
import importlib.metadata
import zipfile
import time
from pathlib import Path

VERSION = "2.14.0"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

def app_file():
    return Path(sys.argv[0]).resolve()

def install_paths():
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise RuntimeError("LOCALAPPDATA is unavailable. Use your normal Windows account.")
    root = Path(local) / "AIWorkflow" / "SkillSpector"
    env = root / "setup-v0.5.2" / ("skillspector-" + VERSION)
    return root, env, env / "Scripts" / "python.exe", env / "Scripts" / "skillspector.exe"

def evaluator_paths():
    root, _, _, _ = install_paths()
    env = root / "setup-v0.5.2" / "skillevaluator-1.5.0"
    return env / "Scripts" / "python.exe", env / "Scripts" / "skillevaluator.exe"

def run(args, emit, quiet=False):
    """Run only the explicitly selected installer/scanner command; no shell."""
    args = [str(x) for x in args]
    if not quiet:
        emit("> " + subprocess.list2cmdline(args) + "\n")
    with subprocess.Popen(args, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding="utf-8", errors="replace",
                          creationflags=NO_WINDOW) as p:
        assert p.stdout is not None
        for line in p.stdout:
            if not quiet:
                emit(line)
        return p.wait()

def probe(args):
    try:
        return run(args, lambda _: None, quiet=True) == 0
    except OSError:
        return False

def installed_ok(py, scanner):
    if not py.is_file() or not scanner.is_file():
        return False
    check = "import importlib.metadata as m,sys; sys.exit(0 if m.version('skillspector')=='" + VERSION + "' else 1)"
    return probe([py, "-I", "-c", check])

def choose_python():
    check = "import sys; sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) else 1)"
    py = shutil.which("py.exe")
    if py:
        for version in ("-3.13", "-3.12"):
            if probe([py, version, "-c", check]):
                return [py, version]
    # The GUI runs under Pythonw; its console sibling can run subprocesses.
    current = Path(sys.executable).with_name("python.exe")
    if not getattr(sys, "frozen", False) and current.is_file() and probe([current, "-I", "-c", check]):
        return [str(current)]
    path_py = shutil.which("python.exe")
    if path_py and probe([path_py, "-I", "-c", check]):
        return [path_py]
    return None

def install(emit):
    root, env, py, scanner = install_paths()
    root.mkdir(parents=True, exist_ok=True)
    if not py.exists():
        emit("Creating an isolated per-user Python environment.\n")
        base = choose_python()
        if base:
            status = run(base + ["-m", "venv", env], emit)
        else:
            uv = shutil.which("uv.exe")
            if not uv:
                raise RuntimeError("Install Python 3.12 or 3.13 from https://www.python.org/downloads/windows/ or uv from https://docs.astral.sh/uv/, then retry.")
            status = run([uv, "venv", "--seed", "--python", "3.13", env], emit)
        if status != 0:
            raise RuntimeError("Virtual environment creation failed. Existing files were not deleted.")
    check = "import sys; sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and sys.prefix != sys.base_prefix else 1)"
    if not probe([py, "-I", "-c", check]):
        raise RuntimeError("The existing environment is not a supported isolated Python 3.12/3.13 environment.")
    emit("Installing the official, pinned PyPI package. Internet access is required.\n")
    code = run([py, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                "--no-input", "install", "--index-url", "https://pypi.org/simple",
                "skillspector==" + VERSION], emit)
    if code or not installed_ok(py, scanner):
        raise RuntimeError("SkillSpector did not install or validate successfully.")
    if run([scanner, "--version"], emit):
        raise RuntimeError("SkillSpector version check failed.")
    emit("\nSetup finished. No agent skill or MCP configuration was installed.\n")
    return "SkillSpector installed"

def scan(target, emit):
    _, _, py, scanner = install_paths()
    if not installed_ok(py, scanner):
        raise RuntimeError("Run the v0.5.2 PowerShell setup or repair mode first.")
    def inspect(path):
        emit("Static analysis only; reviewing a user-selected local skill.\n")
        result = run([scanner, "scan", path, "--no-llm",
                      "--fail-on-incomplete", "--fail-on-findings"], emit)
        emit("\nScan exit code: " + str(result) + "\n")
        if result == 0:
            emit("Strict scan gates did not trigger. Review the report anyway; static analysis cannot prove a skill safe.\n")
            return "Scan completed - review report"
        emit("Do not automatically install the skill. Review findings, incomplete coverage or errors.\n")
        return "Review required (exit " + str(result) + ")"
    if target is None:
        raise ValueError("Select a local skill file.")
    path = Path(target)
    if not path.is_file() or not (path.suffix.lower() == ".zip" or path.name.lower() == "skill.md"):
        raise RuntimeError("Choose a local skill ZIP or SKILL.md file.")
    return inspect(path)

REPORTS_DIR = "bulk-reports-test-0.5.2"
APP_VERSION = "0.5.2"
MAX_ZIP_BYTES = 100 * 1024 * 1024
MAX_ZIP_ENTRIES = 10000
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "bulk-reports", "bulk-reports-test-0.4.2", "bulk-reports-test-0.4.3", "bulk-reports-test-0.5.0", "bulk-reports-test-0.5.1", "bulk-reports-test-0.5.2", "quality-checks", "extension-checks"}

def desktop_ai():
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                value, _ = winreg.QueryValueEx(key, "Desktop")
                return Path(os.path.expandvars(value)) / "AI"
        except OSError:
            pass
    return Path.home() / "Desktop" / "AI"

def is_link(path):
    # Avoid following external directory junctions and symlinks.
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()

def alternate_manifest(path):
    # Only recognize explicitly named skill variants with a minimal YAML header.
    try:
        with path.open("rb") as f:
            head = f.read(16384).decode("utf-8-sig", "replace")
        if not head.startswith("---"):
            return False
        header = head.split("\n---", 1)[0].splitlines()
        return any(x.startswith("name:") for x in header) and any(x.startswith("description:") for x in header)
    except OSError:
        return False

def discover_skills(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select a folder, not a file.")
    targets, notes, additional = [], [], []
    def walk_error(exc):
        notes.append(f"Could not inspect: {exc}")
    for base, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        here = Path(base)
        for dirname in list(dirs):
            candidate = here / dirname
            if dirname.lower() in SKIP_DIRS or is_link(candidate):
                notes.append(f"Excluded directory (dependency/cache/link): {candidate}")
                dirs.remove(dirname)
        regular = []
        for name in sorted(files, key=str.casefold):
            path = here / name
            if is_link(path):
                notes.append(f"Excluded linked file: {path}")
            else:
                regular.append(path)
        # One scan per directory containing a canonical manifest.
        if any(p.name.casefold() == "skill.md" for p in regular):
            targets.append(("Skill folder", here, 1))
        for path in regular:
            flag = review_kind(path)
            if flag:
                additional.append((str(path), flag))
            lower = path.name.casefold()
            if lower.startswith("skill-") and lower.endswith(".md") and alternate_manifest(path):
                targets.append(("Variant manifest (file only)", path, 1))
            elif lower.endswith(".zip"):
                # Inspect the directory index only; never extract archives ourselves.
                try:
                    if path.stat().st_size > MAX_ZIP_BYTES:
                        notes.append(f"ZIP not inspected (over 100 MiB): {path}")
                        continue
                    with zipfile.ZipFile(path) as archive:
                        entries = archive.infolist()
                        if len(entries) > MAX_ZIP_ENTRIES:
                            notes.append(f"ZIP not inspected (over 10,000 entries): {path}")
                            continue
                        manifests = sum(
                            not i.is_dir() and i.filename.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].casefold() == "skill.md"
                            for i in entries
                        )
                    if manifests:
                        targets.append(("Skill ZIP", path, manifests))
                except (OSError, zipfile.BadZipFile, NotImplementedError) as exc:
                    notes.append(f"ZIP not inspected: {path}: {exc}")
    targets.sort(key=lambda t: (str(t[1]).casefold(), t[0]))
    return targets, notes, additional

# Fingerprinting limits only affect deduplication, never the downstream scan.
FINGERPRINT_BYTES = 512 * 1024 * 1024
FINGERPRINT_FILES = 20000

def review_kind(path):
    name = path.name.casefold()
    parent = path.parent.name.casefold()
    if name in {".mcp.json", "mcp.json", "mcp.yaml", "mcp.yml", "mcp.toml", "mcp.config.json"}:
        return "MCP configuration: review permissions and remote tools"
    if parent == "hooks" or name in {"hooks.json", "hooks.yaml", "hooks.yml"}:
        return "Plugin hook: review execution behavior separately"
    if (name in {"plugin.json", "marketplace.json"} and
            parent in {".claude-plugin", ".codex-plugin", ".cursor-plugin", ".agents/plugins", ".pi"}):
        return "Plugin manifest: review installation scope and capabilities"
    if name == "config.toml" and parent == ".codex":
        return "Agent configuration: review permissions separately"
    if name in {"package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
                "pyproject.toml", "uv.lock", "pipfile", "pipfile.lock", "cargo.toml",
                "cargo.lock", "go.mod", "go.sum", "gemfile", "gemfile.lock"} or (
                name.startswith("requirements") and name.endswith(".txt")):
        return "Dependency manifest: review packages and installation scripts"
    return None

def fingerprint_target(kind, path):
    """Fingerprint every regular file and relative name; fail open to scanning,
    not to an approval, if any tree entry is unreadable, linked or too large."""
    import hashlib
    import stat
    digest = hashlib.sha256()
    digest.update(b"skill-tree-v3\0" + kind.encode("utf-8") + b"\0")
    bytes_read = 0
    file_count = 0
    def add_field(value):
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    def add_file(file, relative):
        nonlocal bytes_read, file_count
        if is_link(file):
            raise ValueError(f"Linked file: {file}")
        before = file.stat()
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"Non-regular file: {file}")
        file_count += 1
        if file_count > FINGERPRINT_FILES or bytes_read + before.st_size > FINGERPRINT_BYTES:
            raise ValueError("Fingerprint resource limit reached")
        file_digest = hashlib.sha256()
        size = 0
        with file.open("rb") as stream:
            while True:
                block = stream.read(1024 * 1024)
                if not block:
                    break
                size += len(block)
                bytes_read += len(block)
                if bytes_read > FINGERPRINT_BYTES:
                    raise ValueError("Fingerprint byte limit reached")
                file_digest.update(block)
        after = file.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or size != before.st_size:
            raise ValueError(f"File changed while fingerprinting: {file}")
        digest.update(b"F")
        add_field(relative.encode("utf-8", "surrogatepass"))
        add_field(file_digest.digest())
    try:
        if is_link(path):
            raise ValueError("Target is linked")
        if kind == "Skill folder":
            def onerror(exc):
                raise exc
            for base, dirs, files in os.walk(path, followlinks=False, onerror=onerror):
                here = Path(base)
                dirs.sort(key=lambda x: (x.casefold(), x))
                files.sort(key=lambda x: (x.casefold(), x))
                for dirname in dirs:
                    child = here / dirname
                    if is_link(child):
                        raise ValueError(f"Linked directory: {child}")
                    digest.update(b"D")
                    add_field(child.relative_to(path).as_posix().encode("utf-8", "surrogatepass"))
                for filename in files:
                    child = here / filename
                    add_file(child, child.relative_to(path).as_posix())
        else:
            # Include the filename: a differently named manifest can have
            # different scanner semantics even when its bytes are identical.
            add_file(path, path.name)
        return digest.hexdigest(), ""
    except (OSError, ValueError, UnicodeError) as exc:
        return "", str(exc)

def build_precheck(items, progress):
    first_by_hash = {}
    plan = []
    for index, (kind, path, manifests) in enumerate(items, 1):
        progress("Pre-check", index - 1, len(items), path.name)
        fingerprint, note = fingerprint_target(kind, path)
        key = (kind, fingerprint) if fingerprint and kind == "Skill folder" else None
        first = first_by_hash.get(key) if key else None
        if first is None and key:
            first_by_hash[key] = index
        plan.append({"number": index, "kind": kind, "path": path, "manifest_count": manifests,
                     "fingerprint": fingerprint, "candidate": first,
                     "note": note or ("Exact content matches earlier target" if first else "Scan normally")})
        progress("Pre-check", index, len(items), path.name)
    return plan



def report_root():
    root, _, _, _ = install_paths()
    return root / REPORTS_DIR

def extension_inventory(folder):
    """Recognize local plugin metadata only, without invoking or loading a plugin."""
    import json
    root = Path(folder)
    if not root.is_dir() or any(is_link(p) for p in (root, *root.parents)):
        raise ValueError("Choose a local, non-linked plugin folder.")
    root = root.resolve()
    manifest_paths = (("portable", "plugin.json"),
                      ("codex", ".codex-plugin/plugin.json"),
                      ("claude", ".claude-plugin/plugin.json"))
    config_paths = (("portable MCP", "mcp.json"), ("MCP", ".mcp.json"),
                    ("Codex app", ".app.json"), ("hooks", "hooks/hooks.json"))
    def parse_fixed(relative):
        current = root
        for part in Path(relative).parts:
            current = current / part
            if is_link(current):
                return "linked; not read", None
        if not current.exists():
            return "absent", None
        if not current.is_file() or current.stat().st_size > 256 * 1024:
            return "unsupported size or type", None
        try:
            with current.open("rb") as stream:
                raw = stream.read(256 * 1024 + 1)
            if len(raw) > 256 * 1024:
                return "oversized; not read", None
            value = json.loads(raw.decode("utf-8-sig"))
            if not isinstance(value, dict):
                return "JSON object required", None
            return "JSON object readable", value
        except (OSError, UnicodeError, ValueError, RecursionError):
            return "unreadable or invalid JSON", None
    manifests = {}
    configs = {}
    for kind, relative in manifest_paths:
        status, value = parse_fixed(relative)
        if value is not None and not (isinstance(value.get("name"), str) and value["name"].strip()):
            status = "readable; missing non-empty name"
        manifests[kind] = status
    for kind, relative in config_paths:
        status, _ = parse_fixed(relative)
        configs[kind] = status
    return {"check": "local extension metadata inventory only",
        "manifests": manifests, "configuration_files": configs,
        "compatibility": "not established", "security": "not evaluated by this check",
        "notes": "No manifest-controlled path, command, hook, connector or MCP server is loaded."}


def inspect_extension(folder, emit):
    import json
    result = extension_inventory(folder)
    base = report_root() / "extension-checks"
    base.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="extension-", dir=base))
    (output / "extension-metadata.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    emit("Extension metadata only; no plugin activated.\n")
    for kind, status in result["manifests"].items():
        emit(f"{kind}: {status}\n")
    emit(f"Separate local metadata report: {output}\n")
    return "Metadata report created — inspect skills separately; compatibility and safety not established."


def quality_check_plan(executable, skill, reports):
    """Validate a manually selected installed evaluator and a single owned skill."""
    executable, skill, reports = map(Path, (executable, skill, reports))
    if executable.name.lower() != "skillevaluator.exe" or not executable.is_file():
        raise ValueError("Select the installed, trusted skillevaluator.exe.")
    if not skill.is_dir() or not (skill / "SKILL.md").is_file():
        raise ValueError("Select one skill folder containing SKILL.md.")
    for path in (executable, skill, reports):
        if any(is_link(part) for part in (path, *path.parents) if part.exists()):
            raise ValueError("Linked paths are not supported for quality checks.")
    executable, skill, reports = (p.resolve() for p in (executable, skill, reports))
    if executable.is_relative_to(skill) or reports.is_relative_to(skill) or skill.is_relative_to(reports):
        raise ValueError("The installed evaluator and separate report location cannot overlap the skill.")
    count = size = 0
    for root, dirs, files in os.walk(skill, followlinks=False):
        for name in dirs + files:
            path = Path(root) / name
            count += 1
            if count > 10000 or is_link(path):
                raise ValueError("Quality check requires a bounded skill tree without links.")
            if path.is_file():
                size += path.stat().st_size
                if size > 100 * 1024 * 1024:
                    raise ValueError("Skill exceeds the 100 MiB local quality-check limit.")
            elif not path.is_dir():
                raise ValueError("Unsupported special file in skill folder.")
    return executable, skill, reports


def run_quality_check(executable, skill, emit):
    """Run only the offline quality stage using an explicitly selected trusted CLI."""
    executable, skill, reports = quality_check_plan(executable, skill, report_root() / "quality-checks")
    reports.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="quality-", dir=reports))
    args = [str(executable), "quality-check", str(skill), "-r", "cli", "-r", "json", "-o", str(output)]
    emit("Running offline quality check only. No live agent, skill activation, or model calls requested.\n")
    emit("Local quality report: " + str(output) + "\n")
    try:
        # Keep the working directory outside the skill, and never invoke its scripts.
        with (output / "evaluator.log").open("xb") as log:
            result = subprocess.run(args, cwd=output, stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, shell=False, timeout=120,
                creationflags=NO_WINDOW, check=False)
    except subprocess.TimeoutExpired:
        return "Quality check timed out — partial local output; not verified."
    report = output / "skillevaluator-quality.json"
    if result.returncode != 0 or not report.is_file() or is_link(report):
        return "Quality check not verified — inspect the separate local report and log."
    return "Quality report created — quality only; security and effectiveness are not established."


def report_snapshot(folder):
    """Record real directories and regular files only; never follow links."""
    import hashlib
    import stat
    if is_link(folder) or not folder.is_dir():
        raise ValueError("Not a regular report directory")
    entries = {}
    def walk(directory):
        for path in sorted(directory.iterdir()):
            if is_link(path):
                raise ValueError("Report contains a link; original retained")
            mode = path.stat(follow_symlinks=False).st_mode
            name = path.relative_to(folder).as_posix()
            if stat.S_ISDIR(mode):
                entries[name + "/"] = None
                walk(path)
            elif stat.S_ISREG(mode):
                with path.open("rb") as f:
                    entries[name] = hashlib.file_digest(f, "sha256").hexdigest()
            else:
                raise ValueError("Report contains a special file; original retained")
    walk(folder)
    return entries


def archive_report(folder):
    """Publish a verified, non-overwriting ZIP before deleting report contents."""
    import hashlib
    folder = Path(folder)
    root = folder.parent
    archive = root / (folder.name + ".zip")
    snapshot = report_snapshot(folder)
    if not snapshot or "summary.txt" not in snapshot or "summary.csv" not in snapshot:
        raise ValueError("Incomplete report directory; original retained")
    fd, filename = tempfile.mkstemp(prefix=".report-", suffix=".tmp", dir=root)
    os.close(fd)
    temporary = Path(filename)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as z:
            for name in snapshot:
                z.write(folder / name, name)
        with zipfile.ZipFile(temporary) as z:
            if set(z.namelist()) != set(snapshot) or z.testzip() is not None:
                raise ValueError("Archive integrity check failed; original retained")
            for name, digest in snapshot.items():
                if digest is not None:
                    with z.open(name) as f:
                        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                            raise ValueError("Archive content mismatch; original retained")
        if report_snapshot(folder) != snapshot:
            raise ValueError("Report changed during archiving; original retained")
        # Exclusive publication on the same filesystem; no preexisting archive overwritten.
        os.link(temporary, archive)
        shutil.rmtree(folder)
        return archive
    finally:
        temporary.unlink(missing_ok=True)


def coverage_summary(report_dir, outcomes):
    """Separate coverage from risk; preserve all raw findings and scan gates."""
    import csv
    import json
    from collections import Counter
    counts = Counter()
    fields = ["number", "target", "severity", "score", "coverage_status", "coverage_percent", "reason_codes", "independently_scanned"]
    with (report_dir / "coverage.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for outcome in outcomes:
            row = {"number": outcome["number"], "target": outcome["target"], "coverage_status": "unknown", "independently_scanned": not bool(outcome["duplicate_of"])}
            if outcome["duplicate_of"]:
                row["coverage_status"] = "duplicate-not-independent"
            elif outcome["report"]:
                try:
                    name = Path(outcome["report"]).name
                    data = json.loads((report_dir / name).read_text(encoding="utf-8-sig"))
                    assess = data.get("risk_assessment", {})
                    coverage = data.get("analysis_completeness", {})
                    row.update(severity=assess.get("severity", ""), score=assess.get("score", ""), coverage_percent=coverage.get("coverage_percent", ""))
                    state = coverage.get("status")
                    if data.get("execution_successful") is not True:
                        row["coverage_status"] = "unknown"
                    elif coverage.get("is_complete") is False:
                        row["coverage_status"] = "partial"
                    elif coverage.get("is_complete") is True and state in ("complete", "complete_with_caveats"):
                        row["coverage_status"] = state
                    row["reason_codes"] = "; ".join(sorted({str(e.get("reason_code", "unknown")) for e in coverage.get("ledger_exceptions", []) if isinstance(e, dict)}))
                except (OSError, ValueError, TypeError, AttributeError):
                    row["coverage_status"] = "unknown"
            counts[row["coverage_status"]] += 1
            writer.writerow(row)
    return counts


def managed_reports(root):
    import re
    if not root.is_dir() or is_link(root):
        return []
    pattern = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9]{6}\.zip")
    return sorted((p for p in root.iterdir() if pattern.fullmatch(p.name) and not is_link(p) and p.is_file()), reverse=True)


def report_draft_rows(archive):
    """Read only the batch summary; never extract the ZIP or read source/log contents."""
    import csv
    import io
    maximum = 4 * 1024 * 1024
    with zipfile.ZipFile(archive) as z:
        matches = [i for i in z.infolist() if i.filename == "summary.csv"]
        if len(matches) != 1 or matches[0].is_dir() or matches[0].file_size > maximum:
            raise ValueError("Missing, ambiguous or oversized summary.csv")
        with z.open(matches[0]) as stream:
            data = stream.read(maximum + 1)
        if len(data) > maximum:
            raise ValueError("Summary exceeds the supported size")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if not {"number", "target", "exit_code", "duplicate_of"}.issubset(reader.fieldnames or []):
        raise ValueError("Summary format is unsupported")
    rows = []
    for row in reader:
        if len(rows) >= 5000:
            raise ValueError("Too many results for this draft viewer")
        number = row.get("number", "") or ""
        if not number.isascii() or not number.isdecimal() or len(number) > 8:
            continue
        target = row.get("target", "") or ""
        # Target path is visible locally only; never included in the exported draft.
        code = row.get("exit_code", "")
        if row.get("duplicate_of"):
            status = "Duplicate; no independent inspection"
        elif code == "1":
            status = "Findings or incomplete inspection; manual review required"
        elif code == "0":
            status = "No strict finding reported; not a safety verdict"
        else:
            status = "Scan outcome unresolved; manual review required"
        rows.append((number, target, status))
    return rows


def make_report_draft(status):
    """Return a fixed, non-sensitive draft; no scanned code or raw diagnostics."""
    allowed = {
        "Duplicate; no independent inspection",
        "Findings or incomplete inspection; manual review required",
        "No strict finding reported; not a safety verdict",
        "Scan outcome unresolved; manual review required",
    }
    if status not in allowed:
        raise ValueError("Unsupported scan status")
    return (
        "Subject: Request for security review of a skill\n\n"
        "Skill / repository: [fill in after verifying the maintainer]\n"
        f"Scanner: SkillSentinel {APP_VERSION} TEST / SkillSpector {VERSION}\n"
        f"Reported outcome: {status}\n\n"
        "Observation: [describe the concern in your own words]\n"
        "Review requested: Please independently assess the concern.\n\n"
        "This automated scan is not proof of malicious behavior or safety. "
        "No raw source, log data, local paths or credentials are attached. "
        "Share sensitive evidence only through an authorized private channel.\n"
    )


def capture_json(args, result_file, log_file):
    """Use stdout redirection, not SkillSpector's Windows-incompatible --output."""
    import json
    args = [str(x) for x in args]
    raw_file = result_file.with_suffix(".stdout.txt")
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    work_dir = result_file.parent / (result_file.stem + "_work")
    work_dir.mkdir(exist_ok=False)
    with raw_file.open("xb") as stdout, log_file.open("xb") as stderr:
        stderr.write(b"\xef\xbb\xbf")
        stderr.write(("> " + subprocess.list2cmdline(args) + "\n").encode("utf-8"))
        stderr.flush()
        process = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=stdout,
                                 stderr=stderr, env=env, cwd=str(work_dir),
                                 creationflags=NO_WINDOW, check=False)
    code = process.returncode
    try:
        work_dir.rmdir()  # Remove only empty, app-created working directories.
    except OSError:
        pass
    valid = False
    try:
        with raw_file.open(encoding="utf-8-sig") as file:
            report = json.load(file)
        if isinstance(report, (dict, list)) and report:
            raw_file.replace(result_file)
            valid = True
    except (ValueError, UnicodeError, OSError):
        pass
    if not valid:
        with log_file.open("a", encoding="utf-8") as log:
            log.write("\nNo valid JSON report. Raw stdout: " + str(raw_file.name) + "\n")
    return code, valid

def error_excerpt(path, limit=1800):
    try:
        with path.open("rb") as file:
            file.seek(0, 2)
            file.seek(max(0, file.tell() - limit))
            content = file.read().decode("utf-8-sig", "replace")
        # Do not let terminal-control characters in tool output alter the GUI.
        return "".join(c for c in content if c in ("\n", "\r", "\t") or ord(c) >= 32)
    except OSError:
        return ""

def hardware_worker_limit():
    count_fn = getattr(os, "process_cpu_count", os.cpu_count)
    return max(1, min(24, count_fn() or 1))

def duration_text(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 3600:02d}:{(seconds // 60) % 60:02d}:{seconds % 60:02d}"

def run_one_target(entry, scanner, report_dir, fingerprint_before_scan):
    index, kind, path, manifests = entry["number"], entry["kind"], entry["path"], entry["manifest_count"]
    started = time.monotonic()
    pre_hash = ""
    if fingerprint_before_scan and entry["fingerprint"]:
        pre_hash, _ = fingerprint_target(kind, path)
    result_file = report_dir / f"{index:04d}.json"
    log_file = report_dir / f"{index:04d}.log"
    code, valid = -1, False
    status = "Scan failed - review log"
    diagnostic = ""
    stop_reason = ""
    try:
        # Exactly the same analyzers, strict gates and static-only mode as v3.
        # Each worker manages an independent scanner process. No shell is used.
        code, valid = capture_json([scanner, "scan", path, "--no-llm",
            "--fail-on-incomplete", "--fail-on-findings", "--format", "json"],
            result_file, log_file)
        if code == 0 and valid:
            status = "No strict findings reported; review required"
            if kind == "Variant manifest (file only)":
                status = "File-only scan; supporting files require review"
            elif kind == "Skill ZIP" and manifests > 1:
                status = "Multi-skill ZIP; extract and scan each folder separately"
        elif code == 1 and valid:
            status = "Findings or incomplete inspection - review required"
        elif code == 2:
            status = "Scan error or unresolved input - review required"
        else:
            status = "Scan/report error - review required"
    except Exception as exc:
        with log_file.open("a", encoding="utf-8") as log:
            log.write("\nError: " + str(exc) + "\n")
        status = "Scan/report error - review required"
    if code not in (0, 1) or not valid:
        excerpt = error_excerpt(log_file)
        raw_excerpt = error_excerpt(result_file.with_suffix(".stdout.txt"))
        diagnostic = excerpt + ("\nRaw scanner output:\n" + raw_excerpt if raw_excerpt else "")
        error = diagnostic.casefold()
        for marker in ("safe file output is unsupported", "no such option",
                       "got unexpected extra argument", "invalid value for '--format'"):
            if marker in error:
                stop_reason = "Scanner configuration error: " + marker
                break
    reusable = False
    complete_coverage = False
    if valid and code == 0:
        try:
            import json
            assessment = json.loads(result_file.read_text(encoding="utf-8-sig"))
            complete_coverage = assessment.get("execution_successful") is True and assessment.get("analysis_completeness", {}).get("is_complete") is True
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    if valid and code == 0 and pre_hash and pre_hash == entry["fingerprint"] and complete_coverage:
        current_hash, _ = fingerprint_target(kind, path)
        reusable = current_hash == entry["fingerprint"]
    outcome = {
        "number": index, "kind": kind, "target": str(path),
        "manifest_count": manifests, "content_sha256": entry["fingerprint"],
        "exit_code": code, "status": status, "report": result_file.name if result_file.is_file() else "",
        "log": log_file.name, "duplicate_of": "", "duration_seconds": round(time.monotonic() - started, 2),
    }
    return outcome, reusable, stop_reason, diagnostic

def parallel_schedule(plan, scanner, report_dir, emit, progress, active_update, workers, stop_event):
    import csv
    from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
    workers = min(hardware_worker_limit(), max(1, int(workers)))
    outcomes = []
    stop_reason = ""
    fields = ["number", "kind", "target", "manifest_count", "content_sha256", "exit_code",
              "status", "report", "log", "duplicate_of", "duration_seconds"]
    completed = {}
    finished = set()
    canonical_candidates = {entry["candidate"] for entry in plan if entry["candidate"] is not None}
    deduped = attempted = 0
    pending = list(plan)
    running = {}
    first_scan_time = time.monotonic()
    def notify():
        active_update([(info["slot"], info["entry"]["number"], str(info["entry"]["path"]),
                        info["started"]) for info in sorted(running.values(), key=lambda x:x["slot"])])
        done = len(outcomes)
        remaining = len(plan) - done
        eta = "estimating..."
        if done >= 3 and remaining:
            estimate = (time.monotonic() - first_scan_time) * remaining / done
            eta = "~" + duration_text(estimate)
        elif not remaining:
            eta = "00:00:00"
        phase = "Stopping" if stop_reason else "Scanning"
        progress(phase, done, len(plan),
            f"{len(running)}/{workers} active | {attempted} started | {deduped} duplicates | ETA {eta}")
    with (report_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        def record(outcome):
            writer.writerow(outcome)
            stream.flush()
            outcomes.append(outcome)
            finished.add(outcome["number"])
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="skill-scan") as executor:
            notify()
            while pending or running:
                if stop_event is not None and stop_event.is_set() and not stop_reason:
                    stop_reason = "User requested stop after active scans"
                    emit("\nStop requested; no new scans will start. Active scans will finish normally.\n")
                # Schedule eligible jobs only when a worker slot is available.
                # A duplicate waits for its canonical result; unrelated jobs do not wait.
                made_progress = False
                while pending and len(running) < workers and not stop_reason:
                    if stop_event is not None and stop_event.is_set():
                        stop_reason = "User requested stop after active scans"
                        break
                    next_index = next((i for i, entry in enumerate(pending)
                                      if entry["candidate"] is None or entry["candidate"] in finished), None)
                    if next_index is None:
                        break
                    entry = pending.pop(next_index)
                    index, kind, path = entry["number"], entry["kind"], entry["path"]
                    original = completed.get(entry["candidate"])
                    made_progress = True
                    if original and original["exit_code"] == 0 and original["report"]:
                        original_path = plan[entry["candidate"] - 1]["path"]
                        canonical_hash, _ = fingerprint_target(kind, original_path)
                        duplicate_hash, _ = fingerprint_target(kind, path)
                        if canonical_hash and duplicate_hash == canonical_hash == entry["fingerprint"]:
                            record({
                                "number": index, "kind": kind, "target": str(path),
                                "manifest_count": entry["manifest_count"], "content_sha256": duplicate_hash,
                                "exit_code": "", "status": "Exact-content duplicate; not independently scanned; review context",
                                "report": original["report"], "log": original["log"],
                                "duplicate_of": original["target"], "duration_seconds": ""})
                            deduped += 1
                            emit(f"\n[{index}/{len(plan)}] Exact-content duplicate: {path} (see report {original['report']})\n")
                            notify()
                            continue
                        emit(f"Duplicate re-check did not match; scanning normally: {path}\n")
                    active_slots = {i["slot"] for i in running.values()}
                    slot = next(i for i in range(1, workers + 1) if i not in active_slots)
                    started = time.monotonic()
                    future = executor.submit(run_one_target, entry, scanner, report_dir,
                                             index in canonical_candidates)
                    running[future] = {"entry": entry, "slot": slot, "started": started}
                    attempted += 1
                    emit(f"\n[Worker {slot} | {index}/{len(plan)}] {kind}: {path}\n")
                    notify()
                if not running:
                    if stop_reason or not pending:
                        break
                    if not made_progress:
                        stop_reason = "Internal scheduling dependency unresolved; pending items not scanned"
                        break
                    continue
                ready, _ = wait(tuple(running), timeout=0.25, return_when=FIRST_COMPLETED)
                if not ready:
                    notify()
                for future in sorted(ready, key=lambda x: running[x]["entry"]["number"]):
                    info = running.pop(future)
                    entry = info["entry"]
                    try:
                        outcome, reusable, config_error, diagnostic = future.result()
                    except Exception as exc:
                        # Preserve a distinct failed record if the worker itself fails.
                        index = entry["number"]
                        log_name = f"{index:04d}.log"
                        with (report_dir / log_name).open("a", encoding="utf-8") as log:
                            log.write("\nWorker failure: " + str(exc) + "\n")
                        outcome = {"number": index, "kind": entry["kind"], "target": str(entry["path"]),
                                   "manifest_count": entry["manifest_count"], "content_sha256": entry["fingerprint"],
                                   "exit_code": -1, "status": "Worker failure - review required", "report": "",
                                   "log": log_name, "duplicate_of": "", "duration_seconds": round(time.monotonic() - info["started"], 2)}
                        reusable, config_error, diagnostic = False, "", str(exc)
                    record(outcome)
                    if reusable:
                        completed[entry["number"]] = outcome
                    if diagnostic:
                        emit(f"[Worker {info['slot']} | {entry['number']}] {diagnostic}\n")
                    emit(f"[Worker {info['slot']} | {entry['number']}] Result: {outcome['status']} "
                         f"(exit {outcome['exit_code']}, {outcome['duration_seconds']}s)\n")
                    if config_error and not stop_reason:
                        stop_reason = config_error
                        emit("Configuration error: no new scans will start; active scans will finish.\n")
                    notify()
    active_update([])
    return outcomes, attempted, deduped, stop_reason, workers



def scan_collection(root, emit, progress=lambda *_: None, deduplicate=True, workers=1, active_update=lambda *_: None, stop_event=None):
    import csv
    from datetime import datetime
    _, _, py, scanner = install_paths()
    if not installed_ok(py, scanner):
        raise RuntimeError("Run the v0.5.2 PowerShell setup or repair mode first.")
    root = Path(root).resolve(strict=True)
    emit(f"Discovering local skills in: {root}\n")
    progress("Discovery", 0, 0, str(root))
    items, notes, additional = discover_skills(root)
    report_dir = report_root() / (datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    report_dir.mkdir(parents=True, exist_ok=False)
    (report_dir / "discovery.txt").write_text(
        "Selected folder: " + str(root) + "\n" +
        "Discovered targets: " + str(len(items)) + "\n\n" +
        "Discovery exclusions / incomplete paths (not scanned as independent skills):\n" +
        ("\n".join(notes) if notes else "None reported.") + "\n",
        encoding="utf-8")
    emit(f"Found {len(items)} scan targets. Discovery exclusions: {len(notes)}.\n")
    emit(f"Reports: {report_dir}\n")
    with (report_dir / "additional_review.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["path", "reason (inventory only; not a scan result)"])
        writer.writerows(additional)
    emit(f"Additional plugin/dependency review candidates: {len(additional)}.\n")
    emit("Pre-check: fingerprinting full skill folders without executing or modifying them.\n")
    if deduplicate:
        plan = build_precheck(items, progress)
    else:
        plan = [{"number": index, "kind": kind, "path": path, "manifest_count": manifests,
                 "fingerprint": "", "candidate": None, "note": "Full scan mode: deduplication disabled"}
                for index, (kind, path, manifests) in enumerate(items, 1)]
        emit("Full scan mode: deduplication disabled; every discovered target will be scanned.\n")
    with (report_dir / "precheck.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["number", "kind", "target", "content_sha256", "duplicate_candidate_of", "note"])
        for entry in plan:
            writer.writerow([entry["number"], entry["kind"], str(entry["path"]),
                             entry["fingerprint"], entry["candidate"] or "", entry["note"]])
    candidates = sum(entry["candidate"] is not None for entry in plan)
    emit(f"Pre-check completed: {candidates} exact-content duplicate candidates. Failed fingerprints are scanned normally.\n")
    emit("Duplicate reuse requires a strict exit-0 canonical report and matching current fingerprints. Findings, errors, incomplete scans and different installation contexts still require review.\n")
    progress("Scanning", 0, len(plan), f"{candidates} duplicate candidates")
    workers = max(1, min(hardware_worker_limit(), int(workers)))
    emit(f"Parallel scan workers: {workers}; hardware limit: {hardware_worker_limit()}. One worker = one independent scanner process.\n")
    outcomes, attempted, deduped, stop_reason, workers = parallel_schedule(
        plan, scanner, report_dir, emit, progress, active_update, workers, stop_event)
    coverage = coverage_summary(report_dir, outcomes)
    summary = (
        "Coverage (not a safety verdict): " + ", ".join(f"{key}: {value}" for key, value in sorted(coverage.items())) + "\n"
        + f"Workers: {workers}.\n"
        f"Processed {len(outcomes)} of {len(items)} discovered targets; {attempted} individual scans; {deduped} exact-content duplicates.\n"
        f"Of individual scans: "
        f"{sum(x['exit_code'] == 1 for x in outcomes)} exited 1; "
        f"{sum(x['exit_code'] != '' and (x['exit_code'] not in (0, 1) or x['status'].startswith('Scan/report error')) for x in outcomes)} scan/report errors.\n"
        f"Unprocessed: {len(items) - len(outcomes)}.\n"
        f"Additional review candidates: {len(additional)} (additional_review.csv).\n"
        + (f"Stopped: {stop_reason}.\n" if stop_reason else "")
        + f"Discovery exclusions: {len(notes)} (see discovery.txt).\n"
        "No skills installed or enabled. All scans were static-only.\n"
        f"Summary: {report_dir / 'summary.csv'}\n"
    )
    emit("\n" + summary)
    (report_dir / "summary.txt").write_text(summary, encoding="utf-8")
    progress("Archiving", len(outcomes), len(plan), "Verifying report archive")
    try:
        archive = archive_report(report_dir)
        emit(f"Verified ZIP: {archive}\n")
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        emit(f"Archive warning: {exc}. Check the report folder and any verified ZIP.\n")
        return "Reports retained - archive warning"
    progress("Stopped" if stop_reason else "Complete", len(outcomes), len(plan), f"{attempted} scans, {deduped} duplicates")
    return ("Batch stopped - review the error" if stop_reason else "Bulk scan finished - review the reports")



def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
    window = tk.Tk()
    if getattr(sys, "frozen", False) and sys.platform == "win32":
        # Restore normal DLL search behavior for external programs launched
        # by a frozen GUI, per PyInstaller's Windows subprocess guidance.
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
        bundled_path = os.path.normcase(os.path.abspath(sys._MEIPASS))
        cleaned = []
        for value in os.environ.get("PATH", "").split(os.pathsep):
            normalized = os.path.normcase(os.path.abspath(value)) if value else ""
            if normalized != bundled_path and not normalized.startswith(bundled_path + os.sep):
                cleaned.append(value)
        os.environ["PATH"] = os.pathsep.join(cleaned)
    window.title("SkillSentinel | v0.5.2 TEST")
    window.geometry("1080x780")
    window.minsize(1040, 620)
    window.configure(bg="#edf2f5")
    style = ttk.Style(window)
    try:
        style.theme_use("vista")
    except tk.TclError:
        pass
    outer = ttk.Frame(window, padding=18)
    outer.pack(fill="both", expand=True)
    ttk.Label(outer, text="SkillSentinel — Test build", font=("Segoe UI", 18, "bold")).pack(anchor="w")
    ttk.Label(outer, text="Local skill security review | Powered by NVIDIA SkillSpector " + VERSION,
              font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 14))
    buttons = ttk.Frame(outer)
    buttons.pack(fill="x", pady=(0, 10))
    settings = ttk.Frame(outer)
    settings.pack(fill="x", pady=(0, 6))
    limit = hardware_worker_limit()
    workers_value = tk.StringVar(value="1")
    ttk.Label(settings, text="Parallel scan workers:").pack(side="left")
    worker_spin = ttk.Combobox(settings, values=list(range(1, limit + 1)), textvariable=workers_value, width=5, state="readonly")
    worker_spin.pack(side="left", padx=(6, 8))
    ttk.Label(settings, text=f"1–{limit} supported on this PC (max 24); each runs one scanner process").pack(side="left")
    stop_event = threading.Event()
    def request_stop():
        stop_event.set()
        stop_button.state(["disabled"])
        status.set("Stopping after active scans finish...")
    stop_button = ttk.Button(settings, text="Stop after active scans", command=request_stop)
    stop_button.pack(side="right")
    stop_button.state(["disabled"])
    dedup_enabled = tk.BooleanVar(value=True)
    dedup_check = ttk.Checkbutton(outer, text="Skip exact-content duplicate folders after a strict successful scan",
                                  variable=dedup_enabled)
    dedup_check.pack(anchor="w", pady=(0, 8))
    status = tk.StringVar(value="Ready. Install requires internet access; scans use static analysis only.")
    ttk.Label(outer, textvariable=status, font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 8))
    progress_label = tk.StringVar(value="Ready")
    ttk.Label(outer, textvariable=progress_label, font=("Segoe UI", 10)).pack(anchor="w", pady=(1, 3))
    total_bar = ttk.Progressbar(outer, mode="determinate", maximum=1)
    total_bar.pack(fill="x", pady=(0, 5))
    activity_row = ttk.Frame(outer)
    activity_row.pack(fill="x", pady=(0, 9))
    activity_label = tk.StringVar(value="Idle")
    ttk.Label(activity_row, textvariable=activity_label, font=("Segoe UI", 9)).pack(side="left")
    active_frame = ttk.Frame(outer)
    active_frame.pack(fill="x", pady=(0, 8))
    ttk.Label(active_frame, text="Active scans").pack(anchor="w")
    active_table_frame = ttk.Frame(active_frame)
    active_table_frame.pack(fill="x")
    active_table = ttk.Treeview(active_table_frame, columns=("worker","target","elapsed"),
                                show="headings", height=4, selectmode="none")
    active_table.heading("worker", text="Worker")
    active_table.heading("target", text="Skill / target path")
    active_table.heading("elapsed", text="Elapsed")
    active_table.column("worker", width=72, stretch=False, anchor="center")
    active_table.column("target", width=650, stretch=True)
    active_table.column("elapsed", width=90, stretch=False, anchor="center")
    active_scroll = ttk.Scrollbar(active_table_frame, orient="vertical", command=active_table.yview)
    active_table.configure(yscrollcommand=active_scroll.set)
    active_scroll.pack(side="right", fill="y")
    active_table.pack(side="left", fill="x", expand=True)
    log = scrolledtext.ScrolledText(outer, wrap="word", height=14, state="disabled",
                                  font=("Consolas", 10), bg="#ffffff", fg="#152638")
    log.pack(fill="both", expand=True)
    ttk.Label(outer, text="Static review only. No automatic uploads, skill activation or updates.",
              font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
    events = queue.Queue()
    busy = False
    started_at = 0.0
    stage_started_at = 0.0
    active_phase = "Idle"
    active_detail = ""
    worker_rows = {}
    session_log = None
    def view_log():
        if session_log is None:
            messagebox.showinfo("View log", "No operation log has been created yet.")
            return
        try:
            os.startfile(str(session_log))
        except OSError as exc:
            messagebox.showerror("View log", str(exc))
    def tick():
        if busy:
            elapsed = int(time.monotonic() - started_at)
            current = int(time.monotonic() - stage_started_at)
            activity_label.set(f"Working | elapsed {duration_text(elapsed)} | current stage {current}s")
            for slot, (_, path, begin) in worker_rows.items():
                if active_table.exists(str(slot)):
                    active_table.item(str(slot), values=(slot, path, duration_text(time.monotonic()-begin)))
        window.after(1000, tick)

    def append(text):
        if session_log is not None:
            with session_log.open("a", encoding="utf-8") as stream:
                stream.write(text)
        log.configure(state="normal")
        log.insert("end", text)
        # Bound UI log memory without altering scanner output or suppressing findings.
        if int(log.index("end-1c").split(".")[0]) > 12000:
            log.delete("1.0", "1001.0")
            log.insert("1.0", "[Old console lines omitted from display]\n")
        log.see("end")
        log.configure(state="disabled")

    def start(task, label, bulk=False):
        nonlocal busy, started_at, stage_started_at, active_phase, active_detail, session_log
        if busy:
            return
        from datetime import datetime
        try:
            folder = report_root() / "session-logs"
            folder.mkdir(parents=True, exist_ok=True)
            session_log = folder / (datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".log")
            session_log.touch(exist_ok=False)
        except OSError as exc:
            messagebox.showerror("Log creation failed", str(exc))
            return
        busy = True
        started_at = stage_started_at = time.monotonic()
        active_phase, active_detail = "Starting", ""
        total_bar.configure(maximum=1, value=0)
        progress_label.set("Starting...")
        activity_label.set("Working | elapsed 00:00")
        status.set(label)
        stop_event.clear()
        if bulk:
            stop_button.state(["!disabled"])
        else:
            stop_button.state(["disabled"])
        for b in controls:
            b.state(["disabled"])
        append("\n" + "=" * 48 + "\n" + label + "\n")
        def worker():
            try:
                result = task(lambda text: events.put(("log", text)))
                events.put(("done", result))
            except Exception as exc:
                events.put(("log", "\nERROR: " + str(exc) + "\n"))
                events.put(("done", "Operation stopped - review the error"))
        threading.Thread(target=worker, daemon=True).start()

    def install_click():
        messagebox.showinfo("Setup and repair",
            "Use Install-SkillSentinel.ps1 from the reviewed v0.5.2 source archive. "
            "Setup installs the pinned scanner and evaluator in separate local environments. "
            "Use -Mode Check to verify or -Mode Repair to reinstall.")

    def choose_click():
        path = filedialog.askopenfilename(title="Select a local skill archive or SKILL.md",
                                          filetypes=[("Skill files", "*.zip *.md"), ("ZIP archives", "*.zip"), ("Markdown", "*.md")])
        if path:
            start(lambda emit: scan(path, emit), "Scanning selected local skill...")

    def choose_folder_click():
        default = desktop_ai()
        path = filedialog.askdirectory(title="Choose the folder containing your AI skills",
            initialdir=str(default if default.is_dir() else Path.home()), mustexist=True)
        if path:
            use_dedup = bool(dedup_enabled.get())
            try:
                workers = int(workers_value.get())
                if not 1 <= workers <= limit:
                    raise ValueError()
            except ValueError:
                messagebox.showerror("Worker count", f"Enter a whole number from 1 to {limit}.")
                return
            start(lambda emit: scan_collection(path, emit, lambda *args: events.put(("progress", args)),
                      use_dedup, workers, lambda rows: events.put(("workers", rows)), stop_event),
                  "Discovering and scanning all local skills...", bulk=True)

    def reports_click():
        try:
            folder = report_root()
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except (OSError, AttributeError) as exc:
            messagebox.showerror("Open reports", str(exc))

    def manage_reports_click():
        if busy:
            return
        dialog = tk.Toplevel(window)
        dialog.title("Manage previous test scans")
        dialog.geometry("640x380")
        dialog.transient(window)
        dialog.grab_set()
        ttk.Label(dialog, text="Completed test scan ZIPs only. Production reports and session logs are untouched.", wraplength=600).pack(anchor="w", padx=12, pady=10)
        listing = tk.Listbox(dialog, selectmode="extended")
        listing.pack(fill="both", expand=True, padx=12)
        paths = []
        def refresh():
            paths[:] = managed_reports(report_root())
            listing.delete(0, "end")
            for path in paths:
                listing.insert("end", path.name)
        def selected():
            return [paths[i] for i in listing.curselection()]
        def open_selected():
            items = selected()
            if len(items) != 1:
                messagebox.showinfo("Open archive", "Choose one ZIP archive.", parent=dialog)
                return
            if items[0] not in managed_reports(report_root()):
                refresh()
                return
            try:
                os.startfile(str(items[0]))
            except OSError as exc:
                messagebox.showerror("Open archive", str(exc), parent=dialog)
        def delete_selected():
            items = selected()
            if not items or not messagebox.askyesno("Permanently delete scans?", f"Permanently delete {len(items)} selected test scan archive(s)? This cannot be undone.", parent=dialog):
                return
            errors = []
            for path in items:
                try:
                    if path not in managed_reports(report_root()):
                        raise ValueError("Archive no longer eligible")
                    path.unlink()
                except (OSError, ValueError) as exc:
                    errors.append(f"{path.name}: {exc}")
            refresh()
            if errors:
                messagebox.showerror("Could not delete all archives", "\n".join(errors), parent=dialog)
        actions = ttk.Frame(dialog)
        actions.pack(fill="x", padx=12, pady=10)
        ttk.Button(actions, text="Open ZIP", command=open_selected).pack(side="left", padx=4)
        ttk.Button(actions, text="Delete selected", command=delete_selected).pack(side="left", padx=4)
        ttk.Button(actions, text="Close", command=dialog.destroy).pack(side="right", padx=4)
        refresh()

    def help_click():
        dialog = tk.Toplevel(window)
        dialog.title("How to use SkillSentinel / Як користуватися")
        dialog.geometry("760x560")
        dialog.transient(window)
        body = scrolledtext.ScrolledText(dialog, wrap="word", padx=12, pady=12)
        body.pack(fill="both", expand=True)
        body.insert("1.0", """ENGLISH
1. Run the v0.5.2 PowerShell setup before launching this app. Internet is required for installation.
2. Scan one skill file (ZIP/SKILL.md) or scan a folder of skills.
3. Choose parallel workers. Start with one or a few if resources are limited.
4. Keep duplicate skipping enabled for repeated identical folders, or disable it for a fresh scan of every discovered target.
5. Open reports and review summary.csv, coverage.csv, discovery.txt and individual findings. A low risk score does not establish safety; incomplete or unknown coverage needs review.
6. Manage scans opens or deletes finished test archives. View Log opens the current operation log.
7. Prepare report draft lets you select a local scan outcome and copy a short draft for manual maintainer review. No raw code or logs are sent. Check the recipient and use private reporting for sensitive issues.
8. Check for updates opens the official release page. Test candidates are not stable releases.
9. Check skill quality uses the trusted NVIDIA SkillEvaluator installed by setup on your own skill folder. Review its separate quality report under quality-checks. Quality is not proof of security.
10. Check extension inventories known Codex, Claude and portable plugin metadata. Review the separate extension-checks report. Inspect any skills with the existing scanner; a readable manifest is not proof of compatibility.

УКРАЇНСЬКА
1. Запустіть PowerShell-інсталятор v0.5.2 перед запуском програми. Для встановлення потрібен Інтернет.
2. Проскануйте один файл навички (ZIP/SKILL.md) або папку з навичками.
3. Виберіть кількість паралельних процесів. За обмежених ресурсів почніть з одного або кількох процесів.
4. Залиште пропуск ідентичних дублікатів увімкненим або вимкніть його для повторної перевірки всіх знайдених об'єктів.
5. Відкрийте звіти та перегляньте summary.csv, coverage.csv, discovery.txt й окремі знахідки. Низький ризик не доводить безпечність; неповне або невідоме охоплення потребує перевірки.
6. Manage scans відкриває або видаляє завершені тестові архіви. View Log відкриває журнал поточної операції.
7. Prepare report draft дозволяє вибрати локальний результат, скопіювати чернетку і вручну повідомити розробника. Код і журнали не надсилаються. Чутливі проблеми повідомляйте приватно.
8. Check for updates відкриває офіційну сторінку релізів. Тестові кандидати не є стабільними релізами.
9. Check skill quality використовує довірений NVIDIA SkillEvaluator, встановлений інсталятором для власної навички. Звіт зберігається в quality-checks. Якість не є доказом безпеки.
10. Check extension перевіряє відомі метадані плагінів Codex, Claude й переносних плагінів. Окремий звіт міститься в extension-checks. Навички перевіряйте наявним сканером; читабельність маніфесту не підтверджує сумісність.
""")
        body.configure(state="disabled")
        ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=8)

    def draft_click():
        if busy:
            return
        path = filedialog.askopenfilename(title="Select a completed scan ZIP",
            initialdir=str(report_root()), filetypes=[("Scan archive", "*.zip")])
        if not path:
            return
        try:
            rows = report_draft_rows(Path(path))
        except (OSError, ValueError, UnicodeError, zipfile.BadZipFile, RuntimeError) as exc:
            messagebox.showerror("Cannot read scan summary", str(exc))
            return
        if not rows:
            messagebox.showinfo("Report draft", "No recorded scan results found.")
            return
        dialog = tk.Toplevel(window)
        dialog.title("Prepare a report draft — local only")
        dialog.geometry("820x590")
        dialog.transient(window)
        ttk.Label(dialog, text="Select a result. Paths below stay local; no code or raw logs are included.",
                  wraplength=780).pack(anchor="w", padx=12, pady=8)
        listing = tk.Listbox(dialog, height=8, exportselection=False)
        listing.pack(fill="x", padx=12)
        for number, target, outcome in rows:
            listing.insert("end", f"{number} | {target} | {outcome}")
        preview = scrolledtext.ScrolledText(dialog, wrap="word", height=12)
        preview.pack(fill="both", expand=True, padx=12, pady=8)
        def select_result(_event=None):
            chosen = listing.curselection()
            if chosen:
                preview.delete("1.0", "end")
                preview.insert("1.0", make_report_draft(rows[chosen[0]][2]))
        listing.bind("<<ListboxSelect>>", select_result)
        listing.selection_set(0)
        select_result()
        def copy_draft():
            if messagebox.askyesno("Copy draft", "Have you reviewed the draft for secrets, personal details and sensitive findings? Copy it for manual private reporting?", parent=dialog):
                dialog.clipboard_clear()
                dialog.clipboard_append(preview.get("1.0", "end-1c"))
                messagebox.showinfo("Draft copied", "Verify the maintainer and submit only via an appropriate channel.", parent=dialog)
        ttk.Label(dialog, text="Edit the draft before copying. Use the affected project's private security reporting channel for sensitive findings. Nothing is sent automatically.",
                  wraplength=780).pack(anchor="w", padx=12)
        actions = ttk.Frame(dialog)
        actions.pack(fill="x", padx=12, pady=8)
        ttk.Button(actions, text="Copy reviewed draft", command=copy_draft).pack(side="left")
        ttk.Button(actions, text="Close", command=dialog.destroy).pack(side="right")

    def extension_click():
        if busy:
            return
        folder = filedialog.askdirectory(title="Choose your local Codex or Claude plugin folder", mustexist=True)
        if folder and messagebox.askyesno("Check extension metadata",
            "Read known plugin manifest and configuration files only? Nothing is loaded or executed. "
            "This is not a security verdict or a complete compatibility test."):
            start(lambda emit: inspect_extension(folder, emit), "Checking local extension metadata...")

    def quality_click():
        if busy:
            return
        if not messagebox.askyesno("Offline quality check",
            "Use NVIDIA SkillEvaluator's offline quality stage on a skill you own or are authorized to review. "
            "Use the pinned evaluator installed by setup. This does not run live agents, establish security, "
            "or automatically install anything. Continue?"):
            return
        py, exe = evaluator_paths()
        if not py.is_file() or not exe.is_file() or not probe([py, "-I", "-c",
            "import sys, importlib.metadata as m; sys.exit(0 if m.version('skillevaluator') == '1.5.0' else 1)"]):
            messagebox.showerror("Evaluator not ready", "Run the v0.5.2 setup or repair mode first.")
            return
        skill = filedialog.askdirectory(title="Choose your own skill folder containing SKILL.md", mustexist=True)
        if skill and messagebox.askyesno("Confirm local quality check",
            "Run the installed quality checker on this folder? Reports stay local. Select only your own authorized project and trusted evaluator."):
            start(lambda emit: run_quality_check(exe, skill, emit), "Checking skill quality (offline)...")

    def updates_click():
        import webbrowser
        if messagebox.askyesno("Check for updates", f"Installed: SkillSentinel {APP_VERSION} TEST. Open the official GitHub releases page? Downloads and installation remain manual."):
            if not webbrowser.open("https://github.com/Backgroundshell/SkillSentinel/releases"):
                messagebox.showinfo("Updates", "Visit https://github.com/Backgroundshell/SkillSentinel/releases")

    controls = [
        ttk.Button(buttons, text="Setup / repair help", command=install_click),
        ttk.Button(buttons, text="Scan one skill...", command=choose_click),
        ttk.Button(buttons, text="Scan folder...", command=choose_folder_click),
        ttk.Button(buttons, text="Open reports", command=reports_click),
        ttk.Button(buttons, text="Manage scans", command=manage_reports_click),
        ttk.Button(buttons, text="Prepare report draft", command=draft_click),
    ]
    for b in controls:
        b.pack(side="left", padx=(0, 8))
    tools_row = ttk.Frame(outer)
    tools_row.pack(fill="x", before=settings, pady=(0, 8))
    quality_button = ttk.Button(tools_row, text="Check skill quality", command=quality_click)
    quality_button.pack(side="left", padx=(0, 8))
    controls.append(quality_button)
    extension_button = ttk.Button(tools_row, text="Check extension", command=extension_click)
    extension_button.pack(side="left", padx=(0, 8))
    controls.append(extension_button)
    ttk.Button(tools_row, text="View Log", command=view_log).pack(side="left", padx=(0, 8))
    ttk.Button(tools_row, text="How to use", command=help_click).pack(side="left", padx=(0, 8))
    ttk.Button(tools_row, text="Check for updates", command=updates_click).pack(side="left", padx=(0, 8))
    controls.extend([dedup_check, worker_spin])

    def drain():
        nonlocal busy, active_phase, active_detail, stage_started_at
        try:
            while True:
                kind, val = events.get_nowait()
                if kind == "log":
                    append(val)
                elif kind == "progress":
                    phase, done, total, detail = val
                    if phase != active_phase:
                        active_phase, active_detail = phase, detail
                        stage_started_at = time.monotonic()
                    total_bar.configure(maximum=max(1, total), value=done)
                    counter = f"{done}/{total} ({100 * done // total}%)" if total else "working..."
                    text = f"{phase} | {counter} | {detail}"
                    progress_label.set(text[:180])
                elif kind == "workers":
                    new_slots = {row[0] for row in val}
                    for slot in list(worker_rows):
                        if slot not in new_slots:
                            worker_rows.pop(slot)
                            if active_table.exists(str(slot)):
                                active_table.delete(str(slot))
                    for slot, number, path, began in val:
                        worker_rows[slot] = (number, path, began)
                        values = (slot, path, duration_text(time.monotonic() - began))
                        if active_table.exists(str(slot)):
                            active_table.item(str(slot), values=values)
                        else:
                            active_table.insert("", "end", iid=str(slot), values=values)
                elif kind == "done":
                    status.set(val)
                    busy = False
                    stop_button.state(["disabled"])
                    for item in active_table.get_children():
                        active_table.delete(item)
                    worker_rows.clear()
                    elapsed = int(time.monotonic() - started_at)
                    activity_label.set(f"Finished | elapsed {elapsed // 60:02d}:{elapsed % 60:02d}")
                    for b in controls:
                        b.state(["!disabled"])
        except queue.Empty:
            pass
        window.after(100, drain)

    def close():
        if busy:
            messagebox.showinfo("Operation running", "Please wait for the installer or scanner to finish before closing.")
        else:
            window.destroy()
    window.protocol("WM_DELETE_WINDOW", close)
    append("1. Run Install-SkillSentinel.ps1 before launching this app.\n2. Select your worker count, then Scan folder... to pre-check and scan skill targets in parallel.\n3. Use Open reports to review the saved CSV summary, discovery notes and JSON results. No skills are activated.\n")
    window.after(100, drain)
    window.after(1000, tick)
    window.mainloop()

if __name__ == "__main__":
    main()

