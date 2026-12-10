"""Install a local npm archive and exercise its CLI in a disposable Git worktree."""
import argparse
import errno
import hashlib
from html import escape
import json
import os
from pathlib import Path
import pty
import re
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parents[1]
SGR = re.compile(r"\x1b\[([0-9;]*)m")
PROJECT_GUIDE = "Use the project's existing test command.\n"


def terminal_run(args, repo, env):
    """The CLI chooses its own formatting when connected to this pseudoterminal."""
    master, slave = pty.openpty()
    try:
        try:
            process = subprocess.Popen(args, cwd=repo, env=env, stdin=subprocess.DEVNULL,
                                       stdout=slave, stderr=slave)
        finally:
            os.close(slave)
        chunks = []
        while True:
            try:
                chunk = os.read(master, 8192)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                break
            if not chunk:
                break
            chunks.append(chunk)
        output = b"".join(chunks).decode("utf-8").replace("\r\n", "\n")
        if process.wait():
            raise RuntimeError(f"{args[0]} failed: {output}")
        return output
    finally:
        os.close(master)


def capture(archive, *, theme=None, probe_codex=False):
    with archive.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    transcript = [f"npm archive SHA-256  {checksum}"]
    screen = ""
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory).resolve()
        repo = tmp / "parcel"
        repo.mkdir()
        prefix = tmp / "tools"
        profile = tmp / "codex"
        profile.mkdir()
        home = tmp / "home"
        home.mkdir()
        env = {**os.environ, "HOME": str(home), "WELLCUT_DATA_HOME": str(tmp / "state"),
               "CODEX_HOME": str(profile), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "NO_COLOR": "1", "TMPDIR": str(tmp), "NPM_CONFIG_USERCONFIG": os.devnull,
               "PATH": str(prefix / "bin") + os.pathsep + os.environ["PATH"]}

        def run(args, *, show=True, label=None, stdin=None):
            p = subprocess.run(args, cwd=repo, env=env, input=stdin, text=True, capture_output=True)
            if p.returncode:
                raise RuntimeError(f"{args[0]} returned {p.returncode}: {p.stdout}{p.stderr}")
            if show:
                command = label or " ".join(map(str, args))
                body = (p.stdout + p.stderr).strip().replace(str(repo), "~/parcel").replace(str(tmp), "$demo_tmp")
                transcript.append(f"$ {command}\n{body}")
            return p.stdout

        run(["npm", "install", "-g", "--offline", "--prefix", str(prefix), "--cache", str(tmp / "cache"),
             "--no-audit", "--no-fund", "--ignore-scripts", str(archive)],
            label='npm install -g --offline --prefix "$demo_tools" --cache "$demo_cache" '
                  f'--no-audit --no-fund --ignore-scripts ./{archive.name}')
        run(["git", "init", "-q"], show=False)
        (repo / "AGENTS.md").write_text(PROJECT_GUIDE)
        test = repo / "test_fee.py"
        test.write_text("import unittest\nfrom fee import charge\nclass TestFee(unittest.TestCase):\n"
                        "    def test_threshold(self): self.assertEqual(charge(5000), 0)\n")
        impl = repo / "fee.py"
        impl.write_text("def charge(total):\n    return 0 if total > 5000 else 300\n")
        if theme:
            tty_env = dict(env, TERM="xterm-256color", COLORFGBG="15;0" if theme == "dark" else "0;15",
                           PYTHONIOENCODING="utf-8", LANG="en_US.UTF-8")
            del tty_env["NO_COLOR"]
            output = terminal_run(["wellcut", "init"], repo, tty_env).rstrip().replace(str(repo), "~/parcel")
            screen = "$ wellcut init\n" + output
            transcript.append(SGR.sub("", screen))
        else:
            run(["wellcut", "init"])
        run(["wellcut", "status"])
        if probe_codex:
            run(["codex", "--version"])
            prompt_input = run(["codex", "debug", "prompt-input", "Inspect the fee threshold."], show=False)
            json.loads(prompt_input)
            if PROJECT_GUIDE.strip() not in prompt_input or "Think Before Coding" not in prompt_input:
                raise RuntimeError("The installed guide and fixture instruction must appear in Codex input.")
            transcript.append("Codex prompt-input inspection\n"
                              "Found the fixture instruction and Wellcut guide in model-visible input.")
        run(["git", "add", "."], show=False)
        run(["git", "-c", "user.name=Demo", "-c", "user.email=demo@example.invalid", "commit", "-qm", "fixture"],
            show=False)
        hooks = json.loads((repo / ".codex/hooks.json").read_bytes())["hooks"]

        def hook(event, **fields):
            command = hooks[event][0]["hooks"][0]["command"]
            body = json.dumps({"session_id": "demo", **fields})
            return json.loads(run(["sh", "-c", command], show=False, stdin=body) or "{}")

        hook("UserPromptSubmit", prompt="Check the fee threshold.")
        test.write_text(test.read_text() + "# Check the inclusive boundary.\n")
        failed = hook("Stop")
        if failed.get("decision") != "block":
            raise ValueError("Expected the Stop hook to request a correction.")
        transcript.append("Direct Stop hook test (synthetic event)\n" + failed["reason"])
        impl.write_text(impl.read_text().replace("> 5000", ">= 5000"))
        transcript.append("The demo driver changed the boundary to >= 5000.")
        run(["./verify"])
        hook("Stop", stop_hook_active=True)
        record, = json.loads(run(["wellcut", "report", "--json"], show=False))["observations"]
        if [a["result"] for a in record["attempts"]] != ["échec (code 1)", "réussi"]:
            raise ValueError("Expected a failed and a passing verification in the same report.")
        run(["wellcut", "report"])
        run(["wellcut", "disable"])
        if (repo / "AGENTS.md").read_text() != PROJECT_GUIDE:
            raise ValueError("Disable must restore pre-existing guidance.")
        run(["wellcut", "enable"], show=False)
        run(["wellcut", "uninstall"], show=False)
        if (repo / ".codex/hooks.json").exists():
            raise ValueError("Uninstall must remove the demo hook declarations.")
    return "\n\n".join(transcript) + "\n", screen


def render_screen(screen, theme):
    dark = theme == "dark"
    bg, fg, rim = ("#0B0B0F", "#F9FAFB", "#3F3F46") if dark else ("#F9FAFB", "#0B0B0F", "#D1D5DB")
    lines = screen.splitlines()
    width = max(740, max(len(SGR.sub("", line)) for line in lines) * 10 + 64)
    height = 88 + 23 * len(lines)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">',
        '<title id="title">Wellcut initializing a disposable Python project</title>',
        f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="14" fill="{bg}" stroke="{rim}"/>',
        f'<path d="M1 43.5H{width-1}" stroke="{rim}"/>',
        f'<g font-family="JetBrains Mono, Geist Mono, ui-monospace, Menlo, Consolas, monospace" fill="{fg}">',
        f'<text x="28" y="28" font-size="13">parcel</text>',
    ]
    color = fg
    bold = False
    for i, line in enumerate(lines):
        parts = SGR.split(line)
        fragments = []
        for j, part in enumerate(parts):
            if j % 2:
                codes = [int(n) for n in part.split(";") if n] or [0]
                if codes[:2] == [38, 2] and len(codes) == 5:
                    color = "#" + "".join(f"{n:02x}" for n in codes[2:])
                else:
                    for code in codes:
                        if code == 0:
                            color, bold = fg, False
                        elif code == 1:
                            bold = True
                        elif code == 32:
                            color = "#86EFAC" if dark else "#166534"
            elif part:
                weight = ' font-weight="bold"' if bold else ''
                fragments.append(f'<tspan fill="{color}"{weight}>{escape(part)}</tspan>')
        svg.append(f'<text x="28" y="{79+23*i}" xml:space="preserve" font-size="16">{"".join(fragments)}</text>')
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--probe-codex", action="store_true", help="inspect real CLI input without a model call")
    parser.add_argument("--record", action="store_true", help="write the transcript and both terminal captures")
    args = parser.parse_args()
    archive = args.archive.resolve(strict=True)
    transcript, _ = capture(archive, probe_codex=args.probe_codex)
    print(transcript, end="")
    if args.record:
        for theme in ("light", "dark"):
            _, screen = capture(archive, theme=theme)
            (SOURCE / "assets" / f"terminal-{theme}.svg").write_text(render_screen(screen, theme))
        (SOURCE / "docs/demo-output.txt").write_text(transcript)
