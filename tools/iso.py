"""Read files back from a MODE2/2352 disc image (tools/check_build.py)."""
import struct

SECTOR = 2352


class Image:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.files = {}  # path: (first sector, size in bytes)
        root = self.data(16)[156:190]
        self._walk(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0], "")

    def data(self, lba):
        """The 2048 data bytes of a form 1 sector."""
        self.f.seek(lba * SECTOR + 24)
        return self.f.read(2048)

    def _walk(self, lba, size, folder):
        data = b"".join(self.data(lba + i) for i in range((size + 2047) // 2048))
        i = 0
        while i < len(data):
            n = data[i]
            if n == 0:  # records do not cross sectors
                i = (i // 2048 + 1) * 2048
                continue
            record = data[i:i + n]
            start, length = struct.unpack_from("<I", record, 2)[0], struct.unpack_from("<I", record, 10)[0]
            name = record[33:33 + record[32]]
            if name not in (b"\0", b"\1"):
                path = folder + name.decode().split(";")[0]
                if record[25] & 2:
                    self._walk(start, length, path + "/")
                else:
                    self.files[path] = start, length
            i += n

    def read(self, path):
        start, size = self.files[path]
        return b"".join(self.data(start + i) for i in range((size + 2047) // 2048))[:size]

    def sectors(self, path):
        """Every sector without its sync and address, so a file that only moved compares equal (form 2 too)."""
        start, size = self.files[path]
        self.f.seek(start * SECTOR)
        raw = self.f.read((size + 2047) // 2048 * SECTOR)
        return b"".join(raw[i + 16:i + SECTOR] for i in range(0, len(raw), SECTOR))
