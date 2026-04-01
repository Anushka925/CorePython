import os

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor


load_dotenv()


def get_db_connection():
    """Create PostgreSQL database connection."""
    connection = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        cursor_factory=RealDictCursor,
    )
    return connection

# Helper function for comnnecting to the database and running queries
def run_query(query, params=None, fetchone=False, fetchall=False, commit=False):
    """Run a SQL query and optionally return one or many rows."""
    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(query, params)

    result = None
    if fetchone:
        result = cursor.fetchone()
    elif fetchall:
        result = cursor.fetchall()

    if commit:
        connection.commit()

    cursor.close()
    connection.close()
    return result


def init_db():
    """Create the task_management table if it doesn't exist."""
    query = """
    CREATE TABLE IF NOT EXISTS task_management (
        id SERIAL PRIMARY KEY,
        title VARCHAR(255) NOT NULL,
        description TEXT,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        priority SMALLINT NOT NULL DEFAULT 2,
        due_date DATE,
        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
        finished_at TIMESTAMP,
        is_deleted BOOLEAN DEFAULT FALSE,
        deleted_at TIMESTAMP,
        CONSTRAINT chk_status CHECK (status IN ('pending', 'in_progress', 'completed')),
        CONSTRAINT chk_priority CHECK (priority BETWEEN 1 AND 3)
    );
    """

    run_query(query, commit=True)

    # Ensure existing databases also get priority column and constraint.
    run_query(
        """
        ALTER TABLE task_management
        ADD COLUMN IF NOT EXISTS priority SMALLINT NOT NULL DEFAULT 2;
        """,
        commit=True,
    )
    run_query(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'chk_priority'
            ) THEN
                ALTER TABLE task_management
                ADD CONSTRAINT chk_priority CHECK (priority BETWEEN 1 AND 3);
            END IF;
        END
        $$;
        """,
        commit=True,
    )
    # Ensure existing databases also get description and due_date columns.
    run_query(
        """
        ALTER TABLE task_management
        ADD COLUMN IF NOT EXISTS description TEXT;
        """,
        commit=True,
    )
    run_query(
        """
        ALTER TABLE task_management
        ADD COLUMN IF NOT EXISTS due_date DATE;
        """,
        commit=True,
    )


def create_task(title, status='pending', priority=2, description=None, due_date=None):
    """Create a new task and return it."""
    query = """
    INSERT INTO task_management (title, status, priority, description, due_date)
    VALUES (%s, %s, %s, %s, %s)
    RETURNING id, title, status, priority, description, due_date, created_at, updated_at, finished_at, is_deleted, deleted_at;
    """

    task = run_query(
        query,
        params=(title, status, priority, description, due_date),
        fetchone=True,
        commit=True,
    )

    return dict(task)


def get_task_by_id(task_id):
    """Get one active task by id."""
    query = """
    SELECT id, title, status, priority, description, due_date, created_at, updated_at, finished_at, is_deleted, deleted_at
    FROM task_management
    WHERE id = %s AND is_deleted = FALSE;
    """

    task = run_query(query, params=(task_id,), fetchone=True)
    if task is None:
        return None

    return dict(task)


def list_tasks(status=None, priority=None, search_text=None):
    """List active tasks, optionally filtered by status, priority, and text."""
    base_query = """
    SELECT id, title, status, priority, description, due_date, created_at, updated_at, finished_at, is_deleted, deleted_at
    FROM task_management
    WHERE is_deleted = FALSE
    """

    conditions = []
    params = []

    if status is not None:
        conditions.append("status = %s")
        params.append(status)
    if priority is not None:
        conditions.append("priority = %s")
        params.append(priority)
    if search_text is not None:
        conditions.append("(title ILIKE %s OR COALESCE(description, '') ILIKE %s)")
        like_pattern = f"%{search_text}%"
        params.extend([like_pattern, like_pattern])

    if conditions:
        query = base_query + " AND " + " AND ".join(conditions) + " ORDER BY created_at DESC;"
        tasks = run_query(query, params=tuple(params), fetchall=True)
    else:
        query = base_query + " ORDER BY created_at DESC;"
        tasks = run_query(query, fetchall=True)

    return [dict(task) for task in tasks]


def update_task(task_id, title=None, status=None, priority=None, description=None, due_date=None):
    """Update title and/or status and/or priority and/or description and/or due_date of an active task."""
    if title is None and status is None and priority is None and description is None and due_date is None:
        return None

    updates = ["updated_at = CURRENT_TIMESTAMP"]
    params = []

    if title is not None:
        updates.append("title = %s")
        params.append(title)

    if status is not None:
        updates.append("status = %s")
        params.append(status)
        if status == "completed":
            updates.append("finished_at = CURRENT_TIMESTAMP")
        else:
            updates.append("finished_at = NULL")

    if priority is not None:
        updates.append("priority = %s")
        params.append(priority)

    if description is not None:
        updates.append("description = %s")
        params.append(description)

    if due_date is not None:
        updates.append("due_date = %s")
        params.append(due_date)

    query = f"""
    UPDATE task_management
    SET {', '.join(updates)}
    WHERE id = %s AND is_deleted = FALSE
    RETURNING id, title, status, priority, description, due_date, created_at, updated_at, finished_at, is_deleted, deleted_at;
    """
    params.append(task_id)

    task = run_query(query, params=tuple(params), fetchone=True, commit=True)
    if task is None:
        return None

    return dict(task)


def soft_delete_task(task_id):
    """Soft delete an active task by id."""
    query = """
    UPDATE task_management
    SET is_deleted = TRUE,
        deleted_at = CURRENT_TIMESTAMP,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = %s AND is_deleted = FALSE
    RETURNING id, title, status, priority, description, due_date, created_at, updated_at, finished_at, is_deleted, deleted_at;
    """

    task = run_query(query, params=(task_id,), fetchone=True, commit=True)
    if task is None:
        return None

    return dict(task)
