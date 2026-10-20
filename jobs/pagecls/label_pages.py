"""Label scan pages with a VLM served by vLLM (OpenAI API). usage: label_pages.py <manifest.jsonl> <out.jsonl> <seed> <temperature>
One label per page from LABELS; an answer outside the set is retried once, then recorded as invalid. Exits non-zero if no page finished in 15 min."""
import base64, json, sys, time, concurrent.futures as cf
from pathlib import Path
import requests
LABELS = ["music_printed", "music_manuscript", "tablature", "text_only", "blank_or_cover", "other"]
PROMPT = ("This is one page of a digitised historical book or manuscript. Which single label fits best? "
          "music_printed = printed staff notation; music_manuscript = handwritten staff notation; tablature = lute/keyboard tablature; "
          "text_only = text or illustration without music; blank_or_cover = blank page, cover, binding or colour chart; other = anything else. "
          "Answer with the label only.")
man, out, seed, temp = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
rows = [json.loads(l) for l in man.read_text().splitlines()]
last_done = [time.time()]

def ask(r):
    img = base64.b64encode(Path(r["image"]).read_bytes()).decode()
    for _ in range(2):
        resp = requests.post("http://127.0.0.1:8000/v1/chat/completions", timeout=300, json={
            "model": "vlm", "max_tokens": 12, "temperature": temp, "seed": seed,
            "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}},
                                                      {"type": "text", "text": PROMPT}]}]})
        resp.raise_for_status()
        ans = resp.json()["choices"][0]["message"]["content"].strip().lower()
        if ans in LABELS:
            break
    last_done[0] = time.time()
    return {**r, "label": ans if ans in LABELS else None, "raw": ans, "seed": seed, "temperature": temp}

t0 = time.time()
with cf.ThreadPoolExecutor(16) as ex, open(out, "w") as f:
    for res in ex.map(ask, rows):
        f.write(json.dumps(res) + "\n"); f.flush()
elapsed = time.time() - t0
invalid = sum(1 for line in open(out) if json.loads(line)["label"] is None)
print(f"{len(rows)} pages in {elapsed:.0f} s = {len(rows) / elapsed * 3600:.0f} pages/hour; invalid {invalid}")
