# Rebuilding the map

For two builds, old and new. Each step needs the previous one. Paths are examples.

1. **Copy each build's exe** somewhere outside the game folder, before the launcher updates the old one:
   IDA and Diaphora write their databases beside the exe.
2. **Analyse each exe in IDA** (`idat -A -L<log> <dir>\Cyberpunk2077.exe`, about 5 minutes).
3. **Name both builds** from a [cp2077-symbols](https://codeberg.org/bartmoss/cp2077-symbols) clone, then apply
   the names to each database:
   ```
   python ida_names.py "<old install>" old/names.json --symbols <cp2077-symbols> --also <last commit of the old build>
   python ida_names.py "<new install>" new/names.json --symbols <cp2077-symbols>
   idat -A "-Sida_apply_names.py old/names.json" old/Cyberpunk2077.exe.i64
   ```
4. **Export each database with Diaphora, one IDA at a time** (each takes 12 to 14 GB; two at once ran a 64 GB
   machine out of memory). About 2.5 hours each:
   ```
   DIAPHORA_AUTO=1 DIAPHORA_USE_DECOMPILER=1 DIAPHORA_EXPORT_FILE=old/diaphora.sqlite idat -A -S<diaphora>/diaphora.py old/Cyberpunk2077.exe.i64
   ```
   Compare the exported function count with IDA's: an interrupted export that resumes can finish having written
   nothing.
5. **Diff inside IDA** (parallel heuristics; install `cdifflib` into IDA's Python first):
   ```
   DIAPHORA_DIR=<diaphora> DIAPHORA_SLOW_HEURISTICS=False DIAPHORA_DB1=old/diaphora.sqlite DIAPHORA_DB2=new/diaphora.sqlite \
     DIAPHORA_OUT=old-vs-new.diaphora idat -A -L<log> -Sida_diaphora_diff.py old/Cyberpunk2077.exe.i64
   ```
6. **Build the map:**
   ```
   python build_map.py --old-names old/names.json --new-names new/names.json --old-db old/diaphora.sqlite \
     --new-db new/diaphora.sqlite --diaphora old-vs-new.diaphora --old-exe old/Cyberpunk2077.exe --out map.csv
   ```
