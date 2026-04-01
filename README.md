# Task Manager (Core Python + PostgreSQL)

Structure:

```text
task_manager/
├── README.md
├── requirements.txt
├── .env
├── app.py
├── core.py
├── cli.py
└── server.py
```

## Setup

1. Create PostgreSQL database, for example `taskdb`.
2. Create and activate virtual environment.
3. Install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

4. Update `.env` with your PostgreSQL credentials.

## Run

Start API:

```bash
python app.py api
```

Use CLI (run API in another terminal first):

```bash
python app.py cli list
python app.py cli list --status pending --priority 1
python app.py cli list --q groceries
python app.py cli list --status pending --priority 1 --q groceries
python app.py cli create "Finish assignment" --status pending --priority 2
python app.py cli create "Complete project" --description "Finalize all features" --due-date 2026-04-15
python app.py cli get 1
python app.py cli update 1 --status in_progress --priority 1
python app.py cli update 1 --description "Updated description" --due-date 2026-04-20
python app.py cli delete 1
```

## API Endpoints

- `POST /tasks` - create task (with optional `description` and `due_date`)
- `GET /tasks` - list active tasks
- `GET /tasks?status=<status>&priority=<priority>` - list active tasks by filters
- `GET /tasks?q=<text>` - search active tasks by title or description
- `GET /tasks/<id>` - get one active task
- `PUT /tasks/<id>` - update task (title, status, priority, description, and/or due_date)
- `PATCH /tasks/<id>` - partial update task (title, status, priority, description, and/or due_date)
- `DELETE /tasks/<id>` - soft delete task

## Notes

- Allowed status values: `pending`, `in_progress`, `completed`
- Allowed priority values: `1` (high), `2` (medium), `3` (low)
- Task table fields: `id`, `title`, `status`, `priority`, `description`, `due_date`, `created_at`, `updated_at`, `finished_at`, `is_deleted`, `deleted_at`
- `description` and `due_date` are optional fields (can be null)
- `due_date` format: `YYYY-MM-DD`
- Delete operation is soft delete (`is_deleted = true`)
- API accepts both forms with or without trailing slash, for example `/tasks` and `/tasks/`

## Assumptions

- Status is limited to `pending`, `in_progress`, and `completed`.
- Priority is limited to `1` (high), `2` (medium), and `3` (low).
- `due_date` is treated as a date-only field in `YYYY-MM-DD` format.
- Deletion is soft delete only; deleted tasks are excluded from normal list/get operations.
- CLI commands communicate with a running API server using `API_URL` from `.env`.



