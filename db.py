"""Database access layer for the LA legislative MCP server.

Loads the connection string from .env, maintains a single module-level
psycopg2 connection pool, and exposes one query helper. No SQL is ever
built via string formatting here or anywhere else in the codebase --
callers must supply %s placeholders and a params tuple/list.
"""

import os
import sys

import psycopg2
import psycopg2.pool
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Load .env before we read anything out of the environment. Resolve the path
# relative to this file, not the process cwd -- Claude Code launches the server
# from its own working directory, so a bare load_dotenv() would miss the .env.
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

_CONN_STRING = os.environ.get("SQL_CONNECTION")
if not _CONN_STRING:
    # Do not echo any secret; just fail loudly with a generic message.
    raise RuntimeError("SQL_CONNECTION is not set in the environment/.env")


class QueryError(Exception):
    """Raised when a query fails. Message is always generic/safe to surface.

    The real exception detail is logged to stderr only, never included here,
    so the connection string / password can never leak to a caller.
    """


# One module-level pool for the whole process.
_pool = psycopg2.pool.SimpleConnectionPool(
    minconn=1,
    maxconn=5,
    dsn=_CONN_STRING,
)


def run_query(sql: str, params: tuple = ()) -> list[dict]:
    """Execute a parameterized read query and return rows as dicts.

    Args:
        sql: A SQL string using %s placeholders only.
        params: Values bound to the placeholders.

    Returns:
        A list of dict rows (via RealDictCursor).

    Raises:
        QueryError: On any failure, with a generic message. The underlying
            error is logged to stderr only.
    """
    conn = None
    try:
        conn = _pool.getconn()
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        # Read-only, but commit/rollback keeps the pooled conn in a clean state.
        conn.rollback()
        return [dict(r) for r in rows]
    except Exception as exc:  # noqa: BLE001 - we deliberately generalize
        # Log the REAL error to stderr only. Never surface it to the caller.
        print(f"[db.run_query] query failed: {exc!r}", file=sys.stderr)
        if conn is not None:
            try:
                conn.rollback()
            except Exception as rb_exc:  # noqa: BLE001
                print(f"[db.run_query] rollback failed: {rb_exc!r}", file=sys.stderr)
        raise QueryError("Database query failed.") from None
    finally:
        if conn is not None:
            _pool.putconn(conn)
