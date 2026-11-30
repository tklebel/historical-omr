"""Build the error-anatomy page for the clean drawn pictures from anatomy_drawn.json. usage: python make_anatomy_html.py anatomy_drawn.json out.html"""
import json, sys, base64, difflib, html, re, collections
from pathlib import Path
import cv2

D = json.load(open(sys.argv[1])); S = D["summary"]; rows = D["rows"]
by = {r["page_id"]: r for r in rows}

def img_b64(path, width=1100):
    im = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    h, w = im.shape; im = cv2.resize(im, (width, max(1, round(h * width / w))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 72])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()

def diff_html(truth, pred, maxlen=260):
    sm = difflib.SequenceMatcher(a=truth, b=pred, autojunk=False); out = []; n = 0
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            seg = truth[i1:i2]
            if len(seg) > 14: seg = seg[:6] + ["…"] + seg[-6:]
            out.append(" ".join(html.escape(t) for t in seg)); n += len(seg)
        elif op == "delete": out.append('<del>' + " ".join(html.escape(t) for t in truth[i1:i2]) + '</del>'); n += i2 - i1
        elif op == "insert": out.append('<ins>' + " ".join(html.escape(t) for t in pred[j1:j2]) + '</ins>'); n += j2 - j1
        else: out.append('<del>' + " ".join(html.escape(t) for t in truth[i1:i2]) + '</del> <ins>' + " ".join(html.escape(t) for t in pred[j1:j2]) + '</ins>'); n += i2 - i1
        if n > maxlen: out.append("<span class=mut>… (cut)</span>"); break
    return " ".join(out)

def tuplet_printed(gt_path):
    t = Path(gt_path).read_text()
    return t.count('<tuplet'), t.count('show-number="none"')

# pick examples
tup = sorted([r for r in rows if r["has_tuplet"] and r["ned_drawn"] > 0.25 and r["n_truth"] < 420], key=lambda r: -r["ned_drawn"])
ex_tuplet = tup[len(tup) // 2] if tup else None
dur = sorted([r for r in rows if not r["has_tuplet"] and r["ned_drawn"] > 0.15 and r["n_truth"] < 420], key=lambda r: -r["ned_drawn"])
ex_dur = dur[len(dur) // 2] if dur else None
longl = sorted([r for r in rows if r["n_truth"] > 500 and r["ned_drawn"] > 0.2], key=lambda r: -r["ned_drawn"])
ex_long = longl[len(longl) // 2] if longl else None
worse = sorted([r for r in rows if r["ned_drawn"] > r["ned_scan"] + 0.08 and r["n_truth"] < 420], key=lambda r: -(r["ned_drawn"] - r["ned_scan"]))
ex_worse = worse[0] if worse else None
exact = sorted([r for r in rows if r["truth"] == r["pred"] and r["ned_drawn"] > 0.04], key=lambda r: -r["ned_drawn"])
ex_exact = exact[0] if exact else None

gt_of = {r["page_id"]: None for r in rows}
man = {m["page_id"]: m for m in map(json.loads, (Path(__file__).resolve().parent.parent / "data/eval/olimpic-drawn/manifest.jsonl").read_text().splitlines())}

def example(r, title, why):
    if not r: return ""
    nt, nn = tuplet_printed(man[r["page_id"]]["gt"])
    errs = ", ".join(f"{k} {v}" for k, v in sorted(r["errors_drawn"].items(), key=lambda kv: -kv[1])[:6])
    return f"""<section class=ex><h3>{html.escape(title)} <span class=mono>{r['page_id']}</span></h3>
<p>{html.escape(why)}</p>
<img src="{img_b64(r['image'])}" alt="clean drawn line {r['page_id']}">
<table class=kv><tr><td>score on this clean picture</td><td class=mono>{r['ned_drawn']:.3f}</td><td>on its scan</td><td class=mono>{r['ned_scan']:.3f}</td></tr>
<tr><td>tokens truth / prediction</td><td class=mono>{r['n_truth']} / {r['n_pred']}</td><td>measures truth / prediction</td><td class=mono>{r['meas_truth']} / {r['meas_pred']}</td></tr>
<tr><td>tuplet marks in the truth file</td><td class=mono>{nt}</td><td>of which printed without a number</td><td class=mono>{nn}</td></tr>
<tr><td colspan=4>scorer's error types: {html.escape(errs)}</td></tr></table>
<div class=diff><span class=lbl>truth versus model, word by word (<del>missing</del>, <ins>invented</ins>)</span><br>{diff_html(r['truth'], r['pred'])}</div>
</section>"""

tk = S["truth_tokens_by_kind"]; rep = S["replaced_truth_tokens_by_kind"]; dl = S["deleted_truth_tokens_by_kind"]; ins = S["inserted_pred_tokens_by_kind"]
kinds = ["tuplet", "duration", "pitch", "rest", "voice/staff", "backup/forward", "beam/stem", "slur/tie", "ornament/articulation", "accidental", "chord", "dot", "measure", "key/clef/time"]
def bar_rows():
    out = []; mx = max(rep.get(k, 0) + dl.get(k, 0) + ins.get(k, 0) for k in kinds)
    for k in kinds:
        a, b, c = rep.get(k, 0), dl.get(k, 0), ins.get(k, 0); tot = a + b + c
        w = lambda v: round(520 * v / mx, 1)
        share = 100 * (a + b) / tk[k] if tk.get(k) else 0
        out.append(f'<tr><td>{html.escape(k)}</td><td><svg viewBox="0 0 560 16" width="100%" height="16"><rect x="0" y="2" width="{w(a)}" height="12" fill="var(--rep)"/><rect x="{w(a)}" y="2" width="{w(b)}" height="12" fill="var(--del)"/><rect x="{w(a)+w(b)}" y="2" width="{w(c)}" height="12" fill="var(--ins)"/></svg></td><td class=mono>{tot:,}</td><td class=mono>{share:.1f}%</td></tr>')
    return "\n".join(out)

bk = S["ned_drawn_buckets"]
page = f"""<title>Clean-picture errors</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root{{--bg:#f7f8fa;--panel:#fff;--fg:#1b1f2a;--muted:#5b6475;--line:#d9dde6;--accent:#2a4d9b;--rep:#c98a1b;--del:#a63d2f;--ins:#2d7a4f;--del-bg:#f6e4e0;--ins-bg:#dff0e6;
--sans:"IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}}
@media (prefers-color-scheme: dark){{:root:not([data-theme="light"]){{--bg:#141720;--panel:#1c2030;--fg:#e8eaf0;--muted:#a3aabb;--line:#30364a;--accent:#8fb0ff;--rep:#f0c04a;--del:#ff8f7d;--ins:#7fd1a0;--del-bg:#3b2521;--ins-bg:#1c3327;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#141720;--panel:#1c2030;--fg:#e8eaf0;--muted:#a3aabb;--line:#30364a;--accent:#8fb0ff;--rep:#f0c04a;--del:#ff8f7d;--ins:#7fd1a0;--del-bg:#3b2521;--ins-bg:#1c3327;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font-family:var(--sans);font-size:16px;line-height:1.5;margin:0}}
.wrap{{max-width:900px;margin:0 auto;padding-block:32px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
h1{{font-size:1.9rem;line-height:1.15;margin:0 0 8px;font-weight:600;text-wrap:balance}} h2{{font-size:1.2rem;margin:36px 0 10px;font-weight:600}} h3{{font-size:1.05rem;margin:0 0 6px;font-weight:600}}
p{{max-width:70ch;margin:0 0 12px}} .sub{{color:var(--muted)}} .mono{{font-family:var(--mono);font-size:.9em;font-variant-numeric:tabular-nums}} .mut{{color:var(--muted)}}
.verdict{{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--accent);padding:14px 18px;margin:18px 0}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}} td,th{{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}} th{{color:var(--muted);font-weight:500;font-size:.8rem;text-transform:uppercase;letter-spacing:.04em}}
.tw{{overflow-x:auto;margin:10px 0}} .legend span{{display:inline-block;width:12px;height:12px;margin:0 4px 0 12px;vertical-align:middle}}
.ex{{background:var(--panel);border:1px solid var(--line);padding:16px;margin:18px 0}} .ex img{{width:100%;height:auto;border:1px solid var(--line);background:#fff;margin:8px 0}}
.kv td:nth-child(odd){{color:var(--muted);width:30%}} .diff{{font-family:var(--mono);font-size:.78rem;line-height:1.7;word-break:break-word;margin-top:10px;max-height:260px;overflow:auto;border-top:1px solid var(--line);padding-top:8px}}
.lbl{{font-family:var(--sans);color:var(--muted);font-size:.85rem}} del{{background:var(--del-bg);color:var(--del);text-decoration:line-through}} ins{{background:var(--ins-bg);color:var(--ins);text-decoration:none}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:12px 0}} .tile{{background:var(--panel);border:1px solid var(--line);padding:12px 14px}} .tile b{{font-size:1.5rem;font-family:var(--mono);display:block}} .tile span{{color:var(--muted);font-size:.85rem}}
.src{{font-size:.8rem;color:var(--muted);margin-top:28px}}
</style>
<div class=wrap>
<div class=sub>historical-omr, 2026-11-30, companion to PR #129</div>
<h1>What still goes wrong when the picture is perfect</h1>
<p class=sub>The best SMT (round C start 0, 0.1967 on the scans) read the clean drawn twin of each tuning line. These pages compare its output, word by word, with the true LMX of the same line. 1,392 lines, one model, our run, not audited.</p>

<div class=verdict><p><b>On clean pictures the model does not lose measures and barely misreads pitches. It loses the rhythm, and almost always because of tuplets.</b> Lines with a tuplet in the truth score 0.227; lines without score 0.080, of which about 0.03 is the format floor. The single largest error is a tuplet mark the model leaves out: 5,266 of the 15,772 tuplet words in the truth are missing from its output. The measure count is right on 1,382 of 1,392 lines, and 449 lines are word-for-word identical to the truth.</p>
<p><b>The tuplet problem is not a clean-picture artefact.</b> The same lines are worse on the scans: lines with tuplets 0.373 scanned against 0.289 clean (mean of 3 starts, pooled), lines without 0.136 against 0.086. On the scans the model writes 9,741 of the 15,772 tuplet words, on the clean pictures 10,588. One caution the pictures showed: on line o0593 the old print has a "6" over each sextuplet and the clean OLiMPiC drawing prints no number at all, so part of the clean-picture tuplet misses are the renderer's, not the model's; the scan gap on tuplet lines (0.084) is therefore a lower bound.</p></div>

<div class=tw><table><tr><th>lines</th><th>scanned (mean of 3 starts)</th><th>clean drawn</th><th>gap</th></tr>
<tr><td>without tuplets (1,078)</td><td class=mono>0.1356</td><td class=mono>0.0864</td><td class=mono>+0.049</td></tr>
<tr><td>with tuplets (314)</td><td class=mono>0.3731</td><td class=mono>0.2893</td><td class=mono>+0.084</td></tr>
<tr><td>all (1,392)</td><td class=mono>0.2049</td><td class=mono>0.1460</td><td class=mono>+0.059</td></tr></table></div>
<p>Take the format floor (about 0.03) off the clean column: a line without tuplets carries about 0.05 of reading error on a perfect picture and about 0.10 on its scan; a line with tuplets carries about 0.26 and 0.34. Tuplets are 23% of the lines and the largest single lever on both picture types.</p>

<div class=cols>
<div class=tile><b>{S['exact_token_match']}</b><span>of 1,392 lines word-for-word identical to the truth (they still score about 0.03: the markings LMX cannot write)</span></div>
<div class=tile><b>{S['measure_count_pred_minus_truth'].get('0',0)}</b><span>lines with the right number of measures (9 have one extra, 1 has two)</span></div>
<div class=tile><b>0.227 / 0.080</b><span>mean per-line score, lines with tuplets ({S['n_tuplet_lines']}) / without ({S['n_nontuplet_lines']})</span></div>
<div class=tile><b>1.3%</b><span>of pitch words replaced by another pitch (1,069 of 79,237)</span></div>
</div>

<h2>1. Which words go wrong</h2>
<p>Every word of the truth is one of these kinds. Bars: words of that kind the model <span class=legend><span style="background:var(--rep)"></span>replaced</span>, <span class=legend><span style="background:var(--del)"></span>left out</span>, or <span class=legend><span style="background:var(--ins)"></span>invented</span>, summed over 1,392 lines. The last column is replaced plus left out, as a share of all truth words of that kind.</p>
<div class=tw><table><tr><th>kind of word</th><th>errors</th><th>count</th><th>share of truth</th></tr>
{bar_rows()}
</table></div>
<p>Tuplet words are 4% of the truth but 36% of them are missing or wrong. Durations are next (2,721 left out, 1,891 invented), which is the same disease: when a triplet is read as plain eighths, the bar no longer adds up and the following durations shift. Pitches, the thing a scan would hurt, are nearly right.</p>

<h2>2. How bad is each line</h2>
<div class=tw><table><tr><th>per-line score on the clean picture</th><th>lines</th></tr>
<tr><td>exactly 0</td><td class=mono>{bk.get('0',0)}</td></tr><tr><td>below 0.05 (format floor only)</td><td class=mono>{bk.get('<0.05',0)}</td></tr><tr><td>0.05 to 0.15</td><td class=mono>{bk.get('<0.15',0)}</td></tr><tr><td>0.15 to 0.30</td><td class=mono>{bk.get('<0.3',0)}</td></tr><tr><td>0.30 and above</td><td class=mono>{bk.get('>=0.3',0)}</td></tr></table></div>
<p>More than half of the lines are already at the floor. The error is concentrated in about 280 lines, mostly the ones with tuplets.</p>

<h2>3. Five lines, picture and words</h2>
{example(ex_tuplet, "A tuplet line", "The common case. Look for the triplet groups in the picture; the words show the model writing plain eighths and the bar arithmetic drifting after that.")}
{example(ex_dur, "A line without tuplets that still goes wrong", "The second case: a duration or a rest read wrong, then the following words shift.")}
{example(ex_long, "A long line", "Long lines stay the worst on clean pictures too (long third 0.194 against short third 0.068).")}
{example(ex_worse, "Worse on the clean picture than on the scan", "91 lines of start 0 are worse clean than scanned by more than 0.05, 35 of them tuplet lines. This one is the largest gap among the shorter lines. On o0593 (not shown) the scan prints a 6 over each sextuplet and the clean drawing prints nothing, so for some of these the clean picture really is harder.")}
{example(ex_exact, "Word-for-word correct, still scored", "The format floor: the model's words equal the truth's words exactly, and the scorer still charges for the dynamics, hairpins and pedal marks LMX has no word for.")}

<h2>4. What follows</h2>
<p>Scan realism can win at most the scan gap, 0.05 on ordinary lines and at least 0.08 on tuplet lines. The larger, picture-independent part is rhythm: tuplet groups the model does not mark, and bar lengths that stop adding up after one such slip. Whether the number is printed does not decide it: the 76 tuplet lines whose edition flags some groups as printed without a number score 0.215 on clean pictures, the 238 fully numbered ones 0.231. That is exactly what bar-sum reranking of the beam attacks (0.1967 to 0.1743 on this same start, colleagues' result today), and what training with tuplet numbers hidden (the olimpic-tuplet-hidden-lmx set, 8,000 lines, built 2026-11-24, never trained on) and with more tuplet-heavy lines would teach. The 0.018 of markings needs a bigger output alphabet (LMX-plus, issue #131).</p>

<p class=src>Pictures: OLiMPiC 1.0 synthetic (UFAL Charles University, CC BY-SA), the drawn twins of the scanned test lines. Words: the authors' LMX file of each sample against train/runs/beat2.agerender.s0/pred/olimpic-drawn.tuning.jsonl; alignment by difflib on tokens, which is not the scorer (the scorer compares the converted MusicXML). Scores: data/eval/results/beat.agerender.drawn/olimpic-drawn.tuning.json, fingerprint 47ede4e5. Script: ops/anatomy_drawn.py and ops/make_anatomy_html.py.</p>
</div>"""
Path(sys.argv[2]).write_text(page)
print("wrote", sys.argv[2], len(page) // 1024, "KB; examples:", [r and r["page_id"] for r in (ex_tuplet, ex_dur, ex_long, ex_worse, ex_exact)])
