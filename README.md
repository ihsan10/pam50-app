# PAM50 subtype explorer

A research and teaching web app that predicts a breast tumour's PAM50 molecular subtype from the expression of 50 genes, explains the prediction, and states how far to trust it.

**Research use only. Not for diagnosis or treatment decisions.**

Status: under development. The bundled model in `backend/artifacts` is a **development model trained on synthetic data** until PAM-5 replaces it.

## Docs
- Requirements: [`docs/PRD.md`](docs/PRD.md)
- Architecture and API: [`docs/architecture.md`](docs/architecture.md)
- Decisions: [`docs/adr/`](docs/adr)
- Backlog and sprints: [`docs/backlog.md`](docs/backlog.md)
- How we work: [`CONTRIBUTING.md`](CONTRIBUTING.md)

## Quick start
Prerequisites: Git, Python 3.12, Node 22.

Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --port 8000 --reload
```

Frontend (second terminal):
```bash
cd frontend
npm install
npm test
npm run dev                      # http://localhost:5173
```

The frontend proxies `/api` to port 8000 during development.

## Rebuilding the development model
```bash
cd backend && python scripts/make_dev_model.py
```
