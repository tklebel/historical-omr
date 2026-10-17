"""G7 shortcut probe: a label property that paper tone / contrast / noise can predict across songs is flagged; one they
cannot predict is not; a tone shared only within a song (group identity) is not mistaken for a shortcut."""
import numpy as np

from eval.shortcut_probe import FEATURES, group_folds, nuisance_features, probe


def page(rnd, tone, h=60, w=200):
    img = np.clip(rnd.normal(tone, 6, (h, w)), 0, 255)
    img[20:22, :] = 20   # a staff line and a note head in one ink colour, as printed ink is
    img[15:25, 50:56] = 20
    return img.astype(np.uint8)


def dataset(rnd, tone_of, n_groups=40, per_group=8):
    X, y, g = [], [], []
    for gi in range(n_groups):
        for _ in range(per_group):
            label = int(rnd.integers(2))
            X.append(nuisance_features(page(rnd, tone_of(gi, label))))
            y.append(label)
            g.append(gi)
    return np.array(X), np.array(y), np.array(g)


def test_paper_tone_that_follows_the_label_is_flagged():
    rnd = np.random.default_rng(0)
    r = probe(*dataset(rnd, lambda gi, label: 200 + 12 * label))
    assert r["shortcut"] and r["balanced_acc"] > 0.9


def test_paper_tone_unrelated_to_the_label_is_not_flagged():
    rnd = np.random.default_rng(1)
    r = probe(*dataset(rnd, lambda gi, label: 200 + rnd.normal(0, 8)))
    assert not r["shortcut"] and r["ci95"][0] < r["chance"] + 0.05


def test_a_tone_that_only_identifies_the_song_is_not_a_shortcut():
    rnd = np.random.default_rng(2)
    song_tone = rnd.normal(200, 15, 40)
    song_label = rnd.integers(2, size=40)
    X, y, g = [], [], []
    for gi in range(40):
        for _ in range(8):
            X.append(nuisance_features(page(rnd, song_tone[gi])))
            y.append(int(song_label[gi]))
            g.append(gi)
    r = probe(np.array(X), np.array(y), np.array(g))
    assert not r["shortcut"]


def test_features_ignore_image_size():
    rnd = np.random.default_rng(3)
    a = nuisance_features(page(rnd, 210, 60, 200))
    b = nuisance_features(page(rnd, 210, 120, 600))
    assert np.allclose(a, b, atol=1.5)


def test_three_classes_use_one_third_as_chance():
    rnd = np.random.default_rng(4)
    X = rnd.normal(size=(300, 4))
    r = probe(X, rnd.integers(3, size=300), np.arange(300) // 6)
    assert r["chance"] == 1 / 3 and not r["shortcut"]


def test_folds_hold_whole_groups():
    groups = np.repeat(np.arange(23), 7)
    f = group_folds(groups, 5, np.random.default_rng(0))
    assert all(len(set(f[groups == g])) == 1 for g in range(23)) and len(set(f)) == 5


def test_a_tone_shift_on_a_rare_class_is_still_flagged():
    rnd = np.random.default_rng(5)
    X, y, g = [], [], []
    for gi in range(60):
        for _ in range(10):
            label = int(rnd.random() < 0.1)
            X.append(nuisance_features(page(rnd, 200 + rnd.normal(0, 8) + 8 * label)))
            y.append(label)
            g.append(gi)
    assert probe(np.array(X), np.array(y), np.array(g))["shortcut"]


def test_a_null_result_slightly_above_chance_is_not_flagged():
    rnd = np.random.default_rng(7)   # this draw lands 0.517 (CI 0.459-0.571): above chance, inside the margin
    r = probe(*dataset(rnd, lambda gi, label: 200 + rnd.normal(0, 8)))
    assert r["ci95"][0] > r["chance"] - 0.05 and not r["shortcut"]


def test_features_do_not_count_the_notes():
    """Same paper and ink, 3 vs 30 note heads with grey (anti-aliased) edges: the features must not see the difference."""
    def notes_page(rnd, n):
        img = np.clip(rnd.normal(210, 6, (80, 400)), 0, 255)
        img[40:42, :] = 25
        for x in np.linspace(10, 380, n).astype(int):
            img[33:45, x - 1:x + 9] = 120   # grey edge
            img[34:44, x:x + 8] = 20
        return img.astype(np.uint8)
    rnd = np.random.default_rng(8)
    few = np.mean([nuisance_features(notes_page(rnd, 3)) for _ in range(5)], axis=0)
    many = np.mean([nuisance_features(notes_page(rnd, 30)) for _ in range(5)], axis=0)
    assert np.allclose(few, many, atol=1.0), dict(zip(FEATURES, np.round(many - few, 2)))
