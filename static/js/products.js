let LIST = [], LOW = 5;

function render() {
  const grid = $("grid");
  grid.innerHTML = "";
  LIST.forEach(p => {
    const st = p.stock === 0 ? ["out", "status_out"] : (p.stock <= LOW ? ["low", "status_low"] : ["", "status_in"]);
    const d = document.createElement("div");
    d.className = "pcard";
    d.innerHTML = `<b>${esc(p.name)}</b><small>${esc(p.category)}</small><span class="price">${money(p.price)}</span>` +
      `<span class="badge ${st[0]}">${esc(tr(st[1]))}${p.stock > 0 && p.stock <= LOW ? " (" + p.stock + ")" : ""}</span>`;
    grid.appendChild(d);
  });
}

async function load() {
  const qs = new URLSearchParams({q: $("q").value, category: $("category").value, status: $("status").value});
  const r = await api("/api/products?" + qs);
  LIST = r.products || [];
  LOW = r.low || 5;
  render();
}

onReady(async () => {
  const c = await api("/api/categories");
  (c.categories || []).forEach(name => $("category").add(new Option(name, name)));
  let timer;
  $("q").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(load, 250); });
  $("category").onchange = $("status").onchange = load;
  document.addEventListener("langchange", render);
  load();
});
