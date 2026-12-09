# RU Events

**Find something to do on campus, and grab a seat before it fills up.**

RU Events is a campus event finder with registrations. Student organizations post events (workshops, career nights, socials, sports, volunteering), and students browse, search and register for them. Every event has a fixed number of seats, so the app keeps count of who is going and how many seats are left, and stops registrations when an event is full.

**Who it is for:** students looking for events, and the student organizations that host them and need a headcount.

**Live site:** https://ru-events-one.vercel.app (no login needed; every page is public, so there are no demo accounts)

**Repository:** https://github.com/snp2313-stack/ru-events

---

## Features

| Page | URL | What it does |
|---|---|---|
| Events (home) | `/` | Upcoming events, with search (title or organization) and a category filter |
| Event detail | `/events/<id>/` | Event + organization + venue + category + list of registered students; register or cancel |
| Post / edit / delete event | `/events/new/`, `/events/<id>/edit/`, `/events/<id>/delete/` | Full CRUD for the core record (Event) |
| Students | `/students/`, `/students/<id>/` | Students, how many events each registered for, and their schedule |
| Organizations | `/organizations/` | Each organization with events hosted and total registrations |
| Dashboard | `/dashboard/` | Totals, registrations and average fill by category, by campus, by month, top events, most active majors |

## How it meets the requirements

| # | Requirement | Where |
|---|---|---|
| 1 | Public URL | Deployed on Vercel |
| 2 | PostgreSQL, ≥5 tables, ≥3 FKs | Neon; 6 tables (`category`, `venue`, `organization`, `event`, `student`, `registration`), 5 foreign keys |
| 3 | ≥2 constraints beyond PK/FK | `CHECK (capacity > 0)`, `CHECK (end_time > start_time)`, `CHECK (seats_left BETWEEN 0 AND capacity)`, `CHECK (class_year BETWEEN 2020 AND 2035)`, `UNIQUE (student_id, event_id)`, `UNIQUE (name, campus)` on venue, plus unique emails/names |
| 4 | ≥4 pages with navigation | 7 page types, linked from the top navbar |
| 5 | Data from the database | Every page is rendered from queries; no hard-coded data |
| 6 | Full CRUD on one record | Event: create, read, update, delete through our own forms |
| 7 | Multi-table query | Event detail joins event, organization, venue, category, registration and student |
| 8 | Dashboard with GROUP BY | `/dashboard/` (COUNT, SUM, AVG grouped by category, campus, month, major) |
| 9 | Transaction | Registering a student (see below) |
| 10 | ER diagram | `docs/er_diagram.pdf` / `.png` |
| 11 | No secrets in code | `DATABASE_URL` and `SECRET_KEY` come from environment variables; `.env` is in `.gitignore`; `DEBUG` is off unless `DEBUG=True` is set |
| 12 | Enough data | 40 events, 60 students, 10 organizations, 10 venues, ~520 registrations |
| 13 | Input validation | Event form: capacity must be ≥ 1, must fit in the venue, cannot drop below the number already registered; end time must be after start time. Register form: clear message if the event is full or the student is already registered |

## Behind the product

### Where the app reads from the database
- **Events list** (`events/views.py → event_list`): `SELECT` from `event` joined to `organization`, `venue`, `category`, filtered by search text, category and date.
- **Event detail** (`event_detail`): the event with its organization, venue and category, plus the `registration` rows joined to `student`.
- **Students / Organizations**: `COUNT` of registrations per student and per organization (`GROUP BY`).
- **Dashboard** (`dashboard`): totals, plus `GROUP BY` category, campus (`venue.campus`), month (`date_trunc('month', start_time)`) and major.

### Where the app writes to the database
- **Create / edit / delete an event** (`event_create`, `event_update`, `event_delete`): `INSERT` / `UPDATE` / `DELETE` on `event`. Deleting an event also deletes its registrations (`ON DELETE CASCADE`). When capacity changes, `seats_left` is recalculated as `capacity − registered`.
- **Register a student** and **cancel a registration**: the transactions below.

### The transaction and what it protects
`events/services.py → register_student()` runs inside `transaction.atomic()`:

1. `SELECT … FROM event WHERE id = … FOR UPDATE`: locks the event row.
2. Checks that `seats_left > 0` and that the student is not already registered.
3. `INSERT INTO registration (student_id, event_id, …)`.
4. `UPDATE event SET seats_left = seats_left − 1`.

The insert and the seat count must change together: a registration without a seat taken would overbook the event, and a seat taken without a registration would lose a seat. If anything fails, everything rolls back. The row lock stops two people who register at the same moment from both taking the last seat. Behind the form checks, the database's `CHECK (seats_left >= 0)` and `UNIQUE (student_id, event_id)` constraints are the last line of protection.

`cancel_registration()` does the reverse (`DELETE` the registration + `seats_left + 1`) in one transaction.

### Index
`ix_event_start_time` on `event(start_time)`: the home page filters upcoming events (`start_time >= now()`) and sorts by `start_time` on every visit.

## How to run it locally

```bash
git clone <this repo>
cd <repo>
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # then put your own Neon DATABASE_URL and a SECRET_KEY in .env
python manage.py migrate    # creates the tables
python manage.py seed       # loads demo data (python manage.py seed --reset to reload)
python manage.py runserver  # open http://127.0.0.1:8000
python manage.py test events  # 9 automated tests
```

## Deployment
- **Database:** Neon PostgreSQL. The schema comes from the Django migrations (`schema.sql` is the export); tables and demo data were loaded once in the Neon SQL editor.
- **App:** Vercel (`vercel.json` routes every request to `config/wsgi.py`). Environment variables in Vercel: `DATABASE_URL`, `SECRET_KEY`. `DEBUG` is not set there, so it is off.

## Project files
```
config/            Django settings, URLs, WSGI entry point
events/models.py   the 6 tables and their constraints
events/forms.py    form validation
events/services.py the transactions
events/views.py    page logic and queries
events/management/commands/seed.py   demo data
templates/         Bootstrap pages
schema.sql         database schema
docs/              ER diagram
```

## How AI was used
We used Claude (Anthropic) to help build this project. It helped write the Django models, views, forms, templates and seed data, generate the ER diagram from the schema, and draft this README and the slides. We reviewed, ran and tested the code ourselves (`python manage.py test events`), and we are responsible for it and can explain how each part works.

## Team contribution summary
<!-- One paragraph per member on what they built. -->
- **Sohan Patel:** _fill in_
