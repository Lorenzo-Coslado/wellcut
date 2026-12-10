# How Wellcut runs in a checkout

Installing the npm package puts the `wellcut` command on your path. Running `wellcut init` inside a Git worktree enrolls that checkout. To see the files it manages there, run `wellcut status --json`.

## From a prompt to a verified change

The diagram follows a local Codex session in a client that dispatches approved hooks. You can also run the same `./verify` yourself.

```mermaid
flowchart TD
    A["UserPromptSubmit records the starting tree"] --> B["Codex works in the checkout"]
    B --> C{"Verification needed?"}
    C -->|No| D["Finish turn"]
    C -->|Yes| E["Run ./verify"]
    E --> F{"Checks pass?"}
    F -->|Yes| D
    F -->|First failure| G["Request a correction"]
    G --> B
    F -->|Retry exhausted| H["Finish with failure recorded"]
```

The submit hook records a fingerprint of the Git worktree. An unchanged turn can skip verification when there is no previous failure or interrupted change to revisit. A Stop hook can request one correction after a failed verification. Subsequent attempts remain visible in `wellcut report`. When the hook cannot establish an unchanged checkout, it can run verification conservatively. Running the verifier directly prints the underlying check output. [Recorded failure and retry](demo.md) · [Observed client behavior](compatibility.md)

## Where each piece lives

| Location | Ownership and purpose |
| --- | --- |
| Effective root guide, usually `AGENTS.md` | Wellcut manages a marked section alongside the repository’s existing instructions. |
| `.agents/skills/` and `.codex/agents/` | The project receives two pinned Superpowers skills and a review agent. |
| `.codex/hooks.json` | Wellcut adds the guarded `UserPromptSubmit` and `Stop` declarations. The user reviews them in their Codex client. |
| `verify` and `.harness/checks` | The verifier runs this project’s checks. An existing executable verifier stays in charge. The project owner can provide a custom checks script. |
| `.harness/memory/` | Project members and agents can write searchable Markdown decisions and handoff notes. User notes survive uninstall. |
| `$WELLCUT_DATA_HOME` | The installer keeps its local registry, backups and recovery journals outside the worktree. |
| Private temporary directory | Hook observations are local to the checkout and profile. A later prompt prunes records older than seven days. |

Review the files the hooks execute before granting approval. A second checkout or client profile can have a different trust state. [Security policy](../SECURITY.md) · [State, conflicts and recovery](user-guide.md#local-state-conflicts-and-older-installs)

## Source map

| Path | Start here to change |
| --- | --- |
| [bin/wellcut.cjs](../bin/wellcut.cjs) | The npm command that launches the Python CLI. |
| [product/](../product) | Commands, stack inspection, lifecycle operations and native Codex trust lookup. |
| [runtime/](../runtime) | Installer primitives, project templates, verification hooks and pinned skills. |
| [tests/](../tests) | CLI, installer and lifecycle regression coverage. |
| [tools/](../tools) | Release inventories, reproducible archives, packaged smoke tests and demo recordings. |
