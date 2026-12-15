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
- pure python, no dependencies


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
