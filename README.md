# Smart Lost-and-Found Management System

SWE307 Software Systems Analysis and Design – Term Project, Istinye University (Fall 2026).

A web app where students report lost and found items on campus. The system matches lost and found
reports and the security office verifies the real owner with a 6-digit handover code before returning the item.

## Features

- Register and log in with a university e-mail (`@istinye.edu.tr` / `@stu.istinye.edu.tr`)
- Report a **lost** item or a **found** item (category, color, place, date, details)
- Automatic **matching** of lost and found reports with a score out of 100
- Owner **claims** a match with ownership proof
- Security office **approves or rejects** the claim; approval creates a 6-digit **handover code**
- Handover at the desk: staff enter the owner's code, the item becomes **Returned**
- Admin can mark a lost item as **found** (the owner gets an e-mail) and then as **received by the owner**;
  the admin table shows Lost / Found / Found · waiting for owner / Found · received by owner
- Public search of found items (no personal data shown), staff dashboard with statistics
- Security: hashed passwords, CSRF protection, role-based access, lost reports are private (KVKK)

## Matching rules (decision table, report section 5.6)

| Rule | Points |
|---|---|
| Same category (required, otherwise score = 0) | 40 |
| Same color | 20 |
| Same location | 20 |
| Found 0–7 days after it was lost | 20 |

A match is suggested to the owner when the score is **60 or more**. A found item dated more than
one day before the lost date is impossible (score 0).

## Item life cycle (state machine, report section 5.7)

`open` → `matched` (claim approved) → `returned` (handover code accepted). The reporter can also
move an open report to `closed`.

Match: `suggested` → `claimed` → `approved` → `completed`, or `rejected`.

## Tech stack

Python 3.12 · Flask 3 · SQLite · Jinja templates · CSS · JavaScript · Three.js (3D home page) · pytest

Design patterns: **Application Factory** (`app/__init__.py`), **Repository** (`app/repository.py`),
**Strategy** (matching rules in `app/matching.py`), and **MVC**-style separation (blueprints / templates / repository).

## How to run (Windows PowerShell)

Run each line one by one from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe -m flask --app app run
```

`seed-demo` asks you to type a password; it is used for the three demo accounts:
`security@istinye.edu.tr` (staff), `student1@stu.istinye.edu.tr`, `student2@stu.istinye.edu.tr`.
Then open http://localhost:5000.

To start with an empty database instead: `.\.venv\Scripts\python.exe -m flask --app app init-db`, then create a
staff account with `.\.venv\Scripts\python.exe -m flask --app app create-staff`.

Optional: set a fixed secret key so logins survive a restart:
`setx LOSTFOUND_SECRET_KEY "<any long random text>"` (then open a new terminal).

E-mails: by default the app runs in demo mode and prints each e-mail in the terminal. To really send
them, set these environment variables (never put them in a file), then open a new terminal:
`MAIL_SERVER` (e.g. smtp.gmail.com), `MAIL_PORT` (587), `MAIL_USERNAME`, `MAIL_PASSWORD` (an app password), `MAIL_FROM`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Project structure

```
app/
  __init__.py      application factory
  db.py            SQLite connection + CLI commands (init-db, create-staff, seed-demo)
  schema.sql       database tables: users, items, matches
  matching.py      matching engine (Strategy pattern)
  repository.py    all database reads/writes and business rules
  auth.py          register / login / logout, CSRF, access control
  items.py         student pages
  staff.py         security desk pages
  templates/       HTML pages
  static/          design (style.css), animations (app.js), 3D home page (hero3d.js), ISU logo
tests/             automated tests (pytest)
```

## Team

| Member | Role |
|---|---|
| Yousef Albayedoğlu | Project Manager (group leader) |
| Mohamad Abdullah | Business Analyst |
| Naıf Abusvaıreh | UX/UI Designer |
| Retal Hakeem | Value / Finance Analyst |
| Farah Natsheh | System Architect |
| Izzettin Aslan | Backend Developer |
| Zouhir Elshakrah | Frontend / Mobile Developer |
| Reduan Dahche | QA / Test Engineerr |

AI tools (Claude) were used to help write this code; see the AI Usage Statement in the report.
