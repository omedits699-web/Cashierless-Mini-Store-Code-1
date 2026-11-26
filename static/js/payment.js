let TOTAL = 0;
const payMsg = $("payMsg");

function renderItems(b) {
  document.querySelector("#items tbody").innerHTML = (b.items || []).map(i =>
    `<tr><td>${esc(i.name)} × ${i.quantity}</td><td class="ltr">${money(i.subtotal)}</td></tr>`).join("");
  TOTAL = b.total || 0;
  $("due").textContent = money(TOTAL);
}

$("amount").addEventListener("input", e => { e.target.value = e.target.value.replace(/[^0-9.,]/g, ""); });
$("pin").addEventListener("input", e => { e.target.value = e.target.value.replace(/\D/g, "").slice(0, 4); });

$("payForm").addEventListener("submit", async e => {
  e.preventDefault();
  if (!TOTAL) { flash(payMsg, {error: "err_basket_empty"}); return; }
  $("payBtn").disabled = true;
  const method = document.querySelector("input[name=method]:checked");
  const r = await api("/api/pay", {method: method ? method.value : "", amount: $("amount").value, pin: $("pin").value});
  $("pin").value = "";
  if (r.sale_id) { location = "/receipt/" + r.sale_id; return; }
  r.total = Number(r.total || 0).toFixed(2);
  flash(payMsg, r);
  $("payBtn").disabled = false;
});

onReady(async () => {
  renderItems(await api("/api/basket"));
  if (!TOTAL) flash(payMsg, {error: "err_basket_empty"});
  document.addEventListener("langchange", () => $("due").textContent = money(TOTAL));
  $("amount").focus();
});
