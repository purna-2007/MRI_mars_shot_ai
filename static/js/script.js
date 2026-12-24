(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const page = document.body.dataset.page;
  const latestAnalysisKey = "marsShotX.latestAnalysisId";
  const conversationKey = "marsShotX.conversation";

  const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);

  function showToast(message, kind = "info") {
    const region = $("#toastRegion");
    if (!region) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${kind}`;
    toast.textContent = message;
    region.append(toast);
    window.setTimeout(() => toast.remove(), 4200);
  }

  const menuToggle = $("#menuToggle");
  if (menuToggle) {
    menuToggle.addEventListener("click", () => {
      const sidebar = $("#sidebar");
      const expanded = menuToggle.getAttribute("aria-expanded") === "true";
      sidebar.classList.toggle("sidebar-open", !expanded);
      menuToggle.setAttribute("aria-expanded", String(!expanded));
    });
  }

  if (page === "analysis") initializeAnalysis();
  if (page === "history") initializeHistory();
  if (page === "assistant") initializeChat();
  if (page === "" && $("#fullReport")) initializeFullReport();

  function initializeAnalysis() {
    const input = $("#imageInput");
    const dropzone = $("#dropzone");
    const preview = $("#imagePreview");
    const analyzeButton = $("#analyzeButton");
    const errorBanner = $("#analysisError");
    const qualityResult = $("#qualityResult");
    let selectedFile = null;
    let previewUrl = null;
    if (sessionStorage.getItem(latestAnalysisKey)) {
      $("#previousAnalysisOption").hidden = false;
    }

    function setError(message) {
      errorBanner.textContent = message;
      errorBanner.hidden = !message;
    }

    function renderQuality(quality) {
      if (!quality) {
        qualityResult.hidden = true;
        qualityResult.innerHTML = "";
        return;
      }
      const statusLabels = {
        rejected: "QUALITY CHECK FAILED",
        warning: "QUALITY WARNING",
        passed_with_caution: "BASIC CHECKS PASSED · MRI TYPE NOT VERIFIED",
      };
      const panelClass = {
        rejected: "quality-rejected",
        warning: "quality-warning",
        passed_with_caution: "quality-caution",
      }[quality.status] || "quality-caution";
      const checkClass = {
        failed: "quality-check-failed",
        warning: "quality-check-warning",
        passed: "quality-check-passed",
        not_verified: "quality-check-unverified",
      };
      qualityResult.className = `quality-panel ${panelClass}`;
      qualityResult.innerHTML = `
        <strong>${escapeHtml(statusLabels[quality.status] || "IMAGE QUALITY SCREEN")}</strong>
        <div class="quality-check-list">${(quality.checks || []).map((check) => `
          <div class="quality-check ${checkClass[check.status] || "quality-check-unverified"}">
            <span>${escapeHtml(check.label)}</span><p>${escapeHtml(check.message)}</p>
          </div>`).join("")}</div>
        <p class="quality-notice">${escapeHtml(quality.notice || "This screen cannot confirm MRI modality or medical suitability.")}</p>`;
      qualityResult.hidden = false;
    }

    function resetResult() {
      $("#resultContent").hidden = true;
      $("#resultEmpty").hidden = false;
      $("#resultStatus").innerHTML = "<i></i> AWAITING IMAGE";
    }

    function setFile(file) {
      setError("");
      renderQuality(null);
      if (!file) return;
      const extension = file.name.split(".").pop().toLowerCase();
      if (!["jpg", "jpeg", "png"].includes(extension) ||
          !["image/jpeg", "image/png"].includes(file.type)) {
        setError("Unsupported file. Please choose a JPG, JPEG, or PNG image.");
        return;
      }
      if (file.size > 12 * 1024 * 1024) {
        setError("The image is larger than 12 MB. Choose a smaller image.");
        return;
      }
      selectedFile = file;
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = URL.createObjectURL(file);
      preview.src = previewUrl;
      preview.hidden = false;
      $("#uploadPlaceholder").hidden = true;
      $("#previewBadge").hidden = false;
      $("#fileMeta").hidden = false;
      $("#fileName").textContent = file.name;
      $("#fileSize").textContent = `${(file.size / 1024).toFixed(0)} KB`;
      analyzeButton.disabled = false;
      resetResult();
    }

    input.addEventListener("change", () => setFile(input.files[0]));
    ["dragenter", "dragover"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.add("dropzone-active");
      });
    });
    ["dragleave", "drop"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (event) => {
        event.preventDefault();
        dropzone.classList.remove("dropzone-active");
      });
    });
    dropzone.addEventListener("drop", (event) => setFile(event.dataTransfer.files[0]));
    $("#removeImage").addEventListener("click", () => {
      selectedFile = null;
      input.value = "";
      preview.removeAttribute("src");
      preview.hidden = true;
      $("#uploadPlaceholder").hidden = false;
      $("#previewBadge").hidden = true;
      $("#fileMeta").hidden = true;
      analyzeButton.disabled = true;
      resetResult();
      setError("");
      renderQuality(null);
    });

    analyzeButton.addEventListener("click", async () => {
      if (!selectedFile) return;
      const buttonLabel = $(".button-label", analyzeButton);
      analyzeButton.disabled = true;
      analyzeButton.classList.add("is-loading");
      buttonLabel.textContent = "Analyzing image…";
      $(".button-spinner", analyzeButton).hidden = false;
      setError("");
      $("#resultStatus").innerHTML = "<i></i> ANALYSIS IN PROGRESS";
      const body = new FormData();
      body.append("image", selectedFile);
      if ($("#includePreviousAnalysis").checked) {
        body.append("previous_analysis_id", sessionStorage.getItem(latestAnalysisKey));
      }
      try {
        const response = await fetch("/analyze", { method: "POST", body });
        const result = await response.json();
        if (result.image_quality) renderQuality(result.image_quality);
        if (!response.ok) throw new Error(result.error || "Analysis could not be completed.");
        sessionStorage.setItem(latestAnalysisKey, result.id);
        $("#includePreviousAnalysis").checked = false;
        renderAnalysis(result);
      } catch (error) {
        setError(error.message || "Unable to reach the analysis service. Try again.");
        $("#resultStatus").innerHTML = "<i></i> ANALYSIS FAILED";
      } finally {
        analyzeButton.disabled = false;
        analyzeButton.classList.remove("is-loading");
        buttonLabel.textContent = "Analyze MRI";
        $(".button-spinner", analyzeButton).hidden = true;
      }
    });

    function renderAnalysis(report) {
      $("#resultEmpty").hidden = true;
      $("#resultContent").hidden = false;
      $("#resultStatus").innerHTML = "<i></i> REVIEW COMPLETE";
      $("#predictedCategory").textContent = report.scan_summary.predicted_category;
      $("#predictionConfidence").textContent =
        `${report.scan_summary.model_confidence_percent.toFixed(2)}% model score`;
      $("#probabilityList").innerHTML = report.class_probabilities.map((item) => `
        <div class="probability-row">
          <div class="probability-label"><span>${escapeHtml(item.category)}</span><strong>${item.score_percent.toFixed(2)}%</strong></div>
          <div class="progress-track"><span style="width:${Math.min(100, item.score_percent)}%"></span></div>
        </div>`).join("");
      $("#quickFindings").innerHTML = `
        <div class="quick-report-title"><span>AI FINDINGS</span><span>${escapeHtml(report.scan_summary.analysis_timestamp.replace("T", " ").replace("+00:00", " UTC"))}</span></div>
        <p>${escapeHtml(report.ai_findings.summary)}</p>
        <div class="quick-report-generation ${report.report_generation.status === "generated" ? "generation-success" : "generation-fallback"}"><strong>${escapeHtml(report.report_generation.label)}</strong><span>${escapeHtml(report.report_generation.message)}</span></div>
        <div class="quick-report-limit">Not assessed by this model: tumor dimensions, exact location, grade, stage, tissue damage, or other abnormalities.</div>`;
      $("#fullReportLink").href = `/reports/${encodeURIComponent(report.id)}`;
      const heatmap = $("#heatmapSection");
      if (report.gradcam.available && report.gradcam.image_url) {
        $("#resultOriginal").src = report.image_url;
        $("#resultHeatmap").src = report.gradcam.image_url;
        heatmap.hidden = false;
      } else {
        heatmap.hidden = true;
      }
      $("#askAboutAnalysis").onclick = () => {
        sessionStorage.setItem(latestAnalysisKey, report.id);
        window.location.href = "/assistant";
      };
      document.querySelector(".result-card").scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  async function initializeHistory() {
    const list = $("#historyList");
    try {
      const response = await fetch("/history");
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Unable to load history.");
      $("#historyCount").textContent = `${data.records.length} RECORD${data.records.length === 1 ? "" : "S"}`;
      if (!data.records.length) {
        list.innerHTML = `<div class="empty-state"><span class="empty-symbol">◌</span><strong>No saved analyses</strong><p>When you analyze an image, its report will be saved here on this device.</p><a href="/analysis">Start an analysis →</a></div>`;
        return;
      }
      list.innerHTML = data.records.map((record) => `
        <article class="history-row">
          <img class="history-thumbnail" src="${escapeHtml(record.image_url)}" alt="Saved MRI scan preview" loading="lazy">
          <div class="history-primary"><strong>${escapeHtml(record.predicted_category)}</strong><small>${escapeHtml(record.filename)}</small></div>
          <div class="history-confidence"><strong>${record.confidence_percent.toFixed(2)}%</strong><small>model score</small></div>
          <time class="history-date">${escapeHtml(formatDate(record.created_at))}</time>
          <div class="history-actions">
            <a class="button button-secondary button-small" href="${escapeHtml(record.page_url)}">View report <span>→</span></a>
            <button class="icon-button history-chat" type="button" data-record-id="${escapeHtml(record.id)}" aria-label="Ask about this analysis">✳</button>
            <button class="icon-button history-delete" type="button" data-record-id="${escapeHtml(record.id)}" aria-label="Delete this analysis" title="Delete analysis">×</button>
          </div>
        </article>`).join("");
      $$(".history-chat", list).forEach((button) => button.addEventListener("click", () => {
        sessionStorage.setItem(latestAnalysisKey, button.dataset.recordId);
        window.location.href = "/assistant";
      }));
      $$(".history-delete", list).forEach((button) => button.addEventListener("click", async () => {
        if (!window.confirm("Delete this analysis and its uploaded images? This cannot be undone.")) return;
        button.disabled = true;
        try {
          const response = await fetch(`/history/${encodeURIComponent(button.dataset.recordId)}`, {
            method: "DELETE",
          });
          const result = await response.json();
          if (!response.ok) throw new Error(result.error || "Unable to delete this analysis.");
          const row = button.closest(".history-row");
          row.remove();
          const remaining = $$(".history-row", list).length;
          $("#historyCount").textContent = `${remaining} RECORD${remaining === 1 ? "" : "S"}`;
          if (sessionStorage.getItem(latestAnalysisKey) === button.dataset.recordId) {
            sessionStorage.removeItem(latestAnalysisKey);
          }
          showToast("Analysis deleted.", "success");
          if (!remaining) {
            list.innerHTML = `<div class="empty-state"><span class="empty-symbol">◌</span><strong>No saved analyses</strong><p>When you analyze an image, its report will be saved here on this device.</p><a href="/analysis">Start an analysis →</a></div>`;
          }
        } catch (error) {
          button.disabled = false;
          showToast(error.message || "Unable to delete this analysis.", "error");
        }
      }));
    } catch (error) {
      list.innerHTML = `<div class="error-banner">${escapeHtml(error.message)}</div>`;
    }
  }

  function formatDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return date.toLocaleString(undefined, {
      year: "numeric", month: "short", day: "numeric",
      hour: "2-digit", minute: "2-digit", timeZone: "UTC", timeZoneName: "short",
    });
  }

  async function initializeFullReport() {
    const container = $("#fullReport");
    try {
      const response = await fetch(`/report/${encodeURIComponent(container.dataset.recordId)}`);
      const report = await response.json();
      if (!response.ok) throw new Error(report.error || "Unable to load this report.");
      const summary = report.scan_summary;
      const quality = report.image_quality;
      const qualityStatuses = {
        rejected: "QUALITY CHECK FAILED",
        warning: "QUALITY WARNING",
        passed_with_caution: "BASIC CHECKS PASSED · MRI TYPE NOT VERIFIED",
      };
      const qualityClass = quality && quality.status === "warning"
        ? "quality-warning"
        : "quality-caution";
      const qualityMarkup = quality
        ? `<div class="quality-panel ${qualityClass}">
            <strong>${escapeHtml(qualityStatuses[quality.status] || "IMAGE QUALITY SCREEN")}</strong>
            <div class="quality-check-list">${(quality.checks || []).map((check) => `
              <div class="quality-check"><span>${escapeHtml(check.label)}</span><p>${escapeHtml(check.message)}</p></div>`).join("")}</div>
            <p class="quality-notice">${escapeHtml(quality.notice || "")}</p>
          </div>`
        : `<div class="quality-panel quality-caution"><strong>IMAGE QUALITY NOT RECORDED</strong><p>This saved report predates the image-quality screen.</p></div>`;
      container.innerHTML = `
        <section class="section-card report-summary">
          <div class="report-summary-top"><div><span class="eyebrow">A / SCAN SUMMARY</span><h2>${escapeHtml(summary.predicted_category)}</h2><p>${escapeHtml(formatDate(summary.analysis_timestamp))}</p></div><div class="report-score"><strong>${summary.model_confidence_percent.toFixed(2)}%</strong><span>model score · not clinical confidence</span></div></div>
          ${qualityMarkup}
          <div class="report-meta-grid"><div><small>BODY PART</small><strong>${escapeHtml(summary.body_part)}</strong></div><div><small>SCAN TYPE</small><strong>${escapeHtml(summary.scan_type)}</strong></div><div><small>IMAGE DIMENSIONS</small><strong>${escapeHtml(summary.image_dimensions)}</strong></div><div><small>UPLOADED FILE</small><strong>${escapeHtml(summary.filename)}</strong></div></div>
          <div class="report-image-pair"><figure><img src="${escapeHtml(report.image_url)}" alt="Uploaded MRI image"><figcaption>Original uploaded image</figcaption></figure>${report.gradcam.available ? `<figure><img src="${escapeHtml(report.gradcam.image_url)}" alt="Grad-CAM model influence visualization"><figcaption>Grad-CAM influence visualization</figcaption></figure>` : ""}</div>
          ${report.gradcam.available ? `<p class="heatmap-note">${escapeHtml(report.gradcam.explanation)}</p>` : ""}
          <div class="report-probabilities"><h3>Four-class model scores</h3><div class="probability-list">${report.class_probabilities.map((item) => `<div class="probability-row"><div class="probability-label"><span>${escapeHtml(item.category)}</span><strong>${item.score_percent.toFixed(2)}%</strong></div><div class="progress-track"><span style="width:${Math.min(100, item.score_percent)}%"></span></div></div>`).join("")}</div></div>
        </section>
        <aside class="report-safety-note"><strong>Safety note:</strong> This educational model output is not a diagnosis or clinical certainty. Tumor size, exact location, grade, stage, tissue damage, and other abnormalities are not assessed; a qualified radiologist must review the original scan.</aside>
        <section class="section-card report-sources"><div class="report-section-heading"><span class="report-index">↗</span><div><span class="eyebrow">CURATED REFERENCES</span><h2>Medical information sources</h2></div></div><p>These reputable sources support the general education in this report; they are not evidence about this uploaded image.</p><ul>${report.sources.map((source) => `<li><a href="${escapeHtml(source.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(source.title)}</a><span>${escapeHtml(source.organization)}</span></li>`).join("")}</ul></section>
        <div class="report-actions"><button class="button button-primary" id="reportAskAssistant">Ask about this result <span>→</span></button><a class="button button-secondary" href="/report/${encodeURIComponent(report.id)}/pdf" download>Download report as PDF <span>↓</span></a><button class="button button-quiet" id="printReport" type="button">Print report</button></div>`;
      $("#reportAskAssistant").addEventListener("click", () => {
        sessionStorage.setItem(latestAnalysisKey, report.id);
        window.location.href = "/assistant";
      });
      $("#printReport").addEventListener("click", () => window.print());
    } catch (error) {
      container.innerHTML = `<div class="error-banner">${escapeHtml(error.message)}</div>`;
    }
  }

  function initializeChat() {
    const form = $("#chatForm");
    const input = $("#chatInput");
    const messagesEl = $("#chatMessages");
    const typing = $("#typingIndicator");
    const sendButton = $("#sendChat");
    let messages = [];
    try {
      const saved = JSON.parse(sessionStorage.getItem(conversationKey) || "[]");
      if (Array.isArray(saved)) {
        messages = saved.filter((item) =>
          item && ["user", "assistant"].includes(item.role) &&
          typeof item.content === "string"
        ).slice(-20);
      }
    } catch (_error) {
      sessionStorage.removeItem(conversationKey);
    }

    const analysisId = sessionStorage.getItem(latestAnalysisKey);
    if (analysisId) {
      fetch(`/report/${encodeURIComponent(analysisId)}`)
        .then((response) => response.ok ? response.json() : null)
        .then((report) => {
          if (report) {
            $("#analysisContextChip").textContent = `Context: ${report.scan_summary.predicted_category}`;
          } else {
            sessionStorage.removeItem(latestAnalysisKey);
          }
        })
        .catch(() => {});
    }

    function renderMessages() {
      const welcome = $("#welcomeMessage");
      if (messages.length) {
        if (welcome) welcome.remove();
        messagesEl.innerHTML = "";
        messages.forEach((item) => appendMessage(item.role, item.content, false));
      } else if (!welcome) {
        messagesEl.innerHTML = `<div class="welcome-message" id="welcomeMessage"><span class="welcome-orb">✳</span><h2>How can I help you understand?</h2><p>I can explain general medical terms and the model's category in plain language. I can't diagnose or interpret the scan.</p><div class="prompt-suggestions"><button type="button" data-prompt="What does a glioma mean in simple language?">What is a glioma?</button><button type="button" data-prompt="What does the model's confidence score mean?">Explain the model score</button><button type="button" data-prompt="What should I ask my doctor about this result?">Questions for my doctor</button></div></div>`;
        bindSuggestions();
      }
    }

    function appendMessage(role, text, scroll = true) {
      const row = document.createElement("div");
      row.className = `message-row ${role === "user" ? "message-user" : "message-assistant"}`;
      const bubble = document.createElement("div");
      bubble.className = "message-bubble";
      const label = document.createElement("small");
      label.textContent = role === "user" ? "YOU" : "NEURO GUIDE";
      const content = document.createElement("p");
      content.textContent = text;
      bubble.append(label, content);
      row.append(bubble);
      messagesEl.append(row);
      if (scroll) messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function bindSuggestions() {
      $$(".prompt-suggestions button", messagesEl).forEach((button) => {
        button.addEventListener("click", () => {
          input.value = button.dataset.prompt;
          input.focus();
        });
      });
    }
    bindSuggestions();
    renderMessages();
    $("#clearChat").addEventListener("click", () => {
      messages = [];
      sessionStorage.removeItem(conversationKey);
      messagesEl.innerHTML = `<div class="welcome-message" id="welcomeMessage"><span class="welcome-orb">✳</span><h2>How can I help you understand?</h2><p>I can explain general medical terms and the model's category in plain language. I can't diagnose or interpret the scan.</p><div class="prompt-suggestions"><button type="button" data-prompt="What does a glioma mean in simple language?">What is a glioma?</button><button type="button" data-prompt="What does the model's confidence score mean?">Explain the model score</button><button type="button" data-prompt="What should I ask my doctor about this result?">Questions for my doctor</button></div></div>`;
      bindSuggestions();
      input.value = "";
    });

    input.addEventListener("input", () => {
      input.style.height = "auto";
      input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
    });
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        form.requestSubmit();
      }
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const question = input.value.trim();
      if (!question || sendButton.disabled) return;
      if ($("#welcomeMessage")) $("#welcomeMessage").remove();
      messages.push({ role: "user", content: question });
      messages = messages.slice(-20);
      appendMessage("user", question);
      sessionStorage.setItem(conversationKey, JSON.stringify(messages));
      input.value = "";
      input.style.height = "auto";
      sendButton.disabled = true;
      $(".button-spinner", sendButton).hidden = false;
      $("span", sendButton).hidden = true;
      typing.hidden = false;
      messagesEl.scrollTop = messagesEl.scrollHeight;
      try {
        const response = await fetch("/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            messages,
            analysis_id: sessionStorage.getItem(latestAnalysisKey),
          }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "The assistant could not reply.");
        messages.push({ role: "assistant", content: data.reply });
        messages = messages.slice(-20);
        sessionStorage.setItem(conversationKey, JSON.stringify(messages));
        appendMessage("assistant", data.reply);
      } catch (error) {
        appendMessage("assistant", error.message || "The assistant could not reply. Check your configuration and try again.");
        showToast(error.message || "Assistant request failed.", "warning");
      } finally {
        typing.hidden = true;
        sendButton.disabled = false;
        $(".button-spinner", sendButton).hidden = true;
        $("span", sendButton).hidden = false;
        input.focus();
      }
    });
  }
})();
