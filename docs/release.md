# Wellcut 1.0.0 release

Wellcut 1.0.0 starts public versioning. The earlier 3.x builds were internal qualification runs. It ships the native CLI, two pinned skills, scoped configuration, verification hooks and persistent project memory. Installing the command is separate from enrolling a checkout. Users of earlier installations should read the [migration guide](migration.md).

## Build and inspect

To reproduce a published version, check out its exact tag (for example, `git checkout v1.0.0`) in a clean clone before running these commands. The source archive includes tests, CI, user documentation and the artwork. The npm package contains the launcher, Python modules, runtime templates, required notices and README. It has no install hooks or runtime npm dependencies. Git, npm, Node.js 18+ and Python 3.11+ are required. The optional OMX integration has its own dependency requirements.

```sh
python3 -B tools/check_source.py --history
python3 -B -m unittest discover -s tests
python3 -B tools/release.py ../wellcut-artifacts
python3 -B tools/test_package.py ../wellcut-artifacts/wellcut-1.0.0.tgz
python3 -B tools/demo.py ../wellcut-artifacts/wellcut-1.0.0.tgz
(cd ../wellcut-artifacts && shasum -a 256 -c SHA256SUMS)
```

Use the same npm version (11.21.3) to reproduce the reference archive. The reference build uses Node.js 26.14.0. The source tar normalizes ownership, modes and timestamps. Distribute the checksum file alongside the unsigned archives. GitHub Releases distributes the installable npm tarball. For an offline one-off invocation, run the following in a Git worktree with a reviewed archive.

```sh
npx --offline --yes --package /path/to/wellcut-1.0.0.tgz wellcut init
```

## Publish after maintainer approval

Use the approved independent checkout on main. Verify the destination owner, package name, social preview and [client limitations](compatibility.md). The following example assumes the artifacts are in the sibling directory used above.

```sh
git push -u origin main
git push origin v1.0.0
gh repo edit Lorenzo-Coslado/wellcut --add-topic codex --add-topic coding-agents \
  --add-topic developer-tools --add-topic verification --add-topic cli
gh run list --workflow ci.yml --branch main
```

Inspect the run for this exact commit with `gh run watch RUN_ID --exit-status`. Once it passes, attach the three local audited files. Set the social preview to `assets/branding/social-preview.png` in GitHub settings and enable private vulnerability reporting.

```sh
gh release create v1.0.0 --verify-tag --title "Wellcut 1.0.0" \
  --notes-file CHANGELOG.md ../wellcut-artifacts/wellcut-1.0.0.tgz \
  ../wellcut-artifacts/wellcut-1.0.0-source.tar.gz ../wellcut-artifacts/SHA256SUMS
```

For a new npm package, a maintainer can bootstrap the namespace interactively by staging the audited tarball. Staging a previously unused name creates a public placeholder and requires publication authorization. Review the staged artifact and approve with 2FA in the npm account. Bootstrap via local staging has no GitHub Actions provenance. [npm staged publishing](https://docs.npmjs.com/cli/v11/commands/npm-stage/)

```sh
npm login
npm stage publish ../wellcut-artifacts/wellcut-1.0.0.tgz --access public --ignore-scripts
npm stage list wellcut
# Use the ID printed by npm stage list.
npm stage view STAGE_ID
npm stage approve STAGE_ID
```

For releases with an established trusted publisher, protect the GitHub environment named `npm` with a reviewer and restrict deployment to release tags. Bind npm's trusted publisher to the owner, repository, workflow filename `release.yml` and environment `npm`. Grant permission to publish. Launch the workflow on the release tag after the reviewed files are attached. It checks every archive member, byte and executable mode against the tagged tree, validates the checksums and publishes the tarball with provenance. Use one publication path per version. [npm trusted publishing](https://docs.npmjs.com/trusted-publishers/)

```sh
gh workflow run release.yml --ref v1.0.0
```

After publication, check the exact version and dist-tag, inspect the hosted workflow, and exercise a fresh install in a disposable prefix and checkout. Confirm the registry tarball matches the approved download before changing the quickstart to `npm install -g wellcut`.

```sh
npm view wellcut@1.0.0 version dist.integrity
npm view wellcut dist-tags
dest="$(mktemp -d)"
npm pack wellcut@1.0.0 --pack-destination "$dest" --ignore-scripts
cmp "$dest/wellcut-1.0.0.tgz" ../wellcut-artifacts/wellcut-1.0.0.tgz
python3 -B tools/test_package.py "$dest/wellcut-1.0.0.tgz"
```

## Writing the next release notes

Open with the change a developer will notice and a link to the tag comparison. Group new features and fixes by user-visible behavior. Identify tested client and OS versions, remaining compatibility gaps and any breaking changes. Describe the upgrade from the previous release, including a project-level update or fresh hook review when required.

Give the exact npm version, prerequisites and install command. Name the installable tarball and source archive, link the checksum file and show how to verify the download. Link the matching tagged documentation. Record the observed npm publication and provenance state after publication.
