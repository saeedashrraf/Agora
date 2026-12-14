"""A council member's profile and permissions, and Agora writing any part of it."""

from helpers import req, agora, planned, work_tasks, a_council  # noqa: F401


def _council(agora):
    from agora import councils
    step = planned(agora)
    cid = a_council(agora, task_id=work_tasks(step)[0]["id"])
    return cid, councils.get(cid)


@req("CL-05")
def test_CL05_a_members_page_holds_its_profile_and_permissions_and_agora_writes_any_part(agora):
    from agora import councils
    cid, council = _council(agora)
    seat = council["members"][0]
    here = f"/councils/{cid}?view=members&seat={seat['id']}"
    page = agora.get(here + "&tab=profile").text
    for shown in (">Profile</a>", ">Instructions</a>", ">Permissions</a>", ">Full prompt</a>", ">Model</a>",
                  'name="name"', 'name="role"', 'name="background"', 'id="ask-all"', 'id="ask-name"', 'form="ask-role"', 'form="ask-background"',
                  "<summary>Ask Agora</summary>"):
        assert shown in page, shown
    assert 'name="field" value="instructions"' in agora.get(here + "&tab=tell").text
    told = councils.about_member(council, seat, ["role"], "Cares about cost")
    for part in ("Write: role", "The person says: Cares about cost", "The council's question: Which day to launch?",
                 "The other members:", "Customer", "The project, as understood:", "--- docs/understanding.md ---",
                 "--- docs/step-2/handover.md ---"):                                    # the question, the others, the understanding, the handover
        assert part in told, part
    agora.post(f"/councils/{cid}/seat-write", data={"agent_id": seat["id"], "field": "role", "idea": "Cares about cost"})
    now = councils.get(cid)["members"][0]
    assert "Cares about cost" in now["role"] and now["name"] == seat["name"] and now["background"] == seat["background"]   # that part alone
    agora.post(f"/councils/{cid}/seat-write", data={"agent_id": seat["id"], "field": "all", "idea": "A sceptic"})
    now = councils.get(cid)["members"][0]
    assert now["name"] == "Research scientist" and "A sceptic" in now["background"] and "A sceptic" in now["prompt"]       # all together
    agora.post(f"/councils/{cid}/seat-profile", data={"agent_id": seat["id"], "name": "Economist", "role": "Counts the cost",
                                                     "background": "Twenty years of budgets."})
    now = councils.get(cid)["members"][0]
    assert (now["name"], now["role"], now["background"]) == ("Economist", "Counts the cost", "Twenty years of budgets.")


@req("CL-10")
def test_CL10_the_owner_sets_what_a_member_can_do_for_the_project_a_council_or_one_member(agora):
    from agora import councils, runner
    cid, council = _council(agora)
    one, two = council["members"][:2]
    assert councils.tools_of(council, one) == (["Read", "Glob", "Grep", "WebSearch", "WebFetch"], "usual")   # a new member reads and searches
    brief = councils.brief(council, one)
    assert "read any file in the project folder" in brief and "search and open web pages" in brief
    assert "What you cannot do: write files, run anything" in brief
    given = runner._member_tools(council, one)
    assert given["allow"] == ["Read", "Glob", "Grep", "WebSearch", "WebFetch"] and given["folder"]           # its turn can use them, in the project folder
    agora.post("/settings/project/1/member-tools", data={"perm": ["read"]})                                  # for the project
    assert councils.tools_of(councils.get(cid), one) == (["Read", "Glob", "Grep"], "project")
    agora.post(f"/councils/{cid}/member-tools", data={"perm": ["read", "web", "edit"]})                      # for this council: it comes first
    council = councils.get(cid)
    assert councils.tools_of(council, one)[1] == "council" and "Write" in councils.tools_of(council, one)[0]
    agora.post(f"/councils/{cid}/seat-tools", data={"agent_id": one["id"], "perm": ["read", "run"]})         # for one member: it comes first
    council = councils.get(cid)
    one, two = council["members"][:2]
    assert councils.tools_of(council, one) == (["Read", "Glob", "Grep", "Bash", "PowerShell"], "member")
    assert councils.tools_of(council, two)[1] == "council"                                                   # the other keeps the council's
    assert "run commands in the project folder" in councils.brief(council, one)
    agora.post(f"/councils/{cid}/seat-tools", data={"agent_id": one["id"], "reset": "1"})
    assert councils.tools_of(councils.get(cid), councils.get(cid)["members"][0])[1] == "council"
    for url, form in ((f"/councils/{cid}?view=members&seat={one['id']}&tab=permissions", "/seat-tools"),
                      (f"/councils/{cid}?view=setup&sub=members", "/member-tools"), ("/settings/project/1", "/settings/project/1/member-tools")):
        page = agora.get(url).text
        assert form in page and "Read files" in page and "Run commands" in page, url
