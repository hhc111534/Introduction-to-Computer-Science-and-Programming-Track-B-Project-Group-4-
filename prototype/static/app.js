var reader = document.getElementById("reader");
var panel = document.getElementById("panel");
var termEl = document.getElementById("term");
var statusEl = document.getElementById("status");
var bodyEl = document.getElementById("body");
var metaEl = document.getElementById("meta");
var modeEl = document.getElementById("mode");
var modeFootEl = document.getElementById("mode-foot");
var settingsEl = document.getElementById("settings");
var keyInput = document.getElementById("key-input");
var modelInput = document.getElementById("model-input");
var baseInput = document.getElementById("base-input");
var settingsMsg = document.getElementById("settings-msg");
var saveBtn = document.getElementById("settings-save");
var stage = document.querySelector(".stage");
var lastRequest = null;
var mode = "mock";

var LABELS = {
  definition: "定义",
  in_this_paper: "本文含义",
  role: "在本文中的作用",
  background: "通用背景（补充知识）",
  limitations: "不确定之处"
};

function setPanelOpen(open) {
  panel.hidden = !open;
  stage.classList.toggle("with-panel", open);
}

function escapeHtml(value) {
  var text = String(value);
  var chars = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  var result = "";
  for (var i = 0; i < text.length; i++) {
    var ch = text.charAt(i);
    if (chars[ch]) {
      result = result + chars[ch];
    } else {
      result = result + ch;
    }
  }
  return result;
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function highlight(text, term) {
  var safe = escapeHtml(text);
  if (!term) {
    return safe;
  }
  var pattern = new RegExp(escapeRegExp(escapeHtml(term)), "g");
  return safe.replace(pattern, "<mark>$&</mark>");
}

function openPanel(term) {
  setPanelOpen(true);
  termEl.textContent = term;
  statusEl.textContent = "";
  statusEl.className = "badge";
  metaEl.textContent = "";
}

function showLoading() {
  statusEl.textContent = "检索中…";
  statusEl.className = "badge";
  bodyEl.innerHTML = '<div class="skeleton"><span></span><span></span><span></span></div>'
    + '<p class="empty" style="margin-top:12px">正在原文中检索证据，并请求模型生成解释…</p>';
}

function renderError(code, message) {
  statusEl.textContent = "失败";
  statusEl.className = "badge err";
  var html = '<div class="error-box">'
    + "<p>" + escapeHtml(message) + "</p>"
    + "<p><code>" + escapeHtml(code || "error") + "</code></p>";
  if (code === "missing_api_key" || code === "invalid_api_key") {
    html = html + '<button class="retry" id="open-settings">配置密钥</button>';
  }
  html = html + '<button class="retry" id="retry">重试</button></div>';
  bodyEl.innerHTML = html;
  var retry = document.getElementById("retry");
  if (retry) {
    retry.addEventListener("click", function () {
      if (lastRequest) {
        runExplain(lastRequest);
      }
    });
  }
  var settingsLink = document.getElementById("open-settings");
  if (settingsLink) {
    settingsLink.addEventListener("click", openSettings);
  }
}

function renderResult(data, request) {
  var explanation = data.explanation;
  if (!explanation) {
    renderError("empty_result", "服务没有返回解释内容。");
    return;
  }
  var sufficient = data.status === "ok" && explanation.evidence_sufficient;
  statusEl.textContent = sufficient ? "有原文依据" : "证据不足";
  statusEl.className = sufficient ? "badge ok" : "badge warn";
  var cited = explanation.cited_evidence_ids || [];
  var html = "";
  var fields = ["definition", "in_this_paper", "role"];
  for (var i = 0; i < fields.length; i++) {
    var key = fields[i];
    var value = (explanation[key] || "").trim();
    if (value) {
      html = html + '<div class="block"><h3>' + LABELS[key] + "</h3><p>"
        + highlight(value, request.selectedText) + "</p></div>";
    }
  }
  if ((explanation.background || "").trim()) {
    html = html + '<div class="block"><h3>' + LABELS.background + '</h3><p class="muted">'
      + highlight(explanation.background, request.selectedText) + "</p></div>";
  }
  if (explanation.limitations && explanation.limitations.length) {
    html = html + '<div class="block"><h3>' + LABELS.limitations + "</h3><ul>";
    for (var j = 0; j < explanation.limitations.length; j++) {
      html = html + "<li>" + escapeHtml(explanation.limitations[j]) + "</li>";
    }
    html = html + "</ul></div>";
  }
  var evidence = data.evidence || [];
  if (evidence.length) {
    html = html + '<div class="block"><h3>原文证据（点击跳转）</h3></div>';
  }
  for (var k = 0; k < evidence.length; k++) {
    var item = evidence[k];
    var isCited = cited.indexOf(item.evidence_id) >= 0;
    html = html + '<div class="evidence" data-page="' + item.page + '">';
    html = html + '<div class="ev-head"><span class="ev-page">p.' + item.page + "</span>";
    if (item.section) {
      html = html + '<span class="ev-sec">' + escapeHtml(item.section) + "</span>";
    }
    if (isCited) {
      html = html + '<span class="ev-cited">引用</span>';
    }
    html = html + "</div>";
    html = html + '<div class="ev-text">' + highlight(item.text, request.selectedText) + "</div></div>";
  }
  bodyEl.innerHTML = html;
  metaEl.textContent = evidence.length + " 段证据 · " + cited.length + " 处引用";
}

async function runExplain(request) {
  lastRequest = request;
  openPanel(request.selectedText);
  showLoading();
  var payload = {
    document: reader.getPaperDocument(),
    selection: {
      document_id: request.location.documentId,
      block_id: request.location.blockId,
      selected_text: request.selectedText,
      start: request.location.start,
      end: request.location.end
    }
  };
  try {
    var response = await fetch("/api/explain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    var data = await response.json();
    if (!response.ok) {
      var error = data.error || {};
      renderError(error.code || ("http_" + response.status), error.message || "请求失败。");
      return;
    }
    if (data.status === "error") {
      var info = data.error || {};
      renderError(info.code || "error", info.message || "解释失败。");
      return;
    }
    renderResult(data, request);
  } catch (error) {
    console.error(error);
    renderError("network_error", "无法连接本地服务，请确认 server.py 正在运行。");
  }
}

function onSelectionAction(event) {
  var detail = event.detail || {};
  if (!detail.location || !detail.selectedText) {
    return;
  }
  runExplain({
    selectedText: detail.selectedText,
    location: detail.location,
    pageNumber: detail.location.pageNumber,
    contextText: detail.contextText || ""
  });
}

reader.addEventListener("paper-context", onSelectionAction);
reader.addEventListener("paper-translate", onSelectionAction);

reader.addEventListener("paper-pdf-loaded", function () {
  setPanelOpen(false);
  lastRequest = null;
});

document.getElementById("close").addEventListener("click", function () {
  setPanelOpen(false);
});

bodyEl.addEventListener("click", function (event) {
  var card = event.target.closest(".evidence");
  if (card) {
    reader.goToPage(Number(card.getAttribute("data-page")));
  }
});

document.addEventListener("keydown", function (event) {
  if (event.key !== "Escape") {
    return;
  }
  if (!settingsEl.hidden) {
    closeSettings();
  } else {
    setPanelOpen(false);
  }
});

function setSettingsMessage(text, kind) {
  settingsMsg.textContent = text;
  if (kind) {
    settingsMsg.className = "modal-msg " + kind;
  } else {
    settingsMsg.className = "modal-msg";
  }
}

async function openSettings() {
  settingsEl.hidden = false;
  keyInput.value = "";
  resetClearButton();
  setSettingsMessage("正在读取当前配置…");
  try {
    var response = await fetch("/api/settings");
    var status = await response.json();
    modelInput.value = status.model || "deepseek-chat";
    baseInput.value = status.base_url || "https://api.deepseek.com";
    if (status.api_key_present) {
      setSettingsMessage("已保存密钥（不会显示明文）。输入新值可覆盖。", "ok");
    } else {
      setSettingsMessage("尚未配置密钥。");
    }
  } catch (error) {
    setSettingsMessage("无法读取配置，请确认本地服务在运行。", "err");
  }
  keyInput.focus();
}

function closeSettings() {
  settingsEl.hidden = true;
}

async function saveSettings() {
  var apiKey = keyInput.value.trim();
  if (!apiKey) {
    setSettingsMessage("请填写 API Key。", "err");
    return;
  }
  saveBtn.disabled = true;
  setSettingsMessage("正在保存…");
  try {
    var response = await fetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        api_key: apiKey,
        model: modelInput.value.trim(),
        base_url: baseInput.value.trim()
      })
    });
    var data = await response.json();
    if (!response.ok) {
      setSettingsMessage((data.error && data.error.message) || "保存失败。", "err");
      return;
    }
    keyInput.value = "";
    setSettingsMessage("已保存，立即生效。", "ok");
    await loadHealth();
  } catch (error) {
    setSettingsMessage("保存失败：无法连接本地服务。", "err");
  } finally {
    saveBtn.disabled = false;
  }
}

function resetClearButton() {
  var button = document.getElementById("key-clear");
  delete button.dataset.armed;
  button.textContent = "清除密钥";
}

async function clearSettings() {
  var button = document.getElementById("key-clear");
  if (!button.dataset.armed) {
    button.dataset.armed = "1";
    button.textContent = "确认清除？";
    setSettingsMessage("再次点击「确认清除？」才会删除。", "err");
    return;
  }
  resetClearButton();
  try {
    var response = await fetch("/api/settings", { method: "DELETE" });
    var data = await response.json();
    if (!response.ok) {
      setSettingsMessage((data.error && data.error.message) || "清除失败。", "err");
      return;
    }
    setSettingsMessage("已清除。", "ok");
    await loadHealth();
  } catch (error) {
    setSettingsMessage("清除失败：无法连接本地服务。", "err");
  }
}

document.getElementById("settings-btn").addEventListener("click", openSettings);
document.getElementById("settings-cancel").addEventListener("click", closeSettings);
document.getElementById("settings-save").addEventListener("click", saveSettings);
document.getElementById("key-clear").addEventListener("click", clearSettings);
keyInput.addEventListener("keydown", function (event) {
  if (event.key === "Enter") {
    saveSettings();
  }
});
settingsEl.addEventListener("mousedown", function (event) {
  if (event.target === settingsEl) {
    closeSettings();
  }
});

async function loadHealth() {
  try {
    var response = await fetch("/api/health");
    var data = await response.json();
    mode = data.mode;
    if (mode === "mock") {
      modeEl.textContent = "MOCK · 不调用模型";
      modeEl.className = "badge mock";
      modeFootEl.textContent = "离线演示";
    } else {
      modeEl.textContent = data.api_key_present ? "DeepSeek · 已配置" : "DeepSeek · 缺少密钥";
      modeEl.className = data.api_key_present ? "badge ok" : "badge warn";
      modeFootEl.textContent = data.api_key_present ? data.model : "点击右上角「设置」配置密钥";
    }
  } catch (error) {
    modeEl.textContent = "服务未连接";
    modeEl.className = "badge err";
  }
}

async function autoLoad() {
  var source = new URLSearchParams(location.search).get("pdf");
  if (!source) {
    return;
  }
  try {
    var response = await fetch(source);
    if (!response.ok) {
      return;
    }
    var blob = await response.blob();
    var name = source.split("/").pop() || "document.pdf";
    await reader.loadFile(new File([blob], name, { type: "application/pdf" }));
  } catch (error) {
    console.warn("Auto-load failed:", error);
  }
}

loadHealth();
autoLoad();
