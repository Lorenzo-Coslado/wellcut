# Using Wellcut

## Install the CLI

Use Node.js 18 or newer with npm, Python 3.11 or newer available as `python3`, and Git. For agent sessions, install and sign in to your preferred Codex client. If you already use Homebrew, `brew install node python git` installs the command-line prerequisites.

Install the published package from npm.

```sh
npm install --global wellcut
wellcut --version
```

For a single project, you can run `npx wellcut init` from its Git worktree. [Published package](https://www.npmjs.com/package/wellcut)

## Install from a release archive

Download both archives and `SHA256SUMS` from the same GitHub release. In the directory containing all three files, verify the checksums, then install the local npm archive. [Wellcut 1.0.0 release assets](https://github.com/Lorenzo-Coslado/wellcut/releases/tag/v1.0.0)

```sh
shasum -a 256 -c SHA256SUMS
npm install --global --offline --ignore-scripts --no-audit ./wellcut-1.0.0.tgz
wellcut --version
```

The package is named `wellcut`. It provides the `wellcut` command. Installing it leaves projects and Codex settings untouched. Wellcut uses your existing Codex access and runs locally.

If `type -a wellcut` shows another tool, install in a separate prefix. Use the full path in place of `wellcut` in the examples below.

```sh
npm install --global --prefix "$HOME/.local/wellcut-tools" --offline --ignore-scripts ./wellcut-1.0.0.tgz
"$HOME/.local/wellcut-tools/bin/wellcut" --version
```

## Equip a project

Open a terminal anywhere inside the Git worktree you want to equip, then run these commands. In a new project with no Git metadata yet, run `git init` first.

```sh
wellcut init
wellcut status
```

`init` detects the root, inspects the stack and lists the proposed verification commands. Run `git status --short` to see the file changes and `wellcut status --json` for the managed file inventory. Running `init` again on an enabled project leaves its configuration in place. To equip a different checkout by path, use `wellcut init --project "/path/to/project"`.

| Location | Purpose |
| --- | --- |
| `AGENTS.md` or an existing nonempty `AGENTS.override.md` | Adds a marked section to your effective root guide. Keep your own instructions outside that section. |
| `.agents/skills/` and `.codex/agents/` | Adds the two on-demand Superpowers skills and the `revue_diff` review agent. |
| `.codex/config.toml` and `.codex/hooks.json` | Supplies default delegation limits when needed and adds two guarded hook declarations alongside existing entries. |
| `verify` and `.harness/` | Preserves an existing executable verifier or supplies one. Holds the hook, workflow and searchable Markdown memory. |

**Review verification before enabling hooks.** Inspect `./verify`, `.harness/checks` if present, `.codex/hooks.json`, and the commands they call. Run `./verify` yourself. Once you trust this checkout, use your Codex client's native review to approve `UserPromptSubmit` and `Stop`. In Codex CLI, open `/hooks`. Each client or profile can have its own approval state. Start a fresh session after configuration changes.

For everyday work, open the equipped folder and give Codex your normal task. In Desktop, choose a local project and start a local chat. From a terminal, run `codex`. In VS Code, open the official Codex sidebar. In Zed, select Codex in the Agent Panel. A new clone, worktree or remote environment needs its own checkout files and trust review. See the tested coverage for each client in the [compatibility matrix](compatibility.md).

## Choose the project checks

`wellcut doctor` reports the detected package manager, available commands and missing setup. The bundled verifier checks Git whitespace and uses the project's declared JavaScript check scripts or discoverable Python unit tests. For an ambiguous package manager, pytest configuration or monorepo-specific CI command, put the command you use in an executable `.harness/checks`. For example, a project that already verifies with `uv run pytest -q` can use this file.

```sh
#!/bin/sh
set -eu
exec uv run pytest -q
```

Review any existing checks file before editing. From the project root, run the following after choosing the command.

```sh
chmod +x .harness/checks
./verify
wellcut update
```

An existing project-owned `verify` remains in charge of the checks it invokes. The stop hook runs verification with a restricted environment and defaults to a 120-second timeout. Set an integer from 1 to 600 in `.harness/verify-timeout` when needed. After changing the verifier or checks, inspect the updated hook declarations and review changed approvals in the client.

## Check what actually ran

```sh
wellcut status --hooks
wellcut doctor --hooks
wellcut report
```

Status shows configured files and the last available observation. The `--hooks` option queries the local Codex CLI profile. Doctor returns a failure code for unresolved diagnostics. Report reads hook observations for this checkout from a private temporary directory. An unchanged turn may legitimately skip verification. The hook prunes records older than seven days on a later submission. If you want to delete these local records immediately, run `python3 -IB .harness/hook.py purge` from the equipped checkout before removal. For a handoff, keep a dated note under `.harness/memory/notes/taches/` with the goal, current diff, last check and next action.

## Optional guidance across projects

Run `wellcut init --global` only if you want the four Karpathy principles in your global Codex guide. Wellcut uses `$CODEX_HOME` (normally `~/.codex`) and selects a nonempty `AGENTS.override.md` in preference to `AGENTS.md`. This scope manages one guidance block. Skills, verification hooks and project memory belong to each enrolled project. Use `wellcut status --global` to inspect it and `wellcut disable --global` or `wellcut enable --global` to toggle it.

The central installation carries one version of the skill and agent templates. Wellcut registers their active copies at project scope so removing a project also removes its discovery entries. Codex can show both copies of a skill when registered under the same name at user and repository scope. The review agent also reads the enrolled project's review protocol. [Native skill discovery](https://learn.chatgpt.com/docs/build-skills) · [Native agent locations](https://learn.chatgpt.com/docs/agent-configuration/subagents)

## Update, pause or remove

| Intent | Command |
| --- | --- |
| List registered project paths, states and local changes | `wellcut projects` |
| Pause one project and keep its registration | `wellcut disable` |
| Restore its project configuration | `wellcut enable` |
| Apply the currently installed CLI release to this project | `wellcut update` |
| Explicitly apply that release to every enabled, available registered project | `wellcut update --all` |
| Refresh an enrolled global guide | `wellcut update --global` |
| Restore the previous saved configuration for this scope | `wellcut rollback` or `wellcut rollback --global` |
| Remove the current project's installation and private backups | `wellcut uninstall` |

To upgrade the CLI from npm, run `npm install --global wellcut@latest`. For an offline install, use the new release archive. Then select which projects to update with `wellcut update`. Bulk updates report results per checkout. A project rollback restores its previous files and hook definitions. The CLI keeps its installed version. To downgrade that too, reinstall the older verified archive. Check native hook trust again after a rollback. A client may still remember a previously approved definition. Revoke obsolete approvals in the client when withdrawing consent.

To uninstall completely, run `wellcut uninstall` in each registered project, then `wellcut uninstall --global` if you opted into global guidance. Finish with `npm uninstall --global wellcut`. Your own project notes and checkpoints survive removal. Open a fresh Codex session after disabling, re-enabling or removing Wellcut.

For a Terso 3.2 checkout, follow the [migration guide](migration.md) before enrollment.

## Local state, conflicts and older installs

Wellcut stores its registry, original configuration bytes and recovery journals under `$WELLCUT_DATA_HOME`, defaulting to `$XDG_DATA_HOME/wellcut` or `~/.local/share/wellcut`. Keep this private directory outside all Git worktrees. Use the same path for future operations and back it up privately. Registrations use the canonical checkout path. For a planned move, uninstall before moving the folder, then initialize the new location.

When a managed file conflicts, save your edits, inspect the reported path and reconcile it before retrying. Independent guide additions and hook groups can be retained. Put custom verification in your project-owned verifier or checks file. After an interrupted operation, repeat the original lifecycle command to complete its journal.

An existing V3.1 checkout uses its original installer and private data directory. Keep it in place while trying Wellcut 1.0 in a separate clean checkout. To migrate the original, save local customizations, review or revoke its hook approvals, and restore the checkout with the V3.1 installer, using the original paths.

```sh
python3 -B /path/to/v3.1/install.py uninstall /path/to/project --data-dir /path/to/original-private-state
```

Inspect the restored files, run `wellcut init` in the project, review the diff and approve the new definitions.


A linked worktree or fresh clone may already contain committed Wellcut files. Codex can load those files when the project is trusted, even while `wellcut status` reports an absent **local registration**. The private ownership record is specific to the original path. Use the owning checkout to maintain committed files, review native hook trust in each new path, and enroll a checkout with its own clean baseline when independent disable/rollback is needed.
