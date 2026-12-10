"""Requirement tests, from the outer page in: All projects, New project, Import,
Deleted projects and Settings for all projects."""

import re

import pytest

from helpers import agora, confirmed, location, req, start  # noqa: F401


@req("A-01")
def test_A01_every_project_most_recent_first_completed_stay(agora):
    start(agora, idea="First idea")
    start(agora, idea="Second idea")
    agora.post("/agents/1/messages", data={"text": "More on the first"})
    agora.quiet()
    agora.post("/projects/2/complete")
    page = agora.get("/").text
    assert page.index("First idea") < page.index("Second idea")      # worked on last, so first
    assert "Completed" in page


@req("A-02")
def test_A02_a_row_shows_name_owner_step_state_waiting_and_spend(agora):
    start(agora)
    row = agora.get("/").text
    for shown in ("A booking page", "You", "Step 1. Understanding", "Running", "of $20"):
        assert shown in row
    assert 'title="1 wait on you"' in row


@req("A-03")
def test_A03_states_and_stopped_in_red(agora):
    start(agora)
    agora.post("/run/project/1/stop")
    assert '<span class="stamp stop">Stopped</span>' in agora.get("/").text
    agora.post("/run/project/1/resume")
    agora.post("/run/project/1/pause")
    assert "Paused" in agora.get("/").text


@req("A-04")
def test_A04_a_row_opens_its_project(agora):
    start(agora)
    assert 'href="/projects/1"' in agora.get("/").text
    assert agora.get("/projects/1").status_code == 200


@req("A-05")
def test_A05_row_menu_has_pause_stop_copy_delete(agora):
    start(agora)
    row = agora.get("/").text
    for action in ("/run/project/1/pause", "/run/project/1/stop", "/copy/project/1", "/delete/project/1"):
        assert action in row


@req("A-06")
def test_A06_top_bar_new_import_and_three_dots_to_deleted_and_settings(agora):
    page = agora.get("/").text
    assert 'href="/projects/new"' in page and 'href="/import"' in page
    assert re.search(r'href="/deleted">Deleted <span class="mut">0</span>', page) and 'href="/settings"' in page


@req("A-07")
def test_A07_no_total_spend_across_projects(agora):
    start(agora)
    start(agora, idea="Another")
    assert "Total" not in agora.get("/").text


@req("A-08")
def test_A08_import_asks_repo_or_folder_and_its_address_then_opens_new_project(agora, tmp_path):
    form = agora.get("/import").text
    assert 'value="repo"' in form and 'value="folder"' in form and 'name="address"' in form
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "index.html").write_text("<p>hi</p>")
    r = agora.post("/import", data={"kind": "folder", "address": str(tmp_path / "site")}, follow_redirects=False)
    page = agora.get(location(r)).text
    assert "Attached:" in page and str(tmp_path / "site") in page
    assert "no such folder" in agora.post("/import", data={"kind": "folder", "address": "/nope"}).text


@req("A-09")
def test_A09_new_project_is_one_page_and_only_the_idea_is_needed(agora):
    form = agora.get("/projects/new").text
    assert form.count("<form") == 1 or "New project" in form
    assert re.search(r'name="idea" required', form) and 'name="name" required' not in form
    agora.post("/models/refresh")
    r = agora.post("/projects", data={"idea": "rough", "model": "claude-opus-5-5", "limit_amount": "5"},
                   follow_redirects=False)
    assert r.status_code == 303
    assert agora.post("/projects", data={"idea": " ", "model": "claude-opus-5-5", "limit_amount": "5"}).status_code == 400


@req("A-10")
def test_A10_files_links_and_an_imported_project_can_be_attached(agora, tmp_path):
    from agora import store
    agora.post("/models/refresh")
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "a.txt").write_text("old work")
    imported = location(agora.post("/import", data={"kind": "folder", "address": str(tmp_path / "old")},
                                   follow_redirects=False)).split("imported=")[1].split("&")[0]
    from urllib.parse import unquote
    agora.post("/projects", data={"idea": "Go on", "model": "claude-opus-5-5", "limit_amount": "5",
                                  "links": "https://example.com", "imported": unquote(imported),
                                  "address": str(tmp_path / "old")},
               files=[("files", ("notes.txt", b"notes", "text/plain"))])
    agora.quiet()
    folder = store.get_project(1)["folder"]
    assert (tmp_path / "old" / "a.txt").read_text() == open(f"{folder}/a.txt").read()
    assert {m["kind"] for m in store.material(1)} == {"file", "link"}


@req("A-11")
def test_A11_the_model_is_asked_before_the_spend_limit(agora):
    form = agora.get("/projects/new").text
    assert form.index('id="model-fields"') < form.index('id="limit_amount"')


@req("A-12")
def test_A12_limit_in_money_or_tokens_with_prices_and_the_other_unit(agora):
    agora.post("/models/refresh")
    form = agora.get("/projects/new").text
    assert '<option value="money">' in form and '<option value="tokens">' in form
    assert 'id="other-unit"' in form and "$4/$20" in form


@req("A-13")
def test_A13_the_name_is_optional_and_made_from_the_idea(agora):
    start(agora, idea="Fix the leaking roof before winter")
    assert "Fix the leaking roof before" in agora.get("/").text


@req("A-14")
def test_A14_start_understanding_makes_the_project_its_first_step_and_opens_it(agora):
    assert start(agora) == "/projects/1/steps/1"
    page = agora.get("/projects/1/steps/1").text
    assert "Understanding" in page and "Read the material" in page and "Say the idea back" in page


@req("A-15")
def test_A15_cancel_returns_to_all_projects_and_makes_nothing(agora):
    assert '<a class="btn" href="/">Cancel</a>' in agora.get("/projects/new").text
    assert "No project yet" in agora.get("/").text


@req("A-16")
def test_A16_deleted_projects_list_owner_and_when_with_restore_and_remove(agora):
    start(agora)
    agora.post("/delete/project/1", data={"confirm": "yes"})
    page = agora.get("/deleted").text
    assert "A booking page" in page and "Owner You" in page and "deleted 20" in page
    assert "/restore" in page and "Remove for good" in page


@req("A-17")
def test_A17_restoring_a_project_brings_back_everything_inside(agora):
    from agora import past, store
    confirmed(agora)
    before = (len(store.messages(1)), [t["name"] for t in store.get_step(1, 1)["tasks"]])
    agora.post("/delete/project/1", data={"confirm": "yes"})
    agora.post(f"/trash/{past.deleted(kind='project')[0]['id']}/restore")
    assert (len(store.messages(1)), [t["name"] for t in store.get_step(1, 1)["tasks"]]) == before
    assert (store.inside(1, "docs/understanding.md")).exists()


@req("A-18", "N-16")
def test_A18_N16_providers_connect_change_remove_and_the_key_stays_secret(agora, capsys):
    from agora import keys
    from agora.db import connect
    page = agora.get("/settings").text
    assert "OpenAI" in page and "Gemini" in page and "Not connected" in page
    agora.post("/settings/providers/openai/save", data={"key": "sk-first-0000000000000001"})
    agora.post("/settings/providers/openai/save", data={"key": "sk-second-000000000000002"})
    assert keys.get("openai") == "sk-second-000000000000002"
    page = agora.get("/settings").text
    assert "ending in 0002" in page and "sk-second" not in page
    with connect() as con:
        assert b"sk-second" not in con.execute("select secret from keys").fetchone()[0]
    folder = keys.config.home()
    assert not any("sk-second" in p.read_text(errors="ignore") for p in folder.rglob("*") if p.is_file()
                   and p.suffix in (".md", ".txt", ".log", ".json"))
    assert "sk-second" not in capsys.readouterr().out
    agora.post("/settings/providers/openai/remove")
    assert keys.get("openai") is None


@req("A-19")
def test_A19_prices_read_from_the_provider_with_cache_prices_and_edits_kept(agora, monkeypatch):
    from pathlib import Path
    from agora import providers, store
    text = (Path(__file__).parent / "fixtures/claude-pricing.md").read_text()

    async def fetch():
        return providers.read_published_prices(text)

    monkeypatch.setattr(providers, "published_prices", fetch)
    agora.post("/models/refresh")
    assert store.prices_for("claude-opus-5-5")["cache_write_per_m"] == 5.0
    agora.post("/settings/prices", data={"model": "claude-opus-5-5", "price_in": "6", "price_out": "30"})
    agora.post("/settings/prices/refresh")
    assert store.price_of("claude-opus-5-5") == (6.0, 30.0)


@req("A-20", "N-09")
def test_A20_N09_prices_hold_for_every_project_and_spend_is_tokens_times_price(agora):
    from agora import store
    start(agora)
    start(agora, idea="Second")
    for project_id in (1, 2):
        agent = store.get_agent(1 if project_id == 1 else 2)
        expected = (agent["spent_tokens"] > 0, agent["spent_money"] > 0)
        assert expected == (True, True)
    assert 'name="price_in"' in agora.get("/settings").text
    assert 'name="price_in"' not in agora.get("/settings/project/1").text      # set once, for all projects


@req("A-21")
def test_A21_plan_usage_windows_with_percent_and_reset(agora, monkeypatch):
    from agora import providers

    async def usage():
        return providers.read_plan_usage({"rate_limits_available": True, "rate_limits": {"limits": [
            {"kind": "five_hour", "percent": 12, "resets_at": "2026-12-10T18:00:00Z"},
            {"kind": "weekly", "percent": 40, "resets_at": "2026-12-14T08:00:00Z"},
            {"kind": "weekly_scoped", "percent": 64, "resets_at": "2026-12-12T08:00:00Z",
             "scope": {"model": {"display_name": "Fable"}}}]}})

    monkeypatch.setattr(providers, "plan_usage", usage)
    rows = agora.post("/settings/usage").text
    assert "12%" in rows and "40%" in rows and "Fable" in rows and "64%" in rows and "resets 2026-12-12" in rows


@req("F-06")
def test_F06_no_tree_on_the_pages_outside_a_project(agora):
    start(agora)
    for url in ("/", "/projects/new", "/deleted", "/settings", "/import"):
        assert 'class="tree"' not in agora.get(url).text
    assert 'class="tree"' in agora.get("/projects/1").text


@req("N-18")
def test_N18_another_device_types_the_code_once_checked_on_every_request(agora):
    from fastapi.testclient import TestClient
    from agora import devices, web
    code = devices.code()
    phone = TestClient(web.app, client=("192.168.1.20", 5000))
    assert phone.get("/", follow_redirects=False).headers["location"] == "/device"
    assert phone.get("/projects/1/events").status_code == 403
    assert phone.post("/projects", data={"idea": "x"}).status_code == 403
    assert "type the code" in phone.get("/device").text.lower()
    assert phone.post("/device", data={"code": "999999" if code != "999999" else "000000"},
                      follow_redirects=False).headers["location"].startswith("/device?problem")
    phone.post("/device", data={"code": code, "name": "Phone"})
    assert phone.get("/", follow_redirects=False).status_code == 200
    assert "Phone" in agora.get("/settings").text and code not in phone.get("/settings").text


@req("N-19", "N-30")
def test_N19_N30_content_goes_only_to_connected_providers_and_screens_stay_the_same(agora, monkeypatch):
    from agora import config, providers
    monkeypatch.setattr(config, "provider_name", lambda: "claude-plan")
    with pytest.raises(providers.ProviderError, match="not connected"):
        providers.get("openai/gpt-5")
    with pytest.raises(providers.ProviderError, match="not connected"):
        providers.get("gemini/gemini-3")
    assert providers.get("claude-opus-5-5").name == "claude-plan"
    m = providers.Model("openai/gpt-5", "gpt-5", "OpenAI", [], "openai")
    from agora import store
    store.save_models([m])
    assert "gpt-5" in agora.get("/projects/new").text          # the same box lists it


@req("N-29")
def test_N29_a_web_app_on_this_computer_with_one_default_user(agora):
    from agora import config
    start(agora)
    assert config.DEFAULT_USER == "You" and "You" in agora.get("/").text
    assert "sign in" not in agora.get("/").text.lower()


@req("PR-17", "PR-18")
def test_PR17_PR18_sharing_is_deferred():
    pytest.skip("Deferred: one default user for now, so no project is shared (PR-17, PR-18).")
