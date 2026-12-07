#!/bin/sh
# Run from any directory. Scratch registrations live in their own Git worktree.
set -eu
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cli=docbokki
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
reject() {
    if "$@" >"$scratch/stdout" 2>"$scratch/stderr"; then
        echo "unexpected success: $*" >&2
        exit 1
    fi
    grep -q '^docbokki: ' "$scratch/stderr"
}

cd "$project"
"$cli" check
first=F-00001
"$cli" show "$first" >"$scratch/self.json"
grep -Fq 'Self-host the docbokki register' "$scratch/self.json"
for linked in D-00001 T-00001; do
    grep -Fq "$linked" "$scratch/self.json"
    "$cli" show "$linked" >/dev/null
done
echo 'PASS self-hosted feature and its decision and term'

git init -q -b main "$scratch/consumer"
cd "$scratch/consumer"
echo 'delivery fixture' > artifact.txt
git add artifact.txt
git -c user.name=Test -c user.email=test@example.invalid commit -qm fixture
f=$("$cli" new feature --title Demo --text 'Accept when the artifact exists.')
d=$("$cli" new decision --title 'File storage' --text 'Keep a diffable delivery artifact.')
t=$("$cli" new term --title Artifact --text 'A file in the delivery commit.')
test "$f,$d,$t" = "F-00001,D-00001,T-00001"
feature_file="records/features/$f/$f-demo.md"
test -f "$feature_file"
test -f "records/decisions/$d-file-storage.md"
test -f "records/terms/$t-artifact.md"
mkdir subdir
cd subdir
test "$("$cli" edit "$f" --title Renamed)" = "$f"
cd ..
"$cli" show "$f" | grep -Fq Renamed
echo 'PASS independent namespaces, stable UID and subdirectory use'

"$cli" link "$f" "$d" >/dev/null &
writer1=$!
"$cli" link "$f" "$t" >/dev/null &
writer2=$!
wait "$writer1"
wait "$writer2"
pr=https://github.com/example/demo/pull/7
"$cli" link "$f" "$pr" >/dev/null
"$cli" link "$f" "$pr" >/dev/null
"$cli" show "$f" >"$scratch/linked.md"
grep -Fq "$d" "$scratch/linked.md"
grep -Fq "$t" "$scratch/linked.md"
test "$(grep -Fc "$pr" "$scratch/linked.md")" = 1
reject "$cli" link "$f" "$f"
reject "$cli" link "$f" T-99999
reject "$cli" link "$f" https://github.com/example/demo/issues/7
cmp "$scratch/linked.md" "$feature_file"
echo 'PASS concurrent links, external PR reference and rejected writes'

git add records
git -c user.name=Test -c user.email=test@example.invalid commit -qm 'Review initial candidates'
review=$(git rev-parse HEAD)
reject "$cli" state "$d" accepted
"$cli" edit "$d" --text 'Require a committed diffable artifact.' >/dev/null
reject "$cli" state "$d" accepted --reviewed "$review"
git add records
git -c user.name=Test -c user.email=test@example.invalid commit -qm 'Review amended decision'
"$cli" state "$d" accepted --reviewed HEAD >/dev/null
"$cli" state "$t" active --reviewed "$review" >/dev/null
reject "$cli" state "$f" accepted
"$cli" state "$f" active >/dev/null
reject "$cli" state "$f" delivered
reject "$cli" evidence "$f" delivery --commit HEAD --path missing.txt --note 'absent'
"$cli" evidence "$f" delivery --commit HEAD --path artifact.txt --note 'Artifact landed.' >/dev/null
"$cli" state "$f" delivered >/dev/null
reject "$cli" state "$f" accepted
reject "$cli" evidence "$f" acceptance --commit HEAD --path artifact.txt --note 'missing command'
test -s artifact.txt
"$cli" evidence "$f" acceptance --commit HEAD --path artifact.txt --command 'test -s artifact.txt' --note 'Exited 0.' >/dev/null
git add records
git -c user.name=Test -c user.email=test@example.invalid commit -qm 'Review delivered feature and evidence'
"$cli" state "$f" accepted --reviewed HEAD >/dev/null
reject "$cli" edit "$f" --text 'silently change acceptance criteria'
"$cli" show "$f" | grep -Fq "$(git rev-parse HEAD)"
test "$("$cli" check)" = 'OK: 3 records'
echo 'PASS lifecycle and commit-backed delivery and acceptance'

# Change only the bytes of an approved file.
cp "$feature_file" "$scratch/approved.json"
echo >>"$feature_file"
reject "$cli" check
cp "$scratch/approved.json" "$feature_file"
git add records
git -c user.name=Test -c user.email=test@example.invalid commit -qm 'Approve reviewed feature'
mv "$feature_file" "$scratch/removed.json"
rmdir "records/features/$f"
reject "$cli" check
mkdir "records/features/$f"
mv "$scratch/removed.json" "$feature_file"
echo 'PASS exact-byte approval, stale candidate and protected ID checks'

# Deliberately corrupt the disposable consumer, then restore and verify it.
mv "records/terms/$t-artifact.md" "$scratch/term.json"
reject "$cli" check
mv "$scratch/term.json" "records/terms/$t-artifact.md"
other=T-99999
mv "records/terms/$t-artifact.md" "records/terms/$other-artifact.md"
reject "$cli" check
mv "records/terms/$other-artifact.md" "records/terms/$t-artifact.md"
"$cli" check
echo 'PASS dangling references and identity mismatch detection'
