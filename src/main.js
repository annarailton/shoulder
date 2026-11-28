import "./style.css";
import { makeViewer } from "./viewer.js";
import { createQuiz } from "./quiz.js";

const $ = (selector) => document.querySelector(selector);
const paths = {
  search: '<circle cx="10" cy="10" r="6.5"/><path d="m15 15 5 5"/>',
  eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.4"/>',
  off: '<path d="m3 3 18 18M10 6.2c7-1.4 12 5.8 12 5.8a18 18 0 0 1-3 3.4M6 7.6A17 17 0 0 0 2 12s3.5 6 10 6a13 13 0 0 0 4.1-.7"/>',
  chevron: '<path d="m9 5 7 7-7 7"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  minus: '<path d="M5 12h14"/>',
  plus: '<path d="M5 12h14M12 5v14"/>',
  home: '<path d="m3.5 11 8.5-7.5 8.5 7.5M6 10v10h12V10"/>',
  list: '<path d="M8 6h12M8 12h12M8 18h12M3 6h1M3 12h1M3 18h1"/>',
  frame: '<path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>',
};
function icon(name) {
  return (
    '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">' +
    paths[name] +
    "</svg>"
  );
}
for (const node of document.querySelectorAll("[data-icon]"))
  node.innerHTML = icon(node.dataset.icon);

const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
for (const button of document.querySelectorAll('[aria-haspopup="dialog"]')) {
  const dialog = document.getElementById(button.getAttribute("aria-controls"));
  button.onclick = () => dialog.showModal();
  dialog.querySelector("[data-dialog-close]").onclick = () => dialog.close();
  dialog.addEventListener("click", (e) => {
    if (e.target === dialog) dialog.close();
  });
}

async function start() {
  const response = await fetch("/atlas/catalog.json");
  if (!response.ok) throw new Error("The anatomy catalogue could not load.");
  const catalog = await response.json();
  $("#why-description").textContent = catalog.about.description;
  $("#why-metal-work").textContent = catalog.about.metalWork;
  const items = new Map(
    catalog.entries.map((e) => [e.id, { ...e, ids: [e.id] }]),
  );
  for (const [id, family] of Object.entries(catalog.families)) {
    const members = catalog.entries.filter((e) => e.parent === id);
    const children = members.map((entry) => entry.id);
    items.set(id, {
      ...family,
      id,
      children,
      ids: items.has(id) ? [id, ...children] : children,
      layer: members[0].layer,
      family: true,
    });
  }
  const order = [
    "bones",
    "muscles",
    "metal-work",
    "cartilages",
    "joints-ligaments",
    "tendons-fascia",
    "bursae",
  ];
  const layers = order.map((id) => ({
    ...catalog.layers.find((layer) => layer.id === id),
    ids: catalog.entries
      .filter((entry) => entry.layer === id)
      .map((entry) => entry.id),
  }));
  const sorted = (a, b) =>
    a.name.localeCompare(b.name, "en", { numeric: true });
  const roots = [...items.values()].filter((e) => !e.parent).sort(sorted);
  const muscleRoots = roots.filter((e) => e.layer === "muscles");
  const muscleGroups = [
    {
      id: "muscles-chest",
      name: "Chest",
      names: ["Pectoralis major", "Pectoralis minor", "Serratus anterior", "Subclavius"],
    },
    {
      id: "muscles-shoulder",
      name: "Shoulder & upper back",
      names: [
        "Deltoid", "Infraspinatus", "Latissimus dorsi", "Levator scapulae",
        "Rhomboid major", "Rhomboid minor", "Subscapularis", "Supraspinatus",
        "Teres major", "Teres minor", "Trapezius",
      ],
    },
    {
      id: "muscles-upper-arm",
      name: "Upper arm",
      names: ["Anconeus", "Biceps brachii", "Brachialis", "Coracobrachialis", "Triceps brachii"],
    },
    { id: "muscles-forearm", name: "Forearm" },
  ];
  const groupByRoot = new Map();
  for (const group of muscleGroups) {
    group.roots = muscleRoots.filter((entry) =>
      group.names ? group.names.includes(entry.name) : !groupByRoot.has(entry.id),
    );
    group.ids = group.roots.flatMap((entry) => entry.ids);
    for (const entry of group.roots) groupByRoot.set(entry.id, group.id);
  }
  const visibilityGroups = new Map(
    [...layers, ...muscleGroups].map((group) => [group.id, group]),
  );
  const expanded = new Set(["muscles"]);
  const collapsedMatches = new Set();
  let selected = null;
  let hiddenOnly = false;
  let query = "";
  let view;
  let quizMode = false;
  let quizHeaders = async () => ({});
  const quiz = createQuiz(detail, () => quizHeaders());
  const canRecord = () => quizMode && selected && items.get(selected).layer !== "metal-work" && quiz.verdict === null;
  function drawer(open) {
    $("#library").classList.toggle("open", open);
    $("#drawer-open").setAttribute("aria-expanded", String(open));
    if (open) $("#drawer-close").focus();
  }
  $("#drawer-open").onclick = () => drawer(true);
  $("#drawer-close").onclick = () => {
    drawer(false);
    $("#drawer-open").focus();
  };
  function choose(id, fromList = false) {
    quiz.reset();
    selected = id;
    if (id && !fromList && !quizMode) {
      const entry = items.get(id);
      expanded.add(entry.layer);
      const group = groupByRoot.get(entry.parent || id);
      if (group) expanded.add(group);
      if (entry.parent) expanded.add(entry.parent);
    }
    if (id && matchMedia("(max-width:720px)").matches) drawer(false);
    detail();
    view.select(id ? items.get(id).ids : []);
    tree();
    if (!fromList && id) {
      const row = $("#tree .active");
      if (row) row.scrollIntoView({ block: "nearest" });
    }
  }
  view = await makeViewer($("#viewport"), catalog, {
    pick: (id) => choose(id),
    view: (name) => {
      for (const b of document.querySelectorAll("[data-view]"))
        b.setAttribute("aria-pressed", String(b.dataset.view === name));
    },
  });
  function allHidden(ids) {
    return ids.every((id) => view.hidden.has(id));
  }
  function visibility(ids, show = allHidden(ids)) {
    view.visibility(ids, show);
    detail();
    tree();
  }
  function detail() {
    const panel = $("#detail");
    panel.hidden = !selected && !quizMode;
    if (!selected) {
      panel.textContent = quizMode ? "Select a structure to identify." : "";
      return;
    }
    const entry = items.get(selected);
    const layer = layers.find((l) => l.id === entry.layer);
    const isHidden = allHidden(entry.ids);
    if (quizMode && quiz.verdict === null) {
      const canGrade = entry.layer !== "metal-work";
      const recording = quiz.phase === "recording";
      const busy = quiz.phase === "grading" || quiz.phase === "requesting";
      panel.innerHTML =
        '<p role="status">' + esc(quiz.message || (canGrade
          ? "Hold Space to name the highlighted structure."
          : "Select an anatomical structure to record an answer.")) + '</p>' +
        '<div class="detail-tools">' +
        (canGrade ? '<button class="primary" data-action="record" aria-keyshortcuts="Space" ' +
          (busy ? "disabled" : "") + '>' + (recording ? "Stop and submit" : "Record answer") + '</button>' : "") +
        '<button data-action="visibility" aria-keyshortcuts="H">' + icon(isHidden ? "eye" : "off") +
        (isHidden ? "Restore" : "Hide") + '</button></div>';
      return;
    }
    panel.innerHTML =
      (quizMode ? '<p class="quiz-verdict" role="status">' +
        (quiz.verdict.matches ? '<span aria-hidden="true">✅</span> Correct' : '<span aria-hidden="true">❌</span> Incorrect') +
        '</p><p class="quiz-transcript"><strong>You said</strong> ' +
        (quiz.verdict.transcript ? '“' + esc(quiz.verdict.transcript) + '”' : 'No speech detected.') + '</p>' : "") +
      '<div class="detail-category"><i class="swatch" style="background:' +
      layer.color +
      '"></i>' +
      esc(layer.name) +
      "</div>" +
      '<button class="icon detail-x" data-action="close" aria-label="Clear selection">' +
      icon("close") +
      "</button>" +
      '<h2 class="structure-title">' +
      esc(entry.name) +
      "</h2>" +
      (entry.latin ? '<p class="latin" lang="la">' + esc(entry.latin) + "</p>" : "") +
      '<p class="detail-copy"><strong>Function</strong>' +
      esc(entry.action) +
      "</p>" +
      (entry.attachments
        ? '<p class="detail-copy"><strong>Attachments</strong>' +
          esc(entry.attachments) +
          "</p>"
        : "") +
      '<div class="detail-tools"><button class="primary" data-action="visibility" aria-keyshortcuts="H" title="' +
      (isHidden ? "Restore (H)" : "Hide (H)") +
      '">' +
      icon(isHidden ? "eye" : "off") +
      (isHidden ? "Restore" : "Hide") +
      "</button>" +
      '<button data-action="frame" ' +
      (isHidden ? "disabled" : "") +
      ">" +
      icon("frame") +
      "Frame</button></div>";
  }
  $("#detail").onclick = (e) => {
    const action = e.target.closest("button")?.dataset.action;
    if (action === "record" && canRecord()) {
      if (quiz.phase === "recording") quiz.submit("button");
      else quiz.record(selected, "button");
    }
    if (action === "close") choose(null);
    if (action === "visibility") visibility(items.get(selected).ids);
    if (action === "frame")
      view.frame(items.get(selected).ids.filter((i) => !view.hidden.has(i)));
  };
  function matches(e) {
    const synonyms =
      e.parent === "deltoid"
        ? {
            "Anterior deltoid": "clavicular",
            "Middle deltoid": "acromial",
            "Posterior deltoid": "spinal",
          }[e.name]
        : "";
    return [e.name, e.latin, e.aliases, synonyms].join(" ")
      .toLowerCase()
      .includes(query);
  }
  function chevron(open) {
    return (
      '<span class="chev ' +
      (open ? "open" : "") +
      '">' +
      icon("chevron") +
      "</span>"
    );
  }
  function eyeButton(entry, group = false) {
    const allOff = allHidden(entry.ids);
    const partial = !allOff && entry.ids.some((id) => view.hidden.has(id));
    const restore = allOff || (group && hiddenOnly && !quizMode);
    const name = group ? "all " + entry.name.toLowerCase() : entry.name;
    const label = esc((restore ? "Restore " : "Hide ") + name);
    const style = partial ? "eye mixed" : "eye";
    const action = group ? "layer-toggle" : "toggle";
    return `<button class="${style}" data-${action}="${esc(entry.id)}"
      title="${label}" aria-label="${label}">${icon(restore ? "off" : "eye")}</button>`;
  }
  function row(e, child, open = false) {
    const id = esc(e.id),
      name = esc(e.name);
    return (
      '<div class="tree-row ' +
      (child ? "child " : "") +
      (e.family ? "" : "leaf ") +
      (selected === e.id ? "active " : "") +
      (allHidden(e.ids) ? "off" : "") +
      '">' +
      (e.family
        ? '<button class="toggle-branch" data-branch="' +
          id +
          '" aria-label="Expand or collapse ' +
          name +
          '" aria-expanded="' +
          open +
          '">' +
          chevron(open) +
          "</button>"
        : "") +
      '<button class="tree-label" data-select="' +
      id +
      '" aria-pressed="' +
      (selected === e.id) +
      '">' +
      name +
      "</button>" +
      eyeButton(e) +
      "</div>"
    );
  }
  function isOpen(id) {
    return query || hiddenOnly ? !collapsedMatches.has(id) : expanded.has(id);
  }
  function structureRows(entries, groupMatches = false) {
    let count = 0,
      rows = "";
    for (const e of entries) {
      const rootMatches = groupMatches || matches(e);
      if (e.family) {
        const children = e.children
          .map((id) => items.get(id))
          .filter(
            (c) =>
              (!hiddenOnly || view.hidden.has(c.id)) &&
              (rootMatches || matches(c)),
          )
          .sort(sorted);
        const ownSurfaceMatches =
          e.ids.includes(e.id) && rootMatches &&
          (!hiddenOnly || view.hidden.has(e.id));
        if (!children.length && !ownSurfaceMatches) continue;
        count += children.length + Number(ownSurfaceMatches);
        const opened = isOpen(e.id);
        rows += row(e, false, opened);
        if (opened) rows += children.map((c) => row(c, true)).join("");
      } else if ((!hiddenOnly || view.hidden.has(e.id)) && rootMatches) {
        count++;
        rows += row(e, false);
      }
    }
    return { count, rows };
  }
  function section(group, { count, rows }) {
    if (!count) return "";
    const opened = isOpen(group.id);
    return (
      '<div class="layer"><div class="layer-header"><button class="layer-head" data-branch="' +
      group.id +
      '" aria-expanded="' +
      opened +
      '">' +
      chevron(opened) +
      (group.color
        ? '<i class="swatch" style="background:' + group.color + '"></i>'
        : "") +
      esc(group.name) +
      "</button>" +
      eyeButton(group, true) +
      '<span class="qty">' +
      count +
      "</span></div>" +
      (opened ? rows : "") +
      "</div>"
    );
  }
  function tree() {
    const treeNode = $("#tree");
    const focus = document.activeElement;
    const focusKey =
      treeNode.contains(focus) && Object.entries(focus.dataset)[0];
    const markup = layers
      .map((layer) => {
        if (quizMode) return '<div class="layer-header"><span class="layer-head"><i class="swatch" style="background:' +
          layer.color + '"></i>' + esc(layer.name) + '</span>' + eyeButton(layer, true) + '</div>';
        if (layer.id !== "muscles")
          return section(
            layer,
            structureRows(roots.filter((entry) => entry.layer === layer.id)),
          );
        const groups = muscleGroups.map((group) => {
          const result = structureRows(group.roots, matches(group));
          return { count: result.count, rows: section(group, result) };
        });
        return section(layer, {
          count: groups.reduce((sum, group) => sum + group.count, 0),
          rows:
            '<div class="muscle-groups">' +
            groups.map((group) => group.rows).join("") +
            "</div>",
        });
      })
      .join("");
    treeNode.innerHTML =
      markup ||
      '<p class="empty">' +
        (query
          ? "No structures match your search."
          : "Structures you hide will appear here.") +
        "</p>";
    if (focusKey)
      treeNode
        .querySelector(
          "[data-" + focusKey[0] + '="' + CSS.escape(focusKey[1]) + '"]',
        )
        ?.focus({ preventScroll: true });
    $("#total").textContent = catalog.entries.length;
    $("#hidden-count").textContent = view.hidden.size;
    $("#all").setAttribute("aria-pressed", String(!hiddenOnly));
    $("#hidden").setAttribute("aria-pressed", String(hiddenOnly));
  }
  $("#tree").onclick = (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.branch) {
      const id = b.dataset.branch;
      const toggles = query || hiddenOnly ? collapsedMatches : expanded;
      if (toggles.has(id)) toggles.delete(id);
      else toggles.add(id);
      tree();
    }
    if (b.dataset.select) choose(b.dataset.select, true);
    if (b.dataset.toggle) visibility(items.get(b.dataset.toggle).ids);
    if (b.dataset.layerToggle) {
      const group = visibilityGroups.get(b.dataset.layerToggle);
      visibility(group.ids, (!quizMode && hiddenOnly) || allHidden(group.ids));
    }
  };
  $("#search").oninput = (e) => {
    query = e.target.value.trim().toLowerCase();
    collapsedMatches.clear();
    tree();
  };
  $("#all").onclick = () => {
    hiddenOnly = false;
    collapsedMatches.clear();
    tree();
  };
  $("#hidden").onclick = () => {
    hiddenOnly = true;
    collapsedMatches.clear();
    tree();
  };
  $("#zoom-in").onclick = () => view.zoom(0.8);
  function setQuizMode(enabled) {
    quizMode = enabled;
    $("#quiz-toggle").setAttribute("aria-pressed", String(quizMode));
    for (const element of document.querySelectorAll(".search, .tabs, #total")) element.hidden = quizMode;
    $("#library h2").textContent = quizMode ? "Layers" : "Structures";
    choose(null);
  }
  let requestQuizAccess = () => setQuizMode(true);
  if (!import.meta.env.DEV) {
    const { bindQuizSignIn } = await import("./auth.js");
    requestQuizAccess = bindQuizSignIn({
      enter(getHeaders) {
        quizHeaders = getHeaders;
        setQuizMode(true);
      },
      leave() {
        if (quizMode) setQuizMode(false);
      },
    });
  }
  $("#quiz-toggle").hidden = false;
  $("#quiz-toggle").onclick = () => {
    if (quizMode) setQuizMode(false);
    else requestQuizAccess();
  };
  $("#zoom-out").onclick = () => view.zoom(1.25);
  $("#home").onclick = () => view.preset("home");
  for (const b of document.querySelectorAll("[data-view]"))
    b.onclick = () => view.preset(b.dataset.view);
  document.addEventListener("keydown", (e) => {
    if ($("dialog[open]")) return;
    if (e.code === "Space" && canRecord() && !e.ctrlKey && !e.metaKey && !e.altKey &&
        !e.isComposing && !e.target.isContentEditable &&
        !e.target.closest("input, textarea, select, a, button:not([data-action=record])")) {
      e.preventDefault();
      if (!e.repeat) quiz.record(selected, "keyboard");
    }
    if (e.key === "Escape") {
      if ($("#library").classList.contains("open")) drawer(false);
      else if (document.activeElement !== $("#search")) choose(null);
    }
    if (
      selected &&
      e.key.toLowerCase() === "h" &&
      !e.ctrlKey &&
      !e.metaKey &&
      !e.altKey &&
      !e.isComposing &&
      !e.repeat &&
      !e.target.closest("input, textarea, select") &&
      !e.target.isContentEditable
    ) {
      e.preventDefault();
      visibility(items.get(selected).ids);
    }
  });
  document.addEventListener("keyup", e => {
    if (quizMode && e.code === "Space") quiz.submit("keyboard");
  });
  tree();
  $("#loading").hidden = true;
}
start().catch((error) => {
  console.error(error);
  $("#loading").textContent =
    "Unable to load the 3D atlas. Check your connection and WebGL, then reload.";
});
