"""G6 proofs: a test page re-scanned, re-cropped, and transposed into the training pool is caught by the
key meant for it; arrangements/reprints are caught by work identity; different works are NOT merged."""
import io
import random
import tempfile
from pathlib import Path

import music21 as m21
import pytest
from PIL import Image, ImageFilter

from firewall import embed, keys as fw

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
    assert per_key == {"work": 2}  # removed items per kind: X and Y


@pytest.mark.parametrize("a,b,same", [
    ({"composer": "Beethoven, Ludwig van", "title": "Piano Sonata No.14, Op.27 No.2"},
     {"composer": "L. van Beethoven", "title": "Moonlight Sonata op. 27, no. 2 - arr. for orchestra"}, True),
    ({"composer": "J.S. Bach", "title": "Prelude in C, BWV 846"},
     {"composer": "Johann Sebastian Bach", "title": "Wohltemperiertes Klavier I: Praeludium BWV846"}, True),
    ({"composer": "Mozart", "title": "Sonata K. 331"}, {"composer": "Mozart", "title": "Sonata KV 330"}, False),
    ({"composer": "W. A. Mozart", "title": "Piano Sonata K. 331"}, {"composer": "Mozart", "title": "Sonate KV 331 (Rondo alla turca)"}, True),
    # True on purpose: a whole-opus item ("Op. 27") must meet any piece of it, so the opus-level key also links
    # Op.27 No.1 with No.2. A firewall prefers removing extra training data to leaking a test piece.
    ({"composer": "Beethoven", "title": "Sonata Op. 27 No. 1"}, {"composer": "Beethoven", "title": "Sonata Op. 27 No. 2"}, True),
    ({"composer": "Chopin", "title": "24 Preludes, Op. 28"}, {"composer": "Chopin", "title": "Prelude Op. 28 No. 4"}, True),
    ({"composer": "Chopin", "title": "24 Preludes, Op. 28"}, {"composer": "Chopin", "title": "Nocturne Op. 9 No. 2"}, False),
    ({"title": "Cantata BWV 140"}, {"composer": "J.S. Bach", "title": "Wachet auf, BWV 140"}, True),  # no composer
    ({"composer": "Haydn", "title": "Sonata Hob. XVI:35"}, {"composer": "Haydn", "title": "Sonata Hob. XVI:36"}, False),
    ({"title": "Concerto RV 269"}, {"composer": "Antonio Vivaldi", "title": "Spring, RV 269"}, True),
    ({"title": "Sonata K. 331"}, {"composer": "Mozart", "title": "Sonata K. 331"}, False),  # bare K. is ambiguous: no key
    ({"composer": "Schubert", "title": "Sonata in A major, D 959"}, {"composer": "Haydn", "title": "Sonata D 959"}, False),
    # number words and scoring words name no work (issue #20): with an opus number the title key keeps only
    # distinctive words, so "Fünf" or "String" alone must not be one
    ({"composer": "Brahms", "title": "Fünf Lieder, Op.49"}, {"composer": "Brahms", "title": "Fünf Lieder, Op.105"}, False),
    ({"composer": "Schumann", "title": "Drei Romanzen, Op.28"}, {"composer": "Schumann", "title": "Drei Romanzen, Op.94"},True),  # shared distinctive word: over-link kept, safe side
    ({"composer": "Fauré", "title": "Trois mélodies, Op.7"}, {"composer": "Fauré", "title": "Trois mélodies, Op.23"},True),  # shared distinctive word: over-link kept, safe side
    ({"composer": "Dvořák", "title": "String Quartet, Op.96"}, {"composer": "Dvořák", "title": "String Quintet, Op.97"}, False),
    ({"composer": "Mozart", "title": "Twelve Variations, K. 265"}, {"composer": "Mozart", "title": "Twelve Variations, K. 500"}, False),
    ({"composer": "Beethoven", "title": "Six Bagatelles, Op.126"}, {"composer": "Beethoven", "title": "Seven Bagatelles, Op.33"}, True),  # 'bagatelles' is distinctive: over-link kept, safe side
])
def test_work_identity(a, b, same):
    assert bool(fw.work_keys(a) & fw.work_keys(b)) == same, (fw.work_keys(a), fw.work_keys(b))


def test_items_with_no_work_key_are_reported():
    items = {"a": {"split": "train", "meta": {"title": "Sonata K. 331"}},
             "b": {"split": "train", "meta": {"composer": "Bach", "title": "BWV 846"}},
             "c": {"split": "train", "meta": {"title": "Cantata BWV 140"}}}
    assert fw.unkeyed(items) == ["a"]


# ---- symbolic containment needs enough n-grams ---------------------------------------------------------

def test_short_repeated_note_excerpt_does_not_match_an_unrelated_score(pages):
    rep = m21.stream.Score()
    part = m21.stream.Part()
    for _ in range(60):
        part.append(m21.note.Note("C4"))
    rep.insert(0, part)
    g = fw.interval_ngrams(rep)  # one n-gram (0,0,0,0,0,0); a repeated-note chorale line contains it
    assert len(g) < fw.MIN_GRAMS
    assert fw.containment(g, {(0,) * 6} | fw.interval_ngrams(pages[WORKS[0]][0])) == 0.0
    items = {"T": {"split": "test", "grams": g}, "X": {"split": "train", "grams": {(0,) * 6} | fw.interval_ngrams(pages[WORKS[0]][0])}}
    assert fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD) == []


def test_real_excerpt_of_a_chorale_still_matches_the_full_chorale(pages):
    full = pages[WORKS[0]][0]
    excerpt = full.measures(1, 6)
    ex_grams = fw.interval_ngrams(excerpt)
    assert fw.MIN_GRAMS <= len(ex_grams) < len(fw.interval_ngrams(full))
    assert fw.containment(ex_grams, fw.interval_ngrams(full)) == 1.0
    items = {"T": {"split": "test", "grams": ex_grams}, "X": {"split": "train", "grams": fw.interval_ngrams(full)}}
    assert [k for _, _, k, _ in fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD)] == ["symbolic"]


# ---- wide negatives: >= 25 works, several composers, 3 Verovio fonts --------------------------------------

WIDE = [("bach", 4), ("mozart", 3), ("beethoven", 3), ("haydn", 3), ("monteverdi", 3), ("trecento", 2),
        ("palestrina", 2), ("handel", 1), ("joplin", 1), ("schoenberg", 2), ("verdi", 1), ("schubert", 1),
        ("corelli", 1), ("cpebach", 1), ("chopin", 1), ("johnson_j_r", 1)]
FONTS = ["Leipzig", "Bravura", "Petaluma"]
CACHE = Path(tempfile.gettempdir()) / "omr_g6_wide_pages"  # regenerable render cache: first run is slow


@pytest.fixture(scope="module")
def wide_pages():
    from synth.render import render_pages
    CACHE.mkdir(exist_ok=True)
    out, k = {}, 0
    for c, n in WIDE:
        files = m21.corpus.getComposer(c)
        for i, p in enumerate(files[::max(1, len(files) // n)][:n]):
            name, png = f"{c}{i}", CACHE / f"{c}{i}.png"
            if not png.exists():
                try:
                    s = m21.converter.parse(p)
                    xml = CACHE / f"{name}.musicxml"
                    s.write("musicxml", fp=str(xml), makeNotation=False)
                    render_pages(xml, options={"font": FONTS[k % 3]})[0].save(png)
                except Exception:  # a few corpus files music21 cannot export; the list below must still be wide
                    continue
            out[name] = Image.open(png).convert("L")
            k += 1
    assert len(out) >= 25 and len({n.rstrip("0123456789") for n in out}) >= 8, sorted(out)
    return out


def test_image_hash_threshold_sits_in_the_measured_gap(wide_pages):
    names = sorted(wide_pages)
    H = {n: fw.image_hashes(wide_pages[n]) for n in names}
    pos = [fw.hash_distance(H[n], fw.image_hashes(v)) for n in names[::3] for v in (rescan(wide_pages[n]), recrop(wide_pages[n]))]
    neg = [fw.hash_distance(H[a], H[b]) for i, a in enumerate(names) for b in names[i + 1:]]
    print(f"{len(names)} works, {len(neg)} negative pairs: hamming positives {min(pos)}-{max(pos)}, negatives {min(neg)}-{max(neg)}")
    assert max(pos) < fw.IMG_THRESHOLD < min(neg), (min(pos), max(pos), min(neg), max(neg))


def mild_rescan(img):
    return Image.open(_jpeg(img.rotate(0.3, fillcolor=255, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.6)), 80))


def mild_recrop(img):
    w, h = img.size
    return img.crop((int(w * .01), int(h * .01), int(w * .99), int(h * .99)))


def _jpeg(img, q):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=q)
    buf.seek(0)
    return buf


def test_embedding_threshold_measured_on_wide_negatives(wide_pages):
    """ImageNet resnet18 features do NOT separate heavy rescans/recrops from other score pages (all pages are
    black staves on white): measured ranges are printed. The threshold is therefore set ABOVE every negative
    (precision first), so the embedding key only fires for near-identical re-encodings; the hash key does the rest."""
    names = sorted(wide_pages)
    E = {n: embed.embed(wide_pages[n]) for n in names}
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    neg = [dot(E[a], E[b]) for i, a in enumerate(names) for b in names[i + 1:]]
    heavy = [dot(E[n], embed.embed(v)) for n in names[::6] for v in (rescan(wide_pages[n]), recrop(wide_pages[n]))]
    mild = [dot(E[n], embed.embed(v)) for n in names[::6] for v in (mild_rescan(wide_pages[n]), mild_recrop(wide_pages[n]))]
    print(f"cosine: negatives {min(neg):.3f}-{max(neg):.3f} ({len(neg)} pairs); heavy rescan/recrop {min(heavy):.3f}-{max(heavy):.3f}; "
          f"mild {min(mild):.3f}-{max(mild):.3f}")
    recall = sum(c >= embed.EMB_THRESHOLD for c in mild) / len(mild)
    print(f"embedding recall on mild copies at {embed.EMB_THRESHOLD}: {recall:.2f}; on heavy copies: "
          f"{sum(c >= embed.EMB_THRESHOLD for c in heavy) / len(heavy):.2f}")
    assert max(neg) < embed.EMB_THRESHOLD  # no gap exists, so the threshold buys zero false links, not full recall
    assert recall > 0.5


def test_embedding_links_mild_copies_and_not_different_works(pages):
    items = {}
    for w in WORKS[:6]:
        items[w] = {"split": "train", "emb": embed.embed(pages[w][1])}
    items["T"] = {"split": "test", "emb": embed.embed(pages[WORKS[0]][1])}
    items["T_rescan"] = {"split": "train", "emb": embed.embed(mild_rescan(pages[WORKS[1]][1]))}
    items["T_recrop"] = {"split": "train", "emb": embed.embed(mild_recrop(pages[WORKS[2]][1]))}
    links = fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD, emb_threshold=embed.EMB_THRESHOLD)
    pairs = {frozenset((a, b)) for a, b, k, _ in links if k == "image_emb"}
    assert pairs == {frozenset((WORKS[0], "T")), frozenset((WORKS[1], "T_rescan")), frozenset((WORKS[2], "T_recrop"))}, pairs


def test_rism_id_links_items_with_different_titles():
    items = {"T": {"split": "test", "meta": {"rism_id": "450012345", "title": "Quartetto"}},
             "X": {"split": "train", "meta": {"rism_id": "450012345", "title": "Streichquartett"}},
             "Z": {"split": "train", "meta": {"rism_id": "450099999", "title": "Quartetto"}}}
    links = fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD)
    assert [(a, b, k) for a, b, k, _ in links] == [("T", "X", "work")]


# ---- noisy symbolic copies (machine-made labels of historical scans carry note errors) ---------------------

NOISY_WORKS = [("bach", 4), ("mozart", 2), ("haydn", 2), ("monteverdi", 2), ("trecento", 1), ("palestrina", 2),
               ("handel", 1), ("joplin", 1), ("schoenberg", 1), ("verdi", 1), ("schubert", 1), ("corelli", 1),
               ("cpebach", 1), ("chopin", 1), ("beethoven", 2)]  # 21 survive the size filter


@pytest.fixture(scope="module")
def noisy_lines():
    out = {}
    for c, n in NOISY_WORKS:
        files = m21.corpus.getComposer(c)
        for i, p in enumerate(files[::max(1, len(files) // n)][:n]):
            lines = fw.melodic_lines(m21.converter.parse(p))
            if sum(map(len, lines)) < 3000:  # keep the test fast: the three big Beethoven movements are measured elsewhere
                out[f"{c}{i}"] = lines
    assert len(out) >= 20, sorted(out)
    return out


def _score(lines):
    s = m21.stream.Score()
    for line in lines:
        p = m21.stream.Part()
        for midi in line:
            p.append(m21.note.Note(midi))
        s.insert(0, p)
    return s


def add_note_errors(lines, rate, seed):
    """Per note: with probability rate/3 each, substitute the pitch by +-1..2 semitones, delete it, or insert a stray note."""
    rnd, out = random.Random(seed), []
    for line in lines:
        o = []
        for p in line:
            r = rnd.random()
            if r < rate / 3:
                o.append(p + rnd.choice([-2, -1, 1, 2]))
            elif r < 2 * rate / 3:
                continue
            elif r < rate:
                o += [p, p + rnd.randint(-5, 5)]
            else:
                o.append(p)
        out.append(o)
    return out


def test_noisy_copies_link_and_different_works_do_not(noisy_lines):
    """Measured on 21 corpus works (2 seeds each), n-gram length SYM_N=6: different-work containment over all 210 pairs
    <= 0.10 (the 26-work run in keys.py: 325 pairs, max 0.182); noisy copies: 5% errors >= 0.54, 10% >= 0.40, 20% >= 0.16
    (median 0.32; 20% overlaps the negatives, so it is NOT reliably linked and the code does not claim it)."""
    names = sorted(noisy_lines)
    G = {k: fw.interval_ngrams(_score(noisy_lines[k]), fw.SYM_N) for k in names}
    neg = [fw.containment(G[a], G[b]) for i, a in enumerate(names) for b in names[i + 1:]]
    pos = {rate: [fw.containment(fw.interval_ngrams(_score(add_note_errors(noisy_lines[k], rate, s)), fw.SYM_N), G[k])
                  for k in names for s in range(2)] for rate in (.05, .10)}
    print(f"{len(names)} works, {len(neg)} different-work pairs: max {max(neg):.3f}; "
          f"5% errors min {min(pos[.05]):.2f}; 10% errors min {min(pos[.10]):.2f} (n={len(pos[.10])})")
    assert len(neg) >= 190
    assert fw.SYM_THRESHOLD > 0.182  # largest different-work containment in the 26-work run (see keys.py); this sample is smaller
    assert max(neg) < fw.SYM_THRESHOLD <= min(pos[.10]) <= min(pos[.05]), (max(neg), min(pos[.10]))
    items = {k: {"split": "train", "grams": G[k]} for k in names}
    items["T"] = {"split": "test", "grams": fw.interval_ngrams(_score(add_note_errors(noisy_lines[names[0]], .10, 7)), fw.SYM_N)}
    links = fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD)
    assert [(a, b) for a, b, k, _ in links] == [("T", names[0])], links


# ---- work key from composer + title only, and composer spelling variants ----------------------------------

@pytest.mark.parametrize("a,b,same", [
    ({"composer": "Chopin", "title": "Nocturne in E-flat major"}, {"composer": "Frédéric Chopin", "title": "Nocturne (arr. for guitar)"}, True),
    ({"composer": "Beethoven", "title": "Fidelio"}, {"composer": "Beethoven", "title": "Egmont"}, False),
    ({"composer": "Mendelssohn Bartholdy, Felix", "title": "Symphony Op. 56"}, {"composer": "Felix Mendelssohn", "title": "Symphony Op. 56"}, True),
    ({"composer": "Felix Mendelssohn-Bartholdy", "title": "Lieder ohne Worte"}, {"composer": "Mendelssohn", "title": "Lieder ohne Worte"}, True),
    ({"composer": "Tchaikovsky", "title": "Violin Concerto Op. 35"}, {"composer": "Tschaikowsky", "title": "Violinkonzert Op. 35"}, True),
    ({"composer": "Tchaikovsky", "title": "Violin Concerto Op. 35"}, {"composer": "Chaikovsky, Pyotr", "title": "Concerto op.35"}, True),
    ({"composer": "Händel", "title": "Messiah"}, {"composer": "Handel", "title": "Messiah"}, True),
    ({"composer": "Haendel", "title": "Messiah"}, {"composer": "G. F. Handel", "title": "Messiah"}, True),
    ({"composer": "Händel", "title": "Messiah"}, {"composer": "Haydn", "title": "Messiah"}, False),
    ({"composer": "Mendelssohn", "title": "Symphony Op. 56"}, {"composer": "Tchaikovsky", "title": "Symphony Op. 56"}, False),
    ({"composer": "Rachmaninoff", "title": "Prelude Op. 3 No. 2"}, {"composer": "Rachmaninov", "title": "Prelude Op. 3 No. 2"}, True),
])
def test_work_identity_titles_and_spelling_variants(a, b, same):
    assert bool(fw.work_keys(a) & fw.work_keys(b)) == same, (fw.work_keys(a), fw.work_keys(b))


# ---- round 3: B8 (every held-out split is protected), B9 (title key beside the catalogue key), M20 (3+ per key) ----

@pytest.mark.parametrize("held_out", ["test", "confirm", "dev", "tuning", "calibration"])
def test_training_item_linked_to_any_held_out_split_is_removed(held_out):
    items = {"h": {"split": held_out, "meta": {"composer": "Bach", "title": "Cantata BWV 66"}},
             "tr1": {"split": "train", "meta": {"composer": "J.S. Bach", "title": "Erschallet, ihr Lieder, BWV 66"}},
             "tr2": {"split": "train", "meta": {"composer": "Bach", "title": "Cantata BWV 67"}}}
    train, removed, per_key = fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))
    assert removed == {"tr1"} and train == {"tr2"} and per_key == {"work": 1}


def test_three_items_sharing_one_key_end_in_one_group():
    meta = {"composer": "Bach", "title": "Cantata BWV 66"}
    items = {"T": {"split": "test", "meta": meta}, "X": {"split": "train", "meta": meta},
             "Y": {"split": "train", "meta": meta}, "Z": {"split": "train", "meta": {"composer": "Bach", "title": "BWV 99"}}}
    train, removed, _ = fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))
    assert removed == {"X", "Y"} and train == {"Z"}
    train3 = {"A": {"split": "train", "meta": meta}, "B": {"split": "train", "meta": meta},
              "C": {"split": "train", "meta": meta}, "T": {"split": "test", "meta": {"composer": "Bach", "title": "BWV 66"}}}
    assert fw.clean_split(train3, fw.find_links(train3, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))[0] == set()


@pytest.mark.parametrize("a,b,same", [
    # the same work with and without a catalogue number
    ({"composer": "Beethoven", "title": "Piano Sonata Op. 13 Pathetique"}, {"composer": "Beethoven", "title": "Sonate pathetique"}, True),
    ({"composer": "Beethoven", "title": "Sonata No. 8 in C minor, Op. 13 'Pathétique'"}, {"composer": "Beethoven", "title": "Pathetique"}, True),
    ({"composer": "Beethoven", "title": "Moonlight Sonata Op. 27 No. 2"}, {"composer": "Beethoven", "title": "Piano Sonata, Moonlight"}, True),
    # generic titles with different numbers by one composer must not be linked by the title key
    ({"composer": "Beethoven", "title": "Piano Sonata Op. 31 No. 2"}, {"composer": "Beethoven", "title": "Sonate Op. 53"}, False),
    ({"composer": "Beethoven", "title": "Piano Sonata Op. 31 No. 2"}, {"composer": "Beethoven", "title": "Sonata"}, False),
    ({"composer": "Mozart", "title": "Sonata K. 331"}, {"composer": "Mozart", "title": "Sonate KV 330"}, False),
    ({"composer": "Haydn", "title": "Sonata Hob. XVI:35"}, {"composer": "Haydn", "title": "Sonata in C"}, False),
    ({"composer": "Chopin", "title": "Nocturne Op. 9 No. 2"}, {"composer": "Chopin", "title": "Prelude Op. 28 No. 4"}, False),
    ({"composer": "Beethoven", "title": "Pathetique Op. 13"}, {"composer": "Tchaikovsky", "title": "Pathetique"}, False),
])
def test_title_key_beside_catalogue_key(a, b, same):
    assert bool(fw.work_keys(a) & fw.work_keys(b)) == same, (fw.work_keys(a), fw.work_keys(b))


# ---- round 4: B17 (leak count independent of ids), B9 remaining misses, N27 (symbolic links chain inside training) ----

@pytest.mark.parametrize("test_id", ["aa_test", "zz_test"])
def test_per_key_counts_do_not_depend_on_page_id_order(test_id):
    meta = {"composer": "Bach", "title": "Cantata BWV 66"}
    items = {f"x{i}": {"split": "train", "meta": meta} for i in range(4)}
    items[test_id] = {"split": "test", "meta": meta}
    items["other"] = {"split": "train", "meta": {"composer": "Bach", "title": "BWV 1"}}
    train, removed, per_key = fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))
    assert train == {"other"} and len(removed) == 4 and per_key == {"work": 4}


def test_per_key_counts_removed_items_per_kind():
    g = {(i,) * 6 for i in range(30)}
    items = {"T": {"split": "test", "meta": {"composer": "Bach", "title": "BWV 66"}, "grams": g},
             "X": {"split": "train", "meta": {"composer": "Bach", "title": "BWV 66"}, "grams": g},
             "Y": {"split": "train", "grams": g}, "Z": {"split": "train", "meta": {"composer": "Bach", "title": "BWV 1"}}}
    _, removed, per_key = fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))
    assert removed == {"X", "Y"} and per_key == {"work": 1, "symbolic": 2}


def test_articles_in_several_languages_do_not_change_the_title_key():
    base = fw.work_keys({"composer": "Schubert", "title": "Winterreise"})
    for article in ("Die", "Der", "Das", "Les", "Gli", "Los"):
        assert base & fw.work_keys({"composer": "Schubert", "title": f"{article} Winterreise"}), article


@pytest.mark.parametrize("a,b", [
    ({"composer": "Schubert", "title": "Winterreise"}, {"composer": "Franz Schubert", "title": "Die Winterreise"}),
    ({"composer": "Beethoven", "title": "Grande Sonate pathétique"}, {"composer": "Beethoven", "title": "Sonate pathétique"}),
    ({"composer": "Haydn", "title": "Sonata Hob. XVI:52"}, {"composer": "Haydn", "title": "Sonate Hob XVI 52"}),
    ({"composer": "Haydn", "title": "Sonata Hob.XVI/52"}, {"composer": "Haydn", "title": "Sonate Hob. XVI:52"}),
    ({"composer": "Schumann", "title": "Kinderszenen"}, {"composer": "Schumann", "title": "Kinderszenen: Träumerei"}),
    ({"composer": "Beethoven", "title": "Klaviersonate Pathétique c-moll"}, {"composer": "Beethoven", "title": "Sonate pathétique"}),
    ({"composer": "Debussy", "title": "La cathédrale engloutie"}, {"composer": "Debussy", "title": "Cathédrale engloutie"}),
])
def test_same_work_despite_articles_modifiers_and_hob_spelling(a, b):
    items = {"t": {"split": "test", "meta": a}, "u": {"split": "train", "meta": b}}
    assert fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))[1] == {"u"}


@pytest.mark.parametrize("a,b", [
    ({"composer": "Beethoven", "title": "Pathétique"}, {"composer": "Beethoven", "title": "Appassionata"}),
    ({"composer": "Haydn", "title": "Sonata Hob. XVI:52"}, {"composer": "Haydn", "title": "Sonata Hob. XVI:50"}),
    ({"composer": "Beethoven", "title": "Die Sonate Op. 31 No. 2"}, {"composer": "Beethoven", "title": "Grande Sonate Op. 53"}),
    ({"composer": "Schumann", "title": "Kinderszenen"}, {"composer": "Chopin", "title": "Kinderszenen: Träumerei"}),
    ({"composer": "Chopin", "title": "Grande Valse brillante"}, {"composer": "Chopin", "title": "Nocturne"}),
])
def test_different_works_stay_apart_despite_generic_words(a, b):
    items = {"t": {"split": "test", "meta": a}, "u": {"split": "train", "meta": b}}
    assert fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))[1] == set()


def test_symbolic_links_chain_through_training_items():
    a = {(i, 1, 2, 3, 4, 5) for i in range(100)}
    t = {(i, 1, 2, 3, 4, 5) for i in range(25)}      # an excerpt of A only
    b = {(i, 1, 2, 3, 4, 5) for i in range(50, 150)}  # shares half of A, nothing with T
    items = {"T": {"split": "test", "grams": t}, "A": {"split": "train", "grams": a},
             "B": {"split": "train", "grams": b}, "C": {"split": "train", "grams": {(9, 9, 9, 9, 9, i) for i in range(100)}}}
    links = fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD)
    assert ("A", "B") in [(x, y) for x, y, k, _ in links if k == "symbolic"]
    train, removed, _ = fw.clean_split(items, links)
    assert removed == {"A", "B"} and train == {"C"}


# ---- round 5: title links must not join different works; oe/ae/ue spellings must join the same work ----

def _removed(a, b):
    items = {"t": {"split": "test", "meta": a}, "u": {"split": "train", "meta": b}}
    return fw.clean_split(items, fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD))[1]


@pytest.mark.parametrize("a,b", [
    ({"composer": "Anonymous", "title": "Kyrie"}, {"composer": "Anonymous", "title": "Kyrie"}),  # R33: no real composer
    ({"title": "Kyrie"}, {"title": "Kyrie"}),
    ({"composer": "Unknown", "title": "Ave Maria"}, {"composer": "anon.", "title": "Ave Maria"}),
    ({"composer": "Liszt", "title": "Hungarian Rhapsody No. 2"}, {"composer": "Liszt", "title": "Hungarian Rhapsody No. 6"}),
    ({"composer": "Brahms", "title": "Hungarian Dance No. 5"}, {"composer": "Brahms", "title": "Hungarian Dance No. 1"}),
])
def test_title_links_do_not_join_different_works(a, b):
    assert _removed(a, b) == set()


@pytest.mark.parametrize("a,b", [
    ({"composer": "Liszt", "title": "Hungarian Rhapsody No. 2"}, {"composer": "Liszt", "title": "Hungarian Rhapsody"}),
    ({"composer": "Liszt", "title": "Hungarian Rhapsody No. 2"}, {"composer": "Liszt", "title": "Ungarische Rhapsodie Nr. 2 Hungarian"}),
    ({"composer": "Beethoven", "title": "Eroica"}, {"composer": "Beethoven", "title": "Symphony No. 3 Eroica"}),
    ({"composer": "Schubert", "title": "Die schöne Müllerin, D. 795"}, {"composer": "Schubert", "title": "Die schoene Muellerin"}),
    ({"composer": "Schubert", "title": "Erlkönig"}, {"composer": "Schubert", "title": "Erlkoenig D 328"}),
    ({"composer": "Schubert", "title": "Erlkönig"}, {"composer": "Schubert", "title": "Erlkonig"}),
    ({"composer": "Schönberg", "title": "Pierrot lunaire"}, {"composer": "Schoenberg", "title": "Pierrot lunaire"}),
    ({"composer": "Müller", "title": "Winterreise"}, {"composer": "Mueller", "title": "Winterreise"}),
])
def test_round5_same_work_pairs(a, b):
    assert _removed(a, b) == {"u"}


@pytest.mark.parametrize("a,b", [
    ({"composer": "Strauß", "title": "Kaiserwalzer Op. 437"}, {"composer": "Strauss", "title": "Kaiserwalzer Op. 437"}),
    ({"composer": "Shoenberg", "title": "Pierrot lunaire"}, {"composer": "Schönberg", "title": "Pierrot lunaire"}),
    ({"composer": "Moussorgsky", "title": "Bilder einer Ausstellung"}, {"composer": "Mussorgsky", "title": "Bilder einer Ausstellung"}),
])
def test_sharp_s_and_respelled_surnames_still_join(a, b):
    assert _removed(a, b) == {"u"}


# ---- round 6: years, movements, scoring and arrangement/genre words must never unlink one work ----

@pytest.mark.parametrize("a,b", [
    ({"composer": "Brahms, Johannes", "title": "Hungarian Dance No. 5"}, {"composer": "Brahms, Johannes", "title": "Hungarian Dance No. 5 (piano 4 hands)"}),
    ({"composer": "Liszt, Franz", "title": "Liebestraum No. 3"}, {"composer": "Liszt, Franz", "title": "Liebestraum No. 3 (1850)"}),
    ({"composer": "Beethoven", "title": "Moonlight Sonata, 1st movement"}, {"composer": "Beethoven", "title": "Moonlight Sonata No. 14"}),
    ({"composer": "Mozart", "title": "Eine kleine Nachtmusik, 2nd movement"}, {"composer": "Mozart", "title": "Eine kleine Nachtmusik"}),
    ({"composer": "Handel", "title": "Water Music Suite No. 1"}, {"composer": "Handel", "title": "Water Music, Suite No. 1, 2nd movement"}),
    ({"composer": "Bach, Johann Sebastian", "title": "Jesu, Joy of Man's Desiring (Cantata)"}, {"composer": "Bach, Johann Sebastian", "title": "Jesu, Joy of Man's Desiring (Chorale)"}),
    ({"composer": "Beethoven", "title": "Ode to Joy (from Symphony No. 9)"}, {"composer": "Beethoven", "title": "Ode to Joy, chorale for SATB"}),
    ({"composer": "Bach", "title": "Wachet auf, ruft uns die Stimme (Cantata)"}, {"composer": "Bach", "title": "Wachet auf, ruft uns die Stimme (Chorale prelude, organ)"}),
    ({"composer": "Pachelbel", "title": "Canon in D (1680)"}, {"composer": "Pachelbel", "title": "Canon in D for 3 violins"}),
    ({"composer": "Mendelssohn", "title": "Wedding March (Midsummer Night's Dream)"}, {"composer": "Mendelssohn", "title": "Wedding March for organ (1843)"}),
    ({"composer": "Beethoven", "title": "Symphony No. 9 (arr. for 2 pianos)"}, {"composer": "Beethoven", "title": "Symphony No. 9"}),
    ({"composer": "Brahms", "title": "Hungarian Dance (1869)"}, {"composer": "Brahms", "title": "Hungarian Dance No. 5"}),  # year is not a series number
    ({"composer": "Brahms", "title": "Hungarian Dances Nos. 1-2"}, {"composer": "Brahms", "title": "Hungarian Dances No. 2"}),  # overlapping numbers
    # safe errors, chosen on purpose: different works, but a missed link would be a leak and a false link costs a little data
    ({"composer": "Bach", "title": "Cantata BWV 140 Wachet auf"}, {"composer": "Bach", "title": "Choral Wachet auf BWV 645"}),
    ({"composer": "Beethoven", "title": "Symphony No. 3 Eroica"}, {"composer": "Beethoven", "title": "Eroica Variations Op. 35"}),
])
def test_round6_arrangements_and_excerpts_link(a, b):
    assert _removed(a, b) == {"u"}


@pytest.mark.parametrize("a,b", [
    ({"composer": "Liszt", "title": "Hungarian Rhapsody No. 2 (1847)"}, {"composer": "Liszt", "title": "Hungarian Rhapsody Nr. 6"}),
    ({"composer": "Brahms", "title": "Hungarian Dance No. 5 (piano 4 hands)"}, {"composer": "Brahms", "title": "Hungarian Dance No. 1 (piano 4 hands)"}),
])
def test_round6_numbered_series_still_blocks(a, b):
    assert _removed(a, b) == set()


# ---- round 7: the same work under a translated or nicknamed title (alias table) ----

@pytest.mark.parametrize("a,b", [
    ({"composer": "Vivaldi", "title": "The Four Seasons: Spring"}, {"composer": "Vivaldi", "title": "Spring (Le quattro stagioni), Concerto No. 1"}),
    ({"composer": "Vivaldi", "title": "Les Quatre Saisons"}, {"composer": "Vivaldi", "title": "Die vier Jahreszeiten"}),
    ({"composer": "Mozart", "title": "Die Zauberflöte"}, {"composer": "Mozart", "title": "The Magic Flute, overture"}),
    ({"composer": "Beethoven", "title": "Mondscheinsonate"}, {"composer": "Beethoven", "title": "Moonlight Sonata"}),
    ({"composer": "Mozart", "title": "Le nozze di Figaro"}, {"composer": "Mozart", "title": "The Marriage of Figaro"}),
    ({"composer": "Bach", "title": "Das Wohltemperierte Klavier"}, {"composer": "Bach", "title": "The Well-Tempered Clavier, Book 1"}),
    ({"composer": "Bach", "title": "Die Kunst der Fuge"}, {"composer": "Bach", "title": "The Art of Fugue"}),
    ({"composer": "Luther", "title": "Ein feste Burg"}, {"composer": "Bach", "title": "A Mighty Fortress Is Our God"}),
    ({"composer": "Handel", "title": "Messiah"}, {"composer": "Händel", "title": "Der Messias"}),
    ({"composer": "Gruber", "title": "Stille Nacht"}, {"composer": "Gruber", "title": "Silent Night"}),
    ({"title": "Stille Nacht"}, {"composer": "Anonymous", "title": "Silent Night, arr. SATB"}),  # no composer: the key is composer-free
    ({"title": "Die Zauberflöte"}, {"composer": "Mozart", "title": "The Magic Flute"}),  # no composer: falls back to the entry's composer
    ({"composer": "Mozart", "title": "Eine kleine Nachtmusik"}, {"composer": "Mozart", "title": "A Little Night Music"}),
    ({"composer": "Mussorgsky", "title": "Pictures at an Exhibition"}, {"composer": "Mussorgsky", "title": "Tableaux d'une exposition"}),
    ({"composer": "Mussorgsky", "title": "Kartinki s vystavki"}, {"composer": "Mussorgsky", "title": "Bilder einer Ausstellung"}),
    ({"composer": "Beethoven", "title": "Für Elise"}, {"composer": "Beethoven", "title": "For Elise"}),
    ({"composer": "Beethoven", "title": "Fur Elise"}, {"composer": "Beethoven", "title": "Bagatelle Für Elise, WoO 59"}),
    ({"composer": "Tchaikovsky", "title": "Schwanensee"}, {"composer": "Tchaikovsky", "title": "Swan Lake, Op. 20"}),
    ({"composer": "Smetana", "title": "Vltava"}, {"composer": "Smetana", "title": "The Moldau"}),
    ({"composer": "Rossini", "title": "Il barbiere di Siviglia"}, {"composer": "Rossini", "title": "The Barber of Seville"}),
    ({"composer": "Haydn", "title": "Die Schöpfung"}, {"composer": "Haydn", "title": "The Creation"}),
])
def test_round7_translated_and_nicknamed_titles_link(a, b):
    assert _removed(a, b) == {"u"}


def test_round7_alias_key_is_composer_scoped_and_work_specific():
    a, b = {"composer": "Mozart", "title": "Die Zauberflöte"}, {"composer": "Mozart", "title": "Don Giovanni"}
    ka, kb = fw.work_keys(a), fw.work_keys(b)
    assert any("|alias:" in k for k in ka) and any("|alias:" in k for k in kb)
    assert {k for k in ka if "alias:" in k}.isdisjoint({k for k in kb if "alias:" in k})
    assert _removed(a, b) == set()
    # same phrase, other composer: not the same work
    assert _removed({"composer": "Vivaldi", "title": "Four Seasons"}, {"composer": "Beethoven", "title": "The Four Seasons"}) == set()
    # two different aliased works of one composer stay apart
    assert _removed({"composer": "Mozart", "title": "Marriage of Figaro"}, {"composer": "Mozart", "title": "Magic Flute"}) == set()


def test_a_shared_article_alone_does_not_link_two_works():
    # "Die Messe" has no distinctive word once "die" and "messe" are dropped; it must not fall inside "Die Forelle"
    items = {"a": {"split": "train", "meta": {"composer": "Franz Schubert", "title": "Die Messe in G"}},
             "b": {"split": "test", "meta": {"composer": "Franz Schubert", "title": "Die Forelle"}}}
    assert fw.find_links(items, fw.IMG_THRESHOLD, fw.SYM_THRESHOLD) == []


def test_melodic_lines_skip_events_without_pitch():
    """musicorpus-test p096 has unpitched percussion, quartets p217 has chord-symbol N.C.; both crashed max()."""
    s = m21.stream.Score()
    p = m21.stream.Part()
    for x in (m21.note.Note("C4"), m21.note.Unpitched(), m21.note.Note("E4"), m21.harmony.NoChord(), m21.note.Note("G4")):
        p.append(x)
    s.insert(0, p)
    assert fw.melodic_lines(s) == [[60, 64, 67]]
