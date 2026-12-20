# Project handoff: read this first

A new chat has no memory. This file plus the open GitHub issue is everything needed to continue.
It describes decisions and rules, not progress: check the real state with the commands at the bottom.

## What this is
**pam50-app**: a web app that predicts the PAM50 breast cancer subtype (Basal, Her2, LumA, LumB, Normal)
from the 50 PAM50 genes of one tumour sample. Course project and portfolio piece. Deadline: **2026-12-18**.
The scope is **not** to be reduced: milestone "v1.0 release" (due Dec 16) and milestone "Stretch" (Dec 18).

## Who does what
- The user is the **developer**: a beginner on a simulated first job, learning. Accountable for every merged line.
- Claude is PM, tech lead, mentor, designer and QA. Claude may write code and open PRs. The user reviews on GitHub
  (Files changed) and merges with **Squash and merge**. Explain the "why" briefly, no lectures.
- **Keep chat replies short** (usage limits). Code goes into the PR; the chat gets at most about 10 lines:
  what changed, what to check, what is next. Do not paste whole files into the chat.

## Decisions already made
- Pages: Home, Analysis, Method. Result sections: Summary, Evidence, Reliability, Learn more, Downloads. Map and Batch are stretch.
- Model: **logistic regression v2.0.0** trained on GSE96058 (SCAN-B). Files in `model_bundle/`: `model.json`
  (coef 5x50, intercept, mean, scale), `meta.json`. Prediction: z=(x-mean)/scale, logits=coef@z+intercept, softmax.
- Input scale: **log2(FPKM+0.1)**, impossible below -3.3219. Other scales give confident wrong answers; the app cannot detect all of them.
- Labels are PAM50 **algorithm outputs**: the app measures agreement, not truth. Research use only. Never claim diagnosis.
- Confidence bands: High (top probability 0.90 or more), Moderate, Uncertain (below `meta.uncertain_below`, 0.70,
  always read from the API, never typed in). Never write "% sure". Mid-range probabilities are over-confident. Normal is the least reliable call.
- The test set was already seen once (for the XGBoost report) before logistic regression was chosen: results are honest but not a fresh estimate.
- Palette (colour-blind safe): Basal #D55E00, Her2 #CC79A7, LumA #0072B2, LumB #56B4E9, Normal #009E73. Colour is never the only cue.
- Stack: FastAPI (numpy only) + React, Vite, TypeScript, vitest. Hosting: Render free tier (backend sleeps after 15 min, about a minute to wake;
  the page shows a "server may be waking up" message). Settings `VITE_API_URL` (frontend, build time) and `PAM50_ORIGINS` (backend, CORS).

## Repo map
- `backend/main.py` endpoints (`/api/health`, `/api/model`, `/api/predict`, `/api/explain`); `backend/model.py` loads the bundle; `backend/test_*.py`
- `frontend/src/`: `api.ts` (the only place that calls fetch), `csv.ts` (parser), `errors.ts`, `ErrorNotice.tsx`, `Upload.tsx`,
  `ResultCard.tsx`, `confidence.ts`, `types.ts`, `App.tsx`; demo files in `frontend/public/demo/`
- `model_bundle/`, `scripts/make_demo_samples.py`, `train.py`, `check_bundle.py` (training needs local data that is not in the repo)
- `docs/model-notes.md`; `docs/deploy.md` and `render.yaml` arrive with the deployment PRs

## Working rules
- Branch `feat/<issue number>-short-name` from `main`. Conventional Commits. One ticket = one PR. Squash merge.
- Tickets have: Why / What / Done when / Out of scope / Depends on. PRs have: What / Why / How I tested / Not included / `Closes #N`
  (use `Refs #N` when the issue must stay open). **Issues and PRs share one number counter**: use the issue's real number.
- CI (GitHub Actions) runs backend `pytest` and frontend `lint`, `test`, `build`. A PR is not done until both jobs are green.
  Do not re-run everything in scratch folders: let CI do it.
- Never commit data files, `outputs/`, `.venv` or `node_modules`.
- Use the attribution lines the session asks for in commits and PR descriptions.
- Tools: attach the repo with the `add_repo` tool (push access), then clone as it instructs. `gh pr create` did not work in the sandbox:
  open PRs with `gh api repos/ihsan10/pam50-app/pulls -f title=... -f head=BRANCH -f base=main -F body=@file`.
  Push with `git -c push.negotiate=true push -u origin BRANCH`. The user's own network sometimes cannot reach github.com: a phone hotspot or VPN helps.

## Code rules learned the hard way
- TypeScript: `import type` for types only; no constructor parameter properties; no raw server text shown to users.
- React: files with components export only components (helpers go in separate files); no setState synchronously inside `useEffect`.
- Tests: components via `renderToStaticMarkup` and vitest; read files in tests with `import.meta.glob(..., { query: '?raw' })`.
- Backend validation order: missing genes, then non-finite values, then values below the floor. Errors are 422 with plain messages.
- Python 3.12, Node 22.

## Starting a ticket: the prompt the user pastes into a new chat
> Continue the project ihsan10/pam50-app. Attach the repo, read docs/HANDOFF.md and GitHub issue #N, and check the current state
> (open PRs, main). Then do issue #N: create the branch, write the code and tests, open the PR, wait for CI, and fix anything red.
> I am the beginner developer: keep your chat replies under about 10 lines, put the code in the PR, and tell me what to review
> and which commands to run to try it. Do not widen the scope of the issue.

## Check the real state
```
gh api "repos/ihsan10/pam50-app/pulls?state=open" --jq '.[]|"PR #\(.number) \(.title)"'
gh api "repos/ihsan10/pam50-app/issues?state=open" --jq '.[]|select(.pull_request==null)|"#\(.number) [\(.milestone.title)] \(.title)"'
gh api "repos/ihsan10/pam50-app/commits?sha=main&per_page=5" --jq '.[]|.commit.message|split("\n")[0]'
```
