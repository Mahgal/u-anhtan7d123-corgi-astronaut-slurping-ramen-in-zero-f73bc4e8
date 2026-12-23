# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun](https://img.shields.io/badge/make.fun-bounty-orange)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![Python](https://img.shields.io/badge/python-3.13-blue)](#run)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Entry for the make.fun bounty
[u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8):
one original picture of a cheerful corgi in a tiny astronaut spacesuit,
floating in zero gravity beside a window overlooking Earth, slurping
instant ramen noodles with chopsticks.

## The picture

`assets/entry.png` (1024×1024) is built around three anchors you can
find at a glance, arranged on one diagonal:

- **The corgi** — a big smiling face inside a clear helmet bubble,
  ears up, gripping chopsticks in both front paws, hind legs kicked
  out as it floats.
- **The ramen cup** — a red instant-noodle cup (with a corgi mascot on
  it) drifting below, its noodles escaping upward in a weightless
  spiral straight into the dog's open mouth; stray noodle curls, peas
  and broth droplets float around the cabin.
- **Earth** — filling the big round porthole on the right, blue oceans
  and white clouds against starry space.

Warm cabin light against the cold blue of Earth keeps the mood
cheerful, and small background details (a bunk, a plant, a tiny corgi
plush in its own little suit) reward a second look without cluttering
the scene. There is no text in the image — the joke reads instantly.

## Run

Standard library only, no network:

```sh
python3 main.py                      # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
python3 main.py --selftest           # audit only, prints digest line
```

`main.py` copies `assets/entry.png` byte for byte to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`), so every
run produces the identical artifact. Before and after copying it
audits the bytes itself against the competition gate — PNG signature,
IHDR dimensions (exactly 1024×1024), terminating IEND, the 1 MiB size
cap, a CRC-32 check of every PNG chunk, and a SHA-256 computed twice
that must agree — and prints one deterministic digest line, e.g.
`entry.png 1024x1024 bytes=… sha256=…`.

## Files

| File | Purpose |
| --- | --- |
| `main.py` | Entry program: audit + deterministic copy to `/output/entry.png` |
| `assets/entry.png` | The original artwork, 1024×1024 PNG, well under 1 MiB |
| `.makefun/owner.json` | Payout wallet declaration |
| `LICENSE` | MIT |

## License

MIT — see [LICENSE](LICENSE).
