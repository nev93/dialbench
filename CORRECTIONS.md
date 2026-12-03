# Corrections

Stamped files are not edited, because editing them would break their OpenTimestamps proofs. Corrections are recorded here instead.

1. **Date in `PREREG-AMENDMENT-1.md` (noted 3 Dec 2026, 23:00 CET).** The heading says "4 Dec 2026". The amendment was written and committed on **3 Dec 2026 at 19:48 CET** (commit `4bca470`), after 30 items of the first model had been run and before any result was analysed. The "4 Dec" is a typing error in the date. The content and its timing relative to the runs are as the commit shows.
2. **OpenTimestamps status (3 Dec 2026, 23:00 CET).** The proofs for `COMMITMENT.txt`, `PREREG.md` and `PREREG-AMENDMENT-1.md` were submitted to public OpenTimestamps calendars and were still pending Bitcoin confirmation at this time. Until they are upgraded in a later commit, the accurate description is "submitted to OpenTimestamps (Bitcoin confirmation pending)", not "anchored in Bitcoin". The commit history is the record of order in the meantime.
