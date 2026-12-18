import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path


PACKAGE_MODULE_PATH = Path(__file__).with_name("build_vpm_package.py")
PACKAGE_SPEC = importlib.util.spec_from_file_location(
    "build_vpm_package",
    PACKAGE_MODULE_PATH,
)
BUILD_VPM_PACKAGE = importlib.util.module_from_spec(PACKAGE_SPEC)
PACKAGE_SPEC.loader.exec_module(BUILD_VPM_PACKAGE)


class BuildVpmPackageTests(unittest.TestCase):
    def test_package_builder_excludes_mirror_files_and_supplements_manifest(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source"
            output = root / "output"
            (source / ".github").mkdir(parents=True)
            (source / "website").mkdir()
            (source / "website/banner.png").write_bytes(b"image")
            (source / "Editor").mkdir()
            (source / ".github" / "workflow.yml").write_text("mirror only")
            (source / "Editor" / "tool.cs").write_text("package file")
            (source / "MIRROR.md").write_text("mirror only")
            (source / "source.json").write_text("{}")
            (source / "package.json").write_text(
                json.dumps(
                    {
                        "name": "s-ilent.filamented",
                        "displayName": "Filamented",
                        "version": "1.4.0",
                        "description": "Upstream English description",
                        "localizations": {
                            "ja-JP": {"displayName": "Filamented"},
                        },
                    }
                )
            )

            metadata = BUILD_VPM_PACKAGE.build_archive(
                source,
                output,
                "VRCLearn/filamented",
                {
                    "name": "Silent",
                    "email": "silent@example.invalid",
                    "url": "https://example.invalid/silent",
                },
            )

            with zipfile.ZipFile(metadata["archive_path"]) as archive:
                names = archive.namelist()
                manifest = json.loads(archive.read("package.json"))

            self.assertIn("Editor/tool.cs", names)
            self.assertNotIn(".github/workflow.yml", names)
            self.assertNotIn("MIRROR.md", names)
            self.assertNotIn("source.json", names)
            self.assertNotIn("website/banner.png", names)
            self.assertEqual("Apache-2.0", manifest["license"])
            self.assertEqual("Silent", manifest["author"]["name"])
            self.assertEqual("Upstream English description", manifest["description"])
            localizations = manifest["localizations"]
            self.assertEqual({"zh-CN", "zh-TW", "ja-JP", "ko-KR"}, set(localizations))
            self.assertTrue(all(entry["description"] for entry in localizations.values()))
            self.assertIn("shader", manifest["keywords"])
            self.assertEqual("https://github.com/VRCLearn/filamented#readme", manifest["documentationUrl"])
            self.assertTrue(manifest["licensesUrl"].endswith("/blob/master/LICENSE.md"))
            self.assertTrue(manifest["changelogUrl"].endswith("/releases/tag/1.4.0"))
            self.assertTrue(localizations["zh-CN"]["description"])
            self.assertTrue(localizations["ja-JP"]["description"])
            self.assertEqual("Filamented", localizations["ja-JP"]["displayName"])
            self.assertEqual(manifest, json.loads(Path(metadata["manifest_path"]).read_bytes()))
            self.assertEqual("s-ilent.filamented", metadata["package_name"])
            self.assertEqual(
                "s-ilent.filamented-1.4.0.unitypackage",
                metadata["unitypackage_name"],
            )
            self.assertEqual(
                "https://github.com/VRCLearn/filamented/releases/download/"
                "1.4.0/s-ilent.filamented-1.4.0.zip",
                manifest["url"],
            )
            self.assertEqual(output / "package.json", Path(metadata["manifest_path"]))
