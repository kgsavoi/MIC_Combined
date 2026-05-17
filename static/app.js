const uploadForm = document.querySelector("#upload-form");

if (uploadForm) {
  uploadForm.addEventListener("submit", () => {
    const submitButton = uploadForm.querySelector("#upload-submit");
    const indicator = uploadForm.querySelector("#processing-indicator");

    if (submitButton) {
      submitButton.textContent = submitButton.dataset.processingText || "Processing...";
      submitButton.disabled = true;
    }

    if (indicator) {
      indicator.hidden = false;
    }
  });
}
