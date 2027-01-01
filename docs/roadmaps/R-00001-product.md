---
schema: 3
uid: R-00001
type: roadmap
slug: product
state: active
approval:
  commit: 9ad428ec6c8f4fad6a888011769d98fe6444d697ba1d36425d326c10681f52e9
  blob: 49fb2cc76f5919f755268271d360ef5ff405e733a2fce1bb198531d8f1f38ae2
---

# Product

A contributor or agent should be able to open a checkout, pick up the next piece of work and show how to verify it. The [product vision](../vision.md) describes this handoff. We can now plan a release and resume unfinished work. The next challenge is finding the instructions and decisions behind that work.

## Now

- [Find and trace a procedure](../milestones/M-00005-0-6-discovery.md "M-00005"). Search for TestPyPI, find the release runbook and follow links in both directions between the procedure and the Features it explains. Let maintainers review a Guide independently when needed.

## Next

- Give an agent the relevant decisions, instructions and evidence before it changes code. Let the reader inspect the source of each claim.

## Later

- Show reviewers which records cite a changed file so they can decide what needs updating.
- Trace a Milestone through its Features to the evidence behind each acceptance.
- Verify that an upgrade preserves IDs, links, history and approval receipts before committing to a stable format.
