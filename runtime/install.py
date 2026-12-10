#!/usr/bin/env python3
"""Installer de dépôt et lanceur Oh My Codex du harness V3."""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys
import tempfile
import tomllib

KIT = Path(__file__).resolve().parent
CORE = KIT / "core"
OMX = "0.22.59"
SUPERPOWERS = "v7.0.2"
SUPERPOWERS_COMMIT = "22f0b463e7a5e579904dd6211a520321035526f7"
SKILL_INVENTORY_SHA256 = "ce3ad08d02f9ef2fb8ae9c64c068a56e74b1bb250b62c27f1f0069a3b0cca807"
SKILLS = ("systematic-debugging", "test-driven-development")
PROFILES = ("core", "natif", "omx", "superpowers", "complet")


def command(args, cwd=None, env=None, capture=False, **kwargs):
    return subprocess.run(
        args, cwd=cwd, env=env, text=True, check=True,
        stdout=subprocess.PIPE if capture else None, **kwargs,
    )


def digest(content):
    return hashlib.sha256(content).hexdigest()


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".harness-")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(content)
            os.fchmod(file.fileno(), mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def workspace(path):
    return Path(command(["git", "-C", str(path), "rev-parse", "--show-toplevel"],
                        capture=True).stdout.strip()).resolve()


def data_path(path):
    if path:
        return path.expanduser().resolve()
    data = os.environ.get("XDG_DATA_HOME")
    return ((Path(data).expanduser() if data else Path.home() / ".local/share") / "harness-v2").resolve()


@contextlib.contextmanager
def locked(directory, root):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o022:
        raise ValueError("Use a user-owned data directory that only you can write.")
    fd = os.open(directory / "install.lock", os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Two data roots may be proposed for the same checkout. Lock its
        # directory inode without creating a runtime file in the project.
        checkout = os.open(root, os.O_RDONLY)
        try:
            fcntl.flock(checkout, fcntl.LOCK_EX)
            yield
        finally:
            os.close(checkout)


def toolbox(data):
    dep = data / "dependencies"
    dep.mkdir(parents=True, exist_ok=True)
    npm = dep / f"omx-{OMX}"
    lock_bytes = (KIT / "dependencies/package-lock.json").read_bytes()
    if has_symlink(npm, data):
        raise ValueError("Chemin de dépendances OMX symbolique.")
    if npm.exists():
        binary = npm / "node_modules/.bin/omx"
        expected = npm / "node_modules/oh-my-codex/dist/cli/omx.js"
        if (binary.resolve() != expected or not binary.is_file()
                or (npm / ".harness-lock-sha").read_text() != digest(lock_bytes)
                or (npm / "package-lock.json").read_bytes() != lock_bytes):
            raise ValueError("Cache OMX incohérent. Sauvegarde-le avant une nouvelle installation.")
        return
    with tempfile.TemporaryDirectory(dir=dep) as work:
        stage = Path(work) / "npm"
        write(stage / "package.json", (KIT / "dependencies/package.json").read_bytes())
        write(stage / "package-lock.json", lock_bytes)
        command(["npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund",
                 "--cache", str(data / "npm-cache")], cwd=stage)
        write(stage / ".harness-lock-sha", digest(lock_bytes).encode())
        stage.rename(npm)


def hook_pins(root, hook, verify):
    checks = root / ".harness/checks"
    if has_symlink(checks, root) or (checks.exists() and not checks.is_file()):
        raise ValueError("Use a regular file for .harness/checks.")
    return {".harness/hook.py": digest(hook), "verify": digest(verify),
            ".harness/checks": digest(checks.read_bytes()) if checks.exists() else None}


def hook_command(client, operation, pins):
    root = '"$(git rev-parse --show-toplevel)"' if client == "codex" else '"$CLAUDE_PROJECT_DIR"'
    guard = (KIT / "dependencies/hook_guard.py").read_text().strip()
    return f'python3 -I -B -c {shlex.quote(guard)} {root} {operation} {shlex.quote(json.dumps(pins, sort_keys=True))}'


def hook_settings(base, client, pins):
    config = json.loads(base or b"{}")
    if not isinstance(config, dict) or not isinstance(config.get("hooks", {}), dict):
        raise ValueError(f"Expected a JSON hooks object in the {client} configuration.")
    events = config.setdefault("hooks", {})
    for event, operation, timeout in (("UserPromptSubmit", "submit", 12), ("Stop", "stop", 625)):
        entry = {
            "type": "command",
            "command": hook_command(client, operation, pins),
            "timeout": timeout,
        }
        groups = events.setdefault(event, [])
        if not isinstance(groups, list) or any(
                not isinstance(group, dict) or not isinstance(group.get("hooks", []), list)
                or any(not isinstance(item, dict) for item in group.get("hooks", []))
                for group in groups):
            raise ValueError(f"Check the {event} hook groups in the {client} configuration.")
        if not any(item.get("command") == entry["command"]
                   for group in groups for item in group.get("hooks", [])):
            groups.append({"hooks": [entry]})
    return (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode()


def agent_limits(base):
    settings = tomllib.loads(base.decode())
    agents = settings.get("agents")
    if agents is None:
        return base.rstrip() + b"\n\n[agents]\nmax_threads = 3\nmax_depth = 1\n"
    if not isinstance(agents, dict):
        raise ValueError("La configuration Codex doit décrire les limites dans une table [agents].")
    slots = agents.get("max_concurrent_threads_per_session", agents.get("max_threads"))
    depth = agents.get("max_depth")
    if type(slots) is not int or not 1 <= slots <= 3 or type(depth) is not int or depth not in (0, 1):
        raise ValueError("Configure [agents] avec un à trois sous-agents et une profondeur de zéro ou un dans .codex/config.toml.")
    return base


def guidance(base):
    block = (CORE / "AGENTS.md").read_bytes()
    start = b"<!-- HARNESS-V3:START -->"
    end = b"<!-- HARNESS-V3:END -->"
    rendered = start + b"\n" + block.rstrip() + b"\n" + end
    if b"<!-- HARNESS-V2:" in base:
        raise ValueError("This project has a legacy V2 installation. Restore it with the original installer before enrollment.")
    prefix, boundary, remainder = base.partition(start)
    if not boundary:
        if end in base:
            raise ValueError("Incomplete managed block in AGENTS.md.")
        return (base + (b"\n\n" if base else b"") + rendered + b"\n")
    _, boundary, suffix = remainder.partition(end)
    if not boundary or start in remainder or end in suffix or end in prefix:
        raise ValueError("Ambiguous managed blocks in AGENTS.md.")
    return prefix + rendered + suffix


def has_symlink(path, root):
    return any(part.is_symlink() for part in (path, *path.parents) if part.is_relative_to(root))


def install_plan(root, profile, records, state_dir, *, codex_only=False):
    plan = {}

    def add(name, build, mode=0o644):
        path = target_path(root, name)
        current = path.read_bytes() if path.exists() else None
        original = current
        record = records.get(name)
        if record:
            original = None if record["original"] is None else blob(state_dir, record["original"])
        desired = build(original)
        if desired != original or record:
            old_mode = record["mode"] if record else (
                stat.S_IMODE(path.stat().st_mode) if current is not None else None
            )
            plan[name] = (desired, old_mode if original is not None else mode, original, old_mode)

    def asset(source, name=None, content=None):
        target = name or source.relative_to(CORE).as_posix()
        desired = source.read_bytes() if content is None else content

        def create(previous):
            if previous is not None and previous != desired:
                raise ValueError(f"File already exists. Reconcile it before installation: {target}")
            return desired

        add(target, create, stat.S_IMODE(source.stat().st_mode))

    if profile in ("core", "natif", "complet"):
        guide_name = "AGENTS.md"
        if codex_only:
            override = target_path(root, "AGENTS.override.md")
            if override.exists() and override.stat().st_size:
                guide_name = override.name
        for name in ({"AGENTS.md", guide_name} if codex_only else {guide_name}):
            guide = target_path(root, name)
            if name not in records and guide.exists() and b"<!-- HARNESS-V3:" in guide.read_bytes():
                raise ValueError("This checkout already has managed instructions. Use the original private state or restore the legacy installation before enrollment.")
        add(guide_name, lambda base: guidance(base or b""))
        if not codex_only:
            add("CLAUDE.md", lambda base: (
                base if base and b"@AGENTS.md" in base.splitlines()
                else (base or b"").rstrip() + b"\n\n@AGENTS.md\n"
            ))
        for path in sorted(CORE.rglob("*")):
            if codex_only and ".claude" in path.relative_to(CORE).parts:
                continue
            if (path.is_file() and path.name not in ("AGENTS.md", "CLAUDE.md", "verify")
                    and path.suffix in (".py", ".md", ".toml")):
                asset(path)
        add("verify", lambda base: base if base is not None else (CORE / "verify").read_bytes(), 0o755)
        if (root / "verify").exists() and not os.access(root / "verify", os.X_OK):
            raise ValueError("Make the existing verify executable before enrollment.")
        def limits(base):
            if codex_only and base and "agents" in tomllib.loads(base.decode()):
                return base
            return agent_limits(base or b"")

        add(".codex/config.toml", limits)
        verify = plan["verify"][0] if "verify" in plan else (root / "verify").read_bytes()
        pins = hook_pins(root, (CORE / ".harness/hook.py").read_bytes(), verify)
        for client, name in (("codex", ".codex/hooks.json"), ("claude", ".claude/settings.json")):
            if codex_only and client == "claude":
                continue
            add(name, lambda base, client=client: hook_settings(base, client, pins))

    if profile in ("core", "superpowers", "complet"):
        origin = KIT / "dependencies/superpowers"
        manifest_bytes = (origin / "source.json").read_bytes()
        inventory = json.loads(manifest_bytes)
        if digest(manifest_bytes) != SKILL_INVENTORY_SHA256 or inventory["commit"] != SUPERPOWERS_COMMIT:
            raise ValueError("Unexpected Superpowers revision.")
        for name, checksum in inventory["sha256"].items():
            source = origin / name
            if (source.resolve() != source or not source.is_relative_to(origin)
                    or ".." in Path(name).parts or digest(source.read_bytes()) != checksum):
                raise ValueError(f"Superpowers integrity check failed for {name}.")
            if name == "LICENSE":
                asset(source, ".harness/licenses/Superpowers-MIT")
                continue
            folder, skill, rel = name.split("/", 2)
            if folder != "skills" or skill not in SKILLS:
                raise ValueError(f"Objet Superpowers hors périmètre : {name}")
            for client in ((".agents",) if codex_only else (".agents", ".claude")):
                content = None
                if profile != "superpowers" and client == ".claude" and rel == "SKILL.md":
                    raw = source.read_bytes()
                    content = raw.replace(b"---\n", b"---\ndisable-model-invocation: true\n", 1)
                asset(source, f"{client}/skills/{skill}/{rel}", content)
            if profile != "superpowers" and rel == "SKILL.md":
                asset(KIT / "dependencies/superpowers-policy.yaml",
                      f".agents/skills/{skill}/agents/openai.yaml")
    return plan


def configured_omx(data):
    # OMX stores absolute hook paths. Build a fresh profile when the data root moves.
    location = digest(os.fsencode(data))[:12]
    profile = data / "profiles" / f"omx-{OMX}-{location}"
    binary = data / "dependencies" / f"omx-{OMX}" / "node_modules/.bin/omx"
    env = os.environ.copy()
    env["PATH"] = str(binary.parent) + os.pathsep + env["PATH"]
    env["OMX_AUTO_UPDATE"] = "0"
    env["OMX_NATIVE_CACHE_DIR"] = str(data / "native")
    env["CODEX_HOME"] = str(profile / ".codex")
    return profile, binary, env


def prepare_omx(data):
    profile, binary, env = configured_omx(data)
    stamp = str(binary.resolve()).encode()
    if (profile / ".ready").is_file() and (profile / ".ready").read_bytes() == stamp:
        return
    profile.mkdir(parents=True, exist_ok=True)
    command(["git", "init", "-q"], cwd=profile)
    env.pop("CODEX_HOME")
    # OMX owns all generated files in this private, dedicated project.
    command([str(binary), "setup", "--scope", "project", "--legacy", "--merge-agents",
             "--mcp", "none", "--enable-team"], cwd=profile, env=env, stdin=subprocess.DEVNULL)
    codex_home = profile / ".codex"
    write(codex_home / "AGENTS.md", (profile / "AGENTS.md").read_bytes())
    for name in ("config.toml", "hooks.json"):
        path = codex_home / name
        if not path.is_file():
            raise ValueError(f"Le setup officiel OMX n’a pas généré {name}.")
    write(profile / ".ready", stamp)


def metadata(path):
    return json.loads(path.read_text()) if path.exists() else None


def store_json(path, value):
    if value is None:
        path.unlink(missing_ok=True)
    else:
        write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode(), 0o600)


def blob(state_dir, checksum):
    if len(checksum) != 64 or any(c not in "0123456789abcdef" for c in checksum):
        raise ValueError("Invalid digest in the manifest.")
    path = state_dir / "backup" / checksum
    if has_symlink(path, state_dir):
        raise ValueError("Unexpected symbolic link in the backup directory.")
    content = path.read_bytes()
    if digest(content) != checksum:
        raise ValueError("Backup integrity check failed. Restore your private state backup.")
    return content


def save_blob(state_dir, content):
    checksum = digest(content)
    path = state_dir / "backup" / checksum
    if path.exists():
        blob(state_dir, checksum)
    else:
        write(path, content, 0o600)
    return checksum


def target_path(root, name):
    rel = Path(name)
    if (rel.is_absolute() or rel.as_posix() != name or not rel.parts or ".." in rel.parts
            or any(part.lower() == ".git" for part in rel.parts)):
        raise ValueError("Invalid path in the manifest.")
    path = root / rel
    if has_symlink(path, root) or (path.exists() and not path.is_file()):
        raise ValueError(f"Unexpected link or file type: {name}")
    return path


def snapshot(path):
    if not path.exists():
        return None
    return [digest(path.read_bytes()), stat.S_IMODE(path.stat().st_mode)]


def original(record):
    return [record["original"], record["mode"]] if record["original"] is not None else None


def finish(root, state_dir, transaction, after_files=None):
    # Before and after hashes make a partial transaction safely replayable.
    paths = []
    for name, (before, after) in transaction["changes"].items():
        target = target_path(root, name)
        current = snapshot(target)
        if current == after:
            continue
        if current != before:
            raise ValueError(f"Local edit preserved. Reconcile the managed file before retrying: {name}")
        content = None if after is None else blob(state_dir, after[0])
        paths.append((target, after, content))
    for target, after, content in paths:
        if after is None:
            target.unlink()
        else:
            write(target, content, after[1])
    if after_files is not None:
        after_files()
    store_json(state_dir / "installation.json", transaction["manifest"])
    store_json(state_dir / "rollback.json", transaction["rollback"])
    (state_dir / "pending.json").unlink()


def transact(root, state_dir, changes, manifest, rollback):
    transaction = {"changes": changes, "manifest": manifest, "rollback": rollback}
    store_json(state_dir / "pending.json", transaction)
    finish(root, state_dir, transaction)


def changes_for(root, state_dir, records, desired):
    changes = {}
    for name in sorted(set(records) | set(desired)):
        target = target_path(root, name)
        current = snapshot(target)
        record = records.get(name)
        if record:
            # The V2 manifest recorded only the mode before installation.
            expected = [record["installed"], record.get("installed_mode", current[1] if current else None)]
            if current != expected:
                raise ValueError(f"Local edit preserved. Reconcile the managed file before retrying: {name}")
        after = desired[name] if name in desired else original(record)
        if current != after:
            if current is not None:
                save_blob(state_dir, target.read_bytes())
            if after is not None:
                blob(state_dir, after[0])
            changes[name] = [current, after]
    return changes


def deploy(root, state_dir, profile, previous):
    records = previous["files"] if previous else {}
    plan = install_plan(root, profile, records, state_dir)
    desired = {}
    next_records = {}
    for name, (content, mode, old, old_mode) in plan.items():
        old_hash = None if old is None else save_blob(state_dir, old)
        new_hash = save_blob(state_dir, content)
        desired[name] = [new_hash, mode]
        next_records[name] = {"installed": new_hash, "installed_mode": mode,
                              "original": old_hash, "mode": old_mode}
    manifest = {"schema": 3, "profile": profile, "files": next_records}
    changes = changes_for(root, state_dir, records, desired)
    if changes or previous != manifest:
        reverse = {name: [after, before] for name, (before, after) in changes.items()}
        rollback = {"changes": reverse, "manifest": previous} if previous else None
        transact(root, state_dir, changes, manifest, rollback)
    print(f"Profil {profile} prêt. {len(changes)} fichier(s) modifié(s).")


def uninstall(root, state_dir, previous):
    if previous:
        changes = changes_for(root, state_dir, previous["files"], {})
        transact(root, state_dir, changes, None, None)
        print("Fichiers et permissions d’origine restaurés.")
    else:
        print("Aucune installation connue pour ce dépôt.")


def rollback_update(root, state_dir):
    last = metadata(state_dir / "rollback.json")
    if last is None:
        raise ValueError("Aucune mise à jour à annuler.")
    for name, (before, _) in last["changes"].items():
        if snapshot(target_path(root, name)) != before:
            raise ValueError(f"Local edit preserved. Reconcile the managed file before retrying: {name}")
    transact(root, state_dir, last["changes"], last["manifest"], None)
    print("Version précédente du dépôt restaurée.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "update", "uninstall", "rollback", "omx", "omx-login"))
    parser.add_argument("repo", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--profile", choices=PROFILES)
    arguments = sys.argv[1:]
    split = arguments.index("--") if "--" in arguments else len(arguments)
    options = parser.parse_args(arguments[:split])
    forwarded = arguments[split + 1:]
    root = workspace(options.repo)
    data = data_path(options.data_dir)
    if data == root or data.is_relative_to(root):
        parser.error("--data-dir doit être hors du dépôt.")
    state_dir = data / "repositories" / digest(os.fsencode(root))[:20]
    if options.action in ("omx", "omx-login"):
        profile, binary, env = configured_omx(data)
        if not (profile / ".ready").is_file():
            parser.error("Installe d’abord le profil omx ou complet.")
        env.pop("OMX_ROOT", None)
        env["OMX_STATE_ROOT"] = str(state_dir / "runtime")
        os.chdir(root)
        if options.action == "omx-login":
            os.execvpe("codex", ["codex", "login", *forwarded], env)
        if not forwarded or forwarded[0] == "exec":
            prefix = forwarded[:1]
            forwarded = [*prefix, "-c", "agents.max_threads=3",
                         "-c", "agents.max_depth=1", *forwarded[1:]]
        os.execve(binary, [str(binary), *forwarded], env)
    with locked(data, root):
        if has_symlink(state_dir, data):
            raise ValueError("Répertoire d’état symbolique inattendu.")
        for name in ("installation.json", "rollback.json", "pending.json", "backup"):
            if has_symlink(state_dir / name, data):
                raise ValueError("Chemin d’état symbolique inattendu.")
        pending = metadata(state_dir / "pending.json")
        if pending:
            finish(root, state_dir, pending)
        previous = metadata(state_dir / "installation.json")
        if options.action == "uninstall":
            uninstall(root, state_dir, previous)
        elif options.action == "rollback":
            rollback_update(root, state_dir)
        else:
            if options.action == "update" and previous is None:
                raise ValueError("Installation inconnue. Vérifie le chemin --data-dir.")
            profile = options.profile or (previous["profile"] if previous else "core")
            if previous and previous["profile"] != profile:
                raise ValueError("Désinstalle le profil actif avant d’en sélectionner un autre.")
            if profile in ("omx", "complet"):
                toolbox(data)
                prepare_omx(data)
            deploy(root, state_dir, profile, previous)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
