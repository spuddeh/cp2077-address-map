import json, idc, ida_name, ida_auto, ida_pro

ida_auto.auto_wait()
names = json.load(open(idc.ARGV[1]))
ok = 0
for va, n in names.items():
    if ida_name.set_name(int(va, 16), n, ida_name.SN_NOWARN | ida_name.SN_NOCHECK | ida_name.SN_FORCE):
        ok += 1
print(f"apply_names: {ok} of {len(names)}")
ida_auto.auto_wait()
ida_pro.qexit(0)
