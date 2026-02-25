/**
 * LLM Navigator - V1 MVP Renderer
 * Hardware scan, compatibility, config preview, run model
 */

const $ = (sel, el = document) => el.querySelector(sel);
const $$ = (sel, el = document) => el.querySelectorAll(sel);

const api = window.llmNavigator;
let hardwareData = null;
let recommendations = null;
let selectedModel = null;
let generatedConfig = null;

function showError(container, msg) {
  const err = $(`.error-msg`, container) || document.createElement("div");
  err.className = "error-msg";
  err.textContent = msg;
  if (!err.parentNode) container.appendChild(err);
}

function clearError(container) {
  const err = $(`.error-msg`, container);
  if (err) err.remove();
}

async function runHardwareScan() {
  const section = $("#section-scan");
  const btn = $("#btn-scan");
  const out = $("#hw-output");
  clearError(section);

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Scanning...';

  try {
    const data = await api.detectHardware();
    if (data.error) throw new Error(data.error);
    hardwareData = data;
    out.innerHTML = renderHardwareSummary(data);
    $("#btn-recommend").disabled = false;
  } catch (e) {
    showError(section, e.message || "Hardware detection failed");
    out.innerHTML = "";
  } finally {
    btn.disabled = false;
    btn.textContent = "Scan Hardware";
  }
}

function renderHardwareSummary(data) {
  const g = data.gpu || {};
  const r = data.rocm || {};
  const s = data.system || {};

  const rocmBadge = r.available ? '<span class="badge badge-success">Available</span>' : '<span class="badge badge-warning">Not detected</span>';

  return `
    <div class="grid-2">
      <div>
        <h3 style="margin:0 0 12px">GPU</h3>
        <div class="hw-row"><span class="hw-label">Model</span><span class="hw-value">${g.model || "Unknown"}</span></div>
        <div class="hw-row"><span class="hw-label">VRAM</span><span class="hw-value">${g.vram_gb ? g.vram_gb + " GB" : "N/A"}</span></div>
        <div class="hw-row"><span class="hw-label">ROCm</span><span>${rocmBadge}</span></div>
      </div>
      <div>
        <h3 style="margin:0 0 12px">System</h3>
        <div class="hw-row"><span class="hw-label">CPU</span><span class="hw-value">${s.cpu_model || "N/A"}</span></div>
        <div class="hw-row"><span class="hw-label">Cores / Threads</span><span class="hw-value">${s.cpu_cores || "?"} / ${s.cpu_threads || "?"}</span></div>
        <div class="hw-row"><span class="hw-label">RAM</span><span class="hw-value">${s.ram_gb ? s.ram_gb + " GB" : "N/A"}</span></div>
      </div>
    </div>
  `;
}

async function runRecommendations() {
  if (!hardwareData) return;
  const section = $("#section-recommend");
  const btn = $("#btn-recommend");
  const out = $("#rec-output");
  clearError(section);

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Computing...';

  try {
    const data = await api.getRecommendations(hardwareData);
    if (Array.isArray(data)) {
      recommendations = data;
      out.innerHTML = renderRecommendations(data);
    } else if (data.error) {
      throw new Error(data.error);
    } else {
      throw new Error("Invalid response");
    }
  } catch (e) {
    showError(section, e.message || "Recommendation failed");
    out.innerHTML = "";
  } finally {
    btn.disabled = false;
    btn.textContent = "Get Recommendations";
  }
}

function renderRecommendations(recs) {
  return recs.map((r, i) => {
    const s = r.suitability || {};
    const badge = s.score >= 80 ? "badge-success" : s.score >= 50 ? "badge-warning" : "badge-error";
    const verifiedBadge = r.verified_on_amd ? '<span class="badge badge-amd">Verified on AMD</span>' : "";
    return `
      <div class="model-card" data-idx="${i}">
        <h3>${r.name}</h3>
        <div class="meta">${r.precision} · ${r.size_gb} GB · VRAM min ${r.vram_min_gb} GB</div>
        <div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:6px;align-items:center">
          <span class="badge ${badge}">Score: ${s.score}</span>
          ${verifiedBadge}
          ${s.feasibility === "no" ? '<span class="badge badge-error">Not feasible</span>' : ""}
        </div>
      </div>
    `;
  }).join("");
}

function bindModelCards() {
  $$(".model-card").forEach((el) => {
    el.onclick = () => {
      $$(".model-card").forEach((c) => c.classList.remove("selected"));
      el.classList.add("selected");
      const idx = parseInt(el.dataset.idx, 10);
      selectedModel = recommendations ? recommendations[idx] : null;
      if (selectedModel) {
        $("#btn-config").disabled = false;
      }
    };
  });
}

async function generateConfig() {
  if (!selectedModel) return;
  const section = $("#section-config");
  const btn = $("#btn-config");
  const out = $("#config-output");
  clearError(section);

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Generating...';

  try {
    const data = await api.generateConfig(selectedModel);
    if (data.error) throw new Error(data.error);
    generatedConfig = data;
    out.innerHTML = renderConfig(data);
    $("#btn-run").disabled = false;
  } catch (e) {
    showError(section, e.message || "Config generation failed");
    out.innerHTML = "";
  } finally {
    btn.disabled = false;
    btn.textContent = "Generate Config";
  }
}

function renderConfig(cfg) {
  const hfLink = cfg.hf_download_url
    ? `<div class="hw-row"><span class="hw-label">Download model</span><span class="hw-value"><a href="${cfg.hf_download_url}" target="_blank" rel="noopener" style="color:var(--accent)">Hugging Face → ${escapeHtml(cfg.model)}</a></span></div>`
    : "";
  return `
    <div class="hw-row"><span class="hw-label">Model</span><span class="hw-value">${escapeHtml(cfg.model)}</span></div>
    ${hfLink}
    <div class="hw-row"><span class="hw-label">Runtime</span><span class="hw-value">${escapeHtml(cfg.runtime)}</span></div>
    <div class="hw-row"><span class="hw-label">Precision</span><span class="hw-value">${cfg.precision}</span></div>
    <div class="hw-row"><span class="hw-label">Est. VRAM</span><span class="hw-value">${cfg.estimated_vram_gb}</span></div>
    <div class="hw-row"><span class="hw-label">Launch command</span><span class="hw-value" style="font-size:0.85rem">${escapeHtml(cfg.launch_command)}</span></div>
    <p style="margin:12px 0 0;font-size:0.8rem;color:var(--text-muted)">Place llama.cpp (main.exe) and the .gguf model file in the scripts folder, then run the script.${cfg.hf_download_url ? " For Hugging Face models, download the .gguf file and rename it to match the script." : ""}</p>
    <h3 style="margin:16px 0 8px">Shell script</h3>
    <pre class="config-block">${escapeHtml(cfg.shell_script_content || "")}</pre>
  `;
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s;
  return div.innerHTML;
}

async function runModel() {
  const section = $("#section-run");
  const log = $("#log-output");
  clearError(section);

  if (!generatedConfig) {
    log.textContent = "Generate config first (step 3). Select a model and click Generate Config.";
    return;
  }

  const scriptName = generatedConfig.script_name || `run_${selectedModel?.id || "model"}.bat`;
  const content = generatedConfig.shell_script_content || "";

  log.textContent = "Writing script and launching...\n\n";

  let scriptPath;
  try {
    scriptPath = await api.writeScript(scriptName, content);
    log.textContent += `Script saved: ${scriptPath}\n`;
  } catch (e) {
    log.textContent += `Failed to write script: ${e.message}\n`;
    return;
  }

  log.textContent += "Running script. Ensure llama.cpp (main.exe) and the .gguf model file are in the scripts folder.\n\n";

  api.onShellOutput((data) => {
    log.textContent += data;
    log.scrollTop = log.scrollHeight;
  });

  try {
    const scriptsDir = await api.getScriptsDir();
    const result = await api.runShell(scriptPath, scriptsDir);
    log.textContent += `\n[Exit code: ${result.code}]\n`;
  } catch (e) {
    log.textContent += `\nError: ${e.message}\n`;
  }
}

async function checkExaStatus() {
  const out = $("#exa-output");
  out.innerHTML = '<span class="spinner"></span> Checking...';
  try {
    const { configured } = await api.exaStatus();
    out.innerHTML = configured
      ? '<span class="badge badge-success">Exa configured</span> — You can search for models.'
      : '<span class="badge badge-warning">Exa not configured</span> — Add EXA_API_KEY to .env (see .env.example)';
    $("#btn-exa-search").disabled = !configured;
  } catch (e) {
    out.innerHTML = `<span class="error-msg">${e.message}</span>`;
  }
}

async function sendChat() {
  const input = $("#chat-input");
  const btn = $("#btn-chat-send");
  const messages = $("#chat-messages");
  const query = (input.value || "").trim();
  if (!query) return;

  const userEl = document.createElement("div");
  userEl.className = "chat-msg chat-msg-user";
  userEl.textContent = query;
  messages.appendChild(userEl);

  input.value = "";
  btn.disabled = true;
  btn.textContent = "Thinking...";

  const assistantEl = document.createElement("div");
  assistantEl.className = "chat-msg chat-msg-assistant";
  assistantEl.innerHTML = '<span class="spinner"></span>';
  messages.appendChild(assistantEl);
  messages.scrollTop = messages.scrollHeight;

  try {
    const data = await api.chatAsk(query);
    if (data.error) {
      assistantEl.innerHTML = `<span class="error-msg">${escapeHtml(data.error)}</span>`;
    } else {
      assistantEl.innerHTML = escapeHtml(data.answer || "No response.");
      if (data.sources && data.sources.length) {
        const sources = document.createElement("div");
        sources.className = "chat-sources";
        sources.innerHTML = "<small>Sources: " + data.sources.slice(0, 3).map((s) => `<a href="${s.url}" target="_blank" rel="noopener">${escapeHtml(s.title || s.url)}</a>`).join(", ") + "</small>";
        assistantEl.appendChild(sources);
      }
    }
  } catch (e) {
    assistantEl.innerHTML = `<span class="error-msg">${escapeHtml(e.message)}</span>`;
  }
  btn.disabled = false;
  btn.textContent = "Send";
  messages.scrollTop = messages.scrollHeight;
}

async function runExaSearch() {
  const out = $("#exa-output");
  out.innerHTML = '<span class="spinner"></span> Searching...';
  try {
    const data = await api.exaSearch("AMD ROCm compatible LLM models quantized GGUF");
    const results = data.results || [];
    const err = data.error;
    if (err) {
      out.innerHTML = `<span class="error-msg">${escapeHtml(err)}</span>`;
    } else if (results.length) {
      out.innerHTML = results.map((r) => `<div class="model-card" style="cursor:default"><h3>${escapeHtml(r.title)}</h3><a href="${r.url}" target="_blank" rel="noopener" style="font-size:0.8rem;color:var(--accent)">${escapeHtml(r.url)}</a><p style="margin:8px 0 0;font-size:0.85rem;color:var(--text-muted)">${escapeHtml((r.text || "").slice(0, 200))}...</p></div>`).join("");
    } else {
      out.innerHTML = "No results. Try a different query or check your API key.";
    }
  } catch (e) {
    out.innerHTML = `<span class="error-msg">${escapeHtml(e.message)}</span>`;
  }
}

function init() {
  $("#btn-logout").onclick = () => api.authLogout();
  $("#btn-scan").onclick = runHardwareScan;
  $("#btn-recommend").onclick = () => runRecommendations().then(bindModelCards);
  $("#btn-config").onclick = generateConfig;
  $("#btn-run").onclick = runModel;
  $("#btn-exa-status").onclick = checkExaStatus;
  $("#btn-exa-search").onclick = runExaSearch;
  $("#btn-chat-send").onclick = sendChat;
  $("#chat-input").onkeydown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChat();
    }
  };

  $("#btn-recommend").disabled = true;
  $("#btn-config").disabled = true;
  $("#btn-run").disabled = true;
}

document.addEventListener("DOMContentLoaded", init);
