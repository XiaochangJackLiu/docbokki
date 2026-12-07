---
schema: 3
uid: D-00001
type: decision
slug: keep-formal-records-in-git
state: proposed
approval: null
migrated_from:
  commit: 910ee27fad5f0a1cc7f9ac8ceb8f260eaf70b932cba8dcfad7f950280ffd8677
  blob: 5a1869ae69b50b2f50e6c2bef253d3d7268139e04b2e6975240e92c48b73f10c
---

# Keep formal records in Git

Keep formal records alongside the code so reviewers can read their history in Git. Use YAML front matter for identity and workflow metadata, and Markdown for the content readers need. The registrar assigns a typed ID and an immutable slug; title edits preserve links. The CLI derives a JSON projection from the same file.
