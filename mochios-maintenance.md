# mochiOS newlib maintenance

mochiOS maintains this repository at https://github.com/mochiOS/newlib on the
`master` branch. It contains the original newlib/Cygwin history and the mochiOS
runtime, pthread and POSIX compatibility changes. Existing upstream licenses
remain authoritative.

Normal workspace synchronization uses the mochiOS repository declared in the OS
workspace's `default.xml`. `scripts/push.pl` pushes this project to mochiOS with
other first-party components. Do not push mochiOS changes to Sourceware.

The canonical upstream remains https://sourceware.org/git/newlib-cygwin.git.
From this repository, run `./update.sh` to fetch upstream master and report
commit counts without modifying the current branch or worktree. Use
`./update.sh --merge` on a clean maintenance/work branch to explicitly merge the
fetched commit. Conflicts stop the merge normally for maintainer resolution;
resolve them or run `git merge --abort`. No reset, rebase, force push or release
is performed by the updater.

Review upstream integration and validate the affected C/C++ SDK/runtime before
pushing the maintained branch. Do not automatically replace mochiOS changes with
upstream files. SDK release publication remains a separate maintainer action.
