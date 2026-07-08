"""Manual verification harness for the LA legislative MCP tools.

NOT registered as an MCP tool. Run with ./.venv/bin/python test_tools.py
to exercise each tool function against the live database.
"""

import json

from tools.get_project import get_project
from tools.search_projects import search_projects
from tools.get_votes import get_votes
from tools.get_member_activity import get_member_activity
from tools.get_nc_engagement import get_nc_engagement


def show(label, value, truncate_list=3):
    print("=" * 70)
    print(label)
    print("-" * 70)
    if isinstance(value, list):
        print(f"[list len={len(value)}] showing up to {truncate_list}:")
        for row in value[:truncate_list]:
            print(json.dumps(row, indent=2, default=str))
    else:
        # dict: summarize list-valued keys, print scalars
        summary = {}
        for k, v in value.items():
            if isinstance(v, list):
                summary[k] = f"<list len={len(v)}> sample={v[0] if v else None}"
            else:
                summary[k] = v
        print(json.dumps(summary, indent=2, default=str))
    print()


def main():
    # a) get_project
    proj = get_project("24-0764")
    show("a) get_project('24-0764')", proj)
    if "project" in proj:
        print("   vote_given present in project:",
              "vote_given" in proj["project"],
              "->", proj["project"].get("vote_given"))
        print("   timeline rows:", len(proj["timeline"]))
        print("   documents rows:", len(proj["documents"]),
              "sample:", proj["documents"][0] if proj["documents"] else None)
        print("   movers rows:", len(proj["movers"]), proj["movers"])
        print("   votes rows:", len(proj["votes"]))
        print("   location:", proj["location"])
    print()

    # b) search_projects
    show("b1) search_projects(keyword='housing', limit=3)",
         search_projects(keyword="housing", limit=3))
    show("b2) search_projects(topic='Homeless', limit=3)",
         search_projects(topic="Homeless", limit=3))
    # limit cap proof
    capped = search_projects(keyword="a", limit=999)
    print("   limit cap proof: requested 999 ->", len(capped), "rows (<=50)")
    print()

    # c) get_votes
    votes = get_votes("24-0764")
    show("c) get_votes('24-0764')", votes)

    # d) get_nc_engagement
    nc = get_nc_engagement(council_district=1)
    show("d) get_nc_engagement(council_district=1)", nc)

    # e) disambiguation + happy path
    disamb = get_member_activity("de")
    show("e1) get_member_activity('de') [expect disambiguation]", disamb)

    happy = get_member_activity("Nithya Raman")
    show("e2) get_member_activity('Nithya Raman') [expect happy path]", happy)

    # extra: no-match + missing-param guards
    show("f1) get_member_activity('zzznotarealname') [expect error]",
         get_member_activity("zzznotarealname"))
    show("f2) get_nc_engagement() [expect error]", get_nc_engagement())


if __name__ == "__main__":
    main()
