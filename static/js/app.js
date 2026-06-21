document.addEventListener("DOMContentLoaded", () => {
  const uploadTrigger = document.getElementById("upload-trigger");
  const fileInput = document.getElementById("file-input");
  const uploadForm = document.getElementById("upload-form");
  const dropzone = document.getElementById("dropzone");

  if (uploadTrigger && fileInput) {
    uploadTrigger.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => {
      if (fileInput.files.length > 0) uploadForm.submit();
    });
  }

  if (dropzone && uploadForm && fileInput) {
    ["dragenter", "dragover"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.add("drag-active");
      })
    );
    ["dragleave", "drop"].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.remove("drag-active");
      })
    );
    dropzone.addEventListener("drop", (e) => {
      const dropped = e.dataTransfer.files;
      if (dropped.length > 0) {
        fileInput.files = dropped;
        uploadForm.submit();
      }
    });
  }

  const newFolderTrigger = document.getElementById("new-folder-trigger");
  const dialog = document.getElementById("new-folder-dialog");
  const cancelBtn = document.getElementById("cancel-new-folder");

  if (newFolderTrigger && dialog) {
    newFolderTrigger.addEventListener("click", () => dialog.showModal());
    cancelBtn.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    });
  }
});
