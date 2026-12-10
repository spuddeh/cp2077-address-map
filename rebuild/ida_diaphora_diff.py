"""Run a Diaphora diff inside headless IDA, so its heuristics run in parallel.

The loaded .i64 must be the binary DIAPHORA_DB1 was exported from.
Env: DIAPHORA_DIR (the Diaphora clone), DIAPHORA_DB1 (main export), DIAPHORA_DB2 (diff export),
DIAPHORA_OUT (.diaphora results).
"""
import os, sys, time, traceback

sys.path.insert(0, os.environ["DIAPHORA_DIR"])
import idaapi
import diaphora
import diaphora_ida

db1 = os.environ["DIAPHORA_DB1"]
db2 = os.environ["DIAPHORA_DB2"]
out = os.environ["DIAPHORA_OUT"]
try:
    bd = diaphora_ida.CIDABinDiff(db1)
    bd.slow_heuristics = False
    bd.unreliable = False
    bd.experimental = True
    bd.use_trained_model = False
    bd.timeout = diaphora.config.SQL_TIMEOUT_LIMIT * max(len(bd.names) / 20000, 1)
    print(f"[ida_diaphora_diff] threads={bd.get_threads_count()} main={db1} diff={db2}", flush=True)
    t0 = time.monotonic()
    # The base class diff, not CIDABinDiff.diff: that one opens result windows,
    # which batch mode has none of.
    ok = diaphora.CBinDiff.diff(bd, db2)
    print(f"[ida_diaphora_diff] diff returned {ok} after {time.monotonic() - t0:.0f} s", flush=True)
    bd.save_results(out)
    print(f"[ida_diaphora_diff] saved {out}", flush=True)
except Exception:
    traceback.print_exc()
    sys.stdout.flush()
finally:
    idaapi.qexit(0)
