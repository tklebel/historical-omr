Ruggero, steps for the OMR smoke test on DHinfra. Only the Test project DH-2026-0048 is used (no Standard project). Do them yourself; nobody else signs in.
1. Open https://www.dhinfra.at/login and sign in with eduID (password, then the code on your phone).
2. Wait until DH-2026-0048 is approved. Before that, do nothing else: the SSH request is only worth it after approval.
3. After approval: in the console write down the project name (slug) and the queue names (partitions). On the dashboard click "Request access" for SSH and paste your public key (the file ending in .pub, never the private one).
4. At your first SSH login, approve the prompt on your phone.
Then the laptop session runs one job (about 1 hour on one L40S card, 1.4 of the 2 Compute-Tokens). The Test project ends 7 days after approval.
