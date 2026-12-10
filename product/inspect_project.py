"""Read project metadata without importing or executing code from the checkout."""
import json
import os
import plistlib
import subprocess
from pathlib import Path
import re
import shutil
import stat
import tempfile
import tomllib
import hashlib

LOCKS = {"package-lock.json": "npm", "npm-shrinkwrap.json": "npm", "pnpm-lock.yaml": "pnpm",
         "yarn.lock": "yarn", "bun.lock": "bun", "bun.lockb": "bun"}
CHECK_HINT = "Set the project CI command in an executable .harness/checks, then run wellcut update."


def regular(root, name):
    path = root / name
    return path.resolve() == path and path.is_file()


def metadata(root, name, reader):
    path = root / name
    if not regular(root, name) or path.stat().st_size > 1024 * 1024:
        raise ValueError(f"Inspect {name}. Expected a regular file under 1 MiB.")
    try:
        data = reader(path.read_text(encoding="utf-8"))
    except (UnicodeError, ValueError):
        raise ValueError(f"Could not parse {name}. Check its syntax.") from None
    if not isinstance(data, dict):
        raise ValueError(f"Expected a table in {name}.")
    return data


def detect(root, managed_verify=False):
    stack, commands, issues = [], [], []
    has = lambda name: regular(root, name)
    package = {}
    if (root / "package.json").exists():
        package = metadata(root, "package.json", json.loads)
        deps = set()
        for key in ("dependencies", "devDependencies", "peerDependencies"):
            table = package.get(key, {})
            if not isinstance(table, dict):
                raise ValueError(f"Check the {key} object in package.json.")
            deps.update(table)
        stack.extend(label for dep, label in (("next", "Next.js"), ("react", "React")) if dep in deps)
        stack += ["TypeScript" if "typescript" in deps or has("tsconfig.json") else "JavaScript", "Node.js"]
    managers = {manager for filename, manager in LOCKS.items() if has(filename)}
    declared = str(package.get("packageManager", "")).split("@")[0]
    if declared:
        managers.add(declared)
    manager = next(iter(managers)) if len(managers) == 1 and managers <= set(LOCKS.values()) else None
    if manager:
        stack += [manager]
    if package.get("workspaces") or has("pnpm-workspace.yaml") or has("lerna.json"):
        stack += ["monorepo"]
    if has("package.json"):
        scripts = package.get("scripts", {})
        if not isinstance(scripts, dict):
            raise ValueError("Check the scripts object in package.json.")
        if manager:
            commands += [f"{manager} run {s}" for s in ("typecheck", "lint", "test") if s in scripts]
            if not commands:
                issues.append("No typecheck, lint or test script declared.")
            if not shutil.which(manager):
                issues.append(f"{manager} is missing from PATH.")
        else:
            issues.append("Package manager is ambiguous. Check packageManager and lockfiles.")
    config = metadata(root, "pyproject.toml", tomllib.loads) if has("pyproject.toml") else {}
    names = [p.name for p in root.iterdir()]
    python = any(has(p) for p in ("pyproject.toml", "requirements.txt", "setup.py", "setup.cfg",
                                  "uv.lock", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml"))
    tests = any((s.startswith("test") or s.endswith("_test.py")) and s.endswith(".py") for s in names)
    tests = tests or (root / "tests").is_dir()
    if python or tests:
        stack.append("Python")
        if has("uv.lock"):
            stack.append("uv")
        dep_text = json.dumps(config).lower()
        if has("requirements.txt"):
            with (root / "requirements.txt").open("rb") as stream:
                dep_text += stream.read(65536).decode(errors="replace").lower()
        if "fastapi" in dep_text:
            stack.append("FastAPI")
        if "pytest" in dep_text or any(has(p) for p in ("pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml")):
            stack.append("pytest")
            issues.append("Confirm the pytest invocation used by CI.")
        elif tests:
            commands.append("python3 -m unittest discover (when tests are discoverable)")
        else:
            issues.append("No Python test entry point detected.")
    workflow = root / ".github/workflows"
    ci = (workflow.resolve() == workflow and workflow.is_dir() and
          any(p.suffix in (".yml", ".yaml") and p.is_file() for p in workflow.iterdir()))
    ci = ci or any(has(n) for n in (".gitlab-ci.yml", ".circleci/config.yml", "Jenkinsfile"))
    if has("verify") and not managed_verify or has(".harness/checks"):
        override = "./verify" if has("verify") and not managed_verify else "./.harness/checks"
        commands = [override]
        issues = [] if os.access(root / override, os.X_OK) else [f"Make {override} executable."]
    if not commands and not issues:
        issues.append("No project verification command detected.")
    if issues:
        issues.append(CHECK_HINT)
    return dict(stack=stack, commands=commands, ci=bool(ci), makefile=has("Makefile"), issues=issues)


def reports(root):
    # The V3.1 hook keys temporary observations by canonical worktree and session.
    base = Path(tempfile.gettempdir()).resolve() / f"harness-v3-{os.getuid()}"
    folder = base / hashlib.sha256(os.fsencode(root)).hexdigest()[:20]
    for entry in (base, folder):
        if not entry.exists():
            return []
        info = entry.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Hook reports require a private, user-owned directory.")
    records = []
    for path in folder.glob("*.json"):
        if not re.fullmatch(r"[a-f0-9]{64}", path.stem) or not regular(folder, path.name):
            continue
        row = metadata(folder, path.name, json.loads)
        attempts = row.get("attempts", [])
        if not isinstance(attempts, list) or not all(isinstance(item, dict) for item in attempts):
            raise ValueError("Invalid local hook observation. Inspect the private report directory.")
        fields = ("started", "requested_level", "phase", "verification", "attempts")
        records.append((path.stat().st_mtime_ns, {k: row[k] for k in fields if k in row}))
    return [row for _, row in sorted(records, key=lambda pair: pair[0])]


def clients():
    names = {"Codex CLI": bool(shutil.which("codex")), "VS Code": bool(shutil.which("code")),
             "Zed": bool(shutil.which("zed")), "Codex Desktop": False}
    versions = {}
    apps = {"VS Code": ("com.microsoft.VSCode", ["Visual Studio Code"]),
            "Zed": ("dev.zed.Zed", ["Zed"]),
            "Codex Desktop": ("com.openai.codex", ["Codex", "ChatGPT"])}
    for label, (identifier, filenames) in apps.items():
        for directory in (Path("/Applications"), Path.home() / "Applications"):
            for name in filenames:
                try:
                    with (directory / f"{name}.app/Contents/Info.plist").open("rb") as file:
                        info = plistlib.load(file)
                    if info.get("CFBundleIdentifier") == identifier:
                        names[label] = True
                        versions[label] = info.get("CFBundleShortVersionString", "unknown")
                except (OSError, ValueError, plistlib.InvalidFileException):
                    continue
    for program in ("git", "node", "npm", "codex"):
        binary = shutil.which(program)
        if binary:
            try:
                ran = subprocess.run([binary, "--version"], cwd="/", capture_output=True, timeout=4, text=True)
                if ran.returncode == 0 and ran.stdout.strip():
                    versions[program] = ran.stdout.strip().splitlines()[0][:100]
            except (OSError, subprocess.SubprocessError):
                continue
    return names, versions
