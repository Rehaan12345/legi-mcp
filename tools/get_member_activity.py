"""Tool: get_member_activity -- a council member's legislative activity."""

from db import run_query, QueryError


def get_member_activity(
    council_member: str,
    date_from: str = None,
    date_to: str = None,
) -> dict:
    """Return a council member's mover/seconder actions and votes.

    Resolves the member by fuzzy name match. If the string matches multiple
    members, returns a disambiguation payload instead of guessing.

    Args:
        council_member: Full or partial name (matched ILIKE against name,
            first_name, last_name).
        date_from / date_to: optional inclusive range on projects.start_date
            (ISO date strings) applied to both result lists.

    Returns:
        On unique match: {member, moved_or_seconded, votes}.
        On no match: {"error": ...}.
        On multiple matches: {"disambiguation_needed": True, "candidates": [...],
        "message": ...}. Returns {"error": ...} on a database error.
    """
    try:
        pattern = "%" + council_member + "%"
        candidates = run_query(
            """
            SELECT id, name, district
            FROM council_members
            WHERE name ILIKE %s OR first_name ILIKE %s OR last_name ILIKE %s
            """,
            (pattern, pattern, pattern),
        )

        if len(candidates) == 0:
            return {"error": f"No council member matched '{council_member}'"}

        if len(candidates) > 1:
            return {
                "disambiguation_needed": True,
                "candidates": candidates,
                "message": "Multiple members matched; specify which.",
            }

        member = candidates[0]
        member_id = member["id"]

        # Optional date range applied to projects.start_date. Column names are
        # literals; only values are params.
        date_clauses = ""
        date_params = []
        if date_from is not None:
            date_clauses += " AND p.start_date >= %s"
            date_params.append(date_from)
        if date_to is not None:
            date_clauses += " AND p.start_date <= %s"
            date_params.append(date_to)

        moved_or_seconded = run_query(
            """
            SELECT pm.project_id AS project_id,
                   p.name        AS name,
                   pm.role       AS role
            FROM project_movers pm
            JOIN projects p ON pm.project_id = p.id
            WHERE pm.council_member_id = %s
            """
            + date_clauses,
            tuple([member_id] + date_params),
        )

        votes = run_query(
            """
            SELECT v.project_id AS project_id,
                   p.name       AS name,
                   v.vote       AS vote
            FROM votes v
            JOIN projects p ON v.project_id = p.id
            WHERE v.council_member_id = %s
            """
            + date_clauses,
            tuple([member_id] + date_params),
        )

        return {
            "member": {"name": member["name"], "district": member["district"]},
            "moved_or_seconded": moved_or_seconded,
            "votes": votes,
        }
    except QueryError:
        return {"error": "Could not retrieve member activity due to a database error."}
