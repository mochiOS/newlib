#!/usr/bin/env bash
# Fetch upstream newlib without replacing the mochiOS maintenance history.
set -euo pipefail

usage() {
    cat <<'HELP'
Usage: ./update.sh [--merge]

Fetch Sourceware master and show upstream/local commit counts.
With --merge, merge the fetched commit into the current clean branch.
This script never resets history, switches branches, pushes or publishes.

Normal mochiOS development syncs with mochiOS/newlib, not Sourceware.
HELP
}
merge=false
case "${1:-}" in
    '') ;;
    --merge) merge=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
esac
if (( $# > 1 )); then usage >&2; exit 2; fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
repo=$(git -C "$root" rev-parse --show-toplevel)
if [[ "$repo" != "$root" ]]; then
    echo 'Run this script from a newlib repository checkout.' >&2
    exit 1
fi
if $merge; then
    git -C "$root" symbolic-ref --quiet HEAD >/dev/null || {
        echo 'Merge requires an attached branch.' >&2; exit 1;
    }
    if [[ -n "$(git -C "$root" status --porcelain)" ]]; then
        echo 'Commit or otherwise preserve working tree changes before merging.' >&2
        exit 1
    fi
    for state in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply; do
        if [[ -e "$(git -C "$root" rev-parse --path-format=absolute --git-path "$state")" ]]; then
            echo 'Finish the existing merge, rebase or sequencer operation first.' >&2
            exit 1
        fi
    done
fi
# Fetch directly from the canonical upstream rather than trusting a mutable
# remote URL. The separate ref cannot move the maintained branch.
git -C "$root" fetch --no-tags https://sourceware.org/git/newlib-cygwin.git \
    refs/heads/master:refs/remotes/sourceware/master
upstream=$(git -C "$root" rev-parse refs/remotes/sourceware/master)
read -r local_count upstream_count < <(git -C "$root" rev-list --left-right --count "HEAD...$upstream")
printf 'Local-only commits: %s\nUpstream-only commits: %s\n' "$local_count" "$upstream_count"
if $merge; then
    git -C "$root" merge --no-edit "$upstream"
    echo 'Review the merge and run SDK/runtime checks before pushing mochiOS/newlib.'
else
    echo 'No source changes applied. Use --merge to integrate upstream after review.'
fi
