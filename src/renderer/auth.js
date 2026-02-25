const api = window.llmNavigator;

document.getElementById("btn-signin").onclick = () => {
  api.authOpenBrowser();
};
