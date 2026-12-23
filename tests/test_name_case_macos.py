import hashlib, os, subprocess, tempfile, unittest
from pathlib import Path
from test_read_check import BIN, run


class NameCase(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve(); self.repo = self.d / "repo"; (self.repo / "docs").mkdir(parents=True)
        self.f = self.repo / "docs" / "rules.md"; self.f.write_text("one\n")
        self.report = self.d / "report.md"
        self.report.write_text("read 2026-02-01, sha %s\n" % hashlib.sha1(b"one\n").hexdigest()[:8])
        self.git("init", "-q"); self.git("add", "."); self.git("commit", "-q", "-m", "v1")
        self.f.write_text("two\n"); self.git("commit", "-qam", "v2")

    def git(self, *a, cwd=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=cwd or self.repo, check=True, capture_output=True, text=True, timeout=20)

    def test_stale_is_found_when_the_name_is_typed_in_another_case(self):
        typed = self.f.with_name("RULES.md")
        if not typed.exists():
            self.skipTest("this disk is case-sensitive")
        r = run("check", self.report, typed, "--history")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_stale_is_found_when_only_the_case_of_the_file_changed_on_disk(self):
        renamed = self.f.with_name("RULES.md"); self.f.rename(renamed)
        if not self.f.exists():
            self.skipTest("this disk is case-sensitive")
        r = run("check", self.report, self.f, "--history")   # git still stores rules.md
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
