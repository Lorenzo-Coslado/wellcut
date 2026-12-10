"""Read-only trust lookup in the local CLI profile via Codex app-server."""
import json
from queue import Empty, Queue
import subprocess
from threading import Thread
import time

from runtime import install as engine
from product.lifecycle import VERSION


def expected_commands(root):
    verify = engine.target_path(root, "verify")
    pins = engine.hook_pins(root, (engine.CORE / ".harness/hook.py").read_bytes(), verify.read_bytes())
    if engine.digest(engine.target_path(root, ".harness/hook.py").read_bytes()) != pins[".harness/hook.py"]:
        raise ValueError("The installed hook differs from this release.")
    return {engine.hook_command("codex", op, pins): event for op, event in
                (("submit", "UserPromptSubmit"), ("stop", "Stop"))}


def declarations(root):
    try:
        g = json.loads(engine.target_path(root, ".codex/hooks.json").read_bytes())["hooks"]
        for command, event in expected_commands(root).items():
            matches = [item for group in g[event] if not group.get("matcher")
                       for item in group["hooks"] if item.get("command") == command
                       and item.get("type") == "command" and not item.get("async")]
            if len(matches) != 1:
                raise ValueError("Review direct scripts and run wellcut update to refresh declarations.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
        return {"matches": False, "detail": str(err)}
    return {"matches": True, "detail": "Both guarded Codex hooks match the direct scripts."}


def inspect_hooks(root):
    events = {}
    try:
        expected = expected_commands(root)
        with subprocess.Popen(["codex", "app-server"], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True) as proc:
            try:
                replies = Queue()

                def collect():
                    for line in proc.stdout:
                        try:
                            replies.put(json.loads(line))
                        except ValueError:
                            continue
                    replies.put(None)

                Thread(target=collect, daemon=True).start()
                deadline = time.monotonic() + 8

                def send(method, params, identifier=None):
                    request = {"method": method, "params": params}
                    if identifier is not None:
                        request["id"] = identifier
                    proc.stdin.write(json.dumps(request) + "\n")
                    proc.stdin.flush()
                    if identifier is not None:
                        while True:
                            answer = replies.get(timeout=max(0, deadline - time.monotonic()))
                            if answer is None:
                                raise ValueError("Codex closed the connection.")
                            if answer.get("id") == identifier:
                                if "error" in answer:
                                    raise ValueError(f"Codex could not complete {method}.")
                                return answer["result"]

                send("initialize", {"clientInfo": {"name": "wellcut", "version": VERSION},
                                    "capabilities": {"experimentalApi": True}}, 0)
                send("initialized", {})
                data = send("hooks/list", {"cwds": [str(root)]}, 1)["data"]
                for row in data:
                    for hook in row["hooks"]:
                        event = expected.get(hook.get("command"))
                        if event and hook.get("sourcePath") == str(root / ".codex/hooks.json"):
                            if hook.get("eventName", "").replace("_", "").lower() == event.lower():
                                if event in events or hook.get("matcher") or hook.get("async"):
                                    return {"approved": False, "events": events,
                                            "detail": "Ambiguous matching hook declarations. Inspect /hooks."}
                                events[event] = hook.get("trustStatus", "unknown")
            finally:
                proc.kill()
    except (OSError, ValueError, Empty, KeyError, TypeError, subprocess.SubprocessError) as error:
        return {"approved": False, "detail": str(error) or "Codex inspection timed out.", "events": events}
    return {"approved": len(events) == 2 and all(v == "trusted" for v in events.values()), "events": events,
            "detail": "Local CLI profile only." if events else "No matching declarations visible in this profile."}
