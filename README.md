# AFTERTRACE AI — Professional Forensic Intelligence Workbench

This release applies the requested graphite/slate forensic workbench interface to the repaired Creative Signature backend. The case assistant repair, faster correlation implementation, dataset handling, authentication, scoring, database models, routes, and APIs are unchanged. See **WORKBENCH_UI_VERIFICATION.md** for current browser, build, and regression results and **REPAIR_VERIFICATION.md** for the previous functional repair and performance comparison.

## Run on Windows
1. Extract this ZIP into a new folder.
2. Install Python 3.12 and Node.js 22+ if not already installed.
3. Double-click `SETUP_AFTERTRACE.bat`; enter your single administrator username and a password of at least 12 characters when prompted. Initial setup installs dependencies and initializes the schema.
4. Double-click `START_AFTERTRACE.bat`; open `http://127.0.0.1:5173`.

No external AI API or API key is required. Runtime is local (dependency installation may require connectivity). This is not a certified forensic identification system. Compatibility is not proof of identity.

## Case assistant
Open **Case-Specific Investigation Assistant** from the sidebar or **Case Assistant** from the dashboard. Search by source ID, name, title or case UUID, then select the investigation, missing person or unidentified remains. You can also use **Ask About This Case** on a case board. Try “Summarize this case”, “Show DNA status”, “Show candidate matches”, “Why is the best match ranked first?”, or “What evidence is missing?”. Each selected scope has its own conversation. A fresh source-only installation starts empty; import your files first. The independent general assistant continues to query across the whole database.

## Existing local data
The supplied source archive did not include the user's local operational database, encryption key, evidence or uploaded datasets. This ZIP intentionally contains none of those files. It never deletes your existing installation. Do not replace an existing database or its `.env` (signing/encryption key) with a fresh one. If upgrading a copy of a populated installation, stop both servers, retain the existing database (including a consistent SQLite backup), storage and `.env`, and apply the release source to that separate copy; no schema changes are necessary. Keep a backup. The original installation remains independent.

Run tests with `python -m pytest` from the project root after setup. Real-dataset evaluation is opt-in using the existing external manifest workflow. Test-only fixtures are never installed as live records. Historical reports in this folder refer to older releases.
