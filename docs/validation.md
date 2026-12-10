# Release evidence for 1.0.0

The npm artifact tested before publication is `wellcut-1.0.0.tgz`, SHA-256 `aeab8a447e6347b4aac4e44e22525ea568684d05b94abd0838183a21f6e056dd`. The source and npm inventories differ deliberately. The source includes the public test suite, release tools, graphics and documentation. Run the [release checks](release.md) on the source checkout or extracted source archive.

The Debian container, authenticated client and minimum-version trials used the final private build. The public release runs the product and package checks again.

| Check | Observed result |
|---|---|
| macOS 26.6.2 arm64 | 32 product tests passed. Node 26.14.0, npm 11.21.3, Python 3.15.2 and Git 2.56.0. |
| Debian 12 arm64 | 32 product tests passed in a non-root container with Python 3.11.2, Node 22.24.0, npm 10.9.9 and Git 2.39.5. A second container passed the packaged smoke test with Node 18.20.8 and Python 3.11.2. |
| Historical reference | 29 product tests passed on the pre-rename snapshot. Another 25 private legacy regression tests passed (15 installer/core, 7 benchmark utilities, 3 grading controls). Their fixtures and historical code remain outside the public release. The grading controls required native macOS Seatbelt. |
| Package isolation | A non-root Linux container with a read-only root filesystem, a temporary working directory and no external network received the tarball and a smoke-test driver. It installed with npm and initialized with npx without access to the source repository. |
| Registry command syntax | A fresh npm cache in a disposable Linux container fetched the reviewed tarball from a loopback test registry. Both `npx wellcut init` and `npm install -g wellcut` worked. |
| Public npm release | The registry served 1.0.0 under the `latest` tag. Anonymous `npm install -g wellcut` and `npx --yes wellcut init` passed on macOS with separate empty caches. The installed binary reported 1.0.0, `wellcut doctor` showed the project enabled, and `./verify` passed. The registry tarball matched the GitHub release byte for byte and passed the offline lifecycle test. [npm package](https://www.npmjs.com/package/wellcut/v/1.0.0) |
| Lifecycle | Checked version, project and global scopes, existing instructions, idempotent init, conflicts, failed operations and retry, enable/disable, update, rollback, project registry, reports, removal and retained user checkpoints. |
| Terso migration | The actual earlier npm archive enrolled a synthetic project and global scope. Wellcut reused the original state, updated both, restored the prior declarations on rollback, and preserved the user guide and checkpoint on removal. Separate state directories claiming the same scope are rejected. |
| Terminal | Checked both backgrounds in a pseudoterminal, redirected output, explicit ASCII, NO_COLOR, JSON, stderr for operational failures and exit status. [Real transcript and renders](demo.md) |
| Agent behavior | See the [client matrix and manual Desktop recipe](compatibility.md). Model-backed trials run separately from CI. |
| Provenance and redistribution | Compared the nine vendored Superpowers files, including LICENSE, with their SHA-256 inventory and the pinned upstream tree. The core uses Python and Node standard libraries. Optional OMX dependencies have a separate lockfile. |
| Workflow definitions | Both pinned-action workflows passed actionlint 1.7.12. |
| Release contents | Each member of both archives is checked against the reviewed source by relative path, regular-file type, byte content and executable mode. Archive creation uses only the explicit public inventory. Rebuilding from the extracted source with the reference toolchain reproduced both archives byte for byte. The release includes independent SHA-256 checksums. |

The [v1.0.0 tagged build](https://github.com/Lorenzo-Coslado/wellcut/actions/runs/48666813134) passed on macOS and Ubuntu. Production projects, WSL and cloud agent sessions were outside these trials.
