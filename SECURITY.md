# Security

This release runs locally. The npm package has no install scripts, network client or runtime npm dependencies. Installing the command leaves Codex settings alone. The regular project installer never downloads skills. Private manifests and original configuration bytes live outside the worktree.

## Report a vulnerability

Report vulnerabilities through the repository’s [private security advisory form](https://github.com/Lorenzo-Coslado/wellcut/security/advisories/new). Include the affected version, platform, impact and a synthetic reproduction. Keep credentials, business code and session logs out of public issues.

## Review a project

Open only worktrees you trust. Inspect the complete diff, the two commands in `.codex/hooks.json`, `verify`, `.harness/checks` if present, and the scripts they call. Approve the declarations in the native client. Approval binds the declaration and direct file digests. Tests, package-manager scripts, Git configuration, build tools and transitive dependencies still execute as local code. A client with a different Codex home or checkout path may require separate approval. Wellcut never grants that approval. Remove obsolete approvals in the client before replacing or disabling hooks, particularly if you intend to withdraw consent permanently.

Wellcut checks target paths, conflicts, backup digests and private state permissions. Keep other writers out of a checkout during lifecycle changes. Preserve independent backups of projects and Wellcut state. Files added under project memory are ordinary project files. Use synthetic data there when sharing a reproduction.

## Dependencies and releases

The two vendored skills are pinned by commit and content digest. Their license ships with the source and enrolled project. Updates require a reviewed inventory change, offline regression tests and an inspection of the release archive. The optional OMX profile uses its own lockfile. Test jobs have read-only repository access. The npm release job declares an environment named `npm` and can request an OIDC identity. Before using trusted publishing, configure its required reviewer and allowed release tags in GitHub Settings. Releases require a fresh full-history and artifact secret scan, manual review of publication contents and a human publisher.
