# zstd

[Zstandard](https://datatracker.ietf.org/doc/html/rfc8878) in pure Almide: no native code, no dependency, the same on the native target and on WebAssembly.

```toml
[dependencies]
zstd = { git = "https://github.com/almide/zstd", tag = "v0.1.0" }
```

```almide
import zstd

let packed = zstd.compress(data)
let data = zstd.decompress(packed)!
```

| Function | What it does |
|---|---|
| `compress(src)` | one frame, with its content size and a checksum |
| `compress_to(src, sink)` | the same frame, given out in pieces |
| `decompress(src)` | every frame of `src`, whole |
| `decompress_from(size, pull, expect, sink)` | reads its input and gives its output a block at a time |

## Large input, and input you do not trust

A few bytes of zstd can stand for gigabytes. `decompress` returns all of them. `decompress_from` holds about one window of output, and asks for input before each block, so an `err` from `pull` stops it:

```almide
effect fn pull(at: Int, want: Int) -> Bytes = {
  guard bytes.len(OUTPUT) <= MOST else err("more than ${MOST} bytes")!
  read_at(at, want)
}
```

A frame names its own window. `decompress_from` refuses one over 128 MiB, as the reference command does unless told otherwise. A frame cut short, a checksum that does not match and anything else that is not a valid frame is an `err`.

## What it does not do

- There is one compression level, of the fast kind.
- Dictionaries are not read or written.
- `compress` takes its input whole.

## How it is checked

`almide test` round-trips on WebAssembly and on the native target, cuts a frame at every length, and changes every byte of one. `scripts/against_reference.py` reads what the reference `zstd` writes at seven settings, and has it read what `compress` writes.

The format is RFC 8878. The compressor follows the reference implementation's fast levels in how it chooses between a predefined table, a single symbol and a table of its own.

## License

MIT or Apache-2.0, at your option.
