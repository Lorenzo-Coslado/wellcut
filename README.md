<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/branding/logo-dark.svg">
  <img src="assets/branding/logo-light.svg" width="216" alt="wellcut">
</picture>

# Better agents. Less complexity.

An open-source, native-first harness for Codex. Wellcut gives your agent a project check to run, a debugging procedure to follow and a place to leave the next session a checkpoint.

## Quickstart

You need Git, Node.js 18+, npm and Python 3.11+ on your PATH. For agent sessions, use your existing Codex client and account.

```sh
npm install -g wellcut
cd /path/to/your/git-project
wellcut init
codex
```

For a one-time setup, run `npx wellcut init` in your Git worktree. [npm package](https://www.npmjs.com/package/wellcut) · [Release archives and checksums](https://github.com/Lorenzo-Coslado/wellcut/releases/tag/v1.0.0)

Read the installed diff and run `./verify`. In Codex CLI, open `/hooks` to review the two project hooks. If Wellcut cannot infer your CI command, put it in an executable `.harness/checks` and run `wellcut update`. Coming from Terso? Start with the [migration guide](docs/migration.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/terminal-dark.svg">
  <img src="assets/terminal-light.svg" width="730" alt="The packaged CLI initializes a Python worktree and asks for native hook review.">
</picture>

## What happens in a session

| When | What you get |
|---|---|
| You open a worktree | Codex reads a short project guide based on four Karpathy principles. Existing project instructions stay in place. |
| You ask for a change | The guide favors surgical edits and proportionate checks. Two optional Superpowers skills cover test-driven development and systematic debugging. |
| Codex finishes an edit | An approved Stop hook runs the project verifier. A failed check can send the agent back to the change. |
| You start a fresh chat | A Markdown checkpoint records the goal, the last check and the next step. The new session can recover it from project memory. |

```text
Git worktree → wellcut init → your local Codex client
                                  ↓
                           change → ./verify
                                  ↓
                           project checkpoint
```

## Commands

| Command | Use |
|---|---|
| `wellcut status --hooks` | Inspect enrollment and hook trust in the local CLI profile. |
| `wellcut doctor` · `wellcut report` | Diagnose setup or read observed verification attempts. |
| `wellcut disable` · `wellcut enable` | Pause or resume managed configuration. |
| `wellcut update` · `wellcut rollback` | Apply the installed CLI version or restore a saved generation. |
| `wellcut projects` · `wellcut uninstall` | List local registrations or remove the current one. |

For script output, use `wellcut status --json`. Global guidance is opt-in. The [user guide](docs/user-guide.md) covers ownership, updates and removal.

## Compatibility

The package lifecycle and unit suite pass on macOS arm64 and Debian 12 arm64. The [CI workflow](https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml) tests macOS and Ubuntu. Codex CLI, Desktop, VS Code and Zed have different trust and hook behavior. See the [per-client evidence and manual check](docs/compatibility.md) and the [recorded CLI demo](docs/demo.md).

## Benchmarks

In a small historical experiment, native Codex and the frozen harness each delivered all four held-out tasks. Across seven change trials, native Codex demonstrated six regression tests and the harness seven. These measurements predate the public CLI. [Method and observations](docs/benchmarks.md)

## Security and credits

Wellcut runs locally. Project hooks execute code from your checkout after native approval. Installation keeps private backups and a local registry. Review the verifier and the commands it calls. [Security policy](SECURITY.md)

Original code is MIT-licensed. Andrej Karpathy's observations and community guidelines inform the project guide. The two vendored Superpowers skills retain Jesse Vincent's MIT license. Contributions and synthetic bug reports are welcome. [License](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Contributing](CONTRIBUTING.md) · [Roadmap](docs/roadmap.md)
