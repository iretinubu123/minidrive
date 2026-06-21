import io


def test_create_folder(auth_client):
    resp = auth_client.post("/folder/create", data={"name": "Photos"}, follow_redirects=True)
    assert b"Photos" in resp.data


def test_create_folder_rejects_empty_name(auth_client):
    resp = auth_client.post("/folder/create", data={"name": ""}, follow_redirects=True)
    assert b"cannot be empty" in resp.data


def test_upload_and_list_file(auth_client):
    data = {"files": (io.BytesIO(b"hello world"), "note.txt"), "folder_id": ""}
    resp = auth_client.post(
        "/upload", data=data, content_type="multipart/form-data", follow_redirects=True
    )
    assert b"note.txt" in resp.data
    assert b"uploaded" in resp.data.lower()


def test_download_file_returns_original_content(auth_client, app):
    data = {"files": (io.BytesIO(b"hello world"), "note.txt"), "folder_id": ""}
    auth_client.post("/upload", data=data, content_type="multipart/form-data")

    from models import File

    with app.app_context():
        file_record = File.query.filter_by(original_name="note.txt").first()
        file_id = file_record.id

    resp = auth_client.get(f"/download/{file_id}")
    assert resp.status_code == 200
    assert resp.data == b"hello world"


def test_delete_file_removes_it_from_listing(auth_client, app):
    data = {"files": (io.BytesIO(b"data"), "todelete.txt"), "folder_id": ""}
    auth_client.post("/upload", data=data, content_type="multipart/form-data")

    from models import File

    with app.app_context():
        file_record = File.query.filter_by(original_name="todelete.txt").first()
        file_id = file_record.id

    resp = auth_client.post(f"/delete/file/{file_id}", follow_redirects=True)
    assert b"todelete.txt" not in resp.data
    assert b"deleted" in resp.data.lower()


def test_delete_folder_cascades_to_files(auth_client, app):
    auth_client.post("/folder/create", data={"name": "Temp"})

    from models import File, Folder

    with app.app_context():
        folder = Folder.query.filter_by(name="Temp").first()
        folder_id = folder.id

    data = {"files": (io.BytesIO(b"data"), "inside.txt"), "folder_id": str(folder_id)}
    auth_client.post("/upload", data=data, content_type="multipart/form-data")

    auth_client.post(f"/delete/folder/{folder_id}", follow_redirects=True)

    listing_resp = auth_client.get("/")
    assert b"Temp</a>" not in listing_resp.data

    with app.app_context():
        assert File.query.filter_by(original_name="inside.txt").first() is None


def test_search_finds_uploaded_file(auth_client):
    data = {"files": (io.BytesIO(b"data"), "report-final.txt"), "folder_id": ""}
    auth_client.post("/upload", data=data, content_type="multipart/form-data")

    resp = auth_client.get("/search?q=report")
    assert b"report-final.txt" in resp.data


def test_user_cannot_access_another_users_file(client, app):
    client.post(
        "/register",
        data={"username": "owner", "email": "owner@example.com", "password": "secret123"},
    )
    data = {"files": (io.BytesIO(b"secret"), "private.txt"), "folder_id": ""}
    client.post("/upload", data=data, content_type="multipart/form-data")

    from models import File

    with app.app_context():
        file_record = File.query.filter_by(original_name="private.txt").first()
        file_id = file_record.id

    client.get("/logout")

    client.post(
        "/register",
        data={"username": "intruder", "email": "intruder@example.com", "password": "secret123"},
    )
    resp = client.get(f"/download/{file_id}")
    assert resp.status_code == 403


def test_storage_limit_blocks_oversized_upload(auth_client, app):
    from models import User, db

    with app.app_context():
        user = User.query.filter_by(username="tester").first()
        user.storage_limit = 5
        db.session.commit()

    data = {"files": (io.BytesIO(b"this is more than five bytes"), "big.txt"), "folder_id": ""}
    resp = auth_client.post(
        "/upload", data=data, content_type="multipart/form-data", follow_redirects=True
    )
    assert b"Not enough storage" in resp.data
