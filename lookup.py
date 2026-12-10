"""Move Cyberpunk2077.exe addresses from one game build to the next with the address map.

  python lookup.py 0x1402ab964 [0x... ...]        one or more addresses (VA, or RVA below 0x140000000)
  python lookup.py --scan Offsets.hpp             every hex literal in a source file that lands in a function
  python lookup.py --scan Offsets.hpp --inside    also literals that land inside a function, not at its start

The map is map-<old>-to-<new>.csv beside this script or in data/, or --map <file> (a .zip holding it works too).
Standard library only.

An address inside a function maps through the function's start with the same offset. Code inside a function
moves even when the function is found, so such a result is a place to start reading, not an answer.
The map moves addresses only: a hook's prologue bytes or byte pattern must still be checked on the new build.
"""
import argparse, bisect, csv, glob, io, os, re, sys, zipfile

BASE = 0x140000000
TRUST = {"name": "same unique name in both builds",
         "cg-high": "Diaphora, call graph agrees",
         "cg-medium": "Diaphora, call graph partly agrees: confirm in a disassembler",
         "low": "Diaphora alone: a lead, not an answer",
         "none": "no match"}


def load(path):
    if path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        found = sorted(glob.glob(os.path.join(here, "map-*.csv*")) + glob.glob(os.path.join(here, "data", "map-*.csv*"))
                       + glob.glob(os.path.join(here, "map-*.zip")) + glob.glob(os.path.join(here, "data", "map-*.zip")))
        if not found:
            sys.exit("no map file: download map-<old>-to-<new>.zip from the releases page, or pass --map")
        path = found[-1]
    if path.endswith(".zip"):
        z = zipfile.ZipFile(path)
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        text = io.TextIOWrapper(z.open(name), encoding="utf-8")
    else:
        text = open(path, encoding="utf-8")
    rows = sorted((int(r["old_va"], 16), r) for r in csv.DictReader(text))
    return path, [s for s, _ in rows], [r for _, r in rows]


def resolve(va, starts, rows):
    i = bisect.bisect_right(starts, va) - 1
    if i < 0:
        return None
    r = rows[i]
    end = int(r["old_end"], 16) if r["old_end"] else starts[i] + 1
    if va >= end:
        return None
    off = va - starts[i]
    new = int(r["new_va"], 16) + off if r["new_va"] else None
    return r, off, new


def fmt(va, res):
    if res is None:
        return f"{va:#x}  not inside any function of the old build"
    r, off, new = res
    where = f"{int(r['old_va'], 16):#x}+{off:#x}" if off else "start"
    to = f"{new:#x} (rva {new - BASE:#x})" if new is not None else "-"
    warn = "  [inside the function: offset not checked]" if off and new is not None else ""
    name = r["old_name"] or "(unnamed)"
    return f"{va:#x} -> {to}  {r['tier']}: {TRUST[r['tier']]}{warn}\n    {where} of {name[:150]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("addr", nargs="*")
    ap.add_argument("--scan")
    ap.add_argument("--inside", action="store_true")
    ap.add_argument("--map")
    a = ap.parse_args()
    path, starts, rows = load(a.map)
    print("map:", os.path.basename(path))
    if a.scan:
        tally = {}
        for n, line in enumerate(open(a.scan, encoding="utf-8", errors="replace"), 1):
            for m in re.finditer(r"0x[0-9A-Fa-f]{5,9}\b", line):
                v = int(m.group(0), 16)
                va = v if v >= BASE else BASE + v
                res = resolve(va, starts, rows)
                if res is None or (res[1] and not a.inside):
                    continue
                key = res[0]["tier"] + (" inside" if res[1] else "")
                tally[key] = tally.get(key, 0) + 1
                lit = m.group(0) + ("" if v >= BASE else " (rva)")
                print(f"line {n}: {lit}\n  " + fmt(va, res).replace("\n", "\n  "))
        print("\nsummary:", ", ".join(f"{k} {v}" for k, v in sorted(tally.items())) or "nothing found")
    for s in a.addr:
        v = int(s, 16)
        print(fmt(v if v >= BASE else BASE + v, resolve(v if v >= BASE else BASE + v, starts, rows)))
    if not a.scan and not a.addr:
        ap.print_help()


if __name__ == "__main__":
    main()
