# Migrate from Terso 3.2

The CLI is now `wellcut`. Fresh installations use `WELLCUT_DATA_HOME`, which defaults to `$XDG_DATA_HOME/wellcut` or `~/.local/share/wellcut`. The installation record format and project paths are compatible with Terso 3.2. The private state directory contains originals, permissions, transaction journals and the most recent rollback generation. Project memory and checkpoints stay in the checkout.

## Keep existing registrations

Close agent sessions in the affected checkouts and finish any interrupted lifecycle operation with its original CLI. Install the Wellcut CLI. Run the following in a shell with the same Git worktrees and Codex home as before. If you had a custom Terso data directory, set `TERSO_DATA_HOME` to that directory first.

```sh
old_state="${TERSO_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/terso}"
test -d "$old_state/installations" && (
  set -e
  backup_dir=$(mktemp -d "$HOME/.wellcut-backup.XXXXXXXX")
  cp -Rp "$old_state" "$backup_dir/state"
  echo "Private backup created in $backup_dir"
)
```

Continue once the backup succeeds. Point Wellcut at the **same directory** in your shell profile and stop using the Terso CLI for these scopes.

```sh
export WELLCUT_DATA_HOME="${TERSO_DATA_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/terso}"
wellcut projects
```

In each registered project run `wellcut status`, then `wellcut update` and `wellcut doctor`. A disabled project stays disabled. If you used global guidance, run `wellcut status --global` followed by `wellcut update --global`. Wellcut reports locally changed managed files for reconciliation. Review the verifier and hook declarations and any native approval request after the update. Open a new local chat. You can now remove the old npm launcher with `npm uninstall -g terso-harness` if it was installed globally. Keep the private backup outside version control.

`wellcut rollback` restores the preceding recorded project generation. Use `wellcut rollback --global` for the preceding global change. An unchanged update preserves the existing rollback generation.

## Use a new state directory

For a fresh enrollment, use the old CLI and its original private state to run `terso uninstall` in each Terso-only project, plus `terso uninstall --global` if applicable. These operations preserve user-owned files, project notes and checkpoints. Resolve any reported conflicts with the original CLI first. Use `wellcut init` with its default private data directory after the old registration is removed. You can have Terso and Wellcut registrations for different worktrees.

If you manually copied the private directory and both copies register the **same scope**, keep both copies and back them up. Wellcut detects the original Terso directory at `TERSO_DATA_HOME` or its default path. It refuses to modify the checkout using a second store with the same registration. If the original is current, follow “Keep existing registrations” and use that single original store. If either copy has since changed the checkout, reconcile the records and user edits against your backups before running a lifecycle command.

If the original private directory is missing, recover it from backup before changing managed files. For an older harness version, restore the project with that version's installer before enrollment.
