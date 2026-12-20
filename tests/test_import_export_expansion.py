"""Tests for the Import & Export Expansion pack:
.docx Word import, .srt subtitle export, and general web article URL extraction."""

import io
import os
import struct
import subprocess
import tempfile
import unittest
import wave
import zipfile
from unittest.mock import MagicMock, patch

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
from gi.repository import Gtk, Adw, Gio, GLib

src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src'))
xml_path = os.path.join(src_dir, 'readaloud.gresource.xml')
if os.path.exists(xml_path):
    with tempfile.NamedTemporaryFile(suffix='.gresource', delete=False) as tmp_res:
        tmp_res_path = tmp_res.name
    subprocess.run(['glib-compile-resources', f'--target={tmp_res_path}',
                    f'--sourcedir={src_dir}', xml_path], check=True)
    try:
        Gio.Resource.load(tmp_res_path)._register()
    except Exception:
        pass
    finally:
        os.unlink(tmp_res_path)

from src.document_importer import extract_docx_chapters, load_document_chapters
from src.subtitle_exporter import (
    derive_srt_sidecar_path,
    format_srt_timestamp,
    generate_srt_from_word_timings,
    group_word_timings_into_cues,
    synthesize_fallback_word_timings,
    wrap_cue_text,
)
from src import web_article_importer as wai
from src.web_article_importer import (
    extract_web_article_from_html,
    is_generic_web_url,
    is_wikipedia_url,
    normalize_web_url,
)
from src.reader import Reader
from src.window import ReadAloudWindow

W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def _para(text, style=None):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
    return f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def make_docx(body_xml, title=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as zf:
        zf.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        zf.writestr('word/document.xml',
                    f'<w:document xmlns:w="{W_NS}"><w:body>{body_xml}</w:body></w:document>')
        zf.writestr('word/styles.xml',
                    f'<w:styles xmlns:w="{W_NS}">'
                    f'<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style>'
                    f'<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/></w:style>'
                    f'</w:styles>')
        if title:
            zf.writestr('docProps/core.xml',
                        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                        f'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title></cp:coreProperties>')
    return buf.getvalue()


LONG = "This is a sufficiently long paragraph of body prose used for chapter content in testing."


class TestDocxImport(unittest.TestCase):
    def test_single_document_uses_filename_title(self):
        data = make_docx(_para("Hello Word document.") + _para("Second paragraph."))
        chapters = extract_docx_chapters(data, filename="My Notes.docx")
        self.assertEqual(len(chapters), 1)
        self.assertEqual(chapters[0][0], "My Notes")
        self.assertEqual(chapters[0][1], "Hello Word document.\n\nSecond paragraph.")

    def test_core_title_preferred(self):
        data = make_docx(_para("Body."), title="Quarterly Report")
        self.assertEqual(extract_docx_chapters(data, filename="x.docx")[0][0], "Quarterly Report")

    def test_multi_heading_splits_into_chapters(self):
        body = (_para("Preface text that is comfortably long enough to be kept as its own introduction section tab.")
                + _para("Chapter One", "Heading1") + _para(LONG)
                + _para("Chapter Two", "Heading1") + _para(LONG))
        chapters = extract_docx_chapters(make_docx(body), filename="Book.docx")
        titles = [t for t, _ in chapters]
        self.assertEqual(titles, ["Book - Introduction", "Book - Chapter One", "Book - Chapter Two"])
        self.assertEqual(chapters[1][1], LONG)

    def test_short_preamble_merged_not_dropped(self):
        body = (_para("By Jane Doe")
                + _para("Chapter One", "Heading1") + _para(LONG)
                + _para("Chapter Two", "Heading1") + _para(LONG))
        chapters = extract_docx_chapters(make_docx(body), filename="Book.docx")
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0][1], f"By Jane Doe\n\n{LONG}")

    def test_heading2_split_when_no_heading1(self):
        body = _para("A", "Heading2") + _para(LONG) + _para("B", "Heading2") + _para(LONG)
        self.assertEqual(len(extract_docx_chapters(make_docx(body), filename="d.docx")), 2)

    def test_deleted_revisions_ignored_and_tabs_breaks(self):
        body = (f'<w:p><w:r><w:t>Keep</w:t></w:r><w:del><w:r><w:delText>REMOVED</w:delText></w:r></w:del>'
                f'<w:r><w:tab/><w:t>this</w:t><w:br/><w:t>line</w:t></w:r></w:p>')
        text = extract_docx_chapters(make_docx(body), filename="r.docx")[0][1]
        self.assertNotIn("REMOVED", text)
        self.assertEqual(text, "Keep this\nline")

    def test_table_rendered_as_markdown(self):
        tbl = ('<w:tbl><w:tr><w:tc>' + _para("Name") + '</w:tc><w:tc>' + _para("Age") + '</w:tc></w:tr>'
               '<w:tr><w:tc>' + _para("Ann") + '</w:tc><w:tc>' + _para("30") + '</w:tc></w:tr></w:tbl>')
        text = extract_docx_chapters(make_docx(tbl), filename="t.docx")[0][1]
        self.assertEqual(text, "| Name | Age |\n| --- | --- |\n| Ann | 30 |")

    def test_invalid_docx_raises(self):
        with self.assertRaises(ValueError):
            extract_docx_chapters(b"not a zip", filename="bad.docx")

    def test_load_document_chapters_routes_docx(self):
        data = make_docx(_para("Routed."))
        self.assertEqual(load_document_chapters(None, filename="a.docx", raw_bytes=data), [("a", "Routed.")])


class TestSubtitleExporter(unittest.TestCase):
    def test_timestamp_format(self):
        self.assertEqual(format_srt_timestamp(0), "00:00:00,000")
        self.assertEqual(format_srt_timestamp(3661.2346), "01:01:01,235")
        self.assertEqual(format_srt_timestamp(-5), "00:00:00,000")

    def test_wrap_balances_two_lines(self):
        wrapped = wrap_cue_text("The quick brown fox jumps over the lazy dog near the riverbank today")
        lines = wrapped.split("\n")
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(len(l) <= 42 for l in lines))
        self.assertEqual(wrap_cue_text("Short line"), "Short line")

    def _timings(self, words, step=0.3):
        return [{"word": w, "start_time": i * step, "end_time": (i + 1) * step} for i, w in enumerate(words)]

    def test_cues_break_at_sentence_end(self):
        cues = group_word_timings_into_cues(self._timings("Hello there. How are you?".split()))
        self.assertEqual([c["text"] for c in cues], ["Hello there.", "How are you?"])
        self.assertAlmostEqual(cues[1]["start_time"], 0.6)

    def test_cues_respect_max_words(self):
        cues = group_word_timings_into_cues(self._timings(["word"] * 30), max_words_per_cue=10)
        self.assertEqual(len(cues), 3)

    def test_generate_srt_document(self):
        srt = generate_srt_from_word_timings(self._timings("Hello there. Bye.".split()))
        self.assertEqual(srt, "1\n00:00:00,000 --> 00:00:00,600\nHello there.\n\n"
                              "2\n00:00:00,600 --> 00:00:00,900\nBye.\n")

    def test_fallback_timings_from_text(self):
        timings = synthesize_fallback_word_timings("one two three", 3.0)
        self.assertEqual(len(timings), 3)
        self.assertAlmostEqual(timings[-1]["end_time"], 3.0)
        self.assertTrue(generate_srt_from_word_timings([], fallback_text="Hi.", fallback_duration=1.0))
        self.assertEqual(generate_srt_from_word_timings([]), "")

    def test_sidecar_path(self):
        self.assertEqual(derive_srt_sidecar_path("/a/b/Talk.mp3"), "/a/b/Talk.srt")
        self.assertEqual(derive_srt_sidecar_path("/a/b/Talk.srt"), "/a/b/Talk.srt")


class TestReaderSaveAudioSrt(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.wav = os.path.join(self.tmpdir.name, "src.wav")
        with wave.open(self.wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(1000)
            wf.writeframes(struct.pack("<h", 0) * 2000)
        self.reader = Reader.__new__(Reader)
        self.reader.temp_path = self.wav
        self.reader.original_text = "Hello world."
        self.reader.word_timings = [
            {"word": "Hello", "start_time": 0.0, "end_time": 0.8},
            {"word": "world.", "start_time": 0.8, "end_time": 2.0},
        ]
        self.reader._synthesized_duration = 2.0
        self.reader.window = None

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_wav_with_srt_sidecar(self):
        dest = os.path.join(self.tmpdir.name, "out.wav")
        self.reader.save_audio_file(dest, export_srt=True)
        self.assertTrue(os.path.isfile(dest))
        with open(os.path.join(self.tmpdir.name, "out.srt"), encoding="utf-8") as f:
            self.assertIn("00:00:00,000 --> 00:00:02,000\nHello world.", f.read())

    def test_wav_without_srt_by_default(self):
        dest = os.path.join(self.tmpdir.name, "plain.wav")
        self.reader.save_audio_file(dest)
        self.assertFalse(os.path.exists(os.path.join(self.tmpdir.name, "plain.srt")))

    def test_window_preference_enables_sidecar(self):
        self.reader.window = MagicMock(export_srt_subtitles=True)
        dest = os.path.join(self.tmpdir.name, "pref.wav")
        self.reader.save_audio_file(dest)
        self.assertTrue(os.path.isfile(os.path.join(self.tmpdir.name, "pref.srt")))

    def test_direct_srt_export_only(self):
        dest = os.path.join(self.tmpdir.name, "captions.srt")
        self.reader.save_audio_file(Gio.File.new_for_path(dest))
        self.assertTrue(os.path.isfile(dest))
        self.assertEqual(sorted(os.listdir(self.tmpdir.name)), ["captions.srt", "src.wav"])

    def test_direct_srt_uses_fallback_when_no_timings(self):
        self.reader.word_timings = []
        dest = os.path.join(self.tmpdir.name, "fb.srt")
        self.reader.save_audio_file(dest)
        with open(dest, encoding="utf-8") as f:
            self.assertIn("Hello world.", f.read())


ARTICLE_HTML = """<!doctype html><html><head>
<title>How Rivers Shape Valleys | Example News</title>
<meta property="og:site_name" content="Example News">
<meta property="og:title" content="How Rivers Shape Valleys">
<script>var tracking = 'should never appear';</script>
<style>.x{color:red}</style>
</head><body>
<nav><a href="/">Home</a><a href="/world">World</a><a href="/tech">Tech</a></nav>
<div class="cookie-banner">We use cookies to improve your experience. Accept all cookies.</div>
<header class="masthead"><a href="/">Example News</a></header>
<main><article class="article-body">
<h1>How Rivers Shape Valleys</h1>
<p>Rivers carve valleys over thousands of years, slowly eroding rock and carrying sediment downstream to the sea.</p>
<p>Geologists measure this process, which depends on climate, rock hardness, and the steepness of the land.</p>
<h2>Meanders</h2>
<p>As a river matures, it begins to meander, forming wide loops across its floodplain and leaving oxbow lakes behind.</p>
<table><tr><th>River</th><th>Length</th></tr><tr><td>Nile</td><td>6650 km</td></tr></table>
</article></main>
<aside class="sidebar"><p>Related: Ten amazing waterfalls you must see before you die, click here now.</p></aside>
<section class="comments"><p>First comment! This article is great and I loved reading every single word of it.</p></section>
<footer>Copyright Example News 2026. All rights reserved worldwide by the company.</footer>
</body></html>"""


class TestWebArticleImporter(unittest.TestCase):
    def test_url_classification(self):
        self.assertTrue(is_wikipedia_url("https://en.wikipedia.org/wiki/Cat"))
        self.assertFalse(is_generic_web_url("https://en.wikipedia.org/wiki/Cat"))
        self.assertTrue(is_generic_web_url("https://example.com/news/story"))
        self.assertFalse(is_generic_web_url("Quantum computing"))
        self.assertFalse(is_wikipedia_url("https://notwikipedia.org.evil.com/x"))

    def test_normalize_url(self):
        self.assertEqual(normalize_web_url("www.example.com/a#frag"), "https://www.example.com/a")
        with self.assertRaises(ValueError):
            normalize_web_url("ftp://example.com/file")
        with self.assertRaises(ValueError):
            normalize_web_url("just some words")

    def _assert_clean(self, article):
        self.assertEqual(article.title, "How Rivers Shape Valleys")
        self.assertIn("Rivers carve valleys", article.text)
        self.assertIn("oxbow lakes", article.text)
        for noise in ("should never appear", "cookies", "waterfalls", "First comment", "Copyright", "World"):
            self.assertNotIn(noise, article.text)

    def test_bs4_extraction_strips_boilerplate(self):
        if not wai.BS4_AVAILABLE:
            self.skipTest("BeautifulSoup not available")
        article = extract_web_article_from_html(ARTICLE_HTML, "https://example.com/rivers")
        self._assert_clean(article)
        self.assertEqual(article.site_name, "Example News")
        self.assertIn("| River | Length |", article.text)
        self.assertTrue(article.text.startswith("Rivers carve valleys"))

    def test_stdlib_fallback_parity(self):
        with patch.object(wai, "BS4_AVAILABLE", False):
            article = extract_web_article_from_html(ARTICLE_HTML, "https://example.com/rivers")
        self._assert_clean(article)

    def test_empty_and_bot_gate_errors(self):
        with self.assertRaises(ValueError):
            extract_web_article_from_html("   ")
        with self.assertRaises(ValueError):
            extract_web_article_from_html("<html><body><p>Verify you are human</p></body></html>")

    def test_fetch_web_article_uses_downloader(self):
        with patch.object(wai, "_download_web_html", return_value=(ARTICLE_HTML, "https://example.com/r")) as dl:
            article = wai.fetch_web_article("https://example.com/r")
        dl.assert_called_once()
        self.assertEqual(article.url, "https://example.com/r")


class TestWindowIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()

    def setUp(self):
        self.window = ReadAloudWindow()

    def test_actions_registered(self):
        self.assertIsNotNone(self.window.lookup_action("import-web-url"))
        self.assertIsNotNone(self.window.lookup_action("export-subtitles"))

    def test_export_subtitles_toggle(self):
        self.window.set_export_srt_subtitles(True)
        self.assertTrue(self.window.export_srt_subtitles)
        self.assertTrue(self.window.lookup_action("export-subtitles").get_state().get_boolean())
        self.assertTrue(self.window.default_settings["export_srt_subtitles"])
        self.window.lookup_action("export-subtitles").change_state(GLib.Variant.new_boolean(False))
        self.assertFalse(self.window.export_srt_subtitles)

    def test_wikipedia_import_routes_generic_urls(self):
        with patch.object(self.window, "_start_web_article_import") as web:
            self.window._start_wikipedia_import("https://example.com/story", False, 0)
        web.assert_called_once_with("https://example.com/story")

    def test_web_url_dialog_triggers_import(self):
        with patch.object(Adw.AlertDialog, "present"):
            dialog = self.window.on_import_web_url_action()
        self.assertEqual(dialog.get_heading(), "Import Web Article")
        with patch.object(self.window, "_start_web_article_import") as start:
            dialog._entry.set_text("https://example.com/a")
            dialog.emit("response", "import")
        start.assert_called_once_with("https://example.com/a")

    def test_populate_web_article_into_tab(self):
        art = wai.WebArticle("Rivers", "Rivers carve valleys.", "https://example.com")
        self.window._populate_wikipedia_tabs([art])
        page = self.window.tab_view.get_selected_page()
        self.assertEqual(page.get_title(), "Rivers")
        self.assertEqual(self.window._get_text_for_page(page).strip(), "Rivers carve valleys.")

    def test_docx_drop_prompts_import(self):
        data = make_docx(_para("Dropped Word body text."))
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            f.write(data)
            path = f.name
        try:
            with patch.object(self.window, "_alert_incompatible_files") as alert, \
                 patch.object(self.window, "_prompt_empty_tab_import") as prompt:
                ret = self.window._on_files_dropped(None, [Gio.File.new_for_path(path)], 0, 0)
            self.assertTrue(ret)
            alert.assert_not_called()
            items = prompt.call_args[0][0]
            self.assertEqual(items[0][1], "Dropped Word body text.")
        finally:
            os.unlink(path)

    def test_open_file_complete_docx(self):
        data = make_docx(_para("Opened via dialog."))
        gfile = MagicMock()
        gfile.get_basename.return_value = "Opened.docx"
        gfile.load_contents_finish.return_value = (True, data, None)
        self.window.open_file_complete(gfile, None)
        page = self.window.tab_view.get_selected_page()
        self.assertEqual(page.get_title(), "Opened")
        self.assertIn("Opened via dialog.", self.window._get_text_for_page(page))


if __name__ == "__main__":
    unittest.main()
