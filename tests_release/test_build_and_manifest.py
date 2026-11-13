import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

from release_tools import lib
from tests_release.common import ASSET_ID, COMMIT, RELEASE_ID, TAG, ReleaseCase, commit, git, make_draft

GOLDEN = "sha256:02d730b0390f8d2b482bfd30afa09fe1620841d4786b29efc226daf4c9ea4a5b"
SCHEMA_SHA256 = "dbca7408c2941a01e9c1af11d33d4de56bec5ff6ff68b1d132f0150c694ff140"


class BuildZipTests(ReleaseCase):
    def test_deterministic_and_layout(self):
        self.assertEqual(lib.build_zip(self.root), self.zip)
        with zipfile.ZipFile(io.BytesIO(self.zip)) as archive:
            names = archive.namelist()
            self.assertEqual(names, sorted(names))
            self.assertIn("manifest.json", names)
            self.assertTrue(all(i.compress_type == zipfile.ZIP_STORED for i in archive.infolist()))
            self.assertTrue(all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in archive.infolist()))
            self.assertFalse(any(n.startswith(("custom_components", "/")) for n in names))

    def test_pycache_is_excluded_and_changes_nothing(self):
        cache = self.root / lib.INTEGRATION_DIR / "__pycache__"
        cache.mkdir()
        (cache / "x.cpython-312.pyc").write_bytes(b"\0\1")
        commit(self.root)
        self.assertEqual(lib.build_zip(self.root), self.zip)

    def test_untracked_and_ignored_files_never_enter_the_zip(self):
        (self.root / lib.INTEGRATION_DIR / ".env").write_text("TOKEN=1")
        (self.root / lib.INTEGRATION_DIR / "debug.txt").write_text("tracking 123")
        self.assertEqual(lib.build_zip(self.root), self.zip)

    def test_uncommitted_edit_does_not_change_the_zip(self):
        (self.root / lib.INTEGRATION_DIR / "__init__.py").write_text("DOMAIN = 'changed'\n")
        self.assertEqual(lib.build_zip(self.root), self.zip)

    def test_rev_selects_committed_content_and_commit_is_checked(self):
        first = lib.resolve_commit(self.root, "HEAD")
        (self.root / lib.INTEGRATION_DIR / "__init__.py").write_text("DOMAIN = 'new'\n")
        commit(self.root)
        self.assertEqual(lib.build_zip(self.root, first), self.zip)
        self.assertNotEqual(lib.build_zip(self.root, "HEAD"), self.zip)
        with self.assertRaises(lib.ReleaseError):
            lib.build_zip(self.root, "HEAD", expect_commit=first)
        for bad in ("--output=x", "nope", ""):
            with self.subTest(rev=bad), self.assertRaises(lib.ReleaseError):
                lib.build_zip(self.root, bad)

    def test_forbidden_file_names_rejected(self):
        for name in (".env", ".env.local", "secrets.yaml", "key.pem", "a.key", "x.bak", ".DS_Store", "x.swp"):
            path = self.root / lib.INTEGRATION_DIR / name
            path.write_text("x")
            commit(self.root)
            with self.subTest(name=name), self.assertRaises(lib.ReleaseError):
                lib.build_zip(self.root)
            path.unlink()
            commit(self.root)

    def test_golden_digest_pins_zip_determinism(self):
        # Pins zipfile/layout behaviour: a change must be a conscious one.
        self.assertEqual(self.digest, GOLDEN)

    def test_real_repository_tree_builds_cleanly(self):
        real = Path(__file__).resolve().parents[1]
        data = lib.build_zip(real, "HEAD")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
        self.assertIn("manifest.json", names)
        self.assertGreater(len(names), 10)
        self.assertFalse([n for n in names if n.endswith((".pyc", ".pem", ".key")) or "__pycache__" in n])

    def test_schema_copy_is_pinned(self):
        digest = hashlib.sha256(lib.SCHEMA_PATH.read_bytes()).hexdigest()
        self.assertEqual(digest, SCHEMA_SHA256)

    def test_symlink_rejected(self):
        os.symlink("manifest.json", self.root / lib.INTEGRATION_DIR / "link.json")
        commit(self.root)
        with self.assertRaises(lib.ReleaseError):
            lib.build_zip(self.root)

    def test_credential_like_content_rejected(self):
        for secret in (b"-----BEGIN PRIVATE KEY-----", b"ghp_" + b"A" * 36,
                       b"github_pat_" + b"B" * 40, b"AKIA" + b"C" * 16):
            path = self.root / lib.INTEGRATION_DIR / "leak.txt"
            path.write_bytes(b"x " + secret)
            commit(self.root)
            with self.subTest(secret=secret[:8]), self.assertRaises(lib.ReleaseError):
                lib.build_zip(self.root)
            path.unlink()
            commit(self.root)

    def test_extra_secret_shapes(self):
        for secret in (b"AIza" + b"D" * 35, b"https://hooks.slack.com/services/T000/B000/" + b"x" * 24):
            path = self.root / lib.INTEGRATION_DIR / "leak.txt"
            path.write_bytes(secret)
            commit(self.root)
            with self.subTest(secret=secret[:8]), self.assertRaises(lib.ReleaseError):
                lib.build_zip(self.root)
            path.unlink()
            commit(self.root)

    def test_limits(self):
        big = self.root / lib.INTEGRATION_DIR / "big.bin"
        big.write_bytes(b"0" * (lib.MAX_FILE_BYTES + 1))
        commit(self.root)
        with self.assertRaises(lib.ReleaseError):
            lib.build_zip(self.root)
        big.unlink()
        for index in range(lib.MAX_FILES):
            (self.root / lib.INTEGRATION_DIR / f"f{index}.txt").write_text("x")
        commit(self.root)
        with self.assertRaises(lib.ReleaseError):
            lib.build_zip(self.root)

    def test_missing_directory_or_manifest(self):
        (self.root / lib.INTEGRATION_DIR / "manifest.json").unlink()
        commit(self.root)
        with self.assertRaises(lib.ReleaseError):
            lib.build_zip(self.root)


class TagTests(ReleaseCase):
    def test_tag_must_match_version(self):
        self.assertEqual(lib.check_tag(TAG, self.root), "1.2.3")
        for bad in ("v1.2.4", "1.2.3", "v1.2", "v01.2.3", "v1.2.3+build", "v1.2.3-rc1", "V1.2.3", "v1.2.3\n", ""):
            with self.subTest(tag=bad), self.assertRaises(lib.ReleaseError):
                lib.check_tag(bad, self.root)

    def test_const_version_must_match_manifest_and_tag(self):
        const = self.root / lib.INTEGRATION_DIR / "const.py"
        self.assertEqual(lib.const_version(self.root), "1.2.3")
        for label, text in {
            "other version": 'VERSION = "1.2.4"\n',
            "missing": 'DOMAIN = "spotify_flex"\n',
            "defined twice": 'VERSION = "1.2.3"\nVERSION = "1.2.3"\n',
            "only in a comment": '# VERSION = "1.2.3"\n',
            "indented": 'if True:\n    VERSION = "1.2.3"\n',
            "single quotes": "VERSION = '1.2.3'\n",
        }.items():
            const.write_text(text)
            with self.subTest(label), self.assertRaises(lib.ReleaseError):
                lib.check_tag(TAG, self.root)
        const.unlink()
        with self.assertRaises(lib.ReleaseError):
            lib.check_tag(TAG, self.root)

    def test_real_repository_versions_agree(self):
        real = Path(__file__).resolve().parents[1]
        self.assertEqual(lib.const_version(real), lib.integration_version(real))
        self.assertRegex(lib.min_ha_version(real), r"^[0-9]{4}\.[0-9]{1,2}\.[0-9]+$")


class DraftTests(ReleaseCase):
    def check(self, draft=None, payload=None, **over):
        args = dict(tag=TAG, source_commit=COMMIT, release_id=RELEASE_ID, asset_id=ASSET_ID)
        args.update(over)
        return lib.check_draft(draft or self.draft, payload if payload is not None else self.zip, **args)

    def test_happy_path(self):
        self.assertEqual(self.check(), self.digest)

    def test_draft_mismatches(self):
        asset = self.draft["assets"][0]
        cases = {
            "id": make_draft(self.zip, id=1),
            "tag": make_draft(self.zip, tag_name="v1.2.4"),
            "commit": make_draft(self.zip, target_commitish="b" * 40),
            "published": make_draft(self.zip, draft=False),
            "prerelease": make_draft(self.zip, prerelease=True),
            "no assets": make_draft(self.zip, assets=[]),
            "two assets": make_draft(self.zip, assets=[asset, dict(asset, id=9)]),
            "asset id": make_draft(self.zip, assets=[dict(asset, id=ASSET_ID + 1)]),
            "asset name": make_draft(self.zip, assets=[dict(asset, name="other.zip")]),
            "asset state": make_draft(self.zip, assets=[dict(asset, state="starter")]),
            "size": make_draft(self.zip, assets=[dict(asset, size=asset["size"] + 1)]),
            "digest": make_draft(self.zip, assets=[dict(asset, digest="sha256:" + "0" * 64)]),
            "missing digest": make_draft(self.zip, assets=[{k: v for k, v in asset.items() if k != "digest"}]),
            "bool id": make_draft(self.zip, id=True),
        }
        for label, draft in cases.items():
            with self.subTest(label), self.assertRaises(lib.ReleaseError):
                self.check(draft)

    def test_target_commitish_accepts_sha_or_default_branch_only(self):
        self.assertEqual(self.check(make_draft(self.zip, target_commitish="main")), self.digest)
        for bad in ("develop", "refs/heads/main", "Main", "b" * 40, "", None, 5):
            with self.subTest(target=bad), self.assertRaises(lib.ReleaseError):
                self.check(make_draft(self.zip, target_commitish=bad))

    def test_rebuilt_zip_must_equal_asset(self):
        with self.assertRaises(lib.ReleaseError):
            self.check(payload=self.zip + b"x")

    def test_bad_identifiers(self):
        for over in ({"tag": "v1"}, {"source_commit": "ABC"}, {"release_id": True},
                     {"asset_id": 0}, {"release_id": 10 ** 16}):
            with self.subTest(over=over), self.assertRaises(lib.ReleaseError):
                self.check(**over)


class ManifestTests(ReleaseCase):
    def test_manifest_content(self):
        raw = self.manifest()
        doc = json.loads(raw)
        self.assertEqual(doc["target"], "ha_integration")
        self.assertEqual(doc["version"], "1.2.3")
        self.assertEqual(doc["project_id"], "spotify-flex")
        self.assertEqual(doc["source_repository"], "fab242/spotify-flex")
        self.assertEqual(doc["source_commit"], COMMIT)
        self.assertEqual(doc["artifact"], {"type": "release_asset", "asset_id": ASSET_ID,
                                           "filename": "spotify-flex-1.2.3.zip", "digest": self.digest})
        self.assertEqual(doc["signature"], {"type": "sigstore_bundle", "artifact": lib.BUNDLE_NAME})
        self.assertEqual(doc["compatibility"], {"min_ha_version": "2026.6.0"})
        self.assertEqual(doc["activation"], {"restart_required": True, "reload_required": False})
        self.assertEqual(doc["rollback"], {"supported": False, "requires_backup": True})
        self.assertTrue(raw.endswith(b"\n"))
        self.assertEqual(self.manifest(), raw)  # canonical and stable

    def test_manifest_is_schema_valid_and_schema_is_enforced(self):
        lib.validate_schema(json.loads(self.manifest()))
        broken = json.loads(self.manifest())
        broken["target"] = "ha_nothing"
        with self.assertRaises(lib.ReleaseError):
            lib.validate_schema(broken)

    def test_version_tag_mismatch_blocks_manifest(self):
        (self.root / lib.INTEGRATION_DIR / "manifest.json").write_text('{"version": "1.2.4"}')
        with self.assertRaises(lib.ReleaseError):
            self.manifest()

    def test_bad_hacs_version_blocks_manifest(self):
        (self.root / "hacs.json").write_text('{"homeassistant": "latest"}')
        with self.assertRaises(lib.ReleaseError):
            self.manifest()

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(lib.ReleaseError):
            lib.load_json(b'{"a": 1, "a": 2}')
        with self.assertRaises(lib.ReleaseError):
            lib.load_json(b'{"a": NaN}')
