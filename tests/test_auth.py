def test_register_creates_user_and_logs_in(client):
    resp = client.post(
        "/register",
        data={"username": "alice", "email": "alice@example.com", "password": "secret123"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"My Drive" in resp.data or b"alice" in resp.data


def test_register_rejects_short_password(client):
    resp = client.post(
        "/register",
        data={"username": "bob", "email": "bob@example.com", "password": "123"},
        follow_redirects=True,
    )
    assert b"at least 6 characters" in resp.data


def test_register_rejects_duplicate_username(client):
    client.post(
        "/register",
        data={"username": "carol", "email": "carol@example.com", "password": "secret123"},
    )
    client.get("/logout")
    resp = client.post(
        "/register",
        data={"username": "carol", "email": "carol2@example.com", "password": "secret123"},
        follow_redirects=True,
    )
    assert b"already taken" in resp.data


def test_login_with_correct_credentials(client):
    client.post(
        "/register",
        data={"username": "dave", "email": "dave@example.com", "password": "secret123"},
    )
    client.get("/logout")
    resp = client.post(
        "/login", data={"username": "dave", "password": "secret123"}, follow_redirects=True
    )
    assert b"My Drive" in resp.data


def test_login_with_wrong_password_fails(client):
    client.post(
        "/register",
        data={"username": "erin", "email": "erin@example.com", "password": "secret123"},
    )
    client.get("/logout")
    resp = client.post(
        "/login", data={"username": "erin", "password": "wrongpass"}, follow_redirects=True
    )
    assert b"Invalid username or password" in resp.data


def test_dashboard_requires_login(client):
    resp = client.get("/", follow_redirects=True)
    assert b"Log in" in resp.data
