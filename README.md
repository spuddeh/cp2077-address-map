# cp2077-address-map

Moves `Cyberpunk2077.exe` addresses from one game build to the next: one row per function of the old build, its
address in the new build, and how far that match can be trusted. First map: **2.5 to 2.51**.

For RED4ext plugin authors who hook by raw address or byte pattern, and for anyone reading a crash address.
Plugins that resolve addresses through RED4ext's hashed address lookup already get the `name` rows for free.

## Quick start

1. Download `map-2.5-to-2.51.zip` from the [releases page](../../releases) into this folder.
2. Run, with Python 3.9 or later (standard library only):

```
python lookup.py 0x1402ab964                     # one address (VA, or RVA below 0x140000000)
python lookup.py --scan src/Offsets.hpp          # every hex literal in a file that lands on a function start
python lookup.py --scan src/Offsets.hpp --inside # also literals that land inside a function
```

```
0x1402ab964 -> 0x14349d800 (rva 0x349d800)  name: same unique name in both builds
    start of ?AcquireChunkPage@RenderStageChunkPageAllocator@@QEAAPEAURenderStageChunkPage@@XZ
```

The CSV itself (`old_va, old_end, new_va, tier, old_name, new_name, diaphora_ratio, diaphora_heuristic,
callgraph_checked:agree`) opens in any spreadsheet or script.

## Tiers

| Tier | Rows (2.5 to 2.51) | What it is |
| --- | ---: | --- |
| `name` | 140,623 | The same mangled name, unique in both builds. Exact |
| `cg-high` | 2,059 | A [Diaphora](https://github.com/joxeankoret/diaphora) match whose callers and callees agree with the `name` rows: at least 3 checked, at least 75% agree |
| `cg-medium` | 5,181 | Weaker agreement: at least 2 checked, at least 50% agree. Confirm in a disassembler |
| `low` | 33,875 | Diaphora alone. A lead, not an answer |
| `none` | 136,814 | No match |

The call-graph check is measured on 20,000 `name` pairs, where the right answer is known. A wrong candidate one
function away from the right one passes as `cg-high` 0.8% of the time and as `cg-medium` 6.2%; a random wrong
candidate passes 0.0% and 0.3%. `build_map.py` prints this calibration on every build.

## What the map does not do

- **An address inside a function** is mapped through the function's start with the same offset, and flagged.
  Code inside a function moves even when the function is found, so treat that result as a place to start
  reading, not as the new address.
- **It moves addresses, not bytes.** A hook's prologue bytes or byte pattern must be checked on the new build.
- **It says nothing about what changed.** For game data and scripts, compare the archives and the shipped
  script and TweakDB sources instead.

## Findings from 2.5 to 2.51

- **2.51 was linked without profile-guided optimisation.** The Rich header's main object type moved from
  `0x10d` (PGO-optimised objects) to `0x108` (LTCG), with the same MSVC build. `.text` grew from 50.3 to
  69.6 MB, about 120,000 code symbols disappeared into their callers, and half of the remaining functions
  compiled to different code. A per-function diff of 2.5 against 2.51 is mostly codegen noise, and every byte
  pattern needs re-checking.
- **cp2077-symbols keeps only the names of the build it currently follows.** When it moved to 2.51, about
  60,000 names that exist only in 2.5 left `names_hashes.csv`. Names are keyed by SHA-256, so the file from
  before the switch can be merged back without any risk of a wrong name (`rebuild/ida_names.py --also`).
- **Diaphora on an exe this size:** run the diff inside IDA. The standalone `diaphora.py` diff is forced to one
  thread; inside IDA its heuristics run in parallel. Turn the slow heuristics off. Install `cdifflib` into IDA's
  Python. The diff still took 9 h 50 min, 9 h of it in two single-core "locally affine functions" passes.

## Rebuilding for a new patch

`rebuild/README.md` lists the steps: name both builds, export each with Diaphora in IDA, diff inside IDA, then
`build_map.py`. About a day of machine time, almost all of it Diaphora.

## Credits

- [cp2077-symbols](https://codeberg.org/bartmoss/cp2077-symbols) (MIT): the recovered function names.
- [Diaphora](https://github.com/joxeankoret/diaphora): function matching.
- CD PROJEKT RED ships `cyberpunk2077_addresses.json` with the game, which makes the names checkable.

Not affiliated with or endorsed by CD PROJEKT RED. The map holds addresses and symbol names only: no game code.

## License

Licensed under the [MIT License](LICENSE). Use, change and share the scripts and the map, including in your own
mods. Keep the licence notice with any copy.

This project was developed with the assistance of an LLM. All testing and code validation was performed by a
human. No rogue AIs were permitted through the Blackwall.
