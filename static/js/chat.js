function setupChat() {
  const isAdmin = $("chat").dataset.admin === "true";
  const log = $("chatLog"), input = $("chatInput"), history = [];
  function add(cls, text) {
    const d = document.createElement("div");
    d.className = "bubble " + cls;
    d.textContent = text;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }
  const welcome = add("bot", "");
  const setWelcome = () => { welcome.textContent = tr(isAdmin ? "chat_welcome_admin" : "chat_welcome"); };
  setWelcome();
  document.addEventListener("langchange", setWelcome);

  async function send() {
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    add("me", text);
    const r = await api("/api/chat", {message: text, history: history.slice(-8), lang: LANG, admin: isAdmin});
    const reply = r.reply || say(r) || tr("err_server");
    add("bot", reply);
    history.push({role: "user", content: text}, {role: "assistant", content: reply});
  }
  $("chatSend").onclick = send;
  input.addEventListener("keydown", e => { if (e.key === "Enter") send(); });
}
