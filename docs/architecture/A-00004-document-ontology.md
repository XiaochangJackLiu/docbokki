---
schema: 3
uid: A-00004
type: architecture
slug: document-ontology
state: draft
approval: null
---

# Docbokki document ontology

**Which links can change what a contributor should do next?** A Task can require another Task. A Plan can put the same two Tasks in either order. A Design can explain why both are needed. Only the prerequisite can block work.

The 0.5.0 CLI uses the [ontology resource](../ontology/docbokki.yaml) to validate records and build the graph that answers this question. The [0.4.0 runtime](A-00002-runtime.md "A-00002") declared these rules in Python. The [runtime design](../design/DS-00004-ontology-runtime.md "DS-00004") explains how to migrate them and test compatibility.

## What the CLI enforces

The installed package supplies one versioned ontology. Each register selects its supported types and relationships. Register v4 enables Plans and Tasks. The 0.6 development CLI adds Guides in v5. A project cannot enable a candidate type by changing a file in its checkout.

| Declared in the ontology | Evaluated by Python |
| --- | --- |
| Prefix, directory, layout and initial state | Allocate an ID and construct the canonical path |
| Legal transitions, review source and states requiring a receipt | Verify the candidate bytes and Git ancestry before recording a transition |
| Binding, endpoints, cardinality, ownership and inverse name | Parse links from the selected tree, validate both directions and build reverse lookups |
| Ordering, uniqueness, cycle constraints and prerequisite satisfaction state | Traverse the graph and explain the next available action |

For example, `orders` binds to Plan Steps and preserves order. `depends_on` binds to Task Prerequisites, forbids cycles and requires `done`. A contributor can therefore reorder a Plan without changing which Tasks are blocked. An ordinary reference contributes neither rule.

## Read the graph

Solid arrows show relationships implemented in 0.4.0. Dotted arrows show 0.5.0 execution relationships. The heavy arrow shows the 0.6 Guide relationship. Follow each arrow from the record that stores the fact. Only the Design and Feature association requires both records to carry links.

```mermaid
flowchart LR
    R[Roadmap] -->|prioritizes| O[Outcome]
    O -->|optionally schedules| M[Milestone]
    M -->|includes| F[Feature]
    DS[Design] <-->|designs| F
    DS -->|references| A[Architecture]
    DS -->|references| D[Decision]
    F -->|references| T[Term]
    F -->|supplies| E[Feature evidence]
    E -->|cites| C[File at commit]
    F -->|tracks| PR[Pull request]
    P[Plan] -. orders .-> TK[Task]
    TK -. contributes to .-> F
    TK -. depends on .-> T2[Another Task]
    TK -. records .-> AT[Attempt]
    AT -. tests .-> C
    G[Guide] ==>|documents| F
```

The three reference arrows are examples. Architecture, Decision and Term can be cited throughout the graph. A reference can explain a constraint, give a reason or define a word. The validator checks the binding. A reader decides what the cited prose means.

## Identity and scope

Resolve a formal ID within its register and allocation history. A title can change. A prefix, number and immutable slug identify the record at its canonical path. Independently allocated IDs that collide across clones require reconciliation. Two unrelated repositories can both have a `F-00001`.

Read all records from the same commit, staged tree or worktree. Identify the revision and local changes when reporting a result. Follow evidence and receipts back to their own recorded revisions. A current file with the same path cannot stand in for the tested file.

| Status | Record types | What each owns |
| --- | --- | --- |
| Implemented, register v2 and later | Architecture (`A`), Decision (`D`), Term (`T`) | System boundaries, the rationale for a choice, a canonical definition |
| Implemented, register v2 and later | Feature (`F`), Design (`DS`) | Outcome and acceptance, solution for one or more Features |
| Implemented, register v3 and later | Roadmap (`R`), Milestone (`M`) | Outcome priorities, delivery scope and completion |
| Implemented for 0.5.0, register v4 | Plan (`P`), Task (`TK`) | Preferred order and rationale, verifiable action and handoff |
| 0.6 development CLI, register v5 | Guide (`G`) | A procedure that needs independent review and retirement |
| Candidate, no assigned version | Scenario, Verification, Review, Experiment | Independently maintained knowledge described below |

The register version determines which types can be used. A v4 project may have no Roadmaps, Milestones or Plans. Existing `records/` registers retain their history. No candidate reserves an ID, directory or lifecycle.

## Where to write a relationship

Read each row from left to right. The last column answers the reverse question without storing another list. Counts apply to distinct targets in one snapshot.

| Source and field | Targets per source | Reverse lookup and constraint |
| --- | --- | --- |
| Register primary setting | Zero or one Roadmap | Exactly one active primary while any Roadmap is active. No default Plan. |
| Roadmap priority sections | Zero or more ordered outcomes | Each item belongs to one section in one Roadmap. Text alone is valid. |
| Leading link of an outcome | Zero or one Milestone | Many Roadmaps can schedule one Milestone, once per Roadmap across all sections. |
| Milestone `Scope` | Zero or more distinct Features | A Feature may serve many Milestones. A mention in the goal adds no scope. |
| Standalone Design | One or more Features | A Feature can have zero or many Designs. Check reciprocal links at both ends. An inline design has no separate ID. |
| Feature metadata | Zero or more PR URLs and evidence entries | A PR may cover several Features. Each evidence entry belongs to one Feature. |
| Plan `Steps` | Zero or more distinct Tasks in order | A Task can appear in many Plans or none. Order is local to a Plan. |
| Task `Feature` | Exactly one Feature | A Feature may have any number of Tasks, including none. |
| Task `Prerequisites` | Zero or more distinct other Tasks | A prerequisite can block many Tasks across Features and Plans. |
| Guide `Documents` | Zero or more distinct Features | A Feature can have several Guides. Only active Guides are current instructions. |
| Task `evidence` | Zero or more attempts in recording order | Each attempt belongs to one Task and cites one file at a commit. |

A formal reference uses a readable Markdown label, the target path and the ID as link title. Term links point to `#definition`. Ordinary references may form cycles between records. A self-reference is invalid. Only the Task prerequisite graph must be acyclic. Traverse it across the full register before filtering by Plan or Feature.

An approval receipt is embedded in the reviewed record. It binds the prior committed version by commit and blob, including the authored links. It does not identify a reviewer or approve linked content. A changed Plan order needs a new review. A new observation on a linked Task leaves the order intact.

## What follows from the graph?

| Question | Derivation | Limit |
| --- | --- | --- |
| How much of this Milestone is accepted? | Count accepted IDs in Scope against all members. Across a Roadmap take the union before counting. | An active, nonempty, fully accepted scope is ready for explicit completion review. Empty scope cannot complete. |
| What can I start? | Select open Tasks whose direct prerequisites are all done. Choose by stable Task ID globally or within a Feature, or by Steps in an active Plan. | A canceled prerequisite still blocks. Paused and in-progress work stay visible separately. No recommendation claims a Task. |
| Which Features does this Plan touch? | Follow each Step to its owning Feature and deduplicate. Traverse prerequisites separately to explain outside blockers. | An outside prerequisite adds no Step. A Plan confers no Milestone membership. |
| What proves completion? | Inspect the latest applicable passing Task attempt, the Feature’s delivery and acceptance evidence, or the reviewed Milestone scope according to the question. | Finishing every Task cannot accept a Feature. Accepting every Feature cannot complete a Milestone. Publication has its own approvals. |

The generated index and current planning summaries are views. The next action is another such view. Future backlinks, search results, agent context, change impact reports and diagrams can follow the same rule. Regeneration must never alter authored links, state or evidence.

## Candidates and existing documents

The [discovery architecture](A-00005-knowledge-discovery.md "A-00005") distinguishes three claims. A search hit locates text. A backlink shows a citation or an incoming relationship. Only a Guide's authored list can assert that it documents a Feature. The [query design](../design/DS-00005-discovery-queries.md "DS-00005") works with existing registers. The [Guide design](../design/DS-00006-guide-lifecycle.md "DS-00006") defines the opt-in. A Guide can document a Feature without changing its reviewed bytes. The inverse `documented_by` comes from the validated graph.

Use the [record and view decision](../decisions/D-00002-records-and-views.md "D-00002") before promoting any of these concepts. The relationships below are hypotheses for testing against real projects. Today each document can stay at its existing path.

| Candidate | Proposed relationship | When independent identity would help |
| --- | --- | --- |
| Scenario | Specifies observable behavior for one or more Features | Several releases reuse the same preconditions, actions and expected result. |
| Verification | Checks one or more Scenarios or Features against one build or revision | Qualification must distinguish a passing installed baseline from an unverified candidate. Keep results separate from individual Task attempts. |
| Review | Assesses one or more record revisions and raises findings | A finding needs a disposition and may motivate follow-up Tasks. A report cannot substitute for an approval receipt. |
| Experiment | Informs Decisions or Designs | A hypothesis, method and result must remain discoverable even when the team rejects the approach. |

A product vision, policy, phase brief, API contract, schema, tutorial, diagram, script or test report can remain a supporting file. A local link checks that the file exists. It grants no managed state. Keep private worktree notes outside discovery. Leave issue assignment and release publication to their owners.

The following paths illustrate possible uses of the four candidates. Every arrow in this diagram is hypothetical.

```mermaid
flowchart LR
    V[Verification] -->|checks| S[Scenario]
    S -->|specifies| F[Feature]
    V -->|qualifies| B[Build]
    RV[Review] -->|assesses| DS[Design revision]
    RV -->|raises| FI[Finding]
    FI -->|motivates| TK[Task]
    E[Experiment] -->|informs| D[Decision]
    E -->|informs| DS
```

## Try to disprove the model

1. **Trace this repository.** The [0.5.0 Milestone](../milestones/M-00003-0-5-execution.md "M-00003") includes the [handoff Feature](../features/F-00017/F-00017-execution-handoff.md "F-00017"). Its [standalone Design](../design/DS-00003-plan-task-handoff.md "DS-00003") links back. The [Product roadmap](../roadmaps/R-00001-product.md "R-00001") now leads its first outcome with the [discovery Milestone](../milestones/M-00005-0-6-discovery.md "M-00005"). Only that scope contributes to the current plan count. The completed handoff remains available through its own Milestone.
2. **Move a step.** In the Design’s worked example, the heading check sits outside both Plans. Move the tutorial to the end of the export Plan. Its dependency survives the move. Cancel the heading check and the tutorial stays blocked. A report that recommends the tutorial has confused preference with eligibility.
3. **Change a build.** Keep the same Scenario and qualify a second build. A pass for the first build says nothing about the second. Reusing a Scenario should never copy a verdict.
