#!/usr/bin/env python3
"""Reads what the reference zstd writes, and has it read what this writes.

    python3 scripts/against_reference.py [--zstd zstd] COMMAND...

COMMAND runs examples/cli, for example the binary `almide build` makes of it"""
import pathlib, random, subprocess, sys, tempfile

args = sys.argv[1:]
reference = "zstd"
if args[0] == "--zstd":
    reference, args = args[1], args[2:]
work = pathlib.Path(tempfile.mkdtemp())
chance = random.Random(7)
words = [bytes(chance.choices(b"abcdefghijklmnopqrstuvwxyz", k=chance.randint(2, 11))) for _ in range(3000)]
inputs = {
    "empty": b"",
    "one byte": b"x",
    "a short line": b"hello hello hello hello hello\n",
    "one byte again and again": b"a" * 500_000,
    "words": b" ".join(chance.choices(words, k=200_000)),
    "noise": chance.randbytes(400_000),
    "few symbols": bytes(chance.choices(range(5), k=300_000)),
    "numbers": b"".join((i * i % 65_521).to_bytes(4, "little") for i in range(150_000)),
    "far repeats": (far := chance.randbytes(90_000)) + chance.randbytes(700_000) + far * 3,
    "mixed": b"".join(chance.choice([chance.randbytes(chance.randint(1, 9000)), chance.choice(words) * chance.randint(1, 900)]) for _ in range(300)),
}
ways = [["-1"], ["-3", "--no-check"], ["-19", "--check"], ["--ultra", "-22"], ["--fast=5"], ["-3", "--long=24"], ["-3", "--stream-size={size}"]]
failed = 0


def ours(mode, source, target):
    return subprocess.run([*args, mode, source, target], capture_output=True, text=True)


def expect(name, good, detail=""):
    global failed
    failed += not good
    if not good:
        print("FAIL", name, detail)


count = 0
for name, data in inputs.items():
    plain, packed, back = work / "plain", work / "packed", work / "back"
    plain.write_bytes(data)
    for way in ways:
        made = subprocess.run([reference, "-q", "-c", *(part.format(size=len(data)) for part in way)], input=data, capture_output=True)
        if made.returncode:
            sys.exit(made.stderr.decode())
        packed.write_bytes(made.stdout)
        for mode in ("decompress", "pieces"):
            back.unlink(missing_ok=True)
            got = ours(mode, packed, back)
            expect(f"{name}, {' '.join(way)}, {mode}", got.returncode == 0 and back.read_bytes() == data, got.stderr[-300:])
            count += 1
    got = ours("compress", plain, packed)
    read = subprocess.run([reference, "-d", "-q", "-c", packed], capture_output=True)
    expect(f"{name}, read by the reference", got.returncode == 0 and read.returncode == 0 and read.stdout == data, got.stderr[-300:] + read.stderr.decode()[-300:])
    count += 1
    print(f"     {name}: {len(data)} -> {packed.stat().st_size}")
print(f"{count} checks, {failed} failed")
sys.exit(failed > 0)
