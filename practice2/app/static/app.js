const form = document.getElementById("encode-form");
const videoFile = document.getElementById("video-file");
const fileName = document.getElementById("file-name");
const codecField = document.getElementById("codec-field");
const modeInputs = document.querySelectorAll('input[name="mode"]');
const progress = document.getElementById("progress");
const status = document.getElementById("status");
const submitButton = document.getElementById("submit-button");
const preview = document.getElementById("preview");
const emptyState = document.getElementById("empty-state");
const renditionField = document.getElementById("rendition-field");
const renditionSelect = document.getElementById("rendition");
const downloadLink = document.getElementById("download-link");
const resultLabel = document.getElementById("result-label");

let objectUrls = [];

function selectedMode() {
  return document.querySelector('input[name="mode"]:checked').value;
}

function setMode() {
  codecField.hidden = selectedMode() === "ladder";
}

function clearResult() {
  objectUrls.forEach(URL.revokeObjectURL);
  objectUrls = [];
  preview.removeAttribute("src");
  preview.load();
  emptyState.hidden = false;
  renditionField.hidden = true;
  renditionSelect.replaceChildren();
  downloadLink.hidden = true;
  downloadLink.removeAttribute("href");
  resultLabel.textContent = "No output generated";
}

function setPlayback(url) {
  preview.src = url;
  preview.load();
  emptyState.hidden = true;
}

function showError(message) {
  status.textContent = message;
  status.classList.add("error");
}

videoFile.addEventListener("change", () => {
  fileName.textContent = videoFile.files[0]?.name || "No file selected";
});
modeInputs.forEach((input) => input.addEventListener("change", setMode));
setMode();

renditionSelect.addEventListener("change", () => {
  const rendition = renditionSelect.selectedOptions[0];
  setPlayback(rendition.value);
  status.textContent = `Previewing ${rendition.textContent}`;
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const file = videoFile.files[0];
  if (!file) {
    showError("Choose a video file first.");
    return;
  }

  clearResult();
  progress.value = 0;
  status.classList.remove("error");
  status.textContent = "Uploading video...";
  submitButton.disabled = true;
  const mode = selectedMode();
  const endpoint = mode === "ladder"
    ? "/video/ladder"
    : `/video/convert?codec=${encodeURIComponent(document.getElementById("codec").value)}`;
  const request = new XMLHttpRequest();
  request.open("POST", endpoint);
  request.responseType = "blob";
  request.upload.addEventListener("progress", (uploadEvent) => {
    if (!uploadEvent.lengthComputable) return;
    progress.value = Math.round(uploadEvent.loaded / uploadEvent.total * 100);
    status.textContent = `Uploading video... ${progress.value}%`;
  });
  request.upload.addEventListener("load", () => {
    progress.removeAttribute("value");
    status.textContent = "Upload complete. Encoding on the server...";
  });
  request.addEventListener("progress", (downloadEvent) => {
    if (!downloadEvent.lengthComputable || downloadEvent.total === 0) return;
    progress.value = 85 + Math.round(downloadEvent.loaded / downloadEvent.total * 15);
    status.textContent = "Receiving encoded output...";
  });
  request.addEventListener("load", async () => {
    submitButton.disabled = false;
    progress.value = 100;
    if (request.status < 200 || request.status >= 300) {
      const body = await request.response.text();
      try {
        const detail = JSON.parse(body).detail;
        showError(detail || "Encoding failed.");
      } catch {
        showError(body || `Encoding failed (${request.status}).`);
      }
      return;
    }

    try {
      const resultUrl = URL.createObjectURL(request.response);
      objectUrls.push(resultUrl);
      downloadLink.href = resultUrl;
      downloadLink.download = mode === "ladder"
        ? "encoding-ladder.zip"
        : request.getResponseHeader("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1]
          || "encoded-video";
      downloadLink.textContent = mode === "ladder" ? "Download ladder ZIP" : "Download video";
      downloadLink.hidden = false;

      if (mode === "ladder") {
        if (!window.JSZip) throw new Error("Could not load the ZIP reader.");
        const archive = await JSZip.loadAsync(request.response);
        const files = Object.values(archive.files)
          .filter((entry) => !entry.dir && entry.name.toLowerCase().endsWith(".mp4"))
          .sort((left, right) => Number(right.name.match(/(\d+)p/)?.[1]) - Number(left.name.match(/(\d+)p/)?.[1]));
        if (!files.length) throw new Error("The ladder archive contains no MP4 renditions.");

        for (const entry of files) {
          const blob = await entry.async("blob");
          const url = URL.createObjectURL(blob);
          objectUrls.push(url);
          renditionSelect.add(new Option(entry.name.split("/").pop(), url));
        }
        renditionField.hidden = false;
        renditionSelect.dispatchEvent(new Event("change"));
        resultLabel.textContent = `${files.length} ladder renditions ready`;
      } else {
        setPlayback(resultUrl);
        resultLabel.textContent = `Encoded with ${document.getElementById("codec").selectedOptions[0].textContent}`;
      }
      status.textContent = "Encoding complete. Press play to preview.";
    } catch (error) {
      showError(error.message || "Could not prepare the encoded output.");
    }
  });
  request.addEventListener("error", () => {
    submitButton.disabled = false;
    showError("Could not reach the API. Check that the P2 services are running.");
  });

  const body = new FormData();
  body.append("file", file);
  request.send(body);
});
