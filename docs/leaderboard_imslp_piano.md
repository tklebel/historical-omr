# IMSLP Piano Scores leaderboard (guangyangmusic)

Read 2026-10-11 through `ops/probe.py` (robots read first). Space: https://huggingface.co/spaces/guangyangmusic/IMSLP-Piano-Scores-leaderboard
(sdk gradio 5.43.1, licence mit, `hf_oauth: true`; stage RUNNING). Files read: `README.md`, `app.py`, `src/about.py`, `src/envs.py`, `src/populate.py`,
`src/display/utils.py`. Not read: `src/display/css_html_js.py`, `src/display/formatting.py`.

## What is scored
32 real IMSLP piano page scans (public images: dataset https://huggingface.co/datasets/guangyangmusic/IMSLP-Piano-Scores, gated).
Ground truth is a PRIVATE dataset `guangyangmusic/IMSLP-Piano-Scores-private` (column `musicxml`), loaded by the Space with its own token, never shown.
Metric: OMR-NED from musicdiff (efficient-musicdiff commit 646bef943f58aba093d467900908a3a455e1beed), lower is better; the Space runs
`python -m musicdiff --ml_training_evaluation --ground_truth_folder gt --predicted_folder pred --output_folder output` and takes the
penultimate row, last column of the output csv as the score (`df.iloc[-2].iloc[-1]`).

## How a submission works (from app.py and src/about.py)
1. Predict MusicXML for each of the 32 images, in dataset order.
2. Write ONE JSON file: a list of raw MusicXML strings, `["<?xml ... score 1 ...>", "<?xml ... score 2 ...>", ...]`. The list length must equal the test set size
   or the Space answers "Count mismatch" and does not score. A missing page must still occupy its slot (an empty or invalid string; the card text of copista says a page without output "counts as read entirely wrong").
3. Open the Space, tab "Submit & Evaluate", log in with Hugging Face (`gr.LoginButton`; an anonymous submission is refused: "Please login with Hugging Face to submit"),
   upload the JSON, fill Model Name, optional Model Hub ID (used to look up licence, `sha`), optional Parameters (billions), press "Start Evaluation".
4. The score is computed server-side and appended to `results.csv` in the public dataset `guangyangmusic/IMSLP-Piano-Scores-leaderboard-results`
   (file `submission_log.csv` there holds username and timestamp per submission).

Auth: Hugging Face OAuth login. Daily limit: `DAILY_SUBMISSION_LIMIT = 5` per HF username per rolling 24 h (src/envs.py; counted from submission_log.csv; the quota entry is written BEFORE the evaluation, so a failed upload still uses a slot).
Nothing stops a user submitting under a different Model Name; every submission appends a row (duplicates exist in the table). The Space restarts every 1800 s.
Consequence for us: the hidden-GT score is available only by uploading our predictions, and each upload is one look at the test set. Do 1 submission per system, never tune on the score.
Our submissions would be recorded publicly under our HF username and Model Name.

## Current table (results.csv read 2026-10-11, last commit 2026-10-10T05:43:10Z, 45 rows), sorted by OMR-NED ascending
| Rank | Model | OMR-NED | Submitter | Hub ID | Licence | Params (B) | Model sha |
|---|---|---|---|---|---|---|---|
| 1 | copista-28m-1.3.4 | 0.16431727975776422 | hidude562 | kobimusic/copista-28m | apache-2.0 | 0.028 | 44464d1 |
| 2 | copista-2m-1.3.4 | 0.220041450777202 | hidude562 | kobimusic/copista-2m | apache-2.0 | 0.00194 | c37d89e |
| 3 | NSOMR-AR8-A | 0.2819850895738288 | Arpeggiate |  | Unknown | Unkown |  |
| 4 | singkumodel l3 | 0.3452059349154233 | hms-0331 |  | Unknown | 8.0 |  |
| 5 | clefscan-20261001 | 0.3533616310013415 | olaugh |  | Unknown | Unkown |  |
| 6 | clefscan-20260929 | 0.3585805317512635 | olaugh |  | Unknown | Unkown |  |
| 7 | singkumodel4 | 0.3672437209868034 | hms-0331 |  | Unknown | 8.0 |  |
| 8 | singkumodel4 | 0.3672437209868034 | hms-0331 |  | Unknown | 8.0 |  |
| 9 | singkumodel l5 | 0.3696634156285877 | hms-0331 |  | Unknown | Unkown |  |
| 10 | singkumodel3 | 0.3853347611034623 | hms-0331 |  | Unknown | 8.0 |  |
| 11 | singkumodel3 | 0.3853347611034623 | hms-0331 |  | Unknown | 8.0 |  |
| 12 | singkumodel1 | 0.4049095015870804 | hms-0331 |  | Unknown | 8.0 |  |
| 13 | singkumodel2 | 0.4120820714414649 | hms-0331 |  | Unknown | 8.0 |  |
| 14 | rokot-omr-2b | 0.4408832704990498 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | cc947b4 |
| 15 | Legato | 0.441945487187857 | guangyangmusic | guangyangmusic/legato | mit | 0.94 | 5f27e1b |
| 16 | rokot-omr-2b | 0.4446885249251581 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | cc947b4 |
| 17 | rokot-omr-2b | 0.4469346042049691 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | cc947b4 |
| 18 | clefscan-20260927b | 0.466070976058526 | olaugh |  | Unknown | Unkown |  |
| 19 | clefscan-20260927 | 0.4701482672776542 | olaugh |  | Unknown | Unkown |  |
| 20 | clefscan-20260923b | 0.4984791164702419 | olaugh |  | Unknown | Unkown |  |
| 21 | transcoda | 0.5007740675463249 | hms-0331 |  | Unknown | Unkown |  |
| 22 | clefscan-v456 | 0.5316841082945034 | olaugh |  | Unknown | Unkown |  |
| 23 | clefscan-20260923 | 0.537919182126647 | olaugh |  | Unknown | Unkown |  |
| 24 | clefscan-v449 | 0.5472305191952912 | olaugh |  | Unknown | Unkown |  |
| 25 | rokot-omr-2b | 0.5663509179178055 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | cc947b4 |
| 26 | clefscan-v450 | 0.5698166587465603 | olaugh |  | Unknown | Unkown |  |
| 27 | clefscan-v446 | 0.577378056869942 | olaugh |  | Unknown | Unkown |  |
| 28 | rokot-omr-2b | 0.5972644376899696 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | e78069d |
| 29 | clefscan-v443 | 0.6028934896482914 | olaugh |  | Unknown | Unkown |  |
| 30 | rokot-omr-2b | 0.605230243005922 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | cc947b4 |
| 31 | rokot-omr-2b | 0.624055423696196 | nticaric | rokotmidi/rokot-omr-2b | Unknown | 2.0 |  |
| 32 | rokot-omr-2b | 0.638570143639783 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | e78069d |
| 33 | rokot-omr-2b | 0.7610753732249059 | nticaric | rokotmidi/rokot-omr-2b | cc-by-nc-4.0 | 2.0 | 420ad31 |
| 34 | homr | 0.9049508385096534 | vanshc |  | Unknown | Unkown |  |
| 35 | singku_qwen3vl8b | 0.9055115172992632 | hms-0331 |  | Unknown | Unkown |  |
| 36 | Gemini-2.5-Pro | 0.9401202967119894 | guangyangmusic |  | Unknown | Unkown |  |
| 37 | GPT-5 | 0.9435889096674528 | guangyangmusic |  | Unknown | Unkown |  |
| 38 | singku_internvl8b_fewshot | 0.9561651543926284 | hms-0331 |  | Unknown | 8.0 |  |
| 39 | singku_internvl14b | 0.961699112403968 | hms-0331 |  | Unknown | Unkown |  |
| 40 | Pali | 0.96886165080193 | svn27 |  | Unknown | 0.4 |  |
| 41 | Sig | 0.9695236100383572 | svn27 |  | Unknown | 0.4 |  |
| 42 | singku_qwen3vl30b_fewshot | 0.9726327020538812 | hms-0331 |  | Unknown | 30.0 |  |
| 43 | singku_internvl8b | 0.9795668950743583 | hms-0331 |  | Unknown | Unkown |  |
| 44 | singku_qwen2.5vl7b | 0.980738203390672 | hms-0331 |  | Unknown | Unkown |  |
| 45 | tiny | 0.9843698842688152 | svn27 |  | Unknown | Unkown |  |

Notes read off the table (not claims about the models):
- Rows with `Unkown` params / empty Hub ID are self-reported or unlinked; only rows with a Hub ID have a recorded sha.
- The `Legato` row (0.4419, shipped legato weights, submitter guangyangmusic) and GPT-5 0.9436 / Gemini-2.5-Pro 0.9401 are from the dataset authors.
- `rokot-omr-2b` has 9 rows by one submitter (0.7611 to 0.4409), i.e. repeated tuning against the hidden score; its card quotes only the best.
- `copista-28m-1.3.4` (0.1643) and `copista-2m-1.3.4` (0.2200) were submitted by `hidude562`, not by KobiMusic.
- Several submitters (`hms-0331`, `olaugh` clefscan-*, `Arpeggiate`) show monotone improvement across many submissions: the board is a repeatedly-queried test set.
- The Legato 2 weights (guangyangmusic/legato-2) are not on the board.
