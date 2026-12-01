"""homr staff finder as ops/page_reader.py find runs it, but keeping every unit of a system (single staff or braced grand staff) with its own box.
usage (homr venv): find_units.py <manifest.jsonl> <out.json> <shard i> <n>"""
import json, sys
from pathlib import Path
from homr.main import ProcessingConfig, detect_staffs_in_image
from homr.system_repair import repair_systems
rows = [json.loads(l) for l in open(sys.argv[1])][int(sys.argv[3])::int(sys.argv[4])]
cfg = ProcessingConfig(False, False, False, False, -1, False, False, False, False)
done = {}
for r in rows:
    pid = r["page_id"]
    try:
        multi, _img, debug, _t, _n, to_input = detect_staffs_in_image(r["image"], cfg)
        multi = repair_systems(debug, multi)
        vs = abs(to_input((0, 1))[1] - to_input((0, 0))[1])
        systems = []
        for m in multi:
            units = []
            for s in m.staffs:
                p0, p1 = to_input((s.min_x, s.min_y)), to_input((s.max_x, s.max_y))
                units.append({"box": [float(min(p0[0], p1[0])), float(min(p0[1], p1[1])), float(max(p0[0], p1[0])), float(max(p0[1], p1[1]))],
                              "grand": bool(s.is_grandstaff), "unit": float(s.average_unit_size) * float(vs)})
            units.sort(key=lambda u: u["box"][1])
            systems.append({"units": units})
        systems.sort(key=lambda s: s["units"][0]["box"][1])
        done[pid] = {"status": "ok" if systems else "no_systems", "systems": systems}
    except Exception as e:  # noqa: BLE001
        done[pid] = {"status": "finder_failed", "systems": [], "error": f"{type(e).__name__}: {str(e)[:120]}"}
    Path(sys.argv[2]).write_text(json.dumps(done))
    print(pid, done[pid]["status"], [[("G" if u["grand"] else "s") for u in s["units"]] for s in done[pid]["systems"]], flush=True)
