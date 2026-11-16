"""Greedy decoding of an SMT model with a KV cache, token-identical to the full-prefix loop (predict_smt.decode_slow).

Self-attention K/V are cached per layer, cross-attention K/V come from the encoder output once, and every `compact_every` steps the
rows that already ended are dropped from the batch. The vendored model (data/raw/git/smt/smt_model/modeling_smt.py) is not edited;
this reuses its weights and mirrors DecoderLayer.forward in eval mode (dropout off, padding mask unused on the flash path)."""
import torch
import torch.nn.functional as F


def _heads(t, n):
    b, l, d = t.shape
    return t.view(b, l, n, d // n).transpose(1, 2)


def _attend(attn, q, k, v):
    out = F.scaled_dot_product_attention(q, k, v, scale=attn.scale)
    return attn.out_proj(attn._merge_heads(out))


def _cross_kv(model, enc):
    """Per layer (K, V) of the encoder output, exactly as forward_decoder builds the keys (with 2D positions) and values (without)."""
    feats = torch.flatten(enc, start_dim=2, end_dim=3).permute(0, 2, 1)
    feats2d = torch.flatten(model.pos2D(enc), start_dim=2, end_dim=3).permute(0, 2, 1)
    kv = []
    for layer in model.decoder.decoder.layers:
        a = layer.cross_attn
        kv.append((a._split_heads(a.k_proj(feats2d)), a._split_heads(a.v_proj(feats))))
    return kv


def _step(model, tok, t, self_kv, cross_kv):
    """One token for every row in the batch: tok (B,) at position t -> logits (B, vocab)."""
    dec = model.decoder
    x = dec.embedding(tok[:, None]) + dec.position_encoding.pe[t:t + 1]
    for layer, (ck, cv), (sk, sv) in zip(dec.decoder.layers, cross_kv, self_kv):
        a = layer.self_attn
        sk[:, :, t] = a._split_heads(a.k_proj(x))[:, :, 0]
        sv[:, :, t] = a._split_heads(a.v_proj(x))[:, :, 0]
        x = layer.norm_layers[0](x + _attend(a, a._split_heads(a.q_proj(x)), sk[:, :, :t + 1], sv[:, :, :t + 1]))
        c = layer.cross_attn
        x = layer.norm_layers[1](x + _attend(c, c._split_heads(c.q_proj(x)), ck, cv))
        x = layer.norm_layers[2](x + layer.ffn(x))
    return dec.vocab_projection(x)[:, 0]


@torch.no_grad()
def greedy(model, enc, w2i, max_len, compact_every=16):
    """Returns (seq, finished) like the old loop: seq (B, <=max_len) starts with <bos>, rows are <pad> after their <eos>; finished (B,) bool."""
    b, device = enc.shape[0], enc.device
    pad, eos = w2i["<pad>"], w2i["<eos>"]
    layers = model.decoder.decoder.layers
    n_heads, d_head = layers[0].self_attn.num_heads, layers[0].self_attn.d_head
    cross_kv = _cross_kv(model, enc)
    shape = (b, n_heads, max_len, d_head)
    self_kv = [(torch.empty(shape, device=device, dtype=cross_kv[0][0].dtype), torch.empty(shape, device=device, dtype=cross_kv[0][0].dtype)) for _ in layers]
    out = torch.full((b, max_len), pad, dtype=torch.long, device=device)
    out[:, 0] = w2i["<bos>"]
    finished = torch.zeros(b, dtype=torch.bool, device=device)
    rows = torch.arange(b, device=device)   # original index of each row still in the batch
    fin = torch.zeros(len(rows), dtype=torch.bool, device=device)   # finished flags of those rows
    last = 0
    for t in range(max_len - 1):
        nxt = _step(model, out[rows, t], t, self_kv, cross_kv).argmax(-1)
        nxt = torch.where(fin, torch.full_like(nxt, pad), nxt)
        out[rows, t + 1] = nxt
        fin = fin | (nxt == eos)
        finished[rows] = fin
        last = t + 1
        if fin.all():
            break
        if (t + 1) % compact_every == 0 and fin.any():
            keep = ~fin
            rows, fin = rows[keep], fin[keep]
            cross_kv = [(k[keep], v[keep]) for k, v in cross_kv]
            self_kv = [(k[keep], v[keep]) for k, v in self_kv]
    return out[:, :last + 1], finished
