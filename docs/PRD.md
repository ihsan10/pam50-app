# Product requirements: PAM50 subtype explorer

Status: draft v1, approved structure 2026-12-05. Product manager and author: Claude. Developer: you.

## 1. Problem
A trained breast cancer subtype model exists only inside a notebook. Nobody else can try it, inspect its reasoning, or judge how far to trust it.

## 2. Goal
A public web app where a visitor uploads gene expression data, gets a predicted PAM50 subtype with an honest confidence and reasoning, and downloads the results.

### Goals
- A visitor reaches a first result in under 3 minutes, including via demo data.
- Every result states its limits and the model's measured reliability.
- Invalid input is stopped with a specific reason, never guessed at.

### Non-goals
Cancer detection, diagnosis, treatment advice, user accounts, storing uploads, training models inside the app, clinical or regulatory use.

## 3. Users
| User | Needs |
|---|---|
| Student or researcher | Try the model, understand why it answered, cite it |
| Reviewer (instructor, recruiter) | See quickly that the method is sound and the product is finished |
| Analyst | Run a batch and export results |

## 4. Information architecture
Three pages.

| Page | Purpose |
|---|---|
| Home | Explain the tool using an annotated example result, upload requirements, limits, two calls to action (Run analysis, Try demo data) |
| Analysis | One page, several states: add data, check, running, results, blocked, error |
| Method | Model card: data source, model, metrics, limitations, citations |

Results sections, in order: Summary, Map, Evidence, Reliability, Learn more. A batch adds an Overview table above them; selecting a row shows that sample's sections.

## 5. Functional requirements (MoSCoW)
| ID | The system shall | Priority |
|---|---|---|
| FR1 | Accept a CSV (samples as rows or genes as rows) or built-in demo data | Must |
| FR2 | Check the file in the browser and report samples, genes found, and problems before running | Must |
| FR3 | Block any sample with missing genes, non-numeric values, out-of-range values or an unsupported scale, and say why | Must |
| FR4 | Show the predicted subtype, five probabilities, and an "uncertain" flag below a confidence threshold | Must |
| FR5 | Show which genes drove the prediction, with direction relative to the cohort | Must |
| FR6 | Show where the sample sits among known tumours on a map | Must |
| FR7 | Show model reliability (per-subtype accuracy, confidence calibration, weak spots) | Must |
| FR8 | Provide a curated set of external links next to the content they explain | Should |
| FR9 | Download results as CSV, JSON (reproducibility), PNG (charts) and PDF (report) | Should |
| FR10 | Analyse up to 1,000 samples in one run with an overview table | Should |
| FR11 | Home and Method pages | Must |
| FR12 | Provide a downloadable CSV template | Should |

## 6. Non-functional requirements
| Quality | Target |
|---|---|
| Performance | One sample predicts in under 2 s with a warm server; 500 samples in under 10 s |
| Cold start | The UI explains a slow server start; demo results work without the server |
| Privacy | Only the 50 model genes are sent; uploads are never stored or logged |
| Accessibility | Keyboard operable, WCAG AA contrast, colour is never the only cue |
| Reproducibility | Pinned versions, versioned model bundle, model version in every export |
| Compatibility | Current Chrome, Edge, Firefox; desktop first, usable at tablet width |
| Cost | Runs on free tiers (backend 512 MB RAM) |

## 7. Safety and honesty rules
- "Research use only" is visible on every page and in every export.
- Scores measure agreement with the PAM50 labelling algorithm, not clinical truth. Say so on Reliability and Method.
- The what-if or causal language is never used for gene contributions ("model behaviour, not cause").

## 8. Constraints
Two weeks (to 2026-12-18), one developer (AI-assisted) with a tech lead, free hosting, the model comes from the developer's notebook after fixes (PAM-4).

## 9. Risks
| Risk | Response |
|---|---|
| Real scores drop after fixing leakage | Report honestly; explain on Method |
| User uploads data on the wrong scale | Required scale declaration; range checks; hard block |
| Model fix slips | App is built against a labelled development model; swap is one export (PAM-5) |
| Free backend sleeps | Cold-start message; bundled demo results |
| Scope creep | Release scope is the Must and Should lists above; everything else goes to the backlog |

## 10. Open questions
1. Final visual direction (PAM-8).
2. Which external links to include (PAM-17, each verified).
3. Whether a presentation is required (decide by 2026-12-14).
