import hashlib, os, subprocess, tempfile, unittest
from pathlib import Path
from test_read_check import BIN, run


class GitEnvInHooks(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve(); self.repo = self.d / "repo"; (self.repo / "docs").mkdir(parents=True)
        self.f = self.repo / "docs" / "rules.md"; self.f.write_text("one\n")
        self.report = self.d / "report.md"
        self.report.write_text("read 2026-02-01, sha %s\n" % hashlib.sha1(b"one\n").hexdigest()[:8])
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-q", "-m", "v1")
        self.f.write_text("two\n"); self.git("commit", "-qam", "v2")

    def git(self, *a, cwd=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd or self.repo, check=True, capture_output=True, text=True, timeout=20)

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
        r = subprocess.run(["python3", str(BIN), "check", str(self.report), str(self.f), "--history"], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_git_dir_set_on_purpose_wins_over_a_repository_next_to_the_file(self):
        (self.repo / ".git").rename(self.d / "store")
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-q", "-m", "another history")
        env = {**os.environ, "GIT_DIR": str(self.d / "store"), "GIT_WORK_TREE": str(self.repo)}
        r = subprocess.run(["python3", str(BIN), "check", str(self.report), str(self.f), "--history"], env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
