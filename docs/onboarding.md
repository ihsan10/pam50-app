# Developer onboarding

Welcome to the team. Read this once on day one and come back to it whenever a term or a step feels unclear. Ask questions at any point; that is what mentors are for.

## 1. Who is who

| Hat | Who | What they do for you |
|---|---|---|
| Developer | You | Own the tickets, make the app work, answer for what ships |
| Product manager | Claude | Decides what to build and in what order, writes acceptance criteria |
| Tech lead and mentor | Claude | Chooses the architecture, reviews your code, teaches |
| Designer | Claude | Wireframes and visual direction |
| QA | Claude | Tries to break your work before users do |
| Scrum master | Claude | Runs sprints and daily notes, removes blockers |

Two rules matter more than the rest.
- You can push back. A good developer questions a ticket that does not make sense.
- You may use AI to write code, as professionals now do, but **you are accountable for every line you merge.** If you cannot explain it, it does not ship.

## 2. How a real product gets made

| Step | Question | In this project |
|---|---|---|
| Discover | What problem, for whom? | Review of the notebook; students, reviewers, analysts |
| Define | What exactly will we build? | `docs/PRD.md` |
| Design | How will it look and be built? | Wireframes, `docs/architecture.md`, ADRs |
| Plan | In what order, by when? | `docs/backlog.md`, two sprints |
| Build | Make it | Tickets, one branch and pull request each |
| Verify | Does it work, and is it safe? | Tests, code review, QA checks |
| Release and learn | Ship it, then improve | Deployment and retros |

The expensive mistakes happen early. Building the wrong thing well wastes more time than building slowly, which is why we plan before coding.

## 3. The documents and why each exists

| Document | Question it answers | Written by | File |
|---|---|---|---|
| Requirements (PRD) | What are we building, for whom, and what is out of scope? | Product manager | `docs/PRD.md` |
| Wireframes and design | How will it look and flow? | Designer | Agencies use Figma; ours are in the project chat |
| Architecture | How is it built and how do the parts talk? | Tech lead | `docs/architecture.md` |
| ADR (decision record) | Why did we choose X over Y? | Whoever decided | `docs/adr/` |
| Backlog and tickets | What work exists, and what is "done"? | Product manager | `docs/backlog.md`, then GitHub Issues |
| README | How do I run this? | Developer | `README.md` |
| Working agreement | How do we work together? | Tech lead | `CONTRIBUTING.md` |
| Model card | What does the model do, and where does it fail? | ML developer | The Method page |
| Retro notes | What should we change next time? | Everyone | `docs/retros.md` |

Documents exist because people forget and people leave. In six months nobody will remember why FastAPI was chosen, but ADR 0002 will say.

## 4. Tickets: what and why

A ticket is one small, clear unit of work with a definition of done. We use them to:
- give everyone the same understanding of the work, so nobody argues from memory
- control scope: anything not in a ticket is not in the sprint
- keep history: commit, pull request, ticket and requirement link up, so you can always answer "why does this code exist?"
- show progress without meetings

A good ticket has four parts:
1. **User story:** as a visitor, I want X so that Y.
2. **Acceptance criteria:** checkable statements, such as "a file with a missing gene is blocked and names the gene".
3. **Size:** S under 2 hours, M half a day, L a day.
4. **Dependencies:** what must be finished first.

If you cannot tell whether the criteria are met, the ticket is not ready. Ask before starting.

## 5. Your job as developer

- Understand the ticket before touching code, and ask when it is unclear.
- Work on a branch. Keep changes small: one ticket, one pull request.
- Test your own work. Run it, try bad input, write tests.
- Tell the lead about blockers early. Being stuck silently for two hours is the classic junior mistake.
- Respond to review comments without taking them personally.
- Update the docs when something changes.

## 6. Your loop for every ticket

1. Pick the next ticket from the board and read it.
2. Ask questions until the acceptance criteria are clear.
3. Create a branch, for example `feat/PAM-11-upload-check`.
4. Ask for a plan, then for code, or write a first version yourself.
5. Run it and run the tests.
6. Commit in small steps with messages like `feat: parse genes-as-rows CSV`.
7. Open a pull request using the template.
8. The tech lead reviews. You fix what is raised.
9. Merge when CI is green, move the ticket to Done, write your daily note.

## 7. Working with an AI pair programmer

- Give it the ticket and its acceptance criteria, not just "make an upload page".
- After it writes code, ask it to explain what you do not follow, then explain it back.
- Run everything. AI can be confidently wrong.
- For learning, write a small ticket yourself first and ask for a review.
- Never paste real patient data, passwords or tokens into any chat.

## 8. Daily note

Post this at the start of each work session.

```
Done:    what you finished
Doing:   what you are working on now
Blocked: anything stopping you, or "nothing"
```

## 9. First-day checklist

- [ ] Install Git, Python 3.12, Node 22 and VS Code.
- [ ] Create a private GitHub repository named `pam50-app` with a README.
- [ ] Give the tech lead access to it.
- [ ] Clone it, then follow the README quick start.
- [ ] Post your first daily note.

## 10. Glossary

| Term | Meaning |
|---|---|
| Repository (repo) | A project folder whose full history is tracked by Git |
| Commit | A saved snapshot of changes with a message |
| Branch | A separate line of work, so `main` stays working |
| Pull request (PR) | A proposal to merge a branch into `main`, with room for review |
| Merge | Combining a branch into `main` |
| Review | Someone else reading your PR and commenting before it merges |
| CI (continuous integration) | Automatic tests that run on every PR |
| Issue or ticket | One tracked unit of work |
| Backlog | The ordered list of all work not yet done |
| Sprint | A fixed period, here one week, with an agreed set of tickets |
| Acceptance criteria | The checks that prove a ticket is done |
| Definition of done | The team's standard every ticket must meet |
| PRD | Product requirements document |
| ADR | Architecture decision record |
| API | The set of requests the frontend can make to the backend |
| Endpoint | One address of the API, such as `/api/predict` |
| Stateless | The server remembers nothing between requests |
| Dependency | A package your code relies on |
| Retro | A short look back at what to keep and change |
| Scope creep | New work sneaking into a sprint without a ticket |
