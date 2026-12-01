/* Dashboard behavior: resilient requests, accessible feedback, and safe rendering. */
(function () {
  "use strict";
  const $ = (selector) => document.querySelector(selector);
  const input = $("#voiceInput");
  let preservedText = "";
  let transactionsCache = [];

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);
  }

  function toast(message, isError) {
    const region = $("#toastRegion");
    const item = document.createElement("div");
    item.className = "toast" + (isError ? " error" : "");
    item.textContent = message;
    region.appendChild(item);
    window.setTimeout(() => item.remove(), 4200);
  }

  async function request(url, options) {
    const config = Object.assign({ headers: { "Content-Type": "application/json" } }, options || {});
    let lastError;
    for (let attempt = 0; attempt < 3; attempt += 1) {
      const controller = new AbortController();
      const timer = window.setTimeout(() => controller.abort(), 9000);
      try {
        const response = await fetch(url, Object.assign({}, config, { signal: controller.signal }));
        window.clearTimeout(timer);
        const body = await response.json().catch(() => ({}));
        if (!response.ok) {
          const error = new Error(body.error || "That request couldn't be completed.");
          error.hint = body.hint || "";
          error.status = response.status;
          if (response.status < 500 && response.status !== 429) throw error;
          lastError = error;
        } else {
          return body;
        }
      } catch (error) {
        window.clearTimeout(timer);
        lastError = error;
        if (error.status && error.status < 500 && error.status !== 429) break;
      }
      if (attempt < 2) await new Promise((resolve) => window.setTimeout(resolve, 300 * (attempt + 1)));
    }
    if (input && preservedText) input.value = preservedText;
    const detail = lastError && lastError.hint ? " " + lastError.hint : "";
    throw new Error((lastError ? lastError.message : "The connection is taking a break.") + detail);
  }

  function formatMoney(amount) {
    return "₹" + Number(amount || 0).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  }

  function speak(message) {
    if ($("#speakToggle").checked && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(message));
    }
  }

  function showPreview(result) {
    const preview = $("#parsePreview");
    preview.classList.add("visible");
    if (!result.success) {
      preview.textContent = result.message;
      return;
    }
    preview.textContent = result.transactions.map((transaction) =>
      `${transaction.transaction_type === "income" ? "Income" : "Expense"} · ${formatMoney(transaction.amount)} · ${transaction.description} (${transaction.category})`
    ).join("  |  ");
  }

  async function submitVoice(event) {
    event.preventDefault();
    const text = input.value.trim();
    if (!text) {
      toast("Add a spoken or typed money note first.", true);
      input.focus();
      return;
    }
    preservedText = text;
    const button = $(".voice-form .primary-button");
    button.disabled = true;
    button.firstElementChild.textContent = "Listening closely…";
    try {
      const result = await request("/api/parse", { method: "POST", body: JSON.stringify({ text, auto_save: true }) });
      showPreview(result);
      if (!result.success) throw new Error(result.message);
      input.value = "";
      preservedText = "";
      toast(result.message);
      speak(result.message);
      await refreshDashboard();
    } catch (error) {
      showPreview({ success: false, message: error.message });
      toast(error.message, true);
    } finally {
      button.disabled = false;
      button.firstElementChild.textContent = "Add to my story";
    }
  }

  function renderRows(items) {
    const body = $("#transactionRows");
    $("#transactionCount").textContent = `${items.length} moment${items.length === 1 ? "" : "s"} captured`;
    if (!items.length) {
      body.innerHTML = '<tr><td class="empty-row" colspan="5">No entries yet. Your first little money note goes here ✨</td></tr>';
      return;
    }
    body.innerHTML = items.map((item) => {
      const income = item.transaction_type === "income";
      const dateLabel = new Date(item.transaction_date + "T12:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
      return `<tr>
        <td class="description-cell"><span class="type-icon ${income ? "income" : ""}">${income ? "↙" : "↗"}</span>${escapeHtml(item.description)}</td>
        <td><span class="category-tag">${escapeHtml(item.category)}</span></td>
        <td>${escapeHtml(dateLabel)}</td>
        <td class="amount ${income ? "income" : ""}">${income ? "+" : "−"}${escapeHtml(formatMoney(item.amount))}</td>
        <td><div class="row-actions"><button class="row-action" data-action="edit" data-id="${item.id}" aria-label="Edit ${escapeHtml(item.description)}">Edit</button><button class="row-action" data-action="delete" data-id="${item.id}" aria-label="Delete ${escapeHtml(item.description)}">Delete</button></div></td>
      </tr>`;
    }).join("");
  }

  async function refreshDashboard() {
    try {
      const filter = $("#typeFilter").value;
      const query = filter ? "?type=" + encodeURIComponent(filter) : "";
      const results = await Promise.all([
        request("/api/analytics/summary"),
        request("/api/analytics/categories"),
        request("/api/analytics/trends"),
        request("/api/transactions" + query),
      ]);
      $("#balanceValue").textContent = formatMoney(results[0].balance);
      $("#incomeValue").textContent = formatMoney(results[0].total_income);
      $("#expenseValue").textContent = formatMoney(results[0].total_expenses);
      transactionsCache = results[3].transactions;
      renderRows(transactionsCache);
      window.VoiceLedgerCharts.renderCharts(results[1].categories, results[2].trends);
    } catch (error) {
      toast(error.message, true);
    }
  }

  function openEditor(transaction) {
    $("#editId").value = transaction.id;
    $("#editAmount").value = transaction.amount;
    $("#editType").value = transaction.transaction_type;
    $("#editCategory").value = transaction.category;
    $("#editDescription").value = transaction.description;
    $("#editDate").value = transaction.transaction_date;
    $("#editDialog").showModal();
  }

  async function handleTableAction(event) {
    const button = event.target.closest("button[data-action]");
    if (!button) return;
    const transaction = transactionsCache.find((item) => item.id === Number(button.dataset.id));
    if (!transaction) return;
    if (button.dataset.action === "edit") {
      openEditor(transaction);
      return;
    }
    if (!window.confirm(`Remove “${transaction.description}” from your ledger?`)) return;
    try {
      await request(`/api/transactions/${transaction.id}`, { method: "DELETE" });
      toast("Transaction removed. Your ledger is up to date.");
      await refreshDashboard();
    } catch (error) {
      toast(error.message, true);
    }
  }

  async function saveEdit(event) {
    if (event.submitter && event.submitter.value === "cancel") return;
    event.preventDefault();
    const id = $("#editId").value;
    const payload = {
      amount: Number($("#editAmount").value),
      transaction_type: $("#editType").value,
      category: $("#editCategory").value.trim(),
      description: $("#editDescription").value.trim(),
      transaction_date: $("#editDate").value,
    };
    try {
      await request(`/api/transactions/${id}`, { method: "PUT", body: JSON.stringify(payload) });
      $("#editDialog").close();
      toast("Saved! Your money story has been updated.");
      await refreshDashboard();
    } catch (error) {
      toast(error.message, true);
    }
  }

  function setupSpeechRecognition() {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const button = $("#micButton");
    if (!Recognition) {
      button.title = "Voice recognition is not available in this browser. Wispr Flow works here too.";
      button.addEventListener("click", () => toast("Browser voice input is not available. You can dictate with Wispr Flow instead.", true));
      return;
    }
    const recognition = new Recognition();
    recognition.lang = navigator.language || "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onstart = () => { button.classList.add("listening"); button.setAttribute("aria-label", "Listening, click to stop"); };
    recognition.onend = () => { button.classList.remove("listening"); button.setAttribute("aria-label", "Start voice dictation"); };
    recognition.onerror = () => toast("I couldn't hear that. Try again or use Wispr Flow.", true);
    recognition.onresult = (event) => {
      let transcript = "";
      for (let index = event.resultIndex; index < event.results.length; index += 1) transcript += event.results[index][0].transcript;
      input.value = transcript;
      preservedText = transcript;
    };
    button.addEventListener("click", () => {
      if (button.classList.contains("listening")) recognition.stop();
      else recognition.start();
    });
  }

  $("#voiceForm").addEventListener("submit", submitVoice);
  $("#transactionRows").addEventListener("click", handleTableAction);
  $("#editForm").addEventListener("submit", saveEdit);
  $("#typeFilter").addEventListener("change", refreshDashboard);
  $("#refreshButton").addEventListener("click", refreshDashboard);
  document.querySelectorAll(".sample-chip").forEach((chip) => chip.addEventListener("click", () => {
    input.value = chip.dataset.sample;
    input.focus();
  }));
  $("#helpButton").addEventListener("click", () => {
    toast("Type naturally, dictate with your mic, or use Wispr Flow in this box. VoiceLedger parses and saves entries locally.");
  });
  $("#todayStamp").textContent = new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
  setupSpeechRecognition();
  refreshDashboard();
})();
