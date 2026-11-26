let LOW = 5;
const msg = $("msg");

function row(p) {
  const cls = p.stock === 0 ? "empty" : (p.stock <= LOW ? "low" : "");
  const tr_ = document.createElement("tr");
  tr_.dataset.id = p.product_id;
  tr_.innerHTML = `<td>${esc(p.barcode)}</td>` +
    `<td><input class="n" value="${esc(p.name)}" maxlength="150"></td>` +
    `<td><input class="c" value="${esc(p.category)}" maxlength="60"></td>` +
    `<td><input class="p" type="number" step="0.01" min="0" value="${p.price}"></td>` +
    `<td class="${cls}">${p.stock}</td>` +
    `<td><button data-act="save">Save</button> <button class="danger" data-act="del">Delete</button></td>`;
  return tr_;
}

async function load() {
  const qs = new URLSearchParams({q: $("q").value, category: $("category").value, status: $("status").value});
  const r = await api("/api/admin/products?" + qs);
  LOW = r.low || 5;
  const tb = document.querySelector("#products tbody");
  tb.innerHTML = "";
  (r.products || []).forEach(p => tb.appendChild(row(p)));
}

async function loadCategories() {
  const sel = $("category"), cur = sel.value;
  while (sel.options.length > 1) sel.remove(1);
  const c = await api("/api/categories");
  (c.categories || []).forEach(n => sel.add(new Option(n, n)));
  sel.value = cur;
}

document.querySelector("#products tbody").onclick = async e => {
  const act = e.target.dataset.act;
  if (!act) return;
  const tr_ = e.target.closest("tr"), id = tr_.dataset.id;
  if (act === "save") {
    const r = await api("/api/admin/products/" + id, {
      name: tr_.querySelector(".n").value, category: tr_.querySelector(".c").value,
      price: tr_.querySelector(".p").value}, "PUT");
    flash(msg, r);
    if (r._ok) loadCategories();
  } else if (confirm("Delete this product?")) {
    const r = await api("/api/admin/products/" + id, undefined, "DELETE");
    flash(msg, r);
    if (r._ok) { load(); loadCategories(); }
  }
};

onReady(() => {
  let timer;
  $("q").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(load, 250); });
  $("category").onchange = $("status").onchange = load;
  loadCategories();
  load();
});
