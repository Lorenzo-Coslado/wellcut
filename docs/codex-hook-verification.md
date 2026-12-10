# How to automate verification with Codex hooks

Start with a checkout where you know what failure looks like. Wellcut’s shipping fixture expects free shipping at 5,000 cents. Its implementation uses a strict greater-than comparison, so the first verification should fail with a 300-cent difference.

## Establish a failing baseline

From the Wellcut source checkout, with the published CLI installed, create the disposable fixture and equip it. The helper prints the path of a new Git project.

```sh
fixture=$(python3 tools/client_fixture.py)
cd "$fixture"
wellcut init
git status --short
```

Read `./verify`, `.codex/hooks.json` and the scripts they call. Run `./verify` yourself and look for `300 != 0`. That failure establishes that the checkout can detect the bug before the agent touches it. For your own project, substitute the check your team actually runs. [Choosing the verifier](user-guide.md#choose-the-project-checks)

## Observe the client

Open a fresh local Codex CLI session in that directory. Use `/hooks` to review and approve the two declarations after inspecting the project. Ask Codex to reproduce the threshold test and make the smallest correction. The submit hook records the starting tree. At Stop, a changed tree can trigger verification. A first failure can request another attempt.

After the turn, run:

```sh
wellcut status --hooks
wellcut report
./verify
```

Those commands answer different questions. Status inspects the trust visible to the local CLI profile. Report shows attempts observed by the hooks for this checkout. The last command tells you what the current working tree does. An agent that fixed the bug before its first Stop can legitimately record a single pass.

## Interpret an empty report or a retry

A passing manual check with an empty report establishes only the manual result. Confirm the checkout, client profile and temporary directory, then try a turn that actually changes a tracked input. A read-only turn can skip checks. In our VS Code and Zed trials, debugging and checkpointing worked while automatic hook dispatch remained unconfirmed. [Compatibility and qualification procedure](compatibility.md)

For a deterministic failure-and-retry example, the packaged demo invokes the installed hook commands with synthetic events. Its driver repairs the comparison between attempts. For evidence of native dispatch, we ran the actual CLI with a scripted provider and observed a failed Stop followed by a successful retry. The signed-in debugging trial used a separate session. These three experiments answer different integration questions. [Replay the synthetic test](demo.md) · [Read the native dispatch evidence](compatibility.md#what-the-qualification-measured)
