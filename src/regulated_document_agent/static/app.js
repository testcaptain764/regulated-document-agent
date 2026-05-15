const uploadForm = document.querySelector("#uploadForm");
const fileInput = document.querySelector("#documentFile");
const runSample = document.querySelector("#runSample");
const runHighRiskSample = document.querySelector("#runHighRiskSample");
const runSampleHero = document.querySelector("#runSampleHero");
const statusLine = document.querySelector("#statusLine");
const toast = document.querySelector("#toast");
const decisionBand = document.querySelector("#decisionBand");
const decisionLabel = document.querySelector("#decisionLabel");
const confidenceLabel = document.querySelector("#confidenceLabel");
const fieldGrid = document.querySelector("#fieldGrid");
const chunkList = document.querySelector("#chunkList");
const issueList = document.querySelector("#issueList");
const reviewList = document.querySelector("#reviewList");
const refreshReviews = document.querySelector("#refreshReviews");
const outcomePanel = document.querySelector(".outcome-panel");
const refreshMetrics = document.querySelector("#refreshMetrics");
const metricList = document.querySelector("#metricList");
const previousReviews = document.querySelector("#previousReviews");
const nextReviews = document.querySelector("#nextReviews");
const reviewPageStatus = document.querySelector("#reviewPageStatus");
const reviewPageSize = 10;
let reviewOffset = 0;

const fieldLabels = {
  document_type: "Document type",
  applicant_name: "Applicant",
  effective_date: "Effective date",
  expiry_date: "Expiry date",
  requested_amount: "Requested amount",
  jurisdiction: "Jurisdiction",
  risk_rating: "Risk rating",
  obligations: "Obligations",
};

function setStatus(message) {
  statusLine.textContent = message;
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(showToast.timeoutId);
  showToast.timeoutId = window.setTimeout(() => toast.classList.remove("visible"), 3600);
}

function setBusy(button, isBusy, busyText = "Working...") {
  if (!button) return;
  if (isBusy) {
    button.dataset.originalText = button.textContent;
    button.textContent = busyText;
    button.disabled = true;
  } else {
    button.textContent = button.dataset.originalText || button.textContent;
    button.disabled = false;
  }
}

function revealOutcome() {
  outcomePanel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function formatValue(value) {
  if (Array.isArray(value)) {
    return value.length ? value.join("; ") : "None captured";
  }
  if (typeof value === "number") {
    return new Intl.NumberFormat("en-CA", {
      style: "currency",
      currency: "CAD",
      maximumFractionDigits: 0,
    }).format(value);
  }
  return value || "Not captured";
}

function clearElement(element) {
  element.replaceChildren();
}

function appendTextElement(parent, tagName, text, className = "") {
  const element = document.createElement(tagName);
  if (className) element.className = className;
  element.textContent = text;
  parent.appendChild(element);
  return element;
}

function appendField(parent, label, value) {
  const field = document.createElement("div");
  field.className = "field";
  appendTextElement(field, "small", label);
  appendTextElement(field, "strong", formatValue(value));
  parent.appendChild(field);
}

function appendEmpty(parent, text) {
  appendTextElement(parent, "div", text, "empty");
}

async function requestJson(url, options = {}, timeoutMs = 15000) {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    if (!response.ok) {
      let detail = "Request failed.";
      try {
        const errorBody = await response.json();
        detail = errorBody.detail || detail;
      } catch {
        detail = response.statusText || detail;
      }
      throw new Error(detail);
    }
    return await response.json();
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("Request timed out. Check the server and try again.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

function renderResult(result) {
  const decision = result.decision || "needs_review";
  decisionBand.className = `decision-band ${decision}`;
  decisionLabel.textContent = decision.replace("_", " ");
  confidenceLabel.textContent = `${Math.round((result.confidence || 0) * 100)}% confidence`;

  clearElement(fieldGrid);
  Object.entries(result.extracted_fields || {}).forEach(([key, value]) => {
    appendField(fieldGrid, fieldLabels[key] || key, value);
  });

  const chunks = result.retrieved_context || [];
  clearElement(chunkList);
  if (chunks.length) {
    chunks.forEach((chunk) => {
      const article = document.createElement("article");
      article.className = "chunk";
      const header = document.createElement("header");
      appendTextElement(header, "span", chunk.chunk_id);
      appendTextElement(header, "span", `score ${chunk.score}`);
      article.appendChild(header);
      appendTextElement(article, "div", chunk.text);
      chunkList.appendChild(article);
    });
  } else {
    appendEmpty(chunkList, "No retrieved chunks returned for this endpoint.");
  }

  const issues = result.validation_issues || [];
  clearElement(issueList);
  if (issues.length) {
    issues.forEach((issue) => {
      const article = document.createElement("article");
      article.className = "issue";
      const header = document.createElement("header");
      appendTextElement(header, "span", issue.field);
      appendTextElement(header, "span", issue.severity);
      article.appendChild(header);
      appendTextElement(article, "div", issue.message);
      issueList.appendChild(article);
    });
  } else {
    appendEmpty(issueList, "No validation issues.");
  }
}

async function processSample(
  path = "/documents/process-sample",
  label = "bundled permit application sample",
  button = null
) {
  setBusy(button, true, "Running...");
  setStatus(`Running ${label}...`);
  showToast(`Running ${label}...`);
  try {
    const result = await requestJson(path, { method: "POST" }, 45000);
    renderResult(result);
    setStatus(`Processed sample document ${result.document_id}.`);
    showToast(`Workflow complete: ${result.decision.replace("_", " ")}.`);
    revealOutcome();
    await loadReviews();
  } finally {
    setBusy(button, false);
  }
}

async function processUpload(event) {
  event.preventDefault();
  if (!fileInput.files.length) {
    setStatus("Select a document before processing.");
    return;
  }

  const submitButton = uploadForm.querySelector('button[type="submit"]');
  setBusy(submitButton, true, "Processing...");
  setStatus(`Processing ${fileInput.files[0].name}...`);
  showToast(`Processing ${fileInput.files[0].name}...`);
  try {
    const formData = new FormData(uploadForm);
    const result = await requestJson("/documents/process", {
      method: "POST",
      body: formData,
    }, 45000);
    renderResult(result);
    setStatus(`Processed ${fileInput.files[0].name} as ${result.decision.replace("_", " ")}.`);
    showToast(`Upload complete: ${result.decision.replace("_", " ")}.`);
    revealOutcome();
    await loadReviews();
  } finally {
    setBusy(submitButton, false);
  }
}

function updateReviewPager(meta) {
  const start = meta.total ? meta.offset + 1 : 0;
  const end = Math.min(meta.offset + meta.limit, meta.total);
  reviewPageStatus.textContent = meta.total
    ? `Showing ${start}-${end} of ${meta.total} reviews.`
    : "No historical reviews yet.";
  previousReviews.disabled = meta.offset === 0;
  nextReviews.disabled = meta.offset + meta.limit >= meta.total;
}

async function loadReviews(offset = reviewOffset) {
  const page = await requestJson(`/reviews?limit=${reviewPageSize}&offset=${offset}`, {}, 10000);
  const reviews = Array.isArray(page) ? page : page.items;
  const meta = Array.isArray(page)
    ? { limit: reviews.length, offset: 0, total: reviews.length }
    : page;
  reviewOffset = meta.offset;
  updateReviewPager(meta);
  clearElement(reviewList);
  if (reviews.length) {
    reviews.forEach((review) => {
      const article = document.createElement("article");
      article.className = "review";
      const header = document.createElement("header");
      appendTextElement(header, "span", `Review #${review.review_id}`);
      appendTextElement(header, "span", review.status);
      article.appendChild(header);
      appendTextElement(article, "strong", review.document_id);
      appendTextElement(article, "div", review.reason);
      if (review.status === "pending") {
        const actions = document.createElement("div");
        actions.className = "review-actions";
        const approve = appendTextElement(actions, "button", "Approve", "button secondary compact");
        approve.type = "button";
        approve.addEventListener("click", () => updateReview(review.review_id, "approved"));
        const reject = appendTextElement(actions, "button", "Reject", "button secondary compact");
        reject.type = "button";
        reject.addEventListener("click", () => updateReview(review.review_id, "rejected"));
        article.appendChild(actions);
      }
      reviewList.appendChild(article);
    });
    setStatus(`Review queue refreshed with ${reviews.length} visible items.`);
  } else {
    appendEmpty(reviewList, "No documents are waiting for human review.");
    setStatus("Review queue refreshed. No documents are waiting for human review.");
  }
}

async function updateReview(reviewId, status) {
  await requestJson(`/reviews/${reviewId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      status,
      reviewer: "Thomas Serdioukov",
      notes: `Marked ${status} from the review queue.`,
    }),
  }, 10000);
  showToast(`Review ${status}.`);
  await loadReviews();
  await loadMetrics();
}

async function loadMetrics() {
  const [metrics, agentStatus] = await Promise.all([
    requestJson("/metrics", {}, 10000),
    requestJson("/agent/status", {}, 10000),
  ]);
  clearElement(metricList);
  const agentCard = document.createElement("article");
  agentCard.className = "metric-card";
  appendTextElement(agentCard, "strong", `Agent provider: ${agentStatus.provider}`);
  appendTextElement(
    agentCard,
    "div",
    agentStatus.provider === "openai"
      ? `Model: ${agentStatus.model}; key configured: ${agentStatus.api_key_configured ? "yes" : "no"}`
      : "Using local deterministic extraction."
  );
  metricList.appendChild(agentCard);

  const summary = document.createElement("article");
  summary.className = "metric-card";
  appendTextElement(summary, "strong", `Pending reviews: ${metrics.pending_reviews}`);
  appendTextElement(summary, "div", `Audit events: ${metrics.audit_events}`);
  metricList.appendChild(summary);

  metrics.decisions.forEach((item) => {
    const card = document.createElement("article");
    card.className = "metric-card";
    appendTextElement(card, "strong", `${item.decision}: ${item.count}`);
    appendTextElement(card, "div", `Average confidence: ${Math.round((item.avg_confidence || 0) * 100)}%`);
    metricList.appendChild(card);
  });

  metrics.prompt_versions.forEach((prompt) => {
    const card = document.createElement("article");
    card.className = "metric-card";
    appendTextElement(card, "strong", `${prompt.prompt_key} ${prompt.version}`);
    appendTextElement(card, "div", `Status: ${prompt.status}`);
    metricList.appendChild(card);
  });
}

uploadForm.addEventListener("submit", (event) => {
  processUpload(event).catch((error) => setStatus(error.message));
});

runSample.addEventListener("click", () => {
  processSample("/documents/process-sample", "bundled permit application sample", runSample).catch((error) => {
    setStatus(error.message);
    showToast(error.message);
  });
});

runHighRiskSample.addEventListener("click", () => {
  processSample(
    "/documents/process-high-risk-sample",
    "high-risk human review sample",
    runHighRiskSample
  ).catch((error) => {
    setStatus(error.message);
    showToast(error.message);
  });
});

runSampleHero.addEventListener("click", () => {
  document.querySelector("#workspace").scrollIntoView({ behavior: "smooth" });
  processSample("/documents/process-sample", "bundled permit application sample", runSampleHero).catch((error) => {
    setStatus(error.message);
    showToast(error.message);
  });
});

refreshReviews.addEventListener("click", () => {
  setBusy(refreshReviews, true, "Refreshing...");
  reviewOffset = 0;
  loadReviews(0)
    .then(() => showToast("Review queue refreshed."))
    .catch((error) => {
      setStatus(error.message);
      showToast(error.message);
    })
    .finally(() => setBusy(refreshReviews, false));
});

previousReviews.addEventListener("click", () => {
  const previousOffset = Math.max(0, reviewOffset - reviewPageSize);
  setBusy(previousReviews, true, "Loading...");
  loadReviews(previousOffset)
    .catch((error) => {
      setStatus(error.message);
      showToast(error.message);
    })
    .finally(() => setBusy(previousReviews, false));
});

nextReviews.addEventListener("click", () => {
  const nextOffset = reviewOffset + reviewPageSize;
  setBusy(nextReviews, true, "Loading...");
  loadReviews(nextOffset)
    .catch((error) => {
      setStatus(error.message);
      showToast(error.message);
    })
    .finally(() => setBusy(nextReviews, false));
});

refreshMetrics.addEventListener("click", () => {
  setBusy(refreshMetrics, true, "Refreshing...");
  loadMetrics()
    .then(() => showToast("Metrics refreshed."))
    .catch((error) => {
      setStatus(error.message);
      showToast(error.message);
    })
    .finally(() => setBusy(refreshMetrics, false));
});

loadReviews().catch(() => {
  clearElement(reviewList);
  appendEmpty(reviewList, "Review queue is not available yet.");
});

loadMetrics().catch(() => {
  clearElement(metricList);
  appendEmpty(metricList, "Metrics are not available yet.");
});
