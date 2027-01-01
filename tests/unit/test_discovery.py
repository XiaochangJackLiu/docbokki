"""Fast tests of source positions, literal search and the meaning of an incoming link."""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from docbokki import discovery as d
from docbokki.graph import Graph

FEATURE = "F-00001"
PATH = "docs/features/F-00001/F-00001-cache.md"
LINK = '[Cache](features/F-00001/F-00001-cache.md "F-00001")'


def feature():
    return dict(
        uid=FEATURE, type="feature", state="active", title="Cache", text="Body", links=[], approval=None
    )


class Search(unittest.TestCase):
    def test_match_priority_and_earliest_physical_line(self):
        pages = {
            "docs/a.md": d.Page("docs/a.md", {}, "# A\n\nF-00001\nF-00001 again"),
            "docs/b.md": d.Page("docs/b.md", {}, "F-00001\n\n# F-00001 title"),
            PATH: d.Page(PATH, feature(), "---\nuid: F-00001\n---\n\n# Cache\n"),
        }
        rows = d.search(pages, "f-00001")["results"]
        self.assertEqual([(r["match"], r["line"]) for r in rows], [("id", 5), ("title", 3), ("body", 3)])
        self.assertEqual(rows[0]["excerpt"], "# Cache")

    def test_multiline_title_cites_the_matching_line(self):
        page = d.Page("docs/a.md", {}, "Release\nProcedure\n=========\n")
        row = d.search({page.path: page}, "procedure")["results"][0]
        self.assertEqual((row["match"], row["line"], row["excerpt"]), ("title", 2, "Procedure"))
        self.assertEqual(d.search({page.path: page}, "Release\nProcedure")["results"], [])

    def test_normalize_for_matching_only(self):
        text = "Straße / Cafe\u0301"
        page = d.Page("docs/a.md", {}, f"---\r\nkey: secret\r\n---\r\n# Title\r\n~~~\r\n{text}\r\n~~~")
        rows = d.search({page.path: page}, "STRASSE / CAFÉ")["results"]
        self.assertEqual((rows[0]["line"], rows[0]["excerpt"]), (6, text))
        self.assertEqual(d.search({page.path: page}, "secret")["results"], [])

    def test_filename_fallback_and_literal_query(self):
        page = d.Page("docs/Test[1].md", {}, "no heading")
        self.assertEqual(d.search({page.path: page}, "[1]")["results"][0]["match"], "title")
        self.assertEqual(d.search({page.path: page}, ".*")["results"], [])
        with self.assertRaisesRegex(ValueError, "nonblank"):
            d.search({}, " \t\n")

    def test_empty_body_does_not_cite_a_line_past_eof(self):
        for ending in ("", "\n", "\r\n"):
            with self.subTest(ending=ending):
                page = d.Page("docs/note.md", {}, "---\nkey: secret\n---" + ending)
                row = d.search({page.path: page}, "note")["results"][0]
                self.assertEqual((row["line"], row["excerpt"]), (1, "---"))


class Backlinks(unittest.TestCase):
    def setUp(self):
        self.graph = Graph({FEATURE: feature()}, 4)
        self.pages = {PATH: d.Page(PATH, feature(), "# Cache")}

    def add(self, path, text):
        self.pages[path] = d.Page(path, {}, text)

    def test_resolve_only_local_paths_inside_register(self):
        source = "docs/guide/page.md"
        self.assertEqual(d.destination(source, ".././a%20b.md#x"), "docs/a b.md")
        for href in ["../../a", "%2e%2e/%2e%2e/a", "%2Fa", "%5Ca", "%FF", "#x", "//host/a", "https://[bad"]:
            with self.subTest(href=href):
                self.assertIsNone(d.destination(source, href))

    def test_one_row_per_source_with_first_line_and_count(self):
        self.add("docs/z.md", "See\n" + LINK + " and " + LINK)
        self.add("docs/a.md", f"![Image](a.png)\n\n!{LINK}\n\n~~~\n{LINK}\n~~~\n\n{LINK}")
        rows = d.backlinks(self.pages, self.graph, PATH, [])["results"]
        self.assertEqual(
            [(r["path"], r["line"], r["occurrences"]) for r in rows],
            [("docs/a.md", 9, 1), ("docs/z.md", 2, 2)],
        )

    def test_reference_link_cites_use_and_ignores_examples(self):
        self.add("docs/a.md", f"See\n[cache][ref]\n\n`{LINK}`\n\n[ref]: features/F-00001/F-00001-cache.md")
        rows = d.backlinks(self.pages, self.graph, FEATURE, [])["results"]
        self.assertEqual([(r["line"], r["relation"], r["occurrences"]) for r in rows], [(2, "citation", 1)])

    def test_mislabeled_link_omitted_with_diagnostic(self):
        self.add("docs/a.md", LINK.replace('"F-00001"', '"F-00002"'))
        warnings = []
        self.assertFalse(d.backlinks(self.pages, self.graph, FEATURE, warnings)["results"])
        self.assertEqual(warnings, [dict(code="mismatched_id", path="docs/a.md", line=1)])

    def test_guide_title_is_ordinary_until_opt_in(self):
        self.add("docs/a.md", LINK.replace('"F-00001"', '"G-00001"'))
        self.assertEqual(len(d.backlinks(self.pages, self.graph, FEATURE, [])["results"]), 1)
        self.assertFalse(d.backlinks(self.pages, Graph(self.graph.records, 5), FEATURE, [])["results"])

    def test_circular_citations_stop_at_direct_sources(self):
        self.add("docs/a.md", "[B](b.md)")
        self.add("docs/b.md", "[A](a.md)")
        self.add("docs/c.md", "[A](a.md)")
        rows = d.backlinks(self.pages, self.graph, "docs/b.md", [])["results"]
        self.assertEqual([r["path"] for r in rows], ["docs/a.md"])
        with self.assertRaisesRegex(ValueError, "unknown backlink"):
            d.backlinks(self.pages, self.graph, "docs/d.md", [])

    def test_formal_reference_definitions_cannot_cross_fields(self):
        title = "[more][page]"
        body = "[page]: ../../extra.md"
        data = dict(feature(), title=title, text=body)
        self.pages[PATH] = d.Page(PATH, data, f"# {title}\n\n{body}")
        self.add("docs/extra.md", "More")
        graph = Graph({FEATURE: data}, 5)
        self.assertEqual(graph.targets("local_links", FEATURE), [])
        self.assertEqual(d.backlinks(self.pages, graph, "docs/extra.md", [])["results"], [])

    def test_formal_citation_uses_first_valid_occurrence_including_evidence(self):
        title = "[more][page]"
        body = "[page]: ../../extra.md\n\nSee\n[real][page]."
        note = "Tested [file](../../extra.md)."
        data = dict(
            feature(),
            title=title,
            text=body,
            evidence=[dict(note=note, stage="delivery", commit="abc", path="file")],
        )
        text = f"# {title}\n\n{body}\n\n## Verification notes\n\n### Delivery 1\n\n{note}"
        self.pages[PATH] = d.Page(PATH, data, text)
        self.add("docs/extra.md", "More")
        graph = Graph({FEATURE: data}, 5)
        row = d.backlinks(self.pages, graph, "docs/extra.md", [])["results"][0]
        self.assertEqual((row["relation"], row["line"], row["occurrences"]), ("cites_file", 6, 2))
        self.assertEqual(row["excerpt"], "[real][page].")

    def test_locations_in_term_definition_and_second_evidence_note(self):
        term = dict(feature(), type="term", uid="T-00001", text="See [page](../file.md).")
        term_page = d.Page(
            "docs/terms/T-00001-term.md", term, "# Cache\n\n## Definition\n\n" + term["text"]
        )
        self.assertEqual([term_page.lines[i] for _, _, i, _, _ in d.links(term_page)], [term["text"]])
        note = "Read [this](../../file.md)."
        data = dict(feature(), evidence=[{"note": "first\nline"}, {"note": note}])
        text = (
            "# Cache\n\nBody\n\n## Verification notes\n\n### Delivery 1\n\nfirst\nline\n\n### Acceptance 2\n\n"
            + note
        )
        page = d.Page(PATH, data, text)
        self.assertEqual([page.lines[i] for _, _, i, _, _ in d.links(page)], [note])

    def test_design_and_supporting_file_are_different_edges(self):
        design = dict(feature(), uid="DS-00001", type="design", links=[FEATURE])
        graph = Graph({FEATURE: dict(feature(), links=["DS-00001"]), "DS-00001": design}, 5)
        page = d.Page("docs/design/DS-00001-cache.md", design, "# Cache")
        self.assertEqual(d.relation(graph, page, FEATURE, None, False), "designs")
        self.assertEqual(d.relation(graph, page, "docs/a.md", None, False), "cites_file")
        self.assertIsNone(d.relation(graph, self.pages[PATH], FEATURE, None, False))


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.root / "docs/example.md"
        self.path.parent.mkdir()
        self.path.write_bytes(b"# Example")
        self.tracked = self.enterContext(
            patch.object(d, "tracked_files", return_value={Path("docs/example.md"): b"100644 abc 0"})
        )
        self.head = self.enterContext(patch.object(d, "head", return_value="abc"))
        self.enterContext(patch.object(d, "git", return_value=""))
        self.snapshot = d.Snapshot(self.root, Path("docs"))

    def test_identical_content_with_different_file_identity(self):
        self.path.rename(self.root / "moved.md")
        self.path.write_bytes(b"# Example")
        with self.assertRaisesRegex(ValueError, "retry"):
            self.snapshot.finish()

    def test_changed_bytes_suppress_partial_json(self):
        self.path.write_bytes(b"# Edited")
        output = StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(ValueError, "retry"):
            d.display(
                self.snapshot, Graph({}, 5), SimpleNamespace(action="search", query="example", json=True)
            )
        self.assertEqual(output.getvalue(), "")

    def test_changed_head_or_index(self):
        for mock, changed in [(self.head, "def"), (self.tracked, {})]:
            with self.subTest(change=changed), self.assertRaisesRegex(ValueError, "retry"):
                original = mock.return_value
                mock.return_value = changed
                try:
                    self.snapshot.finish()
                finally:
                    mock.return_value = original

    def test_untracked_formal_record_and_missing_page(self):
        path = self.root / PATH
        path.parent.mkdir(parents=True)
        path.write_bytes(b"# Cache")
        self.assertEqual(self.snapshot.read_record(path), b"# Cache")
        self.assertTrue(self.snapshot.finish()["dirty"])
        self.assertIsNone(d.read_input(self.root, Path("docs")))
        self.assertEqual(d.supporting(self.root, Path("docs/missing.md")), "unreadable")

    def test_renderers_agree_and_terminal_is_escaped(self):
        self.path.write_bytes(b"# Example\x1b[31m")
        snapshot = d.Snapshot(self.root, Path("docs"))
        outputs = []
        for machine in (False, True):
            with redirect_stdout(StringIO()) as out:
                d.display(
                    snapshot, Graph({}, 5), SimpleNamespace(action="search", query="example", json=machine)
                )
            outputs.append(out.getvalue())
        self.assertNotIn("\x1b", outputs[0])
        self.assertIn("docs/example.md:1", outputs[0])
        self.assertEqual(json.loads(outputs[1])["results"][0]["excerpt"], "# Example\x1b[31m")
