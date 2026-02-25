const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("llmNavigator", {
  authStatus: () => ipcRenderer.invoke("auth:status"),
  authOpenBrowser: () => ipcRenderer.invoke("auth:openBrowser"),
  authLogout: () => ipcRenderer.invoke("auth:logout"),
  chatAsk: (query) => ipcRenderer.invoke("chat:ask", query),
  getScriptsDir: () => ipcRenderer.invoke("app:getScriptsDir"),
  writeScript: (name, content) => ipcRenderer.invoke("script:write", name, content),
  detectHardware: () => ipcRenderer.invoke("hardware:detect"),
  getRecommendations: (hardware) => ipcRenderer.invoke("hardware:recommend", hardware),
  generateConfig: (model) => ipcRenderer.invoke("config:generate", model),
  exaStatus: () => ipcRenderer.invoke("exa:status"),
  exaSearch: (query) => ipcRenderer.invoke("exa:search", query),
  exaRocmGuides: () => ipcRenderer.invoke("exa:rocm_guides"),
  runShell: (scriptPath, cwd) => ipcRenderer.invoke("shell:run", scriptPath, cwd),
  onShellOutput: (cb) => {
    ipcRenderer.on("shell:output", (_, data) => cb(data));
  },
});
