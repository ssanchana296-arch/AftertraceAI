# Windows acceptance runbook
Run SETUP_AFTERTRACE.bat, then START_AFTERTRACE.bat in a fresh folder. Use only authorized user-provided datasets, never production records in a test environment. Set AFTERTRACE_TEST_DATA to a directory containing manifest.json and five original files. Manifest keys: datasets (each canonical dataset type maps to file, expected_count, optional mapping), expected_current_pairs, chat_expectations (array of objects with questions array, status, answer, optional scope_id and session_group). Expected answers must be independently established, not copied from application output. The populated test currently supports admin global queries; private authorization scenarios require separate authorized account setup. Run python -m pytest -q tests. Skipped tests are not passes.

## 16 checks
1. Fresh startup: verify all forensic tables empty.
2. Import all five files: compare counts and mappings with source.
3. Check case/DNA foreign keys against source IDs.
4. Verify separate DNA pools.
5. Register authorized case DNA; inspect registry and custody.
6. Edit a case and verify updated current rankings.
7. Check missing DNA produces missing-data agreement, not exclusion.
8. Verify known timeline contradiction is flagged.
9. Replace dataset; unrelated manual records remain.
10. Delete and restore records; inspect dependent visibility.
11. Ask global chatbot independently labeled questions.
12. Verify private access with two authorized users and unrelated cases.
13. Run 10,000 distinct labeled questions; include follow-ups and absent records.
14. Compare evaluation metrics to independent calculations.
15. Check audit trigger protection and role restrictions.
16. Run npm run build and exercise UI uploads, exports, relationships, custody and errors in browser.
