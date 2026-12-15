"""Streaming carver for contiguous, uncompressed POSIX/GNU TAR archives."""

import logging
import os
import tarfile
import tempfile

BLOCK = 512
MAGIC_OFFSET = 257
MAGICS = (b"ustar\x00", b"ustar ")
ZERO = bytes(BLOCK)


def _header(block):
    """Validate a full header, including its checksum and encoded size."""
    try:
        info = tarfile.TarInfo.frombuf(block, "utf-8", "surrogateescape")
    except (tarfile.HeaderError, ValueError, OverflowError):
        return None
    if info.size < 0 or info.type == tarfile.GNUTYPE_SPARSE:
        return None
    return info


def recover_tar(reader, output_dir):
    """Return count of complete archives; discard incomplete candidates."""
    buffer = b""
    offset = 0
    eof = False
    count = 0

    def fill(n):
        nonlocal buffer, eof
        while len(buffer) < n and not eof:
            chunk = reader.read_chunk()
            if chunk:
                buffer += chunk
            else:
                eof = True
        return len(buffer) >= n

    def consume(n):
        nonlocal buffer, offset
        data, buffer = buffer[:n], buffer[n:]
        offset += len(data)
        return data

    while fill(BLOCK):
        # A candidate may start at any byte, not just a disk sector.
        pos = buffer.find(b"ustar", MAGIC_OFFSET)
        if pos < 0:
            consume(len(buffer) - (BLOCK - 1))
            continue
        consume(pos - MAGIC_OFFSET)
        if not fill(BLOCK):
            break
        header = buffer[:BLOCK]
        info = _header(header) if header[257:263] in MAGICS else None
        if info is None:
            consume(1)
            continue

        start = offset
        complete = False
        name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=output_dir,
                prefix="tar_{:016x}_".format(start), suffix=".tar.partial",
                delete=False,
            ) as out:
                name = out.name
                while info is not None:
                    out.write(consume(BLOCK))
                    remaining = ((info.size + BLOCK - 1) // BLOCK) * BLOCK
                    while remaining:
                        if not fill(1):
                            break
                        data = consume(min(remaining, len(buffer)))
                        out.write(data)
                        remaining -= len(data)
                    if remaining or not fill(BLOCK):
                        break
                    if buffer[:BLOCK] == ZERO:
                        if fill(2 * BLOCK) and buffer[:2 * BLOCK] == ZERO * 2:
                            out.write(consume(2 * BLOCK))
                            complete = True
                        else:
                            consume(BLOCK)
                        break
                    info = _header(buffer[:BLOCK])
            if complete:
                final = name[:-len(".partial")]
                os.rename(name, final)
                count += 1
                logging.info("Recovered TAR at offset %#x: %s", start, final)
            else:
                logging.warning("Discarded incomplete TAR at offset %#x", start)
        finally:
            if name is not None and os.path.exists(name):
                os.unlink(name)
    return {"tar": count} if count else {}
