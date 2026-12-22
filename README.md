English | [Español](README.es.md)

# read-check

Prove that a report was written after reading the *current* version of a file (rules, a spec, a checklist). The report cites a line such as `read 2026-02-01, sha 1a2b3c4d`; `read-check` compares that sha with the real file, and can tell a stale version from a wrong one using git history. File contents are never printed.

## About the 8-character sha

The short sha is a **freshness marker, not an integrity proof**. It tells you the author saw *this* version rather than an earlier one; 8 hex characters (32 bits) and SHA-1 are not meant to resist someone who deliberately forges a matching value. Use it to catch stale reads, not to authenticate people.

A report may also cite a longer prefix of the same SHA-1, up to the full 40 characters that `shasum FILE` prints; it is matched as a prefix, so a longer value is checked on every character it gives.

## Install

```sh
git clone <this repo> && cd read-check && chmod +x bin/read-check
```

Python 3.8+ and git (only for `--history`). No dependencies.

## Example

```sh
bin/read-check sha RULES.md                       # prints e.g. 1a2b3c4d
bin/read-check check report.md RULES.md --history # exit 0 current, 3 stale, 1 wrong/missing
```

`RULES.md` and `report.md` are your own files (they are not in this repository): replace them with the file that had to be read and the report to verify. The report must contain a line like `read 2026-02-01, sha 1a2b3c4d`, using the date you read the file and the value printed by `sha`.

## Tests

```sh
bash tests/run.sh
```

## License

MIT, see [LICENSE](LICENSE).

---

Want it set up for you? → [We install it for you](https://github.com/mateopinto56-go/agent-ops-toolkit/blob/main/docs/lo-instalamos.md?utm_source=github&utm_medium=readme&utm_campaign=read-check)
