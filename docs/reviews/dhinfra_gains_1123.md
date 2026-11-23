# What historical-omr can gain from DHinfra (www.dhinfra.at), read 2026-11-23 from public pages only
Method: pages fetched with ops/probe.py (robots-aware, GRID_TASK dhinfra-1123); text kept in tmp/dhinfra/ (not committed). No login, no credentials, no invitation link used. Pages read: home, /about, /gpu-cluster, /policy/service (v0.4.1, 18 Sep 2026), /policy/technical (v0.4.1), /2026-10-16-crash-hackathon, /2026-06-26-use-case-inscriptions, /2026-10-12-public-launch-report, /digitization, https://crash-this.github.io/. /docs is 404 (the documentation sits behind the login). Not read: the Europeana mail (Ruggero's Gmail; the Manager must relay the text), the other use-case posts, /governance, /impact.

## (1) GPUs, share, job length, storage
- Graz: 12x NVIDIA H200 (141 GB each), 11x RTX PRO 6000 (96 GB each), 4x L40S (48 GB each). "Figures are indicative." [/gpu-cluster]
- Krems (second site): 6x H200 (141 GB), used for LLM serving and application hosting; "different limits may apply". [/gpu-cluster]
- Access paths: SSH + SLURM (batch, multi-GPU and multi-node over InfiniBand, own containers with Apptainer), JupyterHub notebooks (run as scheduled jobs), OpenAI-compatible LLM and embedding API. [/gpu-cluster]
- Storage: fast NVMe next to the GPUs plus slower capacity; at least 100 TB fast and 500 TB slow across sites; project storage is "short and mid-term", ZFS over NFS, quota set at project approval, changed by a request; not a long-term repository, no backup unless agreed in writing. [/gpu-cluster, /about, /policy/technical 5, /policy/service 9]
- Per-project GPU share: "stated in the platform documentation"; sustained use above it needs advance agreement, may be limited or charged. Unknown, needs console docs. [/policy/service 5]
- Job length limit, queue priority, preemption: "operational controls" set by SLURM; numbers unknown, needs console docs. [/policy/technical 4]
- Advance reservations: not available ("on the roadmap"); fixed-time capacity only by agreement with the Operations Team. [/policy/technical 4]
- A project request states expected compute as "compute tokens" over the project duration and how use is spread in time; no volume named = base allocation; the project budget is a limit on "billing minutes" in SLURM. How many GPU-hours one token or base allocation is: unknown, needs console docs. [/policy/service 3, /policy/technical 8]
- Cost: "free of charge until 31 December 2026" for accepted projects; "no usage fees at the point of use today". After 2026-12-31 unknown. [/gpu-cluster, /about]
- Project end date: set at request; a project past it is archived (storage read-only), then purged after a retention period (period in the privacy notice, not read). [/policy/technical 6, 10]

## (2) Hosted model API
- It exists: OpenAI-compatible chat and embedding endpoints, project-scoped keys (several labelled keys per member, secret shown once), per-key rate tier, group token budget, per-model access lists, per-model concurrency limit; prompt caching accounted at a reduced rate. [/gpu-cluster, /policy/service 6, /policy/technical 3]
- Models: "large open-weight language models, vision models and embedding models" run on the cluster itself, data stays in the academic network. [/2026-10-16-crash-hackathon, /home news] No model list is public; the list "lives in the platform documentation". Names, licences, limits: unknown, needs console docs.
- Free or charged: budgets per group; "may be charged" beyond base access. No per-token price on the public pages. [/policy/service 5]
- Rule for us: list only. No proprietary or paid model without Ruggero's per-model word; open-weight only is what the pages describe, but whether any hosted model is proprietary cannot be seen: unknown, needs console docs.
- Content: prompts and outputs are not retained in normal logs; metadata and token counts are. [/policy/technical 7]

## (3) Shared datasets
- Named for CRASH: "a prepared dataset of illuminated charters with ground truth", the Kulturpool API, and (per the Manager) a Europeana dataset mail. [/2026-10-16-crash-hackathon, crash-this.github.io] Licences, sizes, whether any holds score images: unknown, needs the Europeana mail and console docs.
- Illuminated charters are not music scores; the Kulturpool and Europeana collections may hold printed or manuscript music, unknown until the dataset description is read.
- Use case on the site that resembles ours: HTR for Latin stone inscriptions (fine-tuning CATMuS-Print Large with synthetic images, 5-fold CV, parallel SLURM jobs). It shows the cluster has been used for a small-data text-recognition study; no music. [/2026-06-26-use-case-inscriptions]
- DHinfra links to repositories ARCHE, GAMS, Phaidra for long-term data. [/about]

## (3b) Europeana sets (from the CRASH organizers' mail of 15 Nov, relayed by the Manager; not read by me, source: mail text)
- Toy set: 20,000 openly licensed Europeana items from 404 institutions in 31 countries; 18,105 have a thumbnail; 1.5 GB in a read-only Google Drive folder shared with Ruggero. Files: one metadata table (title, description, type, institution, country, rights, links, ready attribution line), a thumbnails zip, and vectors (SigLIP 2 image and text, Qwen3-Embedding-4B, CLIP, multilingual-e5). Licences: public domain, CC0, CC BY, CC BY-SA; attribution to Europeana and the institution is required. Two more toy sets follow within two weeks.
- Full set on the DHinfra cluster at the event: about 1.06 M records, 920 k thumbnails, 760 k IIIF manifests, XML dumps of about 1,050 datasets, 350 k entities, 270 k annotations, 9,300 galleries, SigLIP 2 and Qwen3 vectors. Data stays on the cluster; publishing follows each item's rights.
- Music scores in it: unknown. The mail says nothing about scores, and the only column that could tell is the metadata table's "type" (Europeana types are IMAGE, TEXT, SOUND, VIDEO, 3D; a score would sit under IMAGE or TEXT, so "type" alone may not separate it) plus title and description words. I have not downloaded the Drive folder (Ruggero's account; the Manager decides). Ways to find out without it: the Manager reads the table's type, title and description columns for words like score, partitur, musique, Noten, notation; or, on the cluster, search the full set's metadata the same way. Thumbnails only (no full-resolution scans) would also limit use for training, since our model needs full line images.
- Use for us: a possible source of historical score images with open licences and a ready attribution line; useful only if a count of music items is large enough, which is unknown. Licences in this set (PD, CC0, CC BY, CC BY-SA) are the kind our hackathon licence list counts as open.
- Count by the Manager (items.parquet only, 3.5 MB; title and description searched for score, partitur, musique, noten, notation, sheet music, partition, spartito, partitura, neume, choirbook, antiphon, gradual, songbook, hymnal): 8 hits in 20,000 items (7 TEXT, 1 IMAGE), about 3 to 4 real music items (France and Spain, PDM or CC BY), the rest false hits; a Finnish medieval codex fragment may hold neumes, unchecked. That is about 0.02% score-like items, thumbnails only (400 px): not usable for line-level training. The full 1.06 M-record set may hold a few hundred; the same search can run there after sign-in (estimate by scaling, not measured). Source: Manager message 2026-11-24, not re-run by me.

## (4) What the CRASH project group gives
- Public pages: every participant gets a cluster account and documentation on 23 Nov; teams run their own jobs on H200, RTX PRO 6000 and L40S and call the API; hackathon 30 Nov to 1 Dec in Graz. [/2026-10-16-crash-hackathon] crash-this.github.io says "registration closed, fully booked", with a Matrix room for teams.
- Shared group, toy datasets after Wed 25 Nov: from the Manager's mail summary only. Quota, GPU share and expiry of the CRASH group: unknown, needs console docs. Whether CRASH group use is counted against the "free until 31 Dec" rule: unknown.

## (5) Rules that conflict or need care against ours
- No Hugging Face upload: the policy does not forbid it, so no conflict; it is our rule. Whether compute nodes can reach huggingface.co is unknown ("data stays inside the academic network" suggests limited internet); weights may need copying in from artemis.
- Mixed-licence data: the policy text I read does not use the words "mixed licence". It says users must not "process data whose legal, contractual, ethical, or security requirements are incompatible with DHinfra.at's baseline without prior approval" and must not process content they are not legally permitted to. [/policy/service 7, 8] Our 22 sources include non-commercial and no-licence ones, so describe them in the project request and ask. See docs/reviews/hackathon_licences_1120.md.
- Credit: outputs substantially supported must acknowledge "Digital Humanities Infrastructure Austria (DHinfra.at)" and GPU use must cite Atzenhofer-Baumgartner et al. 2026 (doi 10.25365/phaidra.765). New duty for the paper. [/policy/service 14]
- Nothing deleted: the cluster purges project storage after archive; keep every result and saved model also on artemis NFS. Users back up their own data. [/policy/service 9]
- Monitoring: all use logged and may be reported to funders; matches our "use is logged" note. No credentials by mail. [/policy/service 4, 12]
- Read-only databases, no kill by name, A07 stamp, pick-lane: not touched by their policy; pick-lane and the stamp are MUSICA rules and do not apply to DHinfra jobs unless the Manager says so.
- AI Act: infrastructure is self-assessed as research use; our model (reads music scores) is not in the listed high-risk areas. [/policy/service 10]
- Free-capacity-only: the policy says best-effort, no guarantee of queue times or scratch persistence. [/policy/service 11]

## (6) Cost/benefit against MUSICA (idle queue at Linz and Vienna)
- What 75 GPU-h there would give (my estimate, not measured on their cluster): the F2/F3 runs of about 6.4 H100-h each (hackathon_plan_1111.md) on an H200 or RTX PRO 6000, free until 2026-12-31, with interactive access and no preemption mentioned (unknown, needs console docs). MUSICA idle queue: preemptible, wait differs by site (27 h against 1.5 h seen on 2026-09-27); that wait is the cost avoided.
- Not measured: speed of an H200 or RTX PRO 6000 against the H100 for our runs (different cards were already flagged as a risk to comparability on the notes page: one check per card type needed); queue wait on DHinfra.
- Costs: new duties (credit line, prior approval for mixed-licence data), data must be copied in and out, results run on a third card type, project ends and gets archived, free capacity ends 2026-12-31.
- Recommendation: ask for the test project (about 75 GPU-h), run the 8,000-line format test there once as the speed and card check, keep MUSICA for the long runs until the console docs give job length and share.

## Other projects that may gain (from what the pages say; I know them only from the shared notes)
- Any project that serves or queries open-weight language models (hosted API, no cluster account needed): the persona-sweep and reap-judge style work named in the MUSICA skill. Needs: model list and licences from the console. Not verified.
- Any project in humanities or cultural-heritage data (the eligibility test in /policy/service 2). Projects on social-media data (Reddit, Bluesky) do not fit the eligibility text and would need a personal-data review.

## Open items for after Ruggero signs in
Per-project GPU share; job time limit; token and billing-minute amounts; model list and licences; compute-node internet; retention period; CRASH group quota; Europeana/charters dataset licences; whether the test project is capped in GPU-h; free-until date for the CRASH group.
