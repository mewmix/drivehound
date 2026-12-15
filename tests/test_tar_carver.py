import io
import tarfile

import pytest

from drivehound import Hound


def make_tar(fmt=tarfile.USTAR_FORMAT):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=fmt) as archive:
        for name, data in (("zero.bin", bytes(1536)), ("text", b"hello")):
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    # End after the two mandatory zero blocks, excluding record padding.
    return stream.getvalue()[:4096]


@pytest.mark.parametrize("chunk_size", [127, 512, 4096])
@pytest.mark.parametrize("fmt", [tarfile.USTAR_FORMAT, tarfile.GNU_FORMAT,
                                 tarfile.PAX_FORMAT])
def test_tar_recovery(tmp_path, chunk_size, fmt):
    archive = make_tar(fmt)
    corrupt = bytearray(archive[:512])
    corrupt[0] ^= 1
    image = tmp_path / "image.bin"
    image.write_bytes(b"noise" + bytes(corrupt) + b"gap" + archive
                      + b"gap2" + archive + b"trailer")
    out = tmp_path / "out"
    hound = Hound(target_filetype="tar", output_dir=str(out),
                  chunk_size=chunk_size, verbose=False)
    assert hound.recover_files(str(image)) == {"tar": 2}
    files = sorted(out.glob("*.tar"))
    assert len(files) == 2
    for path in files:
        assert path.read_bytes() == archive
        with tarfile.open(str(path)) as recovered:
            assert recovered.getnames() == ["zero.bin", "text"]
            assert recovered.extractfile("zero.bin").read() == bytes(1536)
            assert recovered.extractfile("text").read() == b"hello"
    assert not list(out.glob("*.partial"))


def test_truncated_tar(tmp_path):
    image = tmp_path / "image.bin"
    image.write_bytes(make_tar()[:-512])
    out = tmp_path / "out"
    hound = Hound(target_filetype="tar", output_dir=str(out),
                  chunk_size=127, verbose=False)
    assert hound.recover_files(str(image)) == {}
    assert not list(out.iterdir())


def test_invalid_tar_magic(tmp_path):
    image = tmp_path / "image.bin"
    image.write_bytes(b"x" * 257 + b"ustar\x00" + b"x" * 1000)
    out = tmp_path / "out"
    hound = Hound(target_filetype="tar", output_dir=str(out), verbose=False)
    assert hound.recover_files(str(image)) == {}
    assert not list(out.iterdir())
