# pam50-app

![CI](https://github.com/ihsan10/pam50-app/actions/workflows/ci.yml/badge.svg)

A web app that predicts the PAM50 breast cancer subtype (Basal, Her2, LumA, LumB, Normal) from the expression of 50 genes in one tumour sample.

**Research use only.** The model measures agreement with the PAM50 algorithm, not clinical truth. It must not be used for diagnosis or treatment decisions.

![Result for a demo sample](docs/screenshot.png)

## What it does
1. You upload a CSV with the 50 gene values of one sample (or click a demo).
2. The file is checked in your browser: missing genes, non-numeric values and more than one sample are reported before anything is sent.
3. The backend standardises the values, applies a logistic regression model, and returns a probability for each subtype.
4. The page shows the subtype, a confidence band (High / Moderate / Uncertain) and a bar for each subtype. If the model is not confident enough, it says so and names no subtype.

## Requirements
- Python 3.12
- Node.js 22
- Git

## Run it locally
Open two terminals in the project folder.

**Terminal 1: backend**
```
python -m venv .venv
```
Activate it: on Windows `.venv\Scripts\activate`, on Mac/Linux `source .venv/bin/activate`. Then:
```
pip install -r backend/requirements.txt
cd backend
uvicorn main:app --reload
```
Check it: http://127.0.0.1:8000/api/health should show `{"status":"ok"}`. Interactive API docs are at http://127.0.0.1:8000/docs.

**Terminal 2: frontend**
```
cd frontend
npm install
npm run dev
```
Open the address it prints (usually http://localhost:5173). The footer should show the model version. Click **Try demo: LumA** to see a result.

## Run the tests
```
cd backend
pytest
```
```
cd frontend
npm run test
npm run lint
npm run build
```
The same checks run on every pull request (see the CI badge above).

## Input file format
One sample per file, on the **log2(FPKM+0.1)** scale, with all 50 genes. Two layouts work.

Wide: a header row of gene names and one row of values (`...` stands for the genes left out here):
```
ACTR3B,ANLN,BAG1,...,UBE2T
5.21,3.40,6.02,...,4.11
```

Long: two columns named `gene` and `value`:
```
gene,value
ACTR3B,5.21
ANLN,3.40
...
```
- The 50 gene names are listed in `model_bundle/meta.json` (and at `/api/model`). Letter case does not matter.
- Extra columns are ignored. A missing gene blocks the analysis and is named on the page.
- Files must be under 5 MB. Comma or tab separated.
- Do not upload raw counts, TPM or `log2(FPKM+1)` data: the model would give confident but wrong answers. The app rejects values below -3.322, which are impossible on this scale, but it cannot catch every wrong scale.

## The model
Logistic regression (v2.0.0) on 50 PAM50 genes, trained on GSE96058 (SCAN-B RNA-seq). The split was done by patient, so no patient is in both training and test data.

On 655 held-out patients: macro F1 0.910, balanced accuracy 0.926. The test set had been looked at once before the final model was chosen, so these are honest but not a fresh untouched estimate. XGBoost scored the same within noise (0.897), so the simpler model was kept. Full details, results and limits: [docs/model-notes.md](docs/model-notes.md). Requirements and UML diagrams: [docs/SRS.md](docs/SRS.md).

## Limits
- It measures agreement with an algorithm, not truth. The labels in the training data are PAM50 algorithm outputs.
- One cohort and one lab pipeline. No external validation.
- **Normal** is the weakest call (precision about 0.73). LumA versus LumB is the most common confusion.
- Probabilities between 0.6 and 0.9 are over-confident, which is why the page shows confidence bands, not "percent sure".
- The input scale cannot be fully verified by the app.
- Research use only.

## Project layout
```
backend/        FastAPI service (model.py loads the bundle; main.py has the endpoints)
frontend/       React + Vite + TypeScript app
model_bundle/   the trained model: model.json, meta.json, applicability.json
                reference.json: the sample map (made by scripts/make_reference.py)
scripts/        make_demo_samples.py (writes the demo files from local training outputs)
docs/           model-notes.md
train.py        training and evaluation (needs the GSE96058 files, not committed)
check_bundle.py verifies the bundle using only numpy
```

Retraining needs extra packages that the backend does not (see the imports at the top of `train.py`). The demo files in `frontend/public/demo/` are regenerated with `python scripts/make_demo_samples.py`, which needs `outputs/test_predictions.csv` from a training run.