"""Wellcut management CLI. The launcher uses isolated Python import paths."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
VERSION = json.loads((BASE / "package.json").read_text())["version"]
if sys.version_info < (3, 11) or os.name != "posix":
    sys.exit("wellcut requires Python 3.11+ on macOS or Linux.")
sys.path.insert(0, str(BASE))
from product import lifecycle
from product.inspect_project import clients, detect, reports

ACTIONS = {
    "init": "Equip this Git worktree", "status": "Inspect project or global configuration",
    "doctor": "Check dependencies, project configuration and verification",
    "enable": "Activate managed components", "disable": "Restore the underlying configuration",
    "update": "Apply the installed CLI version to a registered project",
    "rollback": "Restore the saved project generation", "uninstall": "Remove managed components",
    "projects": "List registered worktrees", "report": "Read local hook observations"
}


def root_for(path):
    if not shutil.which("git"):
        raise ValueError("Git is required. Install Git and retry.")
    result = subprocess.run(["git", "-C", str(path), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError("Open a Git worktree, or initialize a new project with git init.")
    return Path(result.stdout.rstrip("\n")).resolve()


def terminal(text):
    return "".join(c if c.isprintable() else " " for c in str(text))


def line(key, value):
    print(f"{key:14}{terminal(value)}")


def terminal_style(ascii_only):
    interactive = sys.stdout.isatty() and os.getenv("TERM") != "dumb"
    unicode_ok = interactive and not ascii_only
    try:
        "✓ ·".encode(sys.stdout.encoding or "ascii")
    except UnicodeEncodeError:
        unicode_ok = False
    green = ""
    if interactive and "NO_COLOR" not in os.environ:
        background = os.getenv("COLORFGBG", "").split(";")[-1]
        green = {"7": "\033[38;2;22;101;52m", "15": "\033[38;2;22;101;52m",
                 "0": "\033[38;2;134;239;172m", "8": "\033[38;2;134;239;172m"}.get(background, "\033[32m")
    tick = "✓" if unicode_ok else "[ok]"
    return (green + tick + "\033[0m" if green else tick), (" · " if unicode_ok else " / ")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wellcut", description="Better agents. Less complexity.")
    parser.add_argument("--version", action="version", version=f"wellcut {VERSION}")
    parser.add_argument("--ascii", action="store_true", help="use ASCII terminal symbols")
    subs = parser.add_subparsers(dest="action", required=True, metavar="COMMAND")
    for action, description in ACTIONS.items():
        cmd = subs.add_parser(action, help=description, description=description)
        cmd.add_argument("--json", action="store_true", help="emit structured output")
        cmd.add_argument("--ascii", action="store_true", default=argparse.SUPPRESS,
                         help="use ASCII terminal symbols")
        scope = cmd.add_mutually_exclusive_group()
        if action not in ("projects", "report", "doctor"):
            scope.add_argument("--global", dest="global_scope", action="store_true",
                             help="manage optional guidance in the active Codex home")
        if action != "projects":
            scope.add_argument("--project", type=Path, default=Path.cwd(), metavar="PATH")
        if action in ("doctor", "status"):
            cmd.add_argument("--hooks", action="store_true", help="ask the local Codex CLI for hook trust")
        if action == "update":
            scope.add_argument("--all", action="store_true", help="update all registered enabled projects")
    if not (sys.argv[1:] if argv is None else argv):
        parser.print_help()
        return 0
    args = parser.parse_args(argv)
    action = args.action
    global_scope = getattr(args, "global_scope", False)
    if global_scope and getattr(args, "hooks", False):
        parser.error("--hooks inspects project hooks. Select a project scope.")
    try:
        result, code = perform(args, action, global_scope)
        if args.json:
            print(json.dumps(result, ensure_ascii=True, indent=2))
        else:
            render(action, result, args.ascii)
        return code
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        message = terminal(exc)
        print(json.dumps({"error": message}) if args.json else f"wellcut: {message}", file=sys.stderr)
        return 1


def perform(args, action, global_scope):
    if action == "projects":
        return {"projects": lifecycle.projects()}, 0
    if getattr(args, "all", False):
        results = []
        for project in lifecycle.projects():
            if project["state"] != "enabled":
                continue
            root = Path(project["root"])
            try:
                if root_for(root) != root:
                    raise ValueError("Registered worktree moved.")
                outcome = lifecycle.run("update", root)
                results.append({"root": str(root), "changed": outcome["changed"]})
            except (OSError, ValueError) as exc:
                results.append({"root": str(root), "error": str(exc)})
        return {"updates": results}, int(any("error" in row for row in results))
    root = args.project if global_scope else root_for(args.project)
    if action == "report":
        return {"observations": reports(root)}, 0
    inspect = action in ("init", "status", "doctor") and not global_scope
    if inspect:
        current = lifecycle.run("status", root)
        project = detect(root, "verify" in current["managed_files"])
    result = lifecycle.run("status" if action == "doctor" else action, root, global_scope=global_scope)
    result["cli_version"] = VERSION
    if inspect:
        recent = reports(root)
        result.update(detection=project, last_observation=recent[-1] if recent else None,
                      hook_trust="Unknown. Use wellcut status --hooks for the local CLI profile.")
        if result["state"] == "absent":
            for name in ("AGENTS.md", "AGENTS.override.md"):
                guide = root / name
                if guide.is_file() and guide.resolve() == guide and guide.stat().st_size <= 1024 * 1024:
                    if b"<!-- HARNESS-V3:START -->" in guide.read_bytes():
                        result.setdefault("warnings", []).append(
                            "Managed instructions exist without a local registration. Codex may load committed files. "
                            "Inspect their origin before enrolling this checkout.")
                        break
        if ((root / "AGENTS.override.md").is_file() and (root / "AGENTS.override.md").stat().st_size
                and "AGENTS.override.md" not in result["managed_files"]):
            result.setdefault("warnings", []).append("AGENTS.override.md takes precedence over AGENTS.md.")
    if result.get("pending"):
        result.setdefault("warnings", []).append("Interrupted transaction. Retry the original lifecycle command.")
    if inspect and result["state"] == "enabled":
        from product.native import declarations
        result["hook_integrity"] = declarations(root)
        result["components"] = {name: all((root / p).is_file() and (root / p).resolve() == root / p for p in paths)
                                for name, paths in {
            "Instructions": ["AGENTS.override.md" if "AGENTS.override.md" in result["managed_files"] else "AGENTS.md"], "Review agent": [".codex/agents/revue_diff.toml"],
            "Superpowers": [".agents/skills/" + skill + "/SKILL.md" for skill in
                           ("test-driven-development", "systematic-debugging")],
            "Memory": [".harness/memory/search.py"], "Verification": ["verify"],
            "Hooks": [".codex/hooks.json", ".harness/hook.py"]}.items()}
    if getattr(args, "hooks", False) and not global_scope:
        from product.native import inspect_hooks
        result["hook_trust"] = inspect_hooks(root)
    if action == "doctor":
        presence, versions = clients()
        result.update(clients_detected=presence, versions=versions, python=sys.version.split()[0],
                      git=shutil.which("git"), writable=os.access(root, os.W_OK))
        unresolved = (result.get("conflicts") or project["issues"] or not result["writable"]
                      or result.get("pending") or not result.get("hook_integrity", {}).get("matches")
                      or result["state"] != "enabled" or (args.hooks and not result["hook_trust"]["approved"]))
        return result, int(bool(unresolved))
    return result, int(bool(result.get("conflicts") or result.get("pending")))


def outcome(value):
    translations = {"réussi": "passed", "inchangé": "skipped (unchanged)", "soumis": "submitted",
                    "reprise demandée": "retry requested", "arrêt autorisé": "stop allowed"}
    if isinstance(value, str):
        return translations.get(value, value.replace("échec (code ", "failed (exit ")
                                .replace("délai dépassé", "timed out").replace("incomplet", "incomplete"))
    return "unknown"


def render(action, result, ascii_only=False):
    tick, separator = terminal_style(ascii_only)
    if action == "projects":
        if not result["projects"]:
            print("No registered projects.")
        for row in result["projects"]:
            line(row["state"], separator.join((row["root"], row["version"], f"{len(row['conflicts'])} conflicts")))
        return
    if "updates" in result:
        if not result["updates"]:
            print("No enabled projects to update.")
        for row in result["updates"]:
            detail = row.get("error") or f"{len(row['changed'])} files changed"
            line("Failed" if "error" in row else "Updated", row["root"] + separator + detail)
        return
    if action == "report":
        if not result["observations"]:
            print("No local hook observations.")
        for row in result["observations"]:
            started = row.get("started")
            if type(started) is int and 0 <= started < 253402214400:
                line("Turn started", datetime.fromtimestamp(started).astimezone().isoformat(timespec="seconds"))
            line("Last phase", outcome(row.get("phase")))
            for attempt in row.get("attempts", []):
                line("Verification", f"{outcome(attempt.get('result'))} ({attempt.get('seconds')} s)")
            if not row.get("attempts"):
                line("Verification", outcome(row.get("verification")))
        return
    print(f"wellcut v{VERSION}")
    if action == "init":
        print("Better agents. Less complexity.\n")
    if result["scope"] == "project":
        line("Project", Path(result["root"]).name)
    if result["scope"] == "global" or action != "init":
        line("Location", result["root"])
        line("Scope", result["scope"])
        line("State", result["state"])
    if "detection" in result:
        d = result["detection"]
        line("Detected", separator.join(d["stack"]) or "Git")
        if action != "init":
            line("Checks", ", ".join(d["commands"]) or "Needs configuration")
        for issue in d["issues"]:
            line("Check setup", issue)
        if action != "init" and "hook_integrity" in result:
            line("Declarations", result["hook_integrity"]["detail"])
        trust = result["hook_trust"]
        if isinstance(trust, dict):
            trust = ", ".join(f"{e} {v}" for e, v in trust["events"].items()) or trust["detail"]
        if action != "init":
            line("Hook trust", trust)
            record = result["last_observation"]
            line("Last check", outcome(record.get("verification") or record.get("phase")) if record else "No observation")
    if result.get("version") and action != "init":
        line("Installed", result["version"])
    if action != "init":
        line("Managed files", len(result["managed_files"]))
    if action != "init" and result.get("components"):
        line("Present", ", ".join(n for n, present in result["components"].items() if present))
    for key in ("conflicts", "warnings"):
        for item in result.get(key, []):
            line({"conflicts": "Conflict", "warnings": "Warning"}[key], item)
    if action == "doctor":
        line("Python", result["python"])
        line("Versions", ", ".join(f"{n} {v}" for n, v in result["versions"].items()))
        line("Writable", result["writable"])
        line("Detected apps", ", ".join(n for n, present in result["clients_detected"].items() if present) or "None")
    if action not in ("status", "doctor"):
        if result.get("conflicts") or result.get("pending"):
            return
        if action == "init" and result["scope"] == "project":
            components = result["components"]
            print()
            for name, message in (("Instructions", "Karpathy guidelines configured"),
                                  ("Superpowers", "Superpowers skills installed"),
                                  ("Hooks", "Codex hook declarations configured"),
                                  ("Verification", "Project verification configured"),
                                  ("Memory", "Project memory initialized")):
                configured = components[name]
                if name == "Hooks":
                    configured = configured and result["hook_integrity"]["matches"]
                if name == "Verification":
                    configured = configured and not result["detection"]["issues"]
                if configured:
                    print(f"{tick} {message}")
                else:
                    print(f"[!] {name} needs review. Run wellcut doctor.")
            print("\nReview ./verify and .codex/hooks.json. Open Codex to review hook approvals.")
            return
        message = f"Updated {len(result['changed'])} files." if result["changed"] else "No files changed."
        print(f"{tick} {message}")
        if result["changed"]:
            print("Start a new Codex session to load this configuration.")
        if result["state"] == "enabled" and result["scope"] == "project":
            print("Review ./verify and .codex/hooks.json. Approve both hooks in your Codex client.")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    sys.exit(main())
