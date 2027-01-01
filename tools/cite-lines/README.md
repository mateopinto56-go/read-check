# cite-lines

Check that code citations in Markdown point at lines that really contain that code.

Bug reports, reviews and design notes often say things like:

```
`src/app.py`, line 36 (`return data[-n:]`)
```

The file changes, the line moves, and the citation quietly goes stale. `cite-lines` reads Markdown files, finds every citation of that form (see Limits for what counts as the form) and checks three things:

1. the file exists under `--root` (and does not point outside it);
2. the line, or the range in `lines 30-42`, exists;
3. the quoted code appears on those lines.

One file, Python 3 standard library only, no dependencies.

## See it

![Terminal: a citation is correct, one line is added to the file, and the same citation is reported as wrong, exit 1](docs/demo.gif)

## Usage

```
bin/cite-lines --root path/to/repo notes/issue.md
```

Output, one line per wrong or skipped citation in the order they appear in the Markdown, and a summary:

```
notes/issue.md:5: src/app.py, line 36: code not on line 36
notes/issue.md:9: src/app.py: skipped, not in the form `path`, line N (`code`)
citations=3 ok=2 wrong=1 skipped=1
```

A skipped citation is text that starts like one (`` `path`, line N ``) but does not end in `` (`code`) ``, for example because there are more words after the closing backtick. It is listed but does not change the exit code.

Exit codes: `0` every citation is correct, `1` at least one is wrong (including a cited file that cannot be read: `cannot read file`), `2` usage error or a Markdown file that cannot be read. A Markdown file that cannot be read stops the run with `2` before the summary is printed.

## Matching rules

- Whitespace is ignored, so a citation may join two lines into one.
- A range may use a hyphen or an en dash (`lines 3-5`, `lines 3–5`), with or without spaces around it, and `line` and `lines` are both accepted. The space before `(` is optional.
- The cited lines are compared as they are first. Only if that fails are they compared again without comments: a `#` or `//` that starts the line or follows whitespace, is followed by whitespace, and everything after it (`x = 1 #note` is not treated as a comment). So `q = a // b` and `print("a # b")` can be cited as written, and so can a line together with its comment.
- `...` inside the quoted code matches anything; the pieces around it must appear in that order. A piece after `...` made only of closing quotes or brackets (`"`, `'`, `)`, `]`, `}`), as in `raise SystemExit("error: ...")`, is not required.
- Quoted code with no required part, such as `...` or `...)`, is reported as wrong (`quoted code is empty`).
- Text that starts like a citation (`` `path`, line N ``) but does not have the exact form `` `path`, line N (`code`) `` is not checked; it is listed as skipped (see above).

## Limits

- It checks that the citation points where it says, not that the claim around it is true.
- It reads the working tree, not a specific commit. Run it on the commit the text refers to.
- Paths with spaces are not recognised.
- Matching is by substring: `x = 1` passes on `max_x = 10`.
- With no citations it exits 0, and the summary ends with `none found` and how a citation looks. The form `` `src/app.py:36` `` is not read.
- Citations inside fenced code blocks are checked too. The example at the top of this README is one, so `cite-lines README.md` in this folder reports it.
- Line numbers longer than 9 digits are not read as citations; they are listed as skipped.
- Files are read as UTF-8; bytes that are not valid UTF-8 are replaced, not reported.
- File names follow the system locale. On Linux with `LC_ALL=C` (and Python's UTF-8 mode off), a cited file whose name is not ASCII is reported as `cannot read file` even if it exists.
- If the output is closed before it finishes writing (a very long report sent to `head -1`), it exits with 2: the report is incomplete.
- A citation must be on one Markdown line, use lowercase `line` or `lines`, and have the comma right after the closing backtick of the path. A citation split across two lines, written `Line 3`, with the path in bold (`` **`a.py`**, line 3 ``) or without the comma is neither checked nor listed as skipped.
- Lines are counted on `\n` only, as editors, git and `wc -l` do. A form feed or U+2028 inside a line does not start a new one.
- The second comparison does not know about strings: in `s = "a # b"` the `# b"` is removed like a comment, so a citation that skips it can pass.
- File names are looked up as the file system does: on a case-insensitive disk (macOS by default) `README.MD` finds `README.md`, on Linux it does not.

## Tests

```
bash tests/run.sh
```

Every test of the matching rules that expects a wrong citation has a correct twin, so a check that always passes or always fails is caught. Tests for paths outside the root, symlink loops and unreadable files only check the failure.

## License

MIT, see [LICENSE](../../LICENSE).
