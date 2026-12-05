#!/usr/bin/env python3
"""Count occurrences of a byte string in a file, a raw device/disk image, or every regular file below a directory.

usage: scan_needle.py <needle> <path>      prints one integer (number of occurrences) and exits 0.
Any read error is a hard failure (non-zero exit, message on stderr): "could not read" must never turn into "not found".

Why not grep: a raw disk image is mostly zero bytes, i.e. one enormous "line" without a newline. grep has to hold a whole
line in memory and fails with "memory exhausted" on a small VM, which would silently be read as "canary not found".
This scanner reads fixed-size chunks and keeps an overlap of len(needle)-1 bytes, so it does not depend on line structure
and finds a needle that straddles a chunk boundary exactly once.
"""
import os
import stat
import sys

CHUNK = 16 << 20


def scan_file(path, needle):
    keep = len(needle) - 1
    tail, total = b"", 0
    with open(path, "rb", buffering=0) as fh:
        while True:
            buf = fh.read(CHUNK)
            if not buf:
                return total
            data = tail + buf
            total += data.count(needle)
            tail = data[-keep:] if keep else b""


def main():
    if len(sys.argv) != 3 or not sys.argv[1]:
        sys.exit("usage: scan_needle.py <needle> <path>")
    needle, path = sys.argv[1].encode(), sys.argv[2]
    if not os.path.exists(path):
        sys.exit(f"scan target '{path}' does not exist")
    total = 0
    if os.path.isdir(path):
        for root, _dirs, files in os.walk(path, onerror=lambda e: (_ for _ in ()).throw(e)):
            for name in files:
                p = os.path.join(root, name)
                if stat.S_ISREG(os.lstat(p).st_mode):      # skip sockets, fifos, symlinks
                    total += scan_file(p, needle)
    else:
        total = scan_file(path, needle)
    print(total)


if __name__ == "__main__":
    main()
