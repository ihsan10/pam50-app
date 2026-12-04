# Backlog

Size: S under 2 hours, M half a day, L a day. Every ticket is owned by you (the developer). Claude supports as tech lead, designer and QA, and drafts code on request.
Each row becomes a GitHub Issue. Acceptance criteria below are the issue's checklist.

## Sprint 1: foundation and first slice (2026-12-05 to 2026-12-11)

| ID | Title | Owner | Size | Depends |
|---|---|---|---|---|
| PAM-1 | Repository, branch protection, labels, project board | You | S | |
| PAM-2 | Local development environment | You | M | PAM-1 |
| PAM-3 | Continuous integration | You | S | PAM-1 |
| PAM-4 | Fix the model training pipeline | You, mentored | L | |
| PAM-5 | Export the fixed model as a bundle | You | M | PAM-4 |
| PAM-6 | Review and harden the spike API | You | M | PAM-2 |
| PAM-8 | Visual direction and design tokens | Claude proposes, you decide | M | |
| PAM-9 | App shell, routing, layout | You | M | PAM-8 |
| PAM-11 | Analysis: add data and pre-run check | You | L | PAM-9 |
| PAM-12 | Analysis: run, states, errors, cold start | You | M | PAM-11 |
| PAM-13 | Results: summary section | You | M | PAM-12 |

### PAM-1 Repository, branch protection, labels, project board
- [ ] Private GitHub repo created from the baseline.
- [ ] `main` requires a pull request and passing CI; direct pushes blocked.
- [ ] Labels: `type: feature`, `type: bug`, `type: docs`, `sprint-1`, `sprint-2`, `size: S/M/L`.
- [ ] Project board with the five columns; issues created from this backlog.

### PAM-2 Local development environment
- [ ] Backend runs on port 8000 and `pytest` passes locally.
- [ ] Frontend runs on port 5173, `npm test` and `npm run build` pass.
- [ ] README quick start is corrected for anything that did not work.

### PAM-3 Continuous integration
- [ ] CI runs backend tests and frontend typecheck, test and build on every pull request.
- [ ] A deliberately failing test turns the check red (proved once, then removed).

### PAM-4 Fix the model training pipeline
- [ ] Gene list is exactly the 50 PAM50 genes (see `docs/PRD.md`); training stops if any is missing.
- [ ] Replicates of one patient never appear in both train and test (group split).
- [ ] Hyper-parameters chosen by cross-validation; the winner is refit on all training data; test set used once.
- [ ] Baselines reported alongside: nearest centroid and logistic regression.
- [ ] Macro F1 and per-subtype recall reported with the test set size.
- [ ] Training script is runnable top to bottom with fixed seeds and pinned versions.

### PAM-5 Export the fixed model as a bundle
- [ ] `backend/scripts/export_bundle.py` produces `model.json`, `meta.json`, `reference.json` from the real data.
- [ ] `meta.json` has `is_dev: false`, the real version string, and the uncertainty threshold chosen on training data only.
- [ ] Backend tests pass against the real bundle; API predictions equal offline predictions on fixed samples.
- [ ] No raw patient data is committed.

### PAM-6 Review and harden the spike API
- [ ] Reviewer walks through `backend/app` with the developer and can explain validation and inference.
- [ ] Request size limit, rate limit, restricted CORS from environment, no logging of request bodies.
- [ ] Tests for each validation rule remain green and new limits are tested.

### PAM-8 Visual direction and design tokens
- [ ] Three contrasting looks for the results page are shown; the reviewer picks one.
- [ ] Colour, type, spacing and chart styles recorded as tokens in `frontend/src/styles`.
- [ ] Subtype colours are colour-blind safe and always paired with text labels.
- [ ] Contrast meets WCAG AA. Unused starter dependencies are removed.

### PAM-9 App shell, routing, layout
- [ ] Home, Analysis, Method routes with a shared header and the research-only notice.
- [ ] Layout works from tablet to wide desktop.
- [ ] A visible model version label that comes from `/api/model`.

### PAM-11 Analysis: add data and pre-run check
- [ ] Drop zone and file picker accept CSV and TSV up to 200 MB; others rejected with a clear message.
- [ ] Both layouts parse; other genes are dropped in the browser.
- [ ] Scale selector; any scale other than the model's blocks Run with an explanation.
- [ ] Check summary lists samples, genes found, ignored genes, and per-sample problems.
- [ ] "Try demo data" loads built-in samples.
- [ ] Template download works.

### PAM-12 Analysis: run, states, errors, cold start
- [ ] Run sends valid samples only; blocked samples are listed in the results.
- [ ] Loading state; a "starting the model" message if the first request is slow.
- [ ] Clear error if the server is unreachable, with a retry.
- [ ] New analysis resets state.

### PAM-13 Results: summary section
- [ ] Subtype name, confidence, five probabilities, committed or uncertain flag.
- [ ] Uncertain samples show the top two subtypes.
- [ ] One plain-language paragraph about the subtype and the research-only statement.

## Sprint 2: complete the product (2026-12-12 to 2026-12-18)

| ID | Title | Owner | Size | Depends |
|---|---|---|---|---|
| PAM-14 | Results: map section | You | M | PAM-13 |
| PAM-15 | Results: evidence section | You | M | PAM-13 |
| PAM-16 | Results: reliability section | You | M | PAM-13 |
| PAM-17 | Results: learn more and external links | You verify each link | S | PAM-13 |
| PAM-18 | Batch: overview, table, row detail | You | L | PAM-13 |
| PAM-19 | Downloads: CSV, JSON, PNG, PDF | You | L | PAM-15 |
| PAM-10 | Home page | You | M | PAM-8 |
| PAM-20 | Method page | You, with Claude | M | PAM-16 |
| PAM-21 | Accessibility pass | You | M | PAM-19 |
| PAM-22 | End-to-end test of the main journey | You | M | PAM-19 |
| PAM-23 | Deployment | You, guided | M | PAM-22 |
| PAM-24 | README, demo script, retro | You | S | PAM-23 |

### PAM-14 Results: map section
- [ ] Training samples shown by subtype with the user's sample circled.
- [ ] Hover shows the subtype; colour can switch between subtype and confidence.
- [ ] For batches, all samples appear, uncertain ones hollow.
- [ ] A text alternative describes where the sample sits.

### PAM-15 Results: evidence section
- [ ] Top genes ordered by influence, with direction versus the cohort median and a "show all 50" control.
- [ ] A subtype picker explains why other subtypes scored lower.
- [ ] The caption says this is model behaviour, not cause.

### PAM-16 Results: reliability section
- [ ] Per-subtype precision and recall, confusion matrix, calibration chart, uncertain-flag trade-off.
- [ ] Weak spots (for example Normal-like) are called out in words.
- [ ] A visible note when the model is a development model.

### PAM-17 Results: learn more and external links
- [ ] About five curated links, each opened and checked by the reviewer, each labelled with its type.
- [ ] Gene links open the gene's reference page in a new tab with `rel="noopener noreferrer"`.

### PAM-18 Batch: overview, table, row detail
- [ ] Counts for run, committed, uncertain, blocked; a composition bar.
- [ ] Table with filter, sort, search, paging; selecting a row shows that sample's report.
- [ ] 1,000 samples stay responsive.

### PAM-19 Downloads
- [ ] CSV with call, probabilities, confidence, flags and check status per sample.
- [ ] JSON with model version, scale, threshold and checks, and no gene values.
- [ ] PNG for each chart.
- [ ] PDF through a print-optimised report view; research-only notice on every page.

### PAM-10 Home page
- [ ] Annotated example output, upload requirements with template link, limits, Run analysis and Try demo data.
- [ ] No claim is made that is not backed by the Method page.

### PAM-20 Method page
- [ ] Data source and citation, model, split strategy, metrics, limitations, how labels were produced.
- [ ] Model version and training date.

### PAM-21 Accessibility pass
- [ ] Every action reachable by keyboard with a visible focus ring.
- [ ] Charts have text alternatives; colour is never the only cue.
- [ ] Screen-reader check of the main journey.

### PAM-22 End-to-end test
- [ ] Browser test: demo data, run, results sections visible, a download triggered.
- [ ] Browser test: file with a missing gene is blocked with the right message.
- [ ] Runs in CI.

### PAM-23 Deployment
- [ ] Frontend on a static host, backend on a free web service, CORS limited to the frontend origin.
- [ ] Smoke test of the live URL; cold-start message verified.

### PAM-24 README, demo script, retro
- [ ] README lets a stranger run and understand the project; screenshots included.
- [ ] A five-minute demo script and, if needed, slide outline.
- [ ] Final retro recorded.
