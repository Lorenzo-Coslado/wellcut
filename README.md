# <img src="assets/branding/social-preview.png" width="100%" alt="Wellcut — Better agents. Less complexity. A terminal shows wellcut init configuring a project.">

[![npm version](https://img.shields.io/npm/v/wellcut?label=npm&color=86efac&labelColor=3f3f46)](https://www.npmjs.com/package/wellcut)
[![Verify Wellcut](https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Lorenzo-Coslado/wellcut/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-3f3f46)](LICENSE)

**Wellcut gives Codex a repeatable way to finish work in a Git repository.** It connects your project’s checks to the end of a coding turn, gives the agent two skills for testing and debugging, and provides a place to write down where to resume. The instructions, verifier and handoff notes are ordinary files you can read in your checkout.

[Quickstart](#quickstart) · [How it works](#how-it-works) · [Recorded demo](docs/demo.md) · [Client compatibility](docs/compatibility.md) · [Contributing](CONTRIBUTING.md)

## Quickstart

You need Git, Node.js 18+, npm and Python 3.11+ available as `python3`. To work with an agent, use a local Codex client signed in to your account.

```sh
npm install -g wellcut
```

From the root of the Git project you want to equip, run the following commands.

```sh
wellcut init
wellcut doctor
git status --short
```

Read `./verify`, `.codex/hooks.json` and the scripts they call. Run `./verify` to see which checks the agent will use. If your project has a CI command Wellcut could not infer, put it in an executable `.harness/checks`. [Configure project checks](docs/user-guide.md#choose-the-project-checks)

Open a fresh local Codex session in the same folder. In Codex CLI, run `codex` and open `/hooks` to review the two project hooks. To try the setup without installing the CLI globally, run `npx wellcut init` in your checkout. [Offline installation](docs/user-guide.md#install-from-a-release-archive) · [Migration from Terso](docs/migration.md)

## How it works

| In your checkout | What happens |
| --- | --- |
| **Instructions** | `wellcut init` adds a marked section to your effective project guide. Your existing instructions stay in place. |
| **Skills** | Codex can load test-driven development or systematic debugging from `.agents/skills/` when the task calls for it. |
| **Verification** | With both hooks approved in a compatible client, Wellcut records the starting state of a turn. At Stop it checks for changes, runs the project verifier when needed and can ask the agent to correct a failed check. |
| **Handoff** | Ask the agent to leave the goal, last check and next step in `.harness/memory/notes/taches/`. A fresh chat in the same checkout can read that Markdown note. |

For example, open a checkout with a failing test and try this request.

> Use systematic debugging to reproduce the failure. Make the smallest fix, run ./verify and write down the result and next step for the next session.

In the recorded demo, a shipping test fails at exactly 5,000 cents. The first verification reports the failure. After the demo driver corrects the comparison, the same verifier passes and `wellcut report` shows both attempts. You can replay the example offline. [Terminal recording and transcript](docs/demo.md) · [Hook lifecycle and file ownership](docs/architecture.md)

## Working with an equipped project

| Command | When to use it |
| --- | --- |
| `wellcut status --hooks` | Inspect the managed files and hook approval state visible to your local Codex CLI. |
| `wellcut doctor` | Diagnose missing tools, configuration conflicts or an unresolved check command. |
| `wellcut report` | Read verification attempts observed by the hooks for this checkout. |
| `wellcut disable` / `wellcut enable` | Pause or resume the project configuration. |
| `wellcut update` / `wellcut rollback` | Apply the installed CLI version or restore the previous saved project configuration. |
| `wellcut uninstall` | Remove the project installation. Your own checkpoint notes survive removal. |

Use `wellcut projects` to list enrolled worktrees and `wellcut status --json` for scriptable output. [User guide](docs/user-guide.md)

## Compatibility and evidence

The package lifecycle has been tested on macOS and Debian Linux. GitHub Actions also runs the unit suite, rebuilds the archives twice and installs the package offline on macOS and Ubuntu. Native Windows is unsupported. [Release validation](docs/validation.md)

| Codex client | What has been observed |
| --- | --- |
| CLI | An authenticated session fixed a failing test and a fresh session recovered its checkpoint. A separate scripted trial exercised native hook dispatch and retry. |
| VS Code and Zed | Both editors fixed the test and wrote a checkpoint. Automatic hook dispatch remains unverified in these clients. |
| Desktop | The local chat flow still needs an end-to-end trial. The compatibility guide includes a reproducible procedure. |

[Per-client versions and trials](docs/compatibility.md) · [Historical benchmark, method and results](docs/benchmarks.md)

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
