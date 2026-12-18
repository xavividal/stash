"use strict";

const TAG_LABELS = {
  "online": "Online",
  "app": "App",
  "open-source": "Open source",
  "api": "API",
  "español": "Español",
  "catalán": "Català",
};

const state = { q: "", cat: "", tag: "" };
let categories = [];
let links = [];

const $ = (sel) => document.querySelector(sel);

const normalize = (s) =>
  (s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

const escapeHtml = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

// Wraps the search terms in <mark>, matching without accents or case.
function highlight(text, terms) {
  const safe = escapeHtml(text);
  if (!terms.length) return safe;
  const plain = normalize(text);
  const ranges = [];
  for (const t of terms) {
    let i = plain.indexOf(t);
    while (i !== -1) {
      ranges.push([i, i + t.length]);
      i = plain.indexOf(t, i + t.length);
    }
  }
  if (!ranges.length) return safe;
  ranges.sort((a, b) => a[0] - b[0]);
  let out = "";
  let pos = 0;
  for (const [start, end] of ranges) {
    if (start < pos) continue;
    out += escapeHtml(text.slice(pos, start)) + "<mark>" + escapeHtml(text.slice(start, end)) + "</mark>";
    pos = end;
  }
  return out + escapeHtml(text.slice(pos));
}

function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  state.q = p.get("q") || "";
  state.cat = p.get("cat") || "";
  state.tag = p.get("tag") || "";
}

function writeHash() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.cat) p.set("cat", state.cat);
  if (state.tag) p.set("tag", state.tag);
  const hash = p.toString();
  history.replaceState(null, "", hash ? "#" + hash : location.pathname + location.search);
}

function matches(link, terms) {
  if (state.tag && !link.tags.includes(state.tag)) return false;
  return terms.every((t) => link._text.includes(t));
}

function renderCats(visibleByCat, total) {
  const items = [{ slug: "", name: "Todo", icon: "✨", count: total }].concat(
    categories.map((c) => ({ ...c, count: visibleByCat[c.slug] || 0 }))
  );
  $("#cats").innerHTML = items
    .map(
      (c) => `<li><button type="button" data-cat="${c.slug}" aria-pressed="${state.cat === c.slug}">
        <span aria-hidden="true">${c.icon}</span>${escapeHtml(c.name)}
        <span class="cats__count">${c.count}</span></button></li>`
    )
    .join("");
}

function renderTags() {
  const used = new Set(links.flatMap((l) => l.tags));
  $("#tags").innerHTML = Object.entries(TAG_LABELS)
    .filter(([slug]) => used.has(slug))
    .map(
      ([slug, label]) =>
        `<button type="button" class="chip" data-tag="${slug}" aria-pressed="${state.tag === slug}">${label}</button>`
    )
    .join("");
}

function card(link, terms) {
  const host = hostOf(link.url);
  const initial = escapeHtml(link.name.charAt(0).toUpperCase());
  return `<a class="card" href="${escapeHtml(link.url)}" target="_blank" rel="noopener noreferrer">
    <span class="card__icon" aria-hidden="true"><img src="https://icons.duckduckgo.com/ip3/${escapeHtml(host)}.ico"
      alt="" loading="lazy" width="20" height="20" data-initial="${initial}"></span>
    <div class="card__body">
      <p class="card__name">${highlight(link.name, terms)}</p>
      <p class="card__desc">${highlight(link.description, terms)}</p>
      <p class="card__host">${highlight(host, terms)}</p>
    </div>
  </a>`;
}

function render() {
  const terms = normalize(state.q).split(/\s+/).filter(Boolean);
  const visible = links.filter((l) => matches(l, terms));

  const byCat = {};
  for (const l of visible) byCat[l.category] = (byCat[l.category] || 0) + 1;
  renderCats(byCat, visible.length);
  renderTags();

  const shown = state.cat ? visible.filter((l) => l.category === state.cat) : visible;

  let html = "";
  for (const cat of categories) {
    if (state.cat && cat.slug !== state.cat) continue;
    const inCat = shown.filter((l) => l.category === cat.slug);
    if (!inCat.length) continue;
    html += `<section class="group" id="${cat.slug}"><h2 class="group__title"><span aria-hidden="true">${cat.icon}</span>${escapeHtml(cat.name)}</h2>`;
    for (const sub of cat.subcategories) {
      const inSub = inCat.filter((l) => l.subcategory === sub.slug);
      if (!inSub.length) continue;
      const title = cat.subcategories.length > 1 ? `<h3 class="sub__title">${escapeHtml(sub.name)}</h3>` : "";
      html += `<div class="sub">${title}<div class="grid">${inSub.map((l) => card(l, terms)).join("")}</div></div>`;
    }
    html += "</section>";
  }

  $("#results").innerHTML = html;
  $("#empty").hidden = shown.length > 0;
  $("#summary").textContent =
    shown.length === links.length ? `${links.length} enlaces` : `${shown.length} de ${links.length} enlaces`;

  // Falls back to the initial when a site has no favicon.
  for (const img of document.querySelectorAll(".card__icon img")) {
    img.addEventListener("error", () => { img.parentElement.textContent = img.dataset.initial; }, { once: true });
  }
}

function update(changes) {
  Object.assign(state, changes);
  writeHash();
  render();
}

async function init() {
  const [cats, data] = await Promise.all([
    fetch("data/categories.json").then((r) => r.json()),
    fetch("data/links.json").then((r) => r.json()),
  ]);
  const subName = {};
  for (const c of cats) for (const s of c.subcategories) subName[c.slug + "/" + s.slug] = c.name + " " + s.name;

  links = data
    .filter((l) => l.status !== "dead")
    .map((l) => ({
      ...l,
      _text: normalize([l.name, l.description, hostOf(l.url), l.tags.join(" "), subName[l.category + "/" + l.subcategory]].join(" ")),
    }));

  // Categories with no links yet are kept in the data file but not shown.
  categories = cats.filter((c) => links.some((l) => l.category === c.slug));

  readHash();
  $("#q").value = state.q;
  render();

  $("#q").addEventListener("input", (e) => update({ q: e.target.value }));
  $("#cats").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-cat]");
    if (btn) {
      update({ cat: btn.dataset.cat });
      window.scrollTo({ top: 0 });
    }
  });
  $("#tags").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-tag]");
    if (btn) update({ tag: state.tag === btn.dataset.tag ? "" : btn.dataset.tag });
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== $("#q")) {
      e.preventDefault();
      $("#q").focus();
    } else if (e.key === "Escape" && document.activeElement === $("#q")) {
      update({ q: "" });
      $("#q").value = "";
    }
  });
  window.addEventListener("hashchange", () => {
    readHash();
    $("#q").value = state.q;
    render();
  });
}

init().catch((err) => {
  $("#summary").textContent = "No se han podido cargar los enlaces.";
  console.error(err);
});
