import os, unittest
from test_read_check import GitRepo, run


class HistoryNotAvailable(GitRepo):
    def check(self, f, env=None):
        r = run("check", self.report, f, "--history", env={**os.environ, **(env or {})})
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.splitlines()), 1, "WRONG was reported without saying that the history was not searched")
        self.assertIn("cannot tell stale from wrong", r.stderr)

    def test_outside_a_repository(self):
        f = self.d / "loose.md"; f.write_text("two\n")
        self.check(f)

    def test_repository_of_another_user(self):
        self.check(self.f, {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})  # GitHub trusts every folder there

    def test_shallow_clone(self):
        self.git("clone", "-q", "--depth", "1", self.repo.as_uri(), str(self.d / "shallow"))
        self.check(self.d / "shallow" / "docs" / "rules.md")

    def test_partial_clone_that_cannot_fetch(self):
        self.git("config", "uploadpack.allowFilter", "true")
        self.git("clone", "-q", "--filter=blob:none", self.repo.as_uri(), str(self.d / "partial"))
        self.git("remote", "set-url", "origin", (self.d / "gone").as_uri(), cwd=self.d / "partial")
        self.check(self.d / "partial" / "docs" / "rules.md")

    def test_the_reason_is_what_git_said(self):
        f = self.d / "loose.md"; f.write_text("two\n")
        self.assertIn("not a git repository", run("check", self.report, f, "--history", env={**os.environ, "LC_ALL": "C"}).stderr)

    def test_one_warning_when_the_history_is_searched_twice(self):
        """In a git hook, GIT_DIR names a repository: it is asked first, and then the one that holds the file."""
        self.git("clone", "-q", "--depth", "1", self.repo.as_uri(), str(self.d / "shallow"))
        self.check(self.d / "shallow" / "docs" / "rules.md", {"GIT_DIR": str(self.d / "shallow" / ".git"), "GIT_WORK_TREE": str(self.d / "shallow")})

    def test_no_warning_when_one_of_the_two_searches_works(self):
        self.report.write_text("read 2026-02-01, sha deadbeef\n")
        r = run("check", self.report, self.f, "--history", env={**os.environ, "GIT_DIR": str(self.d / "gone")})
        self.assertEqual((r.returncode, r.stderr), (1, ""))

    def test_a_wrong_sha_with_full_history_has_no_warning(self):
        self.report.write_text("read 2026-02-01, sha deadbeef\n")
        r = run("check", self.report, self.f, "--history")
        self.assertEqual((r.returncode, r.stderr), (1, ""))


if __name__ == "__main__":
    unittest.main()
