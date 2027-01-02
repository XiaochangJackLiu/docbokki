<p align="center">
  <img src="assets/brand/docbokki-icon.png" width="200" alt="A bowl of tteokbokki with three documents marked accepted, pending and LGTM">
</p>

<h1 align="center">docbokki</h1>

<p align="center">Keep project requirements, decisions and review evidence together in Git.</p>

<p align="center">
  <a href="#use-docbokki-in-your-project">For users</a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#work-with-a-coding-agent">Agent skill</a> ·
  <a href="docs/roadmaps/R-00001-product.md">Product roadmap</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

## Use docbokki in your project

Use docbokki to write down what a feature should do, why you chose an approach and how you verified it. Your team can read the linked Markdown files on GitHub or in any editor. The CLI assigns stable IDs, updates the index and checks the links.

**Try it without installing anything.** Can a team mark a milestone complete as soon as every feature is accepted? Follow the links in docbokki’s own release plan to find out.

1. Open the [0.4 Milestone](docs/milestones/M-00001-0-4-release-planning.md) and read the goal and the two Features under **Scope**.
2. Open the [Feature that defines completion](docs/features/F-00016/F-00016-milestones.md). Its acceptance criteria explain what counts as done. The verification notes describe what was tested.
3. Read [Human completion](docs/design/DS-00002-milestone-scope.md#human-completion) in the linked Design. Even when both Features are accepted, a maintainer still needs to confirm that the goal was met.

For a project that already uses docbokki, start at its `docs/index.md` to browse by title and state. See [docbokki’s own index](docs/index.md) for an example.

**Starting a new project?** Start with one Feature. Five of the [ten document types](#ten-document-types) are available by default. [Planning](#plan-a-release) brings the total to seven, [execution](#hand-off-unfinished-work) to nine and [Guides](#give-a-procedure-its-own-review-history) to ten.

**Joining an existing project?** [Find a procedure](#find-a-procedure) or [trace a Feature](#trace-a-feature) to its Designs, Decisions and evidence. These queries work without a register upgrade.

## Quickstart

Imagine someone asks for a CSV export. Should the file include every row or only the rows that match the current filters? Record the answer and link it to the implementation plan.

Start in **your own Git repository** with full history. You’ll need [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). You can follow this walkthrough without a coding agent or a clone of docbokki.

<a name="install-the-cli"></a>

### 1. Install the CLI

```sh
uv tool install --python 3.13 'docbokki==0.7.0'
docbokki --version
```

Expect `docbokki 0.7.0`. The CLI requires CPython 3.13.5 or later in the 3.13 series. If your shell can’t find `docbokki`, run `uv tool update-shell` and open a new terminal.

### 2. Initialize your project

Run these commands from your repository root. The first previews the files and the second creates them.

```sh
docbokki init --dry-run
docbokki init
```

Open `docs/index.md` in your editor. Docbokki will add links here as you create documents. Commit the index together with `docs/docbokki.toml` and `docs/.gitattributes` so your teammates share the same setup.

### 3. Record what the user needs

```sh
docbokki new feature --title "Export reports as CSV" --text "Export only rows matching the current filters. Include column headings."
```

In a new project the command prints `F-00001`. If you get a different ID, use it in the next step.

### 4. Explain how it will work

```sh
docbokki new design --feature F-00001 --title "Stream CSV rows" --text "Apply the report filters before writing the header and streaming one matching row at a time."
docbokki check
```

Expect `OK: 2 records` in a new project. Open `docs/index.md`, choose **Export reports as CSV**, then follow the link to **Stream CSV rows**. The Design links back to the Feature.

### 5. Hand off the change

Use `git status` to find the two new files and the updated index. Stage those three files, then check what your teammates will receive.

```sh
git diff --staged
docbokki check --staged
```

Commit the files together and share the Feature link in your pull request. A reviewer can now check that the CSV contains the headings and excludes rows hidden by the filters.

## Work with a coding agent

The optional docbokki skill teaches a coding agent to follow links and check its work. Install the CLI first. For Codex, use [GitHub CLI](https://cli.github.com/manual/gh_skill_install) from your project root to install the matching version.

```sh
gh skill install XiaochangJackLiu/docbokki docbokki@v0.7.0 --allow-hidden-dirs --agent codex
```

<details>
<summary>Choose another agent interactively</summary>

```sh
gh skill install XiaochangJackLiu/docbokki docbokki@v0.7.0 --allow-hidden-dirs
```

Choose your agent and select **Project**. The flag lets GitHub CLI find the skill in [`.agents/skills/docbokki/`](.agents/skills/docbokki/).

</details>

Check that the version in the installed `SKILL.md` matches `docbokki --version` and that your agent can run `docbokki`.

After the quickstart, try this prompt.

> Read the CSV export Feature and its linked Design. Which rows should appear in the file? Suggest two tests for the acceptance criteria, cite the documents you used, and run `docbokki check`.

## Explore an existing project

| Task | Command |
| --- | --- |
| Browse records by ID, state and title | `docbokki list` |
| Read a record as Markdown | `docbokki show F-00001` |
| Read the same record as JSON | `docbokki show F-00001 --json` |
| Find a phrase in the register | `docbokki search "CSV"` |
| See which documents link to a Feature | `docbokki backlinks F-00001` |
| Trace a Feature to its sources and evidence | `docbokki context F-00001 --json` |
| Validate the files staged for commit | `docbokki check --staged` |
| See the options for a command | `docbokki new --help` |

<a id="seven-document-types"></a>

<a id="nine-document-types"></a>

### Ten document types

Choose the document that answers the question your team needs to settle.

| Type | Question it answers | Example from a CSV export |
| --- | --- | --- |
| Architecture (`A`) | How do the parts of the system fit together? | The reporting service reads data and sends it to an export worker. |
| Feature (`F`) | What should users be able to do? | Download a report as a CSV file with column headings. |
| Design (`DS`) | How will we implement a feature? | Write one row at a time to limit memory use. |
| Decision (`D`) | Why did we choose this approach? | We chose CSV over XLSX because the importer only accepts plain text. |
| Term (`T`) | What does a word mean in this project? | A “report row” represents one order that matches the active filters. |
| Roadmap (`R`, optional) | What comes first? | Ship CSV now and add scheduled reports later. |
| Milestone (`M`, optional) | Which features must we accept to meet the goal? | Accept CSV export and saved filters for the reporting release. |
| Plan (`P`, v4) | What order should we try? | Verify the export before recording a tutorial. |
| Task (`TK`, v4) | What action can I verify and hand off? | Check the first line against the expected headings. |
| Guide (`G`, v5) | How do we carry out and verify a procedure? | Follow the reviewed steps for checking an exported CSV file. |

See the [record guide](.agents/skills/docbokki/references/records.md) for link syntax, review and approval of a specific revision.

<details>
<summary>Existing registers, initialization conflicts and Git history</summary>

- Running `init` again verifies the scaffold. If a file conflicts, inspect the reported paths and any staged changes. Preserve existing attributes by appending the scoped LF rules before retrying.
- Older `records/` registers retain their paths, IDs and approvals. Use `new` directly. If both roots contain register data, resolve the ambiguity first. See the [LF checkout instructions](.agents/skills/docbokki/references/records.md#lf-checkouts-and-existing-registers) before adding a worktree on a system that converts line endings.
- After resolving a merge, use `docbokki list --markdown` to regenerate the index. Review the output, save it at the existing index path, run `docbokki check` and stage the result.
- To inspect evidence, run `git show <commit>:<path>` with the pair from the record. The [relocation notes](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/README.md), [evidence manifest](https://github.com/XiaochangJackLiu/docbokki/blob/500781f27728e01b48a14a87fc104c786177b238f5a073638005b21a2a5bc150/history/objects.json) and [pre-move register](https://github.com/XiaochangJackLiu/docbokki/tree/50104c0ff657342d48cbfc836140619ffdd2954b6585c2cbd677b92cc996c581/records) preserve this repository’s earlier history.

</details>

## Find a procedure

In the CSV project from the quickstart, try `docbokki search "CSV"` and `docbokki backlinks F-00001` to find the Design that describes the export.

Imagine you need to rehearse a release and all you remember is “TestPyPI”. From the root of a full clone of docbokki, run the following commands.

```sh
docbokki search TestPyPI
docbokki backlinks F-00013
docbokki backlinks docs/features/F-00013/release-runbook.md --json
```

1. Find **Release a reviewed version** in the search results. Open the [runbook](docs/features/F-00013/release-runbook.md) at the reported line. Its first paragraph links to [release automation](docs/features/F-00013/F-00013-release-automation.md).
2. The second command starts at that Feature. Look for the runbook marked `citation`. A citation tells you who referred to a Feature. It cannot add a prerequisite or change its acceptance.
3. The last command starts at the runbook path. Look for the 0.5.0 release note in `results`. Compare `revision`, `dirty` and `warnings` before sharing a result from your checkout.

Search accepts a literal phrase or ID and ignores case. It checks formal records and tracked Markdown pages inside the register, including local edits. Untracked notes, hidden paths, symlinks and the generated index are excluded. Both commands work without upgrading the register.

### Give a procedure its own review history

Keep ordinary instructions in place if you only need to find them. Choose a **Guide** when maintainers need to approve, revise or retire a procedure independently. For example, a team may revise how it checks exported CSV files while the export Feature stays accepted.

<details>
<summary>Try a Guide in a disposable project</summary>

With the CLI installed, open a POSIX shell and create a temporary Git project.

```sh
cd "$(mktemp -d)"
git init
docbokki init
docbokki new feature --title "Export reports as CSV" --text "Include column headings."
docbokki init --guides --dry-run
docbokki init --guides
```

Save the following as `verify.md` in the temporary project.

```md
For maintainers checking an export before a release.

## Prerequisites

A report containing at least one order.

## Procedure

Export the report as CSV and open the file in a text editor.

## Verification

The first line should be name,total. The next line should contain the first order.
```

```sh
docbokki new guide --title "Verify CSV exports" --body-file verify.md --feature F-00001
docbokki backlinks F-00001
docbokki show G-00001
docbokki check
```

The Guide appears as a draft with a `documents` link to the Feature. Commit the register and review the Guide before activating that exact revision. The [record reference](.agents/skills/docbokki/references/records.md#guides) explains the lifecycle.

</details>

**Before using Guides in a shared project**, upgrade every CLI, skill and CI job to 0.7.0 or later. Version 0.5.0 cannot read v5. In an existing v2, v3 or v4 `docs/` register, preview with `docbokki init --guides --dry-run`, resolve any conflicts, then run `docbokki init --guides` and commit the settings and attributes together. Existing procedures stay in place.

## Trace a Feature

Should a paused Task restart automatically? Try this in a full clone of docbokki with the installed CLI. The query works on existing registers without an upgrade.

```sh
docbokki context F-00017
docbokki context F-00017 --json
```

1. Start with the [handoff Feature](docs/features/F-00017/F-00017-execution-handoff.md). It was accepted. Its receipt identifies the reviewed commit and file.
2. Follow the source lines to the [draft Design](docs/design/DS-00003-plan-task-handoff.md#L58) and [proposed Decision](docs/decisions/D-00002-records-and-views.md#L53). Both describe **explicit resume**. Each keeps its own review state. Only active Guides that explicitly document the Feature appear as current instructions.
3. Check the acceptance evidence. It points to [the original handoff test](https://github.com/XiaochangJackLiu/docbokki/blob/ed18b7697fe5c00fce232660101db4ddfad6a8195b6c14147c019b62c110ae5a/tests/handoff.py) even if your copy has changed. The CLI displays the recorded command without running it.

In your own project, substitute your Feature ID. Both views show the same sources and explain each link. Check for local changes, warnings and omitted results before drawing conclusions. The query follows at most two links and limits each response to 64 KiB. Open the cited files for full passages and [see the limits](.agents/skills/docbokki/references/records.md#feature-context) for details.

## Plan a release

Use a Roadmap to order priorities and a Milestone to track the Features needed to meet one goal. You can use either one independently.

**Before enabling planning**, confirm every checkout and CI job uses docbokki 0.4.0 or later. Planning upgrades a version 2 `docs/` register to version 3. Version 0.3.3 cannot read that format. Legacy `records/` registers cannot upgrade directly.

From your project root, preview the changes, then apply them and commit the updated settings and attributes together.

```sh
docbokki init --planning --dry-run
docbokki init --planning
docbokki check
```

### Inspect docbokki’s 0.4 plan

Read the [Product roadmap](docs/roadmaps/R-00001-product.md) for priorities and the [0.4 Milestone](docs/milestones/M-00001-0-4-release-planning.md) for the Features in scope. Run these commands from a full clone of docbokki itself.

```sh
uv run --locked docbokki roadmap
uv run --locked docbokki milestone M-00001
uv run --locked docbokki show F-00016
uv run --locked docbokki check
```

The Milestone lists each Feature and its acceptance state. Use `show F-00016` to trace the Milestone implementation to its tests and approval receipt. For an agent, `uv run --locked docbokki milestone M-00001 --json` includes outstanding Feature IDs and whether the goal is ready for review. Completion requires a separate maintainer decision.

Browse the [document index](docs/index.md) for the [runtime architecture](docs/architecture/A-00002-runtime.md) and [first Feature](docs/features/F-00001/F-00001-self-host-the-docbokki-register.md).

<details>
<summary>Try Roadmaps and Milestones in a disposable project</summary>

### Create a Roadmap

With the CLI installed, use a POSIX shell to create a temporary Git repository for both examples.

```sh
cd "$(mktemp -d)"
git init
docbokki init
docbokki init --planning --dry-run
docbokki init --planning
docbokki new roadmap --title Product --text "Help teams plan a release."
docbokki roadmap R-00001
```

Open `docs/roadmaps/R-00001-product.md` and add a bullet under **Now**, such as `- Choose the reports to export.` Put lower priorities under **Next** and **Later**, or leave those sections empty. Then commit the draft and read it in full.

```sh
docbokki check
git add docs
git commit -m "Draft the product roadmap"
docbokki show R-00001
```

If you approve the committed text, activate it. The first active plan becomes the primary.

```sh
docbokki state R-00001 active --reviewed HEAD
docbokki roadmap
docbokki roadmap --json
git add docs
docbokki check --staged
git commit -m "Activate the product roadmap"
```

Read the [Roadmap guide](.agents/skills/docbokki/references/records.md#roadmaps) to switch plans or revise priorities. Ordinary `init` keeps the five-type register format.

### Track a Milestone

Continue in the same temporary repository. Give the Milestone a goal and link the Features it covers. Substitute the IDs printed by the CLI if yours differ.

```sh
docbokki new feature --title "Export reports" --text "Download a CSV with column headings."
docbokki new feature --title "Save filters" --text "Reuse the same filters on the next export."
docbokki new milestone --title Reporting --text "Export exactly the rows a user selected." --feature F-00001 --feature F-00002
docbokki state M-00001 active
docbokki milestone M-00001
docbokki milestone M-00001 --json
git add docs
docbokki check --staged
git commit -m "Define the reporting milestone"
```

The initial count is **0 of 2 accepted**. The count changes as each Feature passes review. At 2 of 2 the Milestone stays active and becomes **ready for review**. A maintainer checks that the result meets the goal before confirming completion against the reviewed commit.

The [Milestone guide](.agents/skills/docbokki/references/records.md#milestones) shows how to link a Milestone from a Roadmap and confirm completion. Completing a Milestone never publishes a package.

</details>

## Hand off unfinished work

Use a Task to leave a verifiable next step for another contributor or agent. Add a Plan when the order matters across Tasks.

**Upgrade every CLI and CI job to 0.5.0 or later before enabling execution.** Install the [CLI](#install-the-cli) and, if you use an agent, the [matching skill](#work-with-a-coding-agent). Older clients cannot validate register v4. Installing 0.7.0 keeps existing registers unchanged.

In the CSV project from the quickstart, preview the upgrade and then enable execution. Both v2 and v3 can upgrade directly. No Roadmap or Milestone is required.

```sh
docbokki init --execution --dry-run
docbokki init --execution
```

Save this text in `headings.md`. The opening paragraph describes one action. The Check tells the next person what to look for.

```md
Verify that the exported CSV has headings.

## Check

Open the exported file. The first line should be name,total.
```

Create a Task using the Feature ID from the quickstart. Use the Task ID printed by the CLI in place of `TK-00001`.

```sh
docbokki new task --title "Check headings" --feature F-00001 --body-file headings.md
docbokki next
docbokki state TK-00001 in-progress
docbokki state TK-00001 paused --reason "The first line contains data" --next "Inspect the header writer"
docbokki task TK-00001 --json
```

Commit the generated records, settings, attributes and index together. In another clone, `docbokki next` lists the paused Task separately. Resume it explicitly with `docbokki state TK-00001 in-progress`. Run the check yourself before recording [verification evidence](.agents/skills/docbokki/references/records.md#plans-and-tasks).

To make a tutorial depend on the headings check, save this second body as `tutorial.md`.

```md
Record the CSV export tutorial.

## Check

Play the recording. The first row should show the column headings.
```

Create the Task, declare its prerequisite, then add both Tasks to a Plan. Substitute the IDs printed by the CLI. The tutorial stays blocked until the headings check is done, wherever the tutorial appears in the Plan.

```sh
docbokki new task --title "Record tutorial" --feature F-00001 --body-file tutorial.md
docbokki depend TK-00002 TK-00001
docbokki new plan --title "CSV handoff" --text "Verify the export before recording the tutorial." --task TK-00001 --task TK-00002
docbokki plan P-00001
docbokki check
```

A draft shows a preview. Commit and review the Plan before activating it with `docbokki state P-00001 active --reviewed HEAD` if `HEAD` is the reviewed commit. Then compare `docbokki next --plan P-00001` with `docbokki next --feature F-00001`. The first follows the Plan’s order. The second uses Task ID order. Neither command claims work.

The [bundled ontology](docs/architecture/A-00004-document-ontology.md) tells the CLI which links count as prerequisites, which records need review and which state changes are allowed. It ships with the validator. Projects need no ontology file.

## Develop the CLI

To contribute to docbokki itself, see [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and review workflow.

<details>
<summary>Set up a development environment and run the tests</summary>

From the root of a full clone of this repository, use CPython 3.13.18 and the locked dependencies.

```sh
scripts/install-hooks
uv run --locked docbokki check
uv run --locked ruff format --check src scripts tests
uv run --locked ruff check src scripts tests
sh tests/run.sh
uv build
uvx --from ./dist/docbokki-0.7.0-py3-none-any.whl docbokki --version
```

The hooks check staged Python files, whitespace, conflict markers and the staged register. They report errors without editing files. To install your checkout locally, run `uv tool install --python 3.13 .`.

</details>

## License

[MIT License](LICENSE) © 2026 Xiaochang Jack Liu
