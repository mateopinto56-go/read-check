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

    def test_a_wrong_sha_with_full_history_has_no_warning(self):
        self.report.write_text("read 2026-02-01, sha deadbeef\n")
        r = run("check", self.report, self.f, "--history")
        self.assertEqual((r.returncode, r.stderr), (1, ""))


if __name__ == "__main__":
    unittest.main()
