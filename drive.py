import os
import uuid

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from models import File, Folder, db

drive_bp = Blueprint("drive", __name__)


def get_breadcrumbs(folder):
    crumbs = []
    while folder:
        crumbs.insert(0, folder)
        folder = folder.parent
    return crumbs


def folder_or_404(folder_id):
    """Fetch a folder the current user owns, or abort."""
    if folder_id is None:
        return None
    folder = Folder.query.get_or_404(folder_id)
    if folder.owner_id != current_user.id:
        abort(403)
    return folder


def _go_to(folder_id):
    if folder_id:
        return redirect(url_for("drive.dashboard", folder_id=folder_id))
    return redirect(url_for("drive.dashboard"))


@drive_bp.route("/")
@drive_bp.route("/folder/<int:folder_id>")
@login_required
def dashboard(folder_id=None):
    current_folder = folder_or_404(folder_id)

    subfolders = (
        Folder.query.filter_by(owner_id=current_user.id, parent_id=folder_id)
        .order_by(Folder.name)
        .all()
    )
    files = (
        File.query.filter_by(owner_id=current_user.id, folder_id=folder_id)
        .order_by(File.original_name)
        .all()
    )

    return render_template(
        "dashboard.html",
        subfolders=subfolders,
        files=files,
        current_folder=current_folder,
        breadcrumbs=get_breadcrumbs(current_folder),
        used=current_user.storage_used(),
        limit=current_user.storage_limit,
    )


@drive_bp.route("/folder/create", methods=["POST"])
@login_required
def create_folder():
    name = request.form.get("name", "").strip()
    parent_id = request.form.get("parent_id") or None
    parent_id = int(parent_id) if parent_id else None

    if parent_id:
        folder_or_404(parent_id)

    if not name:
        flash("Folder name cannot be empty.", "error")
    else:
        db.session.add(Folder(name=name, owner_id=current_user.id, parent_id=parent_id))
        db.session.commit()
        flash(f'Folder "{name}" created.', "success")

    return _go_to(parent_id)


@drive_bp.route("/upload", methods=["POST"])
@login_required
def upload():
    folder_id = request.form.get("folder_id") or None
    folder_id = int(folder_id) if folder_id else None
    if folder_id:
        folder_or_404(folder_id)

    uploaded_files = request.files.getlist("files")
    if not uploaded_files or uploaded_files[0].filename == "":
        flash("No file selected.", "error")
        return _go_to(folder_id)

    saved_count = 0
    for f in uploaded_files:
        if f.filename == "":
            continue

        original_name = secure_filename(f.filename)
        if not original_name:
            continue

        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(0)

        if current_user.storage_used() + size > current_user.storage_limit:
            flash(f'Not enough storage left for "{original_name}".', "error")
            continue

        ext = os.path.splitext(original_name)[1]
        stored_name = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], stored_name)
        f.save(filepath)

        db.session.add(
            File(
                stored_name=stored_name,
                original_name=original_name,
                size=size,
                mimetype=f.mimetype,
                owner_id=current_user.id,
                folder_id=folder_id,
            )
        )
        saved_count += 1

    db.session.commit()
    if saved_count:
        flash(f"{saved_count} file(s) uploaded.", "success")

    return _go_to(folder_id)


@drive_bp.route("/download/<int:file_id>")
@login_required
def download(file_id):
    file_record = File.query.get_or_404(file_id)
    if file_record.owner_id != current_user.id:
        abort(403)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        file_record.stored_name,
        as_attachment=True,
        download_name=file_record.original_name,
    )


@drive_bp.route("/delete/file/<int:file_id>", methods=["POST"])
@login_required
def delete_file(file_id):
    file_record = File.query.get_or_404(file_id)
    if file_record.owner_id != current_user.id:
        abort(403)

    folder_id = file_record.folder_id
    filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], file_record.stored_name)
    if os.path.exists(filepath):
        os.remove(filepath)

    db.session.delete(file_record)
    db.session.commit()
    flash("File deleted.", "success")

    return _go_to(folder_id)


def _collect_files_recursive(folder):
    files = list(folder.files)
    for child in folder.children:
        files.extend(_collect_files_recursive(child))
    return files


@drive_bp.route("/delete/folder/<int:folder_id>", methods=["POST"])
@login_required
def delete_folder(folder_id):
    folder = folder_or_404(folder_id)
    parent_id = folder.parent_id

    for file_record in _collect_files_recursive(folder):
        filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], file_record.stored_name)
        if os.path.exists(filepath):
            os.remove(filepath)

    db.session.delete(folder)  # cascades to subfolders + files
    db.session.commit()
    flash("Folder deleted.", "success")

    return _go_to(parent_id)


@drive_bp.route("/search")
@login_required
def search():
    q = request.args.get("q", "").strip()
    results = []
    if q:
        results = (
            File.query.filter(
                File.owner_id == current_user.id, File.original_name.ilike(f"%{q}%")
            )
            .order_by(File.original_name)
            .all()
        )
    return render_template("search.html", results=results, query=q)
