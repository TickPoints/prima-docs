#!/usr/bin/env python3
"""Unit tests for the page reordering in scripts/render_docs.py.

Run with: python3 scripts/test_render_docs.py
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_docs as rd  # noqa: E402


class ModuleIntroTests(unittest.TestCase):
    def test_counts_paragraphs_of_the_leading_doc_block(self):
        source = "\n".join(
            [
                "//! `demo`: demo module.",
                "//!",
                "//! Second paragraph",
                "//! continued.",
                "//!",
                "//! Third.",
                "",
                "/// A function.",
                "pub fn f() -> Integer { 1 }",
            ]
        )
        self.assertEqual(rd.module_intro_paragraphs(source), 3)

    def test_returns_zero_without_module_docs(self):
        self.assertEqual(rd.module_intro_paragraphs("/// doc\nfn f() { }\n"), 0)

    def test_ignores_blank_lines_before_the_doc_block(self):
        self.assertEqual(rd.module_intro_paragraphs("\n\n//! intro.\nfn f() { }\n"), 1)


class ReorderTests(unittest.TestCase):
    def test_moves_docs_below_signatures(self):
        lines = [
            "intro one.",
            "",
            "intro two.",
            "",
            "Create zeros.",
            "",
            "## `pub fn zeros()`",
            "",
            "Create ones.",
            "",
            "## `pub fn ones()`",
            "",
        ]
        out = rd.reorder_definitions(lines, 2)
        self.assertEqual(
            out,
            [
                "intro one.",
                "",
                "intro two.",
                "",
                "## `pub fn zeros()`",
                "",
                "Create zeros.",
                "",
                "## `pub fn ones()`",
                "",
                "Create ones.",
            ],
        )

    def test_keeps_class_members_after_the_class_doc(self):
        lines = [
            "`mem`: explicit reference counting.",
            "",
            "Import explicitly with `import mem;`.",
            "",
            "An explicitly reference-counted handle.",
            "",
            "The count starts at 1.",
            "",
            "## `pub class Arc`",
            "",
            "- field `value: Value` — The payload.",
            "- field `count: Integer` — The count.",
            "- method `pub new(x: Value) -> Self` — Wrap `x`.",
            "",
        ]
        out = rd.reorder_definitions(lines, 2)
        self.assertEqual(
            out,
            [
                "`mem`: explicit reference counting.",
                "",
                "Import explicitly with `import mem;`.",
                "",
                "## `pub class Arc`",
                "",
                "An explicitly reference-counted handle.",
                "",
                "The count starts at 1.",
                "",
                "- field `value: Value` — The payload.",
                "- field `count: Integer` — The count.",
                "- method `pub new(x: Value) -> Self` — Wrap `x`.",
            ],
        )

    def test_keeps_block_member_sections_after_the_member_list(self):
        lines = [
            "intro.",
            "",
            "An explicitly reference-counted handle.",
            "",
            "## `pub class V`",
            "",
            "- method `pub dot()`",
            "- method `pub add()`",
            "",
            "#### method `pub dot()`",
            "",
            "Dot product.",
            "",
            "```pra",
            "println(6);",
            "```",
        ]
        out = rd.reorder_definitions(lines, 1)
        self.assertEqual(
            out,
            [
                "intro.",
                "",
                "## `pub class V`",
                "",
                "An explicitly reference-counted handle.",
                "",
                "- method `pub dot()`",
                "- method `pub add()`",
                "",
                "#### method `pub dot()`",
                "",
                "Dot product.",
                "",
                "```pra",
                "println(6);",
                "```",
            ],
        )

    def test_class_member_sections_survive_at_end_of_module(self):
        lines = [
            "class doc.",
            "",
            "## `pub class C`",
            "",
            "- method `pub m()`",
            "",
            "#### method `pub m()`",
            "",
            "Member doc.",
        ]
        out = rd.reorder_definitions(lines, 0)
        self.assertEqual(
            out,
            [
                "## `pub class C`",
                "",
                "class doc.",
                "",
                "- method `pub m()`",
                "",
                "#### method `pub m()`",
                "",
                "Member doc.",
            ],
        )

    def test_class_tail_keeps_following_content(self):
        lines = [
            "class doc.",
            "",
            "## `pub class C`",
            "",
            "- method `pub m()`",
            "",
            "#### method `pub m()`",
            "",
            "Member doc.",
            "",
            "Next definition docs.",
            "",
            "## `pub fn f()`",
        ]
        out = rd.reorder_definitions(lines, 0)
        self.assertEqual(
            out,
            [
                "## `pub class C`",
                "",
                "class doc.",
                "",
                "- method `pub m()`",
                "",
                "#### method `pub m()`",
                "",
                "Member doc.",
                "",
                "Next definition docs.",
                "",
                "## `pub fn f()`",
            ],
        )

    def test_multiline_paragraphs_are_moved_whole(self):
        lines = [
            "intro.",
            "",
            "Create the",
            "identity matrix.",
            "",
            "## `pub fn identity(n: Integer)`",
            "",
            "Return the transpose.",
            "",
            "## `pub fn transpose()`",
        ]
        out = rd.reorder_definitions(lines, 1)
        self.assertEqual(
            out,
            [
                "intro.",
                "",
                "## `pub fn identity(n: Integer)`",
                "",
                "Create the",
                "identity matrix.",
                "",
                "## `pub fn transpose()`",
                "",
                "Return the transpose.",
            ],
        )

    def test_heading_first_output_is_left_alone(self):
        lines = [
            "intro.",
            "",
            "## `pub fn a()`",
            "",
            "Doc a.",
            "",
            "## `pub fn b()`",
            "",
            "Doc b.",
        ]
        self.assertEqual(rd.reorder_definitions(lines, 1), lines)

    def test_no_headings_is_a_noop(self):
        lines = ["just prose.", "", "more prose."]
        self.assertEqual(rd.reorder_definitions(lines, 0), lines)

    def test_fenced_code_containing_headings_is_ignored(self):
        lines = [
            "intro.",
            "",
            "Example:",
            "",
            "```prima",
            "## not a heading",
            "```",
            "",
            "Doc a.",
            "",
            "## `pub fn a()`",
        ]
        out = rd.reorder_definitions(lines, 1)
        self.assertEqual(
            out,
            [
                "intro.",
                "",
                "## `pub fn a()`",
                "",
                "Example:",
                "",
                "```prima",
                "## not a heading",
                "```",
                "",
                "Doc a.",
            ],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
