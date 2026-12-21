<p align="center">
  <img src="assets/brand/docbokki-icon.png" width="200" alt="A bowl of tteokbokki with three documents marked accepted, pending and LGTM">
</p>

<h1 align="center">docbokki</h1>

<p align="center">Keep project decisions, designs and verification results in Git alongside your code.</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="docs/index.md">Example project</a> ·
  <a href=".agents/skills/docbokki/references/records.md">Record guide</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

## Quickstart

## Install the CLI

The following command installs 0.3.3 from PyPI once that version is published there. Use Git, uv and CPython 3.13.5 or later in the 3.13 series.

```sh
uv tool install --python 3.13 'docbokki==0.3.3'
docbokki --version
```

## Add the matching Agent Skill

The wheel installs the CLI. To give an agent the instructions and references, copy the complete `.agents/skills/docbokki/` directory from the [reviewed 0.3.3 source](https://github.com/XiaochangJackLiu/docbokki/tree/27f784009ebac6eed418eb91ae9dba4502dea990fb29821f7aa23c77e86b9ab7/.agents/skills/docbokki) into the target repository at the same path. Keep `docbokki` on the agent’s PATH and check that `docbokki --version` matches the version in `SKILL.md`.

## Initialize a project

From the target Git worktree root, run:

```sh
docbokki init --dry-run
docbokki init
docbokki new feature --title 'Offline install' --text 'Install using a local package cache.'
docbokki check
docbokki show F-00001
```

From the Git worktree root, `init` creates three files under `docs/`:

```text
docs/
├── docbokki.toml
├── index.md
└── .gitattributes
```

Open `docs/index.md` to browse Architecture, Features, Designs, Decisions and Terms by ID, title and state. Their directories appear on first registration. You can link to the index from a human-written README. Guides and other project files stay in place.

Use `init --dry-run` to preview the paths. Repeating `init` verifies the scaffold. An existing unmanaged index, conflicting attributes or a partial register produces an error before installation. Inspect the named paths and reconcile conflicts explicitly. Existing custom attributes can be retained by appending the generated scoped LF rules to them before initialization. Staged changes and both register markers are checked. The scoped attributes keep managed files on LF.

Existing version 1 and pre-scaffold `records/` registers keep their paths, IDs and approvals. Use `new` directly in a legacy register. New projects should run `init` first. If both roots contain register data, resolve the ambiguity before continuing. After a merge, regenerate a managed index from resolved records with `docbokki list --markdown`, review the output and save it at the existing index path. Run `docbokki check` and stage the result.

Use a full Git history. Docbokki writes formal files as UTF-8 with LF line endings. For a register created with an older CLI or directly with `new`, follow the [LF checkout instructions](.agents/skills/docbokki/references/records.md#lf-checkouts-and-existing-registers) before creating another worktree on a machine that converts line endings. A first installation may download Python and dependencies. The historical 0.3.2 wheel passed Linux and native Windows 11 verification. The 0.3.3rc1 candidate adds validation of archived schema-2 sources in a SHA-256 import.

The [relocation scope](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/README.md) and [evidence manifest](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/objects.json) are preserved in the reviewed import commit. From a full clone, use `git show 500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150:history/objects.json` to read the manifest offline. To inspect a record’s evidence, use `git show <commit>:<path>` with the pair in that record.

See the [format and workflow reference](.agents/skills/docbokki/references/records.md) for clickable links, short names, exact-byte approval and cross-clone collisions.

## Read this repository’s register

Start with the [document index](docs/index.md) or read the [runtime architecture](docs/architecture/A-00002-runtime.md). The [former register entry](records/README.md) leads to the index. Old commit-pinned record links retain their original paths. For an old branch-relative deep link, use the index or the [pre-move register](https://github.com/XiaochangJackLiu/docbokki/tree/50104c0ff657342d48cbfc836140619ffdd2954b6585c2cbd677b92cc996c581/records).

- [Read and verify Markdown records](docs/features/F-00002/F-00002-markdown-records.md) documents this migration.
- [Self-host the docbokki register](docs/features/F-00001/F-00001-self-host-the-docbokki-register.md) links the original feature to its decision and the definition of acceptance evidence.

```sh
docbokki list
docbokki show F-00002
docbokki show F-00002 --json
docbokki check
```

## Develop the CLI

The root `pyproject.toml` defines the Python package in `src/docbokki/`. Development uses CPython 3.13.18 and the root `uv.lock`. Run the following commands from the repository root:

```sh
scripts/install-hooks
uv run --locked docbokki check
uv run --locked ruff format --check src scripts tests
uv run --locked ruff check src scripts tests
uv build
uvx --from ./dist/docbokki-0.3.3-py3-none-any.whl docbokki --version
```

The installer enables tracked Git hooks for this clone. Before committing, the hook checks staged Python blobs with Ruff, checks the staged diff for whitespace errors and conflict markers, and runs the staged validator against the proposed register. It only reports errors. Use `ruff format PATH` to format a selected Python file, then review and stage the change. Run `sh tests/run.sh` for full integration, actual commit-hook and isolated wheel tests. To install a contributor checkout locally, run `uv tool install --python 3.13 .` from its root.

## License

docbokki is distributed under the [MIT License](LICENSE). Copyright (c) 2026 Xiaochang Jack Liu.
