"""Own only files enrolled by this user. All backups and journals live outside Git."""
import errno
import json
import os
from pathlib import Path
import re
import stat
import sys
import tomllib

from runtime import install as engine

VERSION = json.loads((Path(__file__).resolve().parents[1] / "package.json").read_bytes())["version"]
HEX = re.compile(r"[a-f0-9]{64}")
GLOBAL_START = b"<!-- WELLCUT:GLOBAL:START -->"
GLOBAL_GUIDE = GLOBAL_START + b"""
Think Before Coding. Identify assumptions and an observable success criterion.
Simplicity First. Use the smallest change that satisfies the requirement.
Surgical Changes. Preserve unrelated work and repository conventions.
Goal-Driven Execution. Verify the result and report the evidence and limits.
<!-- WELLCUT:GLOBAL:END -->
"""


# Keep historical, shipped paths here when assets are retired. This permits upgrades
# and rollback while confining even a malformed local journal to product files.
V32_FILES = {
    "AGENTS.md", "AGENTS.override.md", "verify", ".codex/config.toml", ".codex/hooks.json",
    ".codex/agents/revue_diff.toml", ".harness/hook.py", ".harness/revue.md",
    ".harness/workflow.md", ".harness/memory/README.md", ".harness/memory/search.py",
    ".harness/licenses/Superpowers-MIT",
}
for skill, files in {
    "test-driven-development": ("SKILL.md", "writing-good-tests.md", "agents/openai.yaml"),
    "systematic-debugging": ("SKILL.md", "root-cause-tracing.md", "defense-in-depth.md",
                             "condition-based-waiting.md", "condition-based-waiting-example.ts",
                             "find-polluter.sh", "agents/openai.yaml"),
}.items():
    V32_FILES.update(f".agents/skills/{skill}/{file}" for file in files)


def _local_path(value):
    path = Path(value).expanduser()
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Use an absolute local path without parent traversal.")
    # Darwin exposes these system aliases for user temp directories.
    if sys.platform == "darwin" and path.parts[1:2] in (("var",), ("tmp",)):
        base = Path("/") / path.parts[1]
        path = base.resolve(strict=True).joinpath(*path.parts[2:])
    if any(parent.is_symlink() for parent in (path, *path.parents)):
        raise ValueError(f"Choose a location without symbolic links: {path}")
    return path


def data_home():
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    return _local_path(os.environ.get("WELLCUT_DATA_HOME", base / "wellcut"))


def _identity(root, scope):
    return engine.digest(os.fsencode(scope) + b"\0" + os.fsencode(root))


def _check_legacy_registration(data, identity):
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    legacy = Path(os.environ.get("TERSO_DATA_HOME", base / "terso")).expanduser().resolve()
    if legacy == data:
        return
    registration = legacy / "installations" / identity
    if any((registration / name).is_file() for name in ("installation.json", "pending.json")):
        raise ValueError("Terso already manages this scope in another private directory. Follow docs/migration.md.")


def _allowed(scope):
    if scope == "global":
        return {"AGENTS.md", "AGENTS.override.md"}
    names = V32_FILES.copy()
    for path in engine.CORE.rglob("*"):
        rel = path.relative_to(engine.CORE)
        if rel.parts[0] in (".codex", ".harness") and path.is_file() and path.suffix in (".md", ".py", ".toml"):
            names.add(str(rel))
    inventory = json.loads((engine.KIT / "dependencies/superpowers/source.json").read_bytes())
    for name in inventory["sha256"]:
        if name.startswith("skills/"):
            names.add(".agents/" + name)
    names.update(f".agents/skills/{skill}/agents/openai.yaml" for skill in engine.SKILLS)
    return names


def _secure_state(data, state):
    for directory in (data, state.parent, state, state / "backup"):
        if directory.is_symlink():
            raise ValueError(f"Unexpected state directory link: {directory.name}")
        if directory.exists():
            meta = directory.stat()
            if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.getuid() or meta.st_mode & 0o022:
                raise ValueError(f"State directory must be owned by you and protected from writes: {directory}")
    if data.exists() and data.stat().st_mode & 0o077:
        raise ValueError("Use a private Wellcut state directory (mode 0700).")
    for name in ("installation.json", "rollback.json", "pending.json"):
        path = state / name
        if path.is_symlink() or path.exists() and not path.is_file():
            raise ValueError(f"Invalid state file: {name}")


def _valid_ref(ref):
    return ref is None or (isinstance(ref, list) and len(ref) == 2 and
                           isinstance(ref[0], str) and HEX.fullmatch(ref[0]) and
                           type(ref[1]) is int and 0 <= ref[1] <= 0o777)


def _check_dirs(dirs, allowed):
    allowed_dirs = {str(p) for name in allowed for p in Path(name).parents if p != Path(".")}
    if not isinstance(dirs, list) or not all(isinstance(d, str) and d in allowed_dirs for d in dirs):
        raise ValueError("Invalid directory inventory in the installation record.")


def _check_manifest(manifest, root, scope, allowed):
    if manifest is None:
        return
    if not (isinstance(manifest, dict) and manifest.get("schema") == 1
            and manifest.get("root") == str(root) and manifest.get("scope") == scope
            and manifest.get("state") in ("disabled", "enabled") and isinstance(manifest.get("version"), str)
            and isinstance(manifest.get("files"), dict) and manifest["files"].keys() <= allowed
            and (manifest["state"] == "enabled" or not manifest["files"])):
        raise ValueError("Invalid installation record. Restore your private state backup.")
    _check_dirs(manifest.get("created_dirs"), allowed)
    for record in manifest["files"].values():
        if not (isinstance(record, dict) and record.keys() >= {"installed", "installed_mode", "original", "mode"}
                and _valid_ref([record["installed"], record["installed_mode"]])
                and (record["mode"] is None if record["original"] is None else
                     _valid_ref([record["original"], record["mode"]]))):
            raise ValueError("Invalid file inventory in the installation record.")


def _check_transition(transition, root, scope, allowed):
    if not (isinstance(transition, dict) and "manifest" in transition and
            isinstance(transition.get("changes"), dict) and transition["changes"].keys() <= allowed):
        raise ValueError("Invalid transaction. Restore your private state backup.")
    _check_manifest(transition["manifest"], root, scope, allowed)
    for pair in transition["changes"].values():
        if not isinstance(pair, list) or len(pair) != 2 or not all(_valid_ref(ref) for ref in pair):
            raise ValueError("Invalid transaction file reference.")


def _summary(root, scope, previous, changed=(), pending=False):
    files = previous["files"] if previous else {}
    conflicts = []
    for name, record in files.items():
        try:
            actual = engine.snapshot(engine.target_path(root, name))
        except (OSError, ValueError):
            actual = None
        if actual != [record["installed"], record["installed_mode"]]:
            conflicts.append(name)
    warnings = []
    if pending:
        warnings.append("Interrupted operation. Repeat the lifecycle command to finish its journal.")
    if scope == "global" and "AGENTS.md" in files:
        override = root / "AGENTS.override.md"
        if override.is_symlink() or override.is_file() and override.stat().st_size:
            warnings.append("AGENTS.override.md takes precedence. Run wellcut update --global to use the active guide.")
    return {"scope": scope, "root": str(root), "state": previous["state"] if previous else "absent",
            "version": previous["version"] if previous else None, "managed_files": sorted(files),
            "conflicts": sorted(conflicts), "changed": sorted(changed), "pending": pending, "warnings": warnings}


def _strip_added(current, original, installed):
    prefix = original or b""
    if not installed.startswith(prefix):
        return None
    added = installed[len(prefix):]
    if not added or current.count(added) != 1:
        return None
    return current.replace(added, b"", 1)


def _strip_agent_limits(current, original, installed):
    """Keep [agents] when later user options still belong to that table."""
    block = b"[agents]\nmax_threads = 3\nmax_depth = 1\n"
    if block not in installed or current.count(block) != 1:
        return None
    expected = tomllib.loads(current.decode())
    agents = expected["agents"]
    if agents.pop("max_threads") != 3 or agents.pop("max_depth") != 1:
        return None
    if not agents:
        del expected["agents"]
    header = b"[agents]\n" if agents else b""
    base = original or b""
    generated = base.rstrip() + b"\n\n" + block
    candidates = []
    if current.startswith(generated):
        # The V3 installer trims trailing whitespace before appending its table.
        # Restore the exact previous bytes when that prefix is otherwise untouched.
        candidates.append(base + (b"\n\n" + header if agents else b"") + current[len(generated):])
    candidates.extend((_strip_added(current, original, installed), current.replace(block, header, 1)))
    for candidate in candidates:
        try:
            if candidate is not None and tomllib.loads(candidate.decode()) == expected:
                return candidate
        except tomllib.TOMLDecodeError:
            continue
    return None


def _strip_hooks(current, original, installed):
    """Remove only complete Wellcut groups. Preserve all unrelated keys and groups."""
    before = json.loads(original or b"{}")
    after = json.loads(installed)
    edited = json.loads(current)
    for key in ("UserPromptSubmit", "Stop"):
        original_groups = before.get("hooks", {}).get(key, [])
        groups = list(after["hooks"][key])
        for group in original_groups:
            groups.remove(group)
        current_groups = edited["hooks"][key]
        for group in groups:
            if current_groups.count(group) != 1:
                return None
            current_groups.remove(group)
        if not current_groups and key not in before.get("hooks", {}):
            del edited["hooks"][key]
    if not edited["hooks"] and "hooks" not in before:
        del edited["hooks"]
    if edited == before:
        return original or b""
    return (json.dumps(edited, indent=2, ensure_ascii=False) + "\n").encode()


def _rebase_shared(root, state, previous):
    if not previous:
        return previous
    files = dict(previous["files"])
    for name in ("AGENTS.md", "AGENTS.override.md", ".codex/config.toml", ".codex/hooks.json"):
        if name not in files:
            continue
        record = files[name]
        path = engine.target_path(root, name)
        actual = engine.snapshot(path)
        if not actual or actual[0] == record["installed"]:
            continue
        current = path.read_bytes()
        installed = engine.blob(state, record["installed"])
        original = engine.blob(state, record["original"]) if record["original"] else None
        try:
            strip = {".codex/hooks.json": _strip_hooks, ".codex/config.toml": _strip_agent_limits}.get(
                name, _strip_added)
            remainder = strip(current, original, installed)
        except (ValueError, KeyError, TypeError, AttributeError):
            remainder = None
        if remainder is None:
            raise ValueError(f"Wellcut's managed section changed in {name}. Save your edit and reconcile it before retrying.")
        original_exists = bool(remainder) or original is not None
        files[name] = {"installed": engine.save_blob(state, current), "installed_mode": actual[1],
                       "original": engine.save_blob(state, remainder) if original_exists else None,
                       "mode": actual[1] if original_exists else None}
    return {**previous, "files": files}


def _global_plan(root, state, records):
    override = engine.target_path(root, "AGENTS.override.md")
    name = "AGENTS.override.md" if override.is_file() and override.stat().st_size else "AGENTS.md"
    guide = engine.target_path(root, name)
    if name in records:
        record = records[name]
        base = engine.blob(state, record["original"]) if record["original"] else None
        mode = record["mode"]
    else:
        base = guide.read_bytes() if guide.exists() else None
        mode = stat.S_IMODE(guide.stat().st_mode) if guide.exists() else None
    for candidate in ("AGENTS.md", "AGENTS.override.md"):
        path = engine.target_path(root, candidate)
        if candidate not in records and path.is_file():
            contents = path.read_bytes()
            if any(marker in contents for marker in (b"<!-- TERSO:GLOBAL:", b"<!-- WELLCUT:GLOBAL:")):
                raise ValueError("Global guidance is already managed. Use its original private state directory.")
    desired = (base + b"\n\n" if base else b"") + GLOBAL_GUIDE
    return {name: (desired, mode if mode is not None else 0o600, base, mode)}


def _planned(root, scope, state, records, allowed):
    try:
        plan = (_global_plan(root, state, records) if scope == "global" else
                engine.install_plan(root, "core", records, state, codex_only=True))
    except (AttributeError, TypeError, KeyError) as error:
        raise ValueError("Check the structure of the existing Codex configuration and hooks.") from error
    if not plan.keys() <= allowed:
        raise ValueError("Installer attempted to manage a file outside the product inventory.")
    new_records, desired = {}, {}
    for name, (content, mode, old, old_mode) in plan.items():
        if content == old and mode == old_mode:
            continue
        if mode & ~0o777 or (old_mode is not None and old_mode & ~0o777):
            raise ValueError(f"Refusing a special permission mode on {name}.")
        new_hash = engine.save_blob(state, content)
        desired[name] = [new_hash, mode]
        new_records[name] = {"installed": new_hash, "installed_mode": mode,
                             "original": engine.save_blob(state, old) if old is not None else None,
                             "mode": old_mode}
    return new_records, desired


def _remove_empty(root, directories):
    for name in sorted(directories, key=lambda n: len(Path(n).parts), reverse=True):
        directory = root / name
        if engine.has_symlink(directory, root):
            continue
        try:
            directory.rmdir()
        except OSError as exc:
            if exc.errno not in (errno.ENOENT, errno.ENOTEMPTY, errno.EEXIST, errno.ENOTDIR):
                raise


def _forget(state):
    # This directory may contain original user configuration. Erase only files of known types.
    backup = state / "backup"
    if backup.exists():
        for path in backup.iterdir():
            if HEX.fullmatch(path.name) and path.is_file() and not path.is_symlink():
                path.unlink()
    _remove_empty(state.parent, [state.name + "/backup", state.name])


def _finish(root, state, journal, allowed):
    directories = journal.get("cleanup_dirs", [])
    _check_dirs(directories, allowed)
    engine.finish(root, state, journal, after_files=lambda: _remove_empty(root, directories))


def _commit(root, state, previous, manifest, changes, rollback, allowed):
    retain = {str(p) for name in (manifest or {}).get("files", {}) for p in Path(name).parents}
    cleanup = set((previous or {}).get("created_dirs", ())) - retain
    journal = {"changes": changes, "manifest": manifest, "rollback": rollback,
               "cleanup_dirs": sorted(cleanup)}
    engine.store_json(state / "pending.json", journal)
    _finish(root, state, journal, allowed)


def _change(action, root, scope, state, previous, allowed):
    if action == "status":
        return _summary(root, scope, previous, pending=(state / "pending.json").exists())
    if previous is None and action in ("disable", "uninstall"):
        if action == "uninstall":
            _forget(state)
        return _summary(root, scope, None)
    if previous is None and action in ("update", "enable", "rollback"):
        raise ValueError("This scope is not enrolled. Run wellcut init first.")
    if action == "rollback":
        rollback = engine.metadata(state / "rollback.json")
        if rollback is None:
            raise ValueError("No previous change is available to roll back.")
        _check_transition(rollback, root, scope, allowed)
        # A rollback also restores its manifest. Check unaffected files for local edits.
        if _summary(root, scope, previous)["conflicts"]:
            raise ValueError("Managed files changed. Reconcile local changes before rolling back.")
        for name, (before, _) in rollback["changes"].items():
            if engine.snapshot(engine.target_path(root, name)) != before:
                raise ValueError(f"Rollback would overwrite a local change: {name}")
        next_manifest = rollback["manifest"]
        changes = rollback["changes"]
        _commit(root, state, previous, next_manifest, changes, None, allowed)
    else:
        if action in ("init", "enable") and previous and previous["state"] == "enabled":
            return _summary(root, scope, previous)
        persisted = previous
        previous = _rebase_shared(root, state, previous)
        records = previous["files"] if previous else {}
        enabled = action not in ("disable", "uninstall") and not (
            action == "update" and previous["state"] == "disabled")
        next_records, desired = _planned(root, scope, state, records, allowed) if enabled else ({}, {})
        changes = engine.changes_for(root, state, records, desired)
        dirs = set(previous["created_dirs"] if enabled and previous else ())
        for name in next_records:
            dirs.update(str(parent) for parent in Path(name).parents if not (root / parent).exists())
        next_manifest = None if action == "uninstall" else {
            "schema": 1, "scope": scope, "root": str(root), "version": VERSION,
            "state": "enabled" if enabled else "disabled", "files": next_records,
            "created_dirs": sorted(dirs)}
        if changes or next_manifest != persisted:
            reverse = {name: [after, before] for name, (before, after) in changes.items()}
            rollback = {"changes": reverse, "manifest": previous} if previous and next_manifest else None
            _commit(root, state, previous, next_manifest, changes, rollback, allowed)
    if next_manifest is None:
        _forget(state)
    return _summary(root, scope, next_manifest, changes)


def run(action, root, *, global_scope=False):
    if action not in ("init", "enable", "disable", "update", "rollback", "uninstall", "status"):
        raise ValueError(f"Unknown lifecycle operation: {action}")
    scope = "global" if global_scope else "project"
    root = (_local_path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) if global_scope
            else Path(root).resolve(strict=True))
    data = data_home()
    if root.is_relative_to(data) or data.is_relative_to(root):
        raise ValueError("Keep Wellcut's private data outside the managed project or Codex configuration.")
    if any((parent / ".git").exists() or parent.name.lower() == ".git" for parent in (data, *data.parents)):
        raise ValueError("Place private Wellcut state outside all Git worktrees. It may contain configuration backups.")
    state = data / "installations" / _identity(root, scope)
    _secure_state(data, state)
    if not state.exists() and action in ("status", "uninstall", "disable"):
        _check_legacy_registration(data, state.name)
        return _summary(root, scope, None)
    if global_scope and action == "init":
        root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if not root.is_dir():
        raise ValueError("The managed directory does not exist.")
    allowed = _allowed(scope)
    with engine.locked(data, root):
        _secure_state(data, state)
        _check_legacy_registration(data, state.name)
        pending = engine.metadata(state / "pending.json")
        if pending is not None and action != "status":
            _check_transition(pending, root, scope, allowed)
            if "rollback" not in pending:
                raise ValueError("Incomplete transaction record.")
            if pending["rollback"] is not None:
                _check_transition(pending["rollback"], root, scope, allowed)
            _finish(root, state, pending, allowed)
        previous = engine.metadata(state / "installation.json")
        _check_manifest(previous, root, scope, allowed)
        return _change(action, root, scope, state, previous, allowed)


def projects():
    """Inspect registered roots without creating missing directories or repairing them."""
    data = data_home()
    directory = data / "installations"
    if not directory.exists():
        return []
    if directory.is_symlink():
        raise ValueError("Unexpected installations directory link.")
    items = []
    for state in sorted(directory.iterdir()):
        _secure_state(data, state)
        manifest = engine.metadata(state / "installation.json")
        if manifest is None:
            continue
        if not isinstance(manifest, dict) or not isinstance(manifest.get("root"), str):
            raise ValueError("Invalid installation record.")
        root = Path(manifest["root"])
        scope = manifest.get("scope")
        if scope not in ("global", "project") or not root.is_absolute() or _identity(root, scope) != state.name:
            raise ValueError("Invalid registration identity.")
        _check_manifest(manifest, root, scope, _allowed(scope))
        if scope == "project":
            if root.resolve() != root or not root.is_dir():
                items.append({"root": str(root), "scope": scope, "state": "unavailable",
                              "version": manifest["version"], "conflicts": [], "managed_files": [], "changed": []})
            else:
                items.append(_summary(root, scope, manifest, pending=(state / "pending.json").exists()))
    return items
