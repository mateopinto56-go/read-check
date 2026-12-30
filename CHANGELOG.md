# Changelog

What changed in each release, newest first. Versions follow [Semantic Versioning](https://semver.org).

## [v0.3.0](https://github.com/mateopinto56-go/read-check/releases/tag/v0.3.0) - 2026-12-30

- New: [`cite-lines`](tools/cite-lines/README.md) checks that a citation such as `` `app.py`, line 36 (`code`) `` points at a line that has that code.

## [v0.2.0](https://github.com/mateopinto56-go/read-check/releases/tag/v0.2.0) - 2026-12-23

Fixes wrong answers from `read-check check`, present in v0.1.0. If a script reads its exit code, update and check the script.

### What was wrong

- An option with a typing error, such as `--histroy`, was ignored, so the history check was off without a word.
- A line with an impossible date, such as `2026-99-99`, or with another word that ends in "read", such as "bread", counted as a citation.
- With `--history`, an older version could be reported as WRONG instead of STALE: if the file had been deleted and added again, if a merge had dropped that version, if Git changes the line endings on checkout, inside a Git hook of a linked worktree, if `GIT_DIR` or `GIT_WORK_TREE` pointed somewhere else, or on macOS when the name was typed in another case.
- With `--history`, nothing said that the history could not be searched, for example outside a repository, in a shallow clone, or in a partial clone that cannot reach its remote.
- A file that could not be read exited with 1, the same code as a wrong citation.

### What changes

- An unknown option, a wrong number of paths or a file that cannot be read exits with 2 and one line of explanation.
- After `check`, `--history` works in any position. After `--`, every argument is a path.
- If the cited version is not found and Git could not read all or part of the history, one line on stderr gives the reason. The exit code is still 1. There is no such line when only a configured filter fails, for example when Git LFS cannot download an older version.
- `--history` first uses `GIT_DIR` and `GIT_WORK_TREE` as they are set. If the cited version is not there, it also searches the repository that holds the file.
- `--history` compares each older version both as Git stores it and as Git would write it on checkout. For the second form it runs the filters that the repository has configured, such as Git LFS, and those may use the network. It also makes a search through a long history slower than in v0.1.0.
- The WRONG message names every version the report cites, not only the last one.
- `read-check --help` exits with 0. `check --help` is an unknown option and exits with 2. Without arguments, the exit code is still 2, but there is one line on stderr instead of the help.
- Some terminal codes right before "read", such as ESC[J, ESC[H, ESC[A, ESC[>4m or ESC c, hide the citation: check says MISSING and exits with 1. v0.1.0 accepted them. Colour codes are fine.

### What you need to do

- If a script treats 1 as "the report is wrong", handle 2 too: it means that the check could not run.
- If a script passes a third path to `check`, remove it: v0.1.0 ignored it, and now it exits with 2.
- If a file name starts with a dash, put `--` before the paths.
- If you changed only the case of a file name on disk and Git still has the old one, type the name as Git has it. With the new one, `--history` still answers WRONG for an older version, as v0.1.0 did.

A matching sha shows which version the report cites, not that somebody read the file.

Thanks to @Harshitranjan07 for the `--help` fix.

## [v0.1.0](https://github.com/mateopinto56-go/read-check/releases/tag/v0.1.0) - 2026-12-11

### What's Changed
- Enable Dependabot for GitHub Actions ([#1](https://github.com/mateopinto56-go/read-check/pull/1))
- Add CONTRIBUTING guide ([#4](https://github.com/mateopinto56-go/read-check/pull/4))
- feat(check): accept a longer sha, up to the 40 chars shasum prints ([#14](https://github.com/mateopinto56-go/read-check/pull/14))
- chore(deps): bump actions/setup-python from 5 to 7 by dependabot[bot] ([#3](https://github.com/mateopinto56-go/read-check/pull/3))
- chore(deps): bump actions/checkout from 4 to 7 by dependabot[bot] ([#2](https://github.com/mateopinto56-go/read-check/pull/2))
- docs: add FUNDING.yml and an install-for-you link ([#17](https://github.com/mateopinto56-go/read-check/pull/17))
