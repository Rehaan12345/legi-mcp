"""Tool: get_votes -- individual council member votes on one project."""

from db import run_query, QueryError


def get_votes(project_id: str) -> list[dict]:
    """Return each council member's vote on a given council file.

    Args:
        project_id: The council file number (projects.id), e.g. "24-0764".

    Returns:
        A list of dicts: {member_name, district, vote}. Returns [] if there
        are no recorded votes, or [{"error": ...}] on a database error.
    """
    try:
        return run_query(
            """
            SELECT cm.name     AS member_name,
                   cm.district AS district,
                   v.vote      AS vote
            FROM votes v
            JOIN council_members cm ON v.council_member_id = cm.id
            WHERE v.project_id = %s
            """,
            (project_id,),
        )
    except QueryError:
        return [{"error": "Could not retrieve votes due to a database error."}]
