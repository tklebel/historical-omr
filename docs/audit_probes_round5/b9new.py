import sys, random; sys.path.insert(0, sys.argv[1])
from firewall.keys import work_keys, find_links, clean_split
def linked(c1,t1,c2,t2):
    items = {"test1":{"split":"test","meta":{"composer":c1,"title":t1}}, "tr1":{"split":"train","meta":{"composer":c2,"title":t2}}}
    links = find_links(items, 60, 0.3); tr, rm, _ = clean_split(items, links)
    return bool(rm), [l[3] for l in links]
SAME = [  # same work, realistic catalogue/title variants
 ("Beethoven","Mondscheinsonate","Beethoven","Sonata quasi una fantasia Op. 27 No. 2"),
 ("Beethoven","Symphony No. 5 in C minor, Op. 67","Beethoven","5. Sinfonie c-Moll op. 67"),
 ("Bach","Goldberg-Variationen BWV 988","J. S. Bach","Aria mit verschiedenen Veraenderungen"),
 ("Bach","Matthäus-Passion","J.S. Bach","St Matthew Passion, BWV 244"),
 ("Mozart","Eine kleine Nachtmusik","Mozart","Serenade No. 13 in G major, K. 525"),
 ("Mozart","Requiem in D minor","W.A. Mozart","Requiem K.626"),
 ("Schubert","Die schöne Müllerin, D. 795","Schubert","Die schoene Muellerin"),
 ("Schubert","Erlkönig","Schubert","Erlkoenig D 328"),
 ("Händel","Messiah HWV 56","Handel","Der Messias"),
 ("Chopin","Polonaise As-Dur op. 53","Chopin","Polonaise héroïque"),
 ("Schumann","Dichterliebe op.48","Schumann","Dichterliebe, Op. 48"),
 ("Liszt","Liebesträume S.541","Franz Liszt","Liebestraum No. 3"),
 ("Debussy","Clair de lune","Claude Debussy","Suite bergamasque: Clair de lune"),
 ("Bach","BWV 1007","Bach","Cello Suite No. 1 in G major BWV1007"),
 ("Haydn","Hob.XVI/52","Haydn","Sonata in E-flat, Hob. XVI: 52"),
]
DIFF = [  # different works by one composer: should NOT be linked
 ("Beethoven","Sonata Op. 2 No. 1","Beethoven","Sonata Op. 2 No. 3"),
 ("Chopin","Nocturne Op. 9 No. 1","Chopin","Nocturne Op. 9 No. 2"),
 ("Schubert","Impromptu D 899 No. 3","Schubert","Impromptu D 935 No. 2"),
 ("Mozart","Piano Concerto No. 21 K. 467","Mozart","Piano Concerto No. 23 K. 488"),
 ("Bach","Prelude BWV 846","Bach","Prelude BWV 847"),
 ("Schumann","Kinderszenen: Träumerei","Schumann","Kinderszenen: Von fremden Ländern und Menschen"),
 ("Bach","Cantata BWV 140 Wachet auf","Bach","Choral Wachet auf BWV 645"),
 ("Beethoven","Symphony No. 3 Eroica","Beethoven","Eroica Variations Op. 35"),
 ("Liszt","Hungarian Rhapsody No. 2","Liszt","Hungarian Rhapsody No. 6"),
 ("Brahms","Hungarian Dance No. 5","Brahms","Hungarian Dance No. 1"),
 ("Mendelssohn","Lieder ohne Worte Op. 19 No. 1","Mendelssohn","Lieder ohne Worte Op. 62 No. 6"),
 ("Bach","Ave Maria","Gounod","Ave Maria"),
 ("Schubert","Ave Maria D 839","Schubert","Ave verum"),
 ("Grieg","Lyric Pieces Op. 12 No. 1 Arietta","Grieg","Lyric Pieces Op. 43 No. 1 Butterfly"),
 ("Mozart","Sonata in C major K. 545","Mozart","Sonata in C major K. 330"),
 ("Bach","Partita No. 2 in D minor BWV 1004","Bach","Partita No. 2 in C minor BWV 826"),
 ("Anonymous","Kyrie","Anonymous","Kyrie"),
 ("Palestrina","Missa Papae Marcelli: Kyrie","Palestrina","Missa brevis: Kyrie"),
]
ms = 0
print("SAME work (want LINKED):")
for c in SAME:
    l, ev = linked(*c); ms += not l; print(("  LINKED " if l else "  MISSED ") + f"{c[1]!r} || {c[3]!r}  {ev[:2]}")
fl = 0
print("DIFFERENT works (want not linked):")
for c in DIFF:
    l, ev = linked(*c); fl += l; print(("  FALSE-LINK " if l else "  ok         ") + f"{c[1]!r} || {c[3]!r}  {ev[:2]}")
print(f"same-work missed {ms}/{len(SAME)}; different-work falsely linked {fl}/{len(DIFF)}")
# B17 order independence: one pool, 50 random relabelings of ids
random.seed(1)
base = [("test","Bach","BWV 66"),("train","Bach","Kantate BWV 66"),("train","J.S. Bach","BWV 66 Erfreut euch"),("train","Bach","BWV 66a"),
        ("train","Bach","BWV 1"),("test","Chopin","Nocturne Op. 9 No. 2"),("train","Chopin","Nocturne op.9 nr 2"),("train","Chopin","Op. 9")]
res = set()
for trial in range(50):
    names = random.sample([f"{random.choice('abcxyz')}{i}" for i in range(100)], len(base))
    items = {n: {"split": s, "meta": {"composer": c, "title": t}} for n, (s, c, t) in zip(names, base)}
    tr, rm, pk = clean_split(items, find_links(items, 60, 0.3))
    res.add((len(rm), tuple(sorted(pk.items()))))
print("B17 50 id relabelings -> distinct (removed, per_key) outcomes:", res)
