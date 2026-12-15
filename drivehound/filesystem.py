"""Optional filesystem-aware recovery through The Sleuth Kit executable."""

import os
from pathlib import Path
import shutil
import subprocess


def recover_filesystem(drive, output_dir, *, include_allocated=False,
                       offset=None, sector_size=None):
    """Export deleted files (or all files) using tsk_recover.

    Offset is in sectors, not bytes. Return the output Path on success.
    The destination must be empty and on a separate, healthy disk.
    """
    if offset is not None and (not isinstance(offset, int) or offset < 0):
        raise ValueError("offset must be a nonnegative sector number")
    if sector_size is not None and (
        not isinstance(sector_size, int) or sector_size <= 0
        or sector_size & (sector_size - 1)
    ):
        raise ValueError("sector_size must be a positive power of two")

    executable = shutil.which("tsk_recover")
    if executable is None:
        raise RuntimeError(
            "tsk_recover not found on PATH; install The Sleuth Kit "
            "(https://www.sleuthkit.org/sleuthkit/)."
        )

    source = os.fspath(drive)
    if os.name == "nt" and source.startswith("\\\\.\\"):
        pass  # Preserve Windows raw device syntax.
    elif os.name == "nt" and len(source) == 2 and source[1] == ":":
        source = "\\\\.\\" + source
    else:
        source = os.path.abspath(source)
        if not os.path.exists(source):
            raise FileNotFoundError(source)

    destination = Path(output_dir).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise ValueError("filesystem recovery requires an empty output directory")

    command = [executable]
    if include_allocated:
        command.append("-e")
    if offset is not None:
        command.extend(["-o", str(offset)])
    if sector_size is not None:
        command.extend(["-b", str(sector_size)])
    command.extend([source, str(destination)])
    # No shell; inherit streams for progress and error reporting.
    # Keep any recovered files if the backend fails partway through.
    subprocess.run(command, check=True)
    return destination
