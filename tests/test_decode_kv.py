"""KV-cached greedy decoding (train/fast_decode.py) must give the same tokens as the old full-prefix loop (predict_smt.decode_slow)."""
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]   # train/ is on the path when train_smt runs as a script

VOCAB = ["<pad>", "<bos>", "<eos>", "a", "b", "c", "d", "e", "f", "g"]
MAX_LEN = 60


def tiny_model():
    from train.train_smt import model_for
    torch.manual_seed(0)
    w2i = {t: i for i, t in enumerate(VOCAB)}
    model = model_for(w2i).float().eval()
    g = torch.Generator().manual_seed(5)
    d = model.decoder
    with torch.no_grad():   # a random-init model emits one repeated token; random output weights make the rows differ and end at different steps
        d.vocab_projection.weight.copy_(torch.randn(d.vocab_projection.weight.shape, generator=g) * 0.3)
        d.vocab_projection.bias.zero_()
        d.vocab_projection.bias[w2i["<eos>"]] = -0.3
    return model, w2i


def encoder_out(model, batch=6):
    """Random encoder output (the random ConvNext maps every input to nearly the same features); fixed seed."""
    g = torch.Generator().manual_seed(7)
    shape = model.forward_encoder(torch.rand(1, 1, 256, 96, generator=g)).shape
    return torch.randn(batch, *shape[1:], generator=g) * 3


def test_cached_equals_slow_and_rows_end_at_different_lengths():
    from train.fast_decode import greedy
    from train.predict_smt import decode_slow
    model, w2i = tiny_model()
    with torch.no_grad():
        enc = encoder_out(model)
        slow_seq, slow_fin = decode_slow(model, enc, w2i, MAX_LEN)
        for compact_every in (16, 4, 10**9):   # compaction on every step window, often, never
            seq, fin = greedy(model, enc, w2i, MAX_LEN, compact_every=compact_every)
            assert seq.tolist() == slow_seq.tolist()
            assert fin.tolist() == slow_fin.tolist()
    ends = [s.index(w2i["<eos>"]) if w2i["<eos>"] in s else None for s in slow_seq.tolist()]
    assert len({e for e in ends}) >= 3, ends   # the batch really has rows ending at different lengths
    assert None in ends and any(e is not None for e in ends), ends   # at least one row hits max_len, one ends early
