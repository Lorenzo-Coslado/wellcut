"""Hooks locaux. État de vérification par checkout et session, sans texte du chat."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("trivial", "cible", "intermediaire", "complexe", "critique")
TAGS = {f"[{label}]": level for level, label in enumerate(LABELS)}
TAGS.update({f"[n{n}]": n for n in range(5)})
TAGS["[simple]"] = 0


def snapshot():
    """Un état indéterminé déclenche verify. Aucun contenu Git n’est enregistré."""
    deadline = time.monotonic() + 6

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=ROOT, timeout=max(0.1, deadline - time.monotonic()), stderr=subprocess.DEVNULL,
        )

    head = git("rev-parse", "--verify", "HEAD")  # dépôt sans commit : contrôle conservateur
    status = git("status", "--porcelain=v1", "--no-renames", "-z", "-uall")
    digest = hashlib.sha256(head + status)
    if status:
        digest.update(git("diff", "--cached", "--raw", "--no-renames", "--no-abbrev", "-z"))
    remaining = 16 * 1024 * 1024
    for entry in status.split(b"\0"):
        if not entry:
            continue
        if time.monotonic() > deadline:
            return None
        path = ROOT / os.fsdecode(entry[3:])
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        digest.update(str(info.st_mode).encode())
        if stat.S_ISLNK(info.st_mode):
            digest.update(os.fsencode(os.readlink(path)))
        elif stat.S_ISREG(info.st_mode):
            remaining -= info.st_size
            if remaining < 0:
                return None
            with path.open("rb") as file:
                digest.update(hashlib.file_digest(file, "sha256").digest())
        else:
            return None
    return digest.hexdigest()


def observed_tree():
    try:
        return snapshot()
    except (OSError, subprocess.SubprocessError):
        return None


def state_directory():
    root = Path(tempfile.gettempdir()) / f"harness-v3-{os.getuid()}"
    project = hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:20]
    for path in (root, root / project):
        path.mkdir(mode=0o700, exist_ok=True)
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise OSError("Répertoire privé de suivi inaccessible.")
    return path


def save(path, record):
    if path:
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as file:
            try:
                json.dump(record, file, ensure_ascii=False)
                file.flush()
                os.replace(file.name, path)
            finally:
                Path(file.name).unlink(missing_ok=True)


def read(path):
    if path and path.is_file() and not path.is_symlink():
        return json.loads(path.read_text())
    return {}


def verify():
    setting = ROOT / ".harness/verify-timeout"
    seconds = 120
    try:
        fd = os.open(setting, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except FileNotFoundError:
        pass
    else:
        with os.fdopen(fd, "rb") as file:
            if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
                raise ValueError("Le délai doit être un fichier ordinaire.")
            value = file.read(17)
            if len(value) > 16 or not value.strip().isdigit():
                raise ValueError("Format du délai incorrect.")
            seconds = int(value.strip())
    if not 1 <= seconds <= 600:
        raise ValueError("Le délai doit être compris entre 1 et 600 secondes.")
    runtime = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL",
               "VIRTUAL_ENV") if k in os.environ}
    runtime["CI"] = "1"
    with subprocess.Popen([str(ROOT / "verify")], cwd=ROOT, env=runtime, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          start_new_session=True) as process:
        try:
            code = process.wait(timeout=seconds)
            return "réussi" if code == 0 else f"échec (code {code})"
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            return f"délai dépassé ({seconds} s)"


def run(action):
    directory = state_directory()
    if action in ("report", "purge"):
        for path in sorted(directory.glob("*.json"), key=lambda p: p.stat().st_mtime):
            if action == "purge":
                path.unlink()
            else:
                record = read(path)
                record.pop("baseline", None)
                print(json.dumps(record, ensure_ascii=False))
        return
    event = json.load(sys.stdin)
    session = event.get("session_id")
    path = directory / (hashlib.sha256(session.encode()).hexdigest() + ".json") if session else None
    if action == "submit":
        for old in directory.glob("*.json"):
            if old.stat().st_mtime < time.time() - 7 * 86400:
                old.unlink(missing_ok=True)
        prompt = event.get("prompt", "").lstrip().split(maxsplit=1)
        level = TAGS.get(prompt[0].lower()) if prompt else None
        baseline = observed_tree()
        previous = read(path)
        resume = None
        last = previous.get("verification")
        if last and last not in ("réussi", "inchangé"):
            resume = "échec précédent"
        elif previous and not last:
            resume = previous.get("resume")
            if not resume and (baseline is None or baseline != previous.get("baseline")):
                resume = "tour interrompu"
        save(path, {"started": int(time.time()), "requested_level": level,
                    "baseline": baseline, "attempts": [], "resume": resume, "phase": "soumis"})
        messages = []
        if level is not None:
            method = ("Make the requested change and verify the result." if level < 2 else
                      "Consult .harness/workflow.md for the required evidence and responsibilities.")
            messages.append(f"Wellcut · level {level}. {method}")
        if resume:
            reason = ("The previous check failed or was incomplete." if resume == "échec précédent"
                      else "The interrupted turn left changes to verify.")
            messages.append(reason + " Verify the result before reporting completion.")
        if messages:
            message = " ".join(messages)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                              "additionalContext": message}, "systemMessage": message}))
        return

    record = read(path)
    attempts = record.setdefault("attempts", [])
    baseline = record.get("baseline")
    unchanged = bool(baseline) and not attempts and not event.get("stop_hook_active") and baseline == observed_tree()
    if unchanged and not record.get("resume"):
        message = "Skipped ./verify. The Git worktree is unchanged since the start of this turn."
        record["verification"] = "inchangé"
    else:
        started = time.monotonic()
        try:
            result = verify()
        except (ValueError, OSError) as exc:
            result = f"incomplet ({type(exc).__name__})"
        attempts.append({"result": result, "seconds": round(time.monotonic() - started, 3)})
        record["verification"] = result
        display = result.replace("réussi", "passed").replace("échec (code ", "failed (exit ")
        display = display.replace("délai dépassé", "timed out").replace("incomplet", "incomplete")
        message = f"./verify {display}."
        if result != "réussi":
            message += " Run ./verify for the full output. Preserve pre-existing changes."
            if path and not unchanged and not event.get("stop_hook_active") and len(attempts) == 1:
                record["phase"] = "reprise demandée"
                save(path, record)
                print(json.dumps({"decision": "block", "reason": message}))
                return
    record["phase"] = "arrêt autorisé"
    save(path, record)
    print(json.dumps({"systemMessage": f"Wellcut · {message}"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("submit", "stop", "report", "purge"))
    try:
        run(parser.parse_args().action)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"systemMessage": f"Wellcut · observation incomplete ({type(error).__name__}). Run ./verify manually."}))
        sys.exit(1)
