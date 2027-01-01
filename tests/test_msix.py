"""The Microsoft Store (MSIX) build: package layout (.github/scripts/make_msix.py) and the app's Store-build behavior."""
import importlib.util
import os
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import appx  # noqa: E402
import settings  # noqa: E402
import updates  # noqa: E402

_spec = importlib.util.spec_from_file_location("make_msix", ROOT / ".github" / "scripts" / "make_msix.py")
mm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mm)

PFN = "12345Example.Timestampede_abcdefghjkmnp"


class VersionTests(unittest.TestCase):
    def test_maps_to_1_x_y_0(self):
        self.assertEqual(mm.msix_version("0.13.0"), "1.13.0.0")
        self.assertEqual(mm.msix_version("0.14.2"), "1.14.2.0")

    def test_follows_version_py(self):
        import version

        self.assertRegex(mm.msix_version(version.APP_VERSION), r"^1\.\d+\.\d+\.0$")

    def test_refuses_what_it_cant_map(self):
        for bad in ("1.0.0", "0.13", "0.13.0.1", "0.x.0", "0.70000.0"):
            with self.assertRaises(ValueError):
                mm.msix_version(bad)


class IdentityTests(unittest.TestCase):
    def test_good_identity(self):
        self.assertEqual(mm.check_identity("12345Example.Timestampede", "CN=ABCD-1234", "Example"), [])

    def test_the_store_identity_is_valid(self):
        self.assertEqual(mm.check_identity(mm.IDENTITY_NAME, mm.IDENTITY_PUBLISHER, mm.PUBLISHER_DISPLAY_NAME), [])
        self.assertEqual(mm.IDENTITY_NAME, "Ardiberen.Timestampede")
        self.assertEqual(mm.IDENTITY_PUBLISHER, "CN=D52EE124-07B4-48F9-89A1-F7A04FD1FF8D")
        self.assertEqual(mm.PUBLISHER_DISPLAY_NAME, "Ardiberen")

    def test_bad_identity(self):
        self.assertEqual(len(mm.check_identity("x", "ABCD", " ")), 3)

    def test_manifest_is_valid_xml_with_the_identity(self):
        text = mm.manifest("1.13.0.0", "12345Example.Timestampede", 'CN=A "B", O=C', "Tom & Jerry <Apps>")
        doc = xml.dom.minidom.parseString(text.encode("utf-8"))
        ident = doc.getElementsByTagName("Identity")[0]
        self.assertEqual(ident.getAttribute("Publisher"), 'CN=A "B", O=C')
        self.assertEqual(ident.getAttribute("Version"), "1.13.0.0")
        self.assertEqual(doc.getElementsByTagName("PublisherDisplayName")[0].firstChild.data, "Tom & Jerry <Apps>")
        app = doc.getElementsByTagName("Application")[0]
        self.assertEqual(app.getAttribute("Executable"), "Timestampede.exe")
        self.assertEqual(app.getAttribute("EntryPoint"), "Windows.FullTrustApplication")


class LayoutTests(unittest.TestCase):
    def test_layout_has_app_manifest_and_every_logo_the_manifest_names(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "app" / "_internal").mkdir(parents=True)
            (d / "app" / "Timestampede.exe").write_bytes(b"MZ")
            mm.build(d / "app", d / "layout", d / "pri", "1.13.0.0", mm.IDENTITY_NAME, mm.IDENTITY_PUBLISHER, mm.PUBLISHER_DISPLAY_NAME)
            self.assertTrue((d / "layout" / "Timestampede.exe").is_file())
            self.assertTrue((d / "layout" / "_internal").is_dir())
            text = (d / "layout" / "AppxManifest.xml").read_text(encoding="utf-8")
            for ref in ("Assets\\StoreLogo.png", "Assets\\Square150x150Logo.png", "Assets\\Square44x44Logo.png",
                        "Assets\\Wide310x150Logo.png"):
                self.assertIn(ref, text)
                self.assertTrue((d / "layout" / ref.replace("\\", "/")).is_file(), ref)
            self.assertTrue((d / "layout" / "Assets" / "Square44x44Logo.targetsize-24_altform-unplated.png").is_file())
            self.assertEqual(sorted(p.name for p in (d / "pri" / "Assets").iterdir()),
                             sorted(p.name for p in (d / "layout" / "Assets").iterdir()))

    def test_small_logos_use_the_simpler_drawing(self):
        try:
            from PIL import Image, ImageChops
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as d:
            mm.make_logos(Path(d))
            tile = Image.open(Path(d) / "Square44x44Logo.targetsize-24_altform-unplated.png").convert("RGBA")
            small = Image.open(mm.ICON_SMALL).convert("RGBA").resize((24, 24), Image.LANCZOS)
            self.assertIsNone(ImageChops.difference(tile, small).getbbox())

    def test_icon_files_and_ico_sizes(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        self.assertEqual(Image.open(ROOT / "assets" / "icon.png").size, (512, 512))
        self.assertEqual(Image.open(ROOT / "assets" / "icon-small.png").size, (256, 256))
        ico = Image.open(ROOT / "assets" / "icon.ico")
        self.assertEqual(sorted(ico.info["sizes"]), [(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])

    def test_refuses_without_the_exe(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            mm.build(Path(d), Path(d) / "layout", Path(d) / "pri", "1.13.0.0", mm.IDENTITY_NAME, mm.IDENTITY_PUBLISHER, mm.PUBLISHER_DISPLAY_NAME)


class StoreBuildBehaviorTests(unittest.TestCase):
    def tearDown(self):
        appx.package_family_name.cache_clear()

    def test_not_packaged_here(self):
        appx.package_family_name.cache_clear()
        self.assertFalse(appx.is_packaged())
        self.assertIsNone(appx.roaming_dir())

    def test_packaged_copy_keeps_its_files_in_the_package_folder(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(appx, "package_family_name", return_value=PFN), \
                mock.patch.dict(os.environ, {"LOCALAPPDATA": d}):
            p = settings.app_dir()
            self.assertEqual(p, Path(d) / "Packages" / PFN / "LocalCache" / "Roaming" / settings.APP_DIR_NAME)
            self.assertTrue(p.is_dir())

    def test_no_update_check_in_the_store_build(self):
        repo = "ardiberen/Timestampede"
        self.assertTrue(updates.checks_enabled(repo))
        self.assertFalse(updates.checks_enabled(""))
        with mock.patch.object(appx, "package_family_name", return_value=PFN):
            self.assertFalse(updates.checks_enabled(repo))
            self.assertTrue(updates.repo_ok(repo))  # the Help button still works


class ReportThisResultTests(unittest.TestCase):
    """Store policy 11.16: a way to report AI-made content to the developer."""
    ARGS = ("Pick Your Topic - Dec 8 [dQw4w9WgXcQ].txt", "dQw4w9WgXcQ", "0.14.0", True)

    def test_body_says_which_result_stream_and_version(self):
        body = updates.report_body(*self.ARGS)
        self.assertTrue(body.startswith("What's wrong"))
        self.assertIn("Result: Pick Your Topic - Dec 8 [dQw4w9WgXcQ].txt", body)
        self.assertIn("Stream: https://www.youtube.com/watch?v=dQw4w9WgXcQ", body)
        self.assertIn("Timestampede 0.14.0 (Microsoft Store)", body)
        self.assertIn("(GitHub download)", updates.report_body("x.txt", "", "0.14.0", False))
        self.assertNotIn("Stream:", updates.report_body("x.txt", "", "0.14.0", False))

    def test_email_link(self):
        from urllib.parse import parse_qs, urlsplit

        url = updates.report_mailto(*self.ARGS)
        self.assertTrue(url.startswith("mailto:" + updates.SUPPORT_EMAIL + "?"))
        q = parse_qs(urlsplit(url).query)
        self.assertEqual(q["body"][0], updates.report_body(*self.ARGS))
        self.assertTrue(q["subject"][0].startswith("Report a result: Pick Your Topic"))
        self.assertNotIn(" ", url)

    def test_github_issue_link(self):
        url = updates.report_issue_url("ardiberen/Timestampede", *self.ARGS)
        self.assertTrue(url.startswith("https://github.com/ardiberen/Timestampede/issues/new?title="))
        self.assertEqual(updates.report_issue_url("", *self.ARGS), "")  # local builds: email only

    def test_support_email_matches_the_readme(self):
        self.assertIn(updates.SUPPORT_EMAIL, (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
