async function onCode(code) {
  const r = await api("/api/admin/stock/scan", {barcode: code});
  if (!r._ok) { flash($("sMsg"), r); return; }
  $("sBarcode").value = r.barcode;
  const p = r.product, lock = !!p;
  $("sName").value = p ? p.name : "";
  $("sCategory").value = p ? p.category : "";
  $("sPrice").value = p ? p.price : "";
  $("sName").disabled = $("sCategory").disabled = $("sPrice").disabled = lock;
  $("info").textContent = p ? `Existing product. Current stock: ${p.stock}. How many pieces to add?`
                            : "New product: enter name, category, price and pieces.";
  $("sMsg").textContent = "";
  $("sQty").focus();
}

async function loadLog() {
  const r = await api("/api/admin/stock/log");
  const tb = document.querySelector("#log tbody");
  tb.innerHTML = "";
  (r.log || []).forEach(l => {
    const tr_ = document.createElement("tr");
    tr_.innerHTML = `<td>${esc(l.created_at)}</td><td>${esc(l.name)}</td>` +
      `<td>${l.change_qty > 0 ? "+" : ""}${l.change_qty}</td><td>${esc(l.reason)}</td><td>${esc(l.admin || "-")}</td>`;
    tb.appendChild(tr_);
  });
}

$("sAdd").onclick = async () => {
  const r = await api("/api/admin/stock/add", {
    barcode: $("sBarcode").value, name: $("sName").value, category: $("sCategory").value,
    price: $("sPrice").value, quantity: $("sQty").value});
  flash($("sMsg"), r);
  if (r._ok) { $("sQty").value = ""; loadLog(); }
};
bindManual(onCode);

onReady(() => { loadLog(); $("manual").focus(); });
