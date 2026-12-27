const form = document.querySelector("#chat-form");
const input = document.querySelector("#question");
const sendButton = document.querySelector("#send-button");
const messages = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const chatPanel = document.querySelector("#chat-panel");
const evaluationPanel = document.querySelector("#evaluation-panel");
const history = [];
let evaluationLoaded = false;

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

function appendMessage(role, text, response = null) {
  const node = document.createElement("article");
  node.className = `message ${role}`;
  const label = role === "user" ? "You" : "FinBase Assistant";
  const sources = response?.sources?.length
    ? `<div class="sources"><div class="sources-title">SOURCES · ${response.sources.length}</div>${response.sources.map((source) =>
      `<div class="source-item">${escapeHtml(source.citation)} <span class="source-score">${Math.round(source.score * 100)}% match</span></div>`
    ).join("")}</div>`
    : "";
  const meta = response
    ? `<div class="answer-meta">Confidence ${Math.round(response.confidence * 100)}% · retrieval ${response.retrieval_ms} ms${response.cached ? " · cached" : ""}</div>`
    : "";
  node.innerHTML = `<div class="avatar">${role === "user" ? "Y" : "F"}</div><div class="message-body"><div class="message-label">${label}</div><div class="message-text">${escapeHtml(text)}</div>${sources}${meta}</div>`;
  messages.append(node);
  node.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return node.querySelector(".message-text");
}

async function submitQuestion(question) {
  const query = question.trim();
  if (!query || sendButton.disabled) return;
  welcome.classList.add("hidden");
  appendMessage("user", query);
  history.push({ role: "user", content: query });
  input.value = "";
  input.style.height = "auto";
  sendButton.disabled = true;
  const answerElement = appendMessage("assistant", "");
  try {
    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, history: history.slice(0, -1) }),
    });
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.detail || "The support request failed.");
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let finalResponse = null;
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";
      for (const rawEvent of events) {
        const line = rawEvent.split("\n").find((entry) => entry.startsWith("data: "));
        if (!line || line === "data: [DONE]") continue;
        const event = JSON.parse(line.slice(6));
        if (event.type === "token") answerElement.textContent += event.text;
        if (event.type === "metadata") finalResponse = event.response;
      }
    }
    if (finalResponse) {
      answerElement.parentElement.insertAdjacentHTML("beforeend", `
        ${finalResponse.sources.length ? `<div class="sources"><div class="sources-title">SOURCES · ${finalResponse.sources.length}</div>${finalResponse.sources.map((source) =>
          `<div class="source-item">${escapeHtml(source.citation)} <span class="source-score">${Math.round(source.score * 100)}% match</span></div>`
        ).join("")}</div>` : ""}
        <div class="answer-meta">Confidence ${Math.round(finalResponse.confidence * 100)}% · retrieval ${finalResponse.retrieval_ms} ms${finalResponse.cached ? " · cached" : ""}</div>
      `);
    }
    history.push({ role: "assistant", content: answerElement.textContent });
  } catch (error) {
    answerElement.textContent = `Sorry, I couldn't complete that request. ${error.message}`;
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  submitQuestion(input.value);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 120)}px`;
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => submitQuestion(button.dataset.query));
});

document.querySelector("#new-chat").addEventListener("click", () => {
  messages.replaceChildren();
  history.length = 0;
  welcome.classList.remove("hidden");
  chatPanel.classList.remove("hidden");
  evaluationPanel.classList.add("hidden");
  document.querySelector("#evaluation-toggle").textContent = "RAG evaluation";
  input.focus();
});

async function loadEvaluation() {
  const note = document.querySelector("#evaluation-note");
  note.textContent = "Running the curated question set…";
  try {
    const response = await fetch("/api/evaluation");
    if (!response.ok) throw new Error("Evaluation request failed");
    const report = await response.json();
    const metrics = [
      ["retrieval_recall_at_3", "Retrieval recall @3"],
      ["mean_reciprocal_rank", "Mean reciprocal rank"],
      ["citation_source_accuracy", "Source accuracy"],
      ["answer_expected_term_accuracy", "Expected-term accuracy"],
      ["groundedness_rate", "Groundedness proxy"],
    ];
    document.querySelector("#metric-cards").innerHTML = metrics.map(([key, label]) =>
      `<div class="metric-card"><div class="metric-value">${Math.round(report[key] * 100)}%</div><div class="metric-label">${label}</div></div>`
    ).join("");
    document.querySelector("#evaluation-cases").innerHTML = report.cases.map((item) => `
      <tr>
        <td>${escapeHtml(item.question)}</td>
        <td>${escapeHtml(item.expected_source || "Out of scope")}</td>
        <td class="${(item.source_recalled_at_3 ?? item.correct_abstention) ? "check-yes" : "check-no"}">${item.expected_source ? (item.source_recalled_at_3 ? "Source found" : "Not found") : (item.correct_abstention ? "Abstained" : "Should abstain")}</td>
        <td>${item.answer_expected_terms_total ? `${item.answer_expected_terms_found}/${item.answer_expected_terms_total}` : "N/A"}</td>
      </tr>
    `).join("");
    note.textContent = `${report.evaluation_count} questions · ${report.evaluation_latency_ms} ms · ${report.metrics_note}`;
    evaluationLoaded = true;
  } catch (error) {
    note.textContent = `Could not load evaluation: ${error.message}`;
  }
}

function showEvaluation() {
  const showingEvaluation = !evaluationPanel.classList.contains("hidden");
  chatPanel.classList.toggle("hidden", !showingEvaluation);
  evaluationPanel.classList.toggle("hidden", showingEvaluation);
  document.querySelector("#evaluation-toggle").textContent = showingEvaluation ? "Back to chat" : "RAG evaluation";
  if (!showingEvaluation && !evaluationLoaded) loadEvaluation();
}

document.querySelector("#evaluation-toggle").addEventListener("click", showEvaluation);
document.querySelector("#evaluation-refresh").addEventListener("click", loadEvaluation);
