const statusNode = document.getElementById("api-status");
const form = document.getElementById("composer");
const promptBox = document.getElementById("prompt");
const messagesNode = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const authOverlay = document.getElementById("auth-overlay");
const authForm = document.getElementById("auth-form");
const authFeedback = document.getElementById("auth-feedback");
const authSwitch = document.getElementById("auth-switch");
const authSubmit = document.getElementById("auth-submit");
const historyList = document.getElementById("history-list");
const historySearch = document.getElementById("history-search");
const providerSelect = document.getElementById("provider-select");
const modelSelect = document.getElementById("model-select");

async function loadModelCatalog() {
  const provider = providerSelect.value;
  modelSelect.replaceChildren();
  const fallback = document.createElement("option");
  fallback.value = "";
  fallback.textContent = "Gunakan model default server";
  modelSelect.appendChild(fallback);
  try {
    const response = await fetch(`/api/models?provider=${encodeURIComponent(provider)}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Katalog model tidak tersedia.");
    for (const model of data.models || []) {
      const option = document.createElement("option");
      option.value = model.id;
      option.textContent = model.name || model.id;
      modelSelect.appendChild(option);
    }
  } catch (error) {
    setStatus(error.message);
  }
}

async function loadProviderSettings() {
  try {
    const response = await fetch("/api/providers");
    if (!response.ok) throw new Error("Konfigurasi provider tidak tersedia.");
    const data = await response.json();
    const configured = new Set((data.providers || []).filter((item) => item.configured).map((item) => item.id));
    for (const option of providerSelect.options) {
      option.disabled = !configured.has(option.value);
    }
    if (configured.has(data.default_provider)) providerSelect.value = data.default_provider;
    await loadModelCatalog();
  } catch (error) {
    setStatus(error.message);
  }
}

providerSelect.addEventListener("change", loadModelCatalog);
document.getElementById("refresh-models").addEventListener("click", async () => {
  const button = document.getElementById("refresh-models");
  const previous = button.textContent;
  button.disabled = true;
  button.textContent = "Memuat…";
  try {
    await loadModelCatalog();
    setStatus("Daftar model diperbarui", true);
  } finally {
    button.disabled = false;
    button.textContent = previous;
  }
});

const PROMPT_PRESETS = {
  general: "Kamu adalah asisten AI yang ramah, akurat, dan membantu. Jawab dalam bahasa yang digunakan pengguna.",
  programmer: "Kamu adalah programmer senior. Berikan solusi yang aman, efisien, mudah dipahami, dan sertakan kode lengkap bila diperlukan.",
  writer: "Kamu adalah penulis kreatif. Buat tulisan yang menarik, natural, jelas, dan sesuai tujuan pengguna.",
  tutor: "Kamu adalah tutor yang sabar. Jelaskan konsep secara bertahap dengan contoh sederhana dan periksa pemahaman pengguna.",
};
const presetSelect = document.getElementById("prompt-preset");
presetSelect.addEventListener("change", () => {
  const preset = PROMPT_PRESETS[presetSelect.value];
  if (preset) document.getElementById("system-prompt").value = preset;
});


let supabase = null;
let session = null;
let currentConversationId = null;
let currentMessages = [];
let signingUp = false;
let sending = false;
const selectedKnowledgeIds = new Set();

function setStatus(message, good = false) {
  statusNode.textContent = message;
  document.querySelector(".status-dot").classList.toggle("is-good", good);
}

async function api(path, options = {}) {
  if (!session?.access_token) throw new Error("Sesi login tidak tersedia. Silakan masuk kembali.");
  const headers = new Headers(options.headers || {});
  headers.set("Authorization", `Bearer ${session.access_token}`);
  if (options.body) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Permintaan gagal diproses.");
  return data;
}

function renderMessages() {
  messagesNode.replaceChildren();
  welcome.hidden = currentMessages.length > 0;
  for (const message of currentMessages) {
    const item = document.createElement("div");
    item.className = `message ${message.role === "user" ? "user" : "assistant"}`;
    const content = document.createElement("span");
    content.className = "message-content";
    content.textContent = message.content;
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "message-copy";
    copy.textContent = "Salin";
    copy.setAttribute("aria-label", "Salin isi pesan");
    copy.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(message.content);
        copy.textContent = "Tersalin";
        window.setTimeout(() => { copy.textContent = "Salin"; }, 1400);
      } catch {
        setStatus("Clipboard tidak tersedia di browser ini.");
      }
    });
    item.append(content, copy);
    messagesNode.appendChild(item);
  }
  messagesNode.scrollTop = messagesNode.scrollHeight;
}

function addMessage(role, content) {
  currentMessages.push({ role, content });
  renderMessages();
}

function setAuthenticatedUi() {
  const loggedIn = Boolean(session?.access_token);
  authOverlay.hidden = loggedIn;
  document.getElementById("user-email").textContent = loggedIn ? (session.user?.email || "Akun aktif") : "";
  const authAction = document.getElementById("auth-action");
  authAction.textContent = loggedIn ? "↪" : "U";
  authAction.setAttribute("aria-label", loggedIn ? "Keluar" : "Login");
  document.getElementById("composer-hint").textContent = loggedIn
    ? "MyUkoosAI · Riwayat tersimpan otomatis"
    : "Login untuk mulai menggunakan MyUkoosAI";
  promptBox.disabled = !loggedIn;
  document.getElementById("send-button").disabled = !loggedIn;
  if (!loggedIn) {
    setStatus("Menunggu login");
    historyList.replaceChildren();
    const empty = document.createElement("p");
    empty.className = "history-empty";
    empty.textContent = "Login untuk melihat riwayat.";
    historyList.appendChild(empty);
  }
}

async function refreshConversations() {
  if (!session?.access_token) return;
  const rows = await api("/api/conversations");
  historyList.replaceChildren();
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "history-empty";
    empty.textContent = "Belum ada percakapan.";
    historyList.appendChild(empty);
    return;
  }
  for (const row of rows) {
    const wrapper = document.createElement("div");
    wrapper.className = "history-row";
    const open = document.createElement("button");
    open.type = "button";
    open.className = "history-item";
    open.classList.toggle("active", row.id === currentConversationId);
    const title = document.createElement("span");
    title.textContent = row.title || "Percakapan baru";
    open.appendChild(title);
    open.addEventListener("click", () => openConversation(row));
    const rename = document.createElement("button");
    rename.type = "button";
    rename.className = "history-rename";
    rename.textContent = "✎";
    rename.title = "Ubah nama percakapan";
    rename.setAttribute("aria-label", `Ubah nama ${row.title || "percakapan"}`);
    rename.addEventListener("click", async () => {
      const nextTitle = window.prompt("Nama percakapan:", row.title || "");
      if (nextTitle === null) return;
      const titleValue = nextTitle.trim();
      if (!titleValue || titleValue.length > 160) {
        authFeedback.textContent = "Nama wajib diisi dan maksimal 160 karakter.";
        return;
      }
      try {
        await api(`/api/conversations/${encodeURIComponent(row.id)}`, {
          method: "PATCH", body: JSON.stringify({ title: titleValue }),
        });
        await refreshConversations();
      } catch (error) {
        authFeedback.textContent = error.message;
      }
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "history-delete";
    remove.textContent = "×";
    remove.title = "Hapus percakapan";
    remove.setAttribute("aria-label", `Hapus ${row.title || "percakapan"}`);
    remove.addEventListener("click", async () => {
      if (!window.confirm("Hapus percakapan ini secara permanen?")) return;
      try {
        await api(`/api/conversations/${encodeURIComponent(row.id)}`, { method: "DELETE" });
        if (currentConversationId === row.id) startNewChat();
        await refreshConversations();
      } catch (error) {
        authFeedback.textContent = error.message;
      }
    });
    wrapper.append(open, rename, remove);
    historyList.appendChild(wrapper);
  }
  filterHistory();
}

function filterHistory() {
  const query = historySearch.value.trim().toLocaleLowerCase("id");
  for (const row of historyList.querySelectorAll(".history-row")) {
    row.hidden = query.length > 0 && !row.textContent.toLocaleLowerCase("id").includes(query);
  }
}

historySearch.addEventListener("input", filterHistory);

async function loadKnowledge() {
  const list = document.getElementById("knowledge-list");
  const feedback = document.getElementById("knowledge-feedback");
  list.replaceChildren();
  const docs = await api("/api/knowledge");
  if (!docs.length) {
    const empty = document.createElement("p");
    empty.className = "history-empty";
    empty.textContent = "Belum ada dokumen. Tambahkan file teks untuk memberi konteks tambahan pada AI.";
    list.appendChild(empty);
    return;
  }
  for (const doc of docs) {
    const item = document.createElement("label");
    item.className = "knowledge-item";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = selectedKnowledgeIds.has(doc.id);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) selectedKnowledgeIds.add(doc.id);
      else selectedKnowledgeIds.delete(doc.id);
    });
    const name = document.createElement("span");
    name.textContent = doc.title;
    const date = document.createElement("small");
    date.textContent = new Date(doc.updated_at).toLocaleDateString("id-ID");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Hapus";
    remove.addEventListener("click", async (event) => {
      event.preventDefault();
      if (!window.confirm(`Hapus dokumen "${doc.title}"?`)) return;
      try {
        await api(`/api/knowledge/${encodeURIComponent(doc.id)}`, { method: "DELETE" });
        selectedKnowledgeIds.delete(doc.id);
        await loadKnowledge();
      } catch (error) { feedback.textContent = error.message; }
    });
    item.append(checkbox, name, date, remove);
    list.appendChild(item);
  }
}

document.getElementById("knowledge-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const fileInput = document.getElementById("knowledge-file");
  const file = fileInput.files?.[0];
  const feedback = document.getElementById("knowledge-feedback");
  if (!file) return;
  if (file.size > 2 * 1024 * 1024) {
    feedback.textContent = "Ukuran file maksimal 2 MB.";
    return;
  }
  const allowed = /\\.(txt|md|csv|json|pdf|docx)$/i.test(file.name);
  if (!allowed) {
    feedback.textContent = "Format file belum didukung. Gunakan TXT, MD, CSV, JSON, PDF, atau DOCX.";
    return;
  }
  feedback.textContent = "Membaca dan mengekstrak dokumen…";
  try {
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = () => reject(new Error("File gagal dibaca."));
      reader.readAsDataURL(file);
    });
    const contentBase64 = String(dataUrl).split(",", 2)[1] || "";
    const title = document.getElementById("knowledge-title").value.trim() || file.name;
    const saved = await api("/api/knowledge", {
      method: "POST",
      body: JSON.stringify({ title, filename: file.name, content_base64: contentBase64 }),
    });
    feedback.textContent = `Dokumen "${saved.title}" berhasil disimpan.`;
    fileInput.value = "";
    document.getElementById("knowledge-title").value = "";
    await loadKnowledge();
  } catch (error) {
    feedback.textContent = error.message;
  }
});

function openConversation(row) {
  document.body.classList.remove("show-history");
  currentConversationId = row.id;
  currentMessages = Array.isArray(row.messages) ? row.messages : [];
  renderMessages();
  refreshConversations().catch((error) => setStatus(error.message));
}

function startNewChat() {
  currentConversationId = null;
  currentMessages = [];
  renderMessages();
  promptBox.value = "";
  promptBox.focus();
  refreshConversations().catch(() => {});
}

async function persistConversation() {
  const messages = currentMessages.slice(-100);
  const title = (messages.find((item) => item.role === "user")?.content || "Percakapan baru").slice(0, 150);
  const saved = await api("/api/conversations", {
    method: "POST",
    body: JSON.stringify({ id: currentConversationId, title, messages }),
  });
  currentConversationId = saved.id;
  await refreshConversations();
}


function getSelectedPlugins() {
  const plugins = [];
  if (document.getElementById("web-search-toggle").checked) plugins.push("web_search");
  if (document.getElementById("knowledge-plugin-toggle").checked) plugins.push("knowledge_base");
  if (document.getElementById("agent-mode-toggle").checked) plugins.push("agent_mode");
  if (document.getElementById("calculator-plugin-toggle").checked) plugins.push("calculator");
  return plugins;
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function downloadText(filename, content, type = "text/markdown") {
  const blob = new Blob([content], { type: `${type};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

document.getElementById("export-chat").addEventListener("click", () => {
  if (!session || !currentMessages.length) {
    document.getElementById("backup-feedback").textContent = "Belum ada chat untuk diunduh.";
    return;
  }
  const safeMessages = currentMessages.filter((item) =>
    item && ["user", "assistant"].includes(item.role) && typeof item.content === "string"
  );
  const title = (safeMessages.find((item) => item.role === "user")?.content || "chat")
    .slice(0, 48).replace(/[^a-z0-9-_]+/gi, "-");
  downloadText(`myukoosai-${title}.md`,
    `# MyUkoosAI — ${title}\n\n` + safeMessages.map((item) =>
      `## ${item.role === "user" ? "Pengguna" : "MyUkoosAI"}\n\n${item.content}`
    ).join("\n\n---\n\n"));
  document.getElementById("backup-feedback").textContent = "Chat berhasil diekspor.";
});

document.getElementById("copy-chat").addEventListener("click", async () => {
  const feedback = document.getElementById("backup-feedback");
  const transcript = currentMessages
    .filter((item) => item && ["user", "assistant"].includes(item.role) && typeof item.content === "string")
    .map((item) => `${item.role === "user" ? "Pengguna" : "MyUkoosAI"}:\\n${item.content}`)
    .join("\\n\\n");
  if (!transcript) {
    feedback.textContent = "Belum ada pesan untuk disalin.";
    return;
  }
  try {
    await navigator.clipboard.writeText(transcript);
    feedback.textContent = "Seluruh percakapan berhasil disalin.";
  } catch {
    feedback.textContent = "Clipboard tidak tersedia. Gunakan tombol Unduh chat ini.";
  }
});

document.getElementById("export-backup").addEventListener("click", async () => {
  const feedback = document.getElementById("backup-feedback");
  try {
    const rows = await api("/api/conversations");
    downloadJson("myukoosai-backup.json", {
      version: 1,
      exported_at: new Date().toISOString(),
      conversations: rows.map((row) => ({
        title: row.title || "Percakapan baru",
        messages: Array.isArray(row.messages) ? row.messages : [],
      })),
    });
    feedback.textContent = `Backup ${rows.length} percakapan berhasil dibuat.`;
  } catch (error) { feedback.textContent = error.message; }
});

document.getElementById("import-backup").addEventListener("click", () => {
  document.getElementById("backup-file").click();
});

document.getElementById("backup-file").addEventListener("change", async (event) => {
  const file = event.target.files?.[0];
  const feedback = document.getElementById("backup-feedback");
  event.target.value = "";
  if (!file) return;
  if (file.size > 5 * 1024 * 1024) {
    feedback.textContent = "Ukuran backup maksimal 5 MB.";
    return;
  }
  try {
    const backup = JSON.parse(await file.text());
    if (!backup || typeof backup !== "object" || !Array.isArray(backup.conversations) ||
        backup.conversations.length < 1 || backup.conversations.length > 100) {
      throw new Error("Format backup tidak valid (maksimal 100 percakapan).");
    }
    const prepared = [];
    let totalMessages = 0;
    for (const conversation of backup.conversations) {
      if (!conversation || !Array.isArray(conversation.messages) ||
          conversation.messages.length < 1 || conversation.messages.length > 100) {
        throw new Error("Setiap chat harus berisi 1–100 pesan.");
      }
      const messages = conversation.messages.map((message) => {
        if (!message || !["user", "assistant"].includes(message.role) ||
            typeof message.content !== "string" || message.content.length > 12000) {
          throw new Error("Ada pesan dengan format atau panjang yang tidak valid.");
        }
        return { role: message.role, content: message.content };
      });
      totalMessages += messages.length;
      if (totalMessages > 10000) throw new Error("Backup melebihi batas 10.000 pesan.");
      const title = typeof conversation.title === "string"
        ? conversation.title.trim().slice(0, 150) : "Impor percakapan";
      prepared.push({ title: title || "Impor percakapan", messages });
    }
    if (!window.confirm(`Pulihkan ${prepared.length} percakapan ke akun ini? Chat yang sudah ada tidak akan dihapus.`)) return;
    let restored = 0;
    for (const conversation of prepared) {
      await api("/api/conversations", {
        method: "POST",
        body: JSON.stringify(conversation),
      });
      restored += 1;
    }
    await refreshConversations();
    feedback.textContent = `Berhasil memulihkan ${restored} percakapan.`;
  } catch (error) {
    feedback.textContent = error.message || "File backup gagal diproses.";
  }
});

async function loadPreferences() {
  try {
    const prefs = await api('/api/preferences');
    if (prefs.provider && Array.from(providerSelect.options).some((o) => o.value === prefs.provider && !o.disabled)) { providerSelect.value = prefs.provider; await loadModelCatalog(); }
    if (prefs.model) modelSelect.value = prefs.model;
    if (prefs.temperature !== undefined) document.getElementById('temperature-control').value = prefs.temperature;
    if (prefs.max_tokens !== undefined) document.getElementById('max-tokens-control').value = prefs.max_tokens;
    if (prefs.system_prompt) document.getElementById('system-prompt').value = prefs.system_prompt;
    if (prefs.prompt_preset) presetSelect.value = prefs.prompt_preset;
    document.getElementById('web-search-toggle').checked = Boolean(prefs.web_search);
    document.getElementById('agent-mode-toggle').checked = Boolean(prefs.agent_mode);
    if (Array.isArray(prefs.plugins)) {
      document.getElementById('web-search-toggle').checked = prefs.plugins.includes('web_search');
      document.getElementById('knowledge-plugin-toggle').checked = prefs.plugins.includes('knowledge_base');
      document.getElementById('agent-mode-toggle').checked = prefs.plugins.includes('agent_mode');
      document.getElementById('calculator-plugin-toggle').checked = prefs.plugins.includes('calculator');
    }
    document.getElementById('personal-memory').value = Array.isArray(prefs.personal_memory) ? prefs.personal_memory.join('\n') : '';
  } catch (error) { document.getElementById('preferences-feedback').textContent = error.message; }
}
document.getElementById('save-preferences').addEventListener('click', async () => {
  const feedback = document.getElementById('preferences-feedback');
  const memory = document.getElementById('personal-memory').value.split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
  if (memory.length > 30 || memory.some((x) => x.length > 500)) { feedback.textContent = 'Maksimal 30 catatan, masing-masing 500 karakter.'; return; }
  try {
    await api('/api/preferences', { method: 'PUT', body: JSON.stringify({ provider: providerSelect.value, model: modelSelect.value || null, temperature: Number(document.getElementById('temperature-control').value), max_tokens: Number(document.getElementById('max-tokens-control').value), system_prompt: document.getElementById('system-prompt').value, web_search: document.getElementById('web-search-toggle').checked, agent_mode: document.getElementById('agent-mode-toggle').checked, plugins: getSelectedPlugins(), prompt_preset: presetSelect.value, personal_memory: memory }) });
    feedback.textContent = 'Preferensi dan memori tersimpan di akun.';
  } catch (error) { feedback.textContent = error.message; }
});

async function checkApi() {
  try {
    const response = await fetch("/api/health", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error("Backend belum tersedia");
    const data = await response.json();
    setStatus(data.status === "ok" ? "Backend terhubung" : "Backend bermasalah", data.status === "ok");
  } catch {
    setStatus("Backend belum terhubung");
  }
}

async function initialize() {
  await checkApi();
  try {
    const configResponse = await fetch("/api/config");
    const config = await configResponse.json();
    if (!config.auth_ready || !window.supabase?.createClient) {
      authFeedback.textContent = "Konfigurasi Supabase belum lengkap di server. Admin perlu mengatur SUPABASE_PUBLISHABLE_KEY.";
      return;
    }
    supabase = window.supabase.createClient(config.supabase_url, config.supabase_publishable_key, {
      auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
    });
    const { data } = await supabase.auth.getSession();
    session = data.session;
    setAuthenticatedUi();
    if (session) {
      setStatus("Login aktif", true);
      await refreshConversations();
      await loadProviderSettings();
      await loadPreferences();
    }
    supabase.auth.onAuthStateChange((event, nextSession) => {
      session = nextSession;
      setAuthenticatedUi();
      if (event === "SIGNED_IN" || event === "TOKEN_REFRESHED") {
        setStatus("Login aktif", true);
        window.setTimeout(async () => { try { await refreshConversations(); await loadProviderSettings(); await loadPreferences(); } catch (error) { setStatus(error.message); } }, 0);
      }
      if (event === "SIGNED_OUT") startNewChat();
    });
  } catch (error) {
    authFeedback.textContent = error.message || "Gagal menghubungkan autentikasi.";
  }
}

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => {
    if (!session) {
      authFeedback.textContent = "Login terlebih dahulu untuk mulai chat.";
      authOverlay.hidden = false;
      return;
    }
    promptBox.value = button.dataset.prompt || "";
    promptBox.focus();
  });
});

document.getElementById("new-chat").addEventListener("click", () => {
  document.body.classList.remove("show-history");
  startNewChat();
});
document.getElementById("nav-chat").addEventListener("click", () => {
  document.body.classList.remove("show-history");
  document.getElementById("page-title").textContent = "Chat AI";
  startNewChat();
});
document.getElementById("nav-history").addEventListener("click", () => {
  document.getElementById("page-title").textContent = "Riwayat";
  if (window.matchMedia("(max-width: 700px)").matches) {
    document.body.classList.toggle("show-history");
  } else {
    document.getElementById("history-panel").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  refreshConversations().catch((error) => setStatus(error.message));
});
document.getElementById("nav-knowledge").addEventListener("click", async () => {
  if (!session) {
    authOverlay.hidden = false;
    authFeedback.textContent = "Login terlebih dahulu untuk membuka Knowledge Base.";
    return;
  }
  document.getElementById("page-title").textContent = "Knowledge base";
  document.querySelector(".chat-area").hidden = true;
  document.getElementById("knowledge-panel").hidden = false;
  try { await loadKnowledge(); }
  catch (error) { document.getElementById("knowledge-feedback").textContent = error.message; }
});
document.getElementById("knowledge-close").addEventListener("click", () => {
  document.getElementById("knowledge-panel").hidden = true;
  document.querySelector(".chat-area").hidden = false;
  document.getElementById("page-title").textContent = "Chat AI";
});
document.getElementById("auth-action").addEventListener("click", async () => {
  if (session && supabase) {
    const { error } = await supabase.auth.signOut();
    if (error) authFeedback.textContent = error.message;
  } else {
    authOverlay.hidden = false;
  }
});

authSwitch.addEventListener("click", () => {
  signingUp = !signingUp;
  document.getElementById("auth-title").textContent = signingUp ? "Buat akun" : "Selamat datang";
  authSubmit.textContent = signingUp ? "Daftar" : "Masuk";
  authSwitch.textContent = signingUp ? "Sudah punya akun? Masuk" : "Belum punya akun? Daftar";
  document.getElementById("auth-password").autocomplete = signingUp ? "new-password" : "current-password";
  authFeedback.textContent = "";
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!supabase) return;
  authSubmit.disabled = true;
  authFeedback.textContent = signingUp ? "Membuat akun…" : "Memproses login…";
  try {
    const credentials = {
      email: document.getElementById("auth-email").value.trim(),
      password: document.getElementById("auth-password").value,
    };
    const result = signingUp
      ? await supabase.auth.signUp(credentials)
      : await supabase.auth.signInWithPassword(credentials);
    if (result.error) throw result.error;
    if (signingUp && !result.data.session) {
      authFeedback.textContent = "Akun dibuat. Periksa email untuk konfirmasi, lalu masuk.";
    } else {
      authFeedback.textContent = "Login berhasil.";
    }
  } catch (error) {
    authFeedback.textContent = error.message || "Autentikasi gagal.";
  } finally {
    authSubmit.disabled = false;
  }
});

document.getElementById("google-login").addEventListener("click", async () => {
  if (!supabase) return;
  authFeedback.textContent = "Mengalihkan ke Google…";
  const { error } = await supabase.auth.signInWithOAuth({
    provider: "google",
    options: { redirectTo: window.location.origin },
  });
  if (error) authFeedback.textContent = error.message;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const value = promptBox.value.trim();
  if (!value || !session || sending) return;
  const temperature = Number(document.getElementById("temperature-control").value);
  const maxTokens = Number(document.getElementById("max-tokens-control").value);
  if (!Number.isFinite(temperature) || temperature < 0 || temperature > 2) {
    document.getElementById("preferences-feedback").textContent = "Temperature harus antara 0 sampai 2.";
    return;
  }
  if (!Number.isInteger(maxTokens) || maxTokens < 64 || maxTokens > 8192) {
    document.getElementById("preferences-feedback").textContent = "Max token harus bilangan bulat antara 64 sampai 8192.";
    return;
  }
  sending = true;
  document.getElementById("send-button").disabled = true;
  promptBox.disabled = true;
  currentMessages.push({ role: "user", content: value });
  renderMessages();
  promptBox.value = "";
  const typing = document.createElement("div");
  typing.className = "message assistant";
  typing.textContent = "Sedang berpikir…";
  messagesNode.appendChild(typing);
  messagesNode.scrollTop = messagesNode.scrollHeight;
  try {
    const reply = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({
        messages: currentMessages.slice(-30),
        knowledge_ids: Array.from(selectedKnowledgeIds).slice(0, 5),
        provider: providerSelect.value,
        model: modelSelect.value || null,
        temperature,
        max_tokens: maxTokens,
        system_prompt: document.getElementById("system-prompt").value.trim() || null,
        web_search: document.getElementById("web-search-toggle").checked,
        agent_mode: document.getElementById("agent-mode-toggle").checked,
        plugins: getSelectedPlugins(),
      }),
    });
    currentMessages.push(reply.message);
    renderMessages();
    await persistConversation();
  } catch (error) {
    currentMessages.push({ role: "assistant", content: `Terjadi kendala: ${error.message}` });
    renderMessages();
  } finally {
    sending = false;
    promptBox.disabled = !session;
    document.getElementById("send-button").disabled = !session;
    promptBox.focus();
  }
});

function resizeComposer() {
  promptBox.style.height = "auto";
  promptBox.style.height = `${Math.min(promptBox.scrollHeight, 160)}px`;
}

promptBox.addEventListener("input", resizeComposer);
promptBox.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    if (typeof form.requestSubmit === "function") form.requestSubmit();
  }
});

initialize();
