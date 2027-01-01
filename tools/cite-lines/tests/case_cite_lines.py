"""Tests for bin/cite-lines. Each wrong-citation test is a red case: it must fail if the check stops working."""
import importlib.machinery
import importlib.util
import io
import contextlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
_loader = importlib.machinery.SourceFileLoader("cite_lines", str(HERE / "bin" / "cite-lines"))
_spec = importlib.util.spec_from_loader("cite_lines", _loader)
cl = importlib.util.module_from_spec(_spec)
_loader.exec_module(cl)

SOURCE = ("def add(a, b):\n    total = a + b\n    return total\n"
          "if ACTIVE:  # nested\n    run(cmd)\n"
          "raise SystemExit(\"error: %s is missing\" % tool)\n")


class CiteLinesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "calc.py").write_text(SOURCE, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_on(self, markdown):
        md = self.root / "doc.md"
        md.write_text(markdown, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = cl.main(["--root", str(self.root), str(md)])
        return code, out.getvalue()

    def test_a_file_without_citations_shows_how_one_looks(self):
        code, out = self.run_on("See `src/calc.py:2`, which has the total.\n")
        self.assertEqual((code, out), (0, "citations=0 ok=0 wrong=0 skipped=0 (none found: a citation looks like `path`, line N (`code`))\n"))
        for text in ("See `src/calc.py`, line 2 (`total = a + b`).\n", "See `src/calc.py`, line 2 here.\n"):
            self.assertNotIn("none found", self.run_on(text)[1])

    def test_correct_citation_passes(self):
        code, out = self.run_on("See `src/calc.py`, line 2 (`total = a + b`).\n")
        self.assertEqual(code, 0)
        self.assertIn("citations=1 ok=1 wrong=0 skipped=0", out)

    def test_wrong_line_fails(self):
        code, out = self.run_on("See `src/calc.py`, line 1 (`total = a + b`).\n")
        self.assertEqual(code, 1)
        self.assertIn("code not on line 1", out)

    def test_missing_file_fails(self):
        code, out = self.run_on("See `src/nope.py`, line 2 (`total = a + b`).\n")
        self.assertEqual(code, 1)
        self.assertIn("file not found", out)

    def test_line_past_end_fails(self):
        code, out = self.run_on("See `src/calc.py`, line 9 (`return total`).\n")
        self.assertEqual(code, 1)
        self.assertIn("file has 6 lines", out)

    def test_first_line_past_end_fails(self):
        # the file has 6 lines: line 6 exists, line 7 is the first one that does not
        self.assertEqual(self.run_on("`src/calc.py`, line 6 (`raise SystemExit`)\n")[0], 0)
        code, out = self.run_on("`src/calc.py`, line 7 (`raise SystemExit`)\n")
        self.assertEqual(code, 1)
        self.assertIn("file has 6 lines", out)

    def test_range_with_en_dash_and_singular_line(self):
        self.assertEqual(self.run_on("`src/calc.py`, lines 2\u20133 (`total = a + b return total`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, line 2-3 (`total = a + b return total`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, lines 1\u20132 (`total = a + b return total`)\n")[0], 1)

    def test_comment_inside_cited_range_is_ignored(self):
        self.assertEqual(self.run_on("`src/calc.py`, lines 4-5 (`if ACTIVE: run(cmd)`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, lines 4-5 (`if ACTIVE: stop(cmd)`)\n")[0], 1)

    def test_elided_closing_quote(self):
        self.assertEqual(self.run_on("`src/calc.py`, line 6 (`raise SystemExit(\"error: %s is ...\")`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, line 6 (`raise ValueError(\"error: %s is ...\")`)\n")[0], 1)

    def test_range_and_whitespace(self):
        code, _ = self.run_on("See `src/calc.py`, lines 1-3 (`return  total`).\n")
        self.assertEqual(code, 0)

    def test_ellipsis_matches_in_order_only(self):
        self.assertEqual(self.run_on("`src/calc.py`, lines 1-3 (`def add(...) ... return total`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, lines 1-3 (`return total ... def add(`)\n")[0], 1)

    def test_ellipsis_parts_do_not_overlap(self):
        # line 2 has "total" once, so "total ... total" must not reuse it
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`total ... total`)\n")[0], 1)
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`total ... b`)\n")[0], 0)

    def test_non_ascii_path_on_ascii_stdout(self):
        # The cited file is not created: with LC_ALL=C on Linux a non-ASCII file name cannot be
        # written from this process. The path in the report comes from the Markdown either way.
        md = self.root / "doc.md"
        md.write_text("`src/jos\u00e9.py`, line 1 (`y = 2`)\n", encoding="utf-8")
        env = dict(os.environ, PYTHONIOENCODING="ascii", LC_ALL="C", LANG="C", PYTHONUTF8="0")
        r = subprocess.run([sys.executable, "-X", "utf8=0", str(HERE / "bin" / "cite-lines"),
                            "--root", str(self.root), str(md)], capture_output=True, env=env)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertNotIn(b"Traceback", r.stderr)
        self.assertIn(b"jos\\xe9.py", r.stdout)
        self.assertIn(b"citations=1 ok=0 wrong=1", r.stdout)

    def test_spacing_forms_from_readme(self):
        # a skipped citation also exits 0, so the summary must show it was checked
        for md in ("`src/calc.py`, line 2(`total = a + b`)\n",
                   "`src/calc.py`, lines 2 - 3 (`return total`)\n",
                   "`src/calc.py`, lines 2 \u2013 3 (`return total`)\n"):
            self.assertEqual(self.run_on(md), (0, "citations=1 ok=1 wrong=0 skipped=0\n"), md)
        # red twin: the same forms with code that is not there
        self.assertEqual(self.run_on("`src/calc.py`, lines 2 - 3 (`return nothing`)\n")[0], 1)

    def test_closed_output_pipe_exits_2_without_traceback(self):
        md = self.root / "doc.md"
        md.write_text("`src/calc.py`, line 1 (`nothing`)\n" * 50, encoding="utf-8")
        p = subprocess.Popen([sys.executable, str(HERE / "bin" / "cite-lines"), "--root", str(self.root), str(md)],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        p.stdout.close()
        err = p.stderr.read()
        p.stderr.close()
        self.assertEqual(p.wait(), 2, err)
        self.assertEqual(err, b"")

    def test_path_outside_root_fails(self):
        code, out = self.run_on("`../etc/passwd`, line 1 (`root`)\n")
        self.assertEqual(code, 1)
        self.assertIn("path leaves the root", out)

    def test_text_without_citations(self):
        code, out = self.run_on("Plain text with `code` and line 3 but no citation.\n")
        self.assertEqual(code, 0)
        self.assertIn("citations=0", out)

    def test_bad_root_is_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cl.main(["--root", str(self.root / "missing"), "x.md"]), 2)

    def test_line_zero_and_reversed_range_fail(self):
        code, out = self.run_on("`src/calc.py`, line 0 (`def add(`)\n")
        self.assertEqual(code, 1)
        self.assertIn("bad line range", out)
        code, out = self.run_on("`src/calc.py`, lines 3-1 (`def add(`)\n")
        self.assertEqual(code, 1)
        self.assertIn("bad line range", out)

    def test_missing_markdown_is_usage_error(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cl.main(["--root", str(self.root), str(self.root / "nope.md")]), 2)

    def test_symlink_out_of_root_fails(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        (Path(outside.name) / "secret.py").write_text("token = 1\n", encoding="utf-8")
        (self.root / "link").symlink_to(outside.name)
        code, out = self.run_on("`link/secret.py`, line 1 (`token = 1`)\n")
        self.assertEqual(code, 1)
        self.assertIn("path leaves the root", out)

    def test_symlink_inside_root_passes(self):
        # correct twin of test_symlink_out_of_root_fails
        (self.root / "link").symlink_to(self.root / "src")
        self.assertEqual(self.run_on("`link/calc.py`, line 2 (`total = a + b`)\n")[0], 0)

    def test_resolve_runtime_error_is_a_wrong_citation(self):
        # Python < 3.13 raises RuntimeError on a symlink loop; newer ones raise OSError.
        # Force it so the branch is tested on every version.
        real = Path.resolve
        def loop(p, *a, **k):
            if p.name == "calc.py":
                raise RuntimeError("Symlink loop from %r" % str(p))
            return real(p, *a, **k)
        with mock.patch.object(Path, "resolve", loop):
            code, out = self.run_on("`src/calc.py`, line 2 (`total = a + b`)\n")
        self.assertEqual(code, 1)
        self.assertIn("cannot read file", out)

    def test_unreadable_cited_file_is_a_wrong_citation(self):
        real = Path.read_text
        def deny(p, *a, **k):
            if p.name == "calc.py":
                raise PermissionError(13, "Permission denied")
            return real(p, *a, **k)
        with mock.patch.object(Path, "read_text", deny):
            code, out = self.run_on("`src/calc.py`, line 2 (`total = a + b`)\n")
        self.assertEqual(code, 1)
        self.assertIn("cannot read file", out)

    def test_null_byte_and_huge_line_number(self):
        self.assertEqual(self.run_on("`src/ca\x00lc.py`, line 2 (`total`)\n")[0], 1)
        code, out = self.run_on("`src/calc.py`, line " + "9" * 5000 + " (`total`)\n")
        self.assertEqual(code, 0)
        self.assertIn("citations=0", out)

    def test_comment_markers_that_are_code(self):
        cases = {
            "q = a // b": "`src/ops.py`, line 1 (`q = a // b`)",
            'print("a # b")': "`src/ops.py`, line 2 (`print(\"a # b\")`)",
            "x = 1  # note": "`src/ops.py`, line 3 (`x = 1  # note`)",
            "    # only a comment": "`src/ops.py`, line 4 (`# only a comment`)",
        }
        (self.root / "src" / "ops.py").write_text("\n".join(cases) + "\n", encoding="utf-8")
        for line, cite in cases.items():
            self.assertEqual(self.run_on(cite + "\n")[0], 0, line)
        # red twin: line 3 exists and has a comment, but its code is different, so the citation fails
        self.assertEqual(self.run_on("`src/ops.py`, line 3 (`x = 2`)\n")[0], 1)

    def test_closing_part_only_forgives_quotes_and_brackets(self):
        (self.root / "src" / "items.py").write_text("items = [1, 2, 3]\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/items.py`, line 1 (`items = [1, ...]`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/items.py`, line 1 (`items ... ;`)\n")[0], 1)
        # red twins: opening brackets and separators are never forgiven (line 2 of calc.py has none of them)
        for opener in "[({,":
            self.assertEqual(self.run_on("`src/calc.py`, line 2 (`total ... %s`)\n" % opener)[0], 1, opener)

    def test_symlink_loop_is_a_wrong_citation(self):
        (self.root / "src" / "a").symlink_to("b")
        (self.root / "src" / "b").symlink_to("a")
        code, out = self.run_on("`src/a`, line 1 (`x`)\n")
        self.assertEqual(code, 1)
        self.assertIn("citations=1 ok=0 wrong=1", out)

    def test_output_is_in_markdown_line_order(self):
        code, out = self.run_on("`src/calc.py`, line 1 (`return total`)\n"
                                "`src/calc.py`, line 2 (`total = a + b` on line 2).\n"
                                "`src/calc.py`, line 1 (`nothing`)\n")
        self.assertEqual(code, 1)
        rows = [l.split(":")[1] for l in out.splitlines() if l.startswith(str(self.root / "doc.md"))]
        self.assertEqual(rows, ["1", "2", "3"])

    def test_crlf_file(self):
        (self.root / "src" / "w.py").write_bytes(b"a = 1\r\nb = 2\r\n")
        self.assertEqual(self.run_on("`src/w.py`, line 2 (`b = 2`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/w.py`, line 1 (`b = 2`)\n")[0], 1)

    def test_utf8_source(self):
        (self.root / "src" / "u.py").write_bytes("name = \"Jos\u00e9\"\n".encode("utf-8"))
        self.assertEqual(self.run_on("`src/u.py`, line 1 (`name = \"Jos\u00e9\"`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/u.py`, line 1 (`name = \"Jose\"`)\n")[0], 1)

    def test_lines_are_counted_on_newline_only(self):
        (self.root / "src" / "ff.py").write_text("a = 1\n\fb = 2\nc = 3\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/ff.py`, line 3 (`c = 3`)\n")[0], 0)
        code, out = self.run_on("`src/ff.py`, line 4 (`c = 3`)\n")
        self.assertEqual(code, 1)
        self.assertIn("file has 3 lines", out)

    def test_range_message_says_lines(self):
        code, out = self.run_on("`src/calc.py`, lines 1-2 (`return total`)\n")
        self.assertEqual(code, 1)
        self.assertIn("src/calc.py, lines 1-2: code not on lines 1-2", out)

    def test_each_forgiven_closer_when_not_at_line_end(self):
        # the elided closers are not next to each other in the source, so each one must be forgiven by the rule
        (self.root / "src" / "cl.py").write_text("xs = [f(1, 2), 3]\ns = f('a', 1)\nd = {k: g(1), z: 2}\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/cl.py`, line 1 (`xs = [f(1, ...)]`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/cl.py`, line 2 (`s = f('a ...')`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/cl.py`, line 3 (`d = {k: g(1 ...)}`)\n")[0], 0)
        # red twin: a closer is forgiven only after `...`
        self.assertEqual(self.run_on("`src/cl.py`, line 1 (`xs = [f(1, 2)]`)\n")[0], 1)

    def test_comparison_is_case_sensitive(self):
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`TOTAL = a + b`)\n")[0], 1)
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`total = a + b`)\n")[0], 0)

    def test_closing_only_code_is_empty(self):
        code, out = self.run_on("`src/calc.py`, line 1 (`...)`)\n")
        self.assertEqual(code, 1)
        self.assertIn("quoted code is empty", out)

    def test_leading_closing_part_is_required(self):
        # line 1 is `def add(a, b):` and has a `)`; line 2 has none. Without the k > 0 rule both would be reported as empty.
        self.assertEqual(self.run_on("`src/calc.py`, line 1 (`)`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`)`)\n")[0], 1)

    def test_does_not_read_the_line_above(self):
        self.assertEqual(self.run_on("`src/calc.py`, line 2 (`def add(a, b):`)\n")[0], 1)
        self.assertEqual(self.run_on("`src/calc.py`, line 1 (`def add(a, b):`)\n")[0], 0)

    def test_comment_rule_decides_only_in_the_fallback(self):
        (self.root / "src" / "c.py").write_text("x = 1 #note\ny = 2\na = 1  # note\nb = 2\n", encoding="utf-8")
        # `#note` has no space after the marker: not a comment, so lines 1-2 do not read as `x = 1 y = 2`
        self.assertEqual(self.run_on("`src/c.py`, lines 1-2 (`x = 1 y = 2`)\n")[0], 1)
        # `# note` is a comment: lines 3-4 read as `a = 1 b = 2` only after it is removed
        self.assertEqual(self.run_on("`src/c.py`, lines 3-4 (`a = 1 b = 2`)\n")[0], 0)

    def test_slash_slash_comment(self):
        (self.root / "src" / "s.js").write_text("x = 1  // note\ny = 2\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/s.js`, lines 1-2 (`x = 1 y = 2`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/s.js`, lines 1-2 (`x = 1 z = 2`)\n")[0], 1)

    def test_marker_glued_to_code_is_not_a_comment(self):
        (self.root / "src" / "g.py").write_text("x = a# b\ny\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/g.py`, lines 1-2 (`x = a y`)\n")[0], 1)
        self.assertEqual(self.run_on("`src/g.py`, lines 1-2 (`x = a# b y`)\n")[0], 0)

    def test_full_line_comment_at_column_zero(self):
        (self.root / "src" / "z.py").write_text("a = 1\n# note\nb = 2\n", encoding="utf-8")
        self.assertEqual(self.run_on("`src/z.py`, lines 1-3 (`a = 1 b = 2`)\n")[0], 0)
        self.assertEqual(self.run_on("`src/z.py`, lines 1-3 (`a = 1 c = 2`)\n")[0], 1)

    def test_near_citations_are_counted_as_skipped(self):
        code, out = self.run_on("`src/calc.py`, line 2 (`total = a + b` on line 2).\n"
                                "`src/calc.py`, line 3 (`return total`).\n")
        self.assertEqual(code, 0)
        self.assertIn("doc.md:1: src/calc.py: skipped", out)
        self.assertIn("citations=1 ok=1 wrong=0 skipped=1", out)

    def test_the_report_follows_the_order_of_the_document(self):
        code, out = self.run_on("`src/calc.py`, line 2 (`total = a + b` on line 2).\n" + "\n" * 7 +
                                "`src/calc.py`, line 1 (`nope`).\n\n`src/calc.py`, line 1 (`nope`).\n`src/calc.py`, line 2 (`total = a + b` on line 2).\n")
        self.assertEqual(re.findall(r"doc\.md:(\d+):", out), ["1", "9", "11", "12"])

    def test_root_itself_is_not_a_file(self):
        code, out = self.run_on("`.`, line 1 (`x`)\n")
        self.assertEqual(code, 1)
        self.assertIn("file not found", out)

    def test_only_ellipsis_is_not_a_citation_of_anything(self):
        code, out = self.run_on("`src/calc.py`, line 1 (`...`)\n")
        self.assertEqual(code, 1)
        self.assertIn("quoted code is empty", out)


if __name__ == "__main__":
    unittest.main()
