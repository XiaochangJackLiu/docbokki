# docbokki

<img src="assets/brand/docbokki-icon.png" width="200" alt="Three pieces of tteokbokki labeled accepted, pending, and LGTM.">

A Python CLI and Agent Skill for keeping features, decisions and terminology in Git. Open a record to read the prose, follow a term to its definition, or inspect the commit and file behind an acceptance result. The name is a play on *tteokbokki*.

## Read this repository’s register

- [Read and verify Markdown records](records/features/F-00002/F-00002-markdown-records.md) documents this migration.
- [Self-host the docbokki register](records/features/F-00001/F-00001-self-host-the-docbokki-register.md) links the original feature to its decision and the definition of acceptance evidence.

```sh
docbokki list
docbokki show F-00002
docbokki show F-00002 --json
docbokki check
sh tests/run.sh
```

## Install the CLI and skill

With Git, uv and CPython 3.13.5 or later in the 3.13 series, install the command from the root of this checkout:

```sh
uv tool install --python 3.13 .
docbokki --version
```

If you already have the wheel, use `uv tool install --python 3.13 ./dist/docbokki-0.3.3rc1-py3-none-any.whl` with its actual path.

For agents, copy [the docbokki skill directory](.agents/skills/docbokki/) into the target’s skill-discovery location, keeping the basename `docbokki`. It contains the [instructions](.agents/skills/docbokki/SKILL.md) and workflow reference. Make the installed `docbokki` command available on the agent’s PATH. From the target Git worktree root, run:

```sh
docbokki init --dry-run
docbokki init
docbokki new feature --title 'Offline install' --text 'Install using a local package cache.'
docbokki check
docbokki show F-00001
```

From the root of a new Git worktree, `init` creates four files under `records/`. Its local `.gitattributes` keeps the formal records and scaffold files on LF when Git checks them out. The project config in `docbokki.toml` identifies the register format. Open `README.md` there and follow its link to the generated `index.md`. The first `new feature` creates its own directory and updates the index. Decision and Term directories appear on first use. Commit the scaffold and record changes together when ready.

`init --dry-run` lists the same files without writing. Repeating `init` verifies the scaffold and leaves it untouched. Existing project files outside `records/` are compatible. A partial scaffold or a pre-existing register without the config produces a conflict. Earlier registers, including this repository’s, can continue using their existing commands. Hooks are a separate opt-in for contributors.

The CLI maintains the index when documents are created, retitled or renumbered. If a merge changes the document list, regenerate the index from the resolved records with `docbokki list --markdown > records/index.md`, then run `docbokki check` and stage the result.

Use a full Git history. Docbokki writes formal files as UTF-8 with LF line endings. For a register created with an older CLI or directly with `new`, follow the [LF checkout instructions](.agents/skills/docbokki/references/records.md#lf-checkouts-and-existing-registers) before creating another worktree on a machine that converts line endings. A first installation may download Python and dependencies. The historical 0.3.2 wheel passed Linux and native Windows 11 verification. The 0.3.3rc1 candidate adds validation of archived schema-2 sources in a SHA-256 import.

The [relocation scope](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/README.md) and [evidence manifest](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/objects.json) are preserved in the reviewed import commit. From a full clone, use `git show 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150:history/objects.json` to read the manifest offline. To inspect a record’s evidence, use `git show <commit>:<path>` with the pair in that record.

See the [format and workflow reference](.agents/skills/docbokki/references/records.md) for clickable links, short names, exact-byte approval and cross-clone collisions.

## Develop and install the CLI

The root `pyproject.toml` defines the Python package in `src/docbokki/`. Development uses CPython 3.13.18 and the root `uv.lock`. Run the following commands from the repository root:

```sh
scripts/install-hooks
uv run --locked docbokki check
uv run --locked ruff format --check src scripts tests
uv run --locked ruff check src scripts tests
uv build
uvx --from ./dist/docbokki-0.3.3rc1-py3-none-any.whl docbokki --version
```

The installer enables tracked Git hooks for this clone. Before committing, the hook checks staged Python blobs with Ruff, checks the staged diff for whitespace errors and conflict markers, and runs the staged validator against the proposed register. It only reports errors. Use `ruff format PATH` to format a selected Python file, then review and stage the change. Run `sh tests/run.sh` for full integration, actual commit-hook and isolated wheel tests. A local wheel can be installed before any package index release.

## License

docbokki is distributed under the [MIT License](LICENSE). Copyright (c) 2026 Xiaochang Jack Liu.
