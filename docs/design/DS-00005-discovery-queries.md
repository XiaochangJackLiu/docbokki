---
schema: 3
uid: DS-00005
type: design
slug: discovery-queries
state: active
approval:
  commit: 612947b4cbe031be1b1ec089cc7386639bf0129dfbeb03c4897655ce3b4285c9
  blob: 6803a37830ff06cd773c07f7139d5a49e45de2f98623d22b40794c8f0e0ba839
---

# Search and backlinks in a single checkout

Start in a clean checkout of this project. A reader who only remembers the name of an index should be able to locate the upload procedure, identify the Features it covers and return to the original paragraph. These are proposed 0.6.0 commands.

```sh
docbokki search TestPyPI
docbokki search TestPyPI --json
docbokki backlinks F-00013
docbokki backlinks docs/features/F-00013/release-runbook.md --json
```

The [discovery architecture](../architecture/A-00005-knowledge-discovery.md "A-00005") separates validated relationships from citations on ordinary pages. Both commands work without enabling Guides.

## Select the inputs

Use the same root resolution, register version, validation and history checks as `show`. Support legacy registers and versions 2 through 4, plus the proposed Guide format. Fail on ambiguous roots or invalid formal records. Read the current worktree. Keep staged validation independent and defer historical queries.

- Include validated formal records, including valid new records visible to the CLI. For supporting pages, include only Git-tracked regular `.md` files below the selected root. Read current file bytes. Exclude the generated index, hidden paths, submodules, symlinks and private untracked notes. A tracked file with unstaged edits uses its working copy.
- Derive paths using repository-relative forward slashes. Reject escapes, including encoded traversals and symlink ancestors. Never fetch a URL. Report an unreadable, missing or non-UTF-8 supporting page as a warning and omit it. Do not let malformed supporting pages block formal validation.
- Capture HEAD and a change indicator covering the register and eligible pages. Recheck the snapshot before returning. If HEAD, file identity or input bytes changed during collection, abort with a retry diagnostic. Keep the scan in memory and avoid refreshing the Git index on disk.

## Search

Accept one nonblank literal argument. Normalize query and text to Unicode NFC and case-fold before comparison. Match within a line, including examples in Markdown code blocks. Exclude YAML front matter from body matches. Treat a formal ID as a separate exact-match field. Use the first H1 of an ordinary page as its title, falling back to the filename.

Return one hit per path. Prefer an exact ID, then a title containing the query, then a matching body line. For an ID hit cite the title line. Within a class choose the earliest matching line in that file. Sort hits by class, then the original repository-relative path in UTF-8 byte order. Preserve spelling and one-based physical source lines in the excerpt. No stemming, regex or fuzzy matches.

## Backlinks

Accept an existing enabled record ID or an exact path in the selected corpus. Normalize a formal path to its ID. Unknown targets are errors. A valid target with no incoming links is a successful empty result.

1. Use the validated graph for authored relationships. Retain the source line of each Markdown occurrence during parsing. Prefer the specific relation when a link also appears as a generic reference. For example, a link in Milestone Scope is a membership, while a mention in the goal is a citation. Resolve Plan Steps and Roadmap outcomes to their owning record and line. Omit synthetic inverses, settings, approvals and evidence coordinates.
2. For ordinary Markdown, resolve local Markdown links relative to their source using the existing Markdown parser's token stream. Match the decoded path in the corpus. Ignore fragments for file identity. Ignore external links, images, inline code, fenced examples and bare IDs. Report a mismatched typed title as a warning and omit that link. A plain citation in a supporting page never asserts a typed relationship.
3. Deduplicate by source path, target and relationship. Report the first source line and number of occurrences, sorted by source path, line and relation. Stop at direct incoming links. Cycles do not cause traversal. Do not infer links from a containing Feature directory.

For the release runbook, both `F-00013` and `F-00014` should list it as a citing page. Looking up the runbook itself should find the release planning notes that link to it. A result for `F-00013` must not include a page that only mentions the ID in an example.

## Response contract

Use the same ordered rows in both renderers. JSON returns `revision` (full HEAD or null), `dirty`, `warnings`, `results` and either `query` or `target`. Each row includes `path`, `line`, `title`, `id`, `type`, `state` and `excerpt`. Supporting pages use null for ID and state and `page` for type. Search adds `match` (id, title or body). Backlinks add `relation` and `occurrences`. Use a stable warning code and path. Keep diagnostics out of JSON stdout on errors. Escape terminal control characters before display.

Exit successfully for zero results with an empty array or an explicit human message. Return nonzero on invalid input or a broken register. Never present a partial formal graph as a valid answer.

## Verification

Use two independent clones and compare both output formats. Cover composed and decomposed Unicode, tied results, code samples, repeated links, misleading title IDs, circular citations, deleted pages, an untracked private note, an escaping symlink and a broken staged register repaired in the worktree. Compare file bytes and Git index entries before and after queries. Confirm a tracked page edit changes both the excerpt and dirty flag, and verify no command requires network access.

- [Find a procedure and trace it to its Features](../features/F-00019/F-00019-knowledge-discovery.md "F-00019")
