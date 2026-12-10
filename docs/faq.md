# Wellcut FAQ

These answers describe Wellcut 1.0.0. For client versions, test conditions and remaining gaps, see the [compatibility matrix](compatibility.md).

### What is Wellcut? Is it open source?

Wellcut is an MIT-licensed coding agent harness for OpenAI Codex. It adds instructions, two skills, verification hooks and a place for Markdown handoffs to a Git worktree. The CLI, installer, hook implementation and tests are public. [Source map](architecture.md#source-map) · [License](../LICENSE)

### Does Wellcut replace Codex or require another AI subscription?

Use the Codex client and access you already have. Wellcut runs local setup and checks. It supplies no model and requires no separate Wellcut account or subscription. Developers and CI can run the project verifier without a Codex account. [Installation](user-guide.md) · [Terminal and CI checks](compatibility.md#terminal-and-ci-verification)

### Which Karpathy-inspired principles does Wellcut use?

Think Before Coding, Simplicity First, Surgical Changes and Goal-Driven Execution. For example, before changing a boundary comparison, identify an input that fails and the result it should produce. The principle names come from community adaptations, and Wellcut supplies its own project instructions. [Shipped guide](../runtime/core/AGENTS.md) · [Attribution](../THIRD_PARTY_NOTICES.md#project-guidelines)

### How does Wellcut integrate Superpowers?

The installer copies the pinned test-driven development and systematic debugging skills into the project’s skill directory. Codex can open them when a task calls for them. The package includes their MIT license and a content inventory. [Upstream revision and inventory](../THIRD_PARTY_NOTICES.md#superpowers)

### How does Wellcut use Codex hooks?

After you review the local scripts and approve the declarations, a compatible Codex client can dispatch two events. The submit hook records the starting tree. The Stop hook can run the project verifier and request one correction on failure. Use `wellcut report` for the recorded attempts and your terminal output for manual checks. [Hook logic and retry conditions](architecture.md)

### Can I use VS Code, Zed, Codex Desktop or Claude Code?

- **VS Code.** A live Codex extension chat fixed the test and wrote a checkpoint. Automatic hook dispatch remains unconfirmed.
- **Zed.** A live Codex ACP chat fixed the same test and wrote a checkpoint. Automatic hook dispatch remains unconfirmed.
- **Codex Desktop.** There is a local test recipe. End-to-end behavior remains unverified.
- **Claude Code.** The experimental legacy installer generated instructions, skills and hooks. Synthetic tests exercised its commands. A live Claude session remains unverified. The standard npm setup targets Codex.

[Versioned client evidence and test procedure](compatibility.md)

### How do I carry a decision into a fresh Codex session?

Wellcut stores project memory as ordinary Markdown in `.harness/memory/`. You or the agent write the checkpoint. To try it in a disposable, enrolled checkout, run:

```sh
mkdir -p .harness/memory/notes/taches
cat > .harness/memory/notes/taches/shipping-threshold-demo.md <<'NOTE'
# Shipping threshold
The fixture grants free shipping at exactly 5,000 cents.
Next check: run the boundary test at 4,999, 5,000 and 5,001 cents.
NOTE
python3 -B .harness/memory/search.py "shipping threshold" --kind taches
```

Start a fresh local Codex chat in the same folder and ask it to open the shipping checkpoint and name the next check. The local search matches words in titles, tags and text. Commit only notes suitable for the team. [Memory layout and search](../runtime/core/.harness/memory/README.md) · [Observed handoff between CLI sessions](compatibility.md#what-the-qualification-measured)

### Does Wellcut upload source code or prompts?

The standard package has no network client or telemetry. Its state and hook observations stay on the machine. Your separately configured Codex client and the project scripts you choose to run have their own network behavior. Review them before approving hooks. [Security and storage](../SECURITY.md)

### How do I uninstall Wellcut?

Run `wellcut uninstall` in each enrolled project. If you opted into global guidance, run `wellcut uninstall --global` too. Then run `npm uninstall -g wellcut`. User-created project notes survive. Check the client for any obsolete hook approvals. [Removal and recovery](user-guide.md#update-pause-or-remove)

### Has Wellcut been benchmarked?

A historical native Codex versus frozen V3 comparison covered 24 runs across three configurations. All passed the independent functional check. The public 1.0.0 package has separate installation and client qualification evidence. [Benchmark methodology and data](benchmarks.md) · [Package validation](validation.md)

### What do the public download counts measure?

npm reports package downloads for a time window. GitHub counts downloads of individual release assets, including checksum files. Either can count repeated requests by a person or by automation. Unique installs and active users cannot be inferred from these counts. [Monthly npm badge data](https://github.com/Lorenzo-Coslado/wellcut/blob/download-stats/npm-monthly.json) · [Release asset counts](https://api.github.com/repos/Lorenzo-Coslado/wellcut/releases/latest)
