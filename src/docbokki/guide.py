"""Guide procedures and their explicitly documented Features."""

from .documents import MD, add_reference, headings, require
from .execution import members, split

SECTIONS = ["Prerequisites", "Procedure", "Verification", "Documents"]


def parse(record):
    _, parts = split(record["text"], SECTIONS)
    for name in SECTIONS[:-1]:
        require(parts[name], f"{record['uid']}: empty {name}")
    targets = members(parts["Documents"], "Documents")
    require(all(t.startswith("F-") for t in targets), "Documents requires Feature links")
    require(len(set(targets)) == len(targets), "duplicate Feature in Documents")
    return targets


def prepare(args, index):
    if any(title == "Documents" for _, _, title in headings(args.text)):
        require(not args.feature, "use either Documents or --feature")
    else:
        args.text = args.text.rstrip() + "\n\n## Documents"
    require(
        all(f in index and index[f]["type"] == "feature" for f in args.feature),
        "a Guide must document registered Features",
    )


def append(record, feature):
    require(feature["type"] == "feature", "Documents requires a Feature")
    targets = parse(record)
    require(feature["uid"] not in targets, "duplicate Feature in Documents")
    bullet = "-"
    if targets:
        bullet = next(t.markup for t in reversed(MD.parse(record["text"])) if t.type == "bullet_list_open")
    add_reference(record, feature, bullet=bullet)
