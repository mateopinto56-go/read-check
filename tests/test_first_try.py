"""What somebody meets the first time: a sha in backticks, a line that is nearly right, a pipe that closes, an accent."""
import hashlib, os, subprocess, tempfile, unicodedata, unittest
from pathlib import Path
from test_read_check import BIN, GitRepo, run


class FirstTry(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.f = self.d / "rules.md"; self.f.write_text("rule one\n")
        self.sha = hashlib.sha1(b"rule one\n").hexdigest()[:8]; self.r = self.d / "report.md"

    def check(self, text):
        self.r.write_text(text, encoding="utf-8")
        return run("check", self.r, self.f)

    def test_the_line_can_be_written_the_way_markdown_is_written(self):
        for text in ("read 2026-02-01, sha `{}`", "**read** 2026-02-01, sha {}", "**Read:** 2026-02-01, **sha:** `{}`", "_read 2026-02-01, sha {}_",
                     "__read 2026-02-01, sha {}__", "read 2026-02-01 (sha {})", "read 2026-02-01 sha {}", "read 2026-02-01, SHA-1 {}", "read 2026-02-01, sha1: {}"):
            with self.subTest(text=text):
                self.assertEqual(self.check(text.format(self.sha) + "\n").returncode, 0)
                wrong = self.check(text.format("deadbeef") + "\n")
                self.assertEqual((wrong.returncode, wrong.stdout), (1, f"WRONG: report cites deadbeef, current is {self.sha}\n"))

    def test_other_words_and_other_lengths_are_still_not_a_citation(self):
        for text in ("last_read 2026-02-01, sha {}", "bread 2026-02-01, sha `{}`", "read 2026-02-01, sha {}z", "read 2026-02-01, sha {}_old", "read 2026-02-01, sha {}" + "0" * 33,
                     "read 2026-02-01, shaft {}", "read 2026-02-01, sha256 {}", "read RULES.md 2026-02-01, sha {}"):
            with self.subTest(text=text):
                r = self.check(text.format(self.sha) + "\n")
                self.assertEqual((r.returncode, r.stdout[:8]), (1, "MISSING:"))

    def test_missing_says_which_line_is_nearly_right_without_printing_it(self):
        for line in ("read 2026-02-01, sha 1a2b3c4", "read on 2026-02-01, sha 1a2b3c4d", "read 2026-2-1, sha 1a2b3c4d"):
            with self.subTest(line=line):
                r = self.check(f"I read that we share it.\n\n{line} SECRET\n")
                self.assertEqual(r.returncode, 1)
                self.assertIn("; line 3 is close, ", r.stdout); self.assertNotIn("SECRET", r.stdout)
        self.assertIn("; `read-check sha FILE` prints the sha", self.check("I read that we share it.\n").stdout)

    def test_missing_says_that_the_two_files_are_swapped(self):
        self.r.write_text(f"read 2026-02-01, sha {self.sha}\n")
        r = run("check", self.f, self.r)
        self.assertEqual(r.returncode, 1); self.assertIn("the two files look swapped", r.stdout)

    def test_a_report_saved_as_utf_16_is_read(self):
        self.r.write_bytes(f"read 2026-02-01, sha {self.sha}\r\n".encode("utf-16"))   # with its mark at the start
        self.assertEqual(run("check", self.r, self.f).returncode, 0)

    def test_help_after_a_command(self):
        for args in (("check", "--help"), ("sha", "-h")):
            r = run(*args)
            self.assertEqual((r.returncode, r.stderr), (0, "")); self.assertIn("Exit codes:", r.stdout)

    def test_the_exit_code_is_the_answer_when_nobody_reads_the_output(self):
        self.r.write_text(f"read 2026-02-01, sha {self.sha}\n")
        for args, code in ((("check", self.r, self.f), 0), (("check", self.f, self.f), 1), (("check", self.d / "nope", self.f), 2), (("--help",), 0)):
            with self.subTest(args=args):
                reader, writer = os.pipe(); os.close(reader)   # what `2>&1 | true` does, without the race
                try:
                    p = subprocess.run(["python3", str(BIN), *map(str, args)], stdout=writer, stderr=writer, timeout=20)
                finally:
                    os.close(writer)
                self.assertEqual(p.returncode, code)


class History(GitRepo):
    def test_stale_names_a_commit_that_has_the_cited_version(self):
        first = self.git("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        r = run("check", self.report, self.f, "--history")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn(f"the cited one is in commit {first[:12]}\n", r.stdout)

    def test_stale_is_found_when_git_has_the_other_form_of_an_accent(self):
        one, two = (unicodedata.normalize(form, "\u00f1and\u00fa.md") for form in ("NFC", "NFD"))
        for stored, typed in ((one, two), (two, one)):
            for setting in ("false", "true"):   # "true" is what git sets on macOS
                with self.subTest(stored=len(stored), setting=setting):
                    folder = self.repo / f"{len(stored)}{setting}"; folder.mkdir()
                    if not self.same_file(folder, stored, typed):
                        self.skipTest("on this disk they are two names")
                    self.git("config", "core.precomposeunicode", "false")
                    f = folder / stored; f.write_text("one\n"); self.git("add", "."); self.git("commit", "-qm", "v1")
                    f.write_text("two\n"); self.git("commit", "-qam", "v2"); self.git("config", "core.precomposeunicode", setting)
                    r = run("check", self.report, folder / typed, "--history")
                    self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_stale_is_found_when_git_has_the_other_form_of_an_accent_of_the_folder(self):
        one, two = (unicodedata.normalize(form, "\u00cdndice") for form in ("NFC", "NFD"))
        for setting in ("true", "false"):
            with self.subTest(setting=setting):
                self.git("config", "core.precomposeunicode", setting)   # with "true", macOS stores the form that is not on disk
                folder = self.repo / setting / two; folder.mkdir(parents=True)
                if not (self.repo / setting / one).exists():
                    self.skipTest("on this disk they are two names")
                f = folder / "rules.md"; f.write_text("one\n"); self.git("add", "."); self.git("commit", "-qm", "v1")
                f.write_text("two\n"); self.git("commit", "-qam", "v2"); self.git("config", "core.precomposeunicode", "true")
                r = run("check", self.report, f, "--history")
                self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    @staticmethod
    def same_file(folder, a, b):
        (folder / a).write_text(""); return (folder / b).exists()


if __name__ == "__main__":
    unittest.main()
