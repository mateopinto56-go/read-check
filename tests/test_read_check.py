import hashlib, subprocess, tempfile, unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "read-check"

def run(*a):
    return subprocess.run(["python3", str(BIN), *map(str, a)], capture_output=True, text=True)

class ReadCheck(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.f = self.d / "rules.md"; self.f.write_text("rule one\n")
        self.sha = hashlib.sha1(self.f.read_bytes()).hexdigest()[:8]

    def report(self, sha):
        r = self.d / "report.md"; r.write_text(f"Done.\nread 2026-02-01, sha {sha}\n"); return r

    def test_sha_matches_shasum(self):
        self.assertEqual(run("sha", self.f).stdout.strip(), self.sha)

    def test_ok(self):
        self.assertEqual(run("check", self.report(self.sha), self.f).returncode, 0)

    def test_wrong(self):
        self.assertEqual(run("check", self.report("deadbeef"), self.f).returncode, 1)

    def test_missing_line(self):
        r = self.d / "r.md"; r.write_text("nothing here")
        self.assertEqual(run("check", r, self.f).returncode, 1)

    def test_stale_detected_via_git_history(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        self.f.write_text("rule two\n"); git("commit", "-qam", "v2")
        self.assertEqual(run("check", self.report(self.sha), self.f, "--history").returncode, 3)
        self.assertEqual(run("check", self.report(self.sha), self.f).returncode, 1)

    def test_stale_detected_across_file_deletion(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        first_sha = self.sha
        git("rm", "-q", "rules.md"); git("commit", "-q", "-m", "delete")
        self.f.write_text("rule three\n"); git("add", "rules.md"); git("commit", "-q", "-m", "readd")
        # first_sha lives in history, but the file was deleted in between;
        # history_shas must skip the deletion revision and still find it.
        self.assertEqual(run("check", self.report(first_sha), self.f, "--history").returncode, 3)

    def test_content_not_printed(self):
        self.assertNotIn("rule one", run("check", self.report(self.sha), self.f).stdout)

if __name__ == "__main__":
    unittest.main()
