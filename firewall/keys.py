"""G6: leakage firewall with three independent keys, unioned into clusters; splits are made per cluster.

1. work identity: catalogue numbers (Op./BWV/K./Hob./D./RV/WoO) + composer surname, external IDs
   (IMSLP work page, RISM id), else composer + title words with arrangement words stripped.
   Arrangements, transpositions and reprints of a work share its key.
2. image near-duplicates: perceptual hash on the page and on centre crops (survives re-scan and mild
   re-crop) plus an image embedding; thresholds are measured on known-different pages, not guessed.
3. symbolic fingerprint: interval n-grams of each part's melodic line (transposition-invariant),
   compared by containment, so a transposed or excerpted copy in any symbolic source is caught.

Every key reports what it matched, so "how many real leaks were found" is countable per key.
"""
import re
import unicodedata
from collections import defaultdict

CATALOGUE = [
    (r"\bop(?:us)?\.?\s*(\d+)[a-z]?(?:\s*(?:,\s*)?(?:no|nr|n°|#|/)\.?\s*(\d+))?", "op"),
    (r"\bbwv\s*(\d+)", "bwv"),
    (r"\bkv?\.?\s*(\d+)[a-z]?\b", "k"),
    (r"\bhob\.?\s*([ivxl]+[a-z]?)[\s:/.]*(\d+)", "hob"),  # Hob. XVI:52, Hob XVI 52, Hob.XVI/52
    (r"\bd\.?\s*(\d{2,3})\b", "d"),
    (r"\brv\s*(\d+)", "rv"),
    (r"\bwoo\s*(\d+)", "woo"),
]
MIN_GRAMS = 20  # a containment verdict needs at least this many n-grams in the smaller set
# Catalogues that identify one composer on their own, used when an item has no composer. K/D/Hob are NOT here:
# "K." and "D." are too ambiguous without a name (Scarlatti K., Deutsch D., Köchel only after 1862 for Mozart);
# only BWV (Bach), RV (Vivaldi) and Hob (Haydn, always "Hob.") are safe. WoO is Beethoven's but also others': skipped.
COMPOSER_OF_CATALOGUE = {"bwv": "bach", "rv": "vivaldi", "hob": "haydn"}
IMG_THRESHOLD = 60  # measured: re-scan/re-crop <= 38, 406 different-work pairs >= 82 (29 works, 3 fonts)
SYM_N = 6  # n-gram length the threshold below was measured at; callers must use the same n
# Containment of interval 6-grams, measured 2026-10-10 on corpus works (3 seeds per work, noise = per-note substitution,
# deletion or stray insertion in equal parts). 26 works, 325 different-work pairs: max 0.182 (p99 0.164). Noisy copies:
# 5% errors min 0.54, 10% errors min 0.40 (median 0.55), 20% errors min 0.16 (median 0.32), n=78 each. So 0.3 links every
# 5% and 10% copy with 0.12 to spare on the negatives; 20% copies overlap the negatives and are only partly caught.
# Other n do not separate better (n=5: negatives to 0.43 vs 10% min 0.45; n=4: negatives to 0.71). The old 0.5 missed
# ~half of the 10% copies. Real different-work pools will have a higher maximum than 26 works: recheck on real scans.
SYM_THRESHOLD = 0.3
ARRANGEMENT_WORDS = {"arr", "arranged", "arrangement", "transcription", "transcribed", "for", "piano", "guitar",
                     "solo", "version", "edition", "ed", "reduction", "vocal", "score", "the", "a", "in", "of",
                     "major", "minor", "no", "nr", "op", "opus", "and", "und", "pour", "per", "fur", "flat",
                     "sharp", "dur", "moll",
                     # scoring counts and arrangement settings ("2 pianos", "4 hands", "3 violins", "SATB")
                     "pianos", "hands", "hand", "violins", "voices", "satb",
                     # articles and small words in the languages of the catalogues (2-letter ones fall under len > 2)
                     "die", "der", "das", "den", "dem", "des", "ein", "eine", "les", "gli", "una", "uno", "los", "las",
                     "del", "della", "dei", "from", "aus", "von", "avec", "con", "mit", "with",
                     # size and edition modifiers that decorate one title ("Grande sonate pathétique")
                     "grande", "grand", "grosse", "große", "kleine", "petite", "piccola", "great", "little"}
# Generic words (genre, instrument, tempo, volume, in several languages) that many different works share: a title
# made only of these says nothing about which work it is, so it never makes a title key beside a catalogue number.
GENERIC_TITLE_WORDS = {
    "sonata", "sonate", "sonatina", "sonatine", "prelude", "preludes", "preludio", "praeludium", "fugue", "fuge", "fuga",
    "nocturne", "nocturno", "symphony", "symphonie", "sinfonie", "sinfonia", "concerto", "konzert", "concert",
    "quartet", "quartett", "quatuor", "quartetto", "trio", "quintet", "quintett", "quintette", "suite", "partita",
    "etude", "etudes", "etuden", "waltz", "walzer", "valse", "mazurka", "polonaise", "ballade", "ballad", "scherzo",
    "rondo", "variations", "variationen", "variation", "fantasy", "fantasie", "fantasia", "impromptu", "lied", "lieder",
    "mass", "messe", "missa", "cantata", "kantate", "overture", "ouverture", "minuet", "menuett", "dance", "march",
    "marsch", "serenade", "romance", "intermezzo", "capriccio", "toccata", "invention", "rhapsody", "rhapsodie",
    "piece", "pieces", "stuck", "album", "songs", "song", "works", "violin", "violine", "violon", "cello", "flute",
    "organ", "orgel", "orchestra", "klavier", "pianoforte", "allegro", "adagio", "andante", "presto", "largo",
    "movement", "mvt", "vol", "volume", "book", "part", "complete", "selected",
    "klaviersonate", "klaviersonaten", "pianosonata", "pianosonate", "sonates", "sonatas", "sonaten", "klavierstucke",
    "string", "strings", "streicher", "cordes", "archi",
    # number words (issue #20): "Fünf Lieder, Op.49" must not link every Brahms opus whose title starts "Fünf"
    "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "twenty", "first",
    "second", "third", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf",
    "deux", "trois", "quatre", "cinq", "sept", "huit", "neuf", "dix", "douze", "premier", "premiere", "seconde",
    "due", "tre", "quattro", "cinque", "sei", "sette", "otto", "nove", "dieci", "dodici", "primo", "secondo",
    "duo", "tres", "quinque", "sex", "septem", "octo", "novem", "decem", "duodecim",
}


# Spelling variants of one composer (after accent folding, lower case) -> the form used in the work key.
# The last name token is looked up, so "Mendelssohn Bartholdy" and "Felix Mendelssohn-Bartholdy" both become mendelssohn.
CANONICAL_SURNAME = {
    "bartholdy": "mendelssohn", "tschaikowsky": "tchaikovsky", "tschaikowski": "tchaikovsky", "tchaikowsky": "tchaikovsky",
    "chaikovsky": "tchaikovsky", "chaikovskiy": "tchaikovsky", "czajkowski": "tchaikovsky", "haendel": "handel",
    "hendel": "handel", "rachmaninoff": "rachmaninov", "rachmaninow": "rachmaninov", "rakhmaninov": "rachmaninov",
    "schonberg": "schoenberg", "shoenberg": "schoenberg", "moussorgsky": "mussorgsky",
    "musorgsky": "mussorgsky", "prokofieff": "prokofiev", "prokofjew": "prokofiev", "schostakowitsch": "shostakovich",
    "chostakovitch": "shostakovich",
}


def _fold(s: str) -> str:
    """Lower case, accents dropped, and German transliterations collapsed (ö, oe and o all read o; same for ä/ae, ü/ue)."""
    s = unicodedata.normalize("NFKD", (s or "").replace("ß", "ss")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"([aou])e", r"\1", s)
    return re.sub(r"[^a-z0-9:/#,.\s]", " ", s)


# The word lists above and the surname table are written in plain spelling; compare them the way titles are compared.
ARRANGEMENT_WORDS = {_fold(w) for w in ARRANGEMENT_WORDS}
GENERIC_TITLE_WORDS = {_fold(w) for w in GENERIC_TITLE_WORDS}
CANONICAL_SURNAME = {_fold(k): v for k, v in CANONICAL_SURNAME.items()}
# "Composers" that name nobody: a title under one of these says nothing about which work it is.
NO_COMPOSER = {"anonymous", "anonymus", "anonym", "anon", "unknown", "unbekannt", "traditional", "trad", "various"}


# Hand-written aliases: one work (or work group) under its translated and nicknamed titles. (id, composer, phrases):
# a title containing any phrase (whole words, folded) gets the key "<surname>|alias:<id>". An item with no usable
# composer gets the entry's composer instead, so a composer-less "Silent Night" still meets "Gruber, Stille Nacht"
# without every anonymous item meeting every other. Composer "*" (hymns, carols: arranged by anyone) makes the key
# "alias:<id>" with no surname. Alias keys never run the "No. N" clash check: the entry names the whole group.
ALIASES = [
    ("seasons", "Vivaldi", "four seasons | quattro stagioni | quatre saisons | vier jahreszeiten | cuatro estaciones"),
    ("magic_flute", "Mozart", "zauberflote | magic flute | flute enchantee | flauto magico"),
    ("figaro", "Mozart", "figaro | figaros hochzeit | hochzeit des figaro"),
    ("don_giovanni", "Mozart", "don giovanni | don juan"),
    ("nachtmusik", "Mozart", "nachtmusik | night music | musique de nuit"),
    ("turkish_march", "Mozart", "alla turca | turkish march | turkish rondo | marche turque | turkischer marsch"),
    ("seraglio", "Mozart", "entfuhrung | abduction | enlevement | seraglio | serail"),
    ("messiah", "Handel", "messiah | messias | le messie | messia"),
    ("water_music", "Handel", "water music | wassermusik | musique aquatique"),
    ("fireworks", "Handel", "royal fireworks | feuerwerksmusik | feux d artifice"),
    ("wtc", "Bach", "wohltemperierte klavier | wohltemperiertes klavier | well tempered clavier | well tempered keyboard | clavier bien tempere"),
    ("art_of_fugue", "Bach", "kunst der fuge | art of fugue | art of the fugue | art de la fugue"),
    ("goldberg", "Bach", "goldberg | goldbergvariationen"),
    ("matthew_passion", "Bach", "matthauspassion | matthaus passion | matthew passion | selon saint matthieu"),
    ("christmas_oratorio", "Bach", "weihnachtsoratorium | christmas oratorio | oratorio de noel"),
    ("b_minor_mass", "Bach", "h moll messe | hmoll messe | mass in b minor | messe en si mineur"),
    ("brandenburg", "Bach", "brandenburg | brandenburgische | brandebourgeois | brandeburghesi"),
    ("jesu_joy", "Bach", "joy of man s desiring | bleibet meine freude | jesus que ma joie demeure"),
    ("moonlight", "Beethoven", "moonlight | mondschein | mondscheinsonate | chiaro di luna"),
    ("fur_elise", "Beethoven", "fur elise | for elise | pour elise | per elisa"),
    ("eroica", "Beethoven", "eroica | heroic symphony | symphonie heroique"),
    ("pastoral", "Beethoven", "pastoral | pastorale | pastoral symphony"),
    ("emperor", "Beethoven", "emperor | kaiserkonzert | empereur | imperatore"),
    ("unfinished", "Schubert", "unfinished | unvollendete | inachevee | incompiuta"),
    ("trout", "Schubert", "forelle | trout | la truite"),
    ("winterreise", "Schubert", "winterreise | winter s journey | winter journey | voyage d hiver"),
    ("erlkonig", "Schubert", "erlkonig | erl king | erlking | elf king | roi des aulnes"),
    ("kinderszenen", "Schumann", "kinderszenen | scenes from childhood | scenes d enfants | traumerei"),
    ("dichterliebe", "Schumann", "dichterliebe | poet s love | poete s love"),
    ("swan_lake", "Tchaikovsky", "swan lake | schwanensee | lac des cygnes | lago dei cigni | lebedinoe ozero"),
    ("nutcracker", "Tchaikovsky", "nutcracker | nussknacker | casse noisette | schiaccianoci | shchelkunchik"),
    ("sleeping_beauty", "Tchaikovsky", "sleeping beauty | dornroschen | belle au bois dormant | bella addormentata"),
    ("pictures", "Mussorgsky", "pictures at an exhibition | pictures from an exhibition | tableaux d une exposition | kartinki s vystavki | bilder einer ausstellung | quadri di un esposizione"),
    ("moldau", "Smetana", "vltava | moldau | la moldau"),
    ("new_world", "Dvorak", "new world | neuen welt | nouveau monde | nuovo mondo"),
    ("barber", "Rossini", "barber of seville | barbiere di siviglia | barbier von sevilla | barbier de seville"),
    ("william_tell", "Rossini", "william tell | guillaume tell | wilhelm tell | guglielmo tell"),
    ("creation", "Haydn", "schopfung | the creation | la creation"),
    ("peer_gynt", "Grieg", "peer gynt | morgenstimmung | morning mood | mountain king | bergkonig"),
    ("carnival_animals", "Saint-Saens", "carnival of the animals | karneval der tiere | carnaval des animaux | carnevale degli animali"),
    ("wedding_march", "Mendelssohn", "wedding march | hochzeitsmarsch | marche nuptiale"),
    ("midsummer", "Mendelssohn", "midsummer night s dream | sommernachtstraum | songe d une nuit d ete"),
    ("valkyries", "Wagner", "walkure | valkyrie | valkyries | walkyrie | walkurenritt"),
    ("blue_danube", "Strauss", "blue danube | schonen blauen donau | danube bleu | blaue donau"),
    ("german_requiem", "Brahms", "deutsches requiem | german requiem | requiem allemand"),
    ("lullaby", "Brahms", "wiegenlied | lullaby | berceuse"),
    ("liebestraum", "Liszt", "liebestraum | liebestraume | dreams of love | songe d amour"),
    ("firebird", "Stravinsky", "firebird | feuervogel | oiseau de feu | uccello di fuoco | zhar ptitsa"),
    ("rite_of_spring", "Stravinsky", "rite of spring | sacre du printemps | fruhlingsopfer | sagra della primavera"),
    ("planets", "Holst", "the planets | planeten | les planetes"),
    ("faun", "Debussy", "afternoon of a faun | apres midi d un faune | nachmittag eines fauns"),
    ("mighty_fortress", "*", "ein feste burg | mighty fortress | puissant rempart"),
    ("silent_night", "*", "stille nacht | silent night | douce nuit | astro del ciel"),
    ("christmas_tree", "*", "o tannenbaum | christmas tree | mon beau sapin"),
    ("adeste", "*", "adeste fideles | come all ye faithful | come all you faithful | ihr glaubigen"),
    ("ode_to_joy", "*", "ode to joy | an die freude | ode an die freude | ode a la joie | inno alla gioia"),
    ("sleepers_wake", "*", "wachet auf | sleepers wake | sleepers awake"),
    ("now_thank", "*", "nun danket alle gott | now thank we all our god"),
    ("praise_lord", "*", "lobe den herren | praise to the lord"),
    ("rose", "*", "ros entsprungen | how a rose | rose e er blooming"),
    ("sacred_head", "*", "haupt voll blut | sacred head | passion chorale"),
]


def _words(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _fold(s)))


def _alias_table():
    return [(i, None if c == "*" else surname(c), [f" {_words(p)} " for p in ps.split("|")]) for i, c, ps in ALIASES]



def alias_keys(meta: dict) -> set[str]:
    padded, sn = f" {_words(meta.get('title', ''))} ", surname(meta.get("composer", ""))
    return {f"alias:{i}" if owner is None else f"{sn or owner}|alias:{i}"
            for i, owner, phrases in _ALIAS_TABLE if any(p in padded for p in phrases)}


def surname(composer: str) -> str:
    c = _fold(composer).replace(",", " , ")
    toks = (c.split(",")[0] if "," in c else c).split()  # "Chopin, Frédéric": the part before the comma
    if NO_COMPOSER & {t.strip(".") for t in toks}:
        return ""
    return CANONICAL_SURNAME.get(toks[-1], toks[-1]) if toks else ""


_ALIAS_TABLE = _alias_table()


def distinctive_title_words(meta: dict) -> frozenset:
    """Title words that identify a work (no catalogue tokens, arrangement words or genre words); empty without a composer."""
    if not surname(meta.get("composer", "")):
        return frozenset()
    bare = _fold(meta.get("title", ""))
    for pat, _ in CATALOGUE:
        bare = re.sub(pat, " ", bare)
    return frozenset(w for w in re.findall(r"[a-z]+", bare)
                     if w not in ARRANGEMENT_WORDS and w not in GENERIC_TITLE_WORDS and len(w) > 2)


def _title_numbers(meta: dict) -> frozenset:
    """Series numbers in the title: only a number after "No."/"Nr."/"Nos." counts ("Hungarian Rhapsody No. 2" -> {2}).
    Years, "1st movement", "4 hands", "3 violins" and catalogue numbers are not series numbers."""
    bare = _fold(meta.get("title", ""))
    for pat, _ in CATALOGUE:
        bare = re.sub(pat, " ", bare)
    return frozenset(n for m in re.findall(r"\b(?:no|nr|nos|numero|nummer)\b\.?\s*([\d,\s.&-]+|\d+)", bare) for n in re.findall(r"\d+", m))


def titles_conflict(a: dict, b: dict) -> bool:
    """True only when both titles carry a series number ("No. N") and the two sets share none: Hungarian Rhapsody
    No. 2 and No. 6 are different works. Everything else (years, movements, scoring, arrangement or genre words such
    as cantata/chorale) never separates two titles: a missed link is a test->train leak, a false link costs some data."""
    na, nb = _title_numbers(a), _title_numbers(b)
    return bool(na and nb and not na & nb)


def work_keys(meta: dict) -> set[str]:
    """meta: {"composer", "title", "imslp_work"?, "rism_id"?}. Returns every key this item answers to."""
    keys = set()
    if meta.get("imslp_work"):
        keys.add("imslp:" + _fold(meta["imslp_work"]).strip())
    if meta.get("rism_id"):
        keys.add("rism:" + str(meta["rism_id"]))
    sn, title = surname(meta.get("composer", "")), _fold(meta.get("title", ""))
    for pat, tag in CATALOGUE:
        m = re.search(pat, title)
        owner = sn or COMPOSER_OF_CATALOGUE.get(tag)
        if m and owner:
            keys.add(f"{owner}|{tag}:" + ".".join(g for g in m.groups() if g))
            if tag == "op" and m.group(1):  # opus-level key too: a whole-opus volume must meet any piece of it
                keys.add(f"{owner}|op:{m.group(1)}")
    if sn:
        has_catalogue = any(k.startswith(sn + "|") for k in keys)
        bare = title
        for pat, _ in CATALOGUE:  # catalogue tokens (and their numbers) are not title words
            bare = re.sub(pat, " ", bare)
        words = sorted({w for w in re.findall(r"[a-z]+", bare) if w not in ARRANGEMENT_WORDS and len(w) > 2})
        distinctive = [w for w in words if w not in GENERIC_TITLE_WORDS]
        # No catalogue number: any title words make the key. With one: only distinctive words, so two different
        # "Sonata" with different opus numbers are never linked by title alone.
        use = distinctive if has_catalogue or distinctive else words
        if use:
            keys.add(f"{sn}|title:" + " ".join(use))
    return keys | alias_keys(meta)


# ---- symbolic fingerprint ------------------------------------------------------------------------------

def melodic_lines(score) -> list[list[int]]:
    """One MIDI-pitch line per part: the top note of every note/chord, rests skipped."""
    lines = []
    for part in score.parts:
        line = []
        for n in part.recurse().notes:
            if n.pitches:   # unpitched percussion and chord-symbol "N.C." carry no pitch (2 eval answers have them)
                line.append(max(p.midi for p in n.pitches))
        if len(line) > 1:
            lines.append(line)
    return lines


def interval_ngrams(score, n: int = SYM_N) -> set[tuple]:
    grams = set()
    for line in melodic_lines(score):
        iv = [b - a for a, b in zip(line, line[1:])]
        grams |= {tuple(iv[i:i + n]) for i in range(len(iv) - n + 1)}
    return grams


def containment(a: set, b: set) -> float:
    """Overlap divided by the smaller set; 0 when the smaller set has under MIN_GRAMS (too short to mean anything)."""
    return len(a & b) / min(len(a), len(b)) if min(len(a), len(b)) >= MIN_GRAMS else 0.0


def unkeyed(items: dict[str, dict]) -> list[str]:
    """Items with no work key at all: the work-identity firewall cannot see them, report them."""
    return sorted(i for i, d in items.items() if not work_keys(d.get("meta", {})))


# ---- image keys ----------------------------------------------------------------------------------------

def image_hashes(img) -> list:
    """pHash of the page and of centre crops at 90% and 80%, all on grayscale."""
    import imagehash
    g = img.convert("L")
    w, h = g.size
    out = [imagehash.phash(g, hash_size=16)]
    for f in (0.9, 0.8):
        dx, dy = int(w * (1 - f) / 2), int(h * (1 - f) / 2)
        out.append(imagehash.phash(g.crop((dx, dy, w - dx, h - dy)), hash_size=16))
    return out


def hash_distance(a: list, b: list) -> int:
    """Smallest Hamming distance over all crop pairs (a re-crop of one matches a centre crop of the other)."""
    return min(x - y for x in a for y in b)


# ---- clustering + split --------------------------------------------------------------------------------

class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def find_links(items: dict[str, dict], img_threshold: int, sym_threshold: float,
               emb_threshold: float | None = None) -> list[tuple[str, str, str, str]]:
    """items: id -> {"split": train|test, "meta": {...}?, "hashes": [...]?, "emb": vector?, "grams": set?}.
    Returns (a, b, key, evidence) for every matching pair, across AND within splits, so that clusters are
    transitive: a training page that matches a leaked training page leaves with it.
    Brute force over pairs (LSH goes here for the bulk pool): fine for eval-sized sets; the bulk pool uses LSH on the same keys."""
    ids = sorted(items)
    by_work = defaultdict(set)
    for i in ids:
        for k in work_keys(items[i].get("meta", {})):
            by_work[k].add(i)
    links, seen = [], set()
    for k, members in sorted(by_work.items()):
        m = sorted(members)
        if "|title:" in k:  # a shared title is weaker than a shared catalogue number: check each pair for a clash
            for ai, a in enumerate(m):
                for b in m[ai + 1:]:
                    if (a, b) not in seen and not titles_conflict(items[a].get("meta", {}), items[b].get("meta", {})):
                        seen.add((a, b))
                        links.append((a, b, "work", k))
            continue
        for x in m[1:]:  # one work link per pair, however many keys the pair shares
            if (m[0], x) not in seen:
                seen.add((m[0], x))
                links.append((m[0], x, "work", k))
    # One title's distinctive words inside the other's ("Grande sonate pathetique" / "Sonate pathetique", "Kinderszenen" /
    # "Kinderszenen: Traumerei") is the same work; only within one composer, never from generic words alone.
    by_word = defaultdict(list)
    for i in ids:
        sn, words = surname(items[i].get("meta", {}).get("composer", "")), distinctive_title_words(items[i].get("meta", {}))
        for w in words:
            by_word[(sn, w)].append((i, words))
    for members in by_word.values():
        for ai, (a, wa) in enumerate(members):
            for b, wb in members[ai + 1:]:
                if (wa <= wb or wb <= wa) and (min(a, b), max(a, b)) not in seen \
                        and not titles_conflict(items[a].get("meta", {}), items[b].get("meta", {})):
                    seen.add((min(a, b), max(a, b)))
                    links.append((min(a, b), max(a, b), "work", "title words " + " ".join(sorted(wa & wb))))
    for ai, a in enumerate(ids):
        da = items[a]
        for b in ids[ai + 1:]:
            db = items[b]
            if da.get("hashes") and db.get("hashes"):
                d = hash_distance(da["hashes"], db["hashes"])
                if d <= img_threshold:
                    links.append((a, b, "image_hash", f"hamming {d}"))
            if emb_threshold is not None and da.get("emb") is not None and db.get("emb") is not None:
                cos = float(sum(x * y for x, y in zip(da["emb"], db["emb"])))
                if cos >= emb_threshold:
                    links.append((a, b, "image_emb", f"cosine {cos:.3f}"))
            if da.get("grams") and db.get("grams"):
                c = containment(da["grams"], db["grams"])
                if c >= sym_threshold:
                    links.append((a, b, "symbolic", f"containment {c:.2f}"))
    return links


def clean_split(items: dict[str, dict], links: list) -> tuple[set, set, dict]:
    """Union all links into clusters; any cluster touching a held-out item (any split that is not "train": test,
    confirm, dev, tuning, calibration) leaves training entirely.
    per_key counts removed training items per key kind: an item is counted under every kind it has a link of, so the
    number does not depend on page ids or on which side of a link an id sorts to."""
    uf = UnionFind()
    for a, b, _, _ in links:
        uf.union(a, b)
    held_out_roots = {uf.find(i) for i, d in items.items() if d["split"] != "train"}
    train = {i for i, d in items.items() if d["split"] == "train" and uf.find(i) not in held_out_roots}
    removed = {i for i, d in items.items() if d["split"] == "train"} - train
    kinds_of = defaultdict(set)
    for a, b, k, _ in links:
        kinds_of[a].add(k)
        kinds_of[b].add(k)
    per_key = defaultdict(int)
    for i in removed:
        for k in kinds_of[i]:
            per_key[k] += 1
    return train, removed, dict(per_key)
