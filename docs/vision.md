# Product vision

A new contributor or coding agent should be able to open a checkout and answer three questions. What outcome are we working toward? What can I do next? How will someone verify the result?

Docbokki keeps those answers in the same Git history as the code. A maintainer can review a change in Markdown. An agent can read the same records through the CLI, follow their links and cite the evidence behind a claim. Neither reader should need the previous conversation to continue the work.

Start with the [document ontology](architecture/A-00004-document-ontology.md "A-00004") to see which documents exist today, which are planned and how their links affect the work. The [proposed architecture](architecture/A-00003-knowledge-and-execution.md "A-00003") explains where each fact lives. The [design decision](decisions/D-00002-records-and-views.md "D-00002") explains which concepts need IDs.

## What a handoff should look like

Imagine a team adding CSV export to a reporting tool.

1. A maintainer sets a goal of making reports useful outside the app. The first milestone covers exports that customers can import into their accounting system.
2. A contributor defines the feature. Exported rows must respect the active filters and include column headings. A decision explains why the importer requires CSV. A design describes how to stream rows.
3. An agent picks up the task of testing filtered exports. It follows the feature links, adds a regression test and records the commit, file, command and result.
4. A second contributor sees that the filter test passed but column headings still need verification. They can pick up that work without asking the agent to reconstruct its session.
5. A reviewer inspects the evidence and decides whether to accept the feature. The milestone view reflects that decision.

The [README walkthrough](../README.md#quickstart) covers the Feature and Design. The [0.4 planning milestone](milestones/M-00001-0-4-release-planning.md "M-00001") introduced Roadmaps and Milestone progress. The [0.5.0 handoff](milestones/M-00003-0-5-execution.md "M-00003") added shared Tasks and an optional Plan for ordering them.

The proposed [0.6.0 discovery milestone](milestones/M-00005-0-6-discovery.md "M-00005") starts with a reader who knows a word but has no link. Searching for TestPyPI should lead to the [release runbook](features/F-00013/release-runbook.md). A reader should also be able to start from the release Feature and find the procedure that explains it.

## What belongs in the repository

Keep the reasons for a change, its intended outcome, the next verifiable action and the evidence that survives a handoff. Use existing issue trackers for discussion, notifications, staffing and scheduling. A small change can go straight from a feature to evidence. Teams should be able to adopt planning and tasks independently.

The same work should be understandable from a local checkout without a hosted service. A branch tells you what its authors recorded. Teams that need exclusive task ownership across clones must coordinate through a shared system.

## Proposed sequence

The [Product roadmap](roadmaps/R-00001-product.md "R-00001") sets the current priorities. These version targets describe how we can test each capability in our own project.

| Target | Capability | Test in docbokki’s own repository |
| --- | --- | --- |
| 0.4 | Roadmaps and milestones | A maintainer can move an outcome from Next to Now and see which features still need acceptance. |
| 0.5 | Bundled ontology, Plans, Tasks and dependencies | The installed CLI uses the same rules to validate links and explain which action can start in a fresh clone. |
| 0.6 | Search, backlinks and guides | Starting with “TestPyPI”, a reader can find the release procedure and the features that depend on it. |
| 0.7 | Agent context | An agent can explain the scope of a change and cite the relevant decisions before editing code. |
| 0.8 | Change impact | A reviewer can see which records cite a changed file and decide which need revision. |
| 0.9 | Visualization | A reader can follow a milestone through its features to evidence and back to the source records. |
| 1.0 | Compatibility | A project can upgrade without losing IDs, links, history or review receipts. |

The [runtime design](design/DS-00004-ontology-runtime.md "DS-00004") explains how 0.5 uses the ontology. The [discovery proposal](architecture/A-00005-knowledge-discovery.md "A-00005") reuses those relationships. Existing procedures stay where their authors put them. A team can choose a Guide when a procedure needs its own review and retirement history.
