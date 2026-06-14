// Frontend: upload images/PDFs, render returned Markdown, allow downloads.

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("fileInput");
const browseBtn = document.getElementById("browseBtn");
const results = document.getElementById("results");
const toolbar = document.getElementById("toolbar");
const downloadAllBtn = document.getElementById("downloadAllBtn");
const clearBtn = document.getElementById("clearBtn");
const cardTemplate = document.getElementById("cardTemplate");

// Tracks successful extractions for the "Download all" action.
const extracted = []; // { name, markdown }

// --- Upload triggers -------------------------------------------------------
browseBtn.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("click", (e) => {
  if (e.target === browseBtn) return;
  fileInput.click();
});
fileInput.addEventListener("change", () => {
  if (fileInput.files.length) handleFiles([...fileInput.files]);
  fileInput.value = "";
});

["dragenter", "dragover"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("drag");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag");
  })
);
dropzone.addEventListener("drop", (e) => {
  const files = [...(e.dataTransfer?.files || [])];
  if (files.length) handleFiles(files);
});

clearBtn.addEventListener("click", () => {
  results.innerHTML = "";
  extracted.length = 0;
  toolbar.hidden = true;
});

downloadAllBtn.addEventListener("click", async () => {
  for (const item of extracted) {
    downloadMd(item.name, item.markdown);
    await new Promise((r) => setTimeout(r, 250)); // avoid browser blocking rapid downloads
  }
});

// --- Core flow -------------------------------------------------------------
async function handleFiles(files) {
  toolbar.hidden = false;

  // Build a pending card per file so the user sees immediate feedback.
  const cards = files.map((f) => makeCard(f.name));

  const form = new FormData();
  files.forEach((f) => form.append("files", f));

  let data;
  try {
    const resp = await fetch("/api/extract", { method: "POST", body: form });
    if (!resp.ok) throw new Error(`Server returned ${resp.status}`);
    data = await resp.json();
  } catch (err) {
    cards.forEach((card) => setError(card, `Request failed: ${err.message}`));
    return;
  }

  data.results.forEach((res, i) => {
    const card = cards[i];
    if (!card) return;
    if (res.error) {
      setError(card, res.error);
    } else {
      setSuccess(card, res.markdown, res.download_name || `${res.filename}.md`);
      extracted.push({ name: res.download_name || `${res.filename}.md`, markdown: res.markdown });
    }
  });
}

// --- Card helpers ----------------------------------------------------------
function makeCard(name) {
  const node = cardTemplate.content.cloneNode(true);
  const card = node.querySelector(".card");
  card.querySelector(".card-name").textContent = name;
  const status = card.querySelector(".card-status");
  status.className = "card-status busy";
  status.innerHTML = '<span class="spinner"></span>Extracting…';
  card.querySelector(".card-body").hidden = true;

  // Tab switching.
  const tabs = card.querySelectorAll(".tab");
  tabs.forEach((tab) =>
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const view = tab.dataset.view;
      card.querySelector(".view.rendered").hidden = view !== "rendered";
      card.querySelector(".view.raw").hidden = view !== "raw";
    })
  );

  results.appendChild(node);
  return card;
}

function setSuccess(card, markdown, downloadName) {
  const status = card.querySelector(".card-status");
  status.className = "card-status ok";
  status.textContent = "Done";
  card.querySelector(".card-body").hidden = false;

  card.querySelector(".view.rendered").innerHTML = marked.parse(markdown);
  card.querySelector(".view.raw code").textContent = markdown;

  const dl = card.querySelector(".dl");
  dl.addEventListener("click", () => downloadMd(downloadName, markdown));
}

function setError(card, message) {
  const status = card.querySelector(".card-status");
  status.className = "card-status err";
  status.textContent = "Failed";
  card.querySelector(".card-body").hidden = false;
  card.querySelector(".tabs").hidden = true;
  card.querySelector(".view.rendered").hidden = true;
  card.querySelector(".view.raw").hidden = true;
  const err = card.querySelector(".error");
  err.hidden = false;
  err.textContent = message;
}

function downloadMd(name, markdown) {
  const blob = new Blob([markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name.endsWith(".md") ? name : `${name}.md`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
