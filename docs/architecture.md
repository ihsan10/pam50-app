# Architecture

## Overview
A static React app talks to one stateless FastAPI service. The service loads a versioned model bundle at start-up. There is no database; nothing a user uploads is stored.

```
Browser (React + Vite)
  - parses the CSV, keeps only the 50 model genes
  - calls the API, draws charts, builds the downloads
        |  JSON over HTTPS
        v
FastAPI service (stateless)
  routes -> validation -> inference -> model store
                                          |
                          artifacts/ model.json, meta.json, reference.json
```

## Data flow for one analysis
1. User picks a file and declares its scale.
2. Browser parses it, drops other genes, shows the pre-run check (FR2).
3. User presses Run. Browser sends the samples to `POST /api/predict`.
4. Server validates each sample (FR3), predicts the valid ones, returns calls plus per-sample validation.
5. For the sample on screen, browser calls `/api/explain` and `/api/project`.
6. Static reference data (`/api/reference`) feeds the Map background and Reliability charts.

## API
| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness and model version |
| `GET /api/model` | Genes, classes, scale, threshold, training summary |
| `GET /api/reference` | Map background, gene summaries, performance metrics |
| `GET /api/demos` | Built-in demo samples |
| `POST /api/validate` | Per-sample quality report |
| `POST /api/predict` | Calls and probabilities for up to 1,000 samples |
| `POST /api/explain` | Gene contributions for one sample and one target subtype |
| `POST /api/project` | Map coordinates for samples |

## Model bundle
`model.json` (XGBoost booster), `meta.json` (genes, classes, scale, threshold, version, dev flag), `reference.json` (derived summaries). Written by `backend/scripts/bundle.py`. The version string is shown in the UI and in every export.

## Repository layout
```
backend/   FastAPI app, tests, bundle export scripts, artifacts
frontend/  React app (src/pages, src/components, src/lib, src/api.ts)
docs/      PRD, architecture, ADRs, backlog
.github/   CI, issue and PR templates
```

## Decisions
See `docs/adr/`.

| ADR | Decision |
|---|---|
| 0001 | React, Vite and TypeScript for the frontend |
| 0002 | One stateless FastAPI service, no database |
| 0003 | Server-side inference with a versioned model bundle |
| 0004 | Exports are generated in the browser |
| 0005 | Required scale declaration and blocking validation |
