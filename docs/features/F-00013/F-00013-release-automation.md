---
schema: 3
uid: F-00013
type: feature
slug: release-automation
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/docbokki/pull/8
evidence:
- stage: delivery
  commit: a4730bd2228ac2bb032daac3266d54fe06668bf2bc74cba200669c8a03c5b998
  path: .github/workflows/publish.yml
- stage: acceptance
  commit: a4730bd2228ac2bb032daac3266d54fe06668bf2bc74cba200669c8a03c5b998
  path: tests/release_flow.py
  command: uv run --locked python tests/release_flow.py -v
- stage: acceptance
  commit: a4730bd2228ac2bb032daac3266d54fe06668bf2bc74cba200669c8a03c5b998
  path: scripts/release_index.py
  command: sh tests/run.sh && uv run --locked python tests/native_ci.py linux
---

# Automate a reviewed package release

## Scope

For versions after 0.3.3, let a maintainer start one release from an exact green main commit. Keep the manual 0.3.3 release and its index provenance intact. Each future release needs its own dispatch and approvals.

The current native workflow tests main on Ubuntu, Windows and macOS. The current publisher takes an index and two expected digests per dispatch, checks main CI, builds and checks the distributions, then gates upload through the selected environment. Production also verifies the TestPyPI downloads. Today, tagging, draft creation, installed-package verification and public Release publication need separate operator steps. See the [first distribution Feature](../F-00011/F-00011-first-pypi-release.md "F-00011").

## Proposed sequence

1. Accept only an explicit dispatch on main with two inputs, the version and the full source commit. Compare the input to the dispatch SHA and live main. Check package and Skill versions, the matching changelog section, and success of each expected native job on a push to main at that SHA. Repeat the live source and protection checks immediately before each write, including after approval waits. A push, tag or merge alone cannot initiate a release.
2. From a clean checkout with the pinned toolchain, build one universal wheel and one sdist. Validate inventory, metadata and digests and exercise both installations. Store the exact files and a manifest in the same run's immutable artifact. Record repository, source SHA, version, run and artifact IDs, filenames, sizes and SHA-256 values. Present this identity to reviewers. Every subsequent job verifies the transferred files against it.
3. Use a dedicated repository-write job to create an annotated version tag on the source SHA and a draft Release from that version's changelog section. Read back the peeled SHA, draft flag and notes. A matching tag or draft can be reused after verification. An unexpected tag object, commit, release state or edited draft stops the run for review.
4. Wait for a human reviewer in the main-only TestPyPI environment. Upload only the two manifest files via Trusted Publishing. A separate read-only verifier checks the exact version JSON, re-downloads both files, compares bytes and digests, and installs the downloaded wheel with dependencies resolved from production PyPI. Exercise the CLI and the matching Skill in an empty Git repository.
5. Require a separate production environment review authorizing both production upload and subsequent public Release publication after the TestPyPI results are available. Show the tested source, digests, rehearsal results and draft URL. Verify the actual production reviewer and main-only deployment restrictions before queueing. Recheck the TestPyPI files, then upload the original artifact pair to production via its own OIDC publisher.
6. Download and verify both production files. From an isolated tool environment install the exact version by name from production PyPI and verify the installed distribution came from the expected wheel. Check the CLI version, initialization, registration, document display and validation. Once these results pass, a separate contents-write job automatically publishes only the verified draft under that same production approval. Check the resulting public tag, release and URLs.

## Permissions and recovery

Use read permissions for source, CI, builds and checks. Grant repository contents write only to the jobs managing Git tags and GitHub Releases. Grant OIDC issuance only to the separately environment-gated upload jobs. Pin actions, keep checkout credentials out of build steps and exclude long-lived index tokens. Capture the provenance associated with both index uploads and record the verified Git tag object, peeled commit and Release ID.

Serialize release operations across the repository with cancellation disabled. Reconcile remote state against the same manifest before every mutation and after uncertain API outcomes. Reuse a complete matching upload only after checking the exact file set, content and expected publishing provenance. A partial upload, missing artifact, mismatched digest, unrecognized existing version, conflicting tag, changed main or failed install stops advancement. Preserve evidence and leave the remaining gates closed. An operator chooses recovery or a new version. Never move a tag or replace an indexed file automatically.

## Acceptance for a future implementation

Demonstrate the sequence in fixtures before enabling production. Cover a green run, repeated requests, stale main during an approval wait, conflicting tag, mismatched or missing artifacts, partial uploads, denied approval and an installation failure after successful production upload. Verify no second upload, public Release or hidden permission escalation occurs in a failed run. Make the complete promotion scope visible to production reviewers before they approve.

## Verification notes

### Delivery 1

Single main-only dispatch with default preview. An explicit promotion passes one artifact ID and sealed manifest through draft creation, TestPyPI, production and automatic public Release publication after successful production install. The production environment review authorizes the complete promotion. The published 0.3.3 checksum commands reconcile existing releases read-only.

### Acceptance 2

15 offline protocol scenarios passed, including repeat reconciliation, stale main, skipped native job, weak or denied approvals, wrong tag, edited draft, altered manifest, missing or changed package, partial index, incorrect provenance and unsuccessful production installation. actionlint 1.7.12 validated both workflows. No F-00013 workflow was dispatched.

### Acceptance 3

Fresh Linux checkout, uv 0.13.13 and CPython 3.13.18: full regression and native installed-wheel smoke passed. Real read-only checks of both 0.3.3 indexes validated original provenance and fresh installations. A synthetic future version built a wheel and sdist locally; both reported its version, checked 15 records, and matched the sealed manifest. Current 0.3.3 package bytes matched production. Hosted production mutations and OIDC uploads were not exercised.
