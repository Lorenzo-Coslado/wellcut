# What is a coding agent harness?

Run the same shipping test in a terminal and in a Codex session. Both can tell you whether it passed. Only the session has to decide *when* to run it and what to do if it fails. A coding agent harness supplies some of those decisions outside the model. In Wellcut, you can inspect them as files in the checkout.

## Read the installation as a contract

Start in a disposable Git project with a small test suite. Install the CLI, run `wellcut init`, then compare `git status --short` with `wellcut status --json`. The first shows Git’s view of the changes. The second tells you which files the installer manages. Look at four of them before opening a chat. [Quickstart](../README.md#quickstart)

| Question | Where to look | What to inspect |
|---|---|---|
| What should Codex do before editing? | The managed section in the effective root guide | Find the instruction to choose an observable success criterion. In the shipping example that criterion is a fee of zero at exactly 5,000 cents. |
| Where does the agent get a testing or debugging method? | The two directories under `.agents/skills/` | Open the skill text. It gives the agent a procedure it can consult. The installation inventory alone tells you nothing about whether a particular turn read it. |
| Who decides whether the change passes? | The executable `./verify` and the scripts it calls | Run the command yourself. An existing executable verifier stays in charge of the checks. The approved Stop hook can invoke that same command. |
| What can a new chat recover? | A handoff note under `.harness/memory/notes/taches/` | Record the boundary, the last result and the next check. A new chat can read the note from the same checkout. |

## Separate the evidence

In our signed-in CLI trial, Codex read the debugging skill, reproduced the 300-cent charge and corrected the comparison. In a separate fresh session, it recovered a marker written into a checkpoint between chats. That marker gave us a checkable answer to a narrow question: could this session read the project’s updated note? Neither observation establishes that a Stop hook ran. For that, we looked for an event in the report from an actual client dispatch. [Client trials](compatibility.md#what-the-qualification-measured)

You can qualify each part independently. A developer without a Codex account can exercise the verifier. A reviewer can inspect the installed guidance and the installer’s ownership record. An editor with unconfirmed hook support still needs its own dispatch trial. That division makes it possible to keep a useful manual check while investigating an integration. [Architecture](architecture.md) · [Try the Markdown handoff](faq.md#how-do-i-carry-a-decision-into-a-fresh-codex-session)
