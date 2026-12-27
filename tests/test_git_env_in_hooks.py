import os, unittest
from test_read_check import BIN, GitRepo, run


class GitEnvInHooks(GitRepo):
    def test_stale_is_found_from_a_pre_commit_hook_in_a_worktree(self):
        out = self.d / "out.txt"
        hook = self.repo / ".git" / "hooks" / "pre-commit"; hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\npython3 "%s" check "%s" docs/rules.md --history > "%s"; echo "exit=$?" >> "%s"\n' % (BIN, self.report, out, out))
        hook.chmod(0o755)
        self.git("worktree", "add", "-q", str(self.d / "wt"), "-b", "other")
        self.git("commit", "-q", "--allow-empty", "-m", "x", cwd=self.d / "wt")
        self.assertIn("exit=3", out.read_text())

    def test_git_dir_set_on_purpose_still_works(self):
        """Files tracked from a separate git directory, with no .git next to them."""
        (self.repo / ".git").rename(self.d / "store")
        env = {**os.environ, "GIT_DIR": str(self.d / "store"), "GIT_WORK_TREE": str(self.repo)}
        r = run("check", self.report, self.f, "--history", env=env)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_git_dir_set_on_purpose_wins_over_a_repository_next_to_the_file(self):
        (self.repo / ".git").rename(self.d / "store")
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-q", "-m", "another history")
        env = {**os.environ, "GIT_DIR": str(self.d / "store"), "GIT_WORK_TREE": str(self.repo)}
        r = run("check", self.report, self.f, "--history", env=env)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
