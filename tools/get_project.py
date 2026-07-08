"""Tool: get_project -- full detail view for a single council file."""

from db import run_query, QueryError


def get_project(project_id: str) -> dict:
    """Return the full record for one LA City council file (project).

    Bundles the project's base fields (including the aggregate vote tally in
    vote_given), its activity timeline, attached documents, online documents,
    movers/seconders, individual member votes, and location metadata.

    Args:
        project_id: The council file number (projects.id), e.g. "24-0764".

    Returns:
        A dict with keys: project, timeline, documents, online_documents,
        movers, votes, location. Returns {"error": ...} if not found or on
        a database error.
    """
    try:
        project_rows = run_query(
            "SELECT * FROM projects WHERE id = %s",
            (project_id,),
        )
        if not project_rows:
            return {"error": f"No project found for {project_id}"}
        project = project_rows[0]

        timeline_rows = run_query(
            """
            SELECT activity_date AS date, activity_text AS text
            FROM file_activities
            WHERE project_id = %s
            ORDER BY activity_date
            """,
            (project_id,),
        )

        document_rows = run_query(
            """
            SELECT fau.title      AS title,
                   fau.url        AS url,
                   fau.date       AS date,
                   ft.label       AS type,
                   ra.full_name   AS acronym
            FROM file_activities_url fau
            LEFT JOIN file_types ft ON fau.type_id = ft.uid
            LEFT JOIN report_acronyms ra ON fau.acronym_id = ra.uid
            WHERE fau.project_id = %s
            ORDER BY fau.date
            """,
            (project_id,),
        )

        online_rows = run_query(
            """
            SELECT title, url, date
            FROM online_documents
            WHERE project_id = %s
            ORDER BY date
            """,
            (project_id,),
        )

        mover_rows = run_query(
            """
            SELECT cm.name AS name, pm.role AS role
            FROM project_movers pm
            JOIN council_members cm ON pm.council_member_id = cm.id
            WHERE pm.project_id = %s
            """,
            (project_id,),
        )

        vote_rows = run_query(
            """
            SELECT cm.name AS name, v.vote AS vote
            FROM votes v
            JOIN council_members cm ON v.council_member_id = cm.id
            WHERE v.project_id = %s
            """,
            (project_id,),
        )

        loc_rows = run_query(
            """
            SELECT address,
                   latitude_longitude AS lat_long,
                   topics,
                   places
            FROM project_address
            WHERE project_id = %s
            """,
            (project_id,),
        )
        location = loc_rows[0] if loc_rows else {}

        return {
            "project": project,
            "timeline": timeline_rows,
            "documents": document_rows,
            "online_documents": online_rows,
            "movers": mover_rows,
            "votes": vote_rows,
            "location": location,
        }
    except QueryError:
        return {"error": "Could not retrieve project due to a database error."}
