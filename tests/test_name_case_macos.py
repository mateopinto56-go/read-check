import unittest
from test_read_check import GitRepo, run


class NameCase(GitRepo):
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
