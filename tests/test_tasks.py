import pytest


@pytest.fixture
def tasks_url(project_id) -> str:
    return f"/api/v1/projects/{project_id}/tasks"


def test_create_task_with_defaults(client, auth_headers, tasks_url):
    resp = client.post(tasks_url, json={"title": "Write docs"}, headers=auth_headers)
    assert resp.status_code == 201
    task = resp.json()
    assert task["status"] == "todo"
    assert task["priority"] == "medium"
    assert task["due_date"] is None


def test_create_task_validation(client, auth_headers, tasks_url):
    assert client.post(tasks_url, json={"title": ""}, headers=auth_headers).status_code == 422
    resp = client.post(tasks_url, json={"title": "x", "status": "blocked"}, headers=auth_headers)
    assert resp.status_code == 422


def test_update_and_delete_task(client, auth_headers, tasks_url):
    tid = client.post(tasks_url, json={"title": "Fix bug"}, headers=auth_headers).json()["id"]

    resp = client.patch(f"{tasks_url}/{tid}", json={"status": "done"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"
    assert resp.json()["title"] == "Fix bug"

    resp = client.patch(f"{tasks_url}/{tid}", json={"status": None}, headers=auth_headers)
    assert resp.status_code == 422

    assert client.delete(f"{tasks_url}/{tid}", headers=auth_headers).status_code == 204
    assert client.get(f"{tasks_url}/{tid}", headers=auth_headers).status_code == 404


def test_filter_by_status_and_priority(client, auth_headers, tasks_url):
    client.post(tasks_url, json={"title": "A", "status": "done", "priority": "high"}, headers=auth_headers)
    client.post(tasks_url, json={"title": "B", "status": "todo", "priority": "high"}, headers=auth_headers)
    client.post(tasks_url, json={"title": "C", "status": "todo", "priority": "low"}, headers=auth_headers)

    page = client.get(tasks_url, params={"status": "todo"}, headers=auth_headers).json()
    assert {t["title"] for t in page["items"]} == {"B", "C"}

    page = client.get(tasks_url, params={"status": "todo", "priority": "high"}, headers=auth_headers).json()
    assert [t["title"] for t in page["items"]] == ["B"]


def test_search(client, auth_headers, tasks_url):
    client.post(tasks_url, json={"title": "Deploy to staging"}, headers=auth_headers)
    client.post(
        tasks_url, json={"title": "Review", "description": "check STAGING logs"}, headers=auth_headers
    )
    client.post(tasks_url, json={"title": "Unrelated"}, headers=auth_headers)

    page = client.get(tasks_url, params={"q": "staging"}, headers=auth_headers).json()
    assert page["total"] == 2


def test_sort_by_priority(client, auth_headers, tasks_url):
    for title, prio in [("mid", "medium"), ("low", "low"), ("high", "high")]:
        client.post(tasks_url, json={"title": title, "priority": prio}, headers=auth_headers)

    page = client.get(tasks_url, params={"sort": "-priority"}, headers=auth_headers).json()
    assert [t["title"] for t in page["items"]] == ["high", "mid", "low"]


def test_sort_by_due_date_puts_missing_dates_last(client, auth_headers, tasks_url):
    client.post(tasks_url, json={"title": "none"}, headers=auth_headers)
    client.post(tasks_url, json={"title": "later", "due_date": "2030-06-01"}, headers=auth_headers)
    client.post(tasks_url, json={"title": "sooner", "due_date": "2030-01-01"}, headers=auth_headers)

    page = client.get(tasks_url, params={"sort": "due_date"}, headers=auth_headers).json()
    assert [t["title"] for t in page["items"]] == ["sooner", "later", "none"]


def test_pagination(client, auth_headers, tasks_url):
    for i in range(25):
        client.post(tasks_url, json={"title": f"Task {i}"}, headers=auth_headers)

    first = client.get(tasks_url, params={"limit": 10}, headers=auth_headers).json()
    assert first["total"] == 25
    assert len(first["items"]) == 10

    last = client.get(tasks_url, params={"limit": 10, "offset": 20}, headers=auth_headers).json()
    assert len(last["items"]) == 5

    assert client.get(tasks_url, params={"limit": 500}, headers=auth_headers).status_code == 422


def test_task_ids_are_scoped_to_their_project(client, auth_headers, tasks_url):
    tid = client.post(tasks_url, json={"title": "Mine"}, headers=auth_headers).json()["id"]
    other_pid = client.post("/api/v1/projects", json={"name": "Other"}, headers=auth_headers).json()["id"]
    resp = client.get(f"/api/v1/projects/{other_pid}/tasks/{tid}", headers=auth_headers)
    assert resp.status_code == 404
