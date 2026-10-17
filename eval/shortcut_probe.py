"""G7 shortcut probe: can features of the image that carry no music (paper tone, paper noise, ink tone, contrast, tint)
predict a property of the label? If they can across songs, a model can learn that property without reading the notes.

Features leave out everything that measures content: image size and aspect (a longer system has more bars), and the
amount of ink (more notes, more ink). A linear classifier is trained on the features with folds split by group (song
or work), so a tone that only identifies a song does not count. Reported: balanced accuracy of the out-of-fold
predictions, chance (1 / number of classes), and a 95% bootstrap interval over groups. Flagged as a shortcut iff the
interval's lower bound is above chance + MARGIN (written 2026-10-17 before the first real measurement).
"""
import numpy as np

MARGIN = 0.05
EDGE = 2
FEATURES = ("paper_mean", "paper_std", "paper_p5", "paper_p95", "paper_noise", "ink_mean", "contrast",
            "tint_r", "tint_g", "tint_b")


def _dilate(mask: np.ndarray, r: int) -> np.ndarray:
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return out


def nuisance_features(img: np.ndarray) -> np.ndarray:
    """img: HxW gray or HxWx3 RGB, 0-255. Ink = pixels below the midpoint of the 1st percentile and the median. Paper =
    the rest, minus every pixel within EDGE px of ink: grey anti-aliased glyph edges would otherwise make paper spread
    track the number of notes (measured on olimpic-scanned-calib 2026-10-17). Ink tone = 10th percentile of ink, the
    solid-ink colour, which does not move with how many filled heads vs thin lines a page has."""
    rgb = img.astype(np.float64) if img.ndim == 3 else np.repeat(img[..., None].astype(np.float64), 3, axis=2)
    gray = rgb.mean(axis=2)
    t = (np.percentile(gray, 1) + np.median(gray)) / 2
    ink = gray < t
    paper = ~_dilate(ink, EDGE)
    if not paper.any():
        paper = ~ink
    pv = gray[paper]
    neighbours = paper[:, 1:] & paper[:, :-1]
    noise = np.abs(np.diff(gray, axis=1))[neighbours].mean() if neighbours.any() else 0.0
    ink_mean = np.percentile(gray[ink], 10) if ink.any() else pv.mean()
    tint = [rgb[..., c][paper].mean() - pv.mean() for c in range(3)]
    return np.array([pv.mean(), pv.std(), np.percentile(pv, 5), np.percentile(pv, 95), noise, ink_mean,
                     pv.mean() - ink_mean, *tint])


def _fit_predict(Xtr, ytr, Xte, k, steps=500, lr=0.5, l2=1e-3):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    A, B = (Xtr - mu) / sd, (Xte - mu) / sd
    A, B = np.hstack([A, np.ones((len(A), 1))]), np.hstack([B, np.ones((len(B), 1))])
    Y = np.eye(k)[ytr]
    w_class = len(ytr) / (k * np.maximum(Y.sum(0), 1))   # class weights, so the majority class is not a free win
    sample_w = (Y * w_class).sum(1, keepdims=True)
    W = np.zeros((A.shape[1], k))
    for _ in range(steps):
        Z = A @ W
        P = np.exp(Z - Z.max(1, keepdims=True))
        P /= P.sum(1, keepdims=True)
        W -= lr * (A.T @ ((P - Y) * sample_w) / len(A) + l2 * W)
    return (B @ W).argmax(1)


def _balanced_acc(y, pred, k):
    return float(np.mean([np.mean(pred[y == c] == c) for c in range(k) if (y == c).any()]))


def group_folds(groups: np.ndarray, folds: int, rnd) -> np.ndarray:
    """Fold index per row; every group lands whole in one fold."""
    uniq = rnd.permutation(np.unique(groups))
    fold_of = {g: i % folds for i, g in enumerate(uniq)}
    return np.array([fold_of[g] for g in groups])


def probe(X: np.ndarray, y: np.ndarray, groups: np.ndarray, folds: int = 5, n_boot: int = 1000, seed: int = 0) -> dict:
    """y: integer class labels 0..k-1. Folds hold whole groups."""
    rnd = np.random.default_rng(seed)
    k = int(y.max()) + 1
    f = group_folds(groups, folds, rnd)
    uniq = np.unique(groups)
    pred = np.empty_like(y)
    for i in range(folds):
        pred[f == i] = _fit_predict(X[f != i], y[f != i], X[f == i], k)
    idx = {g: np.flatnonzero(groups == g) for g in uniq}
    boots = sorted(_balanced_acc(y[s], pred[s], k) for s in
                   (np.concatenate([idx[g] for g in rnd.choice(uniq, len(uniq))]) for _ in range(n_boot)))
    chance = 1 / k
    ci = [boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot)]]
    return {"balanced_acc": _balanced_acc(y, pred, k), "ci95": ci, "chance": chance, "n": len(y),
            "n_groups": len(uniq), "shortcut": ci[0] > chance + MARGIN}
