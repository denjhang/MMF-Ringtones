"""Rebuild and verify the Panasonic MMF collection. Python 3.10+, standard library."""
import argparse
import binascii
import csv
import hashlib
import io
import re
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = "catalog.csv"
CPK = "PCPKX70E11.cpk"
SOURCES = {
    CPK: "481a16ecea744e97ace5747cadc616f8a5db876948f102426900af19a4e7bd6a",
    "G50.zip": "7113740f0a848c613876e40a35589ce79827321c5daa0c62158556d5f20d1088",
    "G60.zip": "057f7ca18574a810ce88b9f7eea88e8b4d285204bc262afd1d0364dc2d1e03f4",
    "G70.zip": "2448f5204103cf2c6509ac3bbf40dab6e81022504685bcd069ec693bfd79976c",
}
MODELS = {"X70": 28, "G50": 20, "G60": 48, "G70": 20}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def be32(data):
    return int.from_bytes(data, "big")


def crc_ok(data):
    crc = binascii.crc_hqx(data[:-2], 0xffff) ^ 0xffff
    return crc == int.from_bytes(data[-2:], "big")


def chunks(data, start=0):
    p = start
    while p < len(data):
        require(p + 8 <= len(data), f"Truncated chunk at {p}")
        end = p + 8 + be32(data[p+4:p+8])
        require(end <= len(data), f"Chunk at {p} exceeds its container")
        yield data[p:p+4], data[p+8:end]
        p = end


def inspect(data):
    """Validate the layouts found in these four models."""
    require(data.startswith(b"MMMD") and len(data) >= 18, "Missing MMMD")
    require(be32(data[4:8]) == len(data) - 8, "Size mismatch")
    require(crc_ok(data), "Bad CRC")
    parts = list(chunks(data[:-2], 8))
    require(parts and parts[0][0] == b"CNTI", "Missing CNTI")
    match = re.search(rb"(?:^|,)ST:([^,]+)", parts[0][1][5:])
    title = match[1].decode("ascii", errors="replace") if match else ""
    tracks = []
    for tag, payload in parts:
        if tag == b"MMMG":
            sub = list(chunks(payload, 2))
            require(sub and sub[0][0] == b"VOIC", "Unexpected MMMG")
            tracks.append("MMMG")
        elif tag[:3] in (b"MTR", b"ATR"):
            require(payload and payload[0] in (0, 2), "Unexpected track format")
            start = 6 if tag[:3] == b"ATR" or payload[0] == 0 else 20
            sub = list(chunks(payload, start))
            require(any(k == tag[:1] + b"tsq" for k, _ in sub), "No sequence")
            tracks.append(tag[:3].decode() + str(tag[3]))
    require(tracks, "No music chunks")
    return dict(title=title, tracks=" ".join(tracks), size=str(len(data)),
                crc16=data[-2:].hex(), sha256=digest(data))


def recover(data, offset):
    """Reassemble up to two extents in the PCPKX70E11 allocation layout."""
    size = be32(data[offset+4:offset+8]) + 8
    require(18 <= size <= len(data), "Implausible size")
    raw = data[offset:offset+size]
    if len(raw) == size and crc_ok(raw):
        inspect(raw)
        return raw, f"{offset}:{size}"
    first = 10240
    require(size > first and data[offset+first:offset+first+184] == b"\xff"*184,
            f"Unexpected boundary at {offset}")
    tail = size - first
    pad = (-tail) % 256
    matches = []
    for p in range(0xc3, len(data)-tail+1, 256):
        if data[p+tail:p+tail+pad] != b"\xff"*pad:
            continue
        candidate = raw[:first] + data[p:p+tail]
        if crc_ok(candidate):
            try:
                inspect(candidate)
            except ValueError:
                continue
            matches.append((candidate, f"{offset}:{first} + {p}:{tail}"))
    require(len(matches) == 1, f"{len(matches)} continuations at {offset}")
    return matches[0]


def x70(data):
    require(data[576:586] == b"PCPKX70E11", "Wrong custom pack")
    seen = {}
    for number, m in enumerate(re.finditer(b"MMMD", data), 1):
        i = m.start()
        raw, parts = recover(data, i)
        info = inspect(raw)
        label = ""
        if data[i-16:i-12] == b"\xfffmm":
            label = data[i-72:i-30].decode("utf-16le").split("\0")[0]
        group = "01_Preset" if label else (
            "02_Ringing" if info["title"].startswith("Ringing Type") else "03_Other")
        title = label or info["title"] or f"Sound {number}"
        name = re.sub(r"[^a-zA-Z0-9 ._!-]+", "_", title)
        file = seen.setdefault(info["sha256"], f"{group}/{number:02d} {name}.mmf")
        yield file, raw, label, parts


def g_series(path):
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Bad ZIP")
        for name in sorted(z.namelist()):
            if not name.lower().endswith(".mmf"):
                continue
            data = z.read(name)
            if path.stem == "G60" and name in ("system/j/Sound_1.mmf", "system/j/Sound_3.mmf"):
                require(not crc_ok(data) and data[8:12] != b"CNTI", "Recheck exclusion")
                continue
            inspect(data)
            yield Path(name).name, data, "", name


def build(src, dest, only_x70=False):
    require(not dest.exists(), "Choose a new output directory")
    rows, files = [], {}
    for filename, expected in SOURCES.items():
        if only_x70 and filename != CPK:
            continue
        path = src / filename
        data = path.read_bytes()
        require(digest(data) == expected, f"Different input: {filename}")
        model = "X70" if filename == CPK else path.stem
        records = x70(data) if model == "X70" else g_series(path)
        for name, raw, label, location in records:
            rel = f"Panasonic/{model}/{name}"
            require(files.setdefault(rel, raw) == raw, "Naming collision")
            rows.append(dict(model=model, file=rel, phone_name=label, **inspect(raw),
                             source=filename, location=location))
    require(len(rows) == (30 if only_x70 else 118), "Unexpected record count")
    for rel, raw in files.items():
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
    with (dest / CAT).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    verify(dest, only_x70)


def verify(dest, only_x70=False):
    with (dest / CAT).open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    files = {p.relative_to(dest).as_posix(): p.read_bytes()
             for p in (dest / "Panasonic").rglob("*.mmf")}
    require(set(files) == {r["file"] for r in rows}, "Catalog and directory differ")
    counts = Counter(p.split("/")[1] for p in files)
    require(counts == ({"X70": 28} if only_x70 else MODELS), str(counts))
    for r in rows:
        name = r["file"]
        require(name.startswith("Panasonic/" + r["model"] + "/"), name)
        require(all(r[k] == v for k, v in inspect(files[name]).items()), name)
    require(len({r["location"] for r in rows if r["model"] == "X70"}) == 30,
            "X70 occurrence count")
    unique = len(set(files.values()))
    require(unique == (28 if only_x70 else 114), "Unexpected duplicate count")
    print(f"{len(rows)} records, {len(files)} files, {unique} distinct, all verified")
    return files


def compare(src):
    with tempfile.TemporaryDirectory() as temp:
        other = Path(temp) / "rebuilt"
        build(src, other)
        files = verify(ROOT)
        for rel in [CAT, *files]:
            require((ROOT / rel).read_bytes() == (other / rel).read_bytes(), rel)
    print("All files and catalog match the source rebuild byte-for-byte.")


def release(dest):
    files = verify(ROOT)
    dest.mkdir(parents=True, exist_ok=True)
    unique = {}
    for name in sorted(files, key=lambda p: (not p.startswith("Panasonic/X70/"), p)):
        unique.setdefault(digest(files[name]), name)
    with (ROOT / CAT).open(encoding="utf-8", newline="") as src:
        rows = list(csv.DictReader(src))
    packs = {"MMF-Ringtones": files, "Panasonic-X70": [p for p in files if "/X70/" in p],
             "MMF-Ringtones-unique": list(unique.values())}
    sums = []
    for pack, members in packs.items():
        selected = [r.copy() for r in rows if pack != "Panasonic-X70" or r["model"] == "X70"]
        if pack.endswith("-unique"):
            for row in selected:
                row["original_file"] = row["file"]
                row["file"] = unique[row["sha256"]]
        text = io.StringIO()
        w = csv.DictWriter(text, fieldnames=list(selected[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(selected)
        require(all(r["file"] in members for r in selected), "Broken release index")
        path = dest / (pack + ".zip")
        with zipfile.ZipFile(path, "w") as z:
            for name in sorted(members):
                z.writestr(zipfile.ZipInfo(name), files[name], zipfile.ZIP_DEFLATED)
            z.writestr(zipfile.ZipInfo(CAT), text.getvalue(), zipfile.ZIP_DEFLATED)
            z.writestr(zipfile.ZipInfo("SOURCES.md"), (ROOT / "SOURCES.md").read_bytes())
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None and all(z.read(p) == files[p] for p in members), pack)
        sums.append(f"{digest(path.read_bytes())}  {path.name}\n")
    (dest / "SHA256SUMS.txt").write_bytes("".join(sums).encode())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="mode", required=True)
    commands.add_parser("verify")
    for name in ["build", "x70", "compare", "release"]:
        parser = commands.add_parser(name)
        if name != "release":
            parser.add_argument("source", type=Path)
        if name != "compare":
            parser.add_argument("output", type=Path)
    args = cli.parse_args()
    if args.mode == "verify":
        verify(ROOT)
    elif args.mode == "compare":
        compare(args.source)
    elif args.mode == "release":
        release(args.output)
    else:
        build(args.source, args.output, args.mode == "x70")
