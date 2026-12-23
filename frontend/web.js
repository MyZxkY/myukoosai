const statusNode = document.getElementById("api-status");
const form = document.getElementById("composer");
const promptBox = document.getElementById("prompt");
const messages = document.getElementById("messages");
const welcome = document.getElementById("welcome");

async function checkApi() {
  try {
    const response = await fetch("/api/health", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Backend belum tersedia");
    const data = await response.json();
    statusNode.textContent = data.status === "ok" ? "Backend terhubung" : "Backend bermasalah";
    document.querySelector(".status-dot").style.background = data.status === "ok" ? "#62d6a2" : "#e4b65b";
  } catch {
    statusNode.textContent = "Backend belum terhubung";
  }
}

function addMessage(role, content) {
  welcome.hidden = true;
  const item = document.createElement("div");
  item.className = `message ${role}`;
  item.textContent = content;
  messages.appendChild(item);
  messages.scrollTop = messages.scrollHeight;
}

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => {
    promptBox.value = button.dataset.prompt || "";
    promptBox.focus();
  });
});

document.getElementById("new-chat").addEventListener("click", () => {
  messages.replaceChildren();
  welcome.hidden = false;
  promptBox.value = "";
  promptBox.focus();
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const value = promptBox.value.trim();
  if (!value) return;
  addMessage("user", value);
  addMessage("assistant", "Antarmuka web sedang disiapkan. Integrasi model AI, autentikasi, dan sinkronisasi riwayat akan diaktifkan setelah API dan keamanan sesi selesai diuji.");
  promptBox.value = "";
  promptBox.style.height = "auto";
});

promptBox.addEventListener("input", () => {
  promptBox.style.height = "auto";
  promptBox.style.height = `${Math.min(promptBox.scrollHeight, 160)}px`;
});

checkApi();
