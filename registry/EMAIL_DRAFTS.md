# Four email drafts for Ruggero to send himself (written 2026-10-21; nobody sends these as him)
Why they matter, with the date each is useful by. Recipient addresses are not filled in: I did not guess them. Each "Find" line says where the contact is listed. Edit freely; the numbers are ours (checked against registry/ACCESS_REQUESTS.md and STATE.md).

## 1. IMSLP: research copy of the scans (useful by 2026-11-05)
Find: imslp.org, page IMSLP:Mirroring; the admin named there is User:Feldmahler (contact through that wiki user page).
Why: IMSLP is the largest scan source, about 15.96M pages, and the only large source of printed scores paired with OpenScore transcriptions (750 Lieder and Quartets scans). Today we use none of it: robots.txt disallows the id-to-page lookup and the mirror scheme asks for a 24/7 public mirror server.
Subject: Research use of IMSLP scans for optical music recognition (University of Graz)
Hello,
I am Ruggero Lazzaroni, at the IDea_Lab, University of Graz. We are building a non-commercial research model that reads scanned sheet music and writes it as notation, and we test it on pages from OpenScore's Lieder and Quartets corpora, whose source scans are on IMSLP.
We have not crawled IMSLP; its robots.txt does not allow it. The mirror scheme on IMSLP:Mirroring asks for a public 24/7 mirror, which is not what we need. We would like to ask whether a one-time research copy is possible, for example the scans for the roughly 750 OpenScore pieces, or a list of file names and page counts that we then fetch at a rate you set.
What we offer: we use the scans for training and evaluation only, we do not redistribute them, we follow any licence and rate you name, we keep the list of which works are held out as test pages, and we will share the results with you. We can send the exact list of works.
Thank you for considering it,
Ruggero Lazzaroni

## 2. Mozarteum evaluation set (useful by 2026-11-05)
Find: the SMT++ paper authors (Antonio Rios-Vila, Jorge Calvo-Zaragoza and colleagues, University of Alicante); the dataset page is antoniorv6/smtpp_mozarteum on Hugging Face (our access form there was filed 2026-10-10 and is still pending after 11 days, 2026-10-21). The scans come from the Digital Mozart Edition, Mozarteum Foundation Salzburg.
Why: 101 handwritten/printed Mozarteum pages with transcriptions are one of the eval sets the plan names (docs/PLAN_v2.md Part C) and the set SMT++ was tested on; without it we cannot compare to SMT++ on its own pages.
Subject: Access to smtpp_mozarteum for a comparison with SMT++ (University of Graz)
Hello,
I am Ruggero Lazzaroni, University of Graz (IDea_Lab). We are evaluating our optical music recognition model against SMT++ and would like to test on the Mozarteum set. We filed the access form on Hugging Face for antoniorv6/smtpp_mozarteum on 2026-10-10; it is still pending.
We use it for evaluation only, never for training, we do not redistribute it, and we will report results on it with credit to your paper and the Mozarteum scans. If a different condition applies (for example permission from the Mozarteum Foundation), please tell us whom to ask.
Thank you,
Ruggero Lazzaroni

## 3. Detmold / Edirom measure annotations (useful by 2026-11-05)
Find: the Edirom / Freischuetz Digital / Weber-Gesamtausgabe team at Detmold and Paderborn (weber-gesamtausgabe.de; BeethovensWerkstatt/data on GitHub is open and already our confirmed route, so this asks only for what is not public).
Why: their MEI files carry measure-level zones linked to facsimile scans, i.e. exact paired data with page positions, small but high quality. The open Beethovens Werkstatt data is what we can use now; the Freischuetz Digital measure-annotation corpus is request-only and its repository path is unconfirmed (git ls-remote on a guessed path failed).
Subject: Request for the Freischuetz Digital measure annotations (University of Graz, research use)
Hello,
I am Ruggero Lazzaroni, University of Graz (IDea_Lab). We train an optical music recognition model, and measure-level alignment of MEI to scans like yours is rare and valuable. We already use the open BeethovensWerkstatt/data repository under its licence.
Could you tell us whether the Freischuetz Digital / MeasureDetector annotations can be shared for non-commercial research, under what licence, and where they live? We would credit the project, not redistribute the data, and hold part of it out as test pages that no model of ours trains on.
Thank you,
Ruggero Lazzaroni

## 4. Craig Sapp: licence for the humdrum scores and editions (useful by 2026-11-01)
Find: Craig Stuart Sapp's repositories (GitHub: craigsapp, and the kern.humdrum.org / CCARH pages); contact through his GitHub profile.
Why: his kern editions (Chopin, Beethoven, Mozart, Joplin and others, plus scan-linked editions) are a large source of exact transcriptions, and a clear licence is what lets them enter a training pool. Without a stated licence we keep them out of training pools (our rule: no licence, no training).
Subject: Licence question for your humdrum score repositories (University of Graz)
Hello,
I am Ruggero Lazzaroni, University of Graz (IDea_Lab). We train an optical music recognition model for non-commercial research and would like to use your kern editions as exact transcriptions. Several repositories carry no licence file. Which licence applies to them (or which repositories are free to use for training and evaluation), and how would you like to be credited?
We would not redistribute the files, and we list the works we hold out for testing.
Thank you,
Ruggero Lazzaroni
