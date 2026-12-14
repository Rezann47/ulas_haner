"use strict";
// Kullanıcı içeriği her zaman textContent ile yazılır (XSS'e karşı).

const $ = (id) => document.getElementById(id);
let categories = [];
let page = 1;
let openDocId = null;
let draft = null;

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

function toast(message) {
  const t = $("toast");
  t.textContent = message;
  t.classList.add("show");
  clearTimeout(t.timer);
  t.timer = setTimeout(() => t.classList.remove("show"), 3500);
}

async function api(url, options) {
  const res = await fetch(url, options);
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = data && typeof data.detail === "string" ? data.detail : `İstek başarısız (${res.status})`;
    throw new Error(detail);
  }
  return data;
}

const jsonBody = (method, body) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

async function busy(button, task) {
  button.disabled = true;
  try { await task(); } catch (e) { toast(e.message); } finally { button.disabled = false; }
}

// ------------------------------------------------------------ sekmeler
document.querySelectorAll("nav button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("nav button, .tab").forEach((x) => x.classList.remove("active"));
  b.classList.add("active");
  $(b.dataset.tab).classList.add("active");
  if (b.dataset.tab === "belgeler") loadDocuments().catch((e) => toast(e.message));
  if (b.dataset.tab === "raporlar") loadReports().catch((e) => toast(e.message));
}));

async function loadCategories() {
  categories = await api("/api/categories");
  for (const id of ["category", "dlgCategory", "filter", "docCategory"]) {
    for (const c of categories) $(id).append(el("option", { value: c.id, textContent: c.label }));
  }
}

// ------------------------------------------------------------ yükleme
$("analyze").addEventListener("click", () => busy($("analyze"), async () => {
  const form = new FormData();
  const file = $("file").files[0];
  if (file) form.append("file", file);
  else form.append("text", $("text").value);
  draft = await api("/api/analyze", { method: "POST", body: form });

  const p = draft.prediction;
  const box = $("prediction");
  box.replaceChildren(...[
    el("p", {}, "Önerilen kategori: ", el("span", { className: "badge", textContent: p.label }),
      ` güven %${Math.round(p.confidence * 100)}`),
    p.low_confidence ? el("p", { className: "warn", textContent: "Model emin değil, lütfen kategoriyi elle kontrol edin." }) : null,
    ...p.alternatives.map((a) => bar(a.label, a.score, 1, `%${Math.round(a.score * 100)}`)),
    p.terms.length ? el("p", { className: "muted", textContent: "Kararda etkili kelimeler: " + p.terms.join(", ") }) : null,
  ].filter(Boolean));
  $("title").value = draft.title;
  $("category").value = p.category;
  $("content").textContent = draft.content;
  const masked = Object.entries(draft.masked).map(([k, v]) => `${v} ${k}`).join(", ");
  $("masked").textContent = masked ? `Maskelenen kişisel veri: ${masked}` : "Maskelenecek kişisel veri bulunmadı.";
  $("preview").classList.remove("hidden");
}));

$("save").addEventListener("click", () => busy($("save"), async () => {
  const chosen = $("category").value;
  const saved = await api("/api/documents", jsonBody("POST", {
    title: $("title").value || "Adsız belge",
    content: draft.content,
    // yalnızca öneri değiştirildiyse kategori gönderilir
    category: chosen === draft.prediction.category ? null : chosen,
    filename: draft.filename,
  }));
  toast(`Belge ${saved.id} numarasıyla kaydedildi.`);
  $("preview").classList.add("hidden");
  $("file").value = "";
  $("text").value = "";
}));

// ------------------------------------------------------------ arama
function resultCard(r) {
  const card = el("article", { className: "card result", tabIndex: 0 },
    el("h3", { textContent: r.title }),
    el("span", { className: "badge", textContent: r.label }),
    el("span", { className: "muted", textContent: ` belge ${r.id} · puan ${r.score}` }),
    el("p", { textContent: r.snippet }));
  card.addEventListener("click", () => openDocument(r.id));
  card.addEventListener("keydown", (e) => { if (e.key === "Enter") openDocument(r.id); });
  return card;
}

$("searchForm").addEventListener("submit", (event) => {
  event.preventDefault();
  busy(event.submitter || $("compare"), async () => {
    const params = new URLSearchParams({ q: $("q").value, method: $("method").value });
    if ($("filter").value) params.set("category", $("filter").value);
    const data = await api("/api/search?" + params);
    $("searchInfo").textContent = `${data.results.length} sonuç · ${data.duration_ms} ms`;
    $("results").className = "";
    $("results").replaceChildren(...data.results.map(resultCard));
    if (!data.results.length) $("results").append(el("p", { textContent: "Sonuç bulunamadı." }));
  });
});

$("compare").addEventListener("click", () => {
  if (!$("searchForm").reportValidity()) return;
  busy($("compare"), async () => {
    const data = await api("/api/compare?" + new URLSearchParams({ q: $("q").value }));
    const names = Object.fromEntries([...$("method").options].map((o) => [o.value, o.textContent]));
    $("searchInfo").textContent = "Her yöntemin ilk 5 sonucu (kategori süzgeci uygulanmaz).";
    $("results").className = "compare";
    $("results").replaceChildren(...data.map((m) => el("div", { className: "card" },
      el("h3", { textContent: names[m.method] }),
      el("span", { className: "muted", textContent: `${m.duration_ms} ms` }),
      el("ol", {}, ...m.results.map((r) => {
        const item = el("li", {}, el("span", { className: "badge", textContent: r.label }), " " + r.title);
        item.addEventListener("click", () => openDocument(r.id));
        return item;
      })),
      m.results.length ? null : el("p", { className: "muted", textContent: "Sonuç yok" }))));
  });
});

// ------------------------------------------------------------ belgeler
async function loadDocuments() {
  const params = new URLSearchParams({ page, size: 20 });
  if ($("docCategory").value) params.set("category", $("docCategory").value);
  if ($("docSource").value) params.set("source", $("docSource").value);
  const data = await api("/api/documents?" + params);
  $("docRows").replaceChildren(...data.items.map((d) => {
    const row = el("tr", { className: "clickable" },
      ...[d.id, d.title, d.label, d.confidence === null ? "-" : `%${Math.round(d.confidence * 100)}`,
        d.verified ? "✓" : ""].map((v) => el("td", { textContent: v })),
      el("td", {}, el("button", { textContent: "Aç" })));
    row.addEventListener("click", () => openDocument(d.id));
    return row;
  }));
  const last = Math.max(1, Math.ceil(data.total / data.size));
  $("pageInfo").textContent = `Sayfa ${data.page} / ${last} · ${data.total} belge`;
  $("prev").disabled = data.page <= 1;
  $("next").disabled = data.page >= last;
}

const reload = () => loadDocuments().catch((e) => toast(e.message));
$("prev").addEventListener("click", () => { page -= 1; reload(); });
$("next").addEventListener("click", () => { page += 1; reload(); });
$("docCategory").addEventListener("change", () => { page = 1; reload(); });
$("docSource").addEventListener("change", () => { page = 1; reload(); });

async function openDocument(id) {
  try {
    const d = await api(`/api/documents/${id}`);
    openDocId = id;
    $("dlgTitle").textContent = d.title;
    $("dlgMeta").textContent = `Belge ${d.id} · ${d.label}${d.verified ? " (onaylı)" : ""}`;
    $("dlgContent").textContent = d.content;
    $("dlgCategory").value = d.category;
    $("docDialog").showModal();
  } catch (e) { toast(e.message); }
}

$("dlgClose").addEventListener("click", () => $("docDialog").close());
$("dlgSave").addEventListener("click", () => busy($("dlgSave"), async () => {
  await api(`/api/documents/${openDocId}`, jsonBody("PATCH", { category: $("dlgCategory").value }));
  $("docDialog").close();
  toast("Kategori onaylandı.");
  if ($("belgeler").classList.contains("active")) await loadDocuments();
}));
$("dlgDelete").addEventListener("click", () => {
  if (!confirm("Belge kalıcı olarak silinsin mi?")) return;
  busy($("dlgDelete"), async () => {
    await api(`/api/documents/${openDocId}`, { method: "DELETE" });
    $("docDialog").close();
    toast("Belge silindi.");
    if ($("belgeler").classList.contains("active")) await loadDocuments();
  });
});

// ------------------------------------------------------------ raporlar
function bar(label, value, max, text) {
  const fill = el("span", { className: "fill" });
  fill.style.width = `${max ? (value / max) * 100 : 0}%`;
  return el("div", { className: "bar" }, el("span", { textContent: label }), el("div", {}, fill), el("span", { textContent: text }));
}

function table(headers, rows) {
  return el("table", {},
    el("thead", {}, el("tr", {}, ...headers.map((h) => el("th", { textContent: h })))),
    el("tbody", {}, ...rows.map((r) => el("tr", {}, ...r.map((v) => el("td", { textContent: v }))))));
}

async function loadReports() {
  const s = await api("/api/reports/summary");
  $("stats").replaceChildren(...[["Toplam belge", s.total], ["Yüklenen", s.uploaded], ["Onaylı", s.verified],
    ["Onayda öneri kabul", s.accepted], ["Düşük güvenli", s.low_confidence]]
    .map(([name, value]) => el("div", { className: "stat" }, el("b", { textContent: value }), name)));
  const max = Math.max(1, ...s.categories.map((c) => c.n));
  $("categoryBars").replaceChildren(...s.categories.map((c) => bar(c.label, c.n, max, c.n)));
  $("logTable").replaceChildren(table(["Yöntem", "Sorgu", "Ortalama ms", "Sonuçsuz"],
    s.searches.map((r) => [r.method, r.n, r.avg_ms, r.empty])));

  try {
    const m = await api("/api/reports/model");
    const sel = m.selected, f = m.final_test;
    $("modelInfo").textContent = `${sel.model} · ${sel.features} · kök: ${sel.stemmer} · eğitim ${sel.train_size} belge · ` +
      `el yazımı test (${sel.test_size} belge): doğruluk ${f.accuracy}, makro F1 ${f.macro_f1}`;
    const labels = Object.fromEntries(categories.map((c) => [c.id, c.label]));
    $("modelTable").replaceChildren(table(["Kategori", "Kesinlik", "Duyarlılık", "F1", "Örnek"],
      f.per_class.map((p) => [labels[p.category], p.precision, p.recall, p.f1, p.support])));
  } catch (e) { $("modelInfo").textContent = e.message; }

  try {
    const r = await api("/api/reports/search");
    $("searchEvalInfo").textContent = `${r.corpus_size} belge, ${r.query_count} sorgu. nDCG@10: ilk 10 sonucun sıralama kalitesi (1 en iyi).`;
    $("searchTable").replaceChildren(table(["Yöntem", "nDCG@10 (kelime sorgusu)", "nDCG@10 (anlam sorgusu)", "P@10", "MRR", "Ortanca ms"],
      Object.entries(r.quality).map(([m, q]) => [r.labels[m], q.anahtar.ndcg10, q.anlamsal.ndcg10, q.tumu.p10, q.tumu.mrr, r.latency[m].median_ms])));
  } catch (e) { $("searchEvalInfo").textContent = e.message; }
}

$("retrain").addEventListener("click", () => busy($("retrain"), async () => {
  toast("Model eğitiliyor…");
  const r = await api("/api/model/retrain", { method: "POST" });
  toast(`Eğitim bitti: ${r.verified_added} onaylı belge eklendi, test makro F1 = ${r.macro_f1}`);
  await loadReports();
}));

loadCategories().catch((e) => toast(e.message));
