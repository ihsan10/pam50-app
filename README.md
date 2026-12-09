# pam50-app
![CI](https://github.com/ihsan10/pam50-app/actions/workflows/ci.yml/badge.svg)

Web app that predicts the PAM50 breast cancer subtype (Basal, Her2, LumA, LumB,
Normal) from 50 gene expression values. Research use only. The model measures
agreement with the PAM50 algorithm, not clinical truth.

## Run locally
Backend:  cd backend, activate venv, uvicorn main:app --reload
Frontend: cd frontend, npm install, npm run dev

## Model
- Shipped model: logistic regression, v2.0.0, trained on GSE96058 (SCAN-B).
- Files: model_bundle/ (model.json, meta.json). Details and limits: docs/model-notes.md
- Input must be log2(FPKM+0.1) for the 50 PAM50 genes.
- Verify the bundle: python check_bundle.py (needs only numpy). The full 655-patient
  comparison runs only if outputs/test_predictions.csv exists (not committed).
- Retrain: python train.py (needs the GSE96058 files, which are not committed).
- The API rejects values below -3.322, which are impossible on this scale. It cannot catch every wrong scale: for example log2(FPKM+1) data mostly passes.
