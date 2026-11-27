#!/usr/bin/env python3
"""Updater integration tests in throwaway Git repositories; no network/push."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'update.sh'
REAL_GIT = shutil.which('git')

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='newlib-update-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.local, self.upstream = self.base / 'local', self.base / 'upstream'
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0', GIT_EDITOR='true')
        for p in [self.local, self.upstream]:
            p.mkdir()
            self.git(p, 'init', '-q', '-b', 'master')
            self.git(p, 'config', 'user.name', 'Updater Test')
            self.git(p, 'config', 'user.email', 'updater@example.invalid')
            self.git(p, 'config', 'commit.gpgsign', 'false')
        (self.upstream / 'base.txt').write_text('base\n')
        shutil.copy2(SOURCE, self.upstream / 'update.sh')
        self.commit(self.upstream, 'base')
        self.git(self.local, 'fetch', str(self.upstream), 'master')
        self.git(self.local, 'reset', '--hard', 'FETCH_HEAD')
        (self.local / 'mochios.txt').write_text('local changes\n')
        self.commit(self.local, 'mochiOS changes')
        self.original = self.git(self.local, 'rev-parse', 'HEAD').stdout.strip()
        (self.upstream / 'upstream.txt').write_text('upstream changes\n')
        self.commit(self.upstream, 'upstream changes')
        self.upstream_head = self.git(self.upstream, 'rev-parse', 'HEAD').stdout.strip()
        # Intercept only the exact upstream fetch. Everything else uses real Git.
        shim = self.base / 'bin'; shim.mkdir()
        executable = shim / 'git'
        executable.write_text('''#!/usr/bin/env python3
import os,sys
args=sys.argv[1:]
if 'fetch' in args:
    expected='https://sourceware.org/git/newlib-cygwin.git'
    assert args[2:] == ['fetch','--no-tags',expected,'refs/heads/master:refs/remotes/sourceware/master'], args
    args[args.index(expected)]=os.environ['TEST_UPSTREAM']
assert 'push' not in args and 'rebase' not in args, args
os.execv(os.environ['TEST_GIT'], [os.environ['TEST_GIT']]+args)
''')
        executable.chmod(0o755)
        self.env.update(PATH=str(shim) + os.pathsep + self.env['PATH'],
                        TEST_GIT=REAL_GIT, TEST_UPSTREAM=str(self.upstream))

    def git(self, where, *args):
        return subprocess.run([REAL_GIT, '-C', str(where), *args], env=self.env,
                              text=True, capture_output=True, check=True)

    def commit(self, where, message):
        self.git(where, 'add', '.')
        self.git(where, 'commit', '-qm', message)

    def update(self, *args):
        return subprocess.run(['bash', str(self.local / 'update.sh'), *args],
                              cwd=self.base, env=self.env, text=True, capture_output=True)

    def test_check_preserves_branch_and_dirty_work(self):
        (self.local / 'mochios.txt').write_text('uncommitted work\n')
        r = self.update()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git(self.local, 'rev-parse', 'HEAD').stdout.strip(), self.original)
        self.assertEqual((self.local / 'mochios.txt').read_text(), 'uncommitted work\n')
        self.assertEqual(self.git(self.local, 'rev-parse', 'sourceware/master').stdout.strip(), self.upstream_head)
        self.assertIn('Upstream-only commits: 1', r.stdout)

    def test_merge_preserves_both_histories(self):
        r = self.update('--merge')
        self.assertEqual(r.returncode, 0, r.stderr)
        parents = self.git(self.local, 'show', '-s', '--format=%P', 'HEAD').stdout.split()
        self.assertEqual(parents, [self.original, self.upstream_head])
        self.assertEqual((self.local / 'mochios.txt').read_text(), 'local changes\n')
        self.assertEqual((self.local / 'upstream.txt').read_text(), 'upstream changes\n')

    def test_merge_rejects_dirty_or_detached_checkout(self):
        (self.local / 'untracked.txt').write_text('keep me\n')
        self.assertNotEqual(self.update('--merge').returncode, 0)
        self.assertEqual((self.local / 'untracked.txt').read_text(), 'keep me\n')
        (self.local / 'untracked.txt').unlink()
        self.git(self.local, 'checkout', '--detach', '-q')
        self.assertNotEqual(self.update('--merge').returncode, 0)
        self.assertEqual(self.git(self.local, 'rev-parse', 'HEAD').stdout.strip(), self.original)

if __name__ == '__main__': unittest.main()
