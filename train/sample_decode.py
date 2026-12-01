"""Sampled decoding of an SMT model with the KV cache of train/fast_decode.py (issue #138: GRPO and the best-of-G gate).

fast_decode.greedy is not touched (every scored decode uses it); this reuses its cache helpers and draws each token from
softmax(logits / temperature) instead of taking the argmax. temperature 0 is greedy, token for token (tests/test_grpo.py).
Every row of `enc` is one answer: to draw G answers per picture, pass enc.repeat_interleave(G, 0)."""
import torch

from fast_decode import _cross_kv, _step


@torch.no_grad()
def sample(model, enc, w2i, max_len, temperature=1.0, generator=None, prefix=None):
    """Returns (seq, finished, logp): seq (B, <=max_len) starts with <bos>, <pad> after <eos>; finished (B,) bool; logp (B,) the sum of
    the log-probabilities (at temperature 1) of the drawn tokens up to and including <eos>, for ranking answers."""
    b, device = enc.shape[0], enc.device
    pad, eos = w2i["<pad>"], w2i["<eos>"]
    layers = model.decoder.decoder.layers
    n_heads, d_head = layers[0].self_attn.num_heads, layers[0].self_attn.d_head
    cross_kv = _cross_kv(model, enc)
    dtype = cross_kv[0][0].dtype
    shape = (b, n_heads, max_len, d_head)
    self_kv = [(torch.empty(shape, device=device, dtype=dtype), torch.empty(shape, device=device, dtype=dtype)) for _ in layers]
    out = torch.full((b, max_len), pad, dtype=torch.long, device=device)
    out[:, 0] = w2i["<bos>"]
    fin = torch.zeros(b, dtype=torch.bool, device=device)
    logp = torch.zeros(b, device=device)
    last = 0
    for t in range(max_len - 1):
        logits = _step(model, out[:, t], t, self_kv, cross_kv).float()
        lp = torch.log_softmax(logits, -1)
        if temperature == 0:
            nxt = logits.argmax(-1)
        else:
            nxt = torch.multinomial(torch.softmax(logits / temperature, -1), 1, generator=generator)[:, 0]
        if prefix is not None and t + 1 < prefix.shape[1]:   # issue #170: rows with prefix[:, t+1] >= 0 take that token instead of the drawn one
            nxt = torch.where(prefix[:, t + 1] >= 0, prefix[:, t + 1], nxt)
        logp += torch.where(fin, torch.zeros_like(logp), lp.gather(1, nxt[:, None])[:, 0])
        nxt = torch.where(fin, torch.full_like(nxt, pad), nxt)
        out[:, t + 1] = nxt
        fin = fin | (nxt == eos)
        last = t + 1
        if fin.all():
            break
    return out[:, :last + 1], fin, logp
