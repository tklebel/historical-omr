"""Cut a printed score page into systems and count the measures of each system (classical image processing, CPU).
Used by eval/ingest_openscore_dev2.py (second dev set, D-2026-11-06-c). Page width 1024 px.

systems(gray) -> list of {"top", "bottom", "x0", "x1", "n_staves", "bars": [x...]} ; the caller checks the total measure
count against the ground truth and drops the page when it does not match. Nothing here is trusted on its own.
"""
import cv2
import numpy as np


def deskew(gray):
    """Rotate by the angle in [-1.5, 1.5] degrees that maximises the sharpness of the horizontal projection (staff lines)."""
    h, w = gray.shape
    b = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1].astype(np.float32)
    best, ba = -1, 0.0
    for a in np.arange(-1.5, 1.51, 0.25):
        m = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1)
        r = cv2.warpAffine(b, m, (w, h))
        v = np.var(np.diff(r.sum(1)))
        if v > best:
            best, ba = v, a
    m = cv2.getRotationMatrix2D((w / 2, h / 2), ba, 1)
    return cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255), ba


def _binary(gray):
    _, b = cv2.threshold(gray, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    return b.astype(np.uint8)


def _runs(mask):
    """[(start, end)] of consecutive True entries (end inclusive)."""
    idx = np.flatnonzero(mask)
    if not len(idx):
        return []
    cuts = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[idx[0], idx[cuts + 1]]
    ends = np.r_[idx[cuts], idx[-1]]
    return list(zip(starts, ends))


def staves(b):
    """Staves as (y_top_line, y_bottom_line, spacing): the page spacing is the autocorrelation peak of the opened row profile,
    a staff is a local maximum of the five-line comb score (each line looked up within +-1 row), so a faint line does not lose the staff."""
    h, w = b.shape
    opened = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(30, w // 25), 1)))
    prof = opened.sum(1).astype(float)
    prof = np.maximum(prof, np.roll(prof, 1) * 0.0)
    ac = [float(np.dot(prof[:-l], prof[l:])) for l in range(5, 17)]
    sp = 5 + int(np.argmax(ac))
    pm = np.maximum(np.maximum(prof, np.roll(prof, 1)), np.roll(prof, -1))   # +-1 row tolerance
    score = np.zeros(h)
    for y in range(h - 4 * sp - 1):
        score[y] = sum(pm[y + k * sp] for k in range(5)) / 5
    thr = 0.25 * w
    out, y = [], 0
    cand = np.flatnonzero(score > thr)
    used = np.zeros(h, bool)
    for y in sorted(cand, key=lambda y: -score[y]):
        if used[max(0, y - 2 * sp):y + 6 * sp].any():
            continue
        # snap to the actual line rows: the first and last rows of the comb
        out.append((float(y), float(y + 4 * sp), float(sp)))
        used[y:y + 4 * sp + 1] = True
    return sorted(out)


def systems(gray, through=True, tstaff=0.8, tgap=0.7, ends=False, deskewed=False):
    if not deskewed:
        gray, _ = deskew(gray)
    b = _binary(gray)
    h, w = b.shape
    st = staves(b)
    if not st:
        return []
    cols = b.sum(0)
    # staff x extent: columns where opened lines exist, taken from the first staff
    opened = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, w // 12), 1)))
    groups, cur = [], [st[0]]
    for a, nxt in zip(st, st[1:]):
        sp = a[2]
        top, bot = int(a[1]), int(nxt[0])
        x0 = _staff_x(opened, a)
        # connected when a vertical line near the staff start spans the gap between the two staves
        band = b[top:bot + 1, max(0, x0 - 8):x0 + 14]
        connected = band.shape[0] > 0 and band.mean(0).max() > 0.9
        if connected:
            cur.append(nxt)
        else:
            groups.append(cur)
            cur = [nxt]
    groups.append(cur)
    out = []
    for g in groups:
        x0 = _staff_x(opened, g[0])
        x1 = _staff_x(opened, g[0], right=True)
        top, bot = g[0][0], g[-1][1]
        sp = g[0][2]
        out.append({"top": float(top), "bottom": float(bot), "x0": x0, "x1": x1, "n_staves": len(g),
                    "spacing": sp, "bars": _barlines(b, g, x0, x1, through, tstaff, tgap, ends)})
    return out


def _staff_x(opened, s, right=False):
    y = int(round((s[0] + s[1]) / 2))
    row = opened[max(0, y - int(s[2] * 2)):y + int(s[2] * 2) + 1].max(0)
    idx = np.flatnonzero(row)
    return int(idx[-1] if right else idx[0])


def _barlines(b, g, x0, x1, through=True, tstaff=0.8, tgap=0.7, ends=False):
    """x of barlines inside a system: columns that are dark over the full height of EVERY staff of the system
    (5 lines, so a stem rarely qualifies), merged within 3 px; the double bar at a final or repeat counts once
    (thin+thick merged within 14 px). Left system line (x0) is not a bar."""
    b = cv2.dilate(b, np.ones((1, 5), np.uint8))   # barlines slant by a few px over a system
    ok = np.ones(b.shape[1], bool)
    for top, bot, sp in g:
        seg = b[int(round(top)):int(round(bot)) + 1, :]
        ok &= seg.mean(0) > tstaff
    if through:
        for a, c in zip(g, g[1:]):
            gap = b[int(round(a[1])):int(round(c[0])) + 1, :]
            ok &= gap.mean(0) > tgap
    if ends:   # a barline stops at the staff lines; a stem runs on to its notehead
        t, bt = int(round(g[0][0])), int(round(g[-1][1]))
        sp = g[0][2]
        above = b[max(0, t - int(sp * 0.9)):t - 1, :].mean(0) if t > 3 else np.zeros(b.shape[1])
        below = b[bt + 2:bt + int(sp * 0.9), :].mean(0)
        ok &= (above < 0.5) & (below < 0.5)
    xs = [x for x in np.flatnonzero(ok) if x > x0 + 25]
    bars = []
    for x in xs:
        if bars and x - bars[-1][-1] <= 14:
            bars[-1].append(x)
        else:
            bars.append([x])
    return [float(np.mean(a)) for a in bars]


CONFIGS = [dict(through=True, tstaff=0.8, tgap=0.7), dict(through=True, tstaff=0.7, tgap=0.6), dict(through=True, tstaff=0.92, tgap=0.9),
           dict(through=False, tstaff=0.8, tgap=0.0), dict(through=True, tstaff=0.8, tgap=0.7, ends=True)]


def cut_page(gray, n_staves, n_measures):
    """First config of CONFIGS whose systems all have n_staves staves and whose bar counts add up to n_measures:
    (systems, config index) or (None, reason)."""
    gray, _ = deskew(gray)
    reason = "no_match"
    for i, cfg in enumerate(CONFIGS):
        sy = systems(gray, deskewed=True, **cfg)
        if not sy:
            return None, "no_staves"
        if any(x["n_staves"] != n_staves or not x["bars"] for x in sy):
            reason = "staves_per_system"
            continue
        if sum(len(x["bars"]) for x in sy) == n_measures:
            return sy, i
    return None, reason
