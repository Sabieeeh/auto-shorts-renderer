import importlib
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

from audio_utils import prepare_vo


def _load_download_project_assets():
    def stub_module(name, package=False, **attributes):
        module = types.ModuleType(name)
        if package:
            module.__path__ = []
        for key, value in attributes.items():
            setattr(module, key, value)
        return module

    stubs = {
        "httplib2": stub_module("httplib2", HttpLib2Error=Exception),
        "google": stub_module("google", package=True),
        "google.oauth2": stub_module("google.oauth2", package=True),
        "google.oauth2.credentials": stub_module(
            "google.oauth2.credentials", Credentials=object
        ),
        "google.oauth2.service_account": stub_module(
            "google.oauth2.service_account", Credentials=object
        ),
        "google.auth": stub_module("google.auth", package=True),
        "google.auth.transport": stub_module("google.auth.transport", package=True),
        "google.auth.transport.requests": stub_module(
            "google.auth.transport.requests", Request=object
        ),
        "google.auth.exceptions": stub_module(
            "google.auth.exceptions", TransportError=Exception
        ),
        "googleapiclient": stub_module("googleapiclient", package=True),
        "googleapiclient.discovery": stub_module(
            "googleapiclient.discovery", build=lambda *args, **kwargs: None
        ),
        "googleapiclient.errors": stub_module(
            "googleapiclient.errors", HttpError=Exception
        ),
        "googleapiclient.http": stub_module(
            "googleapiclient.http", MediaFileUpload=object,
            MediaIoBaseDownload=object,
        ),
    }
    previous = sys.modules.pop("drive_helper", None)
    try:
        with patch.dict(sys.modules, stubs):
            module = importlib.import_module("drive_helper")
            return module
    finally:
        sys.modules.pop("drive_helper", None)
        if previous is not None:
            sys.modules["drive_helper"] = previous


class ProjectVoTimingTests(unittest.TestCase):
    def test_roto_uses_source_audio_even_when_trimmed_cache_exists(self):
        with tempfile.TemporaryDirectory() as proj_dir, tempfile.TemporaryDirectory() as work_dir:
            source = os.path.join(proj_dir, "vo.mp3")
            roto = os.path.join(proj_dir, "roto_fg.webm")
            cached = os.path.join(work_dir, "VO_padat.wav")
            for path in (source, roto, cached):
                with open(path, "wb"):
                    pass

            with patch("audio_utils.tighten_vo") as tighten:
                result = prepare_vo(source, work_dir, proj_dir, cached_path=cached)

        self.assertEqual(result, source)
        tighten.assert_not_called()

    def test_project_without_roto_reuses_existing_trimmed_cache(self):
        with tempfile.TemporaryDirectory() as proj_dir, tempfile.TemporaryDirectory() as work_dir:
            source = os.path.join(proj_dir, "vo.mp3")
            cached = os.path.join(work_dir, "VO_padat.wav")
            for path in (source, cached):
                with open(path, "wb"):
                    pass

            with patch("audio_utils.tighten_vo") as tighten:
                result = prepare_vo(source, work_dir, proj_dir, cached_path=cached)

        self.assertEqual(result, cached)
        tighten.assert_not_called()

    def test_project_without_roto_keeps_legacy_silence_trimming(self):
        with tempfile.TemporaryDirectory() as proj_dir, tempfile.TemporaryDirectory() as work_dir:
            source = os.path.join(proj_dir, "vo.mp3")
            with open(source, "wb"):
                pass

            with patch("audio_utils.tighten_vo", return_value="trimmed.wav") as tighten:
                result = prepare_vo(source, work_dir, proj_dir)

        self.assertEqual(result, "trimmed.wav")
        tighten.assert_called_once_with(source, work_dir)

    def test_project_download_includes_roto_webm(self):
        roto_item = {"name": "roto_fg.webm", "id": "roto-id"}
        drive_module = _load_download_project_assets()
        with tempfile.TemporaryDirectory() as proj_dir:
            with patch.object(drive_module, "list_folder_files", return_value=[roto_item]), patch.object(
                drive_module, "download_file"
            ) as download:
                result = drive_module.download_project_assets(
                    service=None, folder_id="folder-id", local_dir=proj_dir,
                    include_media=True,
                )

        self.assertEqual(result["downloaded"], ["roto_fg.webm"])
        download.assert_called_once_with(
            None, "roto-id", os.path.join(proj_dir, "roto_fg.webm")
        )


if __name__ == "__main__":
    unittest.main()