# Contributing to Wellcut

A report that reproduces a failure in a small Git checkout is a good contribution. Include your Wellcut version, what you expected, what happened, and the shortest command that shows the difference. For suspected vulnerabilities, use the private reporting instructions. [Security policy](SECURITY.md)

Use [Q&A](https://github.com/Lorenzo-Coslado/wellcut/discussions/categories/q-a) for setup questions and [Ideas](https://github.com/Lorenzo-Coslado/wellcut/discussions/categories/ideas) for workflows you would like to explore. An actionable bug or scoped feature request belongs in the [issue tracker](https://github.com/Lorenzo-Coslado/wellcut/issues/new/choose).

## Make a change

Fork the repository, clone your fork and create a branch for one change. The CLI starts in `bin/wellcut.cjs`. Command handling lives in `product/`. The installer, project templates, hook guard and pinned third-party materials live in `runtime/`.

Use a disposable project when testing changes to initialization, hooks or rollback. Keep its configuration and user-created files small enough to inspect before and after the operation. For a bug fix, include a regression check when the existing suite would miss the failure.

## Run the checks

From the source checkout, use Git, Node.js 18 or later, npm and Python 3.11 or later. Run the deterministic tests from the project root.

```sh
python3 -B -m unittest discover -s tests
```

For changes to the installer, CLI or shipped files, build and exercise the actual npm package in a temporary directory.

```sh
artifacts=$(mktemp -d)
python3 -B tools/release.py "$artifacts"
python3 -B tools/test_package.py "$artifacts"/*.tgz
python3 -B tools/demo.py "$artifacts"/*.tgz
```

These checks run offline without a Codex account. For a change that depends on a particular editor or Codex session, record the client version, what you observed and any steps still unverified. [Client test recipe](docs/compatibility.md)

## Open a pull request

Explain the behavior change and how you checked it. If the change adds or removes a public source file, update the sorted inventory in `tools/public-files.txt`. For vendored components, preserve their notices and update the recorded revision and digests when applicable. [Third-party notices](THIRD_PARTY_NOTICES.md)

Use synthetic examples in patches and reports. Keep credentials, personal paths, raw conversations and private project code out of the diff. Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).
