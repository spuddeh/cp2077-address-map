"""Write {va: mangled name} for one game install, for ida_apply_names.py and build_map.py.

  python ida_names.py <game install> <out.json> --symbols <cp2077-symbols clone> [--also <rev> ...]

Each code symbol in the install's bin/x64/cyberpunk2077_addresses.json is named when the SHA-256 of its mangled
name is in cp2077-symbols' data/names_hashes.csv. That file holds the names of the build upstream currently
follows, so names that exist only in an older build drop out when upstream moves on: --also <rev> adds the file
as it was at that commit (for 2.5: 4e480399d^, the commit before the 2.51 switch). A SHA-256 match is exact,
so mixing builds cannot give a wrong name. An address with several names keeps the shortest.
"""
import argparse, csv, io, json, os, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("install")
ap.add_argument("out")
ap.add_argument("--symbols", required=True)
ap.add_argument("--also", action="append", default=[])
a = ap.parse_args()
PATH = "data/names_hashes.csv"
names = {}
for rev in a.also:
    src = subprocess.run(["git", "-C", a.symbols, "show", f"{rev}:{PATH}"], capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout
    names.update((r["sha256"], r["name"]) for r in csv.DictReader(io.StringIO(src)))
names.update((r["sha256"], r["name"]) for r in csv.DictReader(open(os.path.join(a.symbols, PATH), encoding="utf-8")))
out = {}
for x in json.load(open(os.path.join(a.install, "bin", "x64", "cyberpunk2077_addresses.json")))["Addresses"]:
    if x["offset"].startswith("0001") and x["secondary hash"] in names:
        va = 0x140000000 + 0x1000 + int(x["offset"][5:], 16)
        n = names[x["secondary hash"]]
        if va not in out or len(n) < len(out[va]):
            out[va] = n
json.dump({hex(k): v for k, v in out.items()}, open(a.out, "w"))
print(len(out), "named functions")
