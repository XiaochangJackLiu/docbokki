"""Exercise Guide structure and membership without a checkout or CLI."""

import unittest
from types import SimpleNamespace

from docbokki import guide

BODY = """Help maintainers restore a cache.

## Prerequisites

None.

## Procedure

Restore the backup.

## Verification

Compare hashes."""
FIRST = dict(type="feature", uid="F-00001", slug="cache", title="Cache")
SECOND = dict(type="feature", uid="F-00002", slug="store", title="Storage")
LINK = '[Cache](../features/F-00001/F-00001-cache.md "F-00001")'


def record(members=""):
    return dict(
        uid="G-00001",
        type="guide",
        slug="restore",
        title="Restore",
        text=BODY + "\n\n## Documents\n\n" + members,
    )


class Guide(unittest.TestCase):
    def test_prepare_empty_membership_and_preserve_explicit_section(self):
        for text in (BODY, BODY + "\n\n## Documents"):
            with self.subTest(text=text):
                args = SimpleNamespace(text=text, feature=[])
                guide.prepare(args, {})
                self.assertEqual(args.text, BODY + "\n\n## Documents")
                self.assertEqual(guide.parse(dict(uid="G-00001", text=args.text)), [])

    def test_reject_conflicting_or_unknown_membership(self):
        for text, uid in [(record()["text"], "F-00001"), (BODY, "F-00003"), (BODY, "G-00001")]:
            with self.subTest(uid=uid), self.assertRaises(ValueError):
                guide.prepare(
                    SimpleNamespace(text=text, feature=[uid]), {"F-00001": FIRST, "G-00001": record()}
                )

    def test_reject_missing_intro_or_required_sections(self):
        text = record()["text"]
        for broken in [
            text[text.index("##") :],
            text.replace("Procedure", "Action"),
            text.replace("None.", ""),
            text.replace("Restore the backup.", ""),
            text.replace("Compare hashes.", ""),
            text.replace("## Documents", "### Documents"),
        ]:
            with self.subTest(text=broken), self.assertRaises(ValueError):
                guide.parse(dict(record(), text=broken))

    def test_reject_invalid_document_lists(self):
        for content in [
            LINK,
            "- plain",
            "1. " + LINK,
            "- " + LINK.replace("F-", "T-"),
            f"- {LINK}\n- {LINK}",
            f"- {LINK}\n  - {LINK}",
        ]:
            with self.subTest(content=content), self.assertRaises(ValueError):
                guide.parse(record(content))

    def test_mentions_in_prose_never_assert_membership(self):
        candidate = record()
        candidate["text"] = "See " + LINK + ".\n\n" + candidate["text"]
        self.assertEqual(guide.parse(candidate), [])
        guide.append(candidate, FIRST)
        self.assertEqual(guide.parse(candidate), ["F-00001"])

    def test_append_preserves_bullet_and_order(self):
        candidate = record("* " + LINK)
        guide.append(candidate, SECOND)
        self.assertIn("\n* [Storage]", candidate["text"])
        self.assertEqual(guide.parse(candidate), ["F-00001", "F-00002"])
        self.assertEqual(candidate["links"], ["F-00001", "F-00002"])

    def test_rejected_append_is_atomic(self):
        for target in (FIRST, record()):
            candidate = record("- " + LINK)
            with self.subTest(target=target), self.assertRaises(ValueError):
                guide.append(candidate, target)
            self.assertEqual(candidate, record("- " + LINK))
