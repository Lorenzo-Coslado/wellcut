<img src="assets/branding/social-preview.png" width="100%" alt="Wellcut — Better agents. Less complexity.">

# Wellcut — local verification for AI coding agents

[![Install Wellcut from npm](https://img.shields.io/npm/v/wellcut?label=version&color=86efac&labelColor=0b0b0f&style=flat-square&logo=npm&logoColor=white)](https://www.npmjs.com/package/wellcut)
[![Monthly Wellcut package downloads from npm](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FLorenzo-Coslado%2Fwellcut%2Fdownload-stats%2Fnpm-monthly.json)](#download-statistics)
[![GitHub release asset downloads](https://img.shields.io/github/downloads/Lorenzo-Coslado/wellcut/total?label=release%20downloads&color=86efac&labelColor=0b0b0f&style=flat-square&logo=github&logoColor=white)](https://github.com/Lorenzo-Coslado/wellcut/releases)
[![Verify Wellcut on macOS and Ubuntu](https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml)

**Give a coding agent the same test command you would run before merging.** Wellcut equips a Git repository with a `./verify` command, project instructions, two testing and debugging skills, and Markdown handoff notes. Developers and CI can run the verifier directly. OpenAI Codex can also run it automatically at the end of a coding turn through two project hooks you review and approve.

[Install](#install-wellcut) · [Verification workflow](#how-verification-works) · [Worked example](#a-failing-test-from-start-to-finish) · [Supported tools](#which-tools-work-with-wellcut) · [User guide](docs/user-guide.md)

## How verification works

<picture>
  <source media="(max-width: 760px)" srcset="assets/branding/verification-flow-mobile.svg">
  <img src="assets/branding/verification-flow.svg" alt="A change in Codex reaches the approved Stop hook. When verification is needed, it runs ./verify. A passing check lets the turn finish. A first failure can send the agent back for one correction.">
</picture>

In a Codex client that dispatches approved hooks, the `UserPromptSubmit` hook records the state of the Git worktree at the start of a turn. At the end, `Stop` compares that state with the working tree. A read-only turn can skip verification. After a change, Wellcut runs the project’s own verifier. If the first check fails, the hook can request one correction. A second failure stays visible in `wellcut report`. [Hook behavior, retry conditions and file ownership](docs/architecture.md)

## Install Wellcut

You need Git, Node.js 18+, npm and Python 3.11+ on your path. In the Git project you want to equip, run the following commands.

```sh
npm install -g wellcut
wellcut init
wellcut doctor
```

1. **Check the setup.** Run `git status --short`. Read `./verify`, `.codex/hooks.json` and the scripts they call, then run `./verify` yourself.
2. **Choose the project checks.** Wellcut preserves an existing executable verifier. Its supplied verifier can run JavaScript or TypeScript package scripts and discover Python `unittest` tests. For pytest, another language or a custom CI pipeline, put your command in an executable `.harness/checks`. [Configure project checks](docs/user-guide.md#choose-the-project-checks)
3. **Enable automatic checks in Codex.** Open a fresh local session in the same folder. In Codex CLI, run `codex` and review the two project hooks in `/hooks`.

For one checkout, you can also run `npx wellcut init` without installing the CLI globally. [Offline installation](docs/user-guide.md#install-from-a-release-archive) · [Migration from Terso](docs/migration.md)

## A failing test, from start to finish

In the sample project, orders of **5,000 cents or more** qualify for free shipping. The implementation uses `>`, so an order of exactly 5,000 cents is charged 300 cents. A boundary test catches it.

The recorded demo sends a synthetic Stop event, observes the failing check, then changes `>` to `>=` and verifies the fix. Here is the relevant output from the installed CLI.

```text
$ wellcut report
Turn started  2026-12-10T23:50:03+01:00
Last phase    stop allowed
Verification  failed (exit 1) (0.221 s)
Verification  passed (0.067 s)
```

To hand off the fix, ask the agent to record the boundary, test result and next step under `.harness/memory/notes/taches/`. A fresh chat in the same checkout can read that note. [Replay the demo](docs/demo.md) · [Read the full transcript](docs/demo-output.txt)

## What changes in your repository?

```text
AGENTS.md           Project guidance alongside your existing instructions
.agents/skills/     Test-driven development and systematic debugging
.codex/hooks.json   Declarations for the two Codex hooks
verify              The command a person, agent or CI runner can execute
.harness/memory/    Searchable Markdown notes and handoffs
```

Use `wellcut status --json` for the full file inventory. Private backups live outside the worktree. You can pause the configuration with `wellcut disable` and restore it with `wellcut enable`. [Installer ownership and recovery](docs/user-guide.md#local-state-conflicts-and-older-installs)

## Which tools work with Wellcut?

| Tool or workflow | What you can use |
| --- | --- |
| **Terminal, CI or an editor with a shell** | Run `./verify` in the equipped checkout with the project’s dependencies installed. Read and write the Markdown notes with your usual tools. These operations work without a Codex account. |
| **OpenAI Codex CLI** | The default `wellcut init` installs project instructions, skills and native verification hooks. Live sessions exercised debugging and handoff. A separate scripted CLI run exercised hook dispatch and retry. |
| **VS Code and Zed with Codex** | The Codex extension in VS Code and the Codex agent in Zed both fixed a test and wrote a checkpoint. Automatic hook dispatch in these editors still needs qualification. |
| **Codex Desktop** | A local chat can be tried with the documented procedure. End-to-end behavior remains unverified. |
| **Claude Code (experimental)** | The separate legacy installer can generate Claude instructions, skills and hooks. Their commands passed a simulated failure and retry. A live Claude Code session is still unverified. [Legacy integration details](docs/compatibility.md#claude-code-and-other-agents) |

The installation and lifecycle have been tested on macOS and Debian Linux. CI runs on macOS and Ubuntu. Other coding agents with shell access can invoke the same verifier manually. Native Windows is unsupported. [Detailed compatibility matrix](docs/compatibility.md) · [Release verification](docs/validation.md) · [Benchmark method and results](docs/benchmarks.md)

<details>
<summary><strong>CLI command reference</strong></summary>

| Command | Purpose |
| --- | --- |
| `wellcut status --hooks` | Inspect the managed files and hook approval state visible to your local Codex CLI. |
| `wellcut doctor` | Diagnose missing tools or an unresolved check command. |
| `wellcut report` | Show verification attempts observed by the hooks for this checkout. |
| `wellcut projects` | List locally enrolled worktrees. |
| `wellcut update` / `wellcut rollback` | Apply the installed CLI version or restore the previous saved project configuration. |
| `wellcut uninstall` | Remove the project installation. Your own checkpoint notes survive removal. |

</details>

## Download statistics

The **npm downloads** badge shows package downloads over the registry’s rolling monthly window. It refreshes daily and displays `pending` until npm publishes its first count. The **release downloads** badge counts all assets downloaded from GitHub Releases, including source archives and checksum files. Both measure downloads and include repeat requests. [npm package statistics](https://www.npmjs.com/package/wellcut) · [Monthly badge data](https://github.com/Lorenzo-Coslado/wellcut/blob/download-stats/npm-monthly.json) · [GitHub release assets](https://github.com/Lorenzo-Coslado/wellcut/releases)

## Built with

| Project | Role in Wellcut |
| --- | --- |
| [OpenAI Codex](https://github.com/openai/codex) | The separately installed agent client reads project instructions, discovers skills and dispatches approved hooks. |
| [Superpowers](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) | Wellcut distributes Jesse Vincent’s test-driven development and systematic debugging skills with their MIT license and a file-by-file hash inventory. |
| [multica-ai’s guidelines](https://github.com/multica-ai/andrej-karpathy-skills) and [skydr1ft’s guidelines](https://github.com/skydr1ft/andrej-karpathy-skills) | These community interpretations of Andrej Karpathy’s observations informed Wellcut’s project guidance. |
| [Oh My Codex](https://github.com/Yeachan-Heo/oh-my-codex) | An optional legacy terminal profile pins OMX separately. The default installation uses the native client. |

Wellcut’s command-line launcher uses Node.js. Its installer, lifecycle management and hook implementation use Python. The default npm package has no runtime npm dependencies. [Third-party notices, licenses and design references](THIRD_PARTY_NOTICES.md)

## Contributing and support

A small Git checkout with one failing check makes a good bug report. Include the Wellcut version, operating system, client and the command that reproduces the problem. For a suspected vulnerability, use private reporting. [Open an issue](https://github.com/Lorenzo-Coslado/wellcut/issues/new/choose) · [Security policy](SECURITY.md) · [Contribution guide](CONTRIBUTING.md)

[MIT license](LICENSE) · [Changelog](CHANGELOG.md) · [Releases and checksums](https://github.com/Lorenzo-Coslado/wellcut/releases) · [Roadmap](docs/roadmap.md) · [Brand assets](assets/branding/brand-guidelines.md)
