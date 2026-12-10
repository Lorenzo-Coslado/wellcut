# Contributing

Start with a small synthetic Git worktree. Record the expected behaviour, what happened, the affected version and the shortest verification command. Include a candidate cause or regression check when known. A recurring failure with evidence can justify a new rule or workflow.

The native entry point is `bin/wellcut.cjs`. The orchestration code is in `product/`. `runtime/` contains the Python installer primitives, templates, hook guard and pinned third-party materials. Keep changes to behaviour and installer ownership independently reviewable.

Run the suite from the source directory with Git, Node.js, npm and Python 3.11+ available.

```sh
python3 -B -m unittest discover -s tests
python3 -B tools/release.py ../wellcut-artifacts
python3 -B tools/test_package.py ../wellcut-artifacts/wellcut-1.0.0.tgz
python3 -B tools/demo.py ../wellcut-artifacts/wellcut-1.0.0.tgz
```

Add new public files deliberately to `tools/public-files.txt`. A pull request should describe the user-visible change, how it was verified and any client or platform still untested. Authenticated client tests use a contributor's own test session. CI needs no AI credentials.
