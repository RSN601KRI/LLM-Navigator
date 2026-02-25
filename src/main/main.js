const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");

// On Windows: when launched via llmnavigator:// URL (e.g. after Clerk sign-in redirect),
// the URL is passed as argv and Electron mistakes it for the app path. Strip it and
// inject the real app path so Electron loads correctly.
if (process.platform === "win32") {
  const urlIdx = process.argv.findIndex((a) => a.startsWith("llmnavigator://"));
  if (urlIdx !== -1) {
    process._protocolUrl = process.argv[urlIdx];
    process.argv.splice(urlIdx, 1);
    process.argv.splice(1, 0, path.join(__dirname, "..", ".."));
  }
}

let mainWindow;

const AUTH_URL = process.env.AUTH_URL || "http://localhost:3001";
const AUTH_CALLBACK_PORT = 38473;
let authCallbackServer = null;

function loadEnv() {
  const candidates = app.isPackaged
    ? [path.join(app.getPath("userData"), ".env")]
    : [
        path.join(__dirname, "..", "..", ".env"),
        path.join(process.cwd(), ".env"),
        path.join(app.getPath("userData"), ".env"),
      ];
  let text = "";
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      text = fs.readFileSync(p, "utf8");
      break;
    }
  }
  if (!text) return {};
  const out = {};
  for (const line of text.split(/\r?\n/)) {
    const m = line.match(/^\s*([^#=]+)=(.*)$/);
    if (m) {
      const k = m[1].trim();
      const v = m[2].trim().replace(/^["']|["']$/g, "");
      if (k) out[k] = v;
    }
  }
  return out;
}

async function exaSearch(query, limit = 8) {
  const env = loadEnv();
  const key = env.EXA_API_KEY || process.env.EXA_API_KEY;
  if (!key || key === "your-exa-api-key-here") {
    return { results: [], error: "EXA_API_KEY not set in .env" };
  }
  try {
    const res = await fetch("https://api.exa.ai/search", {
      method: "POST",
      headers: { "Content-Type": "application/json", "x-api-key": key },
      body: JSON.stringify({ query, numResults: limit, type: "auto" }),
    });
    if (!res.ok) {
      const err = await res.text();
      return { results: [], error: `API error ${res.status}: ${err.slice(0, 150)}` };
    }
    const data = await res.json();
    const raw = data.results || data.Results || [];
    const results = raw.map((r) => ({
      title: r.title || "",
      url: r.url || "",
      text: (r.text || r.snippet || r.summary || "").slice(0, 500),
    }));
    return { results, query, error: null };
  } catch (e) {
    return { results: [], error: e.message || String(e) };
  }
}

function getAuthTokenPath() {
  return path.join(app.getPath("userData"), "auth-token.json");
}

function loadAuthToken() {
  try {
    const p = getAuthTokenPath();
    if (fs.existsSync(p)) {
      const data = JSON.parse(fs.readFileSync(p, "utf8"));
      if (data.token && data.expiresAt > Date.now()) return data.token;
    }
  } catch (_) {}
  return null;
}

function saveAuthToken(token) {
  const p = getAuthTokenPath();
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify({
    token,
    expiresAt: Date.now() + 7 * 24 * 60 * 60 * 1000,
  }), "utf8");
}

function clearAuthToken() {
  try {
    const p = getAuthTokenPath();
    if (fs.existsSync(p)) fs.unlinkSync(p);
  } catch (_) {}
}

function getPythonPath() {
  const isDev = !app.isPackaged;
  if (isDev) {
    const venvPython = path.join(__dirname, "..", "..", "python", ".venv",
      process.platform === "win32" ? "Scripts" : "bin",
      process.platform === "win32" ? "python.exe" : "python");
    if (fs.existsSync(venvPython)) return venvPython;
    return process.platform === "win32" ? "python" : "python3";
  }
  const resourcesPath = process.resourcesPath;
  const pythonExe = path.join(resourcesPath, "python", "engine.exe");
  if (fs.existsSync(pythonExe)) return pythonExe;
  return process.platform === "win32" ? "python" : "python3";
}

function getEngineScriptPath() {
  const isDev = !app.isPackaged;
  if (isDev) {
    return path.join(__dirname, "..", "..", "python", "engine.py");
  }
  return path.join(process.resourcesPath, "python", "engine.py");
}

function runPython(action, arg = "") {
  return new Promise((resolve, reject) => {
    const python = getPythonPath();
    const scriptPath = getEngineScriptPath();
    const args = [scriptPath, action];
    if (arg) args.push(arg);

    const envPath = app.isPackaged
      ? path.join(app.getPath("userData"), ".env")
      : path.join(__dirname, "..", "..", ".env");
    const loadedEnv = loadEnv();
    const opts = {
      cwd: path.dirname(scriptPath),
      env: {
        ...process.env,
        PYTHONIOENCODING: "utf-8",
        EXA_ENV_PATH: envPath,
        ...(loadedEnv.HF_TOKEN && { HF_TOKEN: loadedEnv.HF_TOKEN }),
      },
    };
    if (process.platform === "win32") {
      opts.windowsHide = true;
    }

    const proc = spawn(python, args, opts);
    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (d) => { stdout += d.toString(); });
    proc.stderr.on("data", (d) => { stderr += d.toString(); });

    proc.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(stderr || `Exit code ${code}`));
        return;
      }
      try {
        const parsed = JSON.parse(stdout.trim());
        resolve(parsed);
      } catch {
        resolve({ raw: stdout.trim() });
      }
    });

    proc.on("error", (err) => reject(err));
  });
}

function createWindow(showAuth = false) {
  const hasToken = loadAuthToken();
  const initialFile = showAuth || !hasToken ? "auth.html" : "index.html";

  mainWindow = new BrowserWindow({
    width: 1000,
    height: 700,
    minWidth: 800,
    minHeight: 600,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, "preload.js"),
    },
    icon: fs.existsSync(path.join(__dirname, "..", "..", "assets", "icon.png"))
      ? path.join(__dirname, "..", "..", "assets", "icon.png")
      : undefined,
  });

  mainWindow.loadFile(path.join(__dirname, "..", "renderer", initialFile));
  mainWindow.on("closed", () => { mainWindow = null; });
}

function handleAuthToken(token) {
  if (!token) return false;
  saveAuthToken(token);
  if (mainWindow) {
    mainWindow.loadFile(path.join(__dirname, "..", "renderer", "index.html"));
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.focus();
  }
  return true;
}

function handleAuthUrl(url) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol === "llmnavigator:" && parsed.pathname === "//auth") {
      return handleAuthToken(parsed.searchParams.get("token"));
    }
  } catch (_) {}
  return false;
}

function startAuthCallbackServer() {
  if (authCallbackServer) return;
  authCallbackServer = http.createServer((req, res) => {
    const url = new URL(req.url || "/", `http://localhost:${AUTH_CALLBACK_PORT}`);
    if (url.pathname === "/callback" && url.searchParams.get("token")) {
      const token = url.searchParams.get("token");
      handleAuthToken(token);
      res.writeHead(200, { "Content-Type": "text/html" });
      res.end(`
        <!DOCTYPE html><html><head><title>Success</title></head><body style="font-family:sans-serif;padding:40px;text-align:center">
        <h1 style="color:#3fb950">Signed in successfully!</h1>
        <p>You can close this window and return to LLM Navigator.</p>
        <script>setTimeout(function(){window.close()},2000)</script>
        </body></html>
      `);
    } else {
      res.writeHead(404);
      res.end("Not found");
    }
  });
  authCallbackServer.listen(AUTH_CALLBACK_PORT, "127.0.0.1", () => {});
  authCallbackServer.on("error", () => { authCallbackServer = null; });
}

function stopAuthCallbackServer() {
  if (authCallbackServer) {
    authCallbackServer.close();
    authCallbackServer = null;
  }
}

app.whenReady().then(() => {
  // Single-instance lock: on Windows/Linux, when user clicks llmnavigator:// while app
  // is running, OS launches a second instance. We take the lock so only one runs, and
  // receive the URL via second-instance event.
  const gotLock = app.requestSingleInstanceLock();
  if (!gotLock) {
    app.quit();
    return;
  }

  app.on("second-instance", (event, commandLine) => {
    const url = commandLine.find((arg) => arg.startsWith("llmnavigator://"));
    if (url && handleAuthUrl(url)) {
      if (mainWindow) {
        if (mainWindow.isMinimized()) mainWindow.restore();
        mainWindow.focus();
      }
    }
  });

  // On Windows dev: pass execPath and app path so protocol launches work correctly
  const appRoot = path.join(__dirname, "..", "..");
  if (process.platform === "win32" && !app.isPackaged) {
    app.setAsDefaultProtocolClient("llmnavigator", process.execPath, [appRoot]);
  } else {
    app.setAsDefaultProtocolClient("llmnavigator");
  }

  startAuthCallbackServer();
  createWindow();

  app.on("open-url", (event, url) => {
    event.preventDefault();
    if (handleAuthUrl(url) && mainWindow) mainWindow.focus();
  });

  // Handle protocol URL from argv (Windows) or stored from startup (app was NOT running)
  const urlToHandle = process._protocolUrl || process.argv.find((a) => a.startsWith("llmnavigator://"));
  if (urlToHandle && handleAuthUrl(urlToHandle)) {
    if (mainWindow) mainWindow.focus();
    delete process._protocolUrl;
  }
});

app.on("window-all-closed", () => {
  stopAuthCallbackServer();
  if (process.platform !== "darwin") app.quit();
});

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});

// IPC handlers
ipcMain.handle("hardware:detect", async () => {
  return runPython("detect");
});

ipcMain.handle("hardware:recommend", async (_, hardwareJson) => {
  return runPython("recommend", typeof hardwareJson === "string" ? hardwareJson : JSON.stringify(hardwareJson));
});

ipcMain.handle("config:generate", async (_, modelJson) => {
  return runPython("config", typeof modelJson === "string" ? modelJson : JSON.stringify(modelJson));
});

ipcMain.handle("exa:status", async () => {
  const env = loadEnv();
  const key = env.EXA_API_KEY || process.env.EXA_API_KEY;
  return { configured: !!(key && key !== "your-exa-api-key-here") };
});
ipcMain.handle("exa:search", async (_, query) => exaSearch(query || "AMD ROCm compatible LLM models quantized GGUF", 8));
ipcMain.handle("exa:rocm_guides", async () => {
  const out = await exaSearch("AMD ROCm LLM llama.cpp installation guide", 5);
  return { results: out.results, error: out.error };
});

ipcMain.handle("app:getScriptsDir", () => {
  const isDev = !app.isPackaged;
  return isDev
    ? path.join(__dirname, "..", "..", "scripts")
    : path.join(app.getPath("userData"), "scripts");
});

ipcMain.handle("script:write", async (_, scriptName, content) => {
  const scriptsDir = app.isPackaged
    ? path.join(app.getPath("userData"), "scripts")
    : path.join(__dirname, "..", "..", "scripts");
  const scriptPath = path.join(scriptsDir, scriptName);
  fs.mkdirSync(scriptsDir, { recursive: true });
  fs.writeFileSync(scriptPath, content, "utf8");
  return scriptPath;
});

ipcMain.handle("auth:status", () => ({ authenticated: !!loadAuthToken() }));
ipcMain.handle("auth:openBrowser", () => shell.openExternal(`${AUTH_URL}/sign-in?electron_callback=1`));
ipcMain.handle("chat:ask", async (_, query) => {
  const payload = typeof query === "string" ? query : JSON.stringify(query);
  return runPython("chat", payload);
});

ipcMain.handle("auth:logout", () => {
  clearAuthToken();
  if (mainWindow) mainWindow.loadFile(path.join(__dirname, "..", "renderer", "auth.html"));
});

ipcMain.handle("shell:run", async (_, scriptPath, cwd) => {
  const fullPath = path.isAbsolute(scriptPath) ? scriptPath : path.join(cwd || "", scriptPath);
  return new Promise((resolve, reject) => {
    const isWin = process.platform === "win32";
    const cmd = isWin ? "cmd" : "sh";
    const args = isWin ? ["/c", fullPath] : [fullPath];

    const proc = spawn(cmd, args, {
      cwd: cwd || path.dirname(fullPath),
      shell: true,
    });

    let stdout = "";
    let stderr = "";

    proc.stdout.on("data", (d) => {
      const s = d.toString();
      stdout += s;
      mainWindow?.webContents.send("shell:output", s);
    });
    proc.stderr.on("data", (d) => {
      const s = d.toString();
      stderr += s;
      mainWindow?.webContents.send("shell:output", s);
    });

    proc.on("close", (code) => {
      resolve({ code, stdout, stderr });
    });
    proc.on("error", reject);
  });
});
