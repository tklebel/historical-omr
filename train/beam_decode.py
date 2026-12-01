"""Optional beam-search decoding of an SMT model (issue: plan P2, docs/reviews/beat_homr_plan_1124.md). The default decoder stays
train/fast_decode.greedy; this file is only used when predict_smt.py runs with OMR_DECODE_BEAM=<n>.

Each page is decoded on its own, its `beam` hypotheses forming the batch of the KV-cache step of fast_decode (self-attention K/V are
reordered when beams are reselected). Score = sum of token log-probabilities, divided by (length ** length_penalty); length counts the
tokens after <bos> up to and including <eos>. A hypothesis that has emitted <eos> stays in the beam, extended with <pad> at cost 0.
beam=1 without the guard is token-for-token the greedy decoder.

Repetition guard (repeat_guard=True): a token is blocked if appending it would make the last 8 tokens an 8-gram that already occurs twice
in the hypothesis, so no 8-gram appears more than twice (the loop failure of a long line repeating one measure)."""
import torch

from train.fast_decode import _cross_kv, _step


def blocked_tokens(seq: list[int], n: int = 8, max_repeats: int = 2) -> set[int]:
    """Tokens that may not follow `seq`: those completing an n-gram already present max_repeats times in seq."""
    if len(seq) < n - 1:
        return set()
    prefix = tuple(seq[len(seq) - (n - 1):])
    counts = {}
    for i in range(len(seq) - n + 1):
        g = tuple(seq[i:i + n])
        if g[:-1] == prefix:
            counts[g[-1]] = counts.get(g[-1], 0) + 1
    return {t for t, c in counts.items() if c >= max_repeats}


@torch.no_grad()
def _beam_one(model, enc, w2i, max_len, beam, length_penalty, repeat_guard, nbest=False):
    device = enc.device
    pad, eos, bos = w2i["<pad>"], w2i["<eos>"], w2i["<bos>"]
    layers = model.decoder.decoder.layers
    n_heads, d_head = layers[0].self_attn.num_heads, layers[0].self_attn.d_head
    cross = [(k.repeat(beam, 1, 1, 1), v.repeat(beam, 1, 1, 1)) for k, v in _cross_kv(model, enc)]
    dtype = cross[0][0].dtype
    self_kv = [(torch.empty(beam, n_heads, max_len, d_head, device=device, dtype=dtype),
                torch.empty(beam, n_heads, max_len, d_head, device=device, dtype=dtype)) for _ in layers]
    out = torch.full((beam, max_len), pad, dtype=torch.long, device=device)
    out[:, 0] = bos
    scores = torch.full((beam,), float("-inf"), device=device)
    scores[0] = 0.0   # one live hypothesis at the start, so the beams are not copies of each other
    fin = torch.zeros(beam, dtype=torch.bool, device=device)
    length = torch.zeros(beam, device=device)   # tokens after <bos>, counting <eos>
    last = 0
    for t in range(max_len - 1):
        logp = _step(model, out[:, t], t, self_kv, cross).float().log_softmax(-1)
        v = logp.shape[-1]
        if repeat_guard:
            for b in range(beam):
                if not fin[b]:
                    bl = blocked_tokens(out[b, :t + 1].tolist())
                    if bl:
                        logp[b, list(bl)] = float("-inf")
        done_row = torch.full((v,), float("-inf"), device=device)
        done_row[pad] = 0.0
        logp = torch.where(fin[:, None], done_row, logp)
        top, idx = (scores[:, None] + logp).flatten().topk(beam)
        src, tok = idx // v, idx % v
        scores = top
        out = out[src]
        out[:, t + 1] = tok
        length = length[src] + (~fin[src]).float()
        fin = fin[src] | (tok == eos)
        for k, vv in self_kv:   # reorder the cached K/V to the surviving hypotheses
            k.copy_(k[src])
            vv.copy_(vv[src])
        last = t + 1
        if fin.all():
            break
    final = scores / length.clamp(min=1) ** length_penalty
    if nbest:   # every surviving hypothesis, best first: (token ids after <bos>, summed log-probability, ended with <eos>)
        return [(out[i, 1:last + 1].tolist(), float(scores[i]), bool(fin[i])) for i in final.argsort(descending=True).tolist()]
    best = int(final.argmax())
    return out[best, :last + 1], bool(fin[best]), float(scores[best])


@torch.no_grad()
def beam_decode(model, enc, w2i, max_len, beam=4, length_penalty=0.0, repeat_guard=False, return_scores=False):
    """Same return as fast_decode.greedy: (seq (B, <=max_len) starting with <bos>, <pad> after <eos>; finished (B,) bool).
    return_scores=True adds a third value, the summed log-probability of each chosen sequence (B,)."""
    rows = [_beam_one(model, enc[i:i + 1], w2i, max_len, beam, length_penalty, repeat_guard) for i in range(enc.shape[0])]
    width = max(len(r[0]) for r in rows)
    seq = torch.full((len(rows), width), w2i["<pad>"], dtype=torch.long, device=enc.device)
    for i, r in enumerate(rows):
        seq[i, :len(r[0])] = r[0]
    finished = torch.tensor([r[1] for r in rows], device=enc.device)
    if return_scores:
        return seq, finished, torch.tensor([r[2] for r in rows])
    return seq, finished


@torch.no_grad()
def beam_decode_nbest(model, enc, w2i, max_len, beam=8, length_penalty=0.0, repeat_guard=False):
    """All `beam` final hypotheses of every page: a list (one per page) of [(token ids after <bos> incl. <eos>/<pad>, log-probability, finished)], best first
    by the same score beam_decode uses. For reranking (ops/beam_rerank.py)."""
    return [_beam_one(model, enc[i:i + 1], w2i, max_len, beam, length_penalty, repeat_guard, nbest=True) for i in range(enc.shape[0])]
