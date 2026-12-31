# AFTERTRACE AI — Creative Signature repair edition
## Scope and protection
Built from the user's **AFTERTRACE_AI_Creative_Signature_Edition.zip**, SHA-256 `47cb5d16683691e2b3ccb1f8f7a74c208e5415972270b06724d18a91a0ce25f2`. Original archive was not altered. No database migration, new authentication model, scoring formula, weights, DNA comparison rule, data-cleaning rule, shortlist limit or CSS redesign. Both CSS files, layout, navigation, login, dashboard and correlation page are byte-for-byte identical. 56 protected source/assets/config files were compared and matched. Previous verification logs in this archive are historical; this report describes the current repair.

## Changes
- The case assistant can select an investigation, an uploaded missing person or an uploaded unidentified-remains record, including records not linked to an investigation. Its existing styled selector now queries a lightweight, paginated, searchable backend endpoint. Case boards expose the existing Ask About This Case button for all three record types.
- Scope is resolved before queries; standalone records do not require creating a workflow investigation. Private sessions, history, result paging, and follow-up questions are isolated by exact selected ID and session owner. Changed links invalidate new-format conversations; encrypted history that cannot be decoded reports a clear warning instead of crashing.
- Deterministic case queries now cover case summaries, missing fields/evidence, DNA status, age/height/location/dates/marks, candidate listing, best candidate, explicit candidate/source-ID explanations, filters, ranking follow-ups, and no-data replies. Existing general chatbot, inference modules, and authentication retained. Case board dossier export now also logs the selected standalone record correctly.
- Core correlation performance: parent-first batch inserts for candidates, agreement rows, DNA matches and review decisions in one transaction; cache serialized inputs for identical input hashes; retrieve latest reviewed candidates in SQL rather than loading historical ORM objects; avoid full result loading when no benchmark dataset exists; cache the existing local shortlist and use equivalent bounded selection. Exact timestamp ties in historical candidate selection are deterministically resolved by candidate ID (the old selection had unspecified ties). Review decisions, evidence coverage, scoring and ground-truth semantics retained.
- Correlation still compares every eligible pair for small datasets and uses the existing DNA/location shortlist for larger datasets. It is not a hard 10,000-total-pair cap. Existing mutation policy still invalidates correlations until a run; no change to ingestion trigger behavior.
- Empty-database chatbot response now explicitly says “No matching record found in uploaded datasets”. The outdated release test was aligned with existing single-admin architecture (not a change to RBAC implementation). Lockfile added for reproducible frontend installs.

## Regression results
| Module | Baseline | Updated |
|---|---|---|
| Existing automated suite | 8 passed, 2 failed, 2 skipped (old empty-answer text and four-role expectation) | 11 passed, 2 skipped in full run, including existing 10,000 empty-database query variations |
| Case assistant | Unlinked person/remains denied; selector only investigations; generic summary/identifier queries unreliable | Live populated API test passed: three scope types, explicit candidate explanations, follow-up, separate histories, pagination/search, unknown-case denial, cross-case session/result denial, standalone JSON export |
| Correlation | Baseline 4,225 pairs benchmark | Identical normalized score/state/flag/input-hash, per-person ranking, 63,375 agreement rows, DNA results, and review decisions on 4,225-pair benchmark. Additional scoped review preservation, changed-input flag and evaluation test passed. Large shortlist order test passed. |
| Ingestion, cleaning, relationships, DB | Source unchanged | Isolated five-dataset upload, FK linkage, persistence, dataset delete/restore, manual record preservation, inline DNA, custody, dashboard counts, evaluation, audit and SQLite integrity test passed |
| Global chatbot | Existing deterministic path | Existing tests passed; explicit empty-data answer restored; 10,000 variation test is empty-DB coverage, not a populated 10,000-query accuracy certification |
| Frontend | Current Creative Signature UI | TypeScript check and Vite production build passed. Core UI CSS/layout unchanged; only selector, suggestions and failed-send handling changed. |
| Audit, authentication | Single-admin architecture | Existing authorization/security/audit tests pass; no schema or migration changes |
| Real user datasets | Not included in source ZIP | Two external-manifest tests skipped (no real data manifest supplied); actual user's live correlation scores and DB cannot be verified here |
| Browser GUI / Windows | No live Windows test | Server startup succeeded in browser smoke setup, but local Chromium launch failed because its executable is missing. Browser clicks and Windows batch execution not verified. |

### Correlation measurements
A disposable SQLite database, 65 missing + 65 remains records, 12 DNA profiles in each pool and a confirmed review, using explicit test-only fixtures (no operational records). Wall-clock includes run and commit:

| Operation | Before | After | Observed ratio |
|---|---:|---:|---:|
| First run | 58.41 s | 17.58 s | 3.32× |
| Run again (retained review) | 34.19 s | 15.89 s | 2.15× |

All five comparison hashes match exactly. Timings are single runs on a shared execution environment with varying load, not a production or hardware-independent speed guarantee.

- pair_sha256: `3dae1db504bd33a76deb65e101def93a93f310bb5cb93333baf42dd0d2d47621`
- rank_sha256: `918429266cd8c1ef392e9baa7022e8cd13b408358e384dfc5ed4d5a96fd157b2`
- agreements_sha256: `a1d0c82c3212f241cc5fff7114c806f9b247c2c388349e6ba4f7201980dd2420`
- dna_sha256: `1bb851d6ebd27d10ee6e77b5037dbec95ff28206176322f15c1972a588dc2c0d`
- decisions_sha256: `8493c568d3a3c4f12568d899d0aa857fef79bf25c4bd03aff6b6f18fb80b7126`

Final targeted checks: 12 passed, 2 skipped, 1 deselected (10k already executed), followed by 1 passed five-pool persistence test. No known newly introduced test failures. All test records are explicitly labeled and created only in temporary test databases; none are packaged or seeded. No external AI calls or API keys were added. Setup downloads Python/npm dependencies once; the application operates locally thereafter.

### Independent extraction and offline checks
The ZIP was extracted into a separate directory and the four new integration/shortlist/persistence tests passed there (4 passed in 17.37 s). Repeated the same four tests in the extracted directory with a socket guard rejecting all external IPv4/IPv6 connections (4 passed in 13.24 s). This verifies the tested server-side code paths operate without external connections; browser network behavior is not certified. The final archive was repacked only to include these results and verified against the tested source files. No databases, environment secrets, node_modules, build cache, storage uploads or seeded operational records are included.
