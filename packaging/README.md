# docbokki

Docbokki is a Python CLI for maintaining linked project records in Git. Register Features, Architecture, Designs, Decisions and Terms as readable Markdown files. The CLI assigns stable IDs, generates the index and checks that links, delivery evidence and review receipts resolve against the repository history.

## Install and try it

With Git, uv and CPython 3.13.5 or later in the 3.13 series, install the CLI from PyPI:

```sh
uv tool install --python 3.13 'docbokki==0.3.3'
docbokki --version
```

From the root of a Git repository with full history:

```sh
docbokki init --dry-run
docbokki init
docbokki new feature --title "Offline install" --text "Install from a local cache."
docbokki list
docbokki check
```

Open the generated `docs/index.md` to browse the records. Use `docbokki show ID` with the ID printed by registration. Add `--json` for its machine-readable projection.

## Use the matching Agent Skill

Install the CLI on PATH, then copy the complete `.agents/skills/docbokki/` directory from the release source checkout into your project's skill-discovery directory. Keep the directory name `docbokki` and compare the version in its `SKILL.md` with `docbokki --version`. The Skill provides instructions and references and delegates record changes to this console command. The release's PyPI provenance identifies the Git revision used to build the CLI.

[Source and installation guide](https://github.com/XiaochangJackLiu/docbokki) · [Issue tracker](https://github.com/XiaochangJackLiu/docbokki/issues)
