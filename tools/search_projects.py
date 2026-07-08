"""Tool: search_projects -- filtered search over council files."""

from db import run_query, QueryError

# Hard cap on rows returned, regardless of requested limit.
_MAX_LIMIT = 50


def search_projects(
    keyword: str = None,
    council_district: int = None,
    status: str = None,
    date_from: str = None,
    date_to: str = None,
    topic: str = None,
    address: str = None,
    limit: int = 25,
) -> list[dict]:
    """Search LA City council files with optional filters.

    Filters (all optional, combined with AND):
        keyword: matched (ILIKE) against project name OR about text.
        council_district: exact council district integer.
        status: exact status value, e.g. "passed", "planned".
        date_from / date_to: inclusive range on projects.start_date
            (ISO date strings, e.g. "2024-01-01").
        topic: matched (ILIKE) against project_address.topics.
        address: matched (ILIKE) against project_address.address OR addresses.
        limit: max rows to return; capped server-side at 50.

    Returns:
        A list of dicts: {id, name, status, council_district, start_date,
        about}. Returns [] if nothing matches, or [{"error": ...}] on a
        database error.
    """
    try:
        # Coerce/clamp the limit defensively (int + hard cap).
        try:
            limit_val = int(limit) if limit is not None else 25
        except (TypeError, ValueError):
            limit_val = 25
        if limit_val < 1:
            limit_val = 25
        limit_val = min(limit_val, _MAX_LIMIT)

        needs_address_join = topic is not None or address is not None

        # Column names below are hardcoded literals; only VALUES are params.
        if needs_address_join:
            base = (
                "SELECT DISTINCT p.id AS id, p.name AS name, p.status AS status, "
                "p.council_district AS council_district, p.start_date AS start_date, "
                "p.about AS about "
                "FROM projects p "
                "LEFT JOIN project_address pa ON p.id = pa.project_id"
            )
        else:
            base = (
                "SELECT p.id AS id, p.name AS name, p.status AS status, "
                "p.council_district AS council_district, p.start_date AS start_date, "
                "p.about AS about "
                "FROM projects p"
            )

        clauses = []
        params = []

        if keyword is not None:
            clauses.append("(p.name ILIKE %s OR p.about ILIKE %s)")
            params.append("%" + keyword + "%")
            params.append("%" + keyword + "%")

        if council_district is not None:
            clauses.append("p.council_district = %s")
            params.append(council_district)

        if status is not None:
            clauses.append("p.status = %s")
            params.append(status)

        if date_from is not None:
            clauses.append("p.start_date >= %s")
            params.append(date_from)

        if date_to is not None:
            clauses.append("p.start_date <= %s")
            params.append(date_to)

        if topic is not None:
            clauses.append("pa.topics ILIKE %s")
            params.append("%" + topic + "%")

        if address is not None:
            clauses.append("(pa.address ILIKE %s OR pa.addresses ILIKE %s)")
            params.append("%" + address + "%")
            params.append("%" + address + "%")

        sql = base
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY p.start_date DESC NULLS LAST LIMIT %s"
        params.append(limit_val)

        return run_query(sql, tuple(params))
    except QueryError:
        return [{"error": "Could not run search due to a database error."}]
