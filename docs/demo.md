# Wellcut in a local terminal

[Watch the 36-second terminal walkthrough](../assets/wellcut-demo.mp4) · [English captions](../assets/wellcut-demo.en.vtt) · [Text transcript](demo-output.txt)

The video excerpts a replay of the published 1.0.0 archive. It shows the inclusive-boundary bug, local install, Codex CLI prompt inspection, synthetic Stop events and the driver’s repair. Timings in the text transcript come from an earlier run of the same fixture.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/terminal-dark.svg">
  <img src="../assets/terminal-light.svg" alt="Output from wellcut init in a disposable Python repository">
</picture>

The capture shows the packaged CLI running in a pseudoterminal. The colors come from the CLI's ANSI output. The transcript includes the offline npm installation, initialization, status, verification, report and deactivation. The demo shortens the disposable checkout path to `~/parcel`. Temporary paths are displayed as `$demo_tmp`, `$demo_tools` and `$demo_cache`. [Full transcript](demo-output.txt) · [Light terminal](../assets/terminal-light.svg) · [Dark terminal](../assets/terminal-dark.svg)

The example has one Python test. An order of 5,000 cents should ship free. The checkout already has its own instructions when Wellcut enrolls it. The demo submits synthetic events to the installed hook commands and checks that Stop requests another turn after the failing check. The driver fixes the threshold comparison, then runs the verifier and confirms the two attempts in the report. At the end it checks that disabling Wellcut restores the original instructions.

## Replay the package demo

From the source release, with the npm archive in the parent directory, run the following command. Each run creates and removes its own Git worktree, npm prefix and local profile.

```sh
python3 -B tools/demo.py ../wellcut-1.0.0.tgz
```

With a compatible Codex CLI installed, add `--probe-codex` to check that Codex receives the installed guide and the fixture's original instruction. This inspection works offline. Add `--record` to regenerate the transcript and both theme captures from the archive.

## In a normal Codex chat

A separate signed-in trial ran `codex exec --ephemeral` against a disposable checkout equipped with the Wellcut npm package. Codex CLI 0.167.0 read the systematic-debugging skill, reproduced the boundary failure (`300 != 0`), corrected it, ran `./verify` successfully and wrote a checkpoint. Hooks and plugins were disabled for that turn. The transcript above exercises the hook commands separately. The authenticated run ended with this result.

> After the fix, the boundary test passed. Direct checks at 4,999, 5,000, and 5,001 cents returned fees of 300, 0, and 0 cents.

To try the same workflow interactively, open an equipped repository with `codex`. Review the project scripts and use the client's hook approval interface. In a new local chat, ask “Reproduce the failing fee threshold test, make the smallest correction, run ./verify and write a checkpoint for the next session.” Examine the diff, run `./verify` independently and compare `wellcut report` to the observed hook events. [Client trials and native hook evidence](compatibility.md)
