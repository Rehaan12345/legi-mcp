"""Tool: get_nc_engagement -- neighborhood council engagement records."""

from db import run_query, QueryError

# Hard cap on returned rows.
_MAX_LIMIT = 200


def get_nc_engagement(
    council_district: int = None,
    nc_name: str = None,
) -> list[dict]:
    """Return neighborhood council (NC) engagement records.

    Look up NCs either by the council district they overlap (via
    nc_council_district) or by NC name (via nc_directory), then return their
    member-engagement rows.

    Args:
        council_district: council district integer; matches NCs whose
            territory overlaps it, carrying overlap_fraction and is_primary.
        nc_name: NC name (matched ILIKE against nc_name and nc_name_norm);
            overlap_fraction/is_primary will be null in this mode.

    Returns:
        A list of dicts: {nc_name, council_member_name, cis_count, first_date,
        last_date, overlap_fraction, is_primary}. Capped at 200 rows. Returns
        {"error": ...} in a single-element list if neither param is given or
        on a database error.
    """
    if council_district is None and nc_name is None:
        return [{"error": "Provide council_district or nc_name"}]

    try:
        if council_district is not None:
            # Overlap metadata comes from nc_council_district.
            return run_query(
                """
                SELECT eng.nc_name             AS nc_name,
                       eng.council_member_name AS council_member_name,
                       eng.cis_count           AS cis_count,
                       eng.first_date          AS first_date,
                       eng.last_date           AS last_date,
                       ncd.overlap_fraction    AS overlap_fraction,
                       ncd.is_primary          AS is_primary
                FROM nc_council_district ncd
                JOIN nc_member_engagement eng ON eng.nc_id = ncd.nc_id
                WHERE ncd.council_district = %s
                LIMIT %s
                """,
                (council_district, _MAX_LIMIT),
            )

        # nc_name mode: resolve nc_ids via nc_directory; no overlap metadata.
        pattern = "%" + nc_name + "%"
        return run_query(
            """
            SELECT eng.nc_name             AS nc_name,
                   eng.council_member_name AS council_member_name,
                   eng.cis_count           AS cis_count,
                   eng.first_date          AS first_date,
                   eng.last_date           AS last_date,
                   NULL                    AS overlap_fraction,
                   NULL                    AS is_primary
            FROM nc_directory dir
            JOIN nc_member_engagement eng ON eng.nc_id = dir.nc_id
            WHERE dir.nc_name ILIKE %s OR dir.nc_name_norm ILIKE %s
            LIMIT %s
            """,
            (pattern, pattern, _MAX_LIMIT),
        )
    except QueryError:
        return [{"error": "Could not retrieve NC engagement due to a database error."}]
