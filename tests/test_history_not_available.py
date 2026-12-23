import hashlib, os, subprocess, tempfile, unittest
from pathlib import Path
from test_read_check import BIN, run


class HistoryNotAvailable(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve(); self.repo = self.d / "repo"; (self.repo / "docs").mkdir(parents=True)
        self.f = self.repo / "docs" / "rules.md"; self.f.write_text("one\n")
        self.report = self.d / "report.md"
        self.report.write_text("read 2026-02-01, sha %s\n" % hashlib.sha1(b"one\n").hexdigest()[:8])
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-q", "-m", "v1")
        self.f.write_text("two\n"); self.git("commit", "-qam", "v2")

    def git(self, *a, cwd=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd or self.repo, check=True, capture_output=True, text=True, timeout=20)

    def check(self, f, env=None):
        r = subprocess.run(["python3", str(BIN), "check", str(self.report), str(f), "--history"], capture_output=True, text=True, env={**os.environ, **(env or {})}, timeout=20)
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
