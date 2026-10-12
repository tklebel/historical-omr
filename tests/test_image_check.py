"""The vectorised nearest-eval search in firewall/image_check.py gives the same distance and the same nearest page as
firewall.keys.hash_distance done pair by pair."""
import random

import imagehash
import numpy as np

from firewall import image_check, keys


def random_hashes(rnd):
    return [str(imagehash.ImageHash(np.array([rnd.random() < .5 for _ in range(256)]).reshape(16, 16))) for _ in range(3)]


def test_nearest_matches_pairwise_hash_distance():
    rnd = random.Random(0)
    pool = [random_hashes(rnd) for _ in range(40)]
    ev = [random_hashes(rnd) for _ in range(25)]
    pool[7] = [ev[11][1], *random_hashes(rnd)[:2]]   # a crop of pool page 7 equals a crop of eval page 11
    dist, arg = image_check.nearest(image_check.bits(pool), image_check.bits(ev), chunk=8)
    as_obj = lambda hs: [imagehash.hex_to_hash(h) for h in hs]  # noqa: E731
    for i, p in enumerate(pool):
        d = [keys.hash_distance(as_obj(p), as_obj(e)) for e in ev]
        assert dist[i] == min(d) and d[arg[i]] == min(d)
    assert dist[7] == 0 and arg[7] == 11
