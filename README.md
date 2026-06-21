# minidrive

A minimal "Google Drive" clone — MVP scope. Flask + SQLite backend, server-rendered UI,
session-based login, folders, file upload/download, per-user storage quota, and search.

## Features

- Register / log in / log out (passwords hashed with Werkzeug, sessions via Flask-Login)
- Create nested folders, navigate with breadcrumbs
- Upload one or more files (drag-and-drop or button), download, delete
- Per-user 100 MB storage quota with a live usage meter; uploads that would exceed it are rejected
- Search your files by name
- Deleting a folder cascades to its subfolders and files (DB rows + the files on disk)
- Every file/folder route checks ownership — users can't read or delete each other's stuff
- 15 pytest tests covering auth, ownership isolation, upload/download/delete, cascading delete, and quota enforcement

## Setup

```bash
cd minidrive
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python3 app.py
# -> http://127.0.0.1:5000
```

First run creates `minidrive.db` (SQLite) and an `uploads/` folder automatically.

## Run the tests

```bash
python3 -m pytest tests/ -v
```

## Project structure

```
minidrive/
├── app.py            # Flask app factory, template filters
├── config.py          # Config + TestConfig
├── models.py           # User, Folder, File (SQLAlchemy)
├── auth.py             # Blueprint: register / login / logout
├── drive.py             # Blueprint: folders, upload, download, delete, search
├── templates/            # Jinja2 (base, login, register, dashboard, search)
├── static/css/style.css   # All styling, no framework
├── static/js/app.js        # Upload trigger, drag-and-drop, new-folder dialog
├── uploads/                # File bytes live here, named by UUID
├── tests/                   # pytest suite + fixtures
└── requirements.txt
```

## How files are stored

Each uploaded file is saved to disk under `uploads/` with a random UUID filename
(extension preserved). The original filename, size, mimetype, owner, and folder are
tracked in the `File` table. This keeps the filesystem layer dumb and avoids filename
collisions or path-traversal concerns — folder hierarchy is virtual (just `parent_id`
pointers in the `Folder` table), not real nested directories on disk.

## Known MVP limitations / what's next

- Single SQLite file and local disk storage — fine for one server, not for horizontal
  scaling. Swap `UPLOAD_FOLDER` writes for S3/Cloudinary and the DB for Postgres to grow up.
- No file sharing, no public links, no "move file between folders" (only delete/re-upload).
- No trash/recycle bin — deletes are immediate and permanent.
- No file previews or thumbnails.
- No password reset flow (no email sending configured).
- No virus/content scanning on upload.
- `SECRET_KEY` defaults to a dev value — set the `SECRET_KEY` env var before deploying.
