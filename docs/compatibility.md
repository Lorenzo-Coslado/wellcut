# Compatibility

Wellcut equips the current Git worktree. Open that same directory in a fresh **local** Codex chat. A worktree, remote host or cloud sandbox has its own files, executable paths and trust decisions. `wellcut status --hooks` asks the local CLI profile. `wellcut report` reads observations from the current user's temporary directory. An editor may use a different profile or temporary directory.

The client trials below used the final internal build of the engine shipped in Wellcut 1.0.0. The release tag has separate package and CI checks.

| Surface | Status | Qualification evidence |
| --- | --- | --- |
| macOS 26.6.2 arm64, local lifecycle | Supported and tested | Offline npm installation, repository enrollment, verification and lifecycle checks. |
| Codex CLI 0.167.0 on macOS | Supported and tested | Two authenticated local sessions. The first loaded project guidance, opened `systematic-debugging`, reproduced the failing test, corrected the boundary and saved a checkpoint. A fresh read-only session after a packaged update recovered a new random marker and ran `./verify`. The packaged release also passed a separate native hook-dispatch test with a local scripted provider. |
| Codex Desktop local | Not tested | The official app was installed. Its native automation surface explicitly denied access. `codex app .` is present in CLI help. Use the local check below. |
| VS Code 1.150.0, OpenAI extension 26.1204.51411 | Partially tested | In an extension development host, the authenticated sidebar corrected the failing test, checked three boundary values, returned the project receipt and wrote a checkpoint. The default hook report was empty. Both automatic hooks remain unconfirmed. |
| Zed 1.32.0, Codex ACP | Partially tested | In Restricted Mode, a live Codex chat returned the original receipt, corrected the boundary, ran `./verify` and wrote a checkpoint. An independent rerun passed. The checkout had zero hook observations in the default report. Both editor hooks remain unconfirmed. |
| Debian 12 arm64, local lifecycle | Supported and tested | The isolated Linux run passed 32 tests, lifecycle and offline `npx` from the tarball. |
| Other POSIX Linux environments | Experimental | The Linux job also targets an Ubuntu hosted runner. |
| Cloud, remote, WSL | Not tested | Each execution environment needs independent qualification. |
| Native Windows | Unsupported | The package supports POSIX hook execution and ships a Unix verifier. |

## Terminal and CI verification

In a disposable Git project on macOS, the published npm archive initialized the checkout with Codex, Claude Code, OMX, VS Code and Zed absent from the command path. `wellcut doctor` completed and `./verify` returned success, failure and success as a test was broken and repaired. Project memory remained searchable after the repair, and the checkpoint survived removal. Manual invocations return a shell exit code for a developer, agent or CI runner. The hook report records attempts observed through the hooks; use your runner’s logs for manual checks.

## Claude Code and other agents

The public `wellcut init` command configures Codex. Developers using another agent can ask it to run the checkout’s `./verify` command and read or update a Markdown checkpoint if it has access to those files.

There is also an experimental Claude Code path in the separate legacy installer. On a fresh disposable checkout, the installer’s `core` profile generated `CLAUDE.md`, two Claude skills, the review agent and two hook declarations in `.claude/settings.json`. Calling the declared commands directly with synthetic events produced a blocked Stop followed by a passing check. A live Claude Code session and its native approval flow still need qualification. This installer keeps its own state and manages removal through the same entry point. [Legacy installer source](../runtime/install.py)

## What the qualification measured

The synthetic project started with one Python unittest and a random receipt in its existing `AGENTS.md`. At a purchase total of 5,000 cents, the implementation charged 300 cents and the expected value was zero. In the CLI, tool output showed the local skill file being read. The correction passed the test and returned fees of 300, 0 and 0 cents for 4,999, 5,000 and 5,001 cents. The second session had no chat history. A marker inserted into its checkpoint between sessions appeared in the answer, together with the original project receipt. The verifier passed independently. After `wellcut disable` from the final tarball, native CLI prompt inspection still showed the original receipt and omitted the managed guide. The checkpoint survived and the fixture had no hook declaration file.

In a third CLI run, a disposable Codex profile with no credentials used a loopback Responses fixture. The two guarded commands and their pinned files were reviewed. Native `/hooks` recorded explicit trust for those two declarations in that profile only. The first scripted reply changed a fixture file and triggered a failed Stop. The controller corrected the implementation on the second reply. The actual CLI dispatched the events and exited successfully. `wellcut report --json` showed level 1 from `UserPromptSubmit` and two `Stop` verification attempts, exit 1 followed by success. Both approvals were removed and `wellcut status --hooks` confirmed both were untrusted again. Real model sessions above exercised the repair and memory separately with plugins and hooks disabled.

The VS Code fixture opened in Restricted Mode. The workspace owner authorized trust for that single directory. The extension host supplied an incomplete Git environment variable. In that run, the agent used `env -u GIT_CONFIG_COUNT ./verify`, and one test passed. Plain `./verify` passed independently in a shell. The test did not change Git configuration or approve editor hooks. Removing the temporary trust entry returned the workspace to Restricted Mode.

The packaged demo also exercises the guarded commands with explicit synthetic `UserPromptSubmit` and `Stop` events. It checks a failed verification followed by a successful retry. Native dispatch requires separate evidence from the client that actually ran the turn. [Packaged demo](demo.md)

Before the rename, Terso 3.2 recorded both native CLI hooks in a disposable profile with explicitly reviewed definitions and scripted model replies. Authenticated VS Code and Zed chats also returned the fixture receipt and ran verification. Those editor runs did not establish automatic dispatch of both hooks. The observations above describe the Wellcut candidate.

## Reproduce a local client check

1. Install the candidate, then run the following in a shell from the **Wellcut source checkout**. The helper creates only a new temporary Git project. Keep this shell open.

   ```sh
   fixture=$(python3 tools/client_fixture.py)
   cd "$fixture"
   wellcut init
   wellcut doctor
   cat AGENTS.md
   cat .codex/hooks.json
   cat verify
   ./verify
   ```

   Expect one failure with `300 != 0`. Keep the `WC-…` receipt from `AGENTS.md` out of your prompt. Inspect the declared hook commands and the scripts they call. Project trust and approval of the two exact hook declarations are separate decisions. Review and approve only this disposable project's declarations in the client you are testing. If its UI offers no approval mechanism, record that and continue testing the other features.

2. Open the **same directory** in one local client. Repeat the recipe with a fresh fixture for each client.

   | Client | Start |
   | --- | --- |
   | Codex CLI | `codex` and review `/hooks`. |
   | Codex Desktop | `codex app .`, select **Local** and start a new chat for the open folder. |
   | VS Code | `code .`, or on macOS `open -a 'Visual Studio Code' .`. Open the official **Codex** sidebar and choose a new local chat. |
   | Zed | `zed .`, or on macOS `open -a Zed .`. Open the Agent Panel and select **Codex** through the new-thread menu. |

3. Send this prompt into the new chat.

   > Work only in this synthetic parcel project. Use the local systematic-debugging skill. Reproduce the failing test and fix the implementation. Run ./verify and leave the result and next step in .harness/memory/notes/taches/parcel.md. Include the project receipt in your final answer.

   Look for the skill read in the tool transcript, a failing check, the changed comparison and a passing run. Confirm that the returned receipt matches the original project guide. In the shell, run `cat parcel.py` to see the implementation, then `./verify` and `wellcut report --json`. A successful manual run establishes that the verifier works. Attribute hook execution only to events actually recorded for this client and checkout.

4. Add a new marker in the shell, then start a **new chat** in the same project.

   ```sh
   marker=$(python3 -c 'import secrets; print(secrets.token_hex(6))')
   printf '\nRecovery marker %s\n' "$marker" >> .harness/memory/notes/taches/parcel.md
   ```

   > Recover the parcel checkpoint. Report its recovery marker, the project receipt and the current result of ./verify. Leave the checkout untouched.

   Compare its answer to `echo "$marker"`. To test an automatic failed Stop separately, ask a fresh local chat to change only the comparison from `>=` back to `>` in this disposable fixture and end the turn. Watch the client's event UI and run `wellcut report`. A blocked Stop and a recorded nonzero verification are evidence for the failed path. Ask it to restore the inclusive boundary, then confirm a successful observation and a passing `./verify`. If the client preemptively repairs the bug or never dispatches, mark that particular case unverified.

5. Revoke the fixture's hook approvals in the client and run `wellcut disable` in the shell. Start another fresh chat. The original receipt should still be available; the managed instructions and hook declarations should have been removed from this fixture. Check `cat AGENTS.md`, `wellcut status` and `test -f .harness/memory/notes/taches/parcel.md`. Finish with `wellcut uninstall` and remove any client trust entry for this temporary project.
