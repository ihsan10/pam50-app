# PAM50 subtype classifier: requirements and design

Software Requirements Specification (SRS) with UML diagrams for version 1.0 and the stretch features.

## 1. Introduction

### 1.1 Purpose
This document states what the app must do and how it is built. It is written for the developer, reviewers and course assessors.

### 1.2 Scope
`pam50-app` is a web app that predicts the PAM50 breast cancer subtype (Basal, Her2, LumA, LumB, Normal) from the expression of 50 genes in a tumour sample. It is a course and portfolio project.

**It is for research use only.** It measures agreement with the PAM50 algorithm. It is not a diagnosis and must not guide treatment.

### 1.3 Terms
| Term | Meaning |
|---|---|
| PAM50 | A 50-gene method (Parker et al., 2009) that sorts breast tumours into five subtypes |
| FPKM | A measure of gene expression from RNA sequencing |
| Input scale | log2(FPKM+0.1). The lowest possible value is about -3.3219 |
| Uncertain | The top probability is below the model's cut-off (0.70), so no subtype is named |
| PCA | A way to squeeze many values into a few directions. The map uses two |

## 2. Overall description

### 2.1 Users
| User | Need |
|---|---|
| Researcher or student | Check one sample or a small batch and understand the result |
| Reviewer or assessor | Try the app with demo data and read how it works |
| Developer | Retrain the model, rebuild the map data, deploy |

### 2.2 Environment
A modern browser; a Python 3.12 backend (FastAPI, numpy); a React and TypeScript frontend built with Vite (Node.js 22).

### 2.3 Constraints and assumptions
- Hosting uses free plans. The backend sleeps when idle, and the first request can be slow.
- The free backend host does not accept WebSocket server libraries, so the app uses plain HTTP only.
- Training data is not in the repository.
- The user supplies values on the correct scale. The app cannot detect every wrong scale.

## 3. Functional requirements
| ID | The app shall... |
|---|---|
| FR-1 | offer Home, Analysis and Method pages with their own addresses |
| FR-2 | accept a `.csv`, `.tsv` or `.txt` file of at most 5 MB, wide (genes as columns) or long (`gene,value`) |
| FR-3 | check the file in the browser and report missing genes, non-numbers, duplicate genes and wrong shapes |
| FR-4 | offer Basal, LumA and Her2 demo samples, also through `?demo=` in the address |
| FR-5 | reject, on the server, missing genes, non-finite values and values below the floor, in that order |
| FR-6 | return a probability for each of the five subtypes |
| FR-7 | show High (0.90 or more), Moderate or Uncertain confidence, and name no subtype when Uncertain |
| FR-8 | show the 10 genes that moved the top subtype's score most (not shown when Uncertain) |
| FR-9 | explain reliability, including how often the model agrees on that subtype |
| FR-10 | give further reading for the subtype |
| FR-11 | let the user save a result as JSON or CSV, or print it |
| FR-12 | analyse up to 200 samples at once, check each on its own, show an overview and export it |
| FR-13 | show where the sample sits among reference patients on a 2D map |
| FR-14 | show model version, scale, metrics and limits |
| FR-15 | show plain error messages, offer a retry where it helps, and say when the server may be waking |

## 4. Non-functional requirements
| ID | Requirement |
|---|---|
| NFR-1 Privacy | The backend stores no sample data. Downloads are made in the browser |
| NFR-2 Accessibility | Keyboard use, skip link, focus moves to new results, colour is never the only cue, text contrast at least 4.5:1 |
| NFR-3 Security | Only origins listed in `PAM50_ORIGINS` may call the API from a browser. Raw server errors (5xx) are not shown |
| NFR-4 Honesty | A research-use notice is on every page. No "% sure" wording |
| NFR-5 Size | `reference.json` stays under 300 KB |
| NFR-6 Quality | Backend tests, frontend lint, tests and build pass in CI before merge |
| NFR-7 Portability | The model is plain JSON and needs only numpy to run |

## 5. External interfaces
| Method and path | Request | Response |
|---|---|---|
| GET `/api/health` | | `{"status":"ok"}` |
| GET `/api/model` | | version, classes, genes, scale, cut-off, metrics |
| POST `/api/predict` | `{values}` | subtype, probabilities, uncertain |
| POST `/api/explain` | `{values}` | subtype, list of gene contributions |
| POST `/api/project` | `{values}` | sample position, reference points (404 if there is no map data) |
| POST `/api/batch` | `{samples:[{name, values}]}` | one result or error per sample, same order |

Invalid input returns HTTP 422 with a plain message. `values` maps gene name to number.

## 6. Data and model
- **Model:** logistic regression 2.0.0 trained on GSE96058 (SCAN-B), 2618 development and 655 test patients, split by patient.
- **Results:** macro F1 0.910, balanced accuracy 0.926. The test set had been seen once before this model was chosen, so these are not a fresh estimate.
- **Prediction:** `z = (x - mean) / scale`, `p = softmax(coef @ z + intercept)`.
- **Files:** `model.json` (weights), `meta.json` (description), `applicability.json` (exported by training, not used by the app), `reference.json` (map).

## 7. UML diagrams

### 7.1 Use cases
(Mermaid has no use case diagram type, so this is drawn as a flowchart.)
```mermaid
flowchart LR
  U([User])
  D([Developer])
  subgraph App[PAM50 app]
    A((Analyse one sample))
    B((Analyse a batch))
    C((Try a demo))
    E((View evidence and map))
    F((Download or print))
    G((Read the method))
  end
  T((Train and export the model))
  M((Make map data))
  U --- A & B & C & E & F & G
  C -. include .-> A
  E -. extend .-> A
  D --- T & M
```

### 7.2 Components
```mermaid
flowchart LR
  subgraph Browser
    Pages[Pages: Home, Analysis, Method]
    Parser[csv.ts and batch.ts]
    Client[api.ts]
    Pages --> Parser
    Pages --> Client
  end
  subgraph Backend
    API[main.py]
    Model[model.py]
    Proj[projection.py]
    API --> Model
    API --> Proj
  end
  Bundle[(model_bundle JSON)]
  Client -- HTTPS JSON --> API
  Model --> Bundle
  Proj --> Bundle
```

### 7.3 Deployment
```mermaid
flowchart LR
  Dev[Developer PC] -- push --> GH[GitHub]
  GH -- Actions builds image --> GHCR[GHCR: pam50-api]
  GHCR -- Deploy button --> SD[SnapDeploy container: backend]
  Dev -- upload dist --> NL[Netlify: frontend]
  User[User browser] --> NL
  User -- API calls --> SD
```

### 7.4 Classes (data exchanged)
```mermaid
classDiagram
  class ModelInfo {
    +string version
    +string[] classes
    +string[] genes
    +number uncertain_below
    +Metrics metrics
  }
  class PredictResponse {
    +string subtype
    +map probabilities
    +boolean uncertain
  }
  class ExplainResponse {
    +string subtype
    +GeneContribution[] genes
  }
  class GeneContribution {
    +string gene
    +number contribution
    +number value
    +number training_mean
  }
  class ProjectResponse {
    +Point sample
    +string[] classes
    +number[][] points
    +number[] explained
  }
  class BatchEntry {
    +string name
    +map values
    +string problem
    +PredictResponse result
  }
  ExplainResponse "1" *-- "10" GeneContribution
  BatchEntry "1" o-- "0..1" PredictResponse
```

### 7.5 Sequence: one sample
```mermaid
sequenceDiagram
  actor U as User
  participant W as Web page
  participant A as API
  participant M as Model
  U->>W: choose file, Run analysis
  W->>W: parse and check
  W->>A: POST /api/predict
  A->>A: validate values
  A->>M: predict
  M-->>A: probabilities
  A-->>W: result
  opt result is not Uncertain
    W->>A: POST /api/explain
    A-->>W: top genes
  end
  W->>A: POST /api/project
  A-->>W: map position
  W-->>U: summary, evidence, map, reliability
```

### 7.6 Sequence: batch
```mermaid
sequenceDiagram
  actor U as User
  participant W as Web page
  participant A as API
  U->>W: file with several samples
  W->>W: check each row, block bad ones
  W->>A: POST /api/batch
  A-->>W: result or error for each sample
  W-->>U: overview table
  U->>W: select a sample
  W->>A: POST /api/explain (if not Uncertain)
  W->>A: POST /api/project
  W-->>U: full result for that sample
```

### 7.7 Activity: checking input
```mermaid
flowchart TD
  S([File chosen]) --> Z{5 MB or less?}
  Z -- no --> X[Show error]
  Z -- yes --> P{Readable, all 50 genes, numbers?}
  P -- no --> X
  P -- yes --> V{Server: finite and at or above floor?}
  V -- no --> X
  V -- yes --> R[Predict]
  R --> C{Top probability 0.70 or more?}
  C -- no --> N[Uncertain: no subtype]
  C -- yes --> Y[Subtype with High or Moderate]
```

### 7.8 States: single analysis
```mermaid
stateDiagram-v2
  [*] --> Empty
  Empty --> Ready: valid file
  Empty --> Invalid: bad file
  Invalid --> Ready: valid file
  Ready --> Running: Run analysis
  Running --> Result: success
  Running --> Failed: error
  Failed --> Running: Try again
  Result --> Ready: new file
```

## 8. Verification
| Requirements | Checked by |
|---|---|
| FR-2, FR-3, FR-12 | `csv.test.ts`, `batch.test.ts`, `BatchTable.test.tsx` |
| FR-4 | `demo.test.ts`, `demoParam.test.ts` |
| FR-5, FR-6 | `backend/test_main.py` |
| FR-7, FR-9 | `ResultCard.test.tsx`, `Reliability.test.tsx` |
| FR-8, FR-10, FR-11, FR-14 | `Evidence`, `LearnMoreSection`, `Downloads` and `ModelCard` tests |
| FR-13, NFR-5 | `backend/test_projection.py`, `mapData.test.ts`, `SampleMap.test.tsx` |
| NFR-2 | `docs/design-contrast.md` and a manual keyboard check |

## 9. Limitations
- One cohort and one laboratory pipeline; no external validation.
- Labels are outputs of an algorithm, not clinical truth.
- Normal is the weakest call. Mid-range probabilities are over-confident.
- The map is only an overview. Groups overlap: the Her2 demo sits on the edge of the Her2 group.

## 10. Related documents
[README](../README.md) (run locally), [deploy.md](deploy.md), [model-notes.md](model-notes.md), [design-contrast.md](design-contrast.md).
