#!/bin/sh
# All remotes, clones, and branches below are disposable and local.
set -eu
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cli=docbokki
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export GIT_AUTHOR_NAME=Test GIT_COMMITTER_NAME=Test
export GIT_AUTHOR_EMAIL=test@example.invalid GIT_COMMITTER_EMAIL=test@example.invalid
reject() {
    expected=$1
    shift
    if "$@" >"$tmp/output" 2>&1; then
        echo "unexpected success: $*" >&2
        exit 1
    fi
    grep -F -- "$expected" "$tmp/output" >/dev/null || { cat "$tmp/output" >&2; exit 1; }
}
commit() {
    git add records
    git commit -qm "$1"
}
register() {
    "$cli" new "$1" --title "$2" --text "$2"
}

git init -q -b main "$tmp/shared"
cd "$tmp/shared"
git commit -q --allow-empty -m base
git worktree add -q -b topic "$tmp/topic"
# Both branches start empty and both registrations are uncommitted throughout the race.
(for n in 1 2 3 4; do register term "main $n"; done) >"$tmp/main.ids" &
a=$!
(cd "$tmp/topic"; for n in 1 2 3 4; do register term "topic $n"; done) >"$tmp/topic.ids" &
b=$!
wait "$a"
wait "$b"
cat "$tmp/main.ids" "$tmp/topic.ids" | sort >"$tmp/actual"
seq -f 'T-%05g' 1 8 >"$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"
test "$(register feature first)" = F-00001
test "$(register decision first)" = D-00001
commit 'Shared main allocations'
(cd "$tmp/topic"; commit 'Shared topic allocations')
"$cli" check-merge topic
git merge -q --no-ff --no-edit topic
"$cli" check
git clone -q --no-local "$tmp/shared" "$tmp/fresh"
(cd "$tmp/fresh"; test ! -e .git/docbokki-counters.json
 test "$(register term next)" = T-00009
 test "$(register feature next)" = F-00002
 test "$(register decision next)" = D-00002)
echo 'PASS two concurrent worktrees issued T-00001..T-00008 and a fresh clone resumed each namespace'

git init -q -b main "$tmp/base"
cd "$tmp/base"
register feature 'Left consumer' >/dev/null
register feature 'Right consumer' >/dev/null
commit 'Common consumers'
for side in left right; do
    git clone -q --no-local "$tmp/base" "$tmp/$side"
    cd "$tmp/$side"
    test "$(register term 'Identical candidate')" = T-00001
    case $side in left) owner=F-00001 ;; right) owner=F-00002 ;; esac
    "$cli" link "$owner" T-00001 >/dev/null
    commit "Independent registration on $side"
done
cd "$tmp/right"
git fetch -q "$tmp/left" main:refs/heads/left
test "$(git rev-parse HEAD:records/terms/T-00001-identical-candidate.md)" = "$(git rev-parse left:records/terms/T-00001-identical-candidate.md)"
reject 'independent allocations: T-00001' "$cli" check-merge left

# Native Git accepts these identical blobs. Both pre-commit and committed merge checks must reject it.
git switch -qc bad-merge
git merge -q --no-ff --no-commit left
reject 'independent allocations: T-00001' "$cli" check
git commit -qm 'Deliberately invalid fixture merge'
reject 'independent allocations: T-00001' "$cli" check
git switch -q main
echo 'PASS independent equal-byte registrations detected before, during and after a Git merge'

# An approved side keeps its number. If both sides approved, neither can be repaired automatically.
cd "$tmp/left"
"$cli" state T-00001 active --reviewed HEAD >/dev/null
commit 'Approve left candidate'
git fetch -q "$tmp/right" main:refs/heads/right
reject 'only an initial-state draft' "$cli" renumber-draft T-00001 --against right
cd "$tmp/right"
git fetch -q "$tmp/left" main:refs/heads/left
git switch -qc both-approved
"$cli" state T-00001 active --reviewed HEAD >/dev/null
commit 'Approve right candidate'
reject 'independent allocations: T-00001' "$cli" check-merge left
reject 'only an initial-state draft' "$cli" renumber-draft T-00001 --against left
git switch -q main

git switch -qc ambiguous
reject 'link the document mentioned' "$cli" edit F-00002 --text 'See T-00001 for details.'
test -z "$(git status --porcelain)"
git switch -q main
git switch -qc closed-link
"$cli" state F-00002 active >/dev/null
commit 'Non-draft reference fixture'
reject 'non-draft link' "$cli" renumber-draft T-00001 --against left
test -z "$(git status --porcelain)"
git switch -q main
echo 'PASS approved allocations and ambiguous or non-draft references block repair'

git switch -qc external-reference
echo 'Use T-00001 here.' > guide.md
git add guide.md
git commit -qm 'Ambiguous reference outside the register'
reject 'guide.md: reference to T-00001' "$cli" renumber-draft T-00001 --against left
git switch -q main

test "$("$cli" renumber-draft T-00001 --against left)" = 'T-00001 -> T-00002'
commit 'Rekey the right-hand draft and its own structured link'
"$cli" check-merge left
git merge -q --no-ff --no-edit left
"$cli" check
"$cli" show F-00001 | grep -Fq T-00001
"$cli" show F-00002 | grep -Fq T-00002
"$cli" show T-00001 --json | grep -Fq '"state": "active"'
"$cli" show T-00002 --json | grep -Fq '"state": "draft"'
git clone -q --no-local "$tmp/right" "$tmp/repaired"
(cd "$tmp/repaired"; "$cli" check; test "$(register term next)" = T-00003)
echo 'PASS repaired draft merges, both links resolve to the intended objects and clone resumes at T-00003'

# Repeat with independently created, differently worded feature documents and directories.
for side in alpha beta; do
    git clone -q --no-local "$tmp/base" "$tmp/$side"
    cd "$tmp/$side"
    test "$(register feature "$side")" = F-00003
    commit "Create $side"
done
git fetch -q "$tmp/alpha" main:refs/heads/alpha
reject 'independent allocations: F-00003' "$cli" check-merge alpha
test "$("$cli" renumber-draft F-00003 --against alpha)" = 'F-00003 -> F-00004'
test ! -e records/features/F-00003
test -f records/features/F-00004/F-00004-beta.md
commit 'Repair beta directory and filename'
"$cli" check-merge alpha
git merge -q --no-ff --no-edit alpha
"$cli" show F-00003 | grep -Fq alpha
"$cli" show F-00004 | grep -Fq beta
echo 'PASS divergent feature documents retain distinct short directories and filenames'
