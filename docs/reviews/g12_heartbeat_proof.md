# G12 heartbeat proof

Run 2026-11-20T20:48:13Z by ops/g12_proof.py. Three real worker processes (own temp OMR_DATA), read with `ops/heartbeat.py`.
Case 1 beating worker (item count rises); case 2 stuck worker (alive, beats every 0.2 s, item count stops at 5); case 3 worker stopped with SIGSTOP after 3 s.
Report 8 s after the stop, window 6 s, flat after 6 s:

```
as of 2026-11-20T20:48:13Z over 0 min: beating/w running, +29 items (total 55), last progress 0 s ago
as of 2026-11-20T20:48:13Z over 0 min: stopped/w FLAT, +0 items (total 15), last progress 8 s ago
as of 2026-11-20T20:48:13Z over 0 min: stuck/w FLAT, +0 items (total 5), last progress 10 s ago
```

Escalation (`--escalate --flat-hours 0.001`, i.e. flat for 3.6 s or more) prints:

```
as of 2026-11-20T20:48:13Z over 0 min: stopped/w FLAT, +0 items (total 15), last progress 8 s ago
as of 2026-11-20T20:48:13Z over 0 min: stuck/w FLAT, +0 items (total 5), last progress 10 s ago
```

Escalation lists only the two flat workers: yes.

G12 FLAT-DETECTED: yes
G12 FALSE-FLAT: no
