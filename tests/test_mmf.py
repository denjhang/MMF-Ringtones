import csv
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools import mmf


class TestCollection(unittest.TestCase):
    def test_catalog(self):
        mmf.verify(mmf.ROOT)

    def test_bad_crc_and_size(self):
        data = next((mmf.ROOT / "Panasonic/X70").rglob("*.mmf")).read_bytes()
        for bad in [data[:-1], data[:-1] + bytes([data[-1] ^ 1])]:
            with self.assertRaises(ValueError):
                mmf.inspect(bad)
        with self.assertRaises(ValueError):
            list(mmf.chunks(b"CNTI\x00\x00\x01\x00abc"))

    def test_discontiguous(self):
        for title, start, continuation in [
            ("Madre Mia", 230923, 241347),
            ("Salsa Berry", 245003, 255427),
            ("Sitar Song", 271115, 129731),
        ]:
            with self.subTest(title=title):
                path = next((mmf.ROOT / "Panasonic/X70").rglob("*" + title + ".mmf"))
                data = path.read_bytes()
                image = bytearray(b"\xff" * 300000)
                image[start:start+10240] = data[:10240]
                tail = data[10240:]
                image[continuation:continuation+len(tail)] = tail
                recovered, parts = mmf.recover(image, start)
                self.assertEqual(recovered, data)
                self.assertEqual(parts, f"{start}:10240 + {continuation}:{len(tail)}")
                image[continuation] ^= 1
                with self.assertRaises(ValueError):
                    mmf.recover(image, start)

    def test_packs(self):
        with tempfile.TemporaryDirectory() as temp:
            mmf.release(Path(temp))
            for name, count in [("Panasonic-X70", 28), ("MMF-Ringtones", 116),
                                ("MMF-Ringtones-unique", 114)]:
                with zipfile.ZipFile(Path(temp) / (name + ".zip")) as z:
                    rows = list(csv.DictReader(io.StringIO(z.read("catalog.csv").decode())))
                    paths = {p for p in z.namelist() if p.endswith(".mmf")}
                    self.assertEqual(len(paths), count)
                    self.assertEqual({r["file"] for r in rows}, paths)
                    for row in rows:
                        self.assertEqual(row["sha256"], mmf.digest(z.read(row["file"])))
