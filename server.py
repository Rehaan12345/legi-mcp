"""LA Legislative MCP server.

Read-only Model Context Protocol server exposing 5 fixed, parameterized
tools over a local PostgreSQL database of LA City legislative records.
No tool accepts or executes raw SQL.
"""

from mcp.server.fastmcp import FastMCP

from tools.get_project import get_project as _get_project
from tools.search_projects import search_projects as _search_projects
from tools.get_votes import get_votes as _get_votes
from tools.get_member_activity import get_member_activity as _get_member_activity
from tools.get_nc_engagement import get_nc_engagement as _get_nc_engagement

mcp = FastMCP("la-legislative")


@mcp.tool()
def get_project(project_id: str) -> dict:
    """Get the full detail view for a single LA City council file.

    Returns the project's base fields (including the aggregate vote tally
    `vote_given`), its activity timeline, attached documents, online
    documents, movers/seconders, individual member votes, and location
    metadata (address, lat/long, topics, places).

    Args:
        project_id: The council file number, e.g. "24-0764".
    """
    return _get_project(project_id)


@mcp.tool()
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
    """Search LA City council files with optional filters (combined with AND).

    Args:
        keyword: text matched against project name OR about.
        council_district: exact council district integer.
        status: exact status value, e.g. "passed", "planned".
        date_from: inclusive lower bound on start_date (ISO date string).
        date_to: inclusive upper bound on start_date (ISO date string).
        topic: text matched against project_address.topics.
        address: text matched against project_address.address OR addresses.
        limit: max rows (default 25, hard-capped at 50).

    Returns a list of {id, name, status, council_district, start_date, about}.
    """
    return _search_projects(
        keyword=keyword,
        council_district=council_district,
        status=status,
        date_from=date_from,
        date_to=date_to,
        topic=topic,
        address=address,
        limit=limit,
    )


@mcp.tool()
def get_votes(project_id: str) -> list[dict]:
    """Get each council member's individual vote on a given council file.

    Args:
        project_id: The council file number, e.g. "24-0764".

    Returns a list of {member_name, district, vote}.
    """
    return _get_votes(project_id)


@mcp.tool()
def get_member_activity(
    council_member: str,
    date_from: str = None,
    date_to: str = None,
) -> dict:
    """Get a council member's legislative activity (moves/seconds and votes).

    Resolves the member by fuzzy name. If multiple members match, returns a
    disambiguation payload instead of guessing.

    Args:
        council_member: full or partial member name.
        date_from: optional inclusive lower bound on project start_date.
        date_to: optional inclusive upper bound on project start_date.

    Returns {member, moved_or_seconded, votes}, or a disambiguation/error dict.
    """
    return _get_member_activity(council_member, date_from=date_from, date_to=date_to)


@mcp.tool()
def get_nc_engagement(
    council_district: int = None,
    nc_name: str = None,
) -> list[dict]:
    """Get neighborhood council (NC) engagement records.

    Provide at least one of council_district or nc_name. Querying by council
    district includes overlap_fraction and is_primary; querying by NC name
    leaves those null.

    Args:
        council_district: council district integer to find overlapping NCs.
        nc_name: NC name (matched against nc_name and nc_name_norm).

    Returns a list of {nc_name, council_member_name, cis_count, first_date,
    last_date, overlap_fraction, is_primary}. Capped at 200 rows.
    """
    return _get_nc_engagement(council_district=council_district, nc_name=nc_name)


if __name__ == "__main__":
    mcp.run()
