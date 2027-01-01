"""Selection, provenance and byte budgets without a Git checkout."""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from docbokki import context
from docbokki.discovery import Page
from docbokki.documents import DOCS, decode, document_ids, encoded, href_for, kind_of, location
from docbokki.graph import Graph

F = "F-00001"
META = dict(revision=None, dirty=True, warnings=[])


def record(uid, text="Opening paragraph.", **extra):
    return dict(
        uid=uid,
        slug="sample",
        title="Sample",
        text=text,
        state="draft",
        type=kind_of(uid),
        approval=None,
        **extra,
    )


def connect(source, target):
    source["text"] += f'\n\n[See]({href_for(source, target)} "{target["uid"]}")'


def fixture(*records):
    pages = {}
    for r in records:
        r["links"] = document_ids(r)
        path = location(r, DOCS).as_posix()
        pages[path] = Page(path, r, encoded(r).decode())
    return pages, Graph({r["uid"]: r for r in records}, 5)


def query(*records):
    pages, graph = fixture(*records)
    results = list(context.collect(pages, graph, F, []))
    return json.loads(context.render(F, results, META)[1])["results"]


class Selection(unittest.TestCase):
    def test_isolated_feature(self):
        text = "Opening\nparagraph.\n\n[Page](../note.md) and [external](https://example.org)."
        (item,) = query(record(F, text))
        self.assertEqual((item["id"], item["excerpt"], item["via"]), (F, "Opening\nparagraph.", []))
        pages, graph = fixture(record(F), record("A-00001"))
        for uid in ["F-00002", "A-00001", "docs/a.md"]:
            with self.subTest(uid=uid), self.assertRaisesRegex(ValueError, "Feature ID"):
                list(context.collect(pages, graph, uid, []))

    def test_shortest_reasons_across_cycles_and_shared_design(self):
        root, sibling, hidden = record(F), record("F-00002"), record("D-00003")
        direct, tied, indirect = record("D-00001"), record("D-00002"), record("A-00001")
        designs = [record(i) for i in ("DS-00002", "DS-00001")]
        for design in designs:
            for feature in (root, sibling):
                connect(feature, design)
                connect(design, feature)
            for target in (direct, tied):
                connect(design, target)
        connect(root, direct)
        connect(direct, indirect)
        connect(tied, root)
        connect(sibling, hidden)
        connect(designs[0], designs[1])
        connect(designs[1], designs[0])
        rows = query(root, sibling, hidden, direct, tied, indirect, *designs)
        self.assertEqual([r["id"] for r in rows], [F, "DS-00001", "DS-00002", "D-00001", "D-00002"])
        self.assertEqual([s["source"] for s in rows[-2]["via"]], [F])
        self.assertEqual(
            [(s["source"], s["direction"], s["target"]) for s in rows[-1]["via"]],
            [("DS-00001", "incoming", F), ("DS-00001", "outgoing", "D-00002")],
        )

    def test_only_membership_counts(self):
        root = record(F)
        mention = record("M-00001", "A goal.")
        connect(mention, root)
        mention["text"] += "\n\n## Scope"
        scope = record("M-00002", f'Goal.\n\n## Scope\n\n- [Cache]({href_for(mention, root)} "{F}")')
        self.assertEqual([r["id"] for r in query(root, mention, scope)], [F, "M-00002"])

    def test_yaml_merges_and_repeated_multiline_notes_keep_distinct_coordinates(self):
        note = "Test output\nPassed."
        item = dict(stage="acceptance", path="test", command="echo test", commit="a" * 40, note=note)
        record_data = record(F, evidence=[item, dict(item, path="second")])
        path = location(record_data, DOCS).as_posix()
        raw = encoded(record_data).decode()
        for variant in ("root", "entry"):
            with self.subTest(variant=variant):
                text = raw.replace("command: echo test", "<<: {command: echo test}")
                if variant == "root":
                    text = text.replace("evidence:\n", "<<:\n  evidence:\n").replace(
                        "\n- stage:", "\n  - stage:"
                    )
                    text = (
                        text.replace("\n  path:", "\n    path:")
                        .replace("\n  <<:", "\n    <<:")
                        .replace("\n  commit:", "\n    commit:")
                    )
                data = decode(text.encode())
                page = Page(path, data, text)
                rows = list(context.collect({path: page}, Graph({F: data}, 5), F, []))
                self.assertEqual(
                    [r["excerpt_line"] for r in rows[1:]],
                    [i for i, line in enumerate(page.lines, 1) if line == "Test output"],
                )
                for row in rows[1:]:
                    self.assertIn("command:", page.lines[row["command_line"] - 1])
                self.assertEqual(context.render(F, rows, META)[0].count(b"echo test"), 2)

    def test_recorded_command_preserves_controls_only_in_json(self):
        command = "echo \x1b[31mred\x1b[0m"
        entry = dict(stage="acceptance", path="test", commit="a" * 40, note="Passed", command=command)
        pages, graph = fixture(record(F, evidence=[entry]))
        human, machine = context.render(F, context.collect(pages, graph, F, []), META)
        self.assertEqual(json.loads(machine)["results"][-1]["command"], command)
        self.assertIn(b"echo \\x1b[31mred\\x1b[0m", human)
        self.assertNotIn(b"\x1b", human)

    def test_commands_are_full_or_omitted(self):
        for size in [1024, 1025]:
            command = "é" * 512 + ("x" if size > 1024 else "")
            evidence = [
                dict(stage="acceptance", path="tests/file", commit="a" * 40, note="Passed", command=command)
            ]
            pages, graph = fixture(record(F, evidence=evidence))
            root, item = context.collect(pages, graph, F, [])
            lines = pages[root["path"]].lines
            self.assertIn("stage:", lines[item["line"] - 1])
            self.assertIn("command:", lines[item["command_line"] - 1])
            self.assertEqual(item["command"], command if size == 1024 else None)
            human, machine = context.render(F, [root, item], META)
            if size > 1024:
                self.assertIn(b"omitted", human)
                self.assertNotIn(command[:10].encode(), machine + human)
            else:
                self.assertIn(command.encode(), human)
                self.assertIsNone(item["command_omitted"])

    def test_snapshot_failure_emits_nothing(self):
        pages, graph = fixture(record(F))
        snapshot = Mock(warnings=[])
        snapshot.pages.return_value = pages
        snapshot.finish.side_effect = ValueError("retry")
        with redirect_stdout(StringIO()) as stream, self.assertRaisesRegex(ValueError, "retry"):
            context.display(snapshot, graph, SimpleNamespace(target=F, json=True))
        self.assertEqual(stream.getvalue(), "")


class Limits(unittest.TestCase):
    def setUp(self):
        (self.root,) = query(record(F))

    def test_truncate_unicode_and_escape_terminal_only(self):
        for size in (400, 401):
            text = "\x1b" + "界" * (size - 1)
            row = dict(self.root, **context.excerpt(text))
            human, machine = context.render(F, [row], META)
            result = json.loads(machine)["results"][0]
            self.assertEqual(result["excerpt"], text[:400])
            self.assertEqual(result["truncated"], size > 400)
            self.assertNotIn(b"\x1b", human)
            self.assertEqual(b"[truncated]" in human, size > 400)

    def test_counts_order_and_warning_limits(self):
        rows = [self.root]
        warnings = []
        for n in reversed(range(11)):
            rows.append(dict(self.root, category="decision", id=f"D-{n + 1:05d}"))
            warnings.append(dict(path="docs/page.md", code="mismatched_id", line=n + 1))
        _, full = context.render(F, rows[:11], dict(META, warnings=warnings[:10]))
        self.assertFalse(json.loads(full)["omitted"])
        human, machine = context.render(F, rows, dict(META, warnings=warnings))
        data = json.loads(machine)
        self.assertEqual(data["omitted"], {"decision": 1, "warnings": 1})
        self.assertEqual(data["warnings"][-1]["line"], 10)
        self.assertEqual(data["results"][-1]["id"], "D-00010")
        self.assertNotIn(b"D-00011", human)
        self.assertIn(b"Omitted decision 1", human)
        self.assertIn(b"docs/page.md:10", human)

    def test_common_limit_includes_final_lf(self):
        root = dict(self.root, title="界" * 19000)
        rows = [root, dict(self.root, category="decision", title="界" * 4000)]
        human, machine = context.render(F, rows, META)
        for payload in (human, machine):
            self.assertLessEqual(len(payload), 65536)
            self.assertTrue(payload.endswith(b"\n"))
            self.assertNotIn(b"\r", payload)
        self.assertIn(b"Omitted decision 1", human)
        self.assertEqual(json.loads(machine)["omitted"], {"decision": 1})
        cap = max(len(x) for x in context.render(F, [root], META))
        with patch.object(context, "BYTE_LIMIT", cap):
            context.render(F, [root], META)
        with patch.object(context, "BYTE_LIMIT", cap - 1), self.assertRaisesRegex(ValueError, "64 KiB"):
            context.render(F, [root], META)

    def test_warnings_drop_after_optional_rows(self):
        meta = dict(META, warnings=[dict(path="long" * 17000, code="unreadable")])
        rows = [self.root, dict(self.root, category="term")]
        human, machine = context.render(F, rows, meta)
        self.assertEqual(json.loads(machine)["omitted"], {"term": 1, "warnings": 1})
        self.assertNotIn(b"long", human)
