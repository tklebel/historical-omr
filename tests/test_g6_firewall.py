"""G6 proofs: a test page re-scanned, re-cropped, and transposed into the training pool is caught by the
key meant for it; arrangements/reprints are caught by work identity; different works are NOT merged."""
import io
import random

import music21 as m21
import pytest
from PIL import Image, ImageFilter

from firewall import keys as fw

WORKS = ["bach/bwv66.6", "bach/bwv7.7", "bach/bwv10.7", "bach/bwv11.6", "bach/bwv14.5",
         "bach/bwv17.7", "bach/bwv18.5-lz", "bach/bwv19.7", "bach/bwv20.11", "bach/bwv20.7"]


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    from synth.render import render_pages
    d = tmp_path_factory.mktemp("render")
    out = {}
    for w in WORKS:
        s = m21.converter.parse(m21.corpus.getWork(w))
        p = d / (w.replace("/", "_") + ".musicxml")
        s.write("musicxml", fp=str(p), makeNotation=False)
        out[w] = (s, render_pages(p)[0])
    return out


def rescan(img, seed=0):
    rnd = random.Random(seed)
    g = img.rotate(0.8, fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    px = g.load()
    w, h = g.size
    for _ in range(w * h // 50):  # salt-and-pepper speckle
        px[rnd.randrange(w), rnd.randrange(h)] = rnd.choice((0, 255))
    buf = io.BytesIO()
    g.save(buf, "JPEG", quality=55)
    return Image.open(buf)


def recrop(img):
    w, h = img.size
    return img.crop((int(w * .05), int(h * .04), int(w * .96), int(h * .95))).resize((int(w * .8), int(h * .8)))


def test_image_and_symbolic_keys_separate_positives_from_negatives(pages):
    test_w = WORKS[0]
    s, page = pages[test_w]
    th = fw.image_hashes(page)
    pos = {"rescan": fw.hash_distance(th, fw.image_hashes(rescan(page))),
           "recrop": fw.hash_distance(th, fw.image_hashes(recrop(page)))}
    neg = [fw.hash_distance(th, fw.image_hashes(pages[w][1])) for w in WORKS[1:]]
    print("image hamming positives", pos, "negatives", sorted(neg))
    assert max(pos.values()) < min(neg), (pos, sorted(neg))

    g = fw.interval_ngrams(s)
    sym_pos = fw.containment(g, fw.interval_ngrams(s.transpose("M3")))
    sym_neg = [fw.containment(g, fw.interval_ngrams(pages[w][0])) for w in WORKS[1:]]
    print("symbolic containment positive", sym_pos, "negatives", sorted(sym_neg))
    assert sym_pos == 1.0 and max(sym_neg) < 0.3


def test_planted_leaks_each_caught_by_their_key(pages):
    s, page = pages[WORKS[0]]
    items = {"T": {"split": "test", "meta": {"composer": "Frédéric Chopin", "title": "Prelude Op. 28 No. 4"},
                   "hashes": fw.image_hashes(page), "grams": fw.interval_ngrams(s)}}
    items["rescan"] = {"split": "train", "hashes": fw.image_hashes(rescan(page, 1))}
    items["recrop"] = {"split": "train", "hashes": fw.image_hashes(recrop(page))}
    items["transposed"] = {"split": "train", "grams": fw.interval_ngrams(s.transpose("-m3"))}
    items["arrangement"] = {"split": "train", "meta": {"composer": "Chopin, Frederic",
                                                       "title": "Préludes, Op.28/4 (arr. for guitar)"}}
    for w in WORKS[1:]:
        o, p = pages[w]
        items[w] = {"split": "train", "meta": {"composer": "J.S. Bach", "title": w},
                    "hashes": fw.image_hashes(p), "grams": fw.interval_ngrams(o)}
    leaks = fw.find_links(items, img_threshold=fw.IMG_THRESHOLD, sym_threshold=fw.SYM_THRESHOLD)
    caught = {(i, k) for a, b, k, _ in leaks for i in (a, b) if "T" in (a, b)}
    assert {("rescan", "image_hash"), ("recrop", "image_hash"), ("transposed", "symbolic"),
            ("arrangement", "work")} <= caught, leaks
    train, removed, per_key = fw.clean_split(items, leaks)
    assert removed == {"rescan", "recrop", "transposed", "arrangement"}  # and no innocent Bach chorale
    assert len(train) == len(WORKS) - 1


def test_cluster_is_transitive():
    items = {"T": {"split": "test", "meta": {"composer": "Chopin", "title": "Prelude Op. 28 No. 4"}},
             "X": {"split": "train", "meta": {"composer": "F. Chopin", "title": "Préludes op.28 no.4",
                                              "imslp_work": "Preludes, Op.28 (Chopin, Frédéric)"}},
             "Y": {"split": "train", "meta": {"imslp_work": "Preludes, Op.28 (Chopin, Frédéric)"}},
             "Z": {"split": "train", "meta": {"composer": "Chopin", "title": "Nocturne Op. 9 No. 2"}}}
    links = fw.find_links(items, img_threshold=fw.IMG_THRESHOLD, sym_threshold=fw.SYM_THRESHOLD)
    train, removed, per_key = fw.clean_split(items, links)
    assert removed == {"X", "Y"} and train == {"Z"}  # Y never matches T directly
    assert per_key == {"work": 1}


@pytest.mark.parametrize("a,b,same", [
    ({"composer": "Beethoven, Ludwig van", "title": "Piano Sonata No.14, Op.27 No.2"},
     {"composer": "L. van Beethoven", "title": "Moonlight Sonata op. 27, no. 2 - arr. for orchestra"}, True),
    ({"composer": "J.S. Bach", "title": "Prelude in C, BWV 846"},
     {"composer": "Johann Sebastian Bach", "title": "Wohltemperiertes Klavier I: Praeludium BWV846"}, True),
    ({"composer": "Mozart", "title": "Sonata K. 331"}, {"composer": "Mozart", "title": "Sonata KV 330"}, False),
    ({"composer": "W. A. Mozart", "title": "Piano Sonata K. 331"}, {"composer": "Mozart", "title": "Sonate KV 331 (Rondo alla turca)"}, True),
    ({"composer": "Beethoven", "title": "Sonata Op. 27 No. 1"}, {"composer": "Beethoven", "title": "Sonata Op. 27 No. 2"}, False),
    ({"composer": "Schubert", "title": "Sonata in A major, D 959"}, {"composer": "Haydn", "title": "Sonata D 959"}, False),
])
def test_work_identity(a, b, same):
    assert bool(fw.work_keys(a) & fw.work_keys(b)) == same, (fw.work_keys(a), fw.work_keys(b))
