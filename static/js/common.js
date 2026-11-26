const $ = id => document.getElementById(id);
const CSRF = document.querySelector('meta[name="csrf"]').content;
const CURRENCY = document.querySelector('meta[name="currency"]').content;
let LANG = "en";
let DICT = {};
let LANGS = [];

/* ---------- API helper ---------- */
async function api(url, data, method) {
  const opt = {method: method || (data === undefined ? "GET" : "POST"), headers: {"X-CSRF-Token": CSRF}};
  if (data !== undefined) {
    opt.headers["Content-Type"] = "application/json";
    opt.body = JSON.stringify(data);
  }
  let body = {};
  let ok = false;
  try {
    const r = await fetch(url, opt);
    ok = r.ok;
    body = await r.json();
  } catch (e) {}
  if (!ok && !body.error) body.error = "err_server";
  body._ok = ok;
  return body;
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
}

/* ---------- Translation helpers ---------- */
function tr(key, params) {
  let s = DICT[key] || key;
  Object.keys(params || {}).forEach(k => { s = s.split("{" + k + "}").join(params[k]); });
  return s;
}

// Turn a server response (message/error key) into text in the current language
function say(r) {
  const key = r.error || r.message;
  return key ? tr(key, r) : "";
}

function money(n) { return CURRENCY + " " + Number(n || 0).toFixed(2); }

function flash(el, r) {
  el.textContent = say(r);
  el.className = "msg " + (r._ok ? "ok" : "err");
}

/* ---------- Toast ---------- */
let toastTimer;
function toast(text, ms) {
  const t = $("toast");
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), ms || 3000);
}

/* ---------- Theme (light / dark) ---------- */
function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  $("themeBtn").textContent = t === "dark" ? "☀️" : "🌙";
  try { localStorage.setItem("theme", t); } catch (e) {}
}

/* ---------- Languages (100+, automatic RTL/LTR) ---------- */
const ALIASES = {nb: "no", nn: "no", iw: "he", tl: "fil", "zh-CN": "zh", "zh-HK": "zh-TW", "zh-Hant": "zh-TW"};

function matchCode(tag) {
  tag = ALIASES[tag] || tag;
  if (LANGS.some(l => l.code === tag)) return tag;
  const base = ALIASES[tag.split("-")[0]] || tag.split("-")[0];
  return LANGS.some(l => l.code === base) ? base : null;
}

function detectLang() {
  try { const saved = localStorage.getItem("lang"); if (saved && matchCode(saved)) return saved; } catch (e) {}
  for (const tag of (navigator.languages || [navigator.language || "en"])) {
    const code = matchCode(tag);
    if (code) return code;
  }
  return "en";
}

async function loadLanguages() {
  const r = await api("/api/languages");
  LANGS = r.languages || [{code: "en", name: "English", native: "English"}];
  const sel = $("langSel");
  sel.innerHTML = "";
  LANGS.forEach(l => sel.add(new Option(l.native === l.name ? l.name : l.native + " - " + l.name, l.code)));
}

async function setLang(code, persist) {
  const slow = setTimeout(() => toast(tr("lang_loading"), 30000), 700);
  const r = await api("/api/translations/" + encodeURIComponent(code));
  clearTimeout(slow);
  if (!r._ok) { toast(tr("err_server")); return; }
  $("toast").classList.remove("show");
  DICT = r.strings || {};
  LANG = code;
  document.documentElement.lang = r.code || code;
  document.documentElement.dir = r.dir === "rtl" ? "rtl" : "ltr";   // automatic RTL/LTR
  document.querySelectorAll("[data-i18n]").forEach(el => { if (DICT[el.dataset.i18n]) el.textContent = DICT[el.dataset.i18n]; });
  document.querySelectorAll("[data-i18n-ph]").forEach(el => { if (DICT[el.dataset.i18nPh]) el.placeholder = DICT[el.dataset.i18nPh]; });
  $("langSel").value = code;
  if (persist) {
    try { localStorage.setItem("lang", code); } catch (e) {}
    if (r.status === "fallback") toast(tr("lang_fallback"), 4500);
  }
  document.dispatchEvent(new Event("langchange"));
}

async function onReady(fn) {
  $("themeBtn").onclick = () => applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
  applyTheme(document.documentElement.dataset.theme || "light");
  await loadLanguages();
  $("langSel").onchange = e => setLang(e.target.value, true);
  await setLang(detectLang(), false);
  fn();
}

/* ---------- Barcode input ---------- */
// Manual entry (a USB barcode scanner also types here like a keyboard and presses Enter)
function bindManual(cb) {
  $("manual").addEventListener("input", e => { e.target.value = e.target.value.replace(/[^A-Za-z0-9-]/g, ""); });
  const go = () => { const v = $("manual").value.trim(); if (v) { cb(v); $("manual").value = ""; } $("manual").focus(); };
  $("manualBtn").onclick = go;
  $("manual").addEventListener("keydown", e => { if (e.key === "Enter") go(); });
}
