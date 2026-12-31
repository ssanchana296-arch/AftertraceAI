# Workbench UI revision — verification status

Baseline: Investigator’s Archive ZIP, extracted independently. All 133 original non-frontend files compared byte-for-byte and unchanged. No populated operational database was included in baseline.

Frontend: global dark workbench design, dashboard candidate graph using existing read-only correlation endpoint (first 100 results, one candidate at a time), drag/pan/zoom/reset, candidate inspector with existing agreement table, existing record navigation, login abstract network, assistant and table restyling. No fabricated records. Existing dashboard inventory and operations retained.

TypeScript full check passed using dependencies recovered from earlier archive. Production Vite build blocked: missing @rollup/rollup-linux-x64-gnu; original dependencies Windows-only; npm registry DNS EAI_AGAIN. Browser and offline end-to-end verification not performed. No screenshots or recordings claimed. Full page-specific reconstruction, chart animations and populated-data regression remain unverified/incomplete. This is a development revision, not a fully accepted release.
