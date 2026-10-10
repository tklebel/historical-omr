import sys; sys.path.insert(0, sys.argv[1])
from firewall.keys import work_keys, find_links, clean_split
pairs = [
 ("Beethoven", "Piano Sonata No. 8 in C minor, Op. 13 'Pathétique'", "Beethoven, Ludwig van", "Sonate pathétique"),
 ("Beethoven", "Grande Sonate pathétique", "L. van Beethoven", "Sonate pathétique"),
 ("Beethoven", "Klaviersonate Pathétique c-moll", "Beethoven", "Sonate pathétique"),
 ("Beethoven", "Piano Sonata No.8, Op.13", "Beethoven", "Sonate pathétique"),
 ("Schubert", "Winterreise D 911", "Franz Schubert", "Die Winterreise"),
 ("Schubert", "Winterreise", "Franz Schubert", "Die Winterreise"),
 ("Haydn", "Sonata Hob. XVI:52", "Joseph Haydn", "Sonate Hob XVI 52"),
 ("Mozart", "Sonata KV 331", "W. A. Mozart", "Sonate A-Dur K.331"),
 ("Chopin", "Nocturne Op. 9 No. 2", "Fryderyk Chopin", "Nocturne op.9 nr 2"),
 ("Chopin", "Nocturne in E-flat major", "Chopin", "Nocturne Es-Dur"),
 ("Bach", "Das wohltemperierte Klavier I, Präludium C-Dur BWV 846", "J.S. Bach", "Prelude in C major, BWV 846"),
 ("Schumann", "Kinderszenen Op. 15", "Robert Schumann", "Kinderszenen"),
 ("Schumann", "Träumerei (Kinderszenen)", "Robert Schumann", "Kinderszenen: Träumerei"),
 ("Vivaldi", "Le quattro stagioni: La primavera RV 269", "Antonio Vivaldi", "Spring, from The Four Seasons"),
 ("Tschaikowsky", "Nussknacker-Suite op. 71a", "P. I. Tchaikovsky", "The Nutcracker Suite, Op.71a"),
]
for c1,t1,c2,t2 in pairs:
    k1, k2 = work_keys({"composer":c1,"title":t1}), work_keys({"composer":c2,"title":t2})
    items = {"test1":{"split":"test","meta":{"composer":c1,"title":t1}}, "tr1":{"split":"train","meta":{"composer":c2,"title":t2}}}
    tr, rm, _ = clean_split(items, find_links(items, 60, 0.3))
    print(("LINKED  " if rm else "MISSED  ") + f"{t1!r} {sorted(k1)}  ||  {t2!r} {sorted(k2)}")
# B8: splits
for sp in ["dev","confirm","tuning","calibration","test","Train","",None]:
    items = {"h":{"split":sp,"meta":{"composer":"Bach","title":"BWV 66"}}, "t":{"split":"train","meta":{"composer":"Bach","title":"Kantate BWV 66"}}, "u":{"split":"train","meta":{"composer":"Bach","title":"BWV 1"}}}
    tr, rm, pk = clean_split(items, find_links(items, 60, 0.3))
    print(f"B8 heldout split={sp!r}: train kept {sorted(tr)} removed {sorted(rm)}")
# chain of 3 copies of a test work (M20 class) via one key
items = {f"x{i}":{"split":"train","meta":{"composer":"Bach","title":"BWV 66"}} for i in range(4)}
items["zz"] = {"split":"test","meta":{"composer":"Bach","title":"BWV 66"}}
tr, rm, pk = clean_split(items, find_links(items, 60, 0.3)); print("chain:", sorted(tr), sorted(rm), pk)
