English | [Español](README.es.md)

# read-check

Check that a report cites the *current* version of a file, such as rules, a spec or a checklist.

The report must contain a line like `read 2026-02-01, sha 1a2b3c4d`. `read-check` compares that sha with the SHA-1 of the file: the value that `shasum FILE` prints, not a Git commit.

It does not prove that anyone read the file, and it does not compare the date with anything. File contents are never printed.

## Try it

Paste this. It makes two small files in the folder it clones, checks them, changes the rules and checks again:

```sh
git clone https://github.com/mateopinto56-go/read-check.git && cd read-check
echo "Wash your hands." > RULES.md
echo "read $(date +%F), sha $(bin/read-check sha RULES.md)" > report.md
bin/read-check check report.md RULES.md
echo "Dry them too." >> RULES.md
bin/read-check check report.md RULES.md
```

```text
OK: report cites current sha b68a6a65
WRONG: report cites b68a6a65, current is 266fbc7e
```

The first check exits with 0 and the second with 1. You need Python 3.8+ and git; there is nothing else to install.

![Terminal: read-check accepts a report, RULES.md changes, and the same check says WRONG](docs/demo.gif)

## Use it with your files

1. Whoever reads the file runs `bin/read-check sha RULES.md`, which prints its sha, such as `1a2b3c4d`.
2. They write in the report the date and that sha: `read 2026-02-01, sha 1a2b3c4d`.
3. You check it: `bin/read-check check report.md RULES.md`, the report first.

`check` exits with `0` if the reading is current, `3` if it is stale (only with `--history`), `1` if it is wrong or missing and `2` if a file cannot be read or the command is mistyped.

The line can carry Markdown, such as ``**read** 2026-02-01, sha `1a2b3c4d` ``, and commas, colons or an opening parenthesis between its parts. If a report has no such line but one comes close, for example with a sha of 7 characters, `check` says which line it is.

With [uv](https://docs.astral.sh/uv/) there is nothing to clone:

```sh
uv run -q --script https://raw.githubusercontent.com/mateopinto56-go/read-check/v0.4.0/bin/read-check check report.md RULES.md
```

## Older versions with `--history`

- With `--history`, it can also recognise an older committed version of the same path, and it names a commit that has it: `git diff THAT_COMMIT -- RULES.md` then shows what the report missed.
- It does not follow renames or look at unmerged branches, and it needs the full git history: in a shallow clone (the default in GitHub Actions; use `fetch-depth: 0`) an older version may be reported as wrong.

## About the 8-character sha

The short sha is a **freshness marker, not an integrity proof**. It tells you the report cites *this* version rather than an earlier one. It does not show that anyone read the file: the sha can be computed without opening it, and a `WRONG` or `STALE` result prints the current one. 8 hex characters (32 bits) and SHA-1 are not meant to resist someone who deliberately forges a matching value. Use it to catch stale reads, not to authenticate people.

A report may also cite a longer prefix of the same SHA-1, up to the full 40 characters that `shasum FILE` prints; it is matched as a prefix, so a longer value is checked on every character it gives.

## Also in this repository

- [`cite-lines`](tools/cite-lines/README.md): check that a citation such as `` `app.py`, line 36 (`code`) `` points at a line that has that code.

## Tests

```sh
bash tests/run.sh
```

## License

MIT, see [LICENSE](LICENSE).

---

Want it set up for you? → [We install it for you](https://github.com/mateopinto56-go/agent-ops-toolkit/blob/main/docs/lo-instalamos.md?utm_source=github&utm_medium=readme&utm_campaign=read-check)
