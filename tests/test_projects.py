from datetime import date, timedelta


def test_project_crud(client, auth_headers):
    resp = client.post(
        "/api/v1/projects",
        json={"name": "Mobile app", "description": "v2 launch"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    pid = resp.json()["id"]

    assert len(client.get("/api/v1/projects", headers=auth_headers).json()) == 1

    resp = client.patch(f"/api/v1/projects/{pid}", json={"name": "Mobile app v2"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Mobile app v2"
    assert resp.json()["description"] == "v2 launch"  # untouched by partial update

    assert client.delete(f"/api/v1/projects/{pid}", headers=auth_headers).status_code == 204
    assert client.get(f"/api/v1/projects/{pid}", headers=auth_headers).status_code == 404


def test_project_name_cannot_be_set_to_null(client, auth_headers, project_id):
    resp = client.patch(f"/api/v1/projects/{project_id}", json={"name": None}, headers=auth_headers)
    assert resp.status_code == 422


def test_users_cannot_see_each_others_projects(client, make_user, project_id):
    other = make_user("eve@example.com")
    assert client.get("/api/v1/projects", headers=other).json() == []
    assert client.get(f"/api/v1/projects/{project_id}", headers=other).status_code == 404
    assert client.delete(f"/api/v1/projects/{project_id}", headers=other).status_code == 404
    resp = client.post(f"/api/v1/projects/{project_id}/tasks", json={"title": "x"}, headers=other)
    assert resp.status_code == 404


def test_tasks_unreachable_after_project_deleted(client, auth_headers, project_id):
    client.post(f"/api/v1/projects/{project_id}/tasks", json={"title": "a"}, headers=auth_headers)
    client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    resp = client.get(f"/api/v1/projects/{project_id}/tasks", headers=auth_headers)
    assert resp.status_code == 404


def test_project_stats(client, auth_headers, project_id):
    url = f"/api/v1/projects/{project_id}/tasks"
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    client.post(url, json={"title": "Done", "status": "done", "due_date": yesterday}, headers=auth_headers)
    client.post(url, json={"title": "Late", "due_date": yesterday}, headers=auth_headers)
    client.post(url, json={"title": "Doing", "status": "in_progress"}, headers=auth_headers)
    client.post(url, json={"title": "Later"}, headers=auth_headers)

    stats = client.get(f"/api/v1/projects/{project_id}/stats", headers=auth_headers).json()
    assert stats["total"] == 4
    assert stats["by_status"] == {"todo": 2, "in_progress": 1, "done": 1}
    assert stats["overdue"] == 1  # finished tasks are never overdue
    assert stats["completion_rate"] == 0.25


def test_stats_for_empty_project(client, auth_headers, project_id):
    stats = client.get(f"/api/v1/projects/{project_id}/stats", headers=auth_headers).json()
    assert stats["total"] == 0
    assert stats["completion_rate"] == 0.0
