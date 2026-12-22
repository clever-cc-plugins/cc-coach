"""Tests for presentation-coach's pptx_tool.py. Decks are minimal packages built in a temp folder,
so no binary fixtures and no python-pptx are needed. Not covered: render (needs LibreOffice)."""

import argparse
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "plugins/cc-coach/skills/presentation-coach/scripts"
TOOL = SCRIPTS / "pptx_tool.py"
sys.path.insert(0, str(SCRIPTS))

import pptx_tool as pt  # noqa: E402

XMLNS = " ".join(f'xmlns:{k}="{pt.NS[k]}"' for k in ("a", "p", "r"))
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def shape(kind, text):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="{kind}"/><p:nvPr><p:ph type="{kind}"/></p:nvPr></p:nvSpPr>'
            f"<p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>")


def tree(tag, shapes="", attrs=""):
    return f'<p:{tag} {XMLNS} {attrs}><p:cSld name="{tag}"><p:spTree>{shapes}</p:spTree></p:cSld></p:{tag}>'


def rels(*items):
    return (f'<Relationships xmlns="{pt.NS["rel"]}">'
            + "".join(f'<Relationship Id="{i}" Type="{REL}/{t}" Target="{target}"/>' for i, t, target in items)
            + "</Relationships>")


def slide(sid, title, body="Body", notes="", hidden=False):
    return {"id": sid, "title": title, "body": body, "notes": notes, "hidden": hidden}


def build(path, slides, content_type=pt.CT_PRESENTATION, theme_color="112233", duplicate=None):
    """Write a deck with one master, one layout and one theme. Part names are assigned in reverse,
    so presentation order and file order differ."""
    parts = {
        "[Content_Types].xml": f'<Types xmlns="{pt.NS["ct"]}"><Override PartName="/ppt/presentation.xml" '
                               f'ContentType="{content_type}"/></Types>',
        "_rels/.rels": rels(("rId1", "officeDocument", "ppt/presentation.xml")),
        "ppt/slideMasters/slideMaster1.xml": tree("sldMaster"),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": rels(
            ("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("rId2", "theme", "../theme/theme1.xml")),
        "ppt/slideLayouts/slideLayout1.xml": tree("sldLayout", shape("title", "")),
        "ppt/theme/theme1.xml": f'<a:theme {XMLNS} name="Test"><a:themeElements><a:clrScheme name="c"><a:accent1>'
                                f'<a:srgbClr val="{theme_color}"/></a:accent1></a:clrScheme></a:themeElements></a:theme>',
    }
    pres_rels, ids = [("rIdM", "slideMaster", "slideMasters/slideMaster1.xml")], ""
    for i, s in enumerate(slides):
        n = len(slides) - i
        pres_rels.append((f"rId{n}", "slide", f"slides/slide{n}.xml"))
        ids += f'<p:sldId id="{s["id"]}" r:id="rId{n}"/>'
        parts[f"ppt/slides/slide{n}.xml"] = tree(
            "sld", shape("title", s["title"]) + shape("body", s["body"]), 'show="0"' if s["hidden"] else "")
        slide_rels = [("rId1", "slideLayout", "../slideLayouts/slideLayout1.xml")]
        if s["notes"]:
            slide_rels.append(("rId2", "notesSlide", f"../notesSlides/notesSlide{n}.xml"))
            parts[f"ppt/notesSlides/notesSlide{n}.xml"] = tree("notes", shape("body", s["notes"]))
        parts[f"ppt/slides/_rels/slide{n}.xml.rels"] = rels(*slide_rels)
    parts["ppt/_rels/presentation.xml.rels"] = rels(*pres_rels)
    parts["ppt/presentation.xml"] = (
        f'<p:presentation {XMLNS}><p:sldMasterIdLst><p:sldMasterId id="1" r:id="rIdM"/></p:sldMasterIdLst>'
        f'<p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>')
    with zipfile.ZipFile(path, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
        if duplicate:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # zipfile warns about the duplicate we want
                z.writestr(duplicate, parts[duplicate])
    return path


def run_cli(*args):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True)


class TempDirTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)


class InventoryTests(TempDirTest):
    def inventory(self, *args, **kwargs):
        return pt.inventory(pt.Package(build(self.dir / "deck.pptx", *args, **kwargs)))

    def test_slides_come_in_presentation_order(self):
        data = self.inventory([slide(256, "First"), slide(257, "Second"), slide(258, "Third")])
        self.assertEqual([s["title"] for s in data["slides"]], ["First", "Second", "Third"])

    def test_title_body_and_notes_are_kept_apart(self):
        s = self.inventory([slide(256, "Title", "Point", "Say this")])["slides"][0]
        self.assertEqual((s["title"], s["text"], s["notes"]), ("Title", ["Point"], ["Say this"]))

    def test_hidden_slides_are_marked(self):
        data = self.inventory([slide(256, "A"), slide(257, "B", hidden=True)])
        self.assertEqual([s["hidden"] for s in data["slides"]], [False, True])

    def test_size_layout_and_theme_colors(self):
        data = self.inventory([slide(256, "A")])
        self.assertEqual(data["slide_size"]["ratio"], "16:9")
        self.assertEqual(data["masters"][0]["theme"]["colors"], {"accent1": "112233"})
        self.assertEqual(data["masters"][0]["layouts"][0]["placeholders"][0]["type"], "title")

    def test_duplicate_parts_are_flagged_as_corrupt(self):
        data = self.inventory([slide(256, "A")], duplicate="ppt/slides/slide1.xml")
        self.assertIn("CORRUPT: duplicate part names ppt/slides/slide1.xml", data["package_flags"][0])

    def test_json_output_and_error_for_a_file_that_is_no_package(self):
        deck = build(self.dir / "deck.pptx", [slide(256, "Größe")])
        self.assertEqual(json.loads(run_cli("inventory", deck, "--json").stdout)["slides"][0]["title"], "Größe")
        bad = self.dir / "bad.pptx"
        bad.write_text("no zip")
        result = run_cli("inventory", bad)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a readable Office package", result.stderr)


class PotxToPptxTests(TempDirTest):
    def test_template_becomes_a_presentation_with_the_same_parts(self):
        src = build(self.dir / "t.potx", [slide(256, "A")], pt.CT_TEMPLATE)
        dst = self.dir / "out.pptx"
        self.assertEqual(run_cli("potx-to-pptx", src, dst).returncode, 0)
        before, after = pt.Package(src), pt.Package(dst)
        self.assertEqual((before.kind(), after.kind()), ("potx", "pptx"))
        self.assertEqual(before.names, after.names)
        for name in before.names - {"[Content_Types].xml"}:
            self.assertEqual(before.read(name), after.read(name), name)

    def test_an_existing_file_is_never_overwritten(self):
        src = build(self.dir / "t.potx", [slide(256, "A")], pt.CT_TEMPLATE)
        dst = self.dir / "out.pptx"
        dst.write_text("keep me")
        self.assertEqual(run_cli("potx-to-pptx", src, dst).returncode, 1)
        self.assertEqual(dst.read_text(), "keep me")

    def test_presentations_and_macro_files_are_rejected(self):
        for content_type, message in ((pt.CT_PRESENTATION, "already a .pptx"), (pt.CT_MACRO[0], "macro-enabled"),
                                      (pt.CT_MACRO[1], "macro-enabled")):
            with self.subTest(content_type):
                src = build(self.dir / "src", [slide(256, "A")], content_type)
                result = run_cli("potx-to-pptx", src, self.dir / "out.pptx")
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)
                self.assertFalse((self.dir / "out.pptx").exists())


class DiffTests(TempDirTest):
    BEFORE = [slide(256, "One", notes="n1"), slide(257, "Two", notes="n2"), slide(258, "Three")]

    def diff(self, after, **kwargs):
        a = build(self.dir / "a.pptx", self.BEFORE)
        b = build(self.dir / "b.pptx", after, **kwargs)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            pt.cmd_diff(argparse.Namespace(before=a, after=b))
        return out.getvalue()

    def test_identical_decks(self):
        out = self.diff(self.BEFORE)
        self.assertIn("Summary: 0 slide(s) new/changed, 0 removed, 3 unchanged, design unchanged", out)

    def test_edited_content_is_reported_only_for_that_slide(self):
        out = self.diff([self.BEFORE[0], slide(257, "Two!", notes="n2"), self.BEFORE[2]])
        self.assertIn("2. CHANGED: content\n", out)
        self.assertIn("Summary: 1 slide(s) new/changed, 0 removed, 2 unchanged", out)

    def test_edited_notes_are_not_reported_as_content(self):
        out = self.diff([slide(256, "One", notes="new"), *self.BEFORE[1:]])
        self.assertIn("1. CHANGED: notes\n", out)

    def test_moved_slides_stay_unchanged(self):
        out = self.diff([self.BEFORE[2], self.BEFORE[0], self.BEFORE[1]])
        self.assertIn("1. unchanged (was slide 3)", out)
        self.assertIn("Summary: 0 slide(s) new/changed", out)

    def test_new_and_removed_slides(self):
        out = self.diff([self.BEFORE[0], self.BEFORE[1], slide(300, "Other")])
        self.assertIn("3. NEW", out)
        self.assertIn("Removed or replaced from before: slide(s) 3", out)

    def test_a_rebuilt_slide_with_a_new_id_is_matched_by_content(self):
        out = self.diff([self.BEFORE[0], self.BEFORE[1], slide(300, "Three")])
        self.assertIn("3. unchanged", out)

    def test_a_theme_change_is_a_design_change_not_a_slide_change(self):
        out = self.diff(self.BEFORE, theme_color="445566")
        self.assertIn("theme ppt/theme/theme1.xml: changed", out)
        self.assertIn("0 slide(s) new/changed, 0 removed, 3 unchanged, design changed", out)


if __name__ == "__main__":
    unittest.main()
