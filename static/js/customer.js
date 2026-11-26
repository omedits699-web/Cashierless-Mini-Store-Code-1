const AUTO_SECONDS = 10;
let lastBasket = {items: [], total: 0};
let autoOn = true, timer = null, left = 0;
try { autoOn = localStorage.getItem("autoCheckout") !== "off"; } catch (e) {}
const msg = $("msg");

/* ---------- Basket ---------- */
function renderBasket(b) {
  lastBasket = b;
  const tb = document.querySelector("#basket tbody");
  tb.innerHTML = "";
  if (!(b.items || []).length) {
    tb.innerHTML = `<tr><td colspan="4" class="muted">${esc(tr("basket_empty"))}</td></tr>`;
  }
  (b.items || []).forEach(i => {
    const row = document.createElement("tr");
    row.innerHTML = `<td>${esc(i.name)}</td><td>${i.quantity}</td><td class="ltr">${money(i.subtotal)}</td>` +
      `<td><button class="link" data-id="${i.product_id}">${esc(tr("remove"))}</button></td>`;
    tb.appendChild(row);
  });
  $("total").textContent = money(b.total);
}

async function loadSuggestions() {
  const r = await api("/api/suggestions");
  const box = $("suggest");
  box.innerHTML = "";
  (r.suggestions || []).forEach(p => {
    const d = document.createElement("div");
    d.className = "chip";
    d.innerHTML = `<b>${esc(p.name)}</b><small class="muted">${esc(p.category)}</small><span class="ltr">${money(p.price)}</span>`;
    box.appendChild(d);
  });
}

/* ---------- Automatic checkout ---------- */
function stopAuto() {
  clearInterval(timer);
  timer = null;
  $("countdown").textContent = "";
  $("cancelAuto").hidden = true;
}

function showCountdown() { $("countdown").textContent = tr("auto_countdown", {n: left}); }

function armAuto() {
  stopAuto();
  if (!autoOn || !(lastBasket.items || []).length) return;
  left = AUTO_SECONDS;
  showCountdown();
  $("cancelAuto").hidden = false;
  timer = setInterval(() => {
    left--;
    if (left <= 0) { stopAuto(); doCheckout(); } else showCountdown();
  }, 1000);
}

function doCheckout() {   // open the payment page; the sale is created there, after payment
  stopAuto();
  if (!(lastBasket.items || []).length) { flash(msg, {error: "err_basket_empty"}); return; }
  location = "/payment";
}

/* ---------- Scanning ---------- */
async function scan(code) {
  const r = await api("/api/scan", {barcode: code});
  flash(msg, r);
  if (r.items) renderBasket(r);
  loadSuggestions();
  if (r._ok) armAuto();   // every successful scan restarts the countdown
}

document.querySelector("#basket tbody").onclick = async e => {
  if (e.target.dataset.id) {
    renderBasket(await api("/api/remove", {product_id: Number(e.target.dataset.id)}));
    loadSuggestions();
    armAuto();
  }
};
$("checkout").onclick = doCheckout;
$("cancelAuto").onclick = stopAuto;
$("autoToggle").checked = autoOn;
$("autoToggle").onchange = e => {
  autoOn = e.target.checked;
  try { localStorage.setItem("autoCheckout", autoOn ? "on" : "off"); } catch (err) {}
  if (!autoOn) stopAuto();
};
document.addEventListener("langchange", () => { renderBasket(lastBasket); if (timer) showCountdown(); });
bindManual(scan);

onReady(async () => {
  setupChat();
  renderBasket(await api("/api/basket"));
  loadSuggestions();
  $("manual").focus();
});
