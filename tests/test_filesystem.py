from pathlib import Path
import subprocess
from unittest.mock import patch

import pytest

from drivehound import Hound
from drivehound.filesystem import recover_filesystem
from drivehound.recovery_tester import main


@pytest.fixture
def image(tmp_path):
    path = tmp_path / "disk image.img"
    path.write_bytes(b"test")
    return path


@pytest.mark.parametrize("all_files", [False, True])
def test_filesystem_command(tmp_path, image, all_files):
    out = tmp_path / "recovered"
    with patch("drivehound.filesystem.shutil.which", return_value="tsk_recover"), \
            patch("drivehound.filesystem.subprocess.run") as run:
        result = Hound(output_dir=str(out)).recover_deleted_files(
            image, include_allocated=all_files, offset=2048, sector_size=4096,
        )
    expected = ["tsk_recover"] + (["-e"] if all_files else [])
    expected += ["-o", "2048", "-b", "4096", str(image.resolve()), str(out.resolve())]
    run.assert_called_once_with(expected, check=True)
    assert result == out.resolve()
    assert image.read_bytes() == b"test"


def test_missing_backend(tmp_path, image):
    with patch("drivehound.filesystem.shutil.which", return_value=None):
        with pytest.raises(RuntimeError, match="tsk_recover"):
            recover_filesystem(image, tmp_path / "out")


def test_nonempty_destination(tmp_path, image):
    with patch("drivehound.filesystem.shutil.which", return_value="tsk_recover"), \
            patch("drivehound.filesystem.subprocess.run") as run:
        with pytest.raises(ValueError, match="empty"):
            recover_filesystem(image, tmp_path)
        run.assert_not_called()


@pytest.mark.parametrize("options", [{"offset": -1}, {"sector_size": 513}])
def test_invalid_geometry(tmp_path, image, options):
    with pytest.raises(ValueError):
        recover_filesystem(image, tmp_path / "out", **options)


def test_backend_failure_preserves_results(tmp_path, image):
    out = tmp_path / "out"
    def fail(command, check):
        (out / "recovered.bin").write_bytes(b"partial recovery")
        raise subprocess.CalledProcessError(1, command)
    with patch("drivehound.filesystem.shutil.which", return_value="tsk_recover"), \
            patch("drivehound.filesystem.subprocess.run", side_effect=fail):
        with pytest.raises(subprocess.CalledProcessError):
            recover_filesystem(image, out)
    assert (out / "recovered.bin").exists()


def test_cli_deleted(tmp_path, image):
    out = tmp_path / "out"
    with patch("drivehound.recovery_tester.Hound.recover_deleted_files",
               return_value=out) as recover:
        main(["--drive", str(image), "--deleted", "--output-dir", str(out),
              "--offset", "2048"])
        recover.assert_called_once_with(str(image), include_allocated=False,
                                        offset=2048, sector_size=None)


def test_cli_incompatible_modes():
    with pytest.raises(SystemExit) as exc:
        main(["--deleted", "--type", "tar"])
    assert exc.value.code == 2
