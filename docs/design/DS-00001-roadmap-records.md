---
schema: 3
uid: DS-00001
type: design
slug: roadmap-records
state: active
approval:
  commit: aa206b7212897913f0474fcf699b98b382dd3c06d8283921c5ac02e26228a857
  blob: 73037e33703a1a55d29efa4cffdddd99e01f0db173e2f3549bcae88252d1e046
---

# Roadmap records and primary selection

A maintainer opens the Product plan by default. An agent can select Integrations explicitly and see the same priorities as a reader of that file. The [planning architecture](../architecture/A-00003-knowledge-and-execution.md "A-00003") defines the relationships. The [record and view decision](../decisions/D-00002-records-and-views.md "D-00002") explains why the plan owns priorities while the CLI derives progress.

This is a design for review. All Roadmap commands and examples below describe proposed behavior. Version 0.3.3 cannot create these records.

## One plan in Git

Use the `R` namespace with five digits, an immutable slug and a path such as `docs/roadmaps/R-00001-product.md`. A draft file would look like this.

```markdown
---
schema: 3
uid: R-00001
type: roadmap
slug: product
state: draft
approval: null
---

# Product

Make the next release understandable from a fresh checkout.

## Now

- Plan a release in Git. Teams need a shared scope before assigning work.

## Next

- Resume an unfinished task without the previous chat.

## Later

- Visualize dependencies across releases.
```

Keep the existing record fields. The H1 supplies the editable title. A short introduction explains the plan. Require exactly three top-level H2 sections named Now, Next and Later, in that order. Each may be empty or contain a single flat bullet list. Each bullet contains one outcome and may explain its priority. Preserve source order within a section. Use the Markdown parser so a heading inside a code fence cannot split the plan.

The sections express priority, independent of implementation state and release dates. Store the outcome text once, in Markdown. Parse sections for display and JSON. Keep counts, percentages and reverse links out of the file.

## Create, review and read

In this example the project already has a `docs/` register. Save the body of the example above in `plan.md`, starting with the introduction and including the three sections. Omit the front matter and H1. Substitute the ID printed by `new` if it differs.

```sh
docbokki init --planning --dry-run
docbokki init --planning
docbokki new roadmap --title Product --body-file plan.md
docbokki check
git add docs/docbokki.toml docs/.gitattributes docs/index.md docs/roadmaps
git commit -m "Draft the product roadmap"
docbokki show R-00001
```

After a maintainer reviews the committed draft, activate that exact revision. Review and commit the resulting receipt, primary selection and index together.

```sh
docbokki state R-00001 active --reviewed HEAD
docbokki roadmap
docbokki roadmap --json
```

Use `docbokki new roadmap --title Integrations --text "Connect existing issue trackers."` for a second draft. The short form treats the text as the introduction and creates three empty sections. Use `docbokki edit R-00002 --body-file FILE` to replace the draft body, then commit and review it before activation. The following commands assume both plans are active.

```sh
docbokki roadmap R-00002
docbokki roadmap primary R-00002
docbokki state R-00002 retired --replace-primary R-00001
```

| Proposed interface | Contract |
| --- | --- |
| `roadmap [ID] [--json]` | Read the named Roadmap in any state or default to the primary. An explicit ID never changes the selection. |
| `roadmap primary ID` | Select an active Roadmap. Repeating the same selection is a successful no-op. Reject unknown, draft, retired and wrong-type IDs. |
| `show ID [--json]` | Keep the existing single-record interface, including raw Markdown and the existing JSON fields. |
| `list` and `list --markdown` | Include Roadmaps. The generated index links to each plan under Roadmaps and marks the primary. |

The default human view shows the selected ID, title, state, path and ordered outcomes. Without an active plan, return success, list any drafts and retired plans and explain how to create or activate a plan. An unknown ID or invalid register returns a nonzero status with a diagnostic. Never fall back to a different plan on an invalid selection.

The JSON view uses `primary_id`, `selected_id`, `plans`, `sections`, `revision` and `dirty`. Return all plan summaries in ID order with `id`, `title`, `state` and `path`. Use null for absent IDs and an empty sections array when nothing is selected. Set `revision` to the full HEAD commit ID or null before the first commit. Set `dirty` when the register differs from HEAD, including staged edits and new records. Represent each section as an ordered array of outcomes. For example, the first section above projects to this fragment.

```json
{
  "name": "Now",
  "outcomes": [
    {
      "text": "Plan a release in Git. Teams need a shared scope before assigning work.",
      "milestone_id": null
    }
  ]
}
```

## Lifecycle and primary selection

Use a single project-level pointer in `docs/docbokki.toml`. A selection change updates the configuration and generated index together. It leaves Roadmap files and approval receipts untouched.

```toml
register_version = 3
primary_roadmap = "R-00001"
```

| Transition | Preconditions and effects |
| --- | --- |
| Create → draft | Allocate a fresh ID with no approval. Only drafts accept content edits. |
| Draft → active | Require the same committed-candidate and ancestry checks as Architecture. Record the approved commit and blob. The first activation selects the primary. Further activations preserve it. |
| Active → draft | Reopen for editing. Clear the receipt and commit the reopening before editing. Review the revised draft again to activate it. |
| Active → retired | Preserve the receipt and history. A retired plan stays readable and cannot be edited or reactivated. |

When the primary leaves active state and another plan is active, require `--replace-primary ID` to name an active successor in the same operation. When the last active plan leaves active state, remove the pointer. Reject a replacement supplied in any other case. Resolve conflicting primary selections explicitly when merging branches.

For a priority change, reopen the plan on a topic branch, move the bullet in the draft body and reactivate after review. If the original primary was temporarily replaced, select it again explicitly when desired. Merge the completed revision so readers on main retain the previous plan throughout review. The Milestone and its Features remain unchanged.

## Milestone integration

The first increment accepts plain outcomes and existing bound links for context. Never create a placeholder Milestone or interpret a bare string as a link. Until Milestone support ships, reject attempted Milestone references with a clear unsupported-type diagnostic.

Once Milestones are supported, an outcome can begin with one bound Milestone link. For example, assuming the future Milestone path convention, the following bullet would place it under Now.

```markdown
- [Plan a release in Git](../milestones/M-00001-release-planning.md "M-00001"). Teams need a shared scope before assigning work.
```

Use the visible label and rationale for display and the bound ID for identity. Verify the target type, ID and relative path. Reject missing targets, multiple Milestone links in a bullet and duplicate membership across a plan’s sections. The same Milestone may appear once in each of several plans. Reordering a link never changes Milestone scope, Feature acceptance or completion. Progress belongs to a later read-only view. Only a maintainer can confirm completion.

## Compatibility and failure handling

The current [scaffold validator](../../src/docbokki/project.py) compares configuration bytes exactly. Introduce planning through an explicit `init --planning` opt-in for a version 2 `docs/` register. Its dry run lists the proposed file changes and warns that older clients cannot validate the new register. Keep ordinary `init` and existing five-type projects unchanged. Leave legacy `records/` registers readable and reject planning there with guidance before writing anything.

Use canonical register version 3 settings with the optional primary ID, distinct from the existing document schema number. Omit the key when no plan is active. Reject unknown or duplicate keys and any mismatch between the pointer and the active set. Preserve user attributes and add the scoped LF rule `roadmaps/R-*-*.md text eol=lf`. Repeating the opt-in verifies the existing settings without resetting the selection.

Extend ID allocation, path checks, history scans, collision repair and the generated index together. Validate all proposed changes before writing. Use the existing transaction journal for the record, settings and index. Recover interrupted writes before the next operation. Staged validation must read all three from the index even if the worktree contains a repair.

## Implementation acceptance tests

1. Compare a fresh clone with the author’s checkout. Markdown order, selected ID, relative paths and JSON outcomes must agree. Test an empty register, empty sections and malformed headings.
2. Activate two plans, select the second, then try to retire it without a replacement. Verify that the rejected operation leaves every file unchanged. Retry with a valid successor and retire the last active plan.
3. Reject an edited candidate after review, an invalid staged pointer hidden by an unstaged fix, a stale generated index and independent clones that allocate the same Roadmap ID.
4. Check the opt-in preview, repeat initialization and interrupted-write recovery. Verify that existing five-type records and their receipts retain identical bytes.
5. When Milestones ship, test one shared Milestone in two plans. Move it from Next to Now in one plan and verify the other plan, membership and completion remain unchanged.

## Related Feature

- [Plan work with multiple roadmaps and one primary](../features/F-00015/F-00015-roadmaps.md "F-00015")
