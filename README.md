# drivehound

![CI](https://github.com/mewmix/drivehound/actions/workflows/python-package.yml/badge.svg)

## install

```sh
git clone https://github.com/mewmix/drivehound && cd drivehound
pip install .
```

## usage

run interactive recovery tool:

```sh
drivehound-recover
```

or import and use as a library:

```python
from drivehound import Hound
hound = Hound()
hound.recover_files(drive="/dev/sda")
```

## testing

```sh
pytest
```

## features

- signature-based carving
- cross-platform (linux, mac, windows)
- pure Python signature carving, no dependencies
- optional filesystem-aware recovery via The Sleuth Kit


## TAR recovery

Scan a disk image for contiguous, uncompressed POSIX/GNU TAR archives:

```sh
drivehound-recover --drive disk.img --type tar --output-dir recovered_tar
```

```python
from drivehound import Hound
Hound(target_filetype="tar", output_dir="recovered_tar").recover_files("disk.img")
```

The carver validates header checksums, follows 512-byte records, and saves
only candidates ending with two zero blocks. Output names include the
source byte offset. Optional trailing record padding is not retained.
TAR scanning is opt-in; existing image-format recovery is unchanged.
Compressed TAR, fragmented archives, old TAR without initial ustar magic,
and GNU sparse extensions are not supported. A recovered archive is not
proof of payload integrity (TAR checksums cover headers only).

For failing media, scan an image on a healthy disk instead of the source.

## Recover deleted files and directory trees

Install The Sleuth Kit and make `tsk_recover` available on PATH.
On Debian/Ubuntu: `sudo apt install sleuthkit`. On macOS:
`brew install sleuthkit`. On Windows use the native TSK distribution
or run DriveHound and TSK together under WSL against a disk image.

```sh
drivehound-recover --drive disk.img --deleted --output-dir recovered_deleted
drivehound-recover --drive disk.img --all-files --output-dir recovered_all
```

By default TSK attempts to recover all supported volumes. To select one,
use `mmls disk.img` to locate its start sector and pass `--offset 2048`
(replace 2048 with the actual start). For a 4Kn image pass
`--sector-size 4096` when applicable. Offsets are sectors, not bytes.

```python
from drivehound import Hound
Hound(output_dir="recovered_deleted").recover_deleted_files("disk.img")
```

The backend reads filesystem metadata rather than searching signatures.
It can recover original names, directory paths and fragmented contents
where metadata and file data survive. It does not guarantee intact data:
overwriting, TRIM, metadata reuse and read errors can prevent recovery.
The output directory must be empty and on a separate healthy disk.
Recovery errors are reported and any files already exported are retained.
Use an acquired image rather than scanning mechanically failing media.
