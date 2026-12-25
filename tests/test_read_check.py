import hashlib, json, os, subprocess, tempfile, unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "read-check"

def run(*a, cwd=None):
    return subprocess.run(["python3", str(BIN), *map(str, a)], capture_output=True, text=True, cwd=cwd)

class ReadCheck(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.f = self.d / "rules.md"; self.f.write_text("rule one\n")
        self.sha = hashlib.sha1(self.f.read_bytes()).hexdigest()[:8]

    def report(self, sha):
        r = self.d / "report.md"; r.write_text(f"Done.\nread 2026-02-01, sha {sha}\n"); return r

    def test_help_flags_exit_successfully(self):
        for flag in ("-h", "--help"):
            with self.subTest(flag=flag):
                result = run(flag)
                self.assertEqual(result.returncode, 0)
                self.assertIn("read-check", result.stdout)
                self.assertEqual(result.stderr, "")

    def test_missing_or_invalid_command_still_exits_with_usage_error(self):
        for args in ((), ("unknown",), ("--help", "extra")):
            with self.subTest(args=args):
                self.assertEqual(run(*args).returncode, 2)

    def test_sha_matches_shasum(self):
        self.assertEqual(run("sha", self.f).stdout.strip(), self.sha)

    def test_ok(self):
        self.assertEqual(run("check", self.report(self.sha), self.f).returncode, 0)

    def test_wrong(self):
        self.assertEqual(run("check", self.report("deadbeef"), self.f).returncode, 1)

    def test_wrong_names_every_cited_sha(self):
        r = self.d / "two.md"; r.write_text("read 2026-01-01, sha aaaaaaaa\nread 2026-02-01, sha bbbbbbbb\nread 2026-02-02, sha aaaaaaaa\n")
        out = run("check", r, self.f)
        self.assertEqual(out.returncode, 1)
        self.assertIn(f"WRONG: report cites aaaaaaaa, bbbbbbbb; current is {self.sha}", out.stdout)
        self.assertIn(f"WRONG: report cites deadbeef, current is {self.sha}", run("check", self.report("deadbeef"), self.f).stdout)

    def test_full_shasum_output_is_accepted(self):
        full = hashlib.sha1(self.f.read_bytes()).hexdigest()
        self.assertEqual(run("check", self.report(full), self.f).returncode, 0)
        self.assertEqual(run("check", self.report(full[:12]), self.f).returncode, 0)
        wrong = full[:8] + ("0" if full[8] != "0" else "1") + full[9:]
        self.assertEqual(run("check", self.report(wrong), self.f).returncode, 1)

    def test_impossible_date_is_not_a_citation(self):
        r = self.d / "baddate.md"; r.write_text(f"read 2026-99-99, sha {self.sha}\n")
        out = run("check", r, self.f)
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("MISSING", out.stdout)
        self.assertIn("2026-99-99", out.stdout)

    def test_missing_line(self):
        r = self.d / "r.md"; r.write_text("nothing here")
        out = run("check", r, self.f)
        self.assertEqual(out.returncode, 1); self.assertIn("MISSING", out.stdout)

    def test_read_must_be_a_whole_word(self):
        r = self.d / "r.md"
        for before in ("b", "proof", "Proof", "last_"):
            with self.subTest(before=before):
                r.write_text(f"{before}read 2026-02-01, sha {self.sha}\n")
                self.assertEqual(run("check", r, self.f).returncode, 1)

    def test_markup_next_to_read_does_not_hide_the_citation(self):
        r, line = self.d / "r.md", f"read 2026-02-01, sha {self.sha}"
        for text in (f"_{line} (rules)._", f"__{line}.__", json.dumps({"text": f"Done.\n{line}\n"}), json.dumps({"text": f"Done.\n_{line}._"}),
                     f"\x1b[1m{line}\x1b[0m", f"\x1b[1;32m{line}\x1b[0m", f"\u5df2{line}",
                     json.dumps(f"\u201c{line}\u201d"), json.dumps(f"\u00ab{line}\u00bb"), json.dumps(f"\x1b[1m{line}\x1b[0m"), json.dumps(json.dumps(f"a\n{line}")),
                     f"\x1b[01;31m\x1b[K{line}\x1b[m\x1b[K", f"\x1b[2K{line}",   # grep --color, a redrawn line
                     *(before + line for before in ("\\x1b[1m", "\\033[1m", "\\e[1m", "^[[1m", "[1m", "\x1b(B", "\\033(B", "\\fB", "\\f(CW",
                                                    "\\xc2\\xab", "\\U0001f4dc", "%0A", "=C2=AB", "\\", "\\r", "\\f", "\\b", "\\n_"))):
            with self.subTest(text=text):
                r.write_text(text, encoding="utf-8")
                self.assertEqual(run("check", r, self.f).returncode, 0)

    def test_stale_detected_via_git_history(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        self.f.write_text("rule two\n"); git("commit", "-qam", "v2")
        self.assertEqual(run("check", self.report(self.sha), self.f, "--history").returncode, 3)
        self.assertEqual(run("check", self.report(self.sha), self.f).returncode, 1)
        self.assertEqual(run("check", "--history", self.report(self.sha), self.f).returncode, 3)

    def test_unknown_option_or_extra_argument_is_usage_error(self):
        for args in (("check", self.report(self.sha), self.f, "--histroy"), ("check", self.report(self.sha), self.f, self.f), ("check", self.report(self.sha))):
            with self.subTest(args=args):
                r = run(*args)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)

    def test_unreadable_path_is_usage_error(self):
        nope = self.d / "nope.md"
        for args in (("sha", nope), ("sha", self.d), ("check", nope, self.f), ("check", self.report(self.sha), nope), ("check", self.f, nope)):
            with self.subTest(args=args):
                r = run(*args)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("read-check: cannot read", r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_double_dash_ends_options(self):
        (self.d / "-report.md").write_text(self.report(self.sha).read_text())
        r = run("check", "--history", "--", "-report.md", self.f, cwd=self.d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = run("check", "-report.md", self.f, "--history", cwd=self.d)   # the name of an existing file is not an unknown option
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = run("check", "--", "--history", self.f, cwd=self.d)   # after -- it is a path, and it does not exist
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
        self.assertTrue(r.stderr.startswith("read-check: cannot read '--history': "), r.stderr)
        (self.d / "-rules.md").write_text("rule one\n")
        r = run("sha", "--", "-rules.md", cwd=self.d)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, self.sha), r.stderr)
        for name in ("--", "--unknown"):
            (self.d / name).write_text("rule one\n")
            for args in (("sha", name), ("sha", "--", name)):   # sha has no options, so an existing file is not ambiguous
                r = run(*args, cwd=self.d)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, self.sha), r.stderr)
        r = run("sha", "--missing", cwd=self.d)
        self.assertEqual((r.returncode, r.stdout, len(r.stderr.splitlines())), (2, "", 1), r.stderr)

    def test_diagnostics_stay_on_one_line(self):
        for args in (("sha", self.d / "a\nb"), ("check", self.report(self.sha), self.f, "--x\ny"), ("sha", self.f, "x\ny"), ()):
            with self.subTest(args=args):
                r = run(*args)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)

    def test_stale_detected_across_file_deletion(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        first_sha = self.sha
        git("rm", "-q", "rules.md"); git("commit", "-q", "-m", "delete")
        self.f.write_text("rule three\n"); git("add", "rules.md"); git("commit", "-q", "-m", "readd")
        # first_sha lives in history, but the file was deleted in between;
        # history_shas must skip the deletion revision and still find it.
        self.assertEqual(run("check", self.report(first_sha), self.f, "--history").returncode, 3)

    def test_history_stops_on_unreadable_revision(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        first_sha = self.sha
        self.f.write_text("rule two\n"); git("add", "rules.md"); git("commit", "-q", "-m", "v2")
        blob = git("rev-parse", "HEAD:rules.md").stdout.decode().strip()
        self.f.write_text("rule three\n"); git("add", "rules.md"); git("commit", "-q", "-m", "v3")
        (self.d / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        # v2 still exists in its tree but cannot be read: that is not a deletion,
        # so the scan must stop instead of matching the older v1.
        r = run("check", self.report(first_sha), self.f, "--history")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertTrue(r.stdout.startswith("WRONG:"), r.stdout)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
        self.assertIn("cannot tell stale from wrong", r.stderr)

    def test_history_ignores_revisions_where_path_was_a_directory(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); self.f.unlink(); self.f.mkdir(); (self.f / "x").write_text("x\n")
        git("add", "rules.md"); git("commit", "-q", "-m", "dir")
        rev = git("rev-parse", "HEAD").stdout.decode().strip()
        listing = git("show", f"{rev}:./rules.md").stdout   # what `git show` prints for a tree
        git("rm", "-rq", "rules.md"); self.f.write_text("rule three\n"); git("add", "rules.md"); git("commit", "-q", "-m", "file")
        # a directory listing is not a version of the file, so citing its sha is WRONG, not STALE
        r = run("check", self.report(hashlib.sha1(listing).hexdigest()[:8]), self.f, "--history")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_stale_detected_in_an_accented_folder_without_a_utf8_locale(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        f = self.d / "\u00cdndice" / "reglas \u00f1.md"; f.parent.mkdir(); f.write_text("rule one\n")
        git("init", "-q"); git("add", "."); git("commit", "-q", "-m", "v1")
        f.write_text("rule two\n"); git("commit", "-qam", "v2")
        for name in ("C", "en_US.US-ASCII", "en_US.ISO8859-1"):   # Linux fails with the first, macOS with the second
            with self.subTest(locale=name):
                env = {**os.environ, "LC_ALL": name, "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
                r = subprocess.run(["python3", str(BIN), "check", str(self.report(self.sha)), str(f), "--history"], capture_output=True, env=env)
                self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_stale_detected_when_checkout_converts_line_endings(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); (self.d / ".gitattributes").write_text("*.md text eol=crlf\n")
        sub = self.d / "docs"; sub.mkdir(); f = sub / "rules.md"
        f.write_bytes(b"rule one\r\n"); git("add", "."); git("commit", "-q", "-m", "v1")
        old = hashlib.sha1(f.read_bytes()).hexdigest()[:8]   # what the author saw on disk
        lf = hashlib.sha1(b"rule one\n").hexdigest()[:8]     # what git stores
        f.write_bytes(b"rule two\r\n"); git("commit", "-qam", "v2")
        for sha in (old, lf):
            r = run("check", self.report(sha), f, "--history")
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_stale_detected_for_version_dropped_by_a_merge(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        git("checkout", "-q", "-b", "side")
        self.f.write_text("rule from side\n"); git("commit", "-qam", "side")
        side = hashlib.sha1(self.f.read_bytes()).hexdigest()[:8]
        git("checkout", "-q", "-")
        self.f.write_text("rule two\n"); git("commit", "-qam", "v2")
        git("merge", "-q", "-s", "ours", "-m", "merge", "side")   # conflict settled in favour of this branch
        r = run("check", self.report(side), self.f, "--history")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_a_match_only_shows_what_the_report_cites(self):
        r = self.d / "both.md"; r.write_text(f"read 1999-01-01, sha {self.sha}\nread 2026-02-01, sha deadbeef\n")
        self.assertEqual(run("check", r, self.f).returncode, 0)   # any date, and one current sha among others is enough

    def test_history_limits_stated_in_the_readme(self):
        git = lambda *a: subprocess.run(["git", "-C", str(self.d), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "rules.md"); git("commit", "-q", "-m", "v1")
        git("checkout", "-q", "-b", "side"); self.f.write_text("side rule\n"); git("commit", "-qam", "side")
        side = run("sha", self.f).stdout.strip()
        git("checkout", "-q", "-"); self.f.write_text("rule two\n"); git("commit", "-qam", "v2")
        self.assertEqual(run("check", self.report(self.sha), self.f, "--history").returncode, 3)
        self.assertEqual(run("check", self.report(side), self.f, "--history").returncode, 1)   # unmerged branch
        git("clone", "-q", "--depth", "1", self.d.as_uri(), str(self.d / "shallow"))
        self.assertEqual(run("check", self.report(self.sha), self.d / "shallow" / "rules.md", "--history").returncode, 1)
        git("mv", "rules.md", "renamed.md"); git("commit", "-q", "-m", "rename")
        self.assertEqual(run("check", self.report(self.sha), self.d / "renamed.md", "--history").returncode, 1)

    def test_content_not_printed(self):
        for sha, code in ((self.sha, 0), ("deadbeef", 1)):
            with self.subTest(sha=sha):
                out = run("check", self.report(sha), self.f)
                self.assertEqual(out.returncode, code, out.stderr); self.assertNotIn("rule one", out.stdout + out.stderr)

if __name__ == "__main__":
    unittest.main()
