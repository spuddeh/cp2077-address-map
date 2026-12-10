"""Build the function address map between two Cyberpunk2077.exe builds.

  python build_map.py --old-names old/names.json --new-names new/names.json \
      --old-db old/diaphora.sqlite --new-db new/diaphora.sqlite --diaphora old-vs-new.diaphora \
      --old-exe old/Cyberpunk2077.exe --out map.csv

names.json: {va: mangled name} per build (ida_names.py). The Diaphora files: exports of both builds and their diff.
Every function of the old build gets one row (its .pdata bounds), with its match in the new build and a tier:

  name       the same mangled name, unique in both builds
  cg-high    Diaphora match whose callers and callees agree with the name pairs (>= 3 checked, >= 75% agree)
  cg-medium  weaker agreement (>= 2 checked, >= 50% agree)
  low        Diaphora alone
  none       no match

The call-graph check is calibrated on the name pairs: a sample keeps each pair's own callers out and compares the
right image against a wrong one (a random function, and the next function in the new build). The calibration
prints with the build.
"""
import argparse, bisect, collections, csv, json, random, sqlite3, struct

ap = argparse.ArgumentParser()
for k in ("old-names", "new-names", "old-db", "new-db", "diaphora", "old-exe", "out"):
    ap.add_argument("--" + k, required=True)
a = ap.parse_args()
BASE = 0x140000000


def pdata(path):
    raw = open(path, "rb").read()
    pe = struct.unpack_from("<I", raw, 0x3C)[0]
    nsec = struct.unpack_from("<H", raw, pe + 6)[0]
    opt = struct.unpack_from("<H", raw, pe + 20)[0]
    sec = pe + 24 + opt
    for i in range(nsec):
        s = sec + 40 * i
        if raw[s:s + 8].rstrip(b"\0") == b".pdata":
            vsize, va, rsize, roff = struct.unpack_from("<IIII", raw, s + 8)
            out = {}
            for j in range(roff, roff + min(vsize, rsize) - 11, 12):
                b, e, _ = struct.unpack_from("<III", raw, j)
                if b == 0:
                    break
                out.setdefault(BASE + b, BASE + e)
            return out
    raise SystemExit("no .pdata in " + path)


def names(p):
    byva = {int(k, 16): v for k, v in json.load(open(p)).items()}
    by = collections.defaultdict(list)
    for va, n in byva.items():
        by[n].append(va)
    return {n: v[0] for n, v in by.items() if len(v) == 1}, byva


n_old, byva_old = names(a.old_names)
n_new, byva_new = names(a.new_names)
M = {n_old[n]: n_new[n] for n in n_old.keys() & n_new.keys()}


def graph(p):
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    fid = {i: int(x) for i, x in c.execute("select id, address from functions")}
    starts = sorted(fid.values())
    g = collections.defaultdict(set)
    for f, x, _ in c.execute("select func_id, address, type from callgraph"):
        if f in fid:
            i = bisect.bisect_right(starts, int(x)) - 1
            if i >= 0 and starts[i] != fid[f]:
                g[fid[f]].add(starts[i])
    return g, starts


g_old, _ = graph(a.old_db)
g_new, s_new = graph(a.new_db)


def cg(x, y, skip=None):
    nb = [z for z in g_old.get(x, ()) if z in M and z != skip]
    if not nb:
        return 0, 0.0
    return len(nb), sum(1 for z in nb if M[z] in g_new.get(y, ())) / len(nb)


def tier(n, s):
    return "cg-high" if n >= 3 and s >= 0.75 else "cg-medium" if n >= 2 and s >= 0.5 else "low"


random.seed(1)
sample = random.sample([x for x in M if x in g_old], min(20000, len(M)))
imgs = [M[x] for x in sample]
cal = collections.Counter()
for x in sample:
    i = bisect.bisect_right(s_new, M[x])
    near = s_new[i] if i < len(s_new) else s_new[i - 2]
    for kind, y in (("right", M[x]), ("random wrong", random.choice(imgs)), ("next-function wrong", near)):
        cal[(kind, tier(*cg(x, y, skip=x)))] += 1
print("call-graph tier on", len(sample), "name pairs:")
for kind in ("right", "random wrong", "next-function wrong"):
    print(f"  {kind:20}", "  ".join(f"{t} {cal[(kind, t)] / len(sample):.1%}" for t in ("cg-high", "cg-medium", "low")))

rows = {}
for x, y in M.items():
    rows[x] = (y, "name", "", "", "")
taken = set(M.values())
d = sqlite3.connect(f"file:{a.diaphora}?mode=ro", uri=True)
for t, x, y, r, desc in d.execute("select type, address, address2, ratio, description from results where type != 'multimatch'"):
    x, y = int(x, 16), int(y, 16)
    if x in rows or y in taken:
        continue
    n, s = cg(x, y)
    rows[x] = (y, tier(n, s), f"{float(r):.2f}", desc, f"{n}:{s:.2f}")
    taken.add(y)

bounds = pdata(a.old_exe)
count = collections.Counter()
with open(a.out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["old_va", "old_end", "new_va", "tier", "old_name", "new_name", "diaphora_ratio", "diaphora_heuristic", "callgraph_checked:agree"])
    for x in sorted(bounds.keys() | rows.keys()):
        y, t, r, desc, c = rows.get(x, (None, "none", "", "", ""))
        count[t] += 1
        w.writerow([hex(x), hex(bounds[x]) if x in bounds else "", hex(y) if y else "", t,
                    byva_old.get(x, ""), byva_new.get(y, "") if y else "", r, desc, c])
print("rows:", dict(count))
