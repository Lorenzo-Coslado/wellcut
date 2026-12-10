# Third-party notices

## Superpowers

Wellcut redistributes two skills from Jesse Vincent’s Superpowers project, `test-driven-development` and `systematic-debugging`. The two skill texts, their supporting documents, TypeScript example, shell helper and original MIT license match upstream tag `v7.0.2`, commit `22f0b463e7a5e579904dd6211a520321035526f7`. The inventory gives a SHA-256 digest for each of the nine files. [Pinned upstream source](https://github.com/obra/superpowers/tree/22f0b463e7a5e579904dd6211a520321035526f7) · [File inventory](runtime/dependencies/superpowers/source.json)

Copyright © 2025 Jesse Vincent. Keep the upstream copyright and permission notice with copies or substantial portions of the skills. When Wellcut equips a project, it places the skills under `.agents/skills/` and the complete notice in `.harness/licenses/Superpowers-MIT`. Wellcut supplies the separate Codex invocation policy. [Bundled MIT license](runtime/dependencies/superpowers/LICENSE) · [Invocation policy](runtime/dependencies/superpowers-policy.yaml)

## Project guidelines

Andrej Karpathy described recurring mistakes by coding agents. The community project originally published under `forrestchang/andrej-karpathy-skills`, now maintained under `multica-ai`, organized those observations into four named principles. The `skydr1ft` project provides another community adaptation. Wellcut uses those principle names with its own instructions for editing and verifying a project. [Karpathy’s original post](https://x.com/karpathy/status/2015883857489522876) · [Community guidelines](https://github.com/multica-ai/andrej-karpathy-skills) · [skydr1ft’s guidelines](https://github.com/skydr1ft/andrej-karpathy-skills) · [Wellcut project instructions](runtime/core/AGENTS.md)

## Codex and harness design

OpenAI provides the Codex agent and its native project instructions, skills and lifecycle hooks. Users install Codex separately. Wellcut supplies project configuration and the local scripts that Codex can invoke after approval. OpenAI’s writing on repository instructions and verification and Anthropic’s work on continuity between sessions informed the harness design. [OpenAI Codex](https://github.com/openai/codex) · [Codex hook documentation](https://learn.chatgpt.com/docs/hooks) · [OpenAI on harness engineering](https://openai.com/index/harness-engineering/) · [Anthropic on long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)

## Optional Oh My Codex integration

The source and npm archives include a legacy terminal adapter for Oh My Codex by Yeachan Heo and contributors, plus its dependency manifest and lockfile. The adapter pins the MIT-licensed npm package `oh-my-codex@0.22.59`, whose published metadata identifies commit `6fa8f7f885273364fc5b96f58a732f22d4d18f3d`. Only the optional legacy profiles fetch OMX and its transitive packages. The lockfile records their integrity hashes and MIT, Apache-2.0, ISC, BSD-2-Clause, BSD-3-Clause and 0BSD license declarations. Each fetched package retains its own notices. The standard `wellcut init` path uses the core profile. [Pinned OMX source](https://github.com/Yeachan-Heo/oh-my-codex/tree/6fa8f7f885273364fc5b96f58a732f22d4d18f3d) · [npm version metadata](https://registry.npmjs.org/oh-my-codex/0.22.59) · [Lockfile](runtime/dependencies/package-lock.json)

## Wellcut

The project maintainer supplied the Wellcut brand and terminal reference artwork. The project logo files reproduce that design. Wellcut’s original code carries the project’s MIT license. [Project license](LICENSE)
