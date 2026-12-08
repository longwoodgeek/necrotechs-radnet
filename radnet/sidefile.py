"""Bounded remote side-file reads; never modify archive data."""
import os
import stat


def read_bounded(path, limit):
    """Read at most limit+1 bytes, rejecting nonregular files and excess data."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ValueError("Remote side-file budget exceeded or nonregular file")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Remote side-file budget exceeded")
        return data
    finally:
        os.close(fd)
