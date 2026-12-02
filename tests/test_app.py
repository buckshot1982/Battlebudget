def test_dashboard_requires_login(client):
    r = client.get("/dashboard")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_register_login_dashboard(client):
    client.post("/register", data={"username": "jason", "password": "password123"})
    r = client.post("/login", data={"username": "jason", "password": "password123"}, follow_redirects=True)
    assert r.status_code == 200
    assert b"Upcoming paydays" in r.data
