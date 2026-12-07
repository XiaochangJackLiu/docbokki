---
name: docbokki
description: Register and review Features, Decisions and Terms as Markdown documents in Git. Use when a change needs stable document links, traceable implementation evidence, or exact-version approval.
license: MIT
metadata:
  version: "0.3.3rc2"
compatibility: Requires Git with full history and docbokki 0.3.3rc2 on PATH. Use CPython 3.13.5 or later in the 3.13 series.
---

Use the installed `docbokki` console command from the target Git worktree. The commands below are subcommands of `docbokki`. Install the matching CLI by running `uv tool install --python 3.13 .` from the root of the docbokki source checkout, or install its wheel. Confirm the version with `docbokki --version`.

For a new project, run `docbokki init --dry-run` and then `docbokki init` from the Git worktree root. Open `docs/index.md` for the generated document index and commit the three scaffold files. Existing `records/` registers keep their original paths and receipts. For a CRLF error in an existing register, follow the [LF checkout procedure](references/records.md#lf-checkouts-and-existing-registers). If initialization reports a conflict, inspect the named files before changing anything.

1. Use `list` and `show ID` to read existing records. Use `new feature --title … --text …` to register intent and acceptance criteria. Use `--body-file FILE` for longer Markdown.
2. Register decisions and definitions with `new decision` and `new term`. Use `link SOURCE TARGET` for a clickable document link, or put the bound relative Markdown link directly in prose. Link the term itself when referring to its definition.
3. Use `edit` to revise open content and `state` for transitions. Commit implementation and tests before citing them with `evidence`. Run the verification command and record what happened.
4. Commit the candidate, review its full Markdown, then supply that commit with `state ID accepted --reviewed REV` (or `active` for a Term). Run `check`, review the resulting diff and commit the receipt.
5. Run `check-merge REV` before integrating an independent clone. Follow the owning-branch repair procedure for a draft collision. Run `check` after the merge.

Consult the [record reference](references/records.md) for the file format, link syntax, lifecycles and conflict handling. Use `COMMAND --help` for arguments and `show ID --json` for a machine projection.
