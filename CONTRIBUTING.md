# How we work

## Roles
| Role | Who | Responsibilities |
|---|---|---|
| Developer | You | Own your tickets from start to merge: set up the environment, write or direct the code, run and test it, open pull requests, answer review comments |
| Product manager | Claude | Requirements, priorities, acceptance criteria, scope decisions |
| Tech lead and mentor | Claude | Architecture, ADRs, code review, teaching |
| Designer | Claude | Wireframes, visual direction, design tokens |
| QA | Claude | Test plans, review of edge cases, release checks |
| Scrum master | Claude | Sprint planning, daily notes, retros, unblocking |

AI assistance: the developer may ask Claude to draft code (pair programming). The developer is still responsible for every line merged: read it, run it, and be able to explain it.

## Cadence (two one-week sprints)
| Sprint | Dates | Goal |
|---|---|---|
| 1 | Fri 2026-12-05 to Thu 2026-12-11 | Foundation, real model, first vertical slice: upload, check, run, summary |
| 2 | Fri 2026-12-12 to Thu 2026-12-18 | Remaining results sections, batch, downloads, home and method pages, accessibility, deployment, demo |

- **Planning:** start of each sprint, choose tickets from `docs/backlog.md`.
- **Daily note:** at the start of each work session, you post done, doing, blocked, and the lead replies with the day's focus.
- **Review and demo:** last day of each sprint, walk through what shipped.
- **Retro:** after each sprint, one thing to keep, one to change. Record it in `docs/retros.md`.

## Tickets
Work is tracked as GitHub Issues on a Project board with columns Backlog, Ready, In progress, In review, Done.
- **Ready** means: a user story, acceptance criteria, a size (S, M or L), and no unanswered question.
- **Done** means: acceptance criteria met, tests added, CI green, reviewed and merged, docs updated if a decision changed.
- A ticket that is bigger than L is split before it starts.

## Git
- `main` is always working. Nobody pushes to it directly.
- Branch per ticket: `feat/PAM-12-run-analysis`, `fix/PAM-31-csv-bom`, `docs/PAM-24-readme`.
- Commits follow Conventional Commits: `feat: add pre-run check`, `fix: handle BOM in CSV`, `docs:`, `test:`, `chore:`.
- One ticket, one pull request, squash-merged. Delete the branch afterwards.
- A pull request needs green CI and the tech lead's review. The developer merges.

## Reviewing a pull request
The tech lead reviews every pull request; the developer reviews their own first. Read the description, then the tests, then the code. Ask these:
1. Does it meet the acceptance criteria? Try it, do not just read it.
2. What happens with bad input, a slow server, or no data?
3. Can you explain the key function in your own words? If not, ask. Nothing is merged that the reviewer does not understand.
4. Is anything hard to change later? That deserves an ADR.

Nothing is merged that its author cannot explain.

## Decisions
A decision that is costly to reverse gets an ADR in `docs/adr/`. Template: Context, Decision, Consequences, Alternatives.

## Definition of done for the release
- All Must and Should requirements in `docs/PRD.md` are met or explicitly deferred.
- Main user journey passes an automated browser test.
- Deployed, with a README that lets a stranger run it.
