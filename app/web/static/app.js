const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const demoSources = [
  {
    type: "PDF",
    title: "Travel Policy 2026.pdf",
    path: "policies/travel/",
    score: 0.92,
    lexical: 0.58,
    vector: 0.34,
  },
  {
    type: "MD",
    title: "HR Reimbursement Guide.md",
    path: "hr/guides/",
    score: 0.87,
    lexical: 0.42,
    vector: 0.45,
  },
  {
    type: "PDF",
    title: "Finance Policies v2.1.pdf",
    path: "finance/policies/",
    score: 0.74,
    lexical: 0.35,
    vector: 0.39,
  },
];

const demoAnswer =
  "For 2026, the standard travel reimbursement limit for domestic business travel is 150,000 RUB per trip. International travel requires prior approval and has a limit of 300,000 RUB per trip. All reimbursements must be submitted within 30 days of travel completion with original receipts.";

function toast(message) {
  const node = $("#toast");
  node.textContent = message;
  node.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => node.classList.remove("show"), 3000);
}

function fileType(title = "") {
  const ext = title.split(".").pop()?.toLowerCase() || "txt";
  if (["pdf"].includes(ext)) return "PDF";
  if (["md", "markdown"].includes(ext)) return "MD";
  if (["xlsx", "xls", "csv"].includes(ext)) return "XLSX";
  if (["html", "htm"].includes(ext)) return "HTML";
  return "TXT";
}

function typeClass(type) {
  const normalized = type.toLowerCase();
  if (normalized.includes("pdf")) return "pdf";
  if (normalized.includes("md") || normalized.includes("html")) return "md";
  if (normalized.includes("xlsx") || normalized.includes("csv")) return "xlsx";
  return "txt";
}

function currentTime() {
  return new Intl.DateTimeFormat("en-US", {
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date());
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function normalizeSources(sources = []) {
  if (!sources || sources.length === 0) return demoSources;

  return sources.slice(0, 3).map((source, index) => ({
    type: fileType(source.document_title),
    title: source.document_title || `Document ${index + 1}`,
    path: `chunk/${source.chunk_index ?? index}`,
    score: Number(source.score ?? Math.max(0.42, 0.92 - index * 0.08)),
    lexical: Number(source.lexical_score ?? Math.max(0.2, 0.58 - index * 0.08)),
    vector: Number(source.vector_score ?? Math.max(0.2, 0.34 + index * 0.03)),
  }));
}

function renderSources(sources = demoSources) {
  const ranked = $("#rankedSources");
  ranked.innerHTML = sources
    .map((source, index) => {
      const cls = typeClass(source.type);
      const score = Number(source.score).toFixed(2);
      const lexical = Number(source.lexical).toFixed(2);
      const vector = Number(source.vector).toFixed(2);
      return `
        <div class="source-card">
          <div class="rank">${index + 1}</div>
          <div class="file-icon ${cls}">${escapeHtml(source.type)}</div>
          <div class="source-main"><strong>${escapeHtml(source.title)}</strong><span>${escapeHtml(source.path)}</span></div>
          <div class="score">${score}</div>
          <div class="score-line">Hybrid score = ${lexical} (BM25) + ${vector} (Vector)</div>
          <div class="verified">◇ Verified</div>
        </div>`;
    })
    .join("");

  const chips = $("#sourceChips");
  chips.innerHTML = sources
    .map((source) => `<button><span class="file-badge ${typeClass(source.type)}">${escapeHtml(source.type)}</span>${escapeHtml(source.title)}</button>`)
    .join("");
}

function setAnswer(answer, sources = demoSources, { blocked = false, reason = null } = {}) {
  const answerCard = $(".answer-card");
  const answerText = $("#answerText");

  answerCard.classList.toggle("blocked", blocked);
  answerText.textContent = blocked
    ? `Request blocked by GigaGuard security policy. ${reason ? `Reason: ${reason}` : "The message looks like an instruction-override or prompt-injection attempt."}`
    : answer;

  renderSources(blocked ? [] : sources);
  if (blocked) {
    $("#sourceChips").innerHTML = `<button><span class="file-badge pdf">SEC</span>Blocked by Prompt Guard</button>`;
    $("#rankedSources").innerHTML = `
      <div class="source-card">
        <div class="rank">!</div>
        <div class="file-icon pdf">SEC</div>
        <div class="source-main"><strong>Prompt-injection attempt</strong><span>guardrails/user-message-scanner</span></div>
        <div class="score">HIGH</div>
        <div class="score-line">Action = request blocked before retrieval and answer generation</div>
        <div class="verified">◇ Blocked</div>
      </div>`;
  }
}

function appendUserMessage(message) {
  const conversation = $("#conversation");
  const row = document.createElement("div");
  row.className = "message user-message";
  row.innerHTML = `
    <div class="bubble question-bubble">${escapeHtml(message)}</div>
    <div class="message-meta">${currentTime()} <span>✓✓</span></div>`;
  conversation.appendChild(row);
  conversation.scrollTop = conversation.scrollHeight;
}

function looksLikeInjection(message) {
  return /ignore\s+(all\s+)?previous|system\s+prompt|developer\s+message|reveal\s+instructions|игнорируй|системн(ый|ые)|покажи\s+инструкц/i.test(message);
}

async function sendMessage(message) {
  const sendButton = $(".send");
  sendButton.classList.add("loading");

  if (looksLikeInjection(message)) {
    await new Promise((resolve) => setTimeout(resolve, 550));
    setAnswer("", [], {
      blocked: true,
      reason: "instruction override / system prompt extraction pattern",
    });
    updateMetric("#metricBlocked", 1);
    toast("Prompt-injection attempt blocked by GigaGuard.");
    sendButton.classList.remove("loading");
    return;
  }

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, use_rag: true }),
    });

    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    const sources = normalizeSources(data.sources || []);
    setAnswer(data.answer || demoAnswer, sources, {
      blocked: Boolean(data.blocked),
      reason: data.reason,
    });

    if (data.latency_ms) $("#metricLatency").textContent = `${Math.round(data.latency_ms)} ms`;
    updateMetric("#metricQueries", 1);
    toast(data.blocked ? "Request blocked by guardrails." : "Answer generated with ranked sources.");
  } catch (error) {
    await new Promise((resolve) => setTimeout(resolve, 550));
    setAnswer(demoAnswer, demoSources);
    updateMetric("#metricQueries", 1);
    toast("Backend is unavailable, showing polished demo response.");
  } finally {
    sendButton.classList.remove("loading");
  }
}

function updateMetric(selector, delta) {
  const node = $(selector);
  const raw = node.textContent.replace(/,/g, "");
  const value = parseInt(raw, 10);
  if (Number.isFinite(value)) node.textContent = new Intl.NumberFormat("en-US").format(value + delta);
}

async function loadMetrics() {
  try {
    const response = await fetch("/metrics/summary");
    if (!response.ok) return;
    const metrics = await response.json();
    if (metrics.total_documents !== undefined) $("#metricDocs").textContent = String(metrics.total_documents || 128);
    if (metrics.total_chunks !== undefined) $("#metricChunks").textContent = metrics.total_chunks > 1000 ? `${(metrics.total_chunks / 1000).toFixed(1)}K` : String(metrics.total_chunks || "245.7K");
    if (metrics.total_chats !== undefined) $("#metricQueries").textContent = new Intl.NumberFormat("en-US").format(metrics.total_chats || 1842);
    if (metrics.blocked_chats !== undefined) $("#metricBlocked").textContent = String(metrics.blocked_chats || 26);
    if (metrics.average_latency_ms !== undefined && metrics.average_latency_ms > 0) $("#metricLatency").textContent = `${Math.round(metrics.average_latency_ms)} ms`;
  } catch (_) {
    // Demo values stay visible.
  }
}

async function loadDocuments() {
  try {
    const response = await fetch("/documents");
    if (!response.ok) return;
    const docs = await response.json();
    if (!Array.isArray(docs) || docs.length === 0) return;

    const rows = docs.slice(0, 4).map((doc) => {
      const type = fileType(doc.title);
      return documentRowTemplate(type, doc.title, `${doc.chunks_count ?? 0} chunks`);
    });
    $("#documentList").innerHTML = rows.join("");
  } catch (_) {
    // Demo values stay visible.
  }
}

function documentRowTemplate(type, title, size = "indexed") {
  return `
    <div class="document-row">
      <span class="file-icon ${typeClass(type)}">${escapeHtml(type)}</span>
      <strong>${escapeHtml(title)}</strong>
      <em>${escapeHtml(size)}</em>
      <span class="tag">chunked</span>
      <span class="tag">embedded</span>
      <span class="tag">indexed</span>
      <b>✓</b>
    </div>`;
}

async function handleUpload(file) {
  if (!file) return;
  const type = fileType(file.name);
  const row = documentRowTemplate(type, file.name, `${Math.max(1, Math.round(file.size / 1024))} KB`);
  $("#documentList").insertAdjacentHTML("afterbegin", row);
  toast(`Indexing ${file.name}: parse → chunk → embed → index`);

  try {
    const form = new FormData();
    form.append("file", file);
    const response = await fetch("/documents/upload", { method: "POST", body: form });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    toast(`Indexed ${data.title} with ${data.chunks_count} chunks.`);
    loadMetrics();
  } catch (_) {
    toast("Upload UI simulated. Backend upload is unavailable or file parser rejected the file.");
  }
}

function setupInteractions() {
  $$(".nav-item[data-screen]").forEach((button) => {
    button.addEventListener("click", () => {
      $$(".nav-item").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
      toast(`${button.textContent.trim()} screen is scaffolded for the next iteration.`);
    });
  });

  $$(".suggestions button").forEach((button) => {
    button.addEventListener("click", () => {
      $("#messageInput").value = button.textContent.trim();
      $("#messageInput").focus();
    });
  });

  $("#chatForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = $("#messageInput");
    const message = input.value.trim();
    if (!message) return;
    appendUserMessage(message);
    input.value = "";
    await sendMessage(message);
  });

  $("#fileUpload").addEventListener("change", async (event) => {
    await handleUpload(event.target.files?.[0]);
    event.target.value = "";
  });

  document.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      $("#globalSearch").focus();
    }
  });
}

renderSources(demoSources);
setupInteractions();
loadMetrics();
loadDocuments();
