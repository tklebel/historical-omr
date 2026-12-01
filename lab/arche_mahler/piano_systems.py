"""units.json -> systems.piano.json (only the braced grand staff of each system, in the page reader's format) + voice activity per system.
Voice activity = share of dark pixels in the band between the voice staff and the piano's upper staff, where the sung text is printed."""
import glob, json, sys
import cv2
W = sys.argv[1]
units = {}
for f in sorted(glob.glob(f"{W}/work/units.[0-9]*.json")): units.update(json.load(open(f)))
units = dict(sorted(units.items()))
man = {json.loads(l)["page_id"]: json.loads(l)["image"] for l in open(f"{W}/work/manifest.jsonl")}
piano, act, odd = {}, {}, []
for pid, p in units.items():
    syss, rows = [], []
    img = cv2.imread(man[pid], cv2.IMREAD_GRAYSCALE) if p["systems"] else None
    for k, s in enumerate(p["systems"]):
        g = [u for u in s["units"] if u["grand"]]; v = [u for u in s["units"] if not u["grand"]]
        if len(g) != 1 or len(v) != 1 or v[0]["box"][1] > g[0]["box"][1]:
            odd.append((pid, k, [("G" if u["grand"] else "s") for u in s["units"]]))
        if not g:   # no braced pair found: keep the whole system as before
            xs = [u["box"] for u in s["units"]]
            syss.append({"box": [min(b[0] for b in xs), min(b[1] for b in xs), max(b[2] for b in xs), max(b[3] for b in xs)], "n_staves": len(xs), "unit": s["units"][0]["unit"], "piano_only": False})
            continue
        gb = g[-1]
        syss.append({"box": gb["box"], "n_staves": 2, "unit": gb["unit"], "piano_only": True})
        if v:
            vb, u = v[0]["box"], v[0]["unit"]
            y0, y1 = round(vb[3] + 1.2 * u), round(gb["box"][1] - 1.5 * u)
            x0, x1 = round(max(vb[0], gb["box"][0]) + 6 * u), round(min(vb[2], gb["box"][2]))
            band = img[y0:y1, x0:x1] if y1 > y0 + 4 else None
            staff = img[round(vb[1] - u):round(vb[3] + u), x0:x1]
            thr = 0.6 * float(cv2.GaussianBlur(img, (0, 0), 25)[round((vb[1] + gb["box"][3]) / 2), round((x0 + x1) / 2)])
            rows.append({"k": k, "text_ink": None if band is None else round(float((band < thr).mean()), 4), "voice_staff_ink": round(float((staff < thr).mean()), 4)})
    piano[pid] = {"status": p["status"], "systems": syss}
    act[pid] = rows
json.dump(piano, open(f"{W}/work/systems.piano.json", "w"))
json.dump(act, open(f"{W}/work/voice_activity.json", "w"))
print("pages", len(piano), "systems", sum(len(p["systems"]) for p in piano.values()), "piano-only", sum(s["piano_only"] for p in piano.values() for s in p["systems"]), "odd", odd)
for pid, rows in act.items():
    if rows: print(pid, "text_ink", [r["text_ink"] for r in rows], "voice_staff_ink", [r["voice_staff_ink"] for r in rows])
