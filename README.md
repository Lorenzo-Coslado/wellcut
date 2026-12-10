<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/branding/logo-dark.svg">
  <img src="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/branding/logo-light.svg" width="160" alt="wellcut">
</picture>

<h1 align="center">Wellcut · An open-source harness for Codex</h1>
<p align="center"><strong>Better agents. Less complexity.</strong></p>

<p align="center">Give Codex project instructions, two Superpowers skills for testing and debugging, hooks that run your checks, and Markdown handoffs for the next session.</p>
<p align="center">Use your existing Codex access. Wellcut requires no extra subscription.</p>

<p align="center">
  <a href="https://www.npmjs.com/package/wellcut"><img alt="Wellcut version on npm" src="https://img.shields.io/npm/v/wellcut?style=flat-square&amp;color=86efac&amp;labelColor=0b0b0f"></a>
  <a href="https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml"><img alt="Verify Wellcut on macOS and Ubuntu" src="https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="docs/faq.md#what-do-the-public-download-counts-measure"><img alt="Monthly npm package downloads" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FLorenzo-Coslado%2Fwellcut%2Fdownload-stats%2Fnpm-monthly.json"></a>
  <a href="https://github.com/Lorenzo-Coslado/wellcut/releases"><img alt="Total GitHub release asset downloads" src="https://img.shields.io/github/downloads/Lorenzo-Coslado/wellcut/total?label=release%20downloads&amp;color=86efac&amp;labelColor=0b0b0f&amp;style=flat-square"></a>
</p>

<p align="center"><a href="#quickstart">Quickstart</a> · <a href="#a-failing-test-in-one-turn">Demo</a> · <a href="#compatibility">Compatibility</a> · <a href="docs/faq.md">FAQ</a></p>

</div>

## Quickstart

In a local **Git worktree** on macOS or Linux, with Node.js 18+, npm and Python 3.11+ on your path, run:

```sh
npm install -g wellcut
wellcut init
```

1. Run `git status --short`. Review `./verify`, `.codex/hooks.json` and the scripts they call. Run `./verify` to see what your project checks.
2. Open a fresh Codex CLI session in the same folder. Use `/hooks` to review and approve the two project hooks. You can also run the verifier directly in your terminal or CI.
3. Give Codex a change to make. After the turn, run `wellcut report` to see which checks the hooks observed.

Already have an executable `./verify`? Wellcut preserves it. For custom checks such as a monorepo CI command, see the [verification guide](docs/user-guide.md#choose-the-project-checks). [Offline install](docs/user-guide.md#install-from-a-release-archive) · [Migrate from Terso](docs/migration.md)

## A failing test in one turn

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/terminal-dark.svg">
  <img src="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/terminal-light.svg" width="600" alt="Recorded wellcut init in the Python shipping fixture. The CLI installs instructions, skills, hooks, verification and memory, then asks the user to review the hooks.">
</picture>

Shipping should be free at 5,000 cents. The sample project uses `>` at the threshold, so a customer at exactly 5,000 is charged 300 cents. In this recorded run of the published CLI, a synthetic Stop event catches the failure. The demo driver changes `>` to `>=`, then retries. The last two verification entries in `wellcut report` are:

```text
Verification  failed (exit 1) (0.221 s)
Verification  passed (0.067 s)
```

[Watch the 36-second demo](assets/wellcut-demo.mp4) · [Replay it](docs/demo.md) · [Read the terminal transcript](docs/demo-output.txt) · [See the separate native Codex trials](docs/compatibility.md#what-the-qualification-measured)

## Why Wellcut?

A passing check in one chat helps little if the next chat has to rediscover the test command or the reason for the change. Wellcut keeps those decisions where developers can inspect them.

- **Guide the work.** A marked section in your project instructions asks Codex to state assumptions, keep changes small and choose an observable success criterion. A workflow guide scales the checks to the task.
- **Test and debug.** Two pinned skills from Jesse Vincent’s Superpowers cover test-driven development and systematic debugging. The checkout receives both during setup.
- **Verify the diff.** Developers, CI and approved Codex hooks share one executable verifier. Use your existing checks or configure the ones your team relies on.
- **Hand off a session.** Write the decision, last check and next step in a searchable Markdown note. A fresh chat in the same checkout can pick it up. [Try a handoff](docs/faq.md#how-do-i-carry-a-decision-into-a-fresh-codex-session)
- **Keep control locally.** Inspect the managed files with `wellcut status --json`. Pause or remove the setup from the checkout. User-created checkpoint notes survive removal.

[What is a coding agent harness? A tour of the installed checkout](docs/coding-agent-harness.md)

## How verification works

<picture>
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/branding/verification-flow-mobile.svg">
  <img src="https://raw.githubusercontent.com/Lorenzo-Coslado/wellcut/main/assets/branding/verification-flow.svg" alt="The submit hook records the starting tree. At Stop, a changed tree goes through ./verify. The first failure can request a correction.">
</picture>

`UserPromptSubmit` records the starting worktree. At `Stop`, an unchanged turn can skip verification if there is no prior failure or interrupted change to revisit. A failed check can request one correction. A second failure stays visible in the report. [Automate verification with Codex hooks](docs/codex-hook-verification.md) · [Hook logic and file ownership](docs/architecture.md)

## Compatibility

| Environment | What has been exercised |
| --- | --- |
| Codex CLI | Live debugging and handoff in separate chats. The real CLI also dispatched both hooks with a scripted provider. |
| VS Code and Zed with Codex | Live chats fixed a failing test and wrote a checkpoint. Automatic hook dispatch in these editors still needs qualification. |
| Codex Desktop | Local chat procedure documented. End-to-end behavior unverified. |
| Claude Code | Experimental legacy installer. Synthetic events exercised its hook commands. Live client unverified. |
| Platforms | Installation and lifecycle tested on macOS and Debian Linux. CI runs on macOS and Ubuntu. Native Windows is unsupported. |

[Client versions and qualification recipe](docs/compatibility.md) · [Package validation](docs/validation.md)

## Benchmarks

In a historical comparison, native Codex and the frozen V3 harness each passed 8/8 functional checks. On the seven runs requiring changes, native Codex demonstrated a regression test in 6/7 and V3 in 7/7. Native Codex finished within budget in 8/8 runs and V3 in 7/8. This small, partly repeated experiment predates the public engine. It does not establish a general advantage. [What we learned from the three configurations](docs/benchmark-lessons.md) · [Method and raw counts](docs/benchmarks.md)

## Everyday commands

| Command | Use it to |
| --- | --- |
| `wellcut doctor` | Diagnose missing tools or unresolved project checks. |
| `wellcut status --hooks` | Inspect configured files and hook trust visible to the local CLI profile. |
| `wellcut report` | Read verification attempts observed by the hooks for this checkout. |
| `wellcut disable` / `wellcut enable` | Pause or restore the project configuration. |
| `wellcut uninstall` | Remove the project installation while retaining your own notes. |

[Updates, rollback and complete removal](docs/user-guide.md#update-pause-or-remove) · [Changelog](CHANGELOG.md) · [Release archives and checksums](https://github.com/Lorenzo-Coslado/wellcut/releases)

## Community, security and credits

Ask how to configure a project in [Discussions Q&A](https://github.com/Lorenzo-Coslado/wellcut/discussions/categories/q-a). For a reproducible bug, include the client version, command and redacted output in a [bug report](https://github.com/Lorenzo-Coslado/wellcut/issues/new/choose). Report a suspected vulnerability through the [private security channel](SECURITY.md). [Contribution guide](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md)

Wellcut integrates with OpenAI Codex, bundles two MIT-licensed Superpowers skills by Jesse Vincent, and draws on community adaptations of Andrej Karpathy’s engineering observations. The optional legacy Oh My Codex profile is documented in the notices. [Upstream authors, pinned revisions and licenses](THIRD_PARTY_NOTICES.md) · [MIT license](LICENSE)
