import sys; sys.path.insert(0, sys.argv[1])
from firewall.keys import find_links, clean_split
pairs = [
 ({"composer":"Bach, Johann Sebastian","title":"Jesu, Joy of Man's Desiring (Cantata)"},{"composer":"Bach, Johann Sebastian","title":"Jesu, Joy of Man's Desiring (Chorale)"}),
 ({"composer":"Beethoven","title":"Ode to Joy (from Symphony No. 9)"},{"composer":"Beethoven","title":"Ode to Joy, chorale for SATB"}),
 ({"composer":"Bach","title":"Wachet auf, ruft uns die Stimme (Cantata)"},{"composer":"Bach","title":"Wachet auf, ruft uns die Stimme (Chorale prelude, organ)"}),
 ({"composer":"Pachelbel","title":"Canon in D (1680)"},{"composer":"Pachelbel","title":"Canon in D for 3 violins"}),
 ({"composer":"Handel","title":"Water Music Suite No. 1"},{"composer":"Handel","title":"Water Music, Suite No. 1, 2nd movement"}),
 ({"composer":"Mendelssohn","title":"Wedding March (Midsummer Night's Dream)"},{"composer":"Mendelssohn","title":"Wedding March for organ (1843)"}),
]
for a,b in pairs:
    items={"t":{"split":"test","meta":a},"r":{"split":"train","meta":b}}
    _,removed,_=clean_split(items,find_links(items,60,0.3))
    print("LINKED" if removed else "LEAK  ", a["title"],"|",b["title"])
