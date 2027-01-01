---
schema: 3
uid: M-00003
type: milestone
slug: 0-5-execution
state: completed
approval:
  commit: df7c0237327b026b605e0c8e79dd14611470c8197eee456e89e2a783b1ad4fb2
  blob: 0267abb444bae914dc358807bf0158b1d289792b15a48b7cd96a6a184ac82f9d
---

# 0.5.0 — Resume work from a clean checkout

A maintainer hands unfinished work to a contributor or coding agent. In a fresh clone, the next person can explain why a Task is blocked, find an available action, reproduce the previous check and finish the work with verifiable evidence. Changing the order in a Plan must leave the underlying dependencies and acceptance decisions intact.

The [document ontology](../architecture/A-00004-document-ontology.md "A-00004") will drive validation and handoff queries in the installed CLI. Verify that changing a rule in an isolated package fixture changes the result, and that existing projects retain their behavior and reviewed records. The [runtime design](../design/DS-00004-ontology-runtime.md "DS-00004") lists the compatibility checks.

This 0.5.0 scope develops the Next outcome in the [Product roadmap](../roadmaps/R-00001-product.md "R-00001"). Before confirming completion, compare the human and JSON views in two clean clones and inspect a failed handoff as well as a successful one. Release approval remains separate.

## Scope

- [Resume work from a Plan and its Tasks](../features/F-00017/F-00017-execution-handoff.md "F-00017")
