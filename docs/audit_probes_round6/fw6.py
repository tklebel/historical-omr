import sys; sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
from firewall.keys import find_links, clean_split, work_keys
pairs = [  # (test meta, train meta, same work?)
 ({"composer":"Brahms, Johannes","title":"Hungarian Dance No. 5"},{"composer":"Brahms, Johannes","title":"Hungarian Dance No. 5 (piano 4 hands)"},True),
 ({"composer":"Liszt, Franz","title":"Liebestraum No. 3"},{"composer":"Liszt, Franz","title":"Liebestraum No. 3 (1850)"},True),
 ({"composer":"Beethoven","title":"Moonlight Sonata, 1st movement"},{"composer":"Beethoven","title":"Moonlight Sonata No. 14"},True),
 ({"composer":"Beethoven","title":"Symphony No. 9 (arr. for 2 pianos)"},{"composer":"Beethoven","title":"Symphony No. 9"},True),
 ({"composer":"Mozart","title":"Eine kleine Nachtmusik, 2nd movement"},{"composer":"Mozart","title":"Eine kleine Nachtmusik"},True),
 ({"composer":"Grieg","title":"Peer Gynt Suite No. 1"},{"composer":"Grieg","title":"Peer Gynt, Op. 23 (incidental music)"},True),
 ({"composer":"Mussorgsky","title":"Pictures at an Exhibition"},{"composer":"Mussorgsky","title":"Pictures at an Exhibition (Orchestral Suite)"},True),
 ({"composer":"Bach","title":"Goldberg Variations"},{"composer":"Bach","title":"Goldberg-Variationen (Aria)"},True),
 ({"composer":"Schubert","title":"Ständchen"},{"composer":"Schubert","title":"Staendchen (Serenade)"},True),
 ({"composer":"Händel","title":"Messiah: Hallelujah"},{"composer":"Haendel","title":"Messiah"},True),
 ({"composer":"Debussy","title":"Clair de lune"},{"composer":"Debussy","title":"Suite bergamasque: Clair de lune"},True),
 ({"composer":"Chopin","title":"Nocturne Op. 9 No. 2"},{"composer":"Chopin","title":"Nocturne in E-flat major, Op.9, No.2 (1832)"},True),
 ({"composer":"Vivaldi","title":"The Four Seasons: Spring"},{"composer":"Vivaldi","title":"Spring (Le quattro stagioni), Concerto No. 1"},True),
 ({"composer":"Mozart","title":"Requiem: Lacrimosa"},{"composer":"Mozart","title":"Requiem in D minor, K. 626"},True),
 ({"composer":"Beethoven","title":"Für Elise"},{"composer":"Beethoven","title":"Fuer Elise, WoO 59"},True),
]
for n,(a,b,same) in enumerate(pairs):
    items={"t":{"split":"test","meta":a},"r":{"split":"train","meta":b}}
    L=find_links(items,60,0.3); train,removed,_=clean_split(items,L)
    print(n, "LINKED" if removed else "LEAK  ", a["title"],"|",b["title"], sorted(work_keys(a)),sorted(work_keys(b)))
