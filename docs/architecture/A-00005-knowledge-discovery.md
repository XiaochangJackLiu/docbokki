---
schema: 3
uid: A-00005
type: architecture
slug: knowledge-discovery
state: active
approval:
  commit: 612947b4cbe031be1b1ec089cc7386639bf0129dfbeb03c4897655ce3b4285c9
  blob: 1f9ed32a0551733c33cd9eb422186b6573c98db4cb093829505913d1ff05b8ca
---

# Discover procedures from a Git checkout

A contributor starting with a word should be able to reach a procedure and see what it documents. A reviewer starting with a Feature should be able to find the same procedure. A command can report which file supplied the answer without asking authors to maintain a second index.

## Ownership

| Source | What it can establish | What a query may infer |
| --- | --- | --- |
| A formal record validated against the [bundled ontology](A-00004-document-ontology.md "A-00004") | Identity, state and typed links from the selected register | Incoming links and the inverse of each explicit relationship |
| An ordinary tracked Markdown page under the register | Its own words and links to local files | A reference from that page to a resolved target |
| A Guide in an opted-in project | Reviewed instructions and its own list of documented Features | Which Guides document a Feature and the state of each Guide |
| A search result | Where text occurred in the current snapshot | No claim about review, dependency or authority |

The [record and view decision](../decisions/D-00002-records-and-views.md "D-00002") explains why a procedure can have a lifecycle. Search hits and backlinks live only for the duration of a query. Readers can reproduce them from the checkout without a server, a generated database or a sync step.

## Read path

1. Use the existing register selector and validation path. Capture the revision and load the eligible Markdown bytes once. A broken formal record must be visible to the caller.
2. Keep the validated graph authoritative for registered relationships. Attach source locations to its edges for display. Parse ordinary pages separately for navigable citations and keep those observations outside the validation graph.
3. Resolve incoming links against the same path table that supplies search hits. Use repository-relative paths, record IDs when present and one-based line numbers. Never substitute today's file for a historical evidence object.
4. Build one ordered result for terminal and JSON renderers. Both expose the same revision, change indicator, source locations and warnings. No reader may update the index, allocate IDs or write reciprocal links.

## Release example

The ordinary file `docs/features/F-00013/release-runbook.md` already names the [release automation Feature](../features/F-00013/F-00013-release-automation.md "F-00013") and [version handoff Feature](../features/F-00014/F-00014-version-bump-cd.md "F-00014"). Its directory name grants no formal identity. It is discoverable before any Guide exists. If a team later maintains a Guide, only its authored membership grants the stronger “documents” relationship.

## Boundaries

Keep query logic separate from the register writer and staged checker. A broken link in a supporting page cannot change whether a Feature is valid. A search result cannot make a Guide active, and retiring a Guide cannot change Feature acceptance. Broader context generation, historical impact analysis and remote search remain separate work.
