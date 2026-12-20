"use strict";

let STATE = null;
let SCHED_DATA = null;
let AGY_DATA = null;
let SELECTED_DAY = null;
let ACTIVE_PATHWAY_ID = "";
let CURRENT_TAB = "overview";
let PREVIEW_DRAFT = null;
let CURRENT_PREVIEW = "";
let PREVIEW_RAW = "";
let PREVIEW_MODE = "rendered";
let PREVIEW_FS = false;
let GRAPH_FS = false;
let VAULT_CAT = "all";
let VAULT_VIEW = "reader";
let LAUNCH_CWD = "";
let CWD_MODAL_DIR = "~";
let PENDING_LAUNCH = null;
let CMD_OS = "auto";
let CMD_CAT = "all";
let CMD_FAVS = false;
let CMD_VIEW = "commands";
let PKG_INSTALLED_ONLY = false;
let PLUGIN_TAB = "store";
let PLUGIN_STORE_OVERRIDE = null;
let ACTIVE_PKG_ID = null;
let PKG_STAGE_FILTER = "all";
let PKG_SHOW_ALL_OS = false;
const EXPANDED_CMDS = new Set();
const EXPANDED_PKGS = new Set();
let ACCT_MODAL_PLAT = "agy";
let GRAPH_DATA = null;
let GRAPH_POS = new Map();
let GRAPH_SELECTED = null;
let GRAPH_HOVER = null;
let GRAPH_DRAG = null;
let GRAPH_ANIM_ID = 0;
let GRAPH_ALPHA = 0;
let GRAPH_PHASE = 0;
let GRAPH_VIS_NODES = [];
let GRAPH_VIS_EDGES = [];
let GRAPH_ANCHORS = new Map();
let GRAPH_NODE_ELS = new Map();
let GRAPH_EDGE_ELS = [];
let GRAPH_AGENT_FILTER = "all";
let GRAPH_TF = { tx: 0, ty: 0, scale: 1 };
const OPEN_UNITS = new Set();
const OPEN_TREE_KEYS = new Set();

const TAB_HEADERS = {
  overview: {
    eyebrow: "Obsidian command studio",
    title: "Command gate",
    sub: "Study pathways, daily blocks, multi-account agent sessions, and API key routing",
  },
  study: {
    eyebrow: "Curated & custom syllabi",
    title: "Study pathways",
    sub: "Track progress across built-in and custom structured roadmaps",
  },
  routine: {
    eyebrow: "Time & discipline ledger",
    title: "Routine & habits",
    sub: "Weekly recurring blocks, stopwatch logging, pinned to-dos, and weekly consistency",
  },
  vaults: {
    eyebrow: "Knowledge workspaces",
    title: "Notes & inbox",
    sub: "Browse Markdown vaults, Canvas diagrams, and queued web clippings",
  },
  commands: {
    eyebrow: "Host-OS terminal studio",
    title: "Command & Terminal Help Center",
    sub: "OS-filtered everyday commands, custom macros, and clickable install-to-uninstall package playbooks",
  },
  agents: {
    eyebrow: "Multi-account foundry",
    title: "Agents & keys",
    sub: "Connect or disconnect agent CLIs, launch isolated accounts, and route API keys",
  },
  plugins: {
    eyebrow: "Sandboxed foundry",
    title: "Plugins & Store",
    sub: "Browse community packs, pin SHA-256 trust, sync desktop accent themes, and scaffold extensions",
  },
  settings: {
    eyebrow: "System configuration",
    title: "Runtime settings",
    sub: "Host binding, browser webapp profile, terminal launcher, and Markdown sync",
  },
};

function el(tag, props, children) {
  const node = document.createElement(tag);
  if (props) {
    Object.entries(props).forEach(([k, v]) => {
      if (v === null || v === undefined) return;
      if (k === "className") node.className = v;
      else if (k === "textContent") node.textContent = v;
      else if (k === "dataset" && v && typeof v === "object") Object.assign(node.dataset, v);
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2).toLowerCase(), v);
      else if (k === "style" && typeof v === "string") node.setAttribute("style", v);
      else if (k in node && k !== "list") node[k] = v;
      else node.setAttribute(k, String(v));
    });
  }
  (children || []).forEach(ch => {
    if (ch !== null && ch !== undefined) {
      node.appendChild(typeof ch === "string" ? document.createTextNode(ch) : ch);
    }
  });
  return node;
}

function svgEl(tag, attrs, children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  if (attrs) {
    Object.entries(attrs).forEach(([k, v]) => {
      if (v !== null && v !== undefined) node.setAttribute(k, String(v));
    });
  }
  (children || []).forEach(ch => {
    if (ch) node.appendChild(ch);
  });
  return node;
}

function svgIcon(symbolId) {
  const s = svgEl("svg", { class: "ico", "aria-hidden": "true" });
  s.appendChild(svgEl("use", { href: "#" + symbolId }));
  return s;
}

function clearNode(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.style.display = "block";
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => { toast.style.display = "none"; }, 3600);
}

async function safeAction(fn) {
  try {
    await fn();
  } catch (e) {
    showToast(e && e.message ? e.message : String(e));
  }
}

async function apiGet(path) {
  const res = await fetch(path);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

async function apiPost(path, payload) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload || {}),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

let _GATE_TIMERS = [];

function clearGateTimers() {
  _GATE_TIMERS.forEach(t => clearTimeout(t));
  _GATE_TIMERS = [];
}

function finishGateIntro() {
  clearGateTimers();
  const root = document.documentElement;
  root.classList.remove("hg-gate-boot", "hg-gate-unlock", "hg-gate-part");
  try {
    sessionStorage.setItem("hg_threshold_opened", "1");
  } catch (e) {}
}

function runGateIntro(force = false) {
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) {
    finishGateIntro();
    return;
  }
  const root = document.documentElement;
  if (!force && !root.classList.contains("hg-gate-boot")) return;

  clearGateTimers();
  if (force) {
    root.classList.remove("hg-gate-unlock", "hg-gate-part", "hg-gate-boot");
    void root.offsetWidth;
    root.classList.add("hg-gate-boot");
  }

  _GATE_TIMERS.push(setTimeout(() => root.classList.add("hg-gate-unlock"), 820));
  _GATE_TIMERS.push(setTimeout(() => {
    root.classList.add("hg-gate-part");
    try { sessionStorage.setItem("hg_threshold_opened", "1"); } catch (e) {}
  }, 1360));
  _GATE_TIMERS.push(setTimeout(finishGateIntro, 2860));
}

function skipGateIntro() {
  const root = document.documentElement;
  if (!root.classList.contains("hg-gate-boot") || root.classList.contains("hg-gate-part")) return;
  clearGateTimers();
  root.classList.add("hg-gate-unlock", "hg-gate-part");
  try { sessionStorage.setItem("hg_threshold_opened", "1"); } catch (e) {}
  _GATE_TIMERS.push(setTimeout(finishGateIntro, 1050));
}

function initChronoTicks() {
  const ticksHost = document.getElementById("ov-focus-ticks");
  if (!ticksHost) return;
  clearNode(ticksHost);
  const cx = 72, cy = 72;
  for (let i = 0; i < 60; i++) {
    const major = i % 5 === 0;
    const rad = ((i * 6 - 90) * Math.PI) / 180;
    const rOuter = 67;
    const rInner = major ? 61 : 64;
    ticksHost.appendChild(
      svgEl("line", {
        x1: (cx + Math.cos(rad) * rInner).toFixed(2),
        y1: (cy + Math.sin(rad) * rInner).toFixed(2),
        x2: (cx + Math.cos(rad) * rOuter).toFixed(2),
        y2: (cy + Math.sin(rad) * rOuter).toFixed(2),
        stroke: major ? "rgba(239,234,228,0.28)" : "rgba(239,234,228,0.1)",
        "stroke-width": major ? "1.5" : "1",
      })
    );
  }
}

function switchTab(name, syncHash = true) {
  const valid = document.getElementById("tab-" + name) ? name : "overview";
  CURRENT_TAB = valid;
  GUIDE_ACTIVE_STEP = 0;
  if (PREVIEW_FS && valid !== "vaults") toggleVaultFullscreen(false);
  if (GRAPH_FS && valid !== "vaults") toggleGraphFullscreen(false);
  if (valid === "vaults" && VAULT_VIEW === "graph") {
    if (!GRAPH_DATA) safeAction(() => loadVaultGraph(false));
    else startGraphLoop();
  } else {
    stopGraphLoop();
  }
  document.querySelectorAll("#nav button").forEach(b => {
    const isAct = b.dataset.tab === valid;
    b.classList.toggle("active", isAct);
    if (isAct) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  document.querySelectorAll(".section").forEach(s => s.classList.toggle("active", s.id === "tab-" + valid));

  const meta = TAB_HEADERS[valid] || TAB_HEADERS.overview;
  const eb = document.getElementById("page-eyebrow");
  const pt = document.getElementById("page-title");
  const ps = document.getElementById("page-sub");
  const topBtn = document.getElementById("btn-new-pathway-top");
  if (eb) eb.textContent = meta.eyebrow;
  if (pt) pt.textContent = meta.title;
  if (ps) ps.textContent = meta.sub;
  if (topBtn) topBtn.style.display = valid === "overview" ? "inline-flex" : "none";

  const nav = document.getElementById("nav");
  if (nav && nav.scrollWidth > nav.clientWidth) {
    const actBtn = nav.querySelector("button.active");
    if (actBtn) {
      nav.scrollLeft = Math.max(0, actBtn.offsetLeft - (nav.clientWidth - actBtn.clientWidth) / 2);
    }
  }

  renderPageGuide();

  if (syncHash && location.hash !== "#" + valid) {
    history.replaceState(null, "", "#" + valid);
  }
  try {
    if (!STATE || !STATE.settings || STATE.settings.rememberLastTab !== false) {
      localStorage.setItem("hg_last_tab", valid);
    }
  } catch (e) {}
}

function getDismissedGuides() {
  const arr = (STATE && STATE.settings && STATE.settings.dismissedGuides) || [];
  return Array.isArray(arr) ? arr : [];
}

async function setGuideDismissed(tabId, dismiss) {
  const cur = new Set(getDismissedGuides());
  if (dismiss) cur.add(tabId);
  else cur.delete(tabId);
  const res = await apiPost("/api/settings", { dismissedGuides: [...cur] });
  if (res && res.settings && STATE) {
    STATE.settings = res.settings;
  }
  renderPageGuide();
}

const GUIDE_TAB_ORDER = ["overview", "study", "routine", "vaults", "commands", "agents", "plugins", "settings"];
const GUIDE_TAB_LABELS = {
  overview: "Overview",
  study: "Study Hub",
  routine: "Routine",
  vaults: "Notes",
  commands: "Commands",
  agents: "Agents",
  plugins: "Plugins",
  settings: "Settings",
};
let GUIDE_ACTIVE_STEP = 0;
let GUIDE_SPOTLIGHT_TIMER = 0;

function getGuideManualChecks() {
  try {
    const raw = localStorage.getItem("hg_guide_checks");
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch (e) {
    return {};
  }
}

function toggleGuideStepCheck(tabId, stepIdx) {
  const map = getGuideManualChecks();
  const cur = new Set(Array.isArray(map[tabId]) ? map[tabId] : []);
  if (cur.has(stepIdx)) cur.delete(stepIdx);
  else cur.add(stepIdx);
  map[tabId] = [...cur];
  try {
    localStorage.setItem("hg_guide_checks", JSON.stringify(map));
  } catch (e) {}
  renderPageGuide();
}

function spotlightTarget(selector, preAction) {
  if (typeof preAction === "function") preAction();
  requestAnimationFrame(() => {
    const target = selector ? document.querySelector(selector) : null;
    if (!target) return;
    target.scrollIntoView({ behavior: "smooth", block: "center" });
    document.querySelectorAll(".hg-spotlight").forEach(node => node.classList.remove("hg-spotlight"));
    target.classList.add("hg-spotlight");
    if (typeof target.focus === "function" && ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(target.tagName)) {
      target.focus({ preventScroll: true });
    }
    if (GUIDE_SPOTLIGHT_TIMER) clearTimeout(GUIDE_SPOTLIGHT_TIMER);
    GUIDE_SPOTLIGHT_TIMER = setTimeout(() => target.classList.remove("hg-spotlight"), 1700);
  });
}

function loadSampleSyllabusTemplate() {
  switchTab("study");
  showPathwayBuilder(true);
  const titleEl = document.getElementById("pw-title");
  const catEl = document.getElementById("pw-cat");
  const detailsEl = document.getElementById("pw-details");
  const rawEl = document.getElementById("pw-raw");
  if (titleEl && !titleEl.value.trim()) titleEl.value = "Distributed Systems & Storage";
  if (catEl) catEl.value = "engineering";
  if (detailsEl && !detailsEl.value.trim()) detailsEl.value = "Consensus, replication, WAL storage engines, and fault tolerance";
  if (rawEl && !rawEl.value.trim()) {
    rawEl.value = [
      "Unit 1: Time, Clocks & Consensus",
      "- Logical & vector clocks: Lamport timestamps and partial ordering",
      "- Raft consensus: Leader election, term safety & log replication",
      "- Paxos & viewstamped replication: Quorums and split-vote recovery",
      "",
      "Unit 2: Storage Engines & Indexing",
      "- B-Trees vs LSM-Trees: Compaction, SSTables & write amplification",
      "- Write-Ahead Logging (WAL): Crash recovery & checkpoints",
      "",
      "Unit 3: Partitioning & Fault Tolerance",
      "- Consistent hashing & virtual nodes",
      "- Two-phase commit vs Saga orchestration",
    ].join("\n");
  }
  spotlightTarget("#btn-pw-local");
  showToast("Loaded sample syllabus outline — click Local parse or Generate preview");
}

function getGuideSpec(tabId) {
  const paths = (STATE && STATE.pathways) || [];
  const plats = (STATE && STATE.platforms) || [];
  const connectedCount = plats.filter(p => p.connected && p.installed !== false).length;
  const keyCount = ((STATE && STATE.keys) || []).filter(k => k.enabled).length;
  const customCwdSet = Boolean(STATE && STATE.settings && STATE.settings.launchCwd);
  const wsReady = ((STATE && STATE.workspaces) || []).some(w => w.exists);
  const hasTasks = Boolean(SCHED_DATA && (((SCHED_DATA.scheduledTasks || []).length > 0) || ((SCHED_DATA.todos || []).length > 0)));
  const hasHabits = Boolean(SCHED_DATA && (SCHED_DATA.habits || []).length > 0);
  const topicStarted = paths.some(p => (p.completedTopics || 0) > 0);
  const hasCustomCmd = Boolean(STATE && STATE.commands && STATE.commands.commands && STATE.commands.commands.some(c => c.source === "custom"));
  const pluginsList = (STATE && STATE.plugins) || [];
  const hasTrustedPlugin = pluginsList.some(p => p.enabled && p.trustStatus === "trusted");
  const hasThemePlugin = pluginsList.some(p => (p.permissions || []).includes("ui:theme"));
  const customPluginCreated = pluginsList.some(p => p.id && !["hello-hellgate-plugin", "docker-ops-pack", "git-worktree-flow", "hyprland-wayland-pack", "desktop-accent-theme"].includes(p.id));

  const specs = {
    overview: {
      title: "Welcome to Hell'sGate — interactive command studio",
      steps: [
        {
          num: "01",
          title: "Pick your default agent folder",
          desc: "Choose the project folder in System agent pool before launching any CLI so terminals always start inside your active workspace.",
          done: customCwdSet,
          btnLabel: "Browse folder",
          targetSel: "#ov-cwd-btn",
          onClick: () => spotlightTarget("#ov-cwd-btn", () => safeAction(() => openCwdModal())),
        },
        {
          num: "02",
          title: "Verify installed CLIs & API keys",
          desc: "Only CLIs installed on this machine connect cleanly. Inspect parallel profiles or store API keys for Tutor and Pathway Builder.",
          done: connectedCount > 0 || keyCount > 0,
          btnLabel: "Go to Agents",
          targetSel: "#platforms-grid",
          onClick: () => spotlightTarget("#platforms-grid", () => switchTab("agents")),
        },
        {
          num: "03",
          title: "Drop a syllabus & start focus",
          desc: "Add your own subject roadmap in Study Hub, or try a sample outline cleanly, then hit Start focus on the chronometer.",
          done: paths.length > 0 || topicStarted || Boolean(STATE && STATE.focus && STATE.focus.minutesToday > 0),
          btnLabel: "Try sample syllabus",
          targetSel: "#pathway-builder-card",
          onClick: () => loadSampleSyllabusTemplate(),
        },
      ],
    },
    study: {
      title: "Turn any subject outline into a tracked mastery roadmap",
      steps: [
        {
          num: "01",
          title: "Drop or prefill a syllabus",
          desc: "Click Drop syllabus or load a sample template to paste any subject's units, chapters, and learning context cleanly.",
          done: paths.length > 0,
          btnLabel: "Load sample outline",
          targetSel: "#pw-raw",
          onClick: () => loadSampleSyllabusTemplate(),
        },
        {
          num: "02",
          title: "Parse locally or via AI routing",
          desc: "Test instant zero-token parsing with Local parse (offline), or structure messy outlines with a connected CLI or API key.",
          done: paths.length > 0,
          btnLabel: "Spotlight parser",
          targetSel: "#btn-pw-local",
          onClick: () => spotlightTarget("#btn-pw-local", () => showPathwayBuilder(true)),
        },
        {
          num: "03",
          title: "Filter chapters, tutor & grade work",
          desc: "Press '/' to search topics, check completed concepts, and open AI Tutor, Quiz generator, or Solution grader.",
          done: topicStarted,
          btnLabel: "Open AI tutor",
          targetSel: "#tut-topics",
          onClick: () => spotlightTarget("#tut-topics", () => selectStudySubtab("tutor")),
        },
      ],
    },
    routine: {
      title: "Build daily rhythm, stopwatch logs & streaks",
      steps: [
        {
          num: "01",
          title: "Seed sprint or add your first block",
          desc: "Pick Mon-Sun above, click Load study sprint for a balanced starter template, or add your own custom time blocks below.",
          done: hasTasks,
          btnLabel: "Spotlight block editor",
          targetSel: "#rt-title",
          onClick: () => spotlightTarget("#rt-title"),
        },
        {
          num: "02",
          title: "Pin urgent to-dos & run stopwatch",
          desc: "Check Pin to Overview on important to-dos so they stay visible on Command Gate, or track live focus minutes.",
          done: Boolean(SCHED_DATA && (SCHED_DATA.totalLoggedToday || 0) > 0),
          btnLabel: "Focus To-do box",
          targetSel: "#td-title",
          onClick: () => spotlightTarget("#td-title"),
        },
        {
          num: "03",
          title: "Track weekly habits & backups",
          desc: "Set weekly target counts for repeating habits and export portable schedule-store JSON anytime.",
          done: hasHabits,
          btnLabel: "Focus Habit box",
          targetSel: "#hb-title",
          onClick: () => spotlightTarget("#hb-title"),
        },
      ],
    },
    vaults: {
      title: "Explore Markdown vaults, Canvas diagrams & Live Agent Graph",
      steps: [
        {
          num: "01",
          title: "Register Obsidian or Markdown folders",
          desc: "Local Notes is ready automatically. Add extra Obsidian vaults or project docs folders below to index them cleanly.",
          done: wsReady,
          btnLabel: "Highlight explorer",
          targetSel: "#browser-list",
          onClick: () => spotlightTarget("#browser-list", () => setVaultView("reader")),
        },
        {
          num: "02",
          title: "Read notes cleanly & toggle Fullscreen",
          desc: "Filter Notes, Canvas, Logs, or Drafts, click [[wikilinks]] to hop files, or open Fullscreen with the docked sidebar.",
          done: Boolean(CURRENT_PREVIEW),
          btnLabel: "Toggle Fullscreen",
          targetSel: "#btn-preview-fullscreen",
          onClick: () => {
            setVaultView("reader");
            toggleVaultFullscreen(true);
          },
        },
        {
          num: "03",
          title: "Inspect interactive Graph & Agent pulse",
          desc: "Switch to Graph & Agent Activity, drag nodes cleanly, or filter live CLI processes to inspect file touches.",
          done: VAULT_VIEW === "graph" || Boolean(GRAPH_DATA),
          btnLabel: "Open Graph view",
          targetSel: "#graph-side-card",
          onClick: () => spotlightTarget("#graph-side-card", () => setVaultView("graph")),
        },
      ],
    },
    commands: {
      title: "Master Linux, macOS, Windows commands & Package Playbooks",
      steps: [
        {
          num: "01",
          title: "Explore host commands or package suites",
          desc: "Browse auto-detected host OS commands, switch OS in the dropdown if needed, or open Packages & tools for full playbooks.",
          done: CMD_OS !== "auto" || CMD_VIEW === "packages" || Boolean(ACTIVE_PKG_ID),
          btnLabel: "Open Package Playbooks",
          targetSel: "#pkg-cards-grid",
          onClick: () => spotlightTarget("#pkg-cards-grid", () => {
            document.querySelector('#cmd-view-seg [data-cmdview="packages"]')?.click();
          }),
        },
        {
          num: "02",
          title: "Press '/' for instant fuzzy search",
          desc: "Search commands, flags, or tasks across 18 categories, expand Examples & tips inline, and star personal favorites.",
          done: CMD_FAVS,
          btnLabel: "Spotlight search",
          targetSel: "#cmd-search",
          onClick: () => spotlightTarget("#cmd-search", () => {
            document.querySelector('#cmd-view-seg [data-cmdview="commands"]')?.click();
          }),
        },
        {
          num: "03",
          title: "Save personal snippets or community packs",
          desc: "Click Add command for custom shell macros, or install verified command packs in Plugins & Store.",
          done: hasCustomCmd,
          btnLabel: "Open Add command",
          targetSel: "#cmd-add-title",
          onClick: () => spotlightTarget("#cmd-add-title", () => {
            document.querySelector('#cmd-view-seg [data-cmdview="commands"]')?.click();
            const card = document.getElementById("cmd-add-card");
            if (card) card.style.display = "block";
          }),
        },
      ],
    },
    agents: {
      title: "Run isolated agent accounts safely & route API keys",
      steps: [
        {
          num: "01",
          title: "Set working directory before launch",
          desc: "Pick a folder from Dir or enable Ask every time so Launch / Run parallel always opens terminals inside the right project.",
          done: customCwdSet,
          btnLabel: "Choose launch folder",
          targetSel: "#agent-cwd-btn",
          onClick: () => spotlightTarget("#agent-cwd-btn", () => safeAction(() => openCwdModal())),
        },
        {
          num: "02",
          title: "Connect CLIs & sign in parallel accounts",
          desc: "Click + Add & sign in for browser OAuth with isolated token storage, or Import active login while keeping skills shared.",
          done: connectedCount > 0,
          btnLabel: "Spotlight platform pool",
          targetSel: "#platforms-grid",
          onClick: () => spotlightTarget("#platforms-grid"),
        },
        {
          num: "03",
          title: "Store API keys & configure task routing",
          desc: "Save Gemini, OpenAI, Anthropic, or OpenRouter keys inside your OS keychain and map study or ingest workflow slots below.",
          done: keyCount > 0,
          btnLabel: "Focus API key form",
          targetSel: "#ek-label",
          onClick: () => spotlightTarget("#ek-label"),
        },
      ],
    },
    plugins: {
      title: "Install community packs, pin SHA-256 trust & sync desktop accent themes",
      steps: [
        {
          num: "01",
          title: "Browse Store & install Desktop Accent Theme",
          desc: "Filter verified Store packs or install Desktop Accent Theme to mirror your Linux GTK/Matugen, macOS, or Windows accent.",
          done: hasThemePlugin || pluginsList.length > 0,
          btnLabel: "Spotlight Store",
          targetSel: "#plg-store-search",
          onClick: () => spotlightTarget("#plg-store-search", () => setPluginTab("store")),
        },
        {
          num: "02",
          title: "Trust & enable SHA-256 sandbox",
          desc: "Inspect permissions and SHA-256 digest before enabling a plugin, then toggle Full desktop surfaces vs Accent-only mode.",
          done: hasTrustedPlugin,
          btnLabel: "Review Installed",
          targetSel: "#plugins-list",
          onClick: () => spotlightTarget("#plugins-list", () => setPluginTab("inst")),
        },
        {
          num: "03",
          title: "Scaffold & publish via Developer Kit",
          desc: "Generate a valid manifest, isolated plugin.py, and test suite in one click, then publish under GitHub topic hellgate-plugin.",
          done: customPluginCreated,
          btnLabel: "Open Developer Kit",
          targetSel: "#plg-init-id",
          onClick: () => spotlightTarget("#plg-init-id", () => setPluginTab("sdk")),
        },
      ],
    },
    settings: {
      title: "Configure runtime toggles, bundled skills & zero-PII support",
      steps: [
        {
          num: "01",
          title: "Customize launcher & loopback settings",
          desc: "Keep loopback binding on 127.0.0.1, toggle per-launch folder prompts, cold-launch portal animation, or Markdown sync.",
          done: Boolean(STATE && STATE.settings && STATE.settings.host === "127.0.0.1"),
          btnLabel: "Spotlight toggles",
          targetSel: ".settings-toggle-grid",
          onClick: () => spotlightTarget(".settings-toggle-grid"),
        },
        {
          num: "02",
          title: "Sync bundled AI agent skills",
          desc: "Install Hell'sGate, Hyprland rice, Wayland rice, Unslop, Self-Learning, and Pipeline skills to ~/.agents, Gemini, or OpenCode.",
          done: Boolean(STATE && STATE.skills && STATE.skills.total > 0),
          btnLabel: "Spotlight skills",
          targetSel: "#skills-card",
          onClick: () => spotlightTarget("#skills-card"),
        },
        {
          num: "03",
          title: "Capture & preview zero-PII feedback",
          desc: "Keep anonymized crash capture enabled and review scrubbed diagnostics before filing a GitHub issue, or jump to Plugins & Store.",
          done: Boolean(STATE && STATE.settings && STATE.settings.crashCollectionEnabled !== false),
          btnLabel: "Focus Feedback",
          targetSel: "#fb-title",
          onClick: () => spotlightTarget("#fb-title"),
        },
      ],
    },
  };
  return specs[tabId] || specs.overview;
}

function getAllGuideTotals() {
  const manual = getGuideManualChecks();
  let doneCount = 0;
  let totalCount = 0;
  const perTab = {};
  GUIDE_TAB_ORDER.forEach(tid => {
    const spec = getGuideSpec(tid);
    const checked = new Set(Array.isArray(manual[tid]) ? manual[tid] : []);
    let tabDone = 0;
    spec.steps.forEach((s, idx) => {
      totalCount += 1;
      if (s.done || checked.has(idx)) {
        tabDone += 1;
        doneCount += 1;
      }
    });
    perTab[tid] = { done: tabDone, total: spec.steps.length };
  });
  return { doneCount, totalCount, perTab };
}

function renderPageGuide() {
  const host = document.getElementById("page-guide-host");
  const topBtn = document.getElementById("btn-toggle-guide");
  const topLbl = document.getElementById("btn-toggle-guide-lbl");
  if (!host) return;

  const dismissed = getDismissedGuides();
  const isDismissed = dismissed.includes(CURRENT_TAB);
  if (topLbl) topLbl.textContent = isDismissed ? "Get started" : "Guide";
  if (topBtn) {
    topBtn.classList.toggle("active", !isDismissed);
    topBtn.setAttribute("aria-expanded", isDismissed ? "false" : "true");
  }

  if (isDismissed) {
    host.style.display = "none";
    clearNode(host);
    return;
  }

  host.style.display = "block";
  clearNode(host);
  const spec = getGuideSpec(CURRENT_TAB);
  const manual = getGuideManualChecks();
  const manualSet = new Set(Array.isArray(manual[CURRENT_TAB]) ? manual[CURRENT_TAB] : []);
  const totals = getAllGuideTotals();
  if (GUIDE_ACTIVE_STEP >= spec.steps.length || GUIDE_ACTIVE_STEP < 0) GUIDE_ACTIVE_STEP = 0;
  const pageDone = totals.perTab[CURRENT_TAB]?.done || 0;
  const pageTotal = spec.steps.length;
  const pagePct = pageTotal ? Math.round((pageDone / pageTotal) * 100) : 0;

  const head = el("div", { className: "gs-head" }, [
    el("div", { className: "gs-title-wrap" }, [
      el("span", { className: "gs-kicker", textContent: "Interactive guide" }),
      el("h2", { className: "gs-title", textContent: spec.title }),
      el("span", { className: "pill ok", textContent: `${totals.doneCount}/${totals.totalCount} workspace ready` }),
    ]),
    el("div", { className: "row-actions" }, [
      el("span", { className: "count-mono", textContent: `${pageDone}/${pageTotal} on tab` }),
      el("button", {
        type: "button",
        className: "btn sm",
        textContent: "Dismiss",
        onClick: () => safeAction(() => setGuideDismissed(CURRENT_TAB, true)),
      }),
    ]),
  ]);

  const progLine = el("div", { className: "gs-progress-line" }, [
    el("div", { className: "gs-progress-fill", style: `width:${pagePct}%` }),
  ]);

  const roomsBar = el("div", { className: "gs-rooms", role: "navigation", "aria-label": "Workspace interactive tour sections" });
  GUIDE_TAB_ORDER.forEach(tid => {
    const info = totals.perTab[tid] || { done: 0, total: 3 };
    const isHere = tid === CURRENT_TAB;
    const isAllDone = info.done >= info.total;
    roomsBar.appendChild(
      el("button", {
        type: "button",
        className: `gs-room-pill ${isHere ? "active" : ""} ${isAllDone ? "done" : ""}`,
        onClick: () => safeAction(async () => {
          const dSet = new Set(getDismissedGuides());
          if (dSet.has(tid)) {
            dSet.delete(tid);
            const res = await apiPost("/api/settings", { dismissedGuides: [...dSet] });
            if (res && res.settings && STATE) STATE.settings = res.settings;
          }
          switchTab(tid);
        }),
      }, [
        el("span", { textContent: GUIDE_TAB_LABELS[tid] }),
        el("span", { className: "count-mono", textContent: `${info.done}/${info.total}` }),
      ])
    );
  });

  const grid = el("div", { className: "gs-grid" });
  spec.steps.forEach((s, idx) => {
    const isChecked = s.done || manualSet.has(idx);
    const isActive = idx === GUIDE_ACTIVE_STEP;
    const stepEl = el("div", {
      className: `gs-step ${isActive ? "is-active" : ""} ${isChecked ? "is-done" : ""}`,
      tabIndex: 0,
      onClick: () => {
        GUIDE_ACTIVE_STEP = idx;
        renderPageGuide();
      },
      onKeydown: ev => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          GUIDE_ACTIVE_STEP = idx;
          renderPageGuide();
        }
      },
    }, [
      el("div", { className: "gs-step-top" }, [
        el("span", { className: "gs-step-num", textContent: `Step ${s.num}` }),
        el("button", {
          type: "button",
          className: `gs-check-btn ${isChecked ? "on" : ""}`,
          textContent: s.done ? "Auto-ready" : (manualSet.has(idx) ? "Done ✓" : "Mark done"),
          disabled: s.done,
          onClick: ev => {
            ev.stopPropagation();
            toggleGuideStepCheck(CURRENT_TAB, idx);
          },
        }),
      ]),
      el("div", { className: "gs-step-title", textContent: s.title }),
      el("p", { className: "gs-step-desc", textContent: s.desc }),
      el("div", { className: "gs-step-foot" }, [
        s.btnLabel && s.onClick
          ? el("button", {
              type: "button",
              className: `btn sm ${isActive ? "accent" : ""}`,
              textContent: s.btnLabel,
              onClick: ev => {
                ev.stopPropagation();
                GUIDE_ACTIVE_STEP = idx;
                s.onClick();
              },
            })
          : null,
      ]),
    ]);
    grid.appendChild(stepEl);
  });

  const curStep = spec.steps[GUIDE_ACTIVE_STEP];
  const tabIdx = GUIDE_TAB_ORDER.indexOf(CURRENT_TAB);
  const nextTabId = tabIdx >= 0 && tabIdx + 1 < GUIDE_TAB_ORDER.length ? GUIDE_TAB_ORDER[tabIdx + 1] : null;
  const isLastStepOnTab = GUIDE_ACTIVE_STEP >= spec.steps.length - 1;

  const tourBar = el("div", { className: "gs-tour-bar" }, [
    el("span", { className: "sub", textContent: `Active walkthrough: Step ${curStep.num} — ${curStep.title}` }),
    el("div", { className: "row-actions" }, [
      el("button", {
        type: "button",
        className: "btn sm",
        textContent: "Prev",
        disabled: GUIDE_ACTIVE_STEP === 0 && tabIdx <= 0,
        onClick: () => {
          if (GUIDE_ACTIVE_STEP > 0) {
            GUIDE_ACTIVE_STEP -= 1;
            renderPageGuide();
          } else if (tabIdx > 0) {
            switchTab(GUIDE_TAB_ORDER[tabIdx - 1]);
          }
        },
      }),
      curStep.onClick
        ? el("button", {
            type: "button",
            className: "btn sm primary",
            textContent: "Highlight target",
            onClick: () => curStep.onClick(),
          })
        : null,
      el("button", {
        type: "button",
        className: "btn sm",
        textContent: isLastStepOnTab ? (nextTabId ? `Next room: ${GUIDE_TAB_LABELS[nextTabId]} ->` : "Finish tour") : "Next step ->",
        onClick: () => safeAction(async () => {
          if (!isLastStepOnTab) {
            GUIDE_ACTIVE_STEP += 1;
            renderPageGuide();
          } else if (nextTabId) {
            const dSet = new Set(getDismissedGuides());
            if (dSet.has(nextTabId)) {
              dSet.delete(nextTabId);
              const res = await apiPost("/api/settings", { dismissedGuides: [...dSet] });
              if (res && res.settings && STATE) STATE.settings = res.settings;
            }
            switchTab(nextTabId);
          } else {
            await setGuideDismissed(CURRENT_TAB, true);
            showToast("Workspace interactive tour complete");
          }
        }),
      }),
    ]),
  ]);

  host.appendChild(head);
  host.appendChild(progLine);
  host.appendChild(roomsBar);
  host.appendChild(grid);
  host.appendChild(tourBar);
}

function selectStudySubtab(subName) {
  document.querySelectorAll(".subtab").forEach(b => {
    const isAct = b.dataset.studytab === subName;
    b.classList.toggle("active", isAct);
    b.setAttribute("aria-selected", isAct ? "true" : "false");
  });
  document.querySelectorAll(".study-sub").forEach(s => s.classList.toggle("active", s.id === "studysub-" + subName));
}

function showPathwayBuilder(force) {
  const card = document.getElementById("pathway-builder-card");
  const open = typeof force === "boolean" ? force : card.style.display === "none";
  card.style.display = open ? "block" : "none";
  const btn = document.getElementById("btn-toggle-builder");
  if (btn) {
    clearNode(btn);
    if (!open) btn.appendChild(svgIcon("i-plus"));
    btn.appendChild(el("span", { textContent: open ? "Hide builder" : "Drop syllabus" }));
  }
}

function fmtMins(m) {
  m = Math.max(0, Math.round(Number(m || 0)));
  if (m < 60) return m + "m";
  const h = Math.floor(m / 60), r = m % 60;
  return r === 0 ? (h + "h") : (h + "h " + r + "m");
}

function makePctBar(val, width = 88) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return el("span", { className: "count-mono", textContent: "-" });
  }
  const v = Math.max(0, Math.min(100, Math.round(Number(val))));
  const color = v >= 100 ? "var(--ok)" : (v > 0 ? "var(--accent)" : "var(--surface-3)");
  return el("div", { style: "display:flex;align-items:center;gap:8px;" }, [
    el("div", { className: "bar-track", style: `width:${width}px;` }, [
      el("div", { className: `bar-fill ${v === 100 ? "done" : ""}`, style: `width:${v}%;background:${color};` }),
    ]),
    el("span", { className: "count-mono", textContent: `${v}%` }),
  ]);
}

function activePathway() {
  const list = (STATE && STATE.pathways) || [];
  return list.find(p => p.id === ACTIVE_PATHWAY_ID) || list[0] || null;
}

async function refreshState() {
  STATE = await apiGet("/api/state");
  AGY_DATA = STATE.agy || null;
  renderAll();
}

const ALLOWED_PLUGIN_THEME_TOKENS = [
  "--accent",
  "--accent-ink",
  "--accent-text",
  "--accent-soft",
  "--border-accent",
  "--bg-deep",
  "--bg",
  "--surface",
  "--surface-2",
  "--surface-3",
  "--border",
  "--border-strong",
  "--text",
  "--text-2",
  "--muted",
];

const SAFE_THEME_COLOR_RE = /^(?:#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})|rgba\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*(?:0(?:\.\d+)?|1(?:\.0+)?|\.\d+)\s*\))$/;

function applyActivePluginTheme(activeTheme) {
  const rootStyle = document.documentElement && document.documentElement.style;
  if (!rootStyle) return;
  const tokens = (activeTheme && activeTheme.tokens && typeof activeTheme.tokens === "object") ? activeTheme.tokens : {};
  ALLOWED_PLUGIN_THEME_TOKENS.forEach(prop => {
    const val = typeof tokens[prop] === "string" ? tokens[prop].trim() : "";
    if (val && SAFE_THEME_COLOR_RE.test(val)) {
      rootStyle.setProperty(prop, val);
    } else {
      rootStyle.removeProperty(prop);
    }
  });
  const themeMeta = document.querySelector('meta[name="theme-color"]');
  if (themeMeta) {
    const bgVal = (tokens["--bg-deep"] && SAFE_THEME_COLOR_RE.test(tokens["--bg-deep"])) ? tokens["--bg-deep"] : "#0c0b0b";
    themeMeta.setAttribute("content", bgVal);
  }
}

function renderAll() {
  if (!STATE) return;
  applyActivePluginTheme(STATE.activeTheme);
  const pathways = STATE.pathways || [];
  const activePw = activePathway();
  if (activePw) ACTIVE_PATHWAY_ID = activePw.id;

  const isInstalled = p => Boolean(p.installed !== undefined ? p.installed : p.available);
  const platforms = STATE.platforms || [];
  const installedPlats = platforms.filter(isInstalled);
  const connPlats = installedPlats.filter(p => p.connected);
  const totalAccounts = installedPlats.reduce((acc, p) => acc + (p.profiles || []).length, 0);
  const keys = STATE.keys || [];
  const enabledKeys = keys.filter(k => k.enabled);

  document.getElementById("aside-sys").textContent = `${STATE.system.os} · v${STATE.version}`;
  document.getElementById("nav-ov").textContent = `${pathways.length}p`;
  document.getElementById("nav-study").textContent = activePw ? `${activePw.coveragePct}%` : "0%";
  document.getElementById("nav-raw").textContent = String(STATE.totalRaw || 0);
  document.getElementById("nav-agents").textContent = `${connPlats.length}/${installedPlats.length}`;
  const navPlgCount = document.getElementById("nav-plugins-count");
  if (navPlgCount) {
    const plgList = STATE.plugins || [];
    const plgStoreItems = (PLUGIN_STORE_OVERRIDE || STATE.pluginStore || {}).items || [];
    navPlgCount.textContent = `${plgList.length}/${plgStoreItems.length}`;
  }
  document.getElementById("nav-port").textContent = String(STATE.system.port);

  document.getElementById("st-cov").textContent = activePw ? `${activePw.coveragePct}%` : "0%";
  const targetDaysText = activePw && activePw.daysLeft !== null && activePw.daysLeft !== undefined ? ` · ${activePw.daysLeft}d left` : "";
  document.getElementById("st-cov-sub").textContent = activePw
    ? `${activePw.completedTopics}/${activePw.totalTopics} topics${targetDaysText}`
    : "No pathways";
  if (STATE.focus) renderFocusUI(STATE.focus);
  document.getElementById("st-mins").textContent = `${(STATE.focus && STATE.focus.minutesToday) || 0}m`;
  document.getElementById("st-blocks").textContent = `${(STATE.focus && STATE.focus.sessionsToday) || 0} blocks · ${(STATE.focus && STATE.focus.streakDays) || 0}d streak`;
  document.getElementById("st-agents").textContent = `${connPlats.length}/${installedPlats.length}`;
  document.getElementById("st-accounts").textContent = `${installedPlats.length} installed · ${totalAccounts} accounts`;
  document.getElementById("st-keys").textContent = String(enabledKeys.length);
  document.getElementById("st-raw-sub").textContent = `${STATE.totalRaw || 0} pending clips`;

  document.getElementById("platforms-dot").classList.toggle("off", connPlats.length === 0 && enabledKeys.length === 0);
  document.getElementById("platforms-aside").textContent = `${connPlats.length} ready · ${enabledKeys.length} keys`;

  renderHorizonChart(activePw);
  populateLaunchCwdSelects();
  renderOverview();
  renderPluginWidgets();
  renderStudyTab();
  renderWorkspacesTab();
  renderCommandsTab();
  renderAgentsAndKeys();
  renderSettingsTab();
  renderPluginsSection();
  renderSkillsSection();
  renderSupportSection();
  renderPageGuide();
  if (STATE.terms && !STATE.terms.accepted) {
    openTermsModal(false);
  }
  if (!location.hash && STATE.settings && STATE.settings.rememberLastTab !== false) {
    try {
      const savedTab = localStorage.getItem("hg_last_tab");
      if (savedTab && savedTab !== CURRENT_TAB && document.getElementById("tab-" + savedTab)) {
        switchTab(savedTab, false);
      }
    } catch (e) {}
  }
}

function getActiveLaunchCwd() {
  return LAUNCH_CWD || (STATE && STATE.settings && STATE.settings.launchCwd) || "~";
}

function formatCwdShort(pathStr) {
  if (!pathStr || pathStr === "~") return "Home (~)";
  const clean = String(pathStr).replace(/\/+$/, "");
  const home = (STATE && STATE.suggestedCwds && STATE.suggestedCwds[0] && STATE.suggestedCwds[0].path) || "";
  if (home && clean === home) return `Home (~) · ${clean}`;
  if (home && clean.startsWith(home + "/")) return `~/${clean.slice(home.length + 1)}`;
  return clean;
}

function closeCwdMenus() {
  ["ov-cwd-menu", "agent-cwd-menu"].forEach(id => {
    const m = document.getElementById(id);
    if (m) m.style.display = "none";
  });
  ["ov-cwd-btn", "agent-cwd-btn"].forEach(id => {
    const b = document.getElementById(id);
    if (b) b.setAttribute("aria-expanded", "false");
  });
}

function toggleCwdMenu(menuId, btnId) {
  const menu = document.getElementById(menuId);
  const btn = document.getElementById(btnId);
  if (!menu || !btn) return;
  const wasOpen = menu.style.display !== "none";
  closeCwdMenus();
  if (!wasOpen) {
    menu.style.display = "flex";
    btn.setAttribute("aria-expanded", "true");
  }
}

function populateLaunchCwdSelects() {
  if (!STATE) return;
  const saved = (STATE.settings && STATE.settings.launchCwd) || "";
  if (!LAUNCH_CWD && saved) LAUNCH_CWD = saved;
  const current = getActiveLaunchCwd();
  const list = STATE.suggestedCwds || [{ path: "~", label: "Home (~)", group: "home" }];

  const shortCurrent = formatCwdShort(current);
  ["ov-cwd-label", "agent-cwd-label"].forEach(id => {
    const lbl = document.getElementById(id);
    if (lbl) lbl.textContent = shortCurrent;
  });

  const groupNames = { home: "Default", recent: "Recent", project: "Projects", workspace: "Workspaces" };
  ["ov-cwd-menu", "agent-cwd-menu"].forEach(id => {
    const menu = document.getElementById(id);
    if (!menu) return;
    clearNode(menu);

    const browseOpt = el("button", {
      type: "button",
      className: "cwd-menu-opt",
      onClick: () => {
        closeCwdMenus();
        safeAction(() => openCwdModal());
      },
    }, [
      el("span", { className: "cwd-menu-opt-name", style: "color:var(--accent-text);font-weight:600;", textContent: "+ Browse any folder..." }),
      el("span", { className: "cwd-menu-opt-path", textContent: "explorer" }),
    ]);
    menu.appendChild(browseOpt);
    menu.appendChild(el("div", { className: "cwd-menu-sep" }));

    let lastGroup = "";
    const addOpt = (item) => {
      const grp = item.group || "other";
      if (grp !== lastGroup && groupNames[grp]) {
        menu.appendChild(el("div", { className: "cwd-menu-grp", textContent: groupNames[grp] }));
        lastGroup = grp;
      }
      const isAct = current === item.path || (current === "~" && grp === "home");
      const namePart = item.label
        .replace(/^(Current|Recent|Workspace|Projects root)\s·\s/, "")
        .replace(/\s*\([^)]*\)$/, "")
        .split(" · ")[0] || item.path;
      menu.appendChild(
        el("button", {
          type: "button",
          className: `cwd-menu-opt ${isAct ? "active" : ""}`,
          role: "option",
          "aria-selected": isAct ? "true" : "false",
          title: item.path,
          onClick: () => {
            closeCwdMenus();
            safeAction(() => selectLaunchCwd(item.path, true));
          },
        }, [
          el("span", { className: "cwd-menu-opt-name", textContent: namePart }),
          el("span", { className: "cwd-menu-opt-path", textContent: item.path }),
        ])
      );
    };

    if (current && current !== "~" && !list.some(item => item.path === current)) {
      addOpt({ path: current, label: current.split("/").pop() || current, group: "recent" });
    }
    list.forEach(addOpt);
  });
}

async function selectLaunchCwd(dirPath, persist = true) {
  const clean = (dirPath || "~").trim() || "~";
  LAUNCH_CWD = clean;
  populateLaunchCwdSelects();
  if (persist) {
    const res = await apiPost("/api/settings", { launchCwd: clean === "~" ? "" : clean });
    if (res && res.settings && STATE) {
      STATE.settings = res.settings;
      if (res.settings.launchCwd) LAUNCH_CWD = res.settings.launchCwd;
      await refreshState();
    }
  }
}

async function openCwdModal(startOrPending = "") {
  const modal = document.getElementById("cwd-modal");
  if (!modal) return;
  let startPath = "";
  if (startOrPending && typeof startOrPending === "object") {
    PENDING_LAUNCH = startOrPending;
  } else {
    PENDING_LAUNCH = null;
    startPath = String(startOrPending || "");
  }
  const tEl = document.getElementById("cwd-modal-title");
  const sEl = document.getElementById("cwd-modal-sub");
  const cBtn = document.getElementById("btn-cwd-confirm");
  const askChk = document.getElementById("cwd-ask-every-time");
  const askOn = !STATE || !STATE.settings || STATE.settings.askLaunchDirOnEveryLaunch !== false;
  if (askChk) askChk.checked = askOn;
  if (PENDING_LAUNCH) {
    if (tEl) tEl.textContent = `Launch destination · ${PENDING_LAUNCH.label}`;
    if (sEl) sEl.textContent = "Pick the target folder where this terminal should start (toggle this prompt in Settings anytime)";
    if (cBtn) cBtn.textContent = "Launch terminal here";
  } else {
    if (tEl) tEl.textContent = "Choose launch directory";
    if (sEl) sEl.textContent = "Select the working folder where AGY or other agent CLIs should open";
    if (cBtn) cBtn.textContent = "Use this folder";
  }
  modal.style.display = "flex";
  await browseCwdPath(startPath || getActiveLaunchCwd());
  const inp = document.getElementById("cwd-modal-input");
  if (inp) inp.focus();
}

function closeCwdModal() {
  PENDING_LAUNCH = null;
  const modal = document.getElementById("cwd-modal");
  if (modal) modal.style.display = "none";
}

async function browseCwdPath(dirPath) {
  const showH = Boolean(document.getElementById("cwd-show-hidden") && document.getElementById("cwd-show-hidden").checked);
  const query = `path=${encodeURIComponent(dirPath || "")}&hidden=${showH ? "1" : "0"}`;
  const data = await apiGet(`/api/fs/dirs?${query}`);
  CWD_MODAL_DIR = data.path;
  document.getElementById("cwd-modal-input").value = data.path;
  document.getElementById("cwd-modal-selected").textContent = data.path;
  document.getElementById("btn-cwd-up").disabled = !data.parent;
  document.getElementById("btn-cwd-up").dataset.parentPath = data.parent || "";

  const rootsEl = document.getElementById("cwd-modal-roots");
  clearNode(rootsEl);
  (data.roots || []).forEach(r => {
    rootsEl.appendChild(
      el("button", {
        type: "button",
        className: `chip ${data.path === r.path ? "active" : ""}`,
        textContent: r.label,
        onClick: () => safeAction(() => browseCwdPath(r.path)),
      })
    );
  });

  const listEl = document.getElementById("cwd-modal-list");
  clearNode(listEl);
  if (!(data.dirs || []).length) {
    const btnLabel = PENDING_LAUNCH ? "Launch terminal here" : "Use this folder";
    listEl.appendChild(el("div", { className: "sub", style: "padding:10px;", textContent: `No subfolders inside this directory — click '${btnLabel}' to proceed here` }));
    return;
  }
  (data.dirs || []).forEach(d => {
    listEl.appendChild(
      el("button", {
        type: "button",
        className: "cwd-item",
        onClick: () => safeAction(() => browseCwdPath(d.path)),
      }, [
        svgIcon("i-folder"),
        el("span", { textContent: d.name }),
      ])
    );
  });
}

function renderHorizonChart(pw) {
  const wrap = document.getElementById("ov-horizon-wrap");
  const inspect = document.getElementById("ov-horizon-inspect");
  if (!wrap) return;
  clearNode(wrap);

  if (!pw || !(pw.units || []).length) {
    if (inspect) inspect.textContent = "Create or select a study pathway to view unit coverage";
    wrap.appendChild(el("div", { className: "sub", textContent: "No units available for the active pathway" }));
    return;
  }

  const units = pw.units;
  const defaultHint = `${pw.title} · ${pw.completedTopics} of ${pw.totalTopics} topics complete — click any column to open in Study Hub`;
  if (inspect) inspect.textContent = defaultHint;

  const w = 720, h = 154;
  const padL = 34, padR = 12, padT = 10, padB = 28;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const svg = svgEl("svg", {
    class: "horizon-svg",
    viewBox: `0 0 ${w} ${h}`,
    role: "img",
    "aria-label": `Mastery progress across ${units.length} units in ${pw.title}`,
  });

  // Subtle percentage guide rules
  [0, 50, 100].forEach(pct => {
    const y = padT + plotH * (1 - pct / 100);
    svg.appendChild(svgEl("line", {
      x1: padL,
      y1: y.toFixed(1),
      x2: w - padR,
      y2: y.toFixed(1),
      stroke: "rgba(239,234,228,0.08)",
      "stroke-width": "1",
      "stroke-dasharray": pct === 0 ? null : "3 4",
    }));
    const lbl = svgEl("text", {
      x: padL - 6,
      y: (y + 3.5).toFixed(1),
      "text-anchor": "end",
      fill: "#958c84",
      "font-size": "10",
      "font-family": "var(--mono)",
    });
    lbl.textContent = `${pct}%`;
    svg.appendChild(lbl);
  });

  const step = plotW / units.length;
  const barW = Math.max(12, Math.min(40, step * 0.62));

  units.forEach((u, idx) => {
    const x = padL + idx * step + (step - barW) / 2;
    const pct = Math.max(0, Math.min(100, Number(u.pct || 0)));
    const barH = Math.max(pct > 0 ? 6 : 3, (pct / 100) * plotH);
    const barY = padT + plotH - barH;

    // Background slot channel
    svg.appendChild(svgEl("rect", {
      x: x.toFixed(1),
      y: padT,
      width: barW.toFixed(1),
      height: plotH,
      rx: "4",
      fill: "rgba(239,234,228,0.03)",
    }));

    const fillColor = pct >= 100 ? "var(--ok)" : (u.done > 0 ? "var(--accent)" : "#2f2a27");
    const rect = svgEl("rect", {
      class: "horizon-bar",
      x: x.toFixed(1),
      y: barY.toFixed(1),
      width: barW.toFixed(1),
      height: barH.toFixed(1),
      rx: "4",
      fill: fillColor,
      tabindex: "0",
      role: "button",
      "aria-label": `${u.num}. ${u.title}: ${u.done}/${u.total} topics (${pct}%)`,
    });

    const onInspect = () => {
      if (inspect) inspect.textContent = `Unit ${u.num} · ${u.title} — ${u.done}/${u.total} topics (${pct}%)`;
    };
    const onLeave = () => {
      if (inspect) inspect.textContent = defaultHint;
    };
    const onOpen = () => {
      ACTIVE_PATHWAY_ID = pw.id;
      OPEN_UNITS.add(u.folder);
      renderStudyTab();
      switchTab("study");
    };

    rect.addEventListener("mouseenter", onInspect);
    rect.addEventListener("focus", onInspect);
    rect.addEventListener("mouseleave", onLeave);
    rect.addEventListener("blur", onLeave);
    rect.addEventListener("click", onOpen);
    rect.addEventListener("keydown", ev => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        onOpen();
      }
    });
    svg.appendChild(rect);

    const numTxt = svgEl("text", {
      x: (x + barW / 2).toFixed(1),
      y: h - 8,
      "text-anchor": "middle",
      fill: u.done > 0 ? "#efeae4" : "#958c84",
      "font-size": "11",
      "font-family": "var(--mono)",
    });
    numTxt.textContent = String(u.num).padStart(2, "0");
    svg.appendChild(numTxt);
  });

  wrap.appendChild(svg);
}

function renderJobsBox(jobs) {
  const jBox = document.getElementById("jobs-box");
  clearNode(jBox);
  if (!jobs || jobs.length === 0) {
    jBox.textContent = "No jobs started in this session yet";
    return;
  }
  jobs.slice(0, 5).forEach(j => {
    jBox.appendChild(
      el("div", { style: "margin-bottom:10px;" }, [
        el("div", { style: "display:flex;justify-content:space-between;font-size:12px;" }, [
          el("strong", { textContent: j.title }),
          el("span", { className: "pill", textContent: `${j.status} · ${j.startedAt}` }),
        ]),
        el("pre", { className: "log-view", textContent: j.log }),
      ])
    );
  });
}

function renderOverview() {
  const pwBody = document.querySelector("#ov-pathways-table tbody");
  clearNode(pwBody);
  const pathways = STATE.pathways || [];
  if (pathways.length === 0) {
    pwBody.appendChild(el("tr", null, [el("td", { colSpan: 4, className: "sub", textContent: "No pathways created yet" })]));
  } else {
    pathways.forEach(p => {
      const targetText = p.daysLeft !== null && p.daysLeft !== undefined ? `${p.daysLeft}d` : (p.targetDate || "-");
      pwBody.appendChild(
        el("tr", null, [
          el("td", null, [el("strong", { textContent: p.title }), " ", el("span", { className: "pill", textContent: p.category })]),
          el("td", null, [makePctBar(p.coveragePct, 84)]),
          el("td", { className: "count-mono", textContent: targetText }),
          el("td", { className: "col-right" }, [
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Open",
              onClick: () => { ACTIVE_PATHWAY_ID = p.id; renderStudyTab(); switchTab("study"); },
            }),
          ]),
        ])
      );
    });
  }

  const ovAgents = document.getElementById("ov-agents-box");
  clearNode(ovAgents);
  const isInstalled = p => Boolean(p.installed !== undefined ? p.installed : p.available);
  const allPlats = STATE.platforms || [];
  const installedPlats = allPlats.filter(isInstalled);
  const missingPlats = allPlats.filter(p => !isInstalled(p));

  if (installedPlats.length === 0) {
    ovAgents.appendChild(el("div", { className: "sub", textContent: "No supported agent CLIs detected on system PATH" }));
  } else {
    installedPlats.forEach(p => {
      const profCount = (p.profiles || []).length;
      const statusText = p.connected ? "Ready" : "Disconnected";
      const statusCls = p.connected ? "ok" : "";
      const row = el("div", { className: "profile-row", style: "margin-bottom:8px;" }, [
        el("div", { style: "display:flex;align-items:center;gap:8px;min-width:0;" }, [
          el("strong", { textContent: p.label }),
          el("span", { className: `pill ${statusCls}`, textContent: statusText }),
        ]),
        el("div", { className: "row-actions" }, [
          el("span", { className: "count-mono", textContent: `${profCount} acct` }),
          p.connected
            ? el("button", { type: "button", className: "btn sm", textContent: "Launch", onClick: () => safeAction(() => launchPlatformSession(p.id, "")) })
            : null,
        ]),
      ]);
      ovAgents.appendChild(row);
    });
  }
  if (missingPlats.length > 0) {
    ovAgents.appendChild(
      el("div", { className: "profile-row", style: "margin-top:4px;border-style:dashed;" }, [
        el("div", { className: "sub", style: "margin:0;", textContent: `Not installed: ${missingPlats.map(p => p.label).join(", ")}` }),
        el("span", { className: "pill muted", textContent: "Not installed" }),
      ])
    );
  }

  renderJobsBox(STATE.jobs || []);
}

function populateEngineSelects() {
  const isInstalled = p => Boolean(p.installed !== undefined ? p.installed : p.available);
  const plats = (STATE.platforms || []).filter(p => isInstalled(p) && p.connected);
  const keys = (STATE.keys || []).filter(k => k.enabled);
  const populate = (selId, allowLocal) => {
    const sel = document.getElementById(selId);
    if (!sel) return;
    const prev = sel.value;
    clearNode(sel);
    sel.appendChild(el("option", { value: "", textContent: "Routed default (Task routing matrix)" }));
    plats.forEach(p => {
      sel.appendChild(el("option", { value: `agent:${p.id}`, textContent: `Agent: ${p.label}` }));
      if (p.id === "agy" && ((AGY_DATA && AGY_DATA.available) || (STATE && STATE.agy && STATE.agy.available))) {
        sel.appendChild(el("option", { value: "agent:agy:auto", textContent: "Agent: agy (auto failover)" }));
      }
      (p.profiles || []).forEach(pr => {
        sel.appendChild(el("option", { value: `agent:${p.id}:${pr.name}`, textContent: `Agent: ${p.id} (${pr.name})` }));
      });
    });
    keys.forEach(k => {
      sel.appendChild(el("option", { value: `key:${k.id}`, textContent: `Key: ${k.label} (${k.provider})` }));
    });
    if (allowLocal) sel.appendChild(el("option", { value: "local", textContent: "Local structural parser (Offline)" }));
    if (prev && [...sel.options].some(o => o.value === prev)) sel.value = prev;
  };
  populate("pw-engine", true);
  populate("tut-engine", false);
  populate("pyq-engine", false);
  populate("chk-engine", false);

  const wsSel = document.getElementById("pw-workspace");
  if (wsSel) {
    const prevWs = wsSel.value;
    clearNode(wsSel);
    (STATE.workspaces || []).forEach(w => {
      wsSel.appendChild(el("option", { value: w.id, textContent: `${w.name} (${w.kind})` }));
    });
    if (prevWs && [...wsSel.options].some(o => o.value === prevWs)) wsSel.value = prevWs;
  }
}

function renderStudyTab() {
  populateEngineSelects();
  const chips = document.getElementById("study-pathway-chips");
  clearNode(chips);
  const pathways = STATE.pathways || [];
  if (pathways.length === 0) {
    chips.appendChild(el("span", { className: "sub", textContent: "No pathways yet — drop any subject syllabus or load a sample template." }));
    chips.appendChild(
      el("button", {
        type: "button",
        className: "btn sm",
        textContent: "Fill sample syllabus",
        onClick: () => loadSampleSyllabusTemplate(),
      })
    );
  } else {
    pathways.forEach(p => {
      chips.appendChild(
        el("button", {
          type: "button",
          className: `chip ${p.id === ACTIVE_PATHWAY_ID ? "active" : ""}`,
          textContent: `${p.title} (${p.coveragePct}%)`,
          onClick: () => { ACTIVE_PATHWAY_ID = p.id; renderStudyTab(); },
        })
      );
    });
  }
  renderActivePathway();
}

function renderActivePathway() {
  const pw = activePathway();
  const expBtn = document.getElementById("btn-syl-expand");
  const colBtn = document.getElementById("btn-syl-collapse");
  const rstBtn = document.getElementById("btn-reset-pathway");
  const delBtn = document.getElementById("btn-del-pathway");
  const progBox = document.querySelector("#studysub-checklist .syl-progress-big");
  const searchWrap = document.getElementById("syl-search")?.closest(".search-field");
  const host = document.getElementById("syl-sections");

  if (!pw) {
    document.getElementById("active-pw-title").textContent = "Clean workspace — zero hardcoded syllabus";
    document.getElementById("active-pw-desc").textContent = "Drop your own course outline, certification guide, or reading plan above to track chapters in SQLite & Markdown.";
    if (expBtn) expBtn.style.display = "none";
    if (colBtn) colBtn.style.display = "none";
    if (rstBtn) rstBtn.style.display = "none";
    if (delBtn) delBtn.style.display = "none";
    if (progBox) progBox.style.display = "none";
    if (searchWrap) searchWrap.style.display = "none";

    ["tut-subj", "pyq-subj", "chk-subj"].forEach(id => {
      const sel = document.getElementById(id);
      if (!sel) return;
      clearNode(sel);
      sel.appendChild(el("option", { value: "General", textContent: "General / custom topic" }));
    });

    if (host) {
      clearNode(host);
      host.appendChild(
        el("div", { className: "study-empty-state" }, [
          el("h3", { textContent: "Start your first learning pathway" }),
          el("p", {
            className: "sub",
            textContent: "Paste units, chapters, and goals into Drop syllabus to structure them offline or with your connected AI CLI / API key.",
          }),
          el("div", { className: "row-actions" }, [
            el("button", {
              type: "button",
              className: "btn accent",
              textContent: "Drop syllabus",
              onClick: () => {
                showPathwayBuilder(true);
                document.getElementById("pw-title")?.focus();
              },
            }),
            el("button", {
              type: "button",
              className: "btn",
              textContent: "Try sample template",
              onClick: () => loadSampleSyllabusTemplate(),
            }),
          ]),
        ])
      );
    }
    return;
  }

  if (expBtn) expBtn.style.display = "inline-flex";
  if (colBtn) colBtn.style.display = "inline-flex";
  if (rstBtn) rstBtn.style.display = "inline-flex";
  if (delBtn) delBtn.style.display = "inline-flex";
  if (progBox) progBox.style.display = "block";
  if (searchWrap) searchWrap.style.display = "flex";

  document.getElementById("active-pw-title").textContent = pw.title;
  document.getElementById("active-pw-desc").textContent =
    (pw.description || "").replace(/\.$/, "") + (pw.targetDate ? ` · Target ${pw.targetDate}` : "");
  document.getElementById("syl-summary").textContent = `${pw.completedTopics} / ${pw.totalTopics} topics completed`;
  document.getElementById("syl-rem").textContent = `${pw.remainingTopics} remaining`;
  document.getElementById("syl-pct").textContent = `${pw.coveragePct}%`;
  document.getElementById("syl-bar").style.width = `${pw.coveragePct}%`;

  const units = pw.units || [];
  ["tut-subj", "pyq-subj", "chk-subj"].forEach(id => {
    const sel = document.getElementById(id);
    const cur = sel.value;
    clearNode(sel);
    units.forEach(u => sel.appendChild(el("option", { value: u.title, textContent: `${u.num}. ${u.title}` })));
    if (cur && [...sel.options].some(o => o.value === cur)) sel.value = cur;
  });

  const q = (document.getElementById("syl-search").value || "").trim().toLowerCase();
  if (!host) return;
  clearNode(host);

  units.forEach(u => {
    const topics = q
      ? (u.topics || []).filter(t => t.title.toLowerCase().includes(q) || (t.details || "").toLowerCase().includes(q) || u.title.toLowerCase().includes(q))
      : (u.topics || []);
    if (q && topics.length === 0) return;

    const isOpen = Boolean(q || OPEN_UNITS.has(u.folder) || !pw.isBuiltin);
    const wrap = el("div", { className: "syl-sec" + (isOpen ? " open" : "") });
    const head = el("div", {
      className: "syl-sec-head",
      role: "button",
      tabIndex: 0,
      "aria-expanded": isOpen ? "true" : "false",
    }, [
      el("div", { className: "syl-sec-title", textContent: `${u.num}. ${u.title}` }),
      el("div", { className: "syl-sec-meta" }, [
        makePctBar(u.pct, 80),
        el("span", { className: "count-mono", textContent: `${u.done}/${u.total}` }),
      ]),
    ]);
    const toggleUnit = () => {
      if (OPEN_UNITS.has(u.folder)) OPEN_UNITS.delete(u.folder);
      else OPEN_UNITS.add(u.folder);
      const nowOpen = wrap.classList.toggle("open");
      head.setAttribute("aria-expanded", nowOpen ? "true" : "false");
    };
    head.addEventListener("click", toggleUnit);
    head.addEventListener("keydown", ev => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        toggleUnit();
      }
    });
    wrap.appendChild(head);

    const listEl = el("div", { className: "syl-topics" });
    topics.forEach(t => {
      const cb = el("input", { type: "checkbox", checked: !!t.done, "aria-label": t.title });
      cb.addEventListener("change", () => safeAction(async () => {
        await apiPost("/api/study/topic/toggle", { id: t.id, done: cb.checked });
        await refreshState();
      }));
      const txtWrap = el("div", null, [
        el("div", { className: "topic-name", textContent: t.title }),
        t.details ? el("div", { className: "topic-details", textContent: t.details }) : null,
      ]);
      const row = el("div", { className: "topic-row" + (t.done ? " done" : "") }, [
        el("div", { className: "topic-left" }, [cb, txtWrap]),
        el("div", { className: "topic-actions" }, [
          el("button", {
            type: "button",
            className: "btn sm",
            textContent: "Learn",
            onClick: () => {
              document.getElementById("tut-subj").value = u.title;
              document.getElementById("tut-topics").value = t.title + (t.details ? ` (${t.details})` : "");
              selectStudySubtab("tutor");
            },
          }),
          el("button", {
            type: "button",
            className: "btn sm",
            textContent: "Quiz",
            onClick: () => {
              document.getElementById("pyq-subj").value = u.title;
              document.getElementById("pyq-topics").value = t.title;
              selectStudySubtab("quiz");
            },
          }),
        ]),
      ]);
      listEl.appendChild(row);
    });
    wrap.appendChild(listEl);
    host.appendChild(wrap);
  });
}

function renderEditablePreview(draft) {
  PREVIEW_DRAFT = draft;
  document.getElementById("pw-preview-title").value = draft.title || "";
  const content = document.getElementById("pw-preview-content");
  clearNode(content);
  (draft.units || []).forEach((u, uIdx) => {
    const unitTitleInp = el("input", {
      type: "text",
      value: u.title || "",
      "aria-label": `Unit ${uIdx + 1} title`,
      style: "max-width:440px;",
    });
    unitTitleInp.addEventListener("input", () => { u.title = unitTitleInp.value; });

    const topicsText = el("textarea", {
      rows: Math.max(2, Math.min(8, (u.topics || []).length)),
      "aria-label": `Topics for unit ${uIdx + 1}`,
      value: (u.topics || []).map(t => t.title + (t.details ? `: ${t.details}` : "")).join("\n"),
    });
    topicsText.addEventListener("input", () => {
      u.topics = topicsText.value.split("\n").map(s => s.trim()).filter(Boolean).map(line => {
        const idx = line.indexOf(":");
        return idx > 0
          ? { title: line.slice(0, idx).trim(), details: line.slice(idx + 1).trim() }
          : { title: line, details: "" };
      });
    });

    content.appendChild(
      el("div", { className: "syl-sec open", style: "margin-bottom:10px;padding:12px;" }, [
        el("div", { className: "field" }, [el("label", { textContent: `Unit ${u.num} title` }), unitTitleInp]),
        el("div", { className: "field", style: "margin-bottom:0;" }, [el("label", { textContent: "Topics (one per line; optional `title: details`)" }), topicsText]),
      ])
    );
  });
  document.getElementById("pw-preview-box").style.display = "block";
}

async function generatePathway(saveImmediately, forceLocal = false) {
  const engineVal = forceLocal ? "local" : document.getElementById("pw-engine").value;
  const mode = engineVal === "local" ? "local" : "ai";
  const wsId = document.getElementById("pw-workspace").value;
  showToast(mode === "ai" ? "Structuring pathway via routed engine" : "Parsing outline locally");
  const res = await apiPost("/api/study/pathways/generate", {
    title: document.getElementById("pw-title").value.trim(),
    category: document.getElementById("pw-cat").value,
    targetDate: document.getElementById("pw-date").value,
    details: document.getElementById("pw-details").value.trim(),
    rawInput: document.getElementById("pw-raw").value,
    engine: engineVal,
    workspaceId: wsId,
    mode,
    saveImmediately,
  });
  if (res.pathway) {
    PREVIEW_DRAFT = null;
    document.getElementById("pw-preview-box").style.display = "none";
    ACTIVE_PATHWAY_ID = res.pathway.id;
    showPathwayBuilder(false);
    showToast(`Added pathway "${res.pathway.title}"`);
    await refreshState();
    return;
  }
  renderEditablePreview(res.draft);
  showToast("Preview ready — edit if needed and save");
}

// ── WORKSPACES & RAW INBOX ─────────────────────────────────────────────────

function renderWorkspacesTab() {
  const wsBody = document.querySelector("#ws-table tbody");
  clearNode(wsBody);
  (STATE.workspaces || []).forEach(w => {
    wsBody.appendChild(
      el("tr", null, [
        el("td", null, [el("strong", { textContent: w.name }), " ", w.isDefault ? el("span", { className: "pill ok", textContent: "Default" }) : null]),
        el("td", { className: "count-mono", textContent: w.rootPath }),
        el("td", null, [el("span", { className: "pill", textContent: w.kind })]),
        el("td", null, [el("span", { className: `pill ${w.exists ? "ok" : "warn"}`, textContent: w.exists ? "Ready" : "Missing" })]),
        el("td", { className: "col-right" }, [
          el("button", {
            type: "button",
            className: "btn sm danger",
            textContent: "Remove",
            onClick: () => safeAction(async () => {
              await apiPost("/api/workspaces/delete", { id: w.id });
              showToast("Workspace removed");
              await refreshState();
            }),
          }),
        ]),
      ])
    );
  });

  const rawBox = document.getElementById("raw-summary");
  clearNode(rawBox);
  (STATE.rawInbox || []).forEach(r => {
    const line = el("div", { style: "margin-bottom:6px;" }, [
      el("strong", { textContent: `${r.vault}/raw/` }),
      ` (${r.processedCount} processed): `,
    ]);
    if ((r.pending || []).length === 0) {
      line.appendChild(el("span", { className: "count-mono", textContent: "Empty" }));
    } else {
      r.pending.forEach(f => {
        const rel = `${r.vault}/raw/${f}`;
        line.appendChild(el("button", { type: "button", className: "chip", textContent: f, onClick: () => safeAction(() => previewNote(rel)) }));
        line.appendChild(document.createTextNode(" "));
      });
    }
    rawBox.appendChild(line);
  });
  if ((STATE.draftNotes || []).length > 0) {
    const dRow = el("div", { style: "margin-top:8px;" }, ["Drafts waiting review: "]);
    STATE.draftNotes.forEach(p => {
      dRow.appendChild(el("button", { type: "button", className: "chip", textContent: p, onClick: () => safeAction(() => previewNote(p)) }));
      dRow.appendChild(document.createTextNode(" "));
    });
    rawBox.appendChild(dRow);
  }

  renderVaultTree();
}

function getAllVaultFiles() {
  const out = [];
  (STATE && STATE.vaultCatalog ? STATE.vaultCatalog : []).forEach(ws => {
    (ws.files || []).forEach(f => out.push({ ...f, wsName: ws.name }));
  });
  return out;
}

function fileMatchesCategory(file, cat) {
  if (cat === "all") return true;
  const relLow = (file.relPath || file.path || "").toLowerCase();
  const isLog = relLow.startsWith("logs/") || relLow.includes("/logs/") || relLow.startsWith("daily/") || relLow.includes("error-log/");
  if (cat === "canvas") return file.ext === "canvas" || file.ext === "excalidraw";
  if (cat === "logs") return isLog;
  if (cat === "drafts") return Boolean(file.isDraft);
  if (cat === "notes") return file.ext === "md" && !isLog;
  return true;
}

function renderVaultTree() {
  const host = document.getElementById("browser-list");
  if (!host) return;
  clearNode(host);

  const qEl = document.getElementById("vault-search");
  const query = ((qEl && qEl.value) || "").trim().toLowerCase();
  const catalog = (STATE && STATE.vaultCatalog) || [];

  // Fallback for older API payloads lacking vaultCatalog
  if (catalog.length === 0) {
    const flat = [...(STATE.canvasFiles || []), ...(STATE.recentNotes || [])];
    const filtered = flat.filter(p => !query || p.toLowerCase().includes(query));
    document.getElementById("vault-file-count").textContent = `${filtered.length} files`;
    if (filtered.length === 0) {
      host.appendChild(el("div", { className: "sub", textContent: "No matching notes or Canvas diagrams" }));
      return;
    }
    filtered.forEach(p => {
      const ext = p.endsWith(".canvas") ? "CVS" : "MD";
      host.appendChild(makeTreeFileBtn({ path: p, name: p.split("/").pop(), ext: ext === "CVS" ? "canvas" : "md" }));
    });
    return;
  }

  let totalShown = 0;
  if (OPEN_TREE_KEYS.size === 0) {
    const firstNonEmpty = catalog.find(w => w.isDefault && (w.files || []).length) || catalog.find(w => (w.files || []).length);
    if (firstNonEmpty) OPEN_TREE_KEYS.add(`ws:${firstNonEmpty.name}`);
  }

  catalog.forEach(ws => {
    const matching = (ws.files || []).filter(f => {
      if (!fileMatchesCategory(f, VAULT_CAT)) return false;
      if (!query) return true;
      return (f.path || "").toLowerCase().includes(query) || (f.name || "").toLowerCase().includes(query);
    });
    if (matching.length === 0) return;
    totalShown += matching.length;

    const wsKey = `ws:${ws.name}`;
    const hasCurrent = CURRENT_PREVIEW && matching.some(f => f.path === CURRENT_PREVIEW);
    const wsOpen = Boolean(query || VAULT_CAT !== "all" || hasCurrent || OPEN_TREE_KEYS.has(wsKey));
    const wsDet = el("details", { className: "tree-ws", open: wsOpen });
    wsDet.addEventListener("toggle", () => {
      if (wsDet.open) OPEN_TREE_KEYS.add(wsKey);
      else OPEN_TREE_KEYS.delete(wsKey);
    });
    wsDet.appendChild(
      el("summary", { className: "tree-ws-sum" }, [
        el("span", { className: "tree-ws-name", textContent: ws.name }),
        el("span", { className: "count-mono", textContent: String(matching.length) }),
      ])
    );

    const wsBody = el("div", { className: "tree-ws-body" });
    // Group into nested folders cleanly inside each workspace
    const rootNode = { files: [], folders: new Map() };
    matching.forEach(f => {
      const segs = f.folder ? f.folder.split("/").filter(Boolean) : [];
      let cur = rootNode;
      segs.forEach((seg, idx) => {
        if (!cur.folders.has(seg)) {
          cur.folders.set(seg, { name: seg, key: `${wsKey}/${segs.slice(0, idx + 1).join("/")}`, files: [], folders: new Map() });
        }
        cur = cur.folders.get(seg);
      });
      cur.files.push(f);
    });

    const appendNode = (node, target, depth) => {
      const folderKeys = [...node.folders.keys()].sort((a, b) => a.localeCompare(b));
      folderKeys.forEach(fk => {
        const sub = node.folders.get(fk);
        const subHasCurr = CURRENT_PREVIEW && subMatchesPath(sub, CURRENT_PREVIEW);
        const fOpen = Boolean(query || VAULT_CAT !== "all" || subHasCurr || OPEN_TREE_KEYS.has(sub.key));
        const fDet = el("details", { className: "tree-folder", open: fOpen });
        fDet.addEventListener("toggle", () => {
          if (fDet.open) OPEN_TREE_KEYS.add(sub.key);
          else OPEN_TREE_KEYS.delete(sub.key);
        });
        fDet.appendChild(
          el("summary", { className: "tree-folder-sum" }, [
            svgIcon("i-folder"),
            el("span", { className: "tree-folder-name", textContent: sub.name }),
            el("span", { className: "count-mono", textContent: String(countNodeFiles(sub)) }),
          ])
        );
        const subBody = el("div", { className: "tree-folder-body" });
        appendNode(sub, subBody, depth + 1);
        fDet.appendChild(subBody);
        target.appendChild(fDet);
      });

      node.files.forEach(f => target.appendChild(makeTreeFileBtn(f)));
    };

    appendNode(rootNode, wsBody, 0);
    wsDet.appendChild(wsBody);
    host.appendChild(wsDet);
  });

  document.getElementById("vault-file-count").textContent = `${totalShown} files`;
  if (totalShown === 0) {
    host.appendChild(el("div", { className: "sub", style: "padding:8px 4px;", textContent: "No matching notes or Canvas files in this category" }));
  }
}

function countNodeFiles(node) {
  let n = node.files.length;
  node.folders.forEach(f => { n += countNodeFiles(f); });
  return n;
}

function subMatchesPath(node, targetPath) {
  if (node.files.some(f => f.path === targetPath)) return true;
  for (const sub of node.folders.values()) {
    if (subMatchesPath(sub, targetPath)) return true;
  }
  return false;
}

function makeTreeFileBtn(f) {
  const isAct = f.path === CURRENT_PREVIEW;
  const tagText = f.ext === "canvas" ? "CVS" : (f.ext === "excalidraw" ? "EXC" : (f.isDraft ? "DRF" : "MD"));
  return el("button", {
    type: "button",
    className: `tree-file ${isAct ? "active" : ""}`,
    title: f.path,
    onClick: () => safeAction(() => previewNote(f.path)),
  }, [
    el("span", { className: "tree-file-name", textContent: f.name.replace(/\.excalidraw\.md$/i, ".excalidraw") }),
    el("span", { className: `tree-ext ${f.ext}`, textContent: tagText }),
  ]);
}

function resolveWikilink(target) {
  const baseTarget = String(target || "").split("#")[0].split("|")[0].trim().replace(/\\/g, "/");
  if (!baseTarget) return null;
  const all = getAllVaultFiles();
  const candidates = [baseTarget.toLowerCase(), `${baseTarget.toLowerCase()}.md`, `${baseTarget.toLowerCase()}.canvas`];
  for (const f of all) {
    const pLow = f.path.toLowerCase();
    const rLow = (f.relPath || "").toLowerCase();
    const nLow = (f.name || "").toLowerCase();
    const nStem = nLow.replace(/\.(md|canvas)$/i, "");
    if (candidates.includes(pLow) || candidates.includes(rLow) || candidates.includes(nLow) || nStem === baseTarget.toLowerCase()) {
      return f.path;
    }
  }
  return null;
}

function renderInlineMd(parent, text) {
  // Tokenize code spans, bold, italic, strike, markdown links, and [[wikilinks]] strictly using DOM nodes (zero innerHTML).
  const re = /(`[^`\n]+`|\[\[[^\]]+\]\]|\[[^\]]+\]\([^)\s]+\)|\*\*[^*\n]+\*\*|\*[^*\n]+\*|~~[^~\n]+~~)/g;
  let last = 0;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
    const tok = m[0];
    if (tok.startsWith("`")) {
      parent.appendChild(el("code", { className: "md-inline-code", textContent: tok.slice(1, -1) }));
    } else if (tok.startsWith("[[")) {
      const inner = tok.slice(2, -2);
      const parts = inner.split("|");
      const target = parts[0].trim();
      const label = (parts[1] || parts[0]).trim();
      const resolved = resolveWikilink(target);
      if (resolved) {
        parent.appendChild(el("button", {
          type: "button",
          className: "md-wikilink",
          title: `Open ${resolved}`,
          textContent: label,
          onClick: () => safeAction(() => previewNote(resolved)),
        }));
      } else {
        parent.appendChild(el("span", { className: "md-wikilink missing", textContent: label }));
      }
    } else if (tok.startsWith("[")) {
      const splitIdx = tok.indexOf("](");
      const lbl = tok.slice(1, splitIdx);
      const href = tok.slice(splitIdx + 2, -1).trim();
      const safeProto = /^(https?:|mailto:)/i.test(href);
      if (safeProto) {
        parent.appendChild(el("a", { href, target: "_blank", rel: "noopener noreferrer", className: "md-link", textContent: lbl }));
      } else if (href.startsWith("file://")) {
        const fname = decodeURIComponent(href.split("/").pop() || "").split("#")[0];
        const resolved = resolveWikilink(fname);
        if (resolved) {
          parent.appendChild(el("button", {
            type: "button",
            className: "md-wikilink",
            textContent: lbl,
            onClick: () => safeAction(() => previewNote(resolved)),
          }));
        } else {
          parent.appendChild(el("span", { className: "md-link-muted", textContent: lbl }));
        }
      } else {
        parent.appendChild(document.createTextNode(lbl));
      }
    } else if (tok.startsWith("**")) {
      const strong = el("strong");
      renderInlineMd(strong, tok.slice(2, -2));
      parent.appendChild(strong);
    } else if (tok.startsWith("~~")) {
      const del = el("del");
      renderInlineMd(del, tok.slice(2, -2));
      parent.appendChild(del);
    } else if (tok.startsWith("*")) {
      const em = el("em");
      renderInlineMd(em, tok.slice(1, -1));
      parent.appendChild(em);
    }
    last = re.lastIndex;
  }
  if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
}

function parseFrontmatter(raw) {
  const txt = String(raw || "").replace(/\r\n/g, "\n");
  if (!txt.startsWith("---\n")) return { meta: [], body: txt };
  const endIdx = txt.indexOf("\n---", 4);
  if (endIdx < 0) return { meta: [], body: txt };
  const head = txt.slice(4, endIdx).trim();
  const body = txt.slice(endIdx + 4).replace(/^\n+/, "");
  const meta = [];
  head.split("\n").forEach(line => {
    const colon = line.indexOf(":");
    if (colon > 0) {
      const k = line.slice(0, colon).trim();
      const v = line.slice(colon + 1).trim();
      if (k && v) meta.push([k, v]);
    }
  });
  return { meta, body };
}

function renderMarkdownInto(container, rawText) {
  clearNode(container);
  const { body } = parseFrontmatter(rawText);
  const lines = body.split("\n");
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();
    if (!trimmed) { i++; continue; }

    // Fenced code blocks
    if (trimmed.startsWith("```")) {
      const lang = trimmed.slice(3).trim() || "text";
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      container.appendChild(
        el("div", { className: "md-code-block" }, [
          el("div", { className: "md-code-head", textContent: lang }),
          el("pre", null, [el("code", { textContent: codeLines.join("\n") })]),
        ])
      );
      continue;
    }

    // Horizontal rule
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      container.appendChild(el("hr", { className: "md-hr" }));
      i++;
      continue;
    }

    // Headings
    const hm = /^(#{1,4})\s+(.+)$/.exec(trimmed);
    if (hm) {
      const tag = "h" + hm[1].length;
      const hEl = el(tag, { className: "md-h" });
      renderInlineMd(hEl, hm[2].trim());
      container.appendChild(hEl);
      i++;
      continue;
    }

    // Blockquotes & Obsidian callouts
    if (trimmed.startsWith(">")) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i++;
      }
      const callMatch = /^\[!([A-Za-z-]+)\]\s*(.*)$/.exec(quoteLines[0] || "");
      if (callMatch) {
        const kind = callMatch[1].toLowerCase();
        const box = el("div", { className: `md-callout kind-${kind}` });
        box.appendChild(el("div", { className: "md-callout-title", textContent: (callMatch[2] || callMatch[1]).trim() }));
        quoteLines.slice(1).forEach(ql => {
          if (ql.trim()) {
            const p = el("p");
            renderInlineMd(p, ql);
            box.appendChild(p);
          }
        });
        container.appendChild(box);
      } else {
        const bq = el("blockquote", { className: "md-quote" });
        const p = el("p");
        renderInlineMd(p, quoteLines.join(" "));
        bq.appendChild(p);
        container.appendChild(bq);
      }
      continue;
    }

    // Markdown table
    if (trimmed.includes("|") && i + 1 < lines.length && /^\s*\|?\s*[-:]+(\s*\|\s*[-:]+)+\s*\|?\s*$/.test(lines[i + 1])) {
      const parseRow = r => r.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim());
      const headers = parseRow(trimmed);
      i += 2;
      const tbody = el("tbody");
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
        const cells = parseRow(lines[i]);
        tbody.appendChild(el("tr", null, headers.map((_, idx) => {
          const td = el("td");
          renderInlineMd(td, cells[idx] || "");
          return td;
        })));
        i++;
      }
      const thead = el("thead", null, [
        el("tr", null, headers.map(h => {
          const th = el("th");
          renderInlineMd(th, h);
          return th;
        })),
      ]);
      container.appendChild(el("div", { className: "md-table-wrap" }, [el("table", { className: "list-table" }, [thead, tbody])]));
      continue;
    }

    // Lists & Task checklists
    if (/^(\s*[-*+]|\s*\d+\.)\s+/.test(line)) {
      const ordered = /^\s*\d+\.\s+/.test(line);
      const listEl = el(ordered ? "ol" : "ul", { className: "md-list" });
      while (i < lines.length && /^(\s*[-*+]|\s*\d+\.)\s+/.test(lines[i])) {
        const rawItem = lines[i].replace(/^(\s*[-*+]|\s*\d+\.)\s+/, "");
        const taskMatch = /^\[([ xX])\]\s+(.*)$/.exec(rawItem);
        const li = el("li", { className: taskMatch ? "md-task-item" : "" });
        if (taskMatch) {
          const done = taskMatch[1].toLowerCase() === "x";
          li.appendChild(el("span", { className: `md-check ${done ? "done" : ""}`, textContent: done ? "✓" : "" }));
          const span = el("span", { className: done ? "done-text" : "" });
          renderInlineMd(span, taskMatch[2]);
          li.appendChild(span);
        } else {
          renderInlineMd(li, rawItem);
        }
        listEl.appendChild(li);
        i++;
      }
      container.appendChild(listEl);
      continue;
    }

    // Paragraph (gather consecutive plain lines)
    const para = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith("#") &&
      !lines[i].trim().startsWith(">") &&
      !lines[i].trim().startsWith("```") &&
      !/^(\s*[-*+]|\s*\d+\.)\s+/.test(lines[i]) &&
      !/^(-{3,}|\*{3,}|_{3,})$/.test(lines[i].trim())
    ) {
      para.push(lines[i].trim());
      i++;
    }
    const pEl = el("p");
    renderInlineMd(pEl, para.join(" "));
    container.appendChild(pEl);
  }

  if (!container.firstChild) {
    container.appendChild(el("div", { className: "sub", textContent: "Empty Markdown file" }));
  }
}

const CANVAS_COLORS = {
  "1": "#df6159",
  "2": "#e08c45",
  "3": "#d9b650",
  "4": "#48b884",
  "5": "#569cd6",
  "6": "#a982e8",
};

function renderCanvasInto(container, rawText) {
  clearNode(container);
  let data;
  try {
    data = JSON.parse(rawText);
  } catch (e) {
    container.appendChild(el("div", { className: "sub", textContent: "Invalid Canvas JSON — switch to Source view to inspect" }));
    return;
  }
  const nodes = Array.isArray(data.nodes) ? data.nodes : [];
  const edges = Array.isArray(data.edges) ? data.edges : [];
  const byId = new Map(nodes.map(n => [n.id, n]));

  container.appendChild(
    el("div", { className: "canvas-summary" }, [
      el("span", { className: "pill ok", textContent: `${nodes.length} nodes` }),
      el("span", { className: "pill", textContent: `${edges.length} connections` }),
      el("span", { className: "count-mono", textContent: "Structured whiteboard preview" }),
    ])
  );

  const sortedNodes = [...nodes].sort((a, b) => ((a.y || 0) - (b.y || 0)) || ((a.x || 0) - (b.x || 0)));
  const grid = el("div", { className: "canvas-grid" });
  sortedNodes.forEach(n => {
    const accent = CANVAS_COLORS[String(n.color || "")] || "#9f968e";
    const card = el("div", { className: "canvas-node-card", style: `border-left: 3px solid ${accent};` });
    const kindLbl = n.type === "group" ? "Group" : (n.type === "file" ? "Linked file" : (n.type === "link" ? "Web link" : "Note block"));
    card.appendChild(
      el("div", { className: "canvas-node-meta" }, [
        el("span", { className: "count-mono", textContent: n.label ? `${kindLbl} · ${n.label}` : kindLbl }),
      ])
    );
    if (n.type === "file" && n.file) {
      const target = resolveWikilink(n.file);
      if (target) {
        card.appendChild(el("button", { type: "button", className: "md-wikilink", textContent: n.file, onClick: () => safeAction(() => previewNote(target)) }));
      } else {
        card.appendChild(el("div", { className: "count-mono", textContent: n.file }));
      }
    } else if (n.type === "link" && n.url) {
      const safe = /^https?:/i.test(n.url);
      card.appendChild(safe ? el("a", { href: n.url, target: "_blank", rel: "noopener noreferrer", className: "md-link", textContent: n.url }) : el("div", { className: "count-mono", textContent: n.url }));
    } else if (n.text) {
      const mdBox = el("div", { className: "md-prose compact" });
      renderMarkdownInto(mdBox, n.text);
      card.appendChild(mdBox);
    }
    grid.appendChild(card);
  });
  container.appendChild(grid);

  if (edges.length > 0) {
    const eTitle = el("h3", { style: "margin:18px 0 8px;", textContent: "Node connections" });
    container.appendChild(eTitle);
    const eList = el("div", { className: "canvas-edges" });
    const snippet = id => {
      const nd = byId.get(id);
      if (!nd) return id;
      const firstLine = String(nd.label || nd.file || nd.text || id).split("\n")[0].replace(/^#+\s*/, "").trim();
      return firstLine.slice(0, 42);
    };
    edges.forEach(ed => {
      eList.appendChild(
        el("div", { className: "canvas-edge-row" }, [
          el("span", { className: "canvas-edge-end", textContent: snippet(ed.fromNode) }),
          el("span", { className: "pill muted", textContent: ed.label ? `→ ${ed.label} →` : "→" }),
          el("span", { className: "canvas-edge-end", textContent: snippet(ed.toNode) }),
        ])
      );
    });
    container.appendChild(eList);
  }
}

function renderActivePreviewBody() {
  const renderedEl = document.getElementById("preview-rendered");
  const rawEl = document.getElementById("preview-body");
  const metaEl = document.getElementById("preview-meta");
  const btnRend = document.getElementById("btn-preview-rendered");
  const btnSrc = document.getElementById("btn-preview-source");

  btnRend.classList.toggle("active", PREVIEW_MODE === "rendered");
  btnSrc.classList.toggle("active", PREVIEW_MODE === "source");

  if (!CURRENT_PREVIEW) {
    metaEl.style.display = "none";
    renderedEl.style.display = PREVIEW_MODE === "rendered" ? "block" : "none";
    rawEl.style.display = PREVIEW_MODE === "source" ? "block" : "none";
    return;
  }

  rawEl.textContent = PREVIEW_RAW || "";
  const { meta } = parseFrontmatter(PREVIEW_RAW);
  clearNode(metaEl);
  if (meta.length > 0 && PREVIEW_MODE === "rendered") {
    meta.forEach(([k, v]) => {
      metaEl.appendChild(el("span", { className: "pill", textContent: `${k}: ${v}` }));
    });
    metaEl.style.display = "flex";
  } else {
    metaEl.style.display = "none";
  }

  if (PREVIEW_MODE === "source") {
    renderedEl.style.display = "none";
    rawEl.style.display = "block";
    return;
  }

  rawEl.style.display = "none";
  renderedEl.style.display = "block";

  if (CURRENT_PREVIEW.endsWith(".canvas")) {
    renderCanvasInto(renderedEl, PREVIEW_RAW);
  } else if (CURRENT_PREVIEW.endsWith(".excalidraw.md")) {
    clearNode(renderedEl);
    renderedEl.appendChild(
      el("div", { className: "md-callout kind-note" }, [
        el("div", { className: "md-callout-title", textContent: "Excalidraw diagram" }),
        el("p", { textContent: "This file stores compressed Excalidraw scene data. Switch to Source to inspect raw payload or click Open file to edit it visually in Obsidian." }),
      ])
    );
  } else {
    renderMarkdownInto(renderedEl, PREVIEW_RAW);
  }
}

function toggleVaultFullscreen(force) {
  const wb = document.getElementById("vault-workbench");
  const btn = document.getElementById("btn-preview-fullscreen");
  if (!wb || !btn) return;
  PREVIEW_FS = typeof force === "boolean" ? force : !PREVIEW_FS;
  if (PREVIEW_FS && GRAPH_FS) toggleGraphFullscreen(false);
  wb.classList.toggle("is-fullscreen", PREVIEW_FS);
  document.documentElement.classList.toggle("hg-reader-fs", PREVIEW_FS || GRAPH_FS);
  clearNode(btn);
  btn.appendChild(svgIcon(PREVIEW_FS ? "i-compress" : "i-expand"));
  btn.appendChild(el("span", { textContent: PREVIEW_FS ? "Exit fullscreen" : "Fullscreen" }));
  if (PREVIEW_FS) wb.classList.remove("sidebar-collapsed");
}

function toggleVaultSidebar() {
  const wb = document.getElementById("vault-workbench");
  if (wb) wb.classList.toggle("sidebar-collapsed");
}

function toggleGraphFullscreen(force) {
  const gp = document.getElementById("vault-graph-panel");
  const btn = document.getElementById("btn-graph-fullscreen");
  if (!gp || !btn) return;
  GRAPH_FS = typeof force === "boolean" ? force : !GRAPH_FS;
  if (GRAPH_FS && PREVIEW_FS) toggleVaultFullscreen(false);
  gp.classList.toggle("is-fullscreen", GRAPH_FS);
  document.documentElement.classList.toggle("hg-reader-fs", GRAPH_FS || PREVIEW_FS);
  clearNode(btn);
  btn.appendChild(svgIcon(GRAPH_FS ? "i-compress" : "i-expand"));
  btn.appendChild(el("span", { textContent: GRAPH_FS ? "Exit fullscreen" : "Fullscreen" }));
  if (GRAPH_FS) gp.classList.remove("sidebar-collapsed");
  startGraphLoop();
}

function toggleGraphSidebar() {
  const gp = document.getElementById("vault-graph-panel");
  if (gp) gp.classList.toggle("sidebar-collapsed");
}

async function previewNote(relPath) {
  const data = await apiGet("/api/note?path=" + encodeURIComponent(relPath));
  CURRENT_PREVIEW = relPath;
  PREVIEW_RAW = data.content || "";
  document.getElementById("preview-title").textContent = relPath;
  document.getElementById("preview-open-btn").style.display = "inline-flex";
  renderActivePreviewBody();
  renderVaultTree();
}

// ── VAULT KNOWLEDGE & LIVE AGENT GRAPH ─────────────────────────────────────

function setVaultView(mode) {
  VAULT_VIEW = mode === "graph" ? "graph" : "reader";
  if (VAULT_VIEW === "graph" && PREVIEW_FS) toggleVaultFullscreen(false);
  if (VAULT_VIEW === "reader" && GRAPH_FS) toggleGraphFullscreen(false);
  const wb = document.getElementById("vault-workbench");
  const gp = document.getElementById("vault-graph-panel");
  const stats = document.getElementById("graph-head-stats");
  if (wb) wb.style.display = VAULT_VIEW === "reader" ? "grid" : "none";
  if (gp) gp.style.display = VAULT_VIEW === "graph" ? "grid" : "none";
  if (stats) stats.style.display = VAULT_VIEW === "graph" ? "flex" : "none";
  const bRead = document.getElementById("btn-vaults-view-reader");
  const bGraph = document.getElementById("btn-vaults-view-graph");
  if (bRead) bRead.classList.toggle("active", VAULT_VIEW === "reader");
  if (bGraph) bGraph.classList.toggle("active", VAULT_VIEW === "graph");
  if (VAULT_VIEW === "graph") {
    safeAction(() => loadVaultGraph(Boolean(GRAPH_DATA)));
  } else {
    stopGraphLoop();
  }
}

async function loadVaultGraph(preserveLayout = false) {
  GRAPH_DATA = await apiGet("/api/graph?hours=72");
  const wsSel = document.getElementById("graph-ws-filter");
  if (wsSel) {
    const prev = wsSel.value || "all";
    clearNode(wsSel);
    wsSel.appendChild(el("option", { value: "all", textContent: "All workspaces" }));
    (GRAPH_DATA.workspaces || []).forEach(w => wsSel.appendChild(el("option", { value: w, textContent: w })));
    if ([...wsSel.options].some(o => o.value === prev)) wsSel.value = prev;
  }
  const sum = GRAPH_DATA.summary || {};
  document.getElementById("graph-stat-notes").textContent = `${sum.vaultNodes || 0} notes · ${sum.vaultEdges || 0} links`;
  const agEl = document.getElementById("graph-stat-agents");
  agEl.textContent = `${sum.liveAgents || 0} live agents · ${sum.timelineCount || 0} events`;
  agEl.className = `pill ${(sum.liveAgents || 0) > 0 ? "ok" : ""}`;
  computeGraphLayout(GRAPH_DATA, preserveLayout);
  renderVaultGraph();
  renderGraphSidebars();
  startGraphLoop();
}

function computeGraphLayout(data, preserveExisting = false) {
  const nodes = data.nodes || [];
  const edges = data.edges || [];
  const W = 960;
  const H = 620;
  const cx = W / 2;
  const cy = H / 2;

  const wsNames = [...new Set(nodes.map(n => n.workspace).filter(w => w && !w.startsWith("_")))];
  const anchorMap = new Map();
  wsNames.forEach((ws, idx) => {
    const ang = (idx / Math.max(1, wsNames.length)) * Math.PI * 2 - Math.PI / 2;
    anchorMap.set(ws, { x: cx + Math.cos(ang) * 285, y: cy + Math.sin(ang) * 195 });
  });
  anchorMap.set("_agents", { x: cx, y: cy - 35 });
  anchorMap.set("_projects", { x: cx + 95, y: cy + 45 });
  anchorMap.set("_active_dirs", { x: cx - 95, y: cy + 45 });
  GRAPH_ANCHORS = anchorMap;

  const nextPos = new Map();
  nodes.forEach((n, idx) => {
    if (preserveExisting && GRAPH_POS.has(n.id)) {
      const old = GRAPH_POS.get(n.id);
      nextPos.set(n.id, { x: old.x, y: old.y, vx: old.vx * 0.4, vy: old.vy * 0.4, fx: old.fx ?? null, fy: old.fy ?? null });
      return;
    }
    if (n.kind === "agent") {
      const agIdx = nodes.filter((x, j) => j < idx && x.kind === "agent").length;
      const agTot = Math.max(1, nodes.filter(x => x.kind === "agent").length);
      const ang = (agIdx / agTot) * Math.PI * 2;
      nextPos.set(n.id, {
        x: cx + Math.cos(ang) * (agTot > 1 ? 110 : 0),
        y: cy + Math.sin(ang) * (agTot > 1 ? 80 : 0),
        vx: 0,
        vy: 0,
        fx: null,
        fy: null,
      });
      return;
    }
    const anc = anchorMap.get(n.workspace) || { x: cx, y: cy };
    const hash = [...n.id].reduce((a, ch) => ((a * 31 + ch.charCodeAt(0)) & 0xffff), 7);
    const a = (hash % 360) * (Math.PI / 180);
    const r = 38 + (hash % 105);
    nextPos.set(n.id, {
      x: anc.x + Math.cos(a) * r,
      y: anc.y + Math.sin(a) * r,
      vx: 0,
      vy: 0,
      fx: null,
      fy: null,
    });
  });
  GRAPH_POS = nextPos;

  // Run quick warmup passes only on fresh layout; keep live rAF for interactive motion
  const warmup = preserveExisting ? 12 : 70;
  for (let s = 0; s < warmup; s++) {
    tickForceStep(nodes, edges, 0.55);
  }
  GRAPH_ALPHA = Math.max(GRAPH_ALPHA, preserveExisting ? 0.35 : 0.72);
}

function tickForceStep(nodes, edges, energy) {
  const W = 960;
  const H = 620;
  const cx = W / 2;
  const cy = H / 2;
  const posList = [];
  for (const n of nodes) {
    const p = GRAPH_POS.get(n.id);
    if (p) posList.push({ node: n, p });
  }

  for (let i = 0; i < posList.length; i++) {
    const pi = posList[i].p;
    const ni = posList[i].node;
    if (pi.fx !== null && pi.fx !== undefined) {
      pi.x = pi.fx;
      pi.y = pi.fy;
      pi.vx = 0;
      pi.vy = 0;
      continue;
    }
    const anc = GRAPH_ANCHORS.get(ni.workspace) || { x: cx, y: cy };
    pi.vx += (anc.x - pi.x) * 0.0052 * energy;
    pi.vy += (anc.y - pi.y) * 0.0052 * energy;
    // Soft global centering keep-inside pull
    pi.vx += (cx - pi.x) * 0.0012 * energy;
    pi.vy += (cy - pi.y) * 0.0012 * energy;

    for (let j = i + 1; j < posList.length; j++) {
      const pj = posList[j].p;
      let dx = pi.x - pj.x;
      let dy = pi.y - pj.y;
      const d2 = dx * dx + dy * dy + 0.05;
      if (d2 > 52000) continue;
      const dist = Math.sqrt(d2);
      const isAg = ni.kind === "agent" || posList[j].node.kind === "agent";
      const rep = (isAg ? 1650 : 960) * energy;
      let force = rep / d2;
      if (dist < 26) force += (26 - dist) * 0.16;
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      pi.vx += fx;
      pi.vy += fy;
      if (pj.fx === null || pj.fx === undefined) {
        pj.vx -= fx;
        pj.vy -= fy;
      }
    }
  }

  for (const e of edges) {
    const pa = GRAPH_POS.get(e.source);
    const pb = GRAPH_POS.get(e.target);
    if (!pa || !pb) continue;
    const dx = pb.x - pa.x;
    const dy = pb.y - pa.y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 1;
    const targetLen = e.kind.startsWith("agent-") ? 124 : 88;
    const stiffness = (e.kind.startsWith("agent-") ? 0.045 : 0.03) * Math.max(0.18, energy);
    const pull = (dist - targetLen) * stiffness;
    const fx = (dx / dist) * pull;
    const fy = (dy / dist) * pull;
    if (pa.fx === null || pa.fx === undefined) {
      pa.vx += fx;
      pa.vy += fy;
    }
    if (pb.fx === null || pb.fx === undefined) {
      pb.vx -= fx;
      pb.vy -= fy;
    }
  }

  for (let i = 0; i < posList.length; i++) {
    const item = posList[i];
    const p = item.p;
    if (p.fx !== null && p.fx !== undefined) {
      p.x = p.fx;
      p.y = p.fy;
      continue;
    }
    // Gentle organic float on active/agent nodes
    if (energy <= 0.12 && (item.node.kind === "agent" || item.node.live)) {
      p.vx += Math.sin(GRAPH_PHASE + i * 1.3) * 0.04;
      p.vy += Math.cos(GRAPH_PHASE * 0.8 + i * 1.7) * 0.04;
    }
    p.vx = Math.max(-18, Math.min(18, p.vx * 0.78));
    p.vy = Math.max(-18, Math.min(18, p.vy * 0.78));
    p.x = Math.max(36, Math.min(W - 36, p.x + p.vx));
    p.y = Math.max(36, Math.min(H - 36, p.y + p.vy));
  }
}

function reheatVaultGraph() {
  GRAPH_ALPHA = 1.0;
  const cx = 480;
  const cy = 310;
  GRAPH_POS.forEach((p) => {
    if (p.fx !== null && p.fx !== undefined) return;
    const dx = p.x - cx || (Math.random() - 0.5);
    const dy = p.y - cy || (Math.random() - 0.5);
    const d = Math.hypot(dx, dy) || 1;
    p.vx += (dx / d) * 3.2 + (Math.random() - 0.5) * 2.4;
    p.vy += (dy / d) * 3.2 + (Math.random() - 0.5) * 2.4;
  });
  startGraphLoop();
}

function syncGraphGeometryToSvg() {
  for (const item of GRAPH_EDGE_ELS) {
    const pa = GRAPH_POS.get(item.edge.source);
    const pb = GRAPH_POS.get(item.edge.target);
    if (!pa || !pb) continue;
    const mx = (pa.x + pb.x) / 2 + (pb.y - pa.y) * 0.08;
    const my = (pa.y + pb.y) / 2 - (pb.x - pa.x) * 0.08;
    item.el.setAttribute("d", `M ${pa.x.toFixed(1)} ${pa.y.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${pb.x.toFixed(1)} ${pb.y.toFixed(1)}`);
  }
  GRAPH_NODE_ELS.forEach((entry, id) => {
    const p = GRAPH_POS.get(id);
    if (p) entry.el.setAttribute("transform", `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`);
  });
}

function stopGraphLoop() {
  if (GRAPH_ANIM_ID) {
    cancelAnimationFrame(GRAPH_ANIM_ID);
    GRAPH_ANIM_ID = 0;
  }
}

function startGraphLoop() {
  if (GRAPH_ANIM_ID) return;
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const frame = () => {
    GRAPH_ANIM_ID = 0;
    if (CURRENT_TAB !== "vaults" || VAULT_VIEW !== "graph" || !GRAPH_DATA) return;
    const activeNodes = GRAPH_VIS_NODES.length ? GRAPH_VIS_NODES : (GRAPH_DATA.nodes || []);
    const activeEdges = GRAPH_VIS_EDGES.length ? GRAPH_VIS_EDGES : (GRAPH_DATA.edges || []);

    if (reduced && !GRAPH_DRAG && GRAPH_ALPHA <= 0.04) {
      return;
    }

    GRAPH_PHASE += 0.025;
    if (GRAPH_DRAG) {
      GRAPH_ALPHA = Math.max(GRAPH_ALPHA, 0.55);
    } else {
      const floor = reduced ? 0 : 0.045;
      GRAPH_ALPHA = Math.max(floor, GRAPH_ALPHA * 0.965);
    }
    tickForceStep(activeNodes, activeEdges, GRAPH_ALPHA);
    syncGraphGeometryToSvg();
    GRAPH_ANIM_ID = requestAnimationFrame(frame);
  };
  GRAPH_ANIM_ID = requestAnimationFrame(frame);
}

function svgWorldCoords(svg, clientX, clientY) {
  const rect = svg.getBoundingClientRect();
  if (!rect.width || !rect.height) return { x: 480, y: 310 };
  const vx = ((clientX - rect.left) / rect.width) * 960;
  const vy = ((clientY - rect.top) / rect.height) * 620;
  return {
    x: (vx - GRAPH_TF.tx) / GRAPH_TF.scale,
    y: (vy - GRAPH_TF.ty) / GRAPH_TF.scale,
  };
}

function updateGraphHighlight() {
  const focusId = GRAPH_HOVER || GRAPH_SELECTED;
  const neighbors = new Set();
  if (focusId) {
    neighbors.add(focusId);
    GRAPH_VIS_EDGES.forEach(e => {
      if (e.source === focusId) neighbors.add(e.target);
      if (e.target === focusId) neighbors.add(e.source);
    });
  }

  for (const item of GRAPH_EDGE_ELS) {
    const e = item.edge;
    const isHl = Boolean(focusId && (e.source === focusId || e.target === focusId));
    const isDim = Boolean(focusId && !isHl);
    let cls = "hg-edge";
    if (e.kind === "agent-live") cls += " is-live";
    else if (e.kind === "agent-edit") cls += " is-edit";
    if (isHl) cls += " highlight";
    else if (isDim) cls += " dim";
    item.el.setAttribute("class", cls);
  }

  GRAPH_NODE_ELS.forEach((entry, id) => {
    const n = entry.node;
    const isSel = GRAPH_SELECTED === id;
    const isHov = GRAPH_HOVER === id;
    const isDrag = GRAPH_DRAG && GRAPH_DRAG.id === id;
    const isDim = Boolean(focusId && !neighbors.has(id));
    entry.el.setAttribute(
      "class",
      `hg-node ${n.kind === "agent" ? "is-agent" : ""} ${isSel ? "selected" : ""} ${isHov ? "hovered" : ""} ${isDrag ? "dragging-node" : ""} ${isDim ? "dim" : ""}`
    );
    if (entry.labelEl) {
      const alwaysShow = n.kind === "agent" || n.live || isSel || isHov || (neighbors.has(id) && neighbors.size <= 16) || (n.inDegree + n.outDegree >= 6) || GRAPH_VIS_NODES.length <= 22;
      entry.labelEl.style.display = alwaysShow ? "block" : "none";
    }
  });
}

function getWorkspaceColor(wsName) {
  const palette = ["#efeae4", "#d9b650", "#569cd6", "#a982e8", "#e08c45", "#6cd09e"];
  let h = 0;
  for (let i = 0; i < (wsName || "").length; i++) h = (h * 33 + wsName.charCodeAt(i)) % palette.length;
  return palette[h];
}

function applyGraphTransform() {
  const root = document.getElementById("hg-graph-root");
  if (root) root.setAttribute("transform", `translate(${GRAPH_TF.tx} ${GRAPH_TF.ty}) scale(${GRAPH_TF.scale})`);
}

function renderVaultGraph() {
  const svg = document.getElementById("hg-graph-svg");
  if (!svg || !GRAPH_DATA) return;
  while (svg.firstChild) svg.removeChild(svg.firstChild);

  const q = ((document.getElementById("graph-search") || {}).value || "").trim().toLowerCase();
  const wsFilter = (document.getElementById("graph-ws-filter") || {}).value || "all";
  const showAgents = Boolean((document.getElementById("graph-show-agents") || { checked: true }).checked);
  const hideOrphans = Boolean((document.getElementById("graph-hide-orphans") || {}).checked);

  const allNodes = GRAPH_DATA.nodes || [];
  const allEdges = GRAPH_DATA.edges || [];

  const connectedIds = new Set();
  allEdges.forEach(e => { connectedIds.add(e.source); connectedIds.add(e.target); });

  const visibleIds = new Set();
  allNodes.forEach(n => {
    const isAgentLayer = n.kind === "agent" || n.kind === "workspace-file" || n.kind === "workspace-dir";
    if (!showAgents && isAgentLayer) return;
    if (hideOrphans && !connectedIds.has(n.id) && n.kind !== "agent") return;
    if (wsFilter !== "all" && n.workspace !== wsFilter && !isAgentLayer) return;
    if (q) {
      const hay = `${n.label} ${n.path || ""} ${n.workspace || ""}`.toLowerCase();
      if (!hay.includes(q)) return;
    }
    visibleIds.add(n.id);
  });

  if (q) {
    allEdges.forEach(e => {
      if (visibleIds.has(e.source) && (showAgents || !e.target.startsWith("agent:"))) visibleIds.add(e.target);
      if (visibleIds.has(e.target) && (showAgents || !e.source.startsWith("agent:"))) visibleIds.add(e.source);
    });
  }

  GRAPH_VIS_EDGES = allEdges.filter(e => visibleIds.has(e.source) && visibleIds.has(e.target));
  GRAPH_VIS_NODES = allNodes.filter(n => visibleIds.has(n.id));
  GRAPH_NODE_ELS = new Map();
  GRAPH_EDGE_ELS = [];

  const NS = "http://www.w3.org/2000/svg";
  const rootG = document.createElementNS(NS, "g");
  rootG.id = "hg-graph-root";
  rootG.setAttribute("transform", `translate(${GRAPH_TF.tx} ${GRAPH_TF.ty}) scale(${GRAPH_TF.scale})`);

  const edgeG = document.createElementNS(NS, "g");
  const nodeG = document.createElementNS(NS, "g");

  GRAPH_VIS_EDGES.forEach(e => {
    const pa = GRAPH_POS.get(e.source);
    const pb = GRAPH_POS.get(e.target);
    if (!pa || !pb) return;
    const mx = (pa.x + pb.x) / 2 + (pb.y - pa.y) * 0.08;
    const my = (pa.y + pb.y) / 2 - (pb.x - pa.x) * 0.08;
    const pathEl = document.createElementNS(NS, "path");
    pathEl.setAttribute("d", `M ${pa.x.toFixed(1)} ${pa.y.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${pb.x.toFixed(1)} ${pb.y.toFixed(1)}`);
    edgeG.appendChild(pathEl);
    GRAPH_EDGE_ELS.push({ edge: e, el: pathEl });
  });

  GRAPH_VIS_NODES.forEach(n => {
    const p = GRAPH_POS.get(n.id);
    if (!p) return;
    const g = document.createElementNS(NS, "g");
    g.setAttribute("transform", `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`);

    if (n.kind === "agent") {
      if (n.live) {
        const pulse = document.createElementNS(NS, "circle");
        pulse.setAttribute("cx", "0");
        pulse.setAttribute("cy", "0");
        pulse.setAttribute("r", "18");
        pulse.setAttribute("class", "hg-pulse");
        g.appendChild(pulse);
      }
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("r", n.live ? "15" : "12");
      c.setAttribute("fill", n.live ? "#ea622c" : "#2a2623");
      c.setAttribute("stroke", n.live ? "#efeae4" : "#e08c45");
      c.setAttribute("stroke-width", "2");
      g.appendChild(c);
    } else if (n.kind === "vault-canvas") {
      const rect = document.createElementNS(NS, "rect");
      rect.setAttribute("x", "-6");
      rect.setAttribute("y", "-6");
      rect.setAttribute("width", "12");
      rect.setAttribute("height", "12");
      rect.setAttribute("rx", "2");
      rect.setAttribute("transform", "rotate(45)");
      rect.setAttribute("fill", "#a982e8");
      rect.setAttribute("stroke", n.live ? "#ea622c" : "#121010");
      rect.setAttribute("stroke-width", n.live ? "2" : "1.2");
      g.appendChild(rect);
    } else {
      const deg = (n.inDegree || 0) + (n.outDegree || 0);
      const r = n.kind === "workspace-file" || n.kind === "workspace-dir" ? (n.live ? 9 : 7) : Math.min(11, 5 + deg * 0.65);
      const fill = n.kind === "workspace-file" ? "#48b884" : (n.kind === "workspace-dir" ? "#569cd6" : getWorkspaceColor(n.workspace));
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("r", String(r.toFixed(1)));
      c.setAttribute("fill", fill);
      c.setAttribute("stroke", n.live ? "#ea622c" : "#121010");
      c.setAttribute("stroke-width", n.live ? "2.2" : "1.2");
      g.appendChild(c);
    }

    const titleNode = document.createElementNS(NS, "title");
    titleNode.textContent = n.kind === "agent"
      ? `${n.label}${n.cwd ? " · " + n.cwd : ""} (drag to move, click to inspect)`
      : `${n.label} (${n.path || n.absPath || ""}) (drag to move, double-click to open)`;
    g.appendChild(titleNode);

    const txt = document.createElementNS(NS, "text");
    txt.setAttribute("class", "hg-node-lbl");
    txt.setAttribute("x", "0");
    txt.setAttribute("y", n.kind === "agent" ? "25" : "18");
    txt.setAttribute("text-anchor", "middle");
    txt.textContent = (n.label || "").slice(0, 26);
    g.appendChild(txt);

    g.addEventListener("mouseenter", () => {
      GRAPH_HOVER = n.id;
      updateGraphHighlight();
    });
    g.addEventListener("mouseleave", () => {
      if (GRAPH_HOVER === n.id) {
        GRAPH_HOVER = null;
        updateGraphHighlight();
      }
    });
    g.addEventListener("mousedown", ev => {
      if (ev.button !== 0) return;
      ev.stopPropagation();
      const pos = GRAPH_POS.get(n.id);
      if (!pos) return;
      const world = svgWorldCoords(svg, ev.clientX, ev.clientY);
      pos.fx = pos.x;
      pos.fy = pos.y;
      GRAPH_DRAG = {
        id: n.id,
        offsetX: pos.x - world.x,
        offsetY: pos.y - world.y,
        startX: ev.clientX,
        startY: ev.clientY,
        moved: false,
      };
      GRAPH_ALPHA = Math.max(GRAPH_ALPHA, 0.55);
      startGraphLoop();
      updateGraphHighlight();
    });
    g.addEventListener("dblclick", ev => {
      ev.stopPropagation();
      if ((n.kind === "vault-note" || n.kind === "vault-canvas") && n.path) {
        setVaultView("reader");
        safeAction(() => previewNote(n.path));
      }
    });
    nodeG.appendChild(g);
    GRAPH_NODE_ELS.set(n.id, { node: n, el: g, labelEl: txt });
  });

  rootG.appendChild(edgeG);
  rootG.appendChild(nodeG);
  svg.appendChild(rootG);

  updateGraphHighlight();
  renderGraphInspector();
  startGraphLoop();
}

function renderGraphInspector() {
  const insp = document.getElementById("graph-inspector");
  if (!insp || !GRAPH_DATA) return;
  const sel = GRAPH_SELECTED ? (GRAPH_DATA.nodes || []).find(x => x.id === GRAPH_SELECTED) : null;
  if (!sel) {
    insp.style.display = "none";
    clearNode(insp);
    return;
  }
  insp.style.display = "flex";
  clearNode(insp);
  const desc = sel.kind === "agent"
    ? `${sel.live ? "LIVE" : "Recent"} · ${sel.pids && sel.pids.length ? "PID " + sel.pids.join(", ") : ""} ${sel.cwd ? "· cwd " + sel.cwd : ""}`
    : `${sel.path || sel.absPath || ""} · ${sel.inDegree} in / ${sel.outDegree} out links`;
  insp.appendChild(el("div", { style: "min-width:0;flex:1;" }, [
    el("strong", { textContent: sel.label, style: "display:block;font-size:13px;" }),
    el("span", { className: "count-mono", textContent: desc.trim() }),
  ]));
  const acts = el("div", { className: "row-actions" });
  if ((sel.kind === "vault-note" || sel.kind === "vault-canvas") && sel.path) {
    acts.appendChild(el("button", {
      type: "button",
      className: "btn sm primary",
      textContent: "Open in Reader",
      onClick: () => {
        setVaultView("reader");
        safeAction(() => previewNote(sel.path));
      },
    }));
  }
  acts.appendChild(el("button", {
    type: "button",
    className: "btn sm",
    textContent: "Clear",
    onClick: () => {
      GRAPH_SELECTED = null;
      updateGraphHighlight();
      renderGraphInspector();
    },
  }));
  insp.appendChild(acts);
}

function fmtTimeShort(ts) {
  if (!ts) return "-";
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return String(ts).slice(11, 19) || String(ts);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function fmtRelAge(ts) {
  if (!ts) return "-";
  const d = new Date(ts);
  const ms = d.getTime();
  if (Number.isNaN(ms)) return String(ts).slice(11, 16) || "-";
  const sec = Math.max(0, Math.floor((Date.now() - ms) / 1000));
  if (sec < 60) return "now";
  if (sec < 3600) return `${Math.floor(sec / 60)}m ago`;
  if (sec < 86400) return `${Math.floor(sec / 3600)}h ago`;
  return `${Math.floor(sec / 86400)}d ago`;
}

function focusNodeInGraph(nodeId) {
  if (!nodeId || !GRAPH_DATA) return;
  GRAPH_SELECTED = nodeId;
  const p = GRAPH_POS.get(nodeId);
  if (p) {
    GRAPH_TF.scale = Math.max(GRAPH_TF.scale, 1.15);
    GRAPH_TF.tx = 480 - p.x * GRAPH_TF.scale;
    GRAPH_TF.ty = 310 - p.y * GRAPH_TF.scale;
    applyGraphTransform();
    GRAPH_ALPHA = Math.max(GRAPH_ALPHA, 0.4);
    startGraphLoop();
  }
  updateGraphHighlight();
  renderGraphInspector();
  renderGraphSidebars();
}

function findGraphNodeForEvent(ev) {
  if (!GRAPH_DATA) return null;
  const nodes = GRAPH_DATA.nodes || [];
  const f = (ev.file || "").trim();
  const s = (ev.shortFile || "").trim();
  if (!f) return null;
  return nodes.find(n =>
    n.absPath === f ||
    n.path === f ||
    n.path === s ||
    (n.path && f.endsWith("/" + n.path)) ||
    n.id === `file:${f}` ||
    n.id === `dir:${f}` ||
    n.id === `vault:${f}`
  ) || null;
}

function renderTimelineSparkline(items) {
  const sparkHost = document.getElementById("graph-tl-spark");
  if (!sparkHost) return;
  clearNode(sparkHost);
  if (!items || items.length === 0) {
    sparkHost.style.display = "none";
    return;
  }
  sparkHost.style.display = "block";
  const editCnt = items.filter(e => e.action === "edit").length;
  const readCnt = items.filter(e => e.action === "read").length;
  const liveCnt = items.filter(e => e.status === "live").length;

  sparkHost.appendChild(
    el("div", { className: "tl-spark-meta" }, [
      el("span", { className: "count-mono", textContent: `${editCnt} edits · ${readCnt} reads` }),
      el("span", { className: "count-mono", style: liveCnt ? "color:var(--accent-text);" : "", textContent: liveCnt ? `${liveCnt} live` : `${items.length} events` }),
    ])
  );

  // Bin newest-to-oldest events into 12 activity slices (left=older, right=newest)
  const buckets = Array.from({ length: 12 }, () => ({ count: 0, hasEdit: false, hasLive: false }));
  const nowSec = Date.now() / 1000;
  const epochs = items.map(e => Number(e.epoch) || (new Date(e.timestamp).getTime() / 1000) || nowSec);
  const minEp = Math.min(...epochs);
  const maxEp = Math.max(nowSec, ...epochs);
  const span = Math.max(300, maxEp - minEp);

  items.forEach((ev, idx) => {
    const ep = epochs[idx];
    const norm = Math.max(0, Math.min(0.999, (ep - minEp) / span));
    const bIdx = Math.floor(norm * 12);
    buckets[bIdx].count += Math.max(1, Number(ev.count || 1));
    if (ev.action === "edit") buckets[bIdx].hasEdit = true;
    if (ev.status === "live") buckets[bIdx].hasLive = true;
  });

  const maxB = Math.max(1, ...buckets.map(b => b.count));
  const barsWrap = el("div", { className: "tl-spark-bars", title: "Older -> Latest activity burst profile" });
  buckets.forEach((b, idx) => {
    const hPx = b.count === 0 ? 3 : Math.max(5, Math.round((b.count / maxB) * 24));
    const cls = `tl-spark-bar ${b.hasLive ? "has-live" : (b.hasEdit ? "has-edit" : "")}`;
    barsWrap.appendChild(
      el("div", {
        className: cls,
        style: `height:${hPx}px;`,
        title: `Slice ${idx + 1}: ${b.count} ops`,
      })
    );
  });
  sparkHost.appendChild(barsWrap);
}

function renderGraphSidebars() {
  if (!GRAPH_DATA) return;
  const liveHost = document.getElementById("graph-live-list");
  clearNode(liveHost);
  const live = GRAPH_DATA.liveAgents || [];
  if (live.length === 0) {
    liveHost.appendChild(el("div", { className: "sub", textContent: "No active agent CLI processes detected right now" }));
  } else {
    live.forEach(lp => {
      const convCount = (lp.conversationIds || []).length;
      const agentNodeId = lp.account ? `agent:${lp.platform}:${lp.account}` : `agent:${lp.platform}`;
      const isAct = GRAPH_SELECTED === agentNodeId;
      liveHost.appendChild(
        el("button", {
          type: "button",
          className: `graph-live-item ${isAct ? "active" : ""}`,
          title: "Click to focus this running agent on the live graph",
          onClick: () => {
            if (isAct) {
              GRAPH_SELECTED = null;
              GRAPH_AGENT_FILTER = "all";
              document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(b => b.classList.toggle("active", b.dataset.gagent === "all"));
              updateGraphHighlight();
              renderGraphInspector();
              renderGraphSidebars();
            } else {
              GRAPH_AGENT_FILTER = lp.platform || "all";
              document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(b => b.classList.toggle("active", b.dataset.gagent === GRAPH_AGENT_FILTER));
              focusNodeInGraph(agentNodeId);
            }
          },
        }, [
          el("div", { className: "graph-tl-top" }, [
            el("strong", { textContent: lp.account ? `${lp.platform} (${lp.account})` : lp.platform }),
            el("span", { className: "pill ok", textContent: `LIVE · pid ${lp.pid}` }),
          ]),
          el("div", { className: "count-mono", style: "margin-top:4px;overflow-wrap:anywhere;", textContent: `${lp.cwd || "~"}${convCount ? ` · ${convCount} open session` : ""}` }),
        ])
      );
    });
  }

  const tlHost = document.getElementById("graph-timeline-list");
  clearNode(tlHost);
  const items = (GRAPH_DATA.timeline || []).filter(ev => {
    if (GRAPH_AGENT_FILTER === "all") return true;
    if (GRAPH_AGENT_FILTER === "other") return ev.agent !== "agy" && ev.agent !== "opencode";
    return ev.agent === GRAPH_AGENT_FILTER;
  });
  renderTimelineSparkline(items);

  if (items.length === 0) {
    tlHost.appendChild(el("div", { className: "sub", textContent: "No recent agent file events in window" }));
    return;
  }

  const allVaultNodes = (GRAPH_DATA.nodes || []).filter(n => n.kind === "vault-note" || n.kind === "vault-canvas");
  const nowSec = Date.now() / 1000;
  const bucketGroups = [
    { key: "now", title: "Live burst (<= 15m)", items: [] },
    { key: "hour", title: "Past hour", items: [] },
    { key: "today", title: "Earlier today", items: [] },
    { key: "older", title: "Previous days", items: [] },
  ];

  items.forEach(ev => {
    const ep = Number(ev.epoch) || (new Date(ev.timestamp).getTime() / 1000) || 0;
    const age = Math.max(0, nowSec - ep);
    if (ev.status === "live" && age <= 900) bucketGroups[0].items.push(ev);
    else if (age <= 900) bucketGroups[0].items.push(ev);
    else if (age <= 3600) bucketGroups[1].items.push(ev);
    else if (age <= 86400) bucketGroups[2].items.push(ev);
    else bucketGroups[3].items.push(ev);
  });

  bucketGroups.forEach(grp => {
    if (grp.items.length === 0) return;
    const sec = el("div", { className: "tl-bucket" }, [
      el("div", { className: "tl-bucket-head" }, [
        el("span", { textContent: grp.title }),
        el("span", { textContent: String(grp.items.length) }),
      ]),
    ]);
    const rail = el("div", { className: "tl-rail" });

    grp.items.forEach(ev => {
      const matchedVault = allVaultNodes.find(n => n.absPath === ev.file || n.path === ev.file || (ev.file && n.absPath && ev.file.endsWith("/" + n.path)));
      const matchedNode = matchedVault || findGraphNodeForEvent(ev);
      const isLive = ev.status === "live";
      const actCls = `is-${ev.action || "read"}`;
      const short = String(ev.shortFile || ev.file || "");
      const slashIdx = short.lastIndexOf("/");
      const baseName = slashIdx >= 0 ? short.slice(slashIdx + 1) : short;
      const dirName = slashIdx > 0 ? short.slice(0, slashIdx) : "";
      const cnt = Number(ev.count || 1);
      const actText = `${(ev.action || "touch").toUpperCase()}${cnt > 1 ? ` ×${cnt}` : ""}`;

      const card = el("div", { className: `graph-timeline-row ${isLive ? "is-live" : ""}` }, [
        el("div", { className: "graph-tl-top" }, [
          el("span", { style: "display:inline-flex;align-items:center;gap:6px;min-width:0;" }, [
            el("strong", { textContent: ev.account ? `${ev.agent} · ${ev.account}` : ev.agent, style: "font-size:12px;" }),
            el("span", { className: `pill ${ev.action === "edit" ? "ok" : ""}`, textContent: actText }),
          ]),
          el("span", { className: "count-mono", title: fmtTimeShort(ev.timestamp), textContent: fmtRelAge(ev.timestamp) }),
        ]),
        el("div", { className: "tl-file-head" }, [
          el("span", { className: "tl-file-name", title: ev.file || short, textContent: baseName || short }),
          el("div", { className: "tl-mini-actions" }, [
            matchedNode
              ? el("button", {
                  type: "button",
                  className: "tl-act-btn",
                  textContent: "Focus",
                  title: "Highlight & center node on Graph",
                  onClick: () => focusNodeInGraph(matchedNode.id),
                })
              : null,
            matchedVault
              ? el("button", {
                  type: "button",
                  className: "tl-act-btn",
                  textContent: "Read",
                  title: "Open note in Markdown Reader",
                  onClick: () => {
                    if (GRAPH_FS) toggleGraphFullscreen(false);
                    setVaultView("reader");
                    safeAction(() => previewNote(matchedVault.path));
                  },
                })
              : null,
          ]),
        ]),
        dirName ? el("div", { className: "tl-file-dir", title: short, textContent: dirName }) : null,
      ]);

      rail.appendChild(
        el("div", { className: "tl-item" }, [
          el("span", { className: `tl-node-dot ${isLive ? "is-live" : actCls}` }),
          card,
        ])
      );
    });

    sec.appendChild(rail);
    tlHost.appendChild(sec);
  });
}

// ── AGENTS, MULTI-ACCOUNT & EXTERNAL KEYS ──────────────────────────────────

const AGY_FAILOVER_STRATEGIES = [
  { value: "balanced", label: "Balanced (quota + tier)" },
  { value: "highest-short", label: "Highest 5h quota" },
  { value: "consume-first", label: "Consume soonest-reset first" },
  { value: "round-robin", label: "Round-robin rotation" },
  { value: "soonest-reset", label: "Soonest reset" },
];

function formatResetCountdown(isoStr) {
  if (!isoStr) return "";
  const ms = Date.parse(isoStr);
  if (!Number.isFinite(ms)) return "";
  const diffSec = Math.floor((ms - Date.now()) / 1000);
  if (diffSec <= 0) return "due now";
  if (diffSec < 60) return "<1m";
  if (diffSec < 3600) return `${Math.ceil(diffSec / 60)}m`;
  const hrs = Math.floor(diffSec / 3600);
  const mins = Math.floor((diffSec % 3600) / 60);
  return mins > 0 ? `${hrs}h ${mins}m` : `${hrs}h`;
}

function nextResetPillInfo(agy) {
  const accounts = (agy && agy.accounts) || [];
  const nextAt = agy && agy.nextResetAt;
  const nextAcct = agy && agy.nextResetAccount;
  const exhaustedCount = Number((agy && agy.exhaustedCount) || 0);
  const readyCount = Number((agy && agy.readyCount) || 0);
  if (nextAt) {
    const cd = formatResetCountdown(nextAt) || "soon";
    const acctPrefix = nextAcct ? `${nextAcct} in ` : "";
    const cls = readyCount === 0 || exhaustedCount > 0 ? "pill warn" : "pill ok";
    return { cls, text: `Next quota reset: ${acctPrefix}${cd}` };
  }
  if (accounts.length === 0) {
    return { cls: "pill", text: "Next quota reset: No accounts" };
  }
  if (exhaustedCount > 0) {
    return { cls: "pill warn", text: `Next quota reset: Pending (${exhaustedCount} exhausted)` };
  }
  return { cls: "pill ok", text: `Next quota reset: All ${readyCount || accounts.length} ready` };
}

function syncLiveNextResetPill() {
  const pill = document.getElementById("agy-next-reset-pill");
  if (!pill) return;
  const agy = AGY_DATA || (STATE && STATE.agy);
  if (!agy) return;
  const info = nextResetPillInfo(agy);
  pill.className = info.cls;
  pill.textContent = info.text;
}

async function updateAgyFailover(payload, toastMsg) {
  const res = await apiPost("/api/agents/failover", payload);
  if (res.agy) AGY_DATA = res.agy;
  if (res.settings && STATE) {
    STATE.settings = res.settings;
    renderSettingsTab();
  }
  if (STATE && res.agy) STATE.agy = res.agy;
  renderAgentsAndKeys();
  if (toastMsg) showToast(toastMsg);
}

async function checkAgyFailoverNow(btnEl) {
  const prevText = btnEl ? btnEl.textContent : "";
  if (btnEl) {
    btnEl.disabled = true;
    btnEl.textContent = "Checking...";
  }
  try {
    const res = await apiPost("/api/agents/failover", { checkNow: true });
    if (res.agy) {
      AGY_DATA = res.agy;
      if (STATE) STATE.agy = res.agy;
    }
    if (res.settings && STATE) {
      STATE.settings = res.settings;
      renderSettingsTab();
    }
    renderAgentsAndKeys();
    const rec = res.reconcile || {};
    if (rec.secretServiceLocked) {
      showToast("Rotation deferred: active AGY session holds Linux Secret Service lock");
    } else if (rec.reclaimed) {
      showToast(`Reclaimed preferred account '${rec.to}' after quota reset`);
    } else if (rec.switched) {
      showToast(`Rotated active account to '${rec.to}'`);
    } else if (rec.available === false) {
      showToast(rec.reason || "agy-cli-manager unavailable");
    } else if (rec.action === "all_exhausted") {
      showToast("All accounts are currently on quota cooldown");
    } else {
      showToast("Failover check complete · active quota healthy");
    }
  } finally {
    if (btnEl && btnEl.isConnected) {
      btnEl.disabled = false;
      btnEl.textContent = prevText || "Check / rotate now";
    }
  }
}

function buildAgyFailoverBar(agy) {
  const switchMode = String((agy && agy.switchMode) || "auto").toLowerCase() === "manual" ? "manual" : "auto";
  const isAuto = switchMode === "auto";
  const strategy = String((agy && agy.candidateStrategy) || (agy && agy.switchPolicy && agy.switchPolicy.candidate_strategy) || "balanced");
  const settingsReclaim = STATE && STATE.settings ? STATE.settings.autoQuotaReclaimOnReset !== false : true;
  const reclaimOnReset = agy && agy.reclaimOnReset !== undefined ? Boolean(agy.reclaimOnReset) : settingsReclaim;
  const readyCount = Number((agy && agy.readyCount) || 0);
  const exhaustedCount = Number((agy && agy.exhaustedCount) || 0);
  const resetInfo = nextResetPillInfo(agy);

  const stratOpts = AGY_FAILOVER_STRATEGIES.some(o => o.value === strategy)
    ? AGY_FAILOVER_STRATEGIES
    : [{ value: strategy, label: strategy }, ...AGY_FAILOVER_STRATEGIES];

  const stratSelect = el("select", { id: "agy-failover-strategy" },
    stratOpts.map(o => el("option", { value: o.value, selected: o.value === strategy, textContent: o.label }))
  );
  stratSelect.addEventListener("change", () => safeAction(() =>
    updateAgyFailover({ strategy: stratSelect.value }, `Failover strategy set to ${stratSelect.value}`)
  ));

  const autoSwitchBtn = el("button", {
    type: "button",
    id: "agy-failover-mode-btn",
    role: "switch",
    "aria-checked": isAuto ? "true" : "false",
    className: `status-toggle ${isAuto ? "on" : ""}`,
    onClick: () => safeAction(() =>
      updateAgyFailover(
        { mode: isAuto ? "manual" : "auto" },
        isAuto ? "Switched AGY quota failover to manual mode" : "Enabled automatic AGY quota failover"
      )
    ),
  }, [
    el("span", { className: `dot ${isAuto ? "" : "off"}` }),
    el("span", { textContent: "Auto-switch on quota/reset" }),
  ]);

  const reclaimBtn = el("button", {
    type: "button",
    id: "agy-reclaim-reset-btn",
    role: "switch",
    "aria-checked": reclaimOnReset ? "true" : "false",
    className: `status-toggle ${reclaimOnReset ? "on" : ""}`,
    onClick: () => safeAction(() =>
      updateAgyFailover(
        { reclaimOnReset: !reclaimOnReset },
        !reclaimOnReset ? "Auto-reclaim Pro/default account on reset enabled" : "Auto-reclaim on reset paused"
      )
    ),
  }, [
    el("span", { className: `dot ${reclaimOnReset ? "" : "off"}` }),
    el("span", { textContent: "Auto-reclaim Pro/default after reset" }),
  ]);

  const checkBtn = el("button", {
    type: "button",
    id: "btn-agy-failover-check",
    className: "btn sm accent",
    textContent: "Check / rotate now",
  });
  checkBtn.addEventListener("click", () => safeAction(() => checkAgyFailoverNow(checkBtn)));

  const resetPill = el("span", {
    id: "agy-next-reset-pill",
    className: resetInfo.cls,
    title: (agy && agy.nextResetAt) ? `Reset at ${agy.nextResetAt}` : "Earliest upcoming quota cooldown reset",
    textContent: resetInfo.text,
  });

  return el("div", { className: "agy-failover-bar", id: "agy-failover-panel" }, [
    el("div", { className: "agy-failover-head" }, [
      el("div", { className: "agy-failover-title-wrap" }, [
        el("h4", { textContent: "Auto-Failover & Reset Reclaim" }),
        el("span", {
          className: "count-mono",
          textContent: `${readyCount} ready · ${exhaustedCount} exhausted · ${isAuto ? "Auto" : "Manual"}`,
        }),
      ]),
      resetPill,
    ]),
    el("div", { className: "agy-failover-controls" }, [
      autoSwitchBtn,
      el("div", { className: "agy-failover-strategy-wrap" }, [
        el("label", { htmlFor: "agy-failover-strategy", textContent: "Candidate strategy" }),
        stratSelect,
      ]),
      reclaimBtn,
      checkBtn,
    ]),
  ]);
}

function renderAgentsAndKeys() {
  const isInstalled = p => Boolean(p.installed !== undefined ? p.installed : p.available);
  const grid = document.getElementById("platforms-grid");
  const missingWrap = document.getElementById("platforms-missing-wrap");
  const missingList = document.getElementById("platforms-missing-list");
  clearNode(grid);
  clearNode(missingList);
  populateLaunchCwdSelects();

  const plats = STATE.platforms || [];
  const installedPlats = plats.filter(isInstalled);
  const missingPlats = plats.filter(p => !isInstalled(p));
  const agy = AGY_DATA || STATE.agy;
  const agyLiveOk = Boolean(agy && agy.available);
  const refreshBtn = document.getElementById("btn-agy-refresh");
  if (refreshBtn) refreshBtn.style.display = agyLiveOk ? "inline-flex" : "none";

  if (installedPlats.length === 0) {
    grid.appendChild(el("div", { className: "sub", textContent: "No installed agent CLIs detected on PATH yet. Install an agent CLI or locate its binary below." }));
  }

  const singleStandardCard = installedPlats.filter(p => !(p.id === "agy" && agyLiveOk)).length === 1;

  installedPlats.forEach(p => {
    const showUnifiedAgy = p.id === "agy" && agyLiveOk;
    const isWide = showUnifiedAgy || singleStandardCard;
    let bodyContent;

    if (showUnifiedAgy) {
      // Single unified table merging agy-cli-manager quota data & Hell'sGate profiles without duplication.
      const seenNames = new Set();
      const rows = [];
      (agy.accounts || []).forEach(a => {
        seenNames.add(a.name);
        rows.push({ kind: "agy", name: a.name, label: a.alias || a.name, data: a });
      });
      (p.profiles || []).forEach(pr => {
        if (!seenNames.has(pr.name)) {
          seenNames.add(pr.name);
          rows.push({ kind: "local", name: pr.name, label: pr.label || pr.name, profile: pr });
        }
      });

      const tbody = el("tbody");
      if (rows.length === 0) {
        tbody.appendChild(el("tr", null, [el("td", { colSpan: 6, className: "sub", textContent: "No accounts configured yet" })]));
      } else {
        rows.forEach(item => {
          if (item.kind === "agy") {
            const a = item.data;
            const gem = (a.usage_families && a.usage_families.gemini) || {};
            const ident = a.identity || {};
            const isAct = a.name === agy.active;
            const stText = String(a.status || "standby");
            const stNeedsLogin = stText === "auth_missing" || stText === "auth_expired";
            const healthText = String(a.health_status || stText);
            const resetIso = a.cooldown_until || a.reset_at || (gem.short && gem.short.reset_at) || "";
            const cdText = (stText === "cooldown" || healthText === "cooldown" || healthText === "exhausted" || (gem.short && Number(gem.short.value) <= 10))
              ? formatResetCountdown(resetIso)
              : "";
            const errNote = a.last_error ? String(a.last_error) : "";
            const stateSub = cdText
              ? `resets ${cdText}`
              : (errNote ? (errNote.length > 36 ? errNote.slice(0, 33) + "..." : errNote) : "");
            tbody.appendChild(
              el("tr", null, [
                el("td", null, [
                  el("strong", { textContent: item.name }),
                  isAct ? el("span", { className: "pill ok", style: "margin-left:6px;", textContent: "Active" }) : null,
                ]),
                el("td", null, [
                  el("div", { textContent: ident.email || "-" }),
                  el("div", { className: "count-mono", textContent: a.plan_type || "Standard" }),
                ]),
                el("td", null, [makePctBar(gem.short && gem.short.value, 74)]),
                el("td", null, [makePctBar(gem.weekly && gem.weekly.value, 74)]),
                el("td", null, [
                  el("span", {
                    className: `pill ${stNeedsLogin || stText === "cooldown" || healthText === "refresh_failed" ? "warn" : (stText === "active" || stText === "healthy" ? "ok" : "")}`,
                    title: errNote || healthText,
                    textContent: stText,
                  }),
                  stateSub ? el("div", { className: "count-mono", style: "margin-top:3px;", title: errNote || resetIso, textContent: stateSub }) : null,
                ]),
                el("td", { className: "col-right" }, [
                  el("div", { className: "row-actions" }, [
                    stNeedsLogin
                      ? el("button", { type: "button", className: "btn sm accent", textContent: "Sign in", onClick: () => safeAction(() => launchAccountAuth(p.id, item.name)) })
                      : el("button", { type: "button", className: "btn sm primary", textContent: "Run parallel", onClick: () => safeAction(() => launchPlatformSession(p.id, a.name)) }),
                    !isAct
                      ? el("button", { type: "button", className: "btn sm", textContent: "Set default", onClick: () => safeAction(() => agyAction("switch", a.name)) })
                      : null,
                    !isAct
                      ? el("button", {
                          type: "button",
                          className: "btn sm danger",
                          textContent: "Delete",
                          onClick: () => safeAction(async () => {
                            if (!confirm(`Remove account '${a.name}' from AGY manager?`)) return;
                            await apiPost("/api/platforms/profile/delete", { platformId: p.id, name: a.name, source: "agy-cli-manager" });
                            showToast(`Removed '${a.name}'`);
                            await refreshState();
                          }),
                        })
                      : null,
                  ]),
                ]),
              ])
            );
          } else {
            const pr = item.profile;
            const isAuthed = Boolean(pr.authenticated);
            tbody.appendChild(
              el("tr", null, [
                el("td", null, [
                  el("strong", { textContent: item.label }),
                  pr.isDefault ? el("span", { className: "pill ok", style: "margin-left:6px;", textContent: "Default" }) : null,
                ]),
                el("td", null, [
                  el("div", { textContent: pr.accountEmail || "-" }),
                  el("div", { className: "count-mono", textContent: pr.authDetail || "isolated profile" }),
                ]),
                el("td", null, [el("span", { className: "count-mono", textContent: "-" })]),
                el("td", null, [el("span", { className: "count-mono", textContent: "-" })]),
                el("td", null, [el("span", { className: `pill ${isAuthed ? "ok" : "warn"}`, textContent: isAuthed ? "ready" : "needs sign-in" })]),
                el("td", { className: "col-right" }, [
                  el("div", { className: "row-actions" }, [
                    !isAuthed
                      ? el("button", { type: "button", className: "btn sm accent", textContent: "Sign in", onClick: () => safeAction(() => launchAccountAuth(p.id, pr.name)) })
                      : null,
                    el("button", { type: "button", className: "btn sm primary", textContent: "Run parallel", onClick: () => safeAction(() => launchPlatformSession(p.id, pr.name)) }),
                    !pr.isDefault
                      ? el("button", {
                          type: "button",
                          className: "btn sm",
                          textContent: "Set default",
                          onClick: () => safeAction(async () => {
                            await apiPost("/api/platforms/profile/default", { platformId: p.id, name: pr.name });
                            await refreshState();
                          }),
                        })
                      : null,
                    el("button", {
                      type: "button",
                      className: "btn sm danger",
                      textContent: "Delete",
                      onClick: () => safeAction(async () => {
                        await apiPost("/api/platforms/profile/delete", { platformId: p.id, name: pr.name, source: "hellgate" });
                        await refreshState();
                      }),
                    }),
                  ]),
                ]),
              ])
            );
          }
        });
      }
      bodyContent = el("div", { className: "table-wrap" }, [
        el("table", { className: "list-table" }, [
          el("thead", null, [
            el("tr", null, [
              el("th", { textContent: "Account" }),
              el("th", { textContent: "Email & plan" }),
              el("th", { textContent: "5h quota" }),
              el("th", { textContent: "Weekly quota" }),
              el("th", { textContent: "State" }),
              el("th", { className: "col-right", textContent: "Actions" }),
            ]),
          ]),
          tbody,
        ]),
      ]);
    } else {
      const profContainer = el("div", { style: "display:flex;flex-direction:column;gap:8px;" });
      if ((p.profiles || []).length === 0) {
        profContainer.appendChild(el("span", { className: "count-mono", textContent: "No isolated profiles configured yet" }));
      } else {
        (p.profiles || []).forEach(pr => {
          const isAuthed = Boolean(pr.authenticated);
          profContainer.appendChild(
            el("div", { className: "profile-row" }, [
              el("div", { style: "min-width:0;" }, [
                el("strong", { textContent: pr.label || pr.name }),
                pr.accountEmail ? el("span", { className: "count-mono", textContent: ` · ${pr.accountEmail}` }) : null,
                " ",
                el("span", { className: `pill ${isAuthed ? "ok" : "warn"}`, textContent: isAuthed ? "Ready" : "Needs sign-in" }),
                " ",
                pr.isDefault ? el("span", { className: "pill ok", textContent: "Default" }) : null,
              ]),
              el("div", { className: "row-actions" }, [
                !isAuthed
                  ? el("button", { type: "button", className: "btn sm accent", textContent: "Sign in", onClick: () => safeAction(() => launchAccountAuth(p.id, pr.name)) })
                  : null,
                el("button", { type: "button", className: "btn sm primary", textContent: "Run parallel", onClick: () => safeAction(() => launchPlatformSession(p.id, pr.name)) }),
                pr.source === "hellgate" && !pr.isDefault
                  ? el("button", {
                      type: "button",
                      className: "btn sm",
                      textContent: "Set default",
                      onClick: () => safeAction(async () => {
                        await apiPost("/api/platforms/profile/default", { platformId: p.id, name: pr.name });
                        await refreshState();
                      }),
                    })
                  : null,
                pr.source === "hellgate"
                  ? el("button", {
                      type: "button",
                      className: "btn sm danger",
                      textContent: "Delete",
                      onClick: () => safeAction(async () => {
                        await apiPost("/api/platforms/profile/delete", { platformId: p.id, name: pr.name, source: "hellgate" });
                        await refreshState();
                      }),
                    })
                  : null,
              ]),
            ])
          );
        });
      }
      bodyContent = profContainer;
    }

    const binInp = el("input", {
      type: "text",
      value: p.binaryPath || "",
      placeholder: `Custom binary path (default: ${p.binaryName})`,
      "aria-label": `Binary path for ${p.label}`,
    });

    const descText = ((p.config && p.config.description) || "").replace(/\.$/, "");
    const sharedHistObj = (agy && agy.sharedHistory) || {};
    const isHistShared = p.id === "agy" && showUnifiedAgy
      ? Boolean(sharedHistObj.enabled)
      : Boolean(STATE && STATE.settings && STATE.settings.shareAgentHistory);
    const headerActions = [
      el("button", {
        type: "button",
        className: `status-toggle ${p.connected ? "on" : ""}`,
        onClick: () => safeAction(async () => {
          await apiPost("/api/platforms/toggle", { platformId: p.id, connected: !p.connected });
          showToast(`${p.id} ${!p.connected ? "connected" : "disconnected"}`);
          await refreshState();
        }),
      }, [
        el("span", { className: `dot ${p.connected ? "" : "off"}` }),
        el("span", { textContent: p.connected ? "Connected" : "Disconnected" }),
      ]),
      p.connected
        ? el("button", { type: "button", className: "btn sm", textContent: "Launch", onClick: () => safeAction(() => launchPlatformSession(p.id, "")) })
        : null,
      showUnifiedAgy
        ? el("button", {
            type: "button",
            className: `btn sm ${isHistShared ? "ok" : ""}`,
            title: isHistShared
              ? "Conversations are linked cleanly to your main CLI history — click to detach back to separate profiles"
              : "Link your main CLI conversation history across all accounts (skills are already shared)",
            textContent: isHistShared ? "History: Shared" : "Share main history",
            onClick: () => safeAction(() => toggleSharedHistory(!isHistShared)),
          })
        : null,
      showUnifiedAgy
        ? el("button", { type: "button", className: "btn sm accent", textContent: "Relay chat", onClick: () => safeAction(() => agyAction("relay")) })
        : null,
      showUnifiedAgy
        ? el("button", { type: "button", className: "btn sm", textContent: "TUI dashboard", onClick: () => safeAction(() => agyAction("dashboard")) })
        : null,
      p.isCustom
        ? el("button", {
            type: "button",
            className: "btn sm danger",
            textContent: "Delete",
            onClick: () => safeAction(async () => {
              await apiPost("/api/platforms/custom/delete", { platformId: p.id });
              await refreshState();
            }),
          })
        : null,
    ];

    grid.appendChild(
      el("div", { className: `platform-card ${isWide ? "wide " : ""}${p.connected ? "" : "disconnected"}` }, [
        el("div", { className: "card-head", style: "margin-bottom:0;" }, [
          el("div", null, [
            el("h3", { textContent: p.label }),
            el("div", { className: "count-mono", textContent: p.resolvedPath }),
          ]),
          el("div", { className: "row-actions" }, headerActions),
        ]),
        el("div", { className: "sub", style: "margin-top:0;", textContent: descText }),
        showUnifiedAgy ? buildAgyFailoverBar(agy) : null,
        bodyContent,
        el("div", { className: "plat-add-bar" }, [
          el("span", {
            className: "count-mono",
            textContent: isHistShared
              ? "Shared skills, MCP & main conversation history synced"
              : "Shared skills & MCP synced (click Share main history above to link main chats)",
          }),
          el("div", { className: "row-actions" }, [
            el("button", {
              type: "button",
              className: "btn sm accent",
              textContent: "+ Add & sign in account",
              onClick: () => openAddAccountModal(p, "auth"),
            }),
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Import active login",
              onClick: () => openAddAccountModal(p, "import"),
            }),
          ]),
        ]),
        el("details", { className: "plat-bin-details" }, [
          el("summary", { textContent: "Binary path & override" }),
          el("div", { className: "plat-bin-row" }, [
            binInp,
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Set binary",
              onClick: () => safeAction(async () => {
                await apiPost("/api/platforms/config", { platformId: p.id, binaryPath: binInp.value.trim() });
                showToast(`Updated binary path for ${p.id}`);
                await refreshState();
              }),
            }),
          ]),
        ]),
      ])
    );
  });

  if (missingWrap) {
    missingWrap.style.display = missingPlats.length > 0 ? "block" : "none";
    missingPlats.forEach(p => {
      const pathInp = el("input", {
        type: "text",
        value: p.binaryPath || "",
        placeholder: `Path to '${p.binaryName}' executable`,
        "aria-label": `Executable path for ${p.label}`,
      });
      missingList.appendChild(
        el("div", { className: "missing-plat-row" }, [
          el("div", { className: "missing-plat-info" }, [
            el("div", { style: "display:flex;align-items:center;gap:8px;flex-wrap:wrap;" }, [
              el("strong", { textContent: p.label }),
              el("span", { className: "pill muted", textContent: "Not installed" }),
            ]),
            el("div", { className: "count-mono", textContent: `Binary '${p.binaryName}' not found on PATH` }),
          ]),
          el("div", { className: "missing-plat-actions" }, [
            pathInp,
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Check path",
              onClick: () => safeAction(async () => {
                await apiPost("/api/platforms/config", { platformId: p.id, binaryPath: pathInp.value.trim() });
                showToast(`Verified binary path for ${p.label}`);
                await refreshState();
              }),
            }),
            p.isCustom
              ? el("button", {
                  type: "button",
                  className: "btn sm danger",
                  textContent: "Remove",
                  onClick: () => safeAction(async () => {
                    await apiPost("/api/platforms/custom/delete", { platformId: p.id });
                    await refreshState();
                  }),
                })
              : null,
          ]),
        ])
      );
    });
  }

  // External API keys table (masked previews ONLY)
  const kBody = document.querySelector("#keys-table tbody");
  clearNode(kBody);
  const keys = STATE.keys || [];
  if (keys.length === 0) {
    kBody.appendChild(el("tr", null, [el("td", { colSpan: 5, className: "sub", textContent: "No external API keys added yet" })]));
  } else {
    keys.forEach(k => {
      kBody.appendChild(
        el("tr", null, [
          el("td", null, [el("strong", { textContent: k.label })]),
          el("td", null, [el("div", { textContent: k.providerLabel }), el("div", { className: "count-mono", textContent: k.defaultModel })]),
          el("td", { className: "count-mono", textContent: k.maskedPreview }),
          el("td", null, [el("span", { className: `pill ${k.enabled ? "ok" : "warn"}`, textContent: k.enabled ? "Active" : "Disabled" })]),
          el("td", { className: "col-right" }, [
            el("div", { className: "row-actions" }, [
              el("button", {
                type: "button",
                className: "btn sm",
                textContent: "Test",
                onClick: () => safeAction(async () => {
                  showToast("Testing API key");
                  const res = await apiPost("/api/keys/test", { keyId: k.id });
                  showToast("Key OK: " + (res.reply || "verified"));
                }),
              }),
              el("button", {
                type: "button",
                className: "btn sm",
                textContent: k.enabled ? "Disable" : "Enable",
                onClick: () => safeAction(async () => {
                  await apiPost("/api/keys/toggle", { keyId: k.id, enabled: !k.enabled });
                  await refreshState();
                }),
              }),
              el("button", {
                type: "button",
                className: "btn sm danger",
                textContent: "Delete",
                onClick: () => safeAction(async () => {
                  await apiPost("/api/keys/delete", { keyId: k.id });
                  showToast("Key deleted");
                  await refreshState();
                }),
              }),
            ]),
          ]),
        ])
      );
    });
  }

  // Task Routing Matrix
  const rHost = document.getElementById("routing-list");
  clearNode(rHost);
  const connAgents = installedPlats.filter(p => p.connected);
  const enKeys = keys.filter(k => k.enabled);
  (STATE.routes || []).forEach(r => {
    const opts = [
      ...connAgents.map(p => ({ val: `agent:${p.id}`, text: `Agent: ${p.label}` })),
      ...enKeys.map(k => ({ val: `key:${k.id}`, text: `Key: ${k.label} (${k.provider})` })),
    ];
    if (r.taskKey === "raw_ingest") opts.push({ val: "local:obsidian-ingest", text: "Local tool (obsidian-ingest)" });
    if (r.taskKey === "yt_fallback") opts.push({ val: "local:local-transcribe", text: "Local tool (local-transcribe)" });

    const curVal = `${r.targetType}:${r.targetId}`;
    if (!opts.some(o => o.val === curVal)) {
      opts.unshift({ val: curVal, text: `[inactive] ${curVal}` });
    }

    const sel = el("select", { style: "flex:1;min-width:190px;", "aria-label": `Target for ${r.label}` },
      opts.map(o => el("option", { value: o.val, selected: o.val === curVal, textContent: o.text }))
    );
    const acctInp = el("input", {
      type: "text",
      value: r.accountName,
      placeholder: r.targetId === "agy" ? "Account or 'auto'" : "Account profile",
      style: "width:140px;",
      "aria-label": `Account profile for ${r.label}`,
    });
    const modelInp = el("input", { type: "text", value: r.model, placeholder: "Model override", style: "width:150px;", "aria-label": `Model override for ${r.label}` });

    rHost.appendChild(
      el("div", { className: "task-card", style: "flex-direction:column;align-items:stretch;gap:8px;" }, [
        el("div", { style: "display:flex;justify-content:space-between;align-items:center;" }, [
          el("div", null, [el("strong", { textContent: r.label }), el("div", { className: "topic-details", textContent: (r.description || "").replace(/\.$/, "") })]),
          el("span", { className: "pill", textContent: r.taskKey }),
        ]),
        el("div", { className: "row-actions" }, [
          sel,
          acctInp,
          modelInp,
          el("button", {
            type: "button",
            className: "btn sm primary",
            textContent: "Save",
            onClick: () => safeAction(async () => {
              const raw = sel.value;
              const idx = raw.indexOf(":");
              await apiPost("/api/routing", {
                taskKey: r.taskKey,
                targetType: raw.slice(0, idx),
                targetId: raw.slice(idx + 1),
                accountName: acctInp.value.trim(),
                model: modelInp.value.trim(),
              });
              showToast(`Saved route for ${r.taskKey}`);
              await refreshState();
            }),
          }),
        ]),
      ])
    );
  });
}

function shouldAskLaunchDir() {
  return !STATE || !STATE.settings || STATE.settings.askLaunchDirOnEveryLaunch !== false;
}

async function launchPlatformSession(platformId, accountName, bypassPrompt = false) {
  if (!bypassPrompt && shouldAskLaunchDir()) {
    const lbl = `${platformId}${accountName ? " (" + accountName + ")" : ""}`;
    await openCwdModal({ kind: "platform", platformId, accountName: accountName || "", label: lbl });
    return;
  }
  const cwd = getActiveLaunchCwd();
  const res = await apiPost("/api/platforms/launch", { platformId, accountName, cwd });
  if (res.settings && STATE) {
    STATE.settings = res.settings;
    if (res.settings.launchCwd) LAUNCH_CWD = res.settings.launchCwd;
  }
  showToast(`Launched ${platformId}${accountName ? " (" + accountName + ")" : ""} in ${res.cwd || cwd} via ${res.terminal}`);
  setTimeout(() => safeAction(refreshState), 900);
}

async function loadAgy(refresh = false) {
  if (refresh) showToast("Refreshing AGY quotas");
  AGY_DATA = await apiGet("/api/agy" + (refresh ? "?refresh=1" : ""));
  renderAgentsAndKeys();
  if (refresh) showToast("AGY quotas updated");
}

async function agyAction(action, account = "", bypassPrompt = false) {
  const termActions = new Set(["run", "relay", "dashboard"]);
  if (!bypassPrompt && termActions.has(action) && shouldAskLaunchDir()) {
    const lbl = `agy ${action}${account ? " (" + account + ")" : ""}`;
    await openCwdModal({ kind: "agy", agyAction: action, accountName: account || "", label: lbl });
    return;
  }
  const cwd = getActiveLaunchCwd();
  const res = await apiPost("/api/agy", { action, account, cwd });
  if (res.settings && STATE) {
    STATE.settings = res.settings;
    if (res.settings.launchCwd) LAUNCH_CWD = res.settings.launchCwd;
  }
  if (res.agy) {
    AGY_DATA = res.agy;
    renderAgentsAndKeys();
  }
  showToast(`AGY ${action} executed${res.cwd ? " in " + res.cwd : ""}`);
  setTimeout(() => safeAction(refreshState), 900);
}

async function toggleSharedHistory(enable) {
  const res = await apiPost("/api/platforms/share-history", { enabled: Boolean(enable) });
  if (res.agy) AGY_DATA = res.agy;
  showToast(res.enabled ? "Main conversation history is now shared across accounts" : "Account conversation histories detached safely");
  await refreshState();
}

// ── FOCUS TIMER & ROUTINE ──────────────────────────────────────────────────

function renderFocusUI(f) {
  const running = !!f.running;
  const phase = f.isBreak ? "Break" : (running ? "Focusing" : "Ready");
  const t = f.timeText || "50:00";
  const frac = Math.max(0, Math.min(1, Number(f.fraction || 0)));
  const circ = 351.86;
  const arc = document.getElementById("ov-focus-arc");
  if (arc) {
    arc.style.strokeDashoffset = String(circ * (1 - frac));
    arc.style.stroke = f.isBreak ? "var(--ok)" : "var(--accent)";
  }

  const fDot = document.getElementById("focus-dot");
  fDot.classList.toggle("off", !running);
  fDot.classList.toggle("focus-live", running);

  document.getElementById("focus-aside").textContent = `Focus ${t} (${phase.toLowerCase()})`;
  document.getElementById("aside-focus-btn").textContent = running ? "Pause timer" : "Start timer";
  document.getElementById("ov-focus-phase").textContent = phase;
  document.getElementById("ov-focus-phase").className = "pill" + (running ? (f.isBreak ? " ok" : "") : "");
  document.getElementById("ov-focus-time").textContent = t;
  document.getElementById("ov-guard-lbl").textContent = f.guardEnabled ? "Focus guard active" : "Focus guard paused";

  const togBtn = document.getElementById("ov-focus-toggle");
  clearNode(togBtn);
  togBtn.appendChild(svgIcon(running ? "i-pause" : "i-play"));
  togBtn.appendChild(el("span", { textContent: running ? "Pause focus" : "Start focus" }));
}

async function focusAct(action) {
  const res = await apiPost("/api/focus", { action });
  if (res.focus) renderFocusUI(res.focus);
}

async function loadSchedule(day) {
  if (day) SELECTED_DAY = day;
  const q = SELECTED_DAY ? ("?day=" + encodeURIComponent(SELECTED_DAY)) : "";
  SCHED_DATA = await apiGet("/api/schedule" + q);
  if (!SELECTED_DAY) SELECTED_DAY = SCHED_DATA.selectedDay;
  renderSchedule();
  renderPageGuide();
}

function renderSchedule() {
  if (!SCHED_DATA) return;
  const d = SCHED_DATA;
  document.getElementById("nav-routine").textContent = `${d.completedCountToday}/${d.totalCountToday}`;

  const ovDir = document.getElementById("ov-directive");
  clearNode(ovDir);
  if (d.currentDirective) {
    ovDir.appendChild(el("strong", { textContent: "Active: " }));
    ovDir.appendChild(document.createTextNode(d.currentDirective.title + " "));
    ovDir.appendChild(el("span", { className: "count-mono", textContent: `${d.currentDirective.minutesRemaining}m left` }));
  } else if (d.nextDirective) {
    ovDir.appendChild(el("strong", { textContent: "Next: " }));
    ovDir.appendChild(document.createTextNode(d.nextDirective.title + " "));
    ovDir.appendChild(el("span", { className: "count-mono", textContent: `in ${d.nextDirective.startsInMinutes}m` }));
  } else {
    ovDir.textContent = `${d.completedCountToday}/${d.totalCountToday} blocks completed today · ${fmtMins(d.totalLoggedToday)} logged`;
  }

  const ovTodos = document.getElementById("ov-todos-quick");
  clearNode(ovTodos);
  (d.todos || []).filter(t => !t.completed).slice(0, 4).forEach(t => {
    ovTodos.appendChild(
      el("div", { className: "profile-row", style: "margin-bottom:6px;" }, [
        el("div", { style: "display:flex;align-items:center;gap:8px;min-width:0;" }, [
          el("span", { textContent: t.title }),
          t.pinned ? el("span", { className: "pill", textContent: "Pinned" }) : null,
        ]),
        el("button", {
          type: "button",
          className: "btn sm",
          textContent: "Done",
          onClick: () => safeAction(async () => { await apiPost("/api/todos", { action: "toggle", id: t.id }); await loadSchedule(); }),
        }),
      ])
    );
  });

  const dayBox = document.getElementById("rt-days");
  clearNode(dayBox);
  ["mon", "tue", "wed", "thu", "fri", "sat", "sun"].forEach(k => {
    const label = k.charAt(0).toUpperCase() + k.slice(1);
    dayBox.appendChild(
      el("button", {
        type: "button",
        className: `day-pill ${k === d.selectedDay ? "active" : ""}`,
        textContent: label,
        onClick: () => safeAction(() => loadSchedule(k)),
      })
    );
  });

  const sw = d.stopwatch || {};
  const swBar = document.getElementById("rt-sw-bar");
  clearNode(swBar);
  if (sw.running) {
    swBar.appendChild(document.createTextNode("Stopwatch running · "));
    swBar.appendChild(el("button", {
      type: "button",
      className: "btn sm accent",
      textContent: "Stop & log",
      onClick: () => safeAction(async () => { await apiPost("/api/schedule/stopwatch", { action: "stop", taskId: sw.taskId || "" }); await loadSchedule(); }),
    }));
  } else {
    swBar.appendChild(document.createTextNode(`Today: ${fmtMins(d.totalLoggedToday)} logged · `));
    swBar.appendChild(el("button", {
      type: "button",
      className: "btn sm",
      textContent: "Start stopwatch",
      onClick: () => safeAction(async () => {
        const tid = d.scheduledTasks[0] ? d.scheduledTasks[0].id : "";
        await apiPost("/api/schedule/stopwatch", { action: "start", taskId: tid });
        await loadSchedule();
      }),
    }));
  }

  const tasksHost = document.getElementById("rt-tasks-list");
  clearNode(tasksHost);
  const activeTaskId = d.currentDirective ? d.currentDirective.id : "";
  const addTaskRow = (t, isParked) => {
    const cb = el("input", { type: "checkbox", checked: !!t.completed });
    cb.addEventListener("change", () => safeAction(async () => {
      await apiPost("/api/schedule/task", { action: "toggleDone", day: d.selectedDay, date: d.selectedDate, taskId: t.id });
      await loadSchedule();
    }));
    const isNow = activeTaskId && t.id === activeTaskId;
    tasksHost.appendChild(
      el("div", { className: `task-card ${t.completed ? "done" : ""} ${isNow ? "active-now" : ""}` }, [
        el("label", { style: "display:flex;align-items:center;gap:8px;color:var(--text);" }, [
          cb,
          el("span", { className: "count-mono", textContent: t.time }),
          el("strong", { textContent: t.title }),
          el("span", { className: `cat-pill cat-${t.category}`, textContent: t.category }),
        ]),
        el("div", { className: "row-actions" }, [
          el("span", { className: "count-mono", textContent: fmtMins(t.timeSpentMinutes) }),
          el("button", { type: "button", className: "btn sm", textContent: "+15m", onClick: () => safeAction(async () => { await apiPost("/api/schedule/task", { action: "logTime", day: d.selectedDay, date: d.selectedDate, taskId: t.id, deltaMinutes: 15 }); await loadSchedule(); }) }),
          el("button", { type: "button", className: "btn sm", textContent: isParked ? "Restore" : "Park", onClick: () => safeAction(async () => { await apiPost("/api/schedule/task", { action: isParked ? "restore" : "park", scope: "today", day: d.selectedDay, taskId: t.id }); await loadSchedule(); }) }),
          el("button", { type: "button", className: "btn sm danger", textContent: "Delete", onClick: () => safeAction(async () => { await apiPost("/api/schedule/task", { action: "delete", scope: "all", day: d.selectedDay, taskId: t.id }); await loadSchedule(); }) }),
        ]),
      ])
    );
  };
  (d.scheduledTasks || []).forEach(t => addTaskRow(t, false));
  if ((d.parkedTasks || []).length > 0) {
    tasksHost.appendChild(el("div", { className: "sub", style: "margin:8px 0;", textContent: "Parked" }));
    d.parkedTasks.forEach(t => addTaskRow(t, true));
  }
  if ((d.scheduledTasks || []).length === 0 && (d.parkedTasks || []).length === 0) {
    tasksHost.appendChild(el("div", { className: "sub", textContent: `No blocks scheduled for ${d.selectedDay.charAt(0).toUpperCase() + d.selectedDay.slice(1)}` }));
  }

  const todosHost = document.getElementById("todos-list");
  clearNode(todosHost);
  if ((d.todos || []).length === 0) {
    todosHost.appendChild(el("div", { className: "sub", textContent: "No to-dos yet" }));
  } else {
    d.todos.forEach(t => {
      const cb = el("input", { type: "checkbox", checked: !!t.completed });
      cb.addEventListener("change", () => safeAction(async () => { await apiPost("/api/todos", { action: "toggle", id: t.id }); await loadSchedule(); }));
      todosHost.appendChild(
        el("div", { className: `task-card ${t.completed ? "done" : ""}` }, [
          el("label", { style: "display:flex;align-items:center;gap:8px;color:var(--text);" }, [
            cb,
            el("span", { textContent: t.title }),
            t.pinned ? el("span", { className: "pill", textContent: "Pinned" }) : null,
          ]),
          el("div", { className: "row-actions" }, [
            el("button", { type: "button", className: "btn sm", textContent: "Open in tutor", onClick: () => safeAction(async () => { await apiPost("/api/todos", { action: "toTutor", title: t.title }); showToast("Launched tutor terminal"); }) }),
            el("button", { type: "button", className: "btn sm danger", textContent: "Delete", onClick: () => safeAction(async () => { await apiPost("/api/todos", { action: "delete", id: t.id }); await loadSchedule(); }) }),
          ]),
        ])
      );
    });
  }

  const habHost = document.getElementById("habits-list");
  clearNode(habHost);
  if ((d.habits || []).length === 0) {
    habHost.appendChild(el("div", { className: "sub", textContent: "No habits configured yet" }));
  } else {
    d.habits.forEach(h => {
      const dots = el("div", { className: "habit-dots" }, [
        ...(h.stats.historyTrail7d || []).map(pt =>
          el("button", {
            type: "button",
            className: `h-dot ${pt.completed ? "on" : ""}`,
            textContent: pt.dayLabel,
            onClick: () => safeAction(async () => { await apiPost("/api/habits", { action: "toggleDate", id: h.id, date: pt.dateStr }); await loadSchedule(); }),
          })
        ),
        el("button", {
          type: "button",
          className: "btn sm danger",
          textContent: "Delete",
          onClick: () => safeAction(async () => { await apiPost("/api/habits", { action: "delete", id: h.id }); await loadSchedule(); }),
        }),
      ]);
      habHost.appendChild(
        el("div", { className: "task-card" }, [
          el("div", null, [el("strong", { textContent: h.title }), " ", el("span", { className: "count-mono", textContent: `${h.stats.currentStreak}d streak` })]),
          dots,
        ])
      );
    });
  }

  // Hierarchy History
  const histBox = document.getElementById("rt-history-box");
  clearNode(histBox);
  if ((d.hierarchy || []).length === 0) {
    histBox.textContent = "Log time on scheduled blocks to build history";
  } else {
    d.hierarchy.forEach(mo => {
      const moDet = el("details", { open: true, style: "margin-bottom:8px;" }, [
        el("summary", { style: "cursor:pointer;font-weight:600;", textContent: `${mo.monthName} · ${fmtMins(mo.totalTimeMinutes)} · ${mo.completedCount}/${mo.totalTasksCount}` }),
      ]);
      (mo.weeks || []).forEach(wk => {
        const wkDet = el("details", { style: "margin-left:14px;margin-top:4px;" }, [
          el("summary", { style: "cursor:pointer;", textContent: `${wk.label} · ${fmtMins(wk.totalTimeMinutes)}` }),
        ]);
        (wk.days || []).forEach(dy => {
          wkDet.appendChild(
            el("div", { className: "count-mono", style: "margin-left:14px;margin-top:3px;", textContent: `${dy.date} (${dy.dayName}): ${dy.completedCount}/${dy.totalTasksCount} · ${fmtMins(dy.totalTimeMinutes)}` })
          );
        });
        moDet.appendChild(wkDet);
      });
      histBox.appendChild(moDet);
    });
  }

  // Time Audit Table
  const aBody = document.querySelector("#audit-table tbody");
  clearNode(aBody);
  const auditRows = d.audit || [];
  if (auditRows.length === 0) {
    aBody.appendChild(el("tr", null, [el("td", { colSpan: 4, className: "sub", textContent: "No logged task hours yet" })]));
  } else {
    auditRows.forEach(a => {
      aBody.appendChild(
        el("tr", null, [
          el("td", null, [el("strong", { textContent: a.title })]),
          el("td", null, [el("span", { className: `cat-pill cat-${a.category}`, textContent: a.category })]),
          el("td", { className: "count-mono", textContent: `${a.completedSessionsCount}/${a.totalSessionsCount}` }),
          el("td", { className: "count-mono col-right", textContent: fmtMins(a.totalTimeMinutes) }),
        ])
      );
    });
  }
}

// ── ACCOUNT ADD & AUTH MODAL ───────────────────────────────────────────────

function openAddAccountModal(plat, defaultMode = "auth") {
  ACCT_MODAL_PLAT = (plat && plat.id) || "agy";
  const mod = document.getElementById("acct-modal");
  if (!mod) return;
  document.getElementById("acct-modal-title").textContent = `Add account · ${(plat && plat.label) || ACCT_MODAL_PLAT}`;
  document.getElementById("acct-modal-sub").textContent =
    ACCT_MODAL_PLAT === "agy"
      ? "Sign in with a separate Google account in isolated storage and sync quotas with agy-cli-manager"
      : `Create an isolated profile directory on ${ACCT_MODAL_PLAT} with shared host skills & MCP tools`;
  document.getElementById("acct-modal-name").value = "";
  document.getElementById("acct-modal-email").value = "";
  document.getElementById("acct-modal-nobrowser").checked = false;
  document.getElementById("acct-modal-status").textContent = "Skills & MCP tools stay shared";
  document.getElementById("btn-acct-refresh").style.display = "none";
  const radio = mod.querySelector(`input[name="acct-mode"][value="${defaultMode}"]`) || mod.querySelector('input[name="acct-mode"][value="auth"]');
  if (radio) radio.checked = true;
  syncAccountModalModeUI();
  mod.style.display = "flex";
  setTimeout(() => document.getElementById("acct-modal-name")?.focus(), 40);
}

function closeAddAccountModal() {
  const mod = document.getElementById("acct-modal");
  if (mod) mod.style.display = "none";
}

function syncAccountModalModeUI() {
  const mod = document.getElementById("acct-modal");
  if (!mod) return;
  const sel = mod.querySelector('input[name="acct-mode"]:checked');
  const mode = (sel && sel.value) || "auth";
  const nbRow = document.getElementById("acct-nobrowser-row");
  if (nbRow) nbRow.style.display = mode === "auth" ? "flex" : "none";
  const subBtn = document.getElementById("btn-acct-submit");
  if (subBtn) {
    subBtn.textContent = mode === "auth" ? "Add & launch sign-in" : (mode === "import" ? "Import active login" : "Create profile");
  }
}

async function launchAccountAuth(platformId, name) {
  const cwd = getActiveLaunchCwd();
  const res = await apiPost("/api/platforms/profile/auth", { platformId, name, cwd });
  showToast(`Opened sign-in terminal for '${name}' via ${res.terminal}. Complete login there, then click Refresh.`);
}

// ── TRUSTED PLUGIN WIDGETS ─────────────────────────────────────────────────

function renderPluginWidgets() {
  const wrap = document.getElementById("ov-plugin-widgets-wrap");
  const grid = document.getElementById("ov-plugin-widgets");
  if (!wrap || !grid) return;
  clearNode(grid);
  const widgets = (STATE && STATE.pluginWidgets) || [];
  wrap.style.display = widgets.length > 0 ? "block" : "none";
  widgets.forEach(w => {
    const statRow = (w.stats && w.stats.length > 0)
      ? el("div", { className: "chips" }, w.stats.map(st => el("span", { className: "pill", textContent: `${st.label}: ${st.value}` })))
      : null;
    const itemList = el("div", { style: "display:flex;flex-direction:column;gap:8px;" });
    (w.items || []).forEach(it => {
      itemList.appendChild(
        el("div", { className: "profile-row", style: "flex-direction:column;align-items:stretch;gap:6px;" }, [
          el("strong", { textContent: it.title }),
          it.detail ? el("div", { className: "sub", textContent: it.detail }) : null,
          it.command ? el("div", { className: "row-actions", style: "justify-content:space-between;" }, [
            el("code", { className: "count-mono", textContent: it.command }),
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Copy",
              onClick: () => safeAction(() => copyCmdText(it.command, "plugin command")),
            }),
          ]) : null,
        ])
      );
    });
    grid.appendChild(
      el("div", { className: "plugin-widget-card" }, [
        el("div", { className: "card-head", style: "margin-bottom:0;" }, [
          el("div", null, [
            el("h3", { textContent: w.title }),
            w.subtitle ? el("div", { className: "card-desc", style: "margin-bottom:0;", textContent: w.subtitle }) : null,
          ]),
          el("span", { className: "pill ok", textContent: w.badge || w.pluginName }),
        ]),
        statRow,
        itemList,
      ])
    );
  });
}

// ── CROSS-PLATFORM COMMAND DICTIONARY ──────────────────────────────────────

async function copyCmdText(text, label = "command") {
  if (!text) return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    await navigator.clipboard.writeText(text);
  } else {
    const ta = el("textarea", { value: text, style: "position:fixed;opacity:0;" });
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
  }
  showToast(`Copied ${label}`);
}

const CMD_OS_LABELS = {
  linux: "Linux",
  macos: "macOS",
  windowsPs: "Win PowerShell",
  windowsCmd: "Win CMD",
};

const PKG_INSTALL_META = [
  { key: "arch", label: "Arch / pacman", os: "linux" },
  { key: "aur", label: "AUR", os: "linux" },
  { key: "debian", label: "Debian / Ubuntu", os: "linux" },
  { key: "fedora", label: "Fedora / dnf", os: "linux" },
  { key: "flatpak", label: "Flatpak", os: "linux" },
  { key: "macos", label: "macOS / Homebrew", os: "macos" },
  { key: "windows", label: "Windows / winget", os: "windows" },
];

const PKG_CANONICAL_STAGES = ["Install", "Setup", "Daily", "Debug", "Clean", "Uninstall"];

function hasRealCmd(val) {
  const s = String(val || "").trim();
  return Boolean(s) && !s.startsWith("#") && !/^rem(?:\s|$)/i.test(s);
}

function osKeyToPkgFamily(osKey) {
  if (osKey === "all") return "all";
  if (osKey === "macos") return "macos";
  if (osKey === "windowsPs" || osKey === "windowsCmd") return "windows";
  return "linux";
}

function escapeRegExp(str) {
  return String(str || "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function getPkgInstallRows(pkg, activeOs, hostOs, includeAll = false) {
  const ic = (pkg && pkg.installCommands) || {};
  const hostInstall = String((pkg && pkg.hostInstallCmd) || "").trim();
  const hostFamily = osKeyToPkgFamily(hostOs);
  const activeFamily = osKeyToPkgFamily(activeOs);
  const allRows = PKG_INSTALL_META
    .map(meta => ({
      key: meta.key,
      label: meta.label,
      os: meta.os,
      cmd: String(ic[meta.key] || "").trim(),
      isHost: Boolean(hostInstall && String(ic[meta.key] || "").trim() === hostInstall),
    }))
    .filter(r => Boolean(r.cmd));

  const hasOtherOses = allRows.some(r => r.os !== activeFamily);
  let rows = (includeAll || activeFamily === "all")
    ? allRows.slice()
    : allRows.filter(r => r.os === activeFamily);

  if (rows.length > 1) {
    rows.sort((a, b) => Number(b.isHost) - Number(a.isHost));
  }
  if ((activeFamily === hostFamily || activeFamily === "all") && hostInstall && !rows.some(r => r.cmd === hostInstall)) {
    rows.unshift({ key: "host", label: `${CMD_OS_LABELS[hostOs] || "Host"} install`, os: hostFamily, cmd: hostInstall, isHost: true });
  }
  return { rows, hasOtherOses, allCount: allRows.length };
}

function getPkgQuickStep(pkg) {
  const stages = (pkg && pkg.stages) || [];
  const order = ["Daily", "Setup", "Debug", "Install"];
  for (const stName of order) {
    const st = stages.find(s => s.stage === stName && s.items && s.items.length);
    if (st) {
      return { stage: st.stage, ...st.items[0] };
    }
  }
  const fallback = stages.find(s => s.items && s.items.length);
  return fallback ? { stage: fallback.stage, ...fallback.items[0] } : null;
}

function getPkgRelatedCommands(pkg, osEligibleCmds) {
  if (!pkg || !Array.isArray(osEligibleCmds)) return [];
  const bins = (pkg.binaries || []).map(b => b.trim()).filter(b => b.length >= 2);
  const binMatchers = bins.map(b => ({
    bin: b.toLowerCase(),
    re: new RegExp(`\\b${escapeRegExp(b)}\\b`, "i"),
  }));
  const scored = [];
  osEligibleCmds.forEach((c, idx) => {
    let score = 0;
    if (c.pkgRef === pkg.id) score += 20;
    const tags = (c.tags || []).map(t => String(t).toLowerCase());
    const text = [c.title, c.linux, c.macos, c.windowsPs, c.windowsCmd].join(" ");
    binMatchers.forEach(({ bin, re }) => {
      if (tags.includes(bin)) score += 6;
      if (re.test(text)) score += 4;
    });
    if (score > 0) scored.push({ cmd: c, score, idx });
  });
  scored.sort((a, b) => (b.score - a.score) || (a.idx - b.idx));
  return scored.slice(0, 8).map(x => x.cmd);
}

function scoreSearchTokens(tokens, primaryFields, secondaryFields, tagFields = []) {
  if (!tokens.length) return 0;
  let score = 0;
  const pLower = primaryFields.map(f => String(f || "").toLowerCase()).filter(Boolean);
  const tLower = tagFields.map(f => String(f || "").toLowerCase()).filter(Boolean);
  const sLower = secondaryFields.map(f => String(f || "").toLowerCase()).filter(Boolean);
  tokens.forEach(tok => {
    if (pLower.some(f => f === tok || f === `pkg-${tok}` || f === `sys-${tok}`)) score += 30;
    else if (pLower.some(f => f.startsWith(`${tok}:`) || f.startsWith(`${tok} `))) score += 22;
    else if (pLower.some(f => f.startsWith(tok))) score += 16;
    else if (tLower.some(f => f === tok)) score += 12;
    else if (pLower.some(f => f.includes(tok))) score += 8;
    else if (tLower.some(f => f.includes(tok))) score += 4;
    else if (sLower.some(f => f.includes(tok))) score += 1;
  });
  return score;
}

function closePkgModal() {
  const m = document.getElementById("pkg-modal");
  if (m) m.style.display = "none";
  if (ACTIVE_PKG_ID) closePkgDetailPage(true);
}

function openPkgDetailPage(pkgId) {
  const pack = (STATE && STATE.commands) || {};
  const pkgs = pack.packages || [];
  const pkg = pkgs.find(p => p.id === pkgId);
  if (!pkg) return;
  const modal = document.getElementById("pkg-modal");
  if (modal) modal.style.display = "none";

  ACTIVE_PKG_ID = pkg.id;
  PKG_STAGE_FILTER = "all";
  PKG_SHOW_ALL_OS = false;
  CMD_VIEW = "packages";
  renderCommandsTab();

  const detailEl = document.getElementById("pkg-detail-page");
  if (detailEl) {
    detailEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
    document.getElementById("btn-pkg-back")?.focus();
  }
}

function closePkgDetailPage(restoreFocus = true) {
  const prevId = ACTIVE_PKG_ID;
  ACTIVE_PKG_ID = null;
  PKG_STAGE_FILTER = "all";
  PKG_SHOW_ALL_OS = false;
  CMD_VIEW = "packages";
  renderCommandsTab();
  if (restoreFocus && prevId) {
    const card = Array.from(document.querySelectorAll("#pkg-cards-grid .pkg-card")).find(n => n.dataset.pkgId === prevId);
    card?.querySelector(".pkg-card-trigger")?.focus();
  }
}

function openPkgModalById(pkgId) {
  openPkgDetailPage(pkgId);
}

function renderPkgDetailPage(pkg, pack, activeOs, hostOs, osEligibleCmds) {
  const detailEl = document.getElementById("pkg-detail-page");
  if (!detailEl || !pkg) return;
  clearNode(detailEl);

  const installInfo = getPkgInstallRows(pkg, activeOs, hostOs, PKG_SHOW_ALL_OS);
  const availStages = PKG_CANONICAL_STAGES.filter(sName => (pkg.stages || []).some(st => st.stage === sName && st.items && st.items.length));
  if (PKG_STAGE_FILTER !== "all" && !availStages.includes(PKG_STAGE_FILTER)) {
    PKG_STAGE_FILTER = "all";
  }
  const visibleStages = PKG_STAGE_FILTER === "all"
    ? (pkg.stages || [])
    : (pkg.stages || []).filter(st => st.stage === PKG_STAGE_FILTER);
  const visibleStepCount = visibleStages.reduce((acc, st) => acc + ((st.items && st.items.length) || 0), 0);
  const relatedCmds = getPkgRelatedCommands(pkg, osEligibleCmds);

  const topbar = el("div", { className: "pkg-detail-topbar" }, [
    el("button", {
      type: "button",
      className: "btn sm",
      id: "btn-pkg-back",
      textContent: "<- Back to all packages",
      onClick: () => closePkgDetailPage(true),
    }),
    el("div", { className: "row-actions" }, [
      el("button", {
        type: "button",
        className: `btn sm ${pkg.favorite ? "accent" : ""}`,
        id: "btn-pkg-detail-fav",
        "aria-pressed": String(Boolean(pkg.favorite)),
        textContent: pkg.favorite ? "Starred" : "Star",
        onClick: () => safeAction(async () => {
          await apiPost("/api/commands/favorite", { id: pkg.id });
          await refreshState();
        }),
      }),
    ]),
  ]);

  const hero = el("div", { className: "pkg-detail-hero" }, [
    el("div", { className: "chips" }, [
      el("span", { className: "pill", textContent: pkg.category }),
      el("span", {
        className: `pill ${pkg.installed ? "ok" : ""}`,
        textContent: pkg.installed ? `Installed (${pkg.detectedBinary || pkg.binaries[0] || "bin"})` : "Not on host PATH",
      }),
      el("span", { className: "pill", textContent: `${pkg.commandCount || 0} commands` }),
      pkg.binaries && pkg.binaries.length
        ? el("span", { className: "pill", textContent: `Bin: ${pkg.binaries.join(", ")}` })
        : null,
    ]),
    el("h2", { id: "pkg-detail-title", className: "pkg-detail-title", textContent: pkg.name }),
    pkg.summary ? el("p", { id: "pkg-detail-sub", className: "card-desc pkg-detail-summary", textContent: pkg.summary }) : null,
  ]);

  const activeOsLabel = activeOs === "all" ? "All OSes" : (CMD_OS_LABELS[activeOs] || activeOs);
  const installSection = el("section", { className: "pkg-detail-section", ariaLabel: "Quick install" }, [
    el("div", { className: "pkg-section-head" }, [
      el("div", { className: "row-actions" }, [
        el("h3", { textContent: "Quick install" }),
        el("span", { className: "pill", textContent: activeOs === hostOs ? `${activeOsLabel} (detected)` : activeOsLabel }),
      ]),
      installInfo.hasOtherOses && activeOs !== "all"
        ? el("button", {
            type: "button",
            className: "btn sm",
            id: "btn-pkg-toggle-all-os",
            textContent: PKG_SHOW_ALL_OS ? "Active OS only" : "Show all OSes",
            onClick: () => {
              PKG_SHOW_ALL_OS = !PKG_SHOW_ALL_OS;
              renderPkgDetailPage(pkg, pack, activeOs, hostOs, osEligibleCmds);
            },
          })
        : null,
    ]),
    installInfo.rows.length
      ? el("div", { className: "cmd-os-stack pkg-install-stack" }, installInfo.rows.map(row =>
          el("div", { className: `cmd-os-row ${row.isHost ? "is-host" : ""}` }, [
            el("span", { className: "cmd-os-tag", textContent: row.isHost ? `${row.label} *` : row.label }),
            el("pre", { className: "cmd-code", textContent: row.cmd }),
            el("button", {
              type: "button",
              className: "btn sm",
              textContent: "Copy",
              ariaLabel: `Copy ${row.label} install command`,
              onClick: () => safeAction(() => copyCmdText(row.cmd, row.label)),
            }),
          ])
        ))
      : el("div", { className: "row-actions" }, [
          el("span", {
            className: "cmd-tip-note",
            textContent: `No native ${activeOsLabel} install method listed for ${pkg.name}.`,
          }),
          installInfo.allCount > 0
            ? el("button", {
                type: "button",
                className: "btn sm",
                textContent: "Show supported OSes",
                onClick: () => {
                  PKG_SHOW_ALL_OS = true;
                  renderPkgDetailPage(pkg, pack, activeOs, hostOs, osEligibleCmds);
                },
              })
            : null,
        ]),
  ]);

  const stageTabItems = ["all", ...availStages];
  const stageTabs = el("div", {
    className: "chips pkg-stage-tabs",
    id: "pkg-stage-tabs",
    role: "tablist",
    ariaLabel: "Lifecycle stages",
  }, stageTabItems.map(stKey =>
    el("button", {
      type: "button",
      role: "tab",
      "aria-selected": String(PKG_STAGE_FILTER === stKey),
      className: `chip ${PKG_STAGE_FILTER === stKey ? "active" : ""}`,
      "data-stage": stKey,
      textContent: stKey === "all" ? "All stages" : stKey,
      onClick: () => {
        PKG_STAGE_FILTER = stKey;
        renderPkgDetailPage(pkg, pack, activeOs, hostOs, osEligibleCmds);
        Array.from(document.querySelectorAll("#pkg-stage-tabs [role='tab']")).find(b => b.dataset.stage === stKey)?.focus();
      },
    })
  ));

  const mainCol = el("div", { className: "pkg-detail-main" }, [
    el("div", { className: "pkg-section-head" }, [
      el("h3", { textContent: "Lifecycle playbook" }),
      el("span", { className: "count-mono", textContent: `${visibleStepCount} steps` }),
    ]),
    stageTabs,
    el("div", { className: "pkg-stage-list" }, visibleStages.map(st =>
      el("section", { className: "pkg-stage-section" }, [
        el("div", { className: "pkg-stage-head-row" }, [
          el("h4", { className: "pkg-stage-heading", textContent: st.stage }),
          el("span", { className: "count-mono", textContent: `${(st.items || []).length} steps` }),
        ]),
        el("div", { className: "pkg-step-list" }, (st.items || []).map(item => {
          const riskCls = item.risk === "destructive" ? "warn" : (item.risk === "elevated" ? "" : "ok");
          return el("div", { className: "pkg-step-item" }, [
            el("div", { className: "pkg-step-meta" }, [
              el("span", { textContent: item.label }),
              el("span", { className: `pill ${riskCls}`, textContent: item.risk || "safe" }),
            ]),
            el("div", { className: "cmd-single-row" }, [
              el("pre", { className: "cmd-code", textContent: item.cmd }),
              el("button", {
                type: "button",
                className: "btn sm",
                textContent: "Copy",
                ariaLabel: `Copy ${item.label || pkg.name}`,
                onClick: () => safeAction(() => copyCmdText(item.cmd, item.label || pkg.name)),
              }),
            ]),
          ]);
        })),
      ])
    )),
  ]);

  const asideBlocks = [];
  if (pkg.configPaths && pkg.configPaths.length) {
    asideBlocks.push(
      el("section", { className: "pkg-aside-block" }, [
        el("h3", { textContent: "Config paths" }),
        el("div", { className: "chips" }, pkg.configPaths.map(cp =>
          el("button", {
            type: "button",
            className: "chip count-mono",
            title: "Copy config path",
            textContent: cp,
            onClick: () => safeAction(() => copyCmdText(cp, "config path")),
          })
        )),
      ])
    );
  }
  if (pkg.tips && pkg.tips.length) {
    asideBlocks.push(
      el("section", { className: "pkg-aside-block" }, [
        el("h3", { textContent: "Beginner notes & pitfalls" }),
        el("ul", { className: "pkg-tips-list" }, pkg.tips.map(tp => el("li", { textContent: tp }))),
      ])
    );
  }
  if (relatedCmds.length) {
    asideBlocks.push(
      el("section", { className: "pkg-aside-block" }, [
        el("h3", { textContent: "Related commands" }),
        el("div", { className: "pkg-related-list" }, relatedCmds.map(rc => {
          const cmdStr = activeOs === "all"
            ? ([hostOs, "linux", "macos", "windowsPs", "windowsCmd"].map(k => rc[k]).find(hasRealCmd) || "")
            : rc[activeOs];
          const riskCls = rc.risk === "destructive" ? "warn" : (rc.risk === "elevated" ? "" : "ok");
          return el("div", { className: "pkg-related-item" }, [
            el("div", { className: "pkg-related-head" }, [
              el("button", {
                type: "button",
                className: "pkg-related-link",
                textContent: rc.title,
                onClick: () => {
                  ACTIVE_PKG_ID = null;
                  PKG_STAGE_FILTER = "all";
                  PKG_SHOW_ALL_OS = false;
                  CMD_VIEW = "commands";
                  CMD_CAT = "all";
                  const searchEl = document.getElementById("cmd-search");
                  if (searchEl) searchEl.value = rc.title;
                  EXPANDED_CMDS.add(rc.id);
                  renderCommandsTab();
                },
              }),
              el("span", { className: `pill ${riskCls}`, textContent: rc.risk || "safe" }),
            ]),
            cmdStr
              ? el("div", { className: "cmd-single-row" }, [
                  el("pre", { className: "cmd-code", textContent: cmdStr }),
                  el("button", {
                    type: "button",
                    className: "btn sm",
                    textContent: "Copy",
                    ariaLabel: `Copy ${rc.title}`,
                    onClick: () => safeAction(() => copyCmdText(cmdStr, rc.title)),
                  }),
                ])
              : null,
          ]);
        })),
      ])
    );
  }

  detailEl.appendChild(topbar);
  detailEl.appendChild(hero);
  detailEl.appendChild(installSection);
  detailEl.appendChild(
    el("div", { className: "pkg-detail-grid" }, [
      mainCol,
      asideBlocks.length ? el("aside", { className: "pkg-detail-aside" }, asideBlocks) : null,
    ])
  );
}

function renderCommandsTab() {
  const toolbar = document.getElementById("cmd-toolbar-card");
  const addCard = document.getElementById("cmd-add-card");
  const host = document.getElementById("cmd-cards-grid");
  const pkgHost = document.getElementById("pkg-cards-grid");
  const detailPage = document.getElementById("pkg-detail-page");
  const catBox = document.getElementById("cmd-cat-pills");
  const totalLbl = document.getElementById("cmd-total-count");
  const osSelect = document.getElementById("cmd-os-select");
  const installedBtn = document.getElementById("btn-pkg-installed-only");

  const pack = (STATE && STATE.commands) || { hostOs: "linux", categories: [], packageCategories: [], total: 0, commands: [], packages: [] };
  const hostOs = pack.hostOs || "linux";
  const activeOs = (!CMD_OS || CMD_OS === "auto") ? hostOs : CMD_OS;
  const allCmds = pack.commands || [];
  const allPkgs = pack.packages || [];
  const osEligibleCmds = activeOs === "all" ? allCmds : allCmds.filter(it => hasRealCmd(it[activeOs]));
  const navCmds = document.getElementById("nav-cmds");
  if (navCmds) navCmds.textContent = String(osEligibleCmds.length);
  if (!host || !catBox) return;

  if (ACTIVE_PKG_ID && detailPage) {
    const activePkg = allPkgs.find(p => p.id === ACTIVE_PKG_ID);
    if (activePkg) {
      if (toolbar) toolbar.style.display = "none";
      if (addCard) addCard.style.display = "none";
      host.style.display = "none";
      if (pkgHost) pkgHost.style.display = "none";
      detailPage.style.display = "flex";
      renderPkgDetailPage(activePkg, pack, activeOs, hostOs, osEligibleCmds);
      return;
    }
    ACTIVE_PKG_ID = null;
  }

  if (toolbar) toolbar.style.display = "block";
  if (detailPage) detailPage.style.display = "none";

  const rawCats = CMD_VIEW === "packages"
    ? (pack.packageCategories || [])
    : (activeOs === "all"
        ? (pack.categories || [])
        : (pack.categories || []).filter(cat => osEligibleCmds.some(it => it.category === cat)));
  const cats = ["all", ...rawCats];
  if (CMD_CAT !== "all" && !cats.includes(CMD_CAT)) CMD_CAT = "all";

  if (osSelect) {
    osSelect.style.display = "inline-block";
    const autoOpt = osSelect.querySelector('option[value="auto"]');
    if (autoOpt) autoOpt.textContent = `Host OS: ${CMD_OS_LABELS[hostOs] || hostOs} (detected)`;
    if (osSelect.value !== CMD_OS) osSelect.value = CMD_OS;
  }
  if (installedBtn) {
    installedBtn.style.display = CMD_VIEW === "packages" ? "inline-flex" : "none";
    installedBtn.classList.toggle("accent", PKG_INSTALLED_ONLY);
    installedBtn.setAttribute("aria-pressed", String(PKG_INSTALLED_ONLY));
  }

  document.querySelectorAll("#cmd-view-seg [data-cmdview]").forEach(b => {
    const isAct = b.dataset.cmdview === CMD_VIEW;
    b.classList.toggle("active", isAct);
    b.setAttribute("aria-selected", String(isAct));
  });

  clearNode(catBox);
  cats.forEach(c => {
    catBox.appendChild(
      el("button", {
        type: "button",
        className: `chip ${CMD_CAT === c ? "active" : ""}`,
        textContent: c === "all" ? "All categories" : c,
        onClick: () => {
          CMD_CAT = c;
          renderCommandsTab();
        },
      })
    );
  });

  const q = ((document.getElementById("cmd-search") && document.getElementById("cmd-search").value) || "").trim().toLowerCase();
  const qTokens = q ? q.split(/\s+/).filter(Boolean) : [];
  const riskF = (document.getElementById("cmd-risk-filter") && document.getElementById("cmd-risk-filter").value) || "all";

  if (CMD_VIEW === "packages" && pkgHost) {
    host.style.display = "none";
    pkgHost.style.display = "grid";
    let filteredPkgs = allPkgs.filter(pk => {
      if (CMD_CAT !== "all" && pk.category !== CMD_CAT) return false;
      if (CMD_FAVS && !pk.favorite) return false;
      if (PKG_INSTALLED_ONLY && !pk.installed) return false;
      if (riskF !== "all" && !(pk.stages || []).some(st => (st.items || []).some(it => it.risk === riskF))) return false;
      if (qTokens.length) {
        const hay = [
          pk.id, pk.name, pk.category, pk.summary, pk.hostInstallCmd || "",
          ...Object.values(pk.installCommands || {}),
          ...(pk.binaries || []), ...(pk.tags || []), ...(pk.configPaths || []), ...(pk.tips || []),
          ...(pk.stages || []).flatMap(st => [st.stage, ...(st.items || []).flatMap(it => [it.label, it.cmd])]),
        ].join(" ").toLowerCase();
        if (!qTokens.every(tok => hay.includes(tok))) return false;
      }
      return true;
    });
    if (qTokens.length) {
      filteredPkgs = filteredPkgs
        .map((pk, idx) => ({
          pk,
          idx,
          score: scoreSearchTokens(
            qTokens,
            [pk.id, pk.name, ...(pk.binaries || [])],
            [pk.category, pk.summary, pk.hostInstallCmd || ""],
            pk.tags || []
          ),
        }))
        .sort((a, b) => (b.score - a.score) || (a.idx - b.idx))
        .map(x => x.pk);
    }
    if (totalLbl) {
      totalLbl.textContent = `${filteredPkgs.length} of ${allPkgs.length} packages · ${osEligibleCmds.length} ${CMD_OS_LABELS[activeOs] || "OS"} cmds`;
    }
    clearNode(pkgHost);
    if (!filteredPkgs.length) {
      pkgHost.appendChild(el("div", { className: "card", style: "grid-column:1 / -1;" }, [
        el("div", { className: "sub", textContent: "No packages match your current search or filters" }),
      ]));
      return;
    }
    filteredPkgs.forEach(pk => {
      const isExpanded = EXPANDED_PKGS.has(pk.id);
      const installInfo = isExpanded ? getPkgInstallRows(pk, activeOs, hostOs, false) : null;
      const primaryInstall = installInfo && installInfo.rows.length ? installInfo.rows[0] : null;
      const otherLinuxLabels = installInfo && installInfo.rows.length > 1
        ? installInfo.rows.slice(1).map(r => r.label).join(" · ")
        : "";
      const quickStep = isExpanded ? getPkgQuickStep(pk) : null;
      const activeOsName = activeOs === "all" ? "OS" : (CMD_OS_LABELS[activeOs] || activeOs);

      const triggerBtn = el("button", {
        type: "button",
        className: "pkg-card-trigger",
        "aria-expanded": String(isExpanded),
        onClick: () => {
          if (EXPANDED_PKGS.has(pk.id)) EXPANDED_PKGS.delete(pk.id);
          else EXPANDED_PKGS.add(pk.id);
          renderCommandsTab();
          const targetCard = Array.from(document.querySelectorAll("#pkg-cards-grid .pkg-card")).find(n => n.dataset.pkgId === pk.id);
          targetCard?.querySelector(".pkg-card-trigger")?.focus();
        },
      }, [
        el("div", { className: "card-head", style: "margin-bottom:0;width:100%;" }, [
          el("div", { style: "min-width:0;" }, [
            el("div", { className: "chips", style: "margin-bottom:6px;" }, [
              el("span", { className: "pill", textContent: pk.category }),
              el("span", { className: `pill ${pk.installed ? "ok" : ""}`, textContent: pk.installed ? "Installed" : "Guide" }),
              pk.favorite ? el("span", { className: "pill accent", textContent: "Starred" }) : null,
            ]),
            el("h3", { textContent: pk.name }),
          ]),
          el("span", { className: "count-mono", textContent: `${pk.commandCount || 0} cmds` }),
        ]),
        el("p", { className: "card-desc", style: "margin-bottom:0;", textContent: pk.summary }),
        el("div", { className: "pkg-card-foot" }, [
          el("div", { className: "chips" }, (pk.binaries && pk.binaries.length
            ? pk.binaries.slice(0, 3).map(b => el("span", { className: "cmd-flag-chip", textContent: b }))
            : (pk.stages || []).slice(0, 2).map(st => el("span", { className: "cmd-flag-chip", textContent: st.stage }))
          )),
          el("span", { className: "pkg-expand-cue", textContent: isExpanded ? "Hide quick actions" : "Quick install ->" }),
        ]),
      ]);

      const drawerNode = isExpanded
        ? el("div", { className: "pkg-inline-drawer" }, [
            primaryInstall
              ? el("div", { className: "pkg-drawer-block" }, [
                  el("div", { className: "pkg-drawer-label", textContent: `Install (${primaryInstall.label})` }),
                  el("div", { className: "cmd-single-row" }, [
                    el("pre", { className: "cmd-code", textContent: primaryInstall.cmd }),
                    el("button", {
                      type: "button",
                      className: "btn sm",
                      textContent: "Copy",
                      ariaLabel: `Copy install command for ${pk.name}`,
                      onClick: () => safeAction(() => copyCmdText(primaryInstall.cmd, `${pk.name} install`)),
                    }),
                  ]),
                  otherLinuxLabels
                    ? el("div", { className: "pkg-drawer-alt", textContent: `Also available: ${otherLinuxLabels}` })
                    : null,
                ])
              : el("div", { className: "pkg-drawer-block" }, [
                  el("div", {
                    className: "pkg-drawer-alt",
                    textContent: `No native ${activeOsName} install command. Open package page for supported platforms.`,
                  }),
                ]),
            quickStep
              ? el("div", { className: "pkg-drawer-block" }, [
                  el("div", { className: "pkg-drawer-label", textContent: `${quickStep.stage}: ${quickStep.label}` }),
                  el("div", { className: "cmd-single-row" }, [
                    el("pre", { className: "cmd-code", textContent: quickStep.cmd }),
                    el("button", {
                      type: "button",
                      className: "btn sm",
                      textContent: "Copy",
                      ariaLabel: `Copy ${quickStep.label} for ${pk.name}`,
                      onClick: () => safeAction(() => copyCmdText(quickStep.cmd, quickStep.label || pk.name)),
                    }),
                  ]),
                ])
              : null,
            el("div", { className: "pkg-drawer-actions" }, [
              el("button", {
                type: "button",
                className: `btn sm ${pk.favorite ? "accent" : ""}`,
                textContent: pk.favorite ? "Starred" : "Star",
                "aria-pressed": String(Boolean(pk.favorite)),
                onClick: () => safeAction(async () => {
                  await apiPost("/api/commands/favorite", { id: pk.id });
                  await refreshState();
                }),
              }),
              el("button", {
                type: "button",
                className: "btn sm accent",
                textContent: "Open package page ->",
                onClick: () => openPkgDetailPage(pk.id),
              }),
            ]),
          ])
        : null;

      pkgHost.appendChild(
        el("article", {
          className: `pkg-card ${isExpanded ? "is-expanded" : ""}`,
          "data-pkg-id": pk.id,
        }, [
          triggerBtn,
          drawerNode,
        ])
      );
    });
    return;
  }

  host.style.display = "grid";
  if (pkgHost) pkgHost.style.display = "none";

  let filtered = osEligibleCmds.filter(it => {
    if (CMD_CAT !== "all" && it.category !== CMD_CAT) return false;
    if (CMD_FAVS && !it.favorite) return false;
    if (riskF !== "all" && it.risk !== riskF) return false;
    if (qTokens.length) {
      const hay = [it.id, it.category, it.title, it.summary, it.linux, it.macos, it.windowsPs, it.windowsCmd, it.tips || "", ...(it.examples || []), ...(it.tags || []), ...(it.flags || [])].join(" ").toLowerCase();
      if (!qTokens.every(tok => hay.includes(tok))) return false;
    }
    return true;
  });
  if (qTokens.length) {
    filtered = filtered
      .map((it, idx) => ({
        it,
        idx,
        score: scoreSearchTokens(
          qTokens,
          [it.id, it.title],
          [it.category, it.summary, it.linux, it.macos, it.windowsPs, it.windowsCmd],
          it.tags || []
        ),
      }))
      .sort((a, b) => (b.score - a.score) || (a.idx - b.idx))
      .map(x => x.it);
  }

  if (totalLbl) {
    const scopeLbl = activeOs === "all" ? "commands (all OS)" : `${CMD_OS_LABELS[activeOs] || activeOs} commands`;
    totalLbl.textContent = filtered.length === osEligibleCmds.length
      ? `${osEligibleCmds.length} ${scopeLbl} · ${allPkgs.length} packages`
      : `${filtered.length} of ${osEligibleCmds.length} ${scopeLbl} · ${allPkgs.length} packages`;
  }

  clearNode(host);
  if (filtered.length === 0) {
    host.appendChild(el("div", { className: "card", style: "grid-column:1 / -1;" }, [
      el("div", { className: "sub", textContent: "No commands match the current search and OS filters" }),
    ]));
    return;
  }

  const osRowsMeta = [
    { key: "linux", label: "Linux" },
    { key: "macos", label: "macOS" },
    { key: "windowsPs", label: "Win PowerShell" },
    { key: "windowsCmd", label: "Win CMD" },
  ];

  filtered.forEach(it => {
    const visibleOs = osRowsMeta.filter(o => hasRealCmd(it[o.key]));
    const riskCls = it.risk === "destructive" ? "warn" : (it.risk === "elevated" ? "" : "ok");
    const hasDetails = Boolean((it.examples && it.examples.length) || it.tips || it.pkgRef);
    const isExpanded = EXPANDED_CMDS.has(it.id);
    const cmdRowBlock = activeOs === "all"
      ? (visibleOs.length
          ? el("div", { className: "cmd-os-stack" }, visibleOs.map(o =>
              el("div", { className: `cmd-os-row ${hostOs === o.key ? "is-host" : ""}` }, [
                el("span", { className: "cmd-os-tag", textContent: hostOs === o.key ? `${o.label} *` : o.label }),
                el("pre", { className: "cmd-code", textContent: it[o.key] }),
                el("button", {
                  type: "button",
                  className: "btn sm",
                  textContent: "Copy",
                  ariaLabel: `Copy ${o.label} command for ${it.title}`,
                  onClick: () => safeAction(() => copyCmdText(it[o.key], o.label)),
                }),
              ])
            ))
          : null)
      : el("div", { className: "cmd-single-row" }, [
          el("pre", { className: "cmd-code", textContent: it[activeOs] }),
          el("button", {
            type: "button",
            className: "btn sm",
            textContent: "Copy",
            ariaLabel: `Copy command for ${it.title}`,
            onClick: () => safeAction(() => copyCmdText(it[activeOs], CMD_OS_LABELS[activeOs] || activeOs)),
          }),
        ]);

    host.appendChild(
      el("article", { className: "cmd-card" }, [
        el("div", { className: "cmd-card-head" }, [
          el("div", { style: "min-width:0;" }, [
            el("div", { className: "chips", style: "margin-bottom:6px;" }, [
              el("span", { className: "pill", textContent: it.category }),
              el("span", { className: `pill ${riskCls}`, textContent: it.risk }),
              it.source !== "builtin" ? el("span", { className: "pill", textContent: it.sourceLabel || it.source }) : null,
            ]),
            el("h3", { textContent: it.title }),
          ]),
          el("div", { className: "row-actions", style: "flex-shrink:0;" }, [
            hasDetails
              ? el("button", {
                  type: "button",
                  className: "btn sm",
                  textContent: isExpanded ? "Hide guide" : "Examples & tips",
                  onClick: () => {
                    if (EXPANDED_CMDS.has(it.id)) EXPANDED_CMDS.delete(it.id);
                    else EXPANDED_CMDS.add(it.id);
                    renderCommandsTab();
                  },
                })
              : null,
            el("button", {
              type: "button",
              className: `btn sm ${it.favorite ? "accent" : ""}`,
              textContent: it.favorite ? "Starred" : "Star",
              onClick: () => safeAction(async () => {
                await apiPost("/api/commands/favorite", { id: it.id });
                await refreshState();
              }),
            }),
            it.source === "custom"
              ? el("button", {
                  type: "button",
                  className: "btn sm danger",
                  textContent: "Delete",
                  onClick: () => safeAction(async () => {
                    await apiPost("/api/commands/delete", { id: it.id });
                    showToast("Custom command removed");
                    await refreshState();
                  }),
                })
              : null,
          ]),
        ]),
        it.summary ? el("p", { className: "card-desc", style: "margin-bottom:0;", textContent: it.summary }) : null,
        it.warning ? el("div", { className: "cmd-warn-note", textContent: `Caution: ${it.warning}` }) : null,
        cmdRowBlock,
        (it.flags && it.flags.length > 0)
          ? el("div", { className: "cmd-flags" }, it.flags.map(fl => el("span", { className: "cmd-flag-chip", textContent: fl })))
          : null,
        isExpanded && hasDetails
          ? el("div", { className: "cmd-details-box" }, [
              it.tips ? el("div", { className: "cmd-tip-note", textContent: `Tip: ${it.tips}` }) : null,
              ...(it.examples || []).map(ex =>
                el("div", { className: "cmd-os-row" }, [
                  el("span", { className: "cmd-os-tag", textContent: "Example" }),
                  el("pre", { className: "cmd-code", textContent: ex }),
                  el("button", {
                    type: "button",
                    className: "btn sm",
                    textContent: "Copy",
                    onClick: () => safeAction(() => copyCmdText(ex, "example")),
                  }),
                ])
              ),
              it.pkgRef
                ? el("div", { className: "row-actions" }, [
                    el("button", {
                      type: "button",
                      className: "btn sm accent",
                      textContent: "Open package page ->",
                      onClick: () => openPkgDetailPage(it.pkgRef),
                    }),
                  ])
                : null,
            ])
          : null,
      ])
    );
  });
}

// ── SETTINGS, PLUGINS SDK & PRIVACY-SAFE SUPPORT ───────────────────────────

function renderSettingsTab() {
  const s = (STATE && STATE.settings) || {};
  document.getElementById("set-host").value = s.host || "127.0.0.1";
  document.getElementById("set-port").value = String(s.port || 8765);
  document.getElementById("set-browser").value = s.browserProfile || "";
  document.getElementById("set-term").value = s.preferredTerminal || "auto";

  const setChk = (id, val) => { const c = document.getElementById(id); if (c) c.checked = Boolean(val); };
  setChk("set-webapp-isolated", s.webappIsolatedProfile !== false);
  setChk("set-windows-open-on-logon", s.windowsOpenOnLogon !== false);
  setChk("set-auto-update", s.autoUpdateEnabled !== false);
  setChk("set-ask-launch-dir", s.askLaunchDirOnEveryLaunch !== false);
  setChk("set-share-history", Boolean(s.shareAgentHistory));
  setChk("set-auto-quota-reclaim", s.autoQuotaReclaimOnReset !== false);
  setChk("set-gate-intro", s.gateIntroEnabled !== false);
  setChk("set-sync-md", s.syncPathwaysToMarkdown !== false);
  setChk("set-obsidian-mode", Boolean(s.obsidianMode));
  setChk("set-remember-tab", s.rememberLastTab !== false);
  setChk("set-crash-collect", s.crashCollectionEnabled !== false);
  setChk("set-crash-autosubmit", s.autoSubmitCrashReports !== false);

  const setVal = (id, val) => { const inp = document.getElementById(id); if (inp) inp.value = val || ""; };
  setVal("set-windows-hotkey", s.windowsHotkey != null ? String(s.windowsHotkey) : "Ctrl+Alt+Shift+G");
  setVal("set-transcribe-bin", s.localTranscribeBin);
  setVal("set-ingest-bin", s.obsidianIngestBin);
  setVal("set-ingest-env", s.legacyIngestEnv);
  setVal("set-plugin-registry", s.pluginRegistryUrl);
  setVal("set-crash-relay", s.crashRelayUrl);
  setVal("set-auto-quota-interval", s.autoQuotaCheckIntervalSec != null ? String(s.autoQuotaCheckIntervalSec) : "90");
  setVal("set-update-channel", s.updateChannel === "main" ? "main" : "stable");
  setVal("set-update-interval", s.updateCheckIntervalHours != null ? String(s.updateCheckIntervalHours) : "6");

  try {
    localStorage.setItem("hg_gate_intro", s.gateIntroEnabled !== false ? "1" : "0");
  } catch (e) {}
  refreshUpdateStatusLine();
}

function formatUpdateStatus(data) {
  if (!data) return "Update status: unavailable";
  const st = data.state || data;
  const ver = data.currentVersion || st.installedVersion || "";
  const ch = data.channel || st.channel || "stable";
  const status = st.status || "idle";
  const latest = st.latestVersion || (st.latestCommit ? st.latestCommit.slice(0, 7) : "");
  const parts = [`v${ver}`, `channel: ${ch}`, `status: ${status}`];
  if (latest) parts.push(`latest: ${latest}`);
  if (data.isEditable) parts.push("dev checkout (auto-update skipped)");
  if (st.lastError) parts.push(`error: ${st.lastError}`);
  return `Update status — ${parts.join(" · ")}`;
}

async function refreshUpdateStatusLine() {
  const line = document.getElementById("update-status-text");
  if (!line) return;
  try {
    const data = await apiGet("/api/update");
    line.textContent = formatUpdateStatus(data);
  } catch (e) {
    line.textContent = "Update status: unavailable";
  }
}

function setPluginTab(tabName) {
  PLUGIN_TAB = ["store", "inst", "sdk"].includes(tabName) ? tabName : "store";
  const tabs = { store: "btn-plg-tab-store", inst: "btn-plg-tab-inst", sdk: "btn-plg-tab-sdk" };
  const views = { store: "plg-view-store", inst: "plg-view-inst", sdk: "plg-view-sdk" };
  Object.entries(tabs).forEach(([k, id]) => {
    const b = document.getElementById(id);
    const active = k === PLUGIN_TAB;
    if (b) {
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", active ? "true" : "false");
    }
  });
  Object.entries(views).forEach(([k, id]) => {
    const v = document.getElementById(id);
    if (v) v.style.display = k === PLUGIN_TAB ? "block" : "none";
  });
}

function openTermsModal(reviewOnly = false) {
  const m = document.getElementById("terms-modal");
  if (!m) return;
  const t = (STATE && STATE.terms) || {};
  const s = (STATE && STATE.settings) || {};
  const bodyEl = document.getElementById("terms-modal-body");
  const chk = document.getElementById("terms-modal-crash-chk");
  const closeBtn = document.getElementById("btn-terms-close");
  const stEl = document.getElementById("terms-modal-status");
  const accBtn = document.getElementById("btn-terms-accept");
  if (bodyEl) {
    bodyEl.textContent = t.text || "Hell'sGate collects strictly anonymous, zero-PII crash reports sent automatically to GitHub (Madboy11/Hells-Gate). Licensed under Apache-2.0 with mandatory attribution to MadBoy11.";
  }
  if (chk) {
    chk.checked = t.accepted ? (s.crashCollectionEnabled !== false && s.autoSubmitCrashReports !== false) : true;
  }
  const canDismiss = Boolean(reviewOnly && t.accepted);
  if (closeBtn) closeBtn.style.display = canDismiss ? "inline-flex" : "none";
  if (accBtn) accBtn.textContent = t.accepted ? "Update preference" : "Accept & continue";
  if (stEl) {
    stEl.textContent = t.accepted
      ? `Accepted v${t.version || "1.0"}${t.acceptedAt ? " · " + t.acceptedAt : ""} · Apache-2.0`
      : "Accept Terms & Conditions to continue · 0 PII · Apache-2.0";
  }
  m.style.display = "flex";
}

function closeTermsModal(force = false) {
  const m = document.getElementById("terms-modal");
  if (!m) return;
  const accepted = Boolean(STATE && STATE.terms && STATE.terms.accepted);
  if (!force && !accepted) return;
  m.style.display = "none";
}

function openAddPluginModal(prefillSource = "") {
  const m = document.getElementById("plg-modal");
  if (!m) return;
  const srcInp = document.getElementById("plg-install-src");
  const subInp = document.getElementById("plg-install-subdir");
  const ovChk = document.getElementById("plg-install-overwrite");
  const st = document.getElementById("plg-modal-status");
  if (srcInp && prefillSource) srcInp.value = prefillSource;
  if (subInp && !prefillSource) subInp.value = "";
  if (ovChk) ovChk.checked = false;
  if (st) st.textContent = "Zero secrets shared with plugins";
  m.style.display = "flex";
  setTimeout(() => srcInp?.focus(), 40);
}

function closeAddPluginModal() {
  const m = document.getElementById("plg-modal");
  if (m) m.style.display = "none";
}

async function installStorePlugin(source, opts = {}) {
  const { switchToTab = "inst", focusId = "" } = opts;
  const res = await apiPost("/api/plugins/install", { source });
  if (res && res.pluginStore) PLUGIN_STORE_OVERRIDE = res.pluginStore;
  if (switchToTab) PLUGIN_TAB = switchToTab;
  const label = (res && res.plugin && res.plugin.name) || source;
  showToast(`Installed '${label}' — review permissions & click Trust & enable`);
  await refreshState();
  if (focusId) {
    requestAnimationFrame(() => document.getElementById(focusId)?.focus({ preventScroll: true }));
  }
}

async function updateStorePlugin(item, wasEnabled = false) {
  if (!item || !item.id) return;
  const src = item.bundled ? item.id : `store:${item.id}`;
  const res = await apiPost("/api/plugins/install", { source: src, overwrite: true });
  if (res && res.pluginStore) PLUGIN_STORE_OVERRIDE = res.pluginStore;
  const upd = res && res.plugin;
  if (wasEnabled && upd && upd.id) {
    const ok = confirm(
      `Trust updated '${upd.name}' v${upd.version}?\nPermissions: ${(upd.permissions || []).join(", ") || "none"}\nNew SHA-256: ${(upd.currentHash || "").slice(0, 16)}`
    );
    if (ok) {
      const tog = await apiPost("/api/plugins/toggle", { pluginId: upd.id, enabled: true });
      if (STATE && tog && "activeTheme" in tog) {
        STATE.activeTheme = tog.activeTheme;
        applyActivePluginTheme(STATE.activeTheme);
      }
      showToast(`Updated '${upd.name}' to v${upd.version} & enabled`);
      await refreshState();
      return;
    }
  }
  showToast(`Updated '${item.name || item.id}' to v${item.version} — review & Trust & enable`);
  await refreshState();
}

let _lastThemeRefreshAt = 0;
async function refreshPluginTheme(silent = false) {
  if (!STATE || !STATE.activeTheme) return;
  _lastThemeRefreshAt = Date.now();
  const prevSig = JSON.stringify({
    source: STATE.activeTheme.source || "",
    tokens: STATE.activeTheme.tokens || {},
  });
  const res = await apiPost("/api/plugins/theme-refresh", {});
  if (!res || !res.ok || !STATE) return;
  const nextTheme = res.activeTheme || null;
  const nextSig = nextTheme
    ? JSON.stringify({ source: nextTheme.source || "", tokens: nextTheme.tokens || {} })
    : "";
  if (nextSig !== prevSig) {
    STATE.activeTheme = nextTheme;
    STATE.pluginThemeMode = res.pluginThemeMode || STATE.pluginThemeMode;
    applyActivePluginTheme(STATE.activeTheme);
    renderPluginThemeCard(STATE.plugins || []);
    const storeItems = (PLUGIN_STORE_OVERRIDE || STATE.pluginStore || {}).items || [];
    renderSettingsPluginsJumpCard(STATE.plugins || [], storeItems);
    if (!silent) showToast(nextTheme ? `Synced palette from ${nextTheme.source || "desktop"}` : "Desktop theme cleared");
  } else if (!silent) {
    showToast("Desktop palette is already up to date");
  }
}

async function togglePluginWithConfirm(pl, targetEnabled = !pl?.enabled) {
  if (!pl || !pl.id) return;
  if (targetEnabled) {
    const ok = confirm(
      `Enable '${pl.name}' (${pl.id})?\nPermissions: ${(pl.permissions || []).join(", ") || "none"}\nSHA-256: ${(pl.currentHash || "").slice(0, 16)}`
    );
    if (!ok) return;
  }
  const res = await apiPost("/api/plugins/toggle", { pluginId: pl.id, enabled: Boolean(targetEnabled) });
  if (STATE && res && "activeTheme" in res) {
    STATE.activeTheme = res.activeTheme;
    applyActivePluginTheme(STATE.activeTheme);
    renderPluginThemeCard(STATE.plugins || []);
    const storeItems = (PLUGIN_STORE_OVERRIDE || STATE.pluginStore || {}).items || [];
    renderSettingsPluginsJumpCard(STATE.plugins || [], storeItems);
  }
  showToast(`${pl.id} ${targetEnabled ? "trusted & enabled" : "disabled"}`);
  await refreshState();
}

async function setPluginThemeMode(mode) {
  const clean = mode === "accent" ? "accent" : "full";
  const res = await apiPost("/api/plugins/theme-mode", { mode: clean });
  if (STATE) {
    STATE.pluginThemeMode = res.pluginThemeMode || clean;
    STATE.activeTheme = res.activeTheme || null;
    applyActivePluginTheme(STATE.activeTheme);
    renderPluginThemeCard(STATE.plugins || []);
    const storeItems = (PLUGIN_STORE_OVERRIDE || STATE.pluginStore || {}).items || [];
    renderSettingsPluginsJumpCard(STATE.plugins || [], storeItems);
  }
  showToast(clean === "accent" ? "Applied accent-only desktop theme" : "Applied full desktop surface theme");
  await refreshState();
}

function renderPluginThemeCard(plugins) {
  const statusEl = document.getElementById("plg-theme-status");
  const descEl = document.getElementById("plg-theme-desc");
  const bodyEl = document.getElementById("plg-theme-body");
  if (!statusEl || !descEl || !bodyEl || !STATE) return;

  clearNode(bodyEl);
  const activeTheme = STATE.activeTheme;
  const themeMode = STATE.pluginThemeMode === "accent" ? "accent" : "full";
  const themePlugins = (plugins || []).filter(p => (p.permissions || []).includes("ui:theme"));
  const storeItems = (PLUGIN_STORE_OVERRIDE || STATE.pluginStore || {}).items || [];
  const activeThemePlugin = activeTheme
    ? (themePlugins.find(p => p.id === activeTheme.pluginId) || { id: activeTheme.pluginId, name: activeTheme.pluginName || activeTheme.name, enabled: true })
    : null;
  const themeStoreEntry = activeThemePlugin ? storeItems.find(it => it.id === activeThemePlugin.id) : null;

  if (activeTheme) {
    statusEl.className = "pill ok";
    const verTxt = activeThemePlugin && activeThemePlugin.version ? `v${activeThemePlugin.version} · ` : "";
    statusEl.textContent = `${verTxt}Active · ${themeMode === "accent" ? "Accent only" : "Full surfaces"}`;
    descEl.textContent = `${activeTheme.pluginName || activeTheme.name} · Source: ${activeTheme.source || "Detected desktop palette"}`;

    const modeGroup = el("div", { className: "seg-group plg-theme-mode-seg", role: "radiogroup", "aria-label": "Desktop theme sync mode" }, [
      el("button", {
        type: "button",
        id: "btn-theme-mode-full",
        className: `seg-btn ${themeMode === "full" ? "active" : ""}`,
        role: "radio",
        "aria-checked": themeMode === "full" ? "true" : "false",
        textContent: "Full desktop surfaces",
        onClick: () => safeAction(() => setPluginThemeMode("full")),
      }),
      el("button", {
        type: "button",
        id: "btn-theme-mode-accent",
        className: `seg-btn ${themeMode === "accent" ? "active" : ""}`,
        role: "radio",
        "aria-checked": themeMode === "accent" ? "true" : "false",
        textContent: "Accent highlight only",
        onClick: () => safeAction(() => setPluginThemeMode("accent")),
      }),
    ]);

    bodyEl.appendChild(
      el("div", { className: "plg-theme-controls" }, [
        el("div", { className: "plg-theme-mode-wrap" }, [
          el("span", { className: "plg-theme-mode-label", textContent: "Sync scope" }),
          modeGroup,
        ]),
        el("div", { className: "row-actions" }, [
          el("button", {
            type: "button",
            id: "btn-plg-theme-refresh",
            className: "btn sm",
            textContent: "Resync desktop",
            onClick: () => safeAction(() => refreshPluginTheme(false)),
          }),
          themeStoreEntry && themeStoreEntry.updateAvailable
            ? el("button", {
                type: "button",
                id: "btn-plg-theme-update",
                className: "btn sm accent",
                textContent: `Update to v${themeStoreEntry.version}`,
                onClick: () => safeAction(() => updateStorePlugin(themeStoreEntry, true)),
              })
            : null,
          activeThemePlugin
            ? el("button", {
                type: "button",
                id: "btn-plg-theme-disable",
                className: "btn sm",
                textContent: "Disable theme",
                onClick: () => safeAction(() => togglePluginWithConfirm(activeThemePlugin, false)),
              })
            : null,
          el("button", {
            type: "button",
            id: "btn-plg-theme-manage",
            className: "btn sm",
            textContent: "Manage installed",
            onClick: () => setPluginTab("inst"),
          }),
        ]),
      ])
    );

    const tokenOrder = themeMode === "accent"
      ? ["--accent", "--accent-text", "--accent-soft"]
      : ["--accent", "--accent-text", "--bg", "--surface", "--border", "--text", "--text-2", "--muted"];
    const tokens = activeTheme.tokens || {};
    const swatchItems = [];
    tokenOrder.forEach(prop => {
      const val = typeof tokens[prop] === "string" ? tokens[prop].trim() : "";
      if (!val || !SAFE_THEME_COLOR_RE.test(val)) return;
      const dot = el("span", { className: "plg-swatch-dot" });
      dot.style.backgroundColor = val;
      swatchItems.push(
        el("span", { className: "plg-swatch-chip" }, [
          dot,
          el("span", { className: "count-mono", textContent: `${prop} ${val}` }),
        ])
      );
    });
    if (swatchItems.length > 0) {
      bodyEl.appendChild(el("div", { className: "plg-theme-swatches" }, swatchItems));
    }
    return;
  }

  if (themePlugins.length > 0) {
    const tp = themePlugins[0];
    const isTampered = tp.trustStatus === "tampered" || tp.trustStatus === "invalid";
    statusEl.className = `pill ${isTampered ? "warn" : ""}`;
    statusEl.textContent = isTampered ? "Trust check required" : "Installed · paused";
    descEl.textContent = `${tp.name} (${tp.id}) is installed on disk and stays paused until you approve its SHA-256 trust digest.`;
    bodyEl.appendChild(
      el("div", { className: "plg-theme-controls" }, [
        el("div", { className: "row-actions" }, [
          el("button", {
            type: "button",
            id: "btn-plg-theme-enable",
            className: "btn accent",
            textContent: "Trust & enable theme",
            onClick: () => safeAction(() => togglePluginWithConfirm(tp, true)),
          }),
          el("button", {
            type: "button",
            className: "btn sm",
            textContent: "Review in Installed",
            onClick: () => setPluginTab("inst"),
          }),
        ]),
        el("span", {
          className: "count-mono",
          textContent: `sha256:${(tp.currentHash || "").slice(0, 14)} · saved mode: ${themeMode}`,
        }),
      ])
    );
    return;
  }

  statusEl.className = "pill";
  statusEl.textContent = "Not installed";
  descEl.textContent = "Install Desktop Accent Theme to mirror your Linux (GTK4/Matugen/Waybar/Hypr/Wal/GNOME), macOS, or Windows accent with dark-safe WCAG contrast clamping.";
  bodyEl.appendChild(
    el("div", { className: "plg-theme-controls" }, [
      el("div", { className: "row-actions" }, [
        el("button", {
          type: "button",
          id: "btn-plg-theme-install",
          className: "btn accent",
          textContent: "Install Desktop Accent Theme",
          onClick: () => safeAction(() => installStorePlugin("desktop-accent-theme", { switchToTab: null, focusId: "btn-plg-theme-enable" })),
        }),
        el("button", {
          type: "button",
          className: "btn sm",
          textContent: "Filter in Store",
          onClick: () => {
            setPluginTab("store");
            const s = document.getElementById("plg-store-search");
            if (s) {
              s.value = "desktop-accent-theme";
              renderPluginsSection();
              s.focus();
            }
          },
        }),
      ]),
      el("span", { className: "count-mono", textContent: "Permissions: ui:theme, ui:widget" }),
    ])
  );
}

function renderSettingsPluginsJumpCard(plugins, storeItems) {
  const sumEl = document.getElementById("settings-plugins-summary");
  if (!sumEl || !STATE) return;
  const trustedCount = (plugins || []).filter(p => p.enabled && p.trustStatus === "trusted").length;
  const modeLabel = STATE.pluginThemeMode === "accent" ? "Accent only" : "Full surfaces";
  if (STATE.activeTheme) {
    sumEl.textContent = `${plugins.length} installed (${trustedCount} trusted) · ${storeItems.length} in Store · Desktop theme active (${modeLabel})`;
  } else {
    sumEl.textContent = `${plugins.length} installed (${trustedCount} trusted) · ${storeItems.length} curated packs in Store · Desktop Accent Theme available`;
  }
}

function renderPluginsSection() {
  const list = document.getElementById("plugins-list");
  const storeGrid = document.getElementById("plg-store-grid");
  const dirLbl = document.getElementById("plugins-dir-label");
  if (!list || !STATE) return;
  if (dirLbl) dirLbl.textContent = `Plugins folder: ${STATE.pluginsDir || ""}`;

  const plugins = STATE.plugins || [];
  const storeCat = PLUGIN_STORE_OVERRIDE || STATE.pluginStore || { items: [] };
  const storeItems = storeCat.items || [];

  renderPluginThemeCard(plugins);
  renderSettingsPluginsJumpCard(plugins, storeItems);

  const instBtn = document.getElementById("btn-plg-tab-inst");
  const storeBtn = document.getElementById("btn-plg-tab-store");
  if (instBtn) instBtn.textContent = `Installed (${plugins.length})`;
  if (storeBtn) storeBtn.textContent = `Plugin store (${storeItems.length})`;
  setPluginTab(PLUGIN_TAB);

  clearNode(list);
  if (plugins.length === 0) {
    list.appendChild(
      el("div", { className: "row-actions", style: "padding:8px 0;" }, [
        el("span", { className: "sub", textContent: "No community plugins installed yet — browse Plugin store or click Add plugin." }),
        el("button", { type: "button", className: "btn sm", textContent: "Browse Plugin store", onClick: () => setPluginTab("store") }),
      ])
    );
  } else {
    const storeById = new Map(storeItems.map(it => [it.id, it]));
    plugins.forEach(pl => {
      const trustCls = pl.trustStatus === "trusted" ? "ok" : (pl.trustStatus === "tampered" || pl.trustStatus === "invalid" ? "warn" : "");
      const stEntry = storeById.get(pl.id);
      const hasUpdate = Boolean(stEntry && stEntry.updateAvailable);
      list.appendChild(
        el("div", { className: `plugin-row ${pl.trustStatus === "tampered" ? "is-tampered" : ""}` }, [
          el("div", { className: "card-head", style: "margin-bottom:0;" }, [
            el("div", null, [
              el("strong", { textContent: `${pl.name} (${pl.id})` }),
              el("span", { className: "count-mono", style: "margin-left:8px;", textContent: `v${pl.version} · ${pl.author}` }),
              pl.description ? el("div", { className: "sub", style: "margin-top:4px;", textContent: pl.description }) : null,
            ]),
            el("div", { className: "row-actions" }, [
              el("span", { className: `pill ${trustCls}`, textContent: pl.trustStatus }),
              hasUpdate
                ? el("button", {
                    type: "button",
                    className: "btn sm accent",
                    textContent: `Update -> v${stEntry.version}`,
                    onClick: () => safeAction(() => updateStorePlugin(stEntry, Boolean(pl.enabled))),
                  })
                : null,
              el("button", {
                type: "button",
                className: "btn sm",
                textContent: "Validate",
                onClick: () => safeAction(async () => {
                  const res = await apiPost("/api/plugins/validate", { pluginId: pl.id });
                  if (res.ok) showToast(`Plugin '${pl.id}' passed schema, AST & sandbox checks`);
                  else showToast(`Validation failed: ${(res.report && res.report.errors || []).join("; ")}`);
                  await refreshState();
                }),
              }),
              el("button", {
                type: "button",
                className: `btn sm ${pl.enabled ? "danger" : "accent"}`,
                textContent: pl.enabled ? "Disable" : "Trust & enable",
                onClick: () => safeAction(() => togglePluginWithConfirm(pl, !pl.enabled)),
              }),
              el("button", {
                type: "button",
                className: "btn sm danger",
                textContent: "Remove",
                onClick: () => safeAction(async () => {
                  if (!confirm(`Uninstall plugin '${pl.name}' (${pl.id})?`)) return;
                  const res = await apiPost("/api/plugins/remove", { pluginId: pl.id });
                  if (res && res.pluginStore) PLUGIN_STORE_OVERRIDE = res.pluginStore;
                  showToast(`Removed '${pl.id}'`);
                  await refreshState();
                }),
              }),
            ]),
          ]),
          el("div", { className: "chips" }, [
            el("span", { className: "count-mono", textContent: `sha256:${(pl.currentHash || "").slice(0, 14)}` }),
            ...(pl.permissions || []).map(prm => el("span", { className: "pill", textContent: prm })),
          ]),
          (pl.errors && pl.errors.length > 0)
            ? el("div", { className: "cmd-warn-note", textContent: pl.errors.join(" | ") })
            : null,
        ])
      );
    });
  }

  if (!storeGrid) return;
  clearNode(storeGrid);
  const q = (document.getElementById("plg-store-search")?.value || "").trim().toLowerCase();
  const filteredStore = q
    ? storeItems.filter(it =>
        `${it.id} ${it.name} ${it.category} ${it.author} ${it.description} ${(it.tags || []).join(" ")}`.toLowerCase().includes(q)
      )
    : storeItems;
  if (filteredStore.length === 0) {
    storeGrid.appendChild(el("div", { className: "sub", textContent: "No store plugins matched that filter" }));
    return;
  }
  filteredStore.forEach(item => {
    const repoLink = item.repoUrl && String(item.repoUrl).startsWith("https://")
      ? el("a", { className: "btn sm", href: item.repoUrl, target: "_blank", rel: "noopener noreferrer", textContent: "Docs / Source" })
      : null;
    const statusBadge = item.updateAvailable
      ? el("span", { className: "pill accent", textContent: `Update v${item.installedVersion} -> v${item.version}` })
      : item.installed
      ? el("span", { className: `pill ${item.trustStatus === "trusted" ? "ok" : ""}`, textContent: `Installed (${item.trustStatus})` })
      : el("span", { className: "pill", textContent: item.bundled ? "Verified starter" : "Community URL" });

    storeGrid.appendChild(
      el("div", { className: "store-item" }, [
        el("div", { className: "store-item-head" }, [
          el("div", null, [
            el("div", { className: "chips", style: "margin-bottom:4px;" }, [
              el("span", { className: "pill", textContent: item.category || "Community" }),
              statusBadge,
            ]),
            el("strong", { textContent: item.name }),
            el("span", { className: "count-mono", style: "margin-left:8px;", textContent: `v${item.version} · ${item.author}` }),
          ]),
        ]),
        el("p", { className: "sub", style: "margin:0;line-height:1.45;", textContent: item.description }),
        el("div", { className: "store-item-foot" }, [
          el("div", { className: "chips" }, (item.permissions || []).map(p => el("span", { className: "pill", textContent: p }))),
          el("div", { className: "row-actions" }, [
            repoLink,
            item.updateAvailable
              ? el("button", {
                  type: "button",
                  className: "btn sm accent",
                  textContent: `Update -> v${item.version}`,
                  onClick: () => safeAction(() => {
                    const inst = (STATE.plugins || []).find(p => p.id === item.id);
                    return updateStorePlugin(item, Boolean(inst && inst.enabled));
                  }),
                })
              : item.installed
              ? el("button", {
                  type: "button",
                  className: "btn sm",
                  textContent: "Manage",
                  onClick: () => setPluginTab("inst"),
                })
              : el("button", {
                  type: "button",
                  className: "btn sm accent",
                  textContent: "Install",
                  onClick: () => safeAction(() => installStorePlugin(item.bundled ? item.id : `store:${item.id}`, { switchToTab: "inst" })),
                }),
          ]),
        ]),
      ])
    );
  });
}

function renderSkillsSection() {
  const listEl = document.getElementById("skills-list");
  const tbar = document.getElementById("skills-targets-bar");
  if (!listEl || !tbar) return;

  const sk = (STATE && STATE.skills) || { skills: [], targets: [] };
  clearNode(tbar);
  (sk.targets || []).forEach(t => {
    tbar.appendChild(
      el("span", {
        className: `pill ${t.detected ? "ok" : ""}`,
        title: t.path,
        textContent: `${t.id}: ${t.detected ? "detected" : "standby"}`,
      })
    );
  });

  clearNode(listEl);
  (sk.skills || []).forEach(s => {
    listEl.appendChild(
      el("div", { className: "skill-card" }, [
        el("div", { className: "card-head", style: "margin-bottom:0;" }, [
          el("div", { style: "min-width:0;" }, [
            el("div", { className: "chips", style: "margin-bottom:4px;" }, [
              s.core ? el("span", { className: "pill accent", textContent: "Core skill" }) : null,
              el("span", { className: "pill", textContent: `${s.sizeKb} KB` }),
              el("span", {
                className: `pill ${s.installed ? "ok" : ""}`,
                textContent: s.installed ? `Synced (${s.installedTargets.join(", ")})` : "Not synced yet",
              }),
            ]),
            el("strong", { textContent: s.name }),
          ]),
        ]),
        el("div", { className: "sub", style: "line-height:1.45;", textContent: s.description || "Curated agentic workflow skill" }),
      ])
    );
  });
}

function renderSupportSection() {
  const crashList = document.getElementById("crash-list");
  const crashSel = document.getElementById("fb-crash-select");
  const diagLbl = document.getElementById("fb-diag-summary");
  const ghBtn = document.getElementById("btn-fb-gh");
  if (!crashList || !STATE) return;

  const diag = STATE.diagnostics || {};
  if (diagLbl) {
    diagLbl.textContent = `${diag.os || ""} (${diag.machine || ""}) · Py ${diag.python || ""} · CLIs: ${(diag.installedClis || []).join(", ") || "none"}`;
  }

  const crashes = STATE.crashes || [];
  if (crashSel) {
    const prev = crashSel.value;
    clearNode(crashSel);
    crashSel.appendChild(el("option", { value: "", textContent: "None attached" }));
    crashes.forEach(c => {
      crashSel.appendChild(el("option", { value: c.id, textContent: `${c.errorType} · ${c.message.slice(0, 48)} (${c.id})` }));
    });
    if ([...crashSel.options].some(o => o.value === prev)) crashSel.value = prev;
  }

  clearNode(crashList);
  if (crashes.length === 0) {
    crashList.appendChild(el("div", { className: "sub", textContent: "No sanitized local crashes recorded" }));
  } else {
    crashes.forEach(c => {
      const pre = el("pre", { className: "log-view", style: "display:none;margin-top:6px;", textContent: c.sanitizedJson });
      const st = c.submitStatus || "local";
      const statusMeta = {
        submitted: ["Sent to GitHub", "pill ok"],
        duplicate: ["Linked duplicate", "pill ok"],
        queued_no_auth: ["Queued (retry pending)", "pill"],
        queued_terms: ["Awaiting Terms", "pill warn"],
        failed: ["Delivery failed", "pill warn"],
        rate_limited: ["Daily cap", "pill"],
        local: ["Local only", "pill"],
      }[st] || [st, "pill"];
      const actions = [
        el("span", { className: statusMeta[1], textContent: statusMeta[0] }),
      ];
      if (c.issueUrl && /^https:\/\//i.test(c.issueUrl)) {
        actions.push(el("a", {
          className: "btn sm",
          href: c.issueUrl,
          target: "_blank",
          rel: "noopener noreferrer",
          textContent: "Issue",
        }));
      }
      if (st !== "submitted" && st !== "duplicate") {
        actions.push(el("button", {
          type: "button",
          className: "btn sm",
          textContent: "Send",
          onClick: () => safeAction(async () => {
            const res = await apiPost("/api/support/crashes/retry", { id: c.id, force: true });
            const r = res.result || {};
            if ((r.submitted || 0) + (r.duplicate || 0) > 0) {
              showToast("Crash report delivered to GitHub");
            } else if ((r.queuedTerms || 0) > 0) {
              showToast("Accept Terms & Conditions first to send crash reports", true);
              openTermsModal(false);
            } else {
              showToast("Queued locally — configure HTTPS relay, GITHUB_TOKEN, or gh auth login to auto-send", true);
            }
            await refreshState();
          }),
        }));
      }
      actions.push(
        el("button", {
          type: "button",
          className: "btn sm",
          textContent: "Inspect",
          onClick: () => { pre.style.display = pre.style.display === "none" ? "block" : "none"; },
        }),
        el("button", {
          type: "button",
          className: "btn sm accent",
          textContent: "Attach",
          onClick: () => {
            if (crashSel) crashSel.value = c.id;
            const ti = document.getElementById("fb-title");
            if (ti && !ti.value.trim()) ti.value = `[Bug] ${c.errorType}: ${c.message.slice(0, 64)}`;
            safeAction(previewFeedbackPayload);
          },
        }),
        el("button", {
          type: "button",
          className: "btn sm danger",
          textContent: "Delete",
          onClick: () => safeAction(async () => {
            await apiPost("/api/support/crashes/delete", { id: c.id });
            await refreshState();
          }),
        })
      );
      crashList.appendChild(
        el("div", { className: "crash-row" }, [
          el("div", { className: "card-head", style: "margin-bottom:0;" }, [
            el("div", null, [
              el("strong", { textContent: `${c.errorType}: ${c.message}` }),
              el("div", { className: "count-mono", textContent: `${c.source}${c.tab ? " · #" + c.tab : ""}${c.fingerprint ? " · #" + c.fingerprint : ""} · ${c.createdAt}` }),
            ]),
            el("div", { className: "row-actions" }, actions),
          ]),
          pre,
        ])
      );
    });
  }

  // Probe gh availability lightly via preview helper once
  if (ghBtn && !ghBtn.dataset.checked) {
    ghBtn.dataset.checked = "1";
    apiPost("/api/support/feedback/preview", { kind: "bug", title: "probe", description: "", includeDiagnostics: false })
      .then(res => {
        if (res && res.bundle && res.bundle.ghAvailable) ghBtn.style.display = "inline-flex";
      })
      .catch(() => {});
  }
}

async function previewFeedbackPayload() {
  const res = await apiPost("/api/support/feedback/preview", {
    kind: document.getElementById("fb-kind").value,
    title: document.getElementById("fb-title").value.trim(),
    description: document.getElementById("fb-desc").value.trim(),
    crashId: document.getElementById("fb-crash-select").value,
    includeDiagnostics: document.getElementById("fb-include-diag").checked,
  });
  const b = res.bundle;
  document.getElementById("fb-preview-wrap").style.display = "block";
  document.getElementById("fb-preview-body").textContent = `Title: ${b.title}\nLabels: ${b.label}\nRepo: ${b.repo}\n\n${b.body}`;
  return b;
}

// ── STATIC EVENT WIRING ────────────────────────────────────────────────────

function wireStaticListeners() {
  document.querySelectorAll("#nav button").forEach(btn => btn.addEventListener("click", () => {
    if (btn.dataset.tab === "commands" && CURRENT_TAB === "commands" && ACTIVE_PKG_ID) {
      closePkgDetailPage(false);
    }
    switchTab(btn.dataset.tab);
  }));
  document.querySelectorAll("[data-studytab]").forEach(btn => btn.addEventListener("click", () => selectStudySubtab(btn.dataset.studytab)));
  document.querySelectorAll("[data-focus]").forEach(btn => btn.addEventListener("click", () => safeAction(() => focusAct(btn.dataset.focus))));

  document.getElementById("aside-focus-btn").addEventListener("click", () => safeAction(() => focusAct("toggle")));
  document.getElementById("aside-notes-btn").addEventListener("click", () => safeAction(() => apiPost("/api/open-obsidian", { path: "" })));
  document.getElementById("aside-feedback-btn")?.addEventListener("click", () => {
    switchTab("settings");
    setTimeout(() => {
      document.getElementById("support-card")?.scrollIntoView({ behavior: "smooth", block: "start" });
      document.getElementById("fb-title")?.focus();
    }, 80);
  });
  document.getElementById("btn-refresh-all").addEventListener("click", () => safeAction(refreshState));
  document.getElementById("btn-new-pathway-top").addEventListener("click", () => { switchTab("study"); showPathwayBuilder(true); });
  document.getElementById("btn-ov-open-study").addEventListener("click", () => switchTab("study"));
  document.getElementById("btn-ov-open-routine").addEventListener("click", () => switchTab("routine"));
  document.getElementById("btn-ov-open-agents").addEventListener("click", () => switchTab("agents"));
  document.getElementById("btn-ov-open-plugins")?.addEventListener("click", () => switchTab("plugins"));
  document.getElementById("btn-settings-open-plugins")?.addEventListener("click", ev => {
    ev.preventDefault();
    switchTab("plugins");
  });
  document.getElementById("btn-settings-focus-registry")?.addEventListener("click", () => {
    const adv = document.getElementById("settings-adv-paths");
    if (adv) adv.open = true;
    spotlightTarget("#set-plugin-registry");
  });
  document.getElementById("ov-focus-toggle").addEventListener("click", () => safeAction(() => focusAct("toggle")));

  let _logConfirmTimer = null;
  document.getElementById("btn-focus-log15").addEventListener("click", ev => safeAction(async () => {
    const btn = ev.currentTarget;
    if (btn.dataset.armed === "1") {
      btn.dataset.armed = "";
      btn.textContent = "Log 15m";
      clearTimeout(_logConfirmTimer);
      await focusAct("quickLog15");
      await refreshState();
      return;
    }
    btn.dataset.armed = "1";
    btn.textContent = "Confirm 15m";
    clearTimeout(_logConfirmTimer);
    _logConfirmTimer = setTimeout(() => { btn.dataset.armed = ""; btn.textContent = "Log 15m"; }, 3500);
  }));

  document.getElementById("btn-log-study").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/log-study", {
      topic: document.getElementById("log-topic").value.trim(),
      minutes: Number(document.getElementById("log-mins").value || 50),
    });
    document.getElementById("log-topic").value = "";
    showToast("Logged study block");
  }));

  document.getElementById("btn-toggle-builder").addEventListener("click", () => showPathwayBuilder());
  document.getElementById("btn-close-builder").addEventListener("click", () => showPathwayBuilder(false));
  document.getElementById("btn-pw-preview").addEventListener("click", () => safeAction(() => generatePathway(false, false)));
  document.getElementById("btn-pw-save-now").addEventListener("click", () => safeAction(() => generatePathway(true, false)));
  document.getElementById("btn-pw-local").addEventListener("click", () => safeAction(() => generatePathway(false, true)));
  document.getElementById("btn-pw-save-preview").addEventListener("click", () => safeAction(async () => {
    if (!PREVIEW_DRAFT) return;
    PREVIEW_DRAFT.title = document.getElementById("pw-preview-title").value.trim() || PREVIEW_DRAFT.title;
    PREVIEW_DRAFT.workspaceId = document.getElementById("pw-workspace").value;
    const res = await apiPost("/api/study/pathways/save", PREVIEW_DRAFT);
    PREVIEW_DRAFT = null;
    document.getElementById("pw-preview-box").style.display = "none";
    ACTIVE_PATHWAY_ID = res.pathway.id;
    showPathwayBuilder(false);
    showToast(`Saved "${res.pathway.title}"`);
    await refreshState();
  }));

  document.getElementById("btn-syl-expand").addEventListener("click", () => {
    const pw = activePathway();
    if (pw) { (pw.units || []).forEach(u => OPEN_UNITS.add(u.folder)); renderActivePathway(); }
  });
  document.getElementById("btn-syl-collapse").addEventListener("click", () => { OPEN_UNITS.clear(); renderActivePathway(); });
  document.getElementById("btn-reset-pathway").addEventListener("click", () => safeAction(async () => {
    const pw = activePathway();
    if (!pw || !confirm(`Reset all completion checkboxes in "${pw.title}"?`)) return;
    await apiPost("/api/study/pathway/reset", { pathwayId: pw.id });
    showToast("Pathway progress reset");
    await refreshState();
  }));
  document.getElementById("btn-del-pathway").addEventListener("click", () => safeAction(async () => {
    const pw = activePathway();
    if (!pw || !confirm(`Delete pathway "${pw.title}"?`)) return;
    await apiPost("/api/study/pathway/delete", { pathwayId: pw.id });
    ACTIVE_PATHWAY_ID = "";
    showToast("Pathway deleted");
    await refreshState();
  }));
  document.getElementById("syl-search").addEventListener("input", renderActivePathway);

  // `/` keyboard shortcut focuses Study filter OR Command search
  window.addEventListener("keydown", ev => {
    if (ev.key !== "/" || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    const tag = (document.activeElement && document.activeElement.tagName || "").toLowerCase();
    if (tag === "input" || tag === "textarea" || tag === "select") return;
    const studyTab = document.getElementById("tab-study");
    const cmdTab = document.getElementById("tab-commands");
    if (studyTab && studyTab.classList.contains("active")) {
      ev.preventDefault();
      document.getElementById("syl-search").focus();
    } else if (cmdTab && cmdTab.classList.contains("active")) {
      ev.preventDefault();
      if (ACTIVE_PKG_ID) closePkgDetailPage(false);
      document.getElementById("cmd-search").focus();
    }
  });

  const doTutor = mode => safeAction(async () => {
    const pw = activePathway();
    await apiPost("/api/tutor", {
      pathwayId: pw ? pw.id : "general-study",
      subject: document.getElementById("tut-subj").value,
      topics: document.getElementById("tut-topics").value.trim(),
      engine: document.getElementById("tut-engine").value,
      saveNote: document.getElementById("tut-note").checked,
      makeCanvas: document.getElementById("tut-canvas").checked,
      withPractice: document.getElementById("tut-practice").checked,
      mode,
    });
    showToast(mode === "background" ? "Tutor generation started" : "Launched tutor terminal");
    await refreshState();
  });
  document.getElementById("btn-tut-interactive").addEventListener("click", () => doTutor("interactive"));
  document.getElementById("btn-tut-bg").addEventListener("click", () => doTutor("background"));

  const doPyq = mode => safeAction(async () => {
    const pw = activePathway();
    await apiPost("/api/generate-pyq", {
      pathwayId: pw ? pw.id : "general-study",
      subject: document.getElementById("pyq-subj").value,
      topics: document.getElementById("pyq-topics").value.trim(),
      hard: Number(document.getElementById("pyq-hard").value || 0),
      medium: Number(document.getElementById("pyq-med").value || 0),
      low: Number(document.getElementById("pyq-low").value || 0),
      engine: document.getElementById("pyq-engine").value,
      mode,
    });
    showToast(mode === "background" ? "Quiz generation started" : "Launched interactive quiz");
    await refreshState();
  });
  document.getElementById("btn-pyq-interactive").addEventListener("click", () => doPyq("interactive"));
  document.getElementById("btn-pyq-bg").addEventListener("click", () => doPyq("background"));

  const doChecker = mode => safeAction(async () => {
    const pw = activePathway();
    const fEl = document.getElementById("chk-file");
    let fileName = "", fileBase64 = "";
    if (fEl.files && fEl.files[0]) {
      fileName = fEl.files[0].name;
      fileBase64 = await new Promise((resolve, reject) => {
        const r = new FileReader();
        r.onload = () => resolve(String(r.result || ""));
        r.onerror = reject;
        r.readAsDataURL(fEl.files[0]);
      });
    }
    await apiPost("/api/check-solution", {
      pathwayId: pw ? pw.id : "general-study",
      subject: document.getElementById("chk-subj").value,
      topic: document.getElementById("chk-topic").value.trim(),
      question: document.getElementById("chk-question").value.trim(),
      solutionText: document.getElementById("chk-sol").value.trim(),
      engine: document.getElementById("chk-engine").value,
      fileName,
      fileBase64,
      mode,
    });
    showToast(mode === "background" ? "Grading job started" : "Launched solution reviewer");
    await refreshState();
  });
  document.getElementById("btn-chk-interactive").addEventListener("click", () => doChecker("interactive"));
  document.getElementById("btn-chk-bg").addEventListener("click", () => doChecker("background"));

  document.getElementById("btn-rt-sprint").addEventListener("click", () => safeAction(async () => { await apiPost("/api/schedule/template", { name: "study_sprint" }); await loadSchedule(); }));
  document.getElementById("btn-rt-clean").addEventListener("click", () => safeAction(async () => { await apiPost("/api/schedule/template", { name: "clean_slate" }); await loadSchedule(); }));
  document.getElementById("btn-rt-parkall").addEventListener("click", () => safeAction(async () => { await apiPost("/api/schedule/day", { day: SCHED_DATA.selectedDay, action: "parkAll" }); await loadSchedule(); }));
  document.getElementById("btn-rt-restoreall").addEventListener("click", () => safeAction(async () => { await apiPost("/api/schedule/day", { day: SCHED_DATA.selectedDay, action: "restoreAll" }); await loadSchedule(); }));
  document.getElementById("btn-rt-add").addEventListener("click", () => safeAction(async () => {
    const rep = document.getElementById("rt-rep").value;
    await apiPost("/api/schedule/task", {
      action: "add",
      day: SELECTED_DAY,
      time: document.getElementById("rt-time").value.trim(),
      durationMinutes: Number(document.getElementById("rt-dur").value || 60),
      title: document.getElementById("rt-title").value.trim(),
      category: document.getElementById("rt-cat").value,
      isRepetitive: rep !== "once",
      repeatDays: rep === "daily" ? ["mon", "tue", "wed", "thu", "fri", "sat", "sun"] : (rep === "weekdays" ? ["mon", "tue", "wed", "thu", "fri"] : [SELECTED_DAY || "mon"]),
    });
    document.getElementById("rt-title").value = "";
    await loadSchedule();
  }));
  document.getElementById("btn-bulk-preview").addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/schedule/bulk", { action: "preview", text: document.getElementById("rt-bulk-text").value, defaultDay: SCHED_DATA.selectedDay });
    const prev = document.getElementById("rt-bulk-preview");
    clearNode(prev);
    res.drafts.forEach(d => {
      prev.appendChild(el("div", null, [
        `${d.isValid ? "ok" : "err"} `,
        el("span", { className: "count-mono", textContent: d.timeSlot || "" }),
        ` ${d.title || ""}`,
      ]));
    });
  }));
  document.getElementById("btn-bulk-commit").addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/schedule/bulk", { action: "commit", text: document.getElementById("rt-bulk-text").value, defaultDay: SCHED_DATA.selectedDay });
    document.getElementById("rt-bulk-text").value = "";
    document.getElementById("rt-bulk-preview").textContent = "";
    await loadSchedule();
    showToast(`Imported ${res.added} task(s)`);
  }));
  document.getElementById("btn-td-add").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/todos", {
      action: "add",
      title: document.getElementById("td-title").value,
      notes: document.getElementById("td-notes").value,
      pinned: document.getElementById("td-pin").checked,
    });
    document.getElementById("td-title").value = "";
    document.getElementById("td-notes").value = "";
    await loadSchedule();
  }));
  document.getElementById("btn-td-cleardone").addEventListener("click", () => safeAction(async () => { await apiPost("/api/todos", { action: "clearDone" }); await loadSchedule(); }));
  document.getElementById("btn-hb-add").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/habits", {
      action: "add",
      title: document.getElementById("hb-title").value,
      category: document.getElementById("hb-cat").value,
      targetDaysPerWeek: Number(document.getElementById("hb-target").value || 7),
    });
    document.getElementById("hb-title").value = "";
    await loadSchedule();
  }));
  document.getElementById("btn-rt-export").addEventListener("click", () => safeAction(async () => {
    const data = await apiGet("/api/schedule/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `hellsgate-schedule-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
  }));

  document.getElementById("btn-ws-add").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/workspaces", {
      name: document.getElementById("ws-name").value.trim(),
      rootPath: document.getElementById("ws-path").value.trim(),
      kind: document.getElementById("ws-kind").value,
      isDefault: document.getElementById("ws-default").checked,
    });
    document.getElementById("ws-name").value = "";
    document.getElementById("ws-path").value = "";
    showToast("Workspace registered");
    await refreshState();
  }));
  document.getElementById("btn-convert-raw").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/convert-raw", { vault: "all" });
    showToast("Raw inbox conversion started");
    await refreshState();
  }));
  document.getElementById("btn-polish-drafts").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/polish-drafts", {});
    showToast("Launched draft polish terminal");
  }));
  document.getElementById("preview-open-btn").addEventListener("click", () => safeAction(async () => {
    if (CURRENT_PREVIEW) await apiPost("/api/open-obsidian", { path: CURRENT_PREVIEW });
  }));
  document.getElementById("btn-preview-rendered").addEventListener("click", () => {
    PREVIEW_MODE = "rendered";
    renderActivePreviewBody();
  });
  document.getElementById("btn-preview-source").addEventListener("click", () => {
    PREVIEW_MODE = "source";
    renderActivePreviewBody();
  });
  document.getElementById("btn-preview-fullscreen").addEventListener("click", () => toggleVaultFullscreen());
  document.getElementById("btn-vault-sidebar-toggle").addEventListener("click", () => toggleVaultSidebar());
  document.getElementById("vault-search").addEventListener("input", renderVaultTree);
  document.querySelectorAll("#vault-cats [data-vcat]").forEach(btn => {
    btn.addEventListener("click", () => {
      VAULT_CAT = btn.dataset.vcat || "all";
      document.querySelectorAll("#vault-cats [data-vcat]").forEach(b => b.classList.toggle("active", b === btn));
      renderVaultTree();
    });
  });

  // Custom dark Launch directory dropdowns & modal browser
  document.getElementById("ov-cwd-btn").addEventListener("click", ev => {
    ev.stopPropagation();
    toggleCwdMenu("ov-cwd-menu", "ov-cwd-btn");
  });
  document.getElementById("agent-cwd-btn").addEventListener("click", ev => {
    ev.stopPropagation();
    toggleCwdMenu("agent-cwd-menu", "agent-cwd-btn");
  });
  document.addEventListener("click", ev => {
    if (!ev.target || !ev.target.closest || !ev.target.closest(".cwd-picker")) {
      closeCwdMenus();
    }
  });
  document.getElementById("btn-ov-browse-cwd").addEventListener("click", () => safeAction(() => openCwdModal()));
  document.getElementById("btn-agent-browse-cwd").addEventListener("click", () => safeAction(() => openCwdModal()));
  document.getElementById("btn-cwd-close").addEventListener("click", closeCwdModal);
  document.getElementById("cwd-modal").addEventListener("click", ev => {
    if (ev.target && ev.target.id === "cwd-modal") closeCwdModal();
  });
  document.getElementById("btn-cwd-up").addEventListener("click", () => {
    const p = document.getElementById("btn-cwd-up").dataset.parentPath;
    if (p) safeAction(() => browseCwdPath(p));
  });
  document.getElementById("btn-cwd-go").addEventListener("click", () => {
    safeAction(() => browseCwdPath(document.getElementById("cwd-modal-input").value.trim()));
  });
  document.getElementById("cwd-modal-input").addEventListener("keydown", ev => {
    if (ev.key === "Enter") {
      ev.preventDefault();
      safeAction(() => browseCwdPath(document.getElementById("cwd-modal-input").value.trim()));
    }
  });
  document.getElementById("cwd-show-hidden").addEventListener("change", () => safeAction(() => browseCwdPath(CWD_MODAL_DIR)));
  document.getElementById("btn-cwd-confirm").addEventListener("click", () => safeAction(async () => {
    const pending = PENDING_LAUNCH;
    const chosen = document.getElementById("cwd-modal-input").value.trim() || CWD_MODAL_DIR;
    await browseCwdPath(chosen);
    const askEvery = document.getElementById("cwd-ask-every-time") ? document.getElementById("cwd-ask-every-time").checked : true;
    const setRes = await apiPost("/api/settings", {
      launchCwd: CWD_MODAL_DIR === "~" ? "" : CWD_MODAL_DIR,
      askLaunchDirOnEveryLaunch: askEvery,
    });
    if (setRes && setRes.settings && STATE) {
      STATE.settings = setRes.settings;
      LAUNCH_CWD = setRes.settings.launchCwd || CWD_MODAL_DIR;
      populateLaunchCwdSelects();
    }
    closeCwdModal();
    if (pending && pending.kind === "platform") {
      await launchPlatformSession(pending.platformId, pending.accountName, true);
    } else if (pending && pending.kind === "agy") {
      await agyAction(pending.agyAction, pending.accountName, true);
    } else {
      showToast(`Launch folder set to ${CWD_MODAL_DIR}`);
      await refreshState();
    }
  }));

  // Vault Graph & Agent Activity controls
  document.getElementById("btn-vaults-view-reader").addEventListener("click", () => setVaultView("reader"));
  document.getElementById("btn-vaults-view-graph").addEventListener("click", () => setVaultView("graph"));
  document.getElementById("btn-graph-refresh").addEventListener("click", () => safeAction(loadVaultGraph));
  document.getElementById("graph-search").addEventListener("input", renderVaultGraph);
  document.getElementById("graph-ws-filter").addEventListener("change", renderVaultGraph);
  document.getElementById("graph-show-agents").addEventListener("change", renderVaultGraph);
  document.getElementById("graph-hide-orphans").addEventListener("change", renderVaultGraph);
  document.getElementById("btn-graph-reheat").addEventListener("click", () => reheatVaultGraph());
  document.getElementById("btn-graph-sidebar-toggle").addEventListener("click", () => toggleGraphSidebar());
  document.getElementById("btn-graph-fullscreen").addEventListener("click", () => toggleGraphFullscreen());
  document.getElementById("btn-graph-zoom-in").addEventListener("click", () => {
    GRAPH_TF.scale = Math.min(3.5, GRAPH_TF.scale * 1.25);
    applyGraphTransform();
  });
  document.getElementById("btn-graph-zoom-out").addEventListener("click", () => {
    GRAPH_TF.scale = Math.max(0.35, GRAPH_TF.scale * 0.8);
    applyGraphTransform();
  });
  document.getElementById("btn-graph-reset").addEventListener("click", () => {
    GRAPH_TF = { tx: 0, ty: 0, scale: 1 };
    GRAPH_SELECTED = null;
    GRAPH_HOVER = null;
    GRAPH_AGENT_FILTER = "all";
    document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(b => b.classList.toggle("active", b.dataset.gagent === "all"));
    if (GRAPH_DATA) computeGraphLayout(GRAPH_DATA, false);
    renderVaultGraph();
    renderGraphSidebars();
  });
  document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(btn => {
    btn.addEventListener("click", () => {
      GRAPH_AGENT_FILTER = btn.dataset.gagent || "all";
      document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(b => b.classList.toggle("active", b === btn));
      renderGraphSidebars();
    });
  });

  const graphSvg = document.getElementById("hg-graph-svg");
  if (graphSvg) {
    let panStart = null;
    graphSvg.addEventListener("mousedown", ev => {
      if (ev.target && ev.target.closest && ev.target.closest(".hg-node")) return;
      panStart = { lastX: ev.clientX, lastY: ev.clientY, startX: ev.clientX, startY: ev.clientY };
      graphSvg.classList.add("dragging");
    });
    window.addEventListener("mousemove", ev => {
      if (GRAPH_DRAG) {
        const pos = GRAPH_POS.get(GRAPH_DRAG.id);
        if (pos) {
          if (Math.hypot(ev.clientX - GRAPH_DRAG.startX, ev.clientY - GRAPH_DRAG.startY) >= 4) {
            GRAPH_DRAG.moved = true;
          }
          const world = svgWorldCoords(graphSvg, ev.clientX, ev.clientY);
          pos.fx = Math.max(36, Math.min(924, world.x + GRAPH_DRAG.offsetX));
          pos.fy = Math.max(36, Math.min(584, world.y + GRAPH_DRAG.offsetY));
          pos.x = pos.fx;
          pos.y = pos.fy;
          GRAPH_ALPHA = Math.max(GRAPH_ALPHA, 0.55);
          startGraphLoop();
          syncGraphGeometryToSvg();
        }
        return;
      }
      if (!panStart) return;
      const rect = graphSvg.getBoundingClientRect();
      const sx = rect.width ? (960 / rect.width) : 1;
      const sy = rect.height ? (620 / rect.height) : 1;
      GRAPH_TF.tx += (ev.clientX - panStart.lastX) * sx;
      GRAPH_TF.ty += (ev.clientY - panStart.lastY) * sy;
      panStart.lastX = ev.clientX;
      panStart.lastY = ev.clientY;
      applyGraphTransform();
    });
    window.addEventListener("mouseup", ev => {
      if (GRAPH_DRAG) {
        const drag = GRAPH_DRAG;
        GRAPH_DRAG = null;
        const pos = GRAPH_POS.get(drag.id);
        if (pos) {
          pos.fx = null;
          pos.fy = null;
        }
        if (!drag.moved) {
          const clickedEntry = GRAPH_NODE_ELS.get(drag.id);
          GRAPH_SELECTED = GRAPH_SELECTED === drag.id ? null : drag.id;
          if (clickedEntry && clickedEntry.node.kind === "agent" && GRAPH_SELECTED === drag.id && clickedEntry.node.agent) {
            GRAPH_AGENT_FILTER = clickedEntry.node.agent;
            document.querySelectorAll("#graph-agent-filter [data-gagent]").forEach(b => b.classList.toggle("active", b.dataset.gagent === GRAPH_AGENT_FILTER));
            renderGraphSidebars();
          }
          renderGraphInspector();
        }
        updateGraphHighlight();
        return;
      }
      if (!panStart) return;
      const p = panStart;
      panStart = null;
      graphSvg.classList.remove("dragging");
      if (Math.hypot(ev.clientX - p.startX, ev.clientY - p.startY) < 4 && GRAPH_SELECTED) {
        GRAPH_SELECTED = null;
        updateGraphHighlight();
        renderGraphInspector();
      }
    });
    graphSvg.addEventListener("wheel", ev => {
      ev.preventDefault();
      const factor = ev.deltaY < 0 ? 1.12 : 0.89;
      GRAPH_TF.scale = Math.max(0.35, Math.min(3.5, GRAPH_TF.scale * factor));
      applyGraphTransform();
    }, { passive: false });
  }

  document.getElementById("btn-agy-refresh").addEventListener("click", () => safeAction(() => loadAgy(true)));
  document.getElementById("btn-cp-add").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/platforms/custom", {
      id: document.getElementById("cp-id").value.trim(),
      label: document.getElementById("cp-label").value.trim(),
      binaryName: document.getElementById("cp-bin").value.trim(),
    });
    document.getElementById("cp-id").value = "";
    document.getElementById("cp-label").value = "";
    document.getElementById("cp-bin").value = "";
    showToast("Custom CLI platform added");
    await refreshState();
  }));

  document.getElementById("ek-provider").addEventListener("change", () => {
    const prov = document.getElementById("ek-provider").value;
    const info = STATE && STATE.providers && STATE.providers[prov];
    if (info) {
      document.getElementById("ek-model").value = info.default_model || "";
      document.getElementById("ek-url").value = prov === "openai-compatible" ? "" : (info.base_url || "");
    }
  });
  document.getElementById("btn-ek-save").addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/keys", {
      label: document.getElementById("ek-label").value.trim(),
      provider: document.getElementById("ek-provider").value,
      secret: document.getElementById("ek-secret").value,
      defaultModel: document.getElementById("ek-model").value.trim(),
      baseUrl: document.getElementById("ek-url").value.trim(),
    });
    document.getElementById("ek-label").value = "";
    document.getElementById("ek-secret").value = "";
    showToast("External API key stored");
    await refreshState();
  }));

  document.getElementById("btn-save-settings").addEventListener("click", () => safeAction(async () => {
    const prevShare = Boolean(STATE && STATE.settings && STATE.settings.shareAgentHistory);
    const nextShare = Boolean(document.getElementById("set-share-history")?.checked);
    const gateIntro = Boolean(document.getElementById("set-gate-intro")?.checked);
    const askLaunch = Boolean(document.getElementById("set-ask-launch-dir")?.checked);
    const remTab = Boolean(document.getElementById("set-remember-tab")?.checked);
    const payload = {
      host: document.getElementById("set-host").value.trim(),
      port: Number(document.getElementById("set-port").value || 8765),
      webappIsolatedProfile: document.getElementById("set-webapp-isolated") ? document.getElementById("set-webapp-isolated").checked : true,
      windowsOpenOnLogon: document.getElementById("set-windows-open-on-logon") ? document.getElementById("set-windows-open-on-logon").checked : true,
      autoUpdateEnabled: document.getElementById("set-auto-update") ? document.getElementById("set-auto-update").checked : true,
      browserProfile: document.getElementById("set-browser").value.trim(),
      preferredTerminal: document.getElementById("set-term").value.trim() || "auto",
      askLaunchDirOnEveryLaunch: askLaunch,
      gateIntroEnabled: gateIntro,
      syncPathwaysToMarkdown: document.getElementById("set-sync-md").checked,
      obsidianMode: Boolean(document.getElementById("set-obsidian-mode")?.checked),
      rememberLastTab: remTab,
      crashCollectionEnabled: document.getElementById("set-crash-collect").checked,
      autoSubmitCrashReports: document.getElementById("set-crash-autosubmit") ? document.getElementById("set-crash-autosubmit").checked : true,
    };
    const tBin = document.getElementById("set-transcribe-bin")?.value.trim();
    const iBin = document.getElementById("set-ingest-bin")?.value.trim();
    const iEnv = document.getElementById("set-ingest-env")?.value.trim();
    const pReg = document.getElementById("set-plugin-registry")?.value.trim();
    const cRelay = document.getElementById("set-crash-relay")?.value.trim();
    const qIvRaw = document.getElementById("set-auto-quota-interval")?.value.trim();
    payload.autoQuotaReclaimOnReset = Boolean(document.getElementById("set-auto-quota-reclaim")?.checked);
    if (qIvRaw) {
      const parsedIv = Number(qIvRaw);
      if (Number.isFinite(parsedIv)) payload.autoQuotaCheckIntervalSec = Math.max(30, Math.round(parsedIv));
    }
    const winHkEl = document.getElementById("set-windows-hotkey");
    if (winHkEl) payload.windowsHotkey = winHkEl.value.trim();
    const updChEl = document.getElementById("set-update-channel");
    if (updChEl) payload.updateChannel = updChEl.value;
    const updIvRaw = document.getElementById("set-update-interval")?.value.trim();
    if (updIvRaw) {
      const parsedUpdIv = Number(updIvRaw);
      if (Number.isFinite(parsedUpdIv)) payload.updateCheckIntervalHours = Math.max(1, Math.min(168, Math.round(parsedUpdIv)));
    }
    if (tBin) payload.localTranscribeBin = tBin;
    if (iBin) payload.obsidianIngestBin = iBin;
    if (iEnv) payload.legacyIngestEnv = iEnv;
    if (pReg !== undefined) payload.pluginRegistryUrl = pReg;
    if (cRelay !== undefined) payload.crashRelayUrl = cRelay;

    await apiPost("/api/settings", payload);
    try {
      localStorage.setItem("hg_gate_intro", gateIntro ? "1" : "0");
    } catch (e) {}
    if (prevShare !== nextShare) {
      await toggleSharedHistory(nextShare);
    } else {
      await refreshState();
    }
    showToast("Settings saved");
  }));

  document.getElementById("btn-check-update")?.addEventListener("click", () => safeAction(async () => {
    const ch = document.getElementById("set-update-channel")?.value || "stable";
    const info = await apiPost("/api/update/check", { channel: ch });
    const line = document.getElementById("update-status-text");
    if (line) line.textContent = formatUpdateStatus(info);
    showToast(info.updateAvailable ? "Update available" : (info.isEditable ? "Skipped (dev checkout)" : `Status: ${info.status}`));
  }));

  document.getElementById("btn-apply-update")?.addEventListener("click", () => safeAction(async () => {
    const ch = document.getElementById("set-update-channel")?.value || "stable";
    const res = await apiPost("/api/update/apply", { channel: ch });
    if (res.started) {
      showToast("Update started in background — restarting shortly");
    } else if (res.status === "up-to-date") {
      showToast("Already up to date");
    } else {
      showToast(res.error || `Update status: ${res.status}`);
    }
    await refreshUpdateStatusLine();
  }));

  // Add Account Modal listeners
  document.getElementById("btn-acct-close")?.addEventListener("click", closeAddAccountModal);
  document.getElementById("acct-modal")?.addEventListener("click", ev => {
    if (ev.target && ev.target.id === "acct-modal") closeAddAccountModal();
  });
  document.querySelectorAll('#acct-modal input[name="acct-mode"]').forEach(r => r.addEventListener("change", syncAccountModalModeUI));
  document.getElementById("btn-acct-refresh")?.addEventListener("click", () => safeAction(async () => {
    await loadAgy(true);
    await refreshState();
    showToast("Accounts refreshed");
  }));
  document.getElementById("btn-acct-submit")?.addEventListener("click", () => safeAction(async () => {
    const mod = document.getElementById("acct-modal");
    const mode = (mod.querySelector('input[name="acct-mode"]:checked') || {}).value || "auth";
    const name = document.getElementById("acct-modal-name").value.trim();
    const accountEmail = document.getElementById("acct-modal-email").value.trim();
    const noBrowser = document.getElementById("acct-modal-nobrowser").checked;
    const cwd = getActiveLaunchCwd();
    const res = await apiPost("/api/platforms/profile", {
      platformId: ACCT_MODAL_PLAT,
      name,
      accountEmail,
      mode,
      noBrowser,
      cwd,
    });
    if (mode === "auth") {
      document.getElementById("acct-modal-status").textContent =
        `Terminal opened (${res.terminal}). Finish Google/CLI login there, then click Refresh accounts.`;
      document.getElementById("btn-acct-refresh").style.display = "inline-flex";
      showToast(`Sign-in launched for '${name}' via ${res.terminal}`);
      await refreshState();
    } else {
      closeAddAccountModal();
      showToast(mode === "import" ? `Imported active login into '${name}'` : `Created profile '${name}'`);
      await refreshState();
    }
  }));

  // Command & Package Dictionary listeners
  document.querySelectorAll("#cmd-view-seg [data-cmdview]").forEach(btn => {
    btn.addEventListener("click", () => {
      ACTIVE_PKG_ID = null;
      PKG_STAGE_FILTER = "all";
      PKG_SHOW_ALL_OS = false;
      CMD_VIEW = btn.dataset.cmdview || "commands";
      CMD_CAT = "all";
      renderCommandsTab();
    });
  });
  document.getElementById("btn-pkg-installed-only")?.addEventListener("click", ev => {
    PKG_INSTALLED_ONLY = !PKG_INSTALLED_ONLY;
    ev.currentTarget.classList.toggle("accent", PKG_INSTALLED_ONLY);
    ev.currentTarget.setAttribute("aria-pressed", String(PKG_INSTALLED_ONLY));
    renderCommandsTab();
  });
  document.getElementById("btn-pkg-close")?.addEventListener("click", closePkgModal);
  document.getElementById("pkg-modal")?.addEventListener("click", ev => {
    if (ev.target && ev.target.id === "pkg-modal") closePkgModal();
  });
  document.getElementById("btn-pkg-fav")?.addEventListener("click", () => safeAction(async () => {
    if (!ACTIVE_PKG_ID) return;
    await apiPost("/api/commands/favorite", { id: ACTIVE_PKG_ID });
    await refreshState();
  }));
  document.getElementById("cmd-os-select")?.addEventListener("change", ev => {
    CMD_OS = ev.currentTarget.value || "auto";
    renderCommandsTab();
  });
  document.getElementById("cmd-search")?.addEventListener("input", renderCommandsTab);
  document.getElementById("cmd-risk-filter")?.addEventListener("change", renderCommandsTab);
  document.getElementById("btn-cmd-favs")?.addEventListener("click", ev => {
    CMD_FAVS = !CMD_FAVS;
    ev.currentTarget.classList.toggle("accent", CMD_FAVS);
    ev.currentTarget.setAttribute("aria-pressed", String(CMD_FAVS));
    renderCommandsTab();
  });
  document.getElementById("btn-cmd-toggle-add")?.addEventListener("click", () => {
    const c = document.getElementById("cmd-add-card");
    if (c) c.style.display = c.style.display === "none" ? "block" : "none";
  });
  document.getElementById("btn-cmd-close-add")?.addEventListener("click", () => {
    const c = document.getElementById("cmd-add-card");
    if (c) c.style.display = "none";
  });
  document.getElementById("btn-cmd-save")?.addEventListener("click", () => safeAction(async () => {
    await apiPost("/api/commands", {
      title: document.getElementById("cmd-add-title").value.trim(),
      category: document.getElementById("cmd-add-cat").value.trim(),
      risk: document.getElementById("cmd-add-risk").value,
      summary: document.getElementById("cmd-add-summary").value.trim(),
      linux: document.getElementById("cmd-add-linux").value.trim(),
      macos: document.getElementById("cmd-add-macos").value.trim(),
      windowsPs: document.getElementById("cmd-add-winps").value.trim(),
      windowsCmd: document.getElementById("cmd-add-wincmd").value.trim(),
      tags: document.getElementById("cmd-add-tags").value.trim(),
      notes: document.getElementById("cmd-add-notes").value.trim(),
    });
    ["cmd-add-title", "cmd-add-summary", "cmd-add-linux", "cmd-add-macos", "cmd-add-winps", "cmd-add-wincmd", "cmd-add-tags", "cmd-add-notes"].forEach(id => {
      const f = document.getElementById(id);
      if (f) f.value = "";
    });
    document.getElementById("cmd-add-card").style.display = "none";
    showToast("Saved custom command");
    await refreshState();
  }));

  // Plugin SDK, Store & Add Modal listeners
  document.getElementById("btn-plg-tab-store")?.addEventListener("click", () => setPluginTab("store"));
  document.getElementById("btn-plg-tab-inst")?.addEventListener("click", () => setPluginTab("inst"));
  document.getElementById("btn-plg-tab-sdk")?.addEventListener("click", () => setPluginTab("sdk"));
  document.getElementById("btn-plg-add")?.addEventListener("click", () => openAddPluginModal());
  document.getElementById("btn-plg-close")?.addEventListener("click", closeAddPluginModal);
  document.getElementById("plg-modal")?.addEventListener("click", ev => {
    if (ev.target && ev.target.id === "plg-modal") closeAddPluginModal();
  });
  document.getElementById("plg-store-search")?.addEventListener("input", renderPluginsSection);
  document.getElementById("btn-plg-store-refresh")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiGet("/api/plugins/store?refresh=1");
    PLUGIN_STORE_OVERRIDE = res;
    if (STATE) STATE.pluginStore = res;
    renderPluginsSection();
    showToast(res.warning ? res.warning : `Refreshed store catalog (${(res.items || []).length} plugins)`);
  }));
  document.getElementById("btn-plg-install-submit")?.addEventListener("click", () => safeAction(async () => {
    const src = document.getElementById("plg-install-src").value.trim();
    const sub = document.getElementById("plg-install-subdir").value.trim();
    const ow = Boolean(document.getElementById("plg-install-overwrite").checked);
    const st = document.getElementById("plg-modal-status");
    if (st) st.textContent = "Validating & sandbox-probing...";
    try {
      const res = await apiPost("/api/plugins/install", { source: src, subdir: sub, overwrite: ow });
      if (res.pluginStore) PLUGIN_STORE_OVERRIDE = res.pluginStore;
      closeAddPluginModal();
      PLUGIN_TAB = "inst";
      showToast(`Installed '${res.plugin.id}' — review & click Trust & enable`);
      await refreshState();
    } catch (err) {
      if (st) st.textContent = String(err.message || err);
      throw err;
    }
  }));
  document.getElementById("btn-plg-init")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/plugins/init", {
      pluginId: document.getElementById("plg-init-id").value.trim(),
      name: document.getElementById("plg-init-name").value.trim(),
      author: document.getElementById("plg-init-author").value.trim(),
    });
    document.getElementById("plg-init-id").value = "";
    document.getElementById("plg-init-name").value = "";
    PLUGIN_TAB = "inst";
    showToast(`Scaffolded starter plugin at ${res.path}`);
    await refreshState();
  }));

  document.getElementById("btn-skills-sync")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/skills/install", { target: "auto", force: false });
    showToast(`Synced ${res.installed} skill package(s) across detected agents`);
    await refreshState();
  }));
  document.getElementById("btn-skills-force")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/skills/install", { target: "auto", force: true });
    showToast(`Force-refreshed ${res.installed} skill package(s)`);
    await refreshState();
  }));

  // Support & GitHub Feedback listeners
  document.getElementById("btn-fb-preview")?.addEventListener("click", () => safeAction(previewFeedbackPayload));
  document.getElementById("btn-fb-github")?.addEventListener("click", () => safeAction(async () => {
    const b = await previewFeedbackPayload();
    if (b && b.githubUrl && b.githubUrl.startsWith("https://github.com/")) {
      window.open(b.githubUrl, "_blank", "noopener,noreferrer");
    }
  }));
  document.getElementById("btn-fb-gh")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/support/feedback/submit", {
      kind: document.getElementById("fb-kind").value,
      title: document.getElementById("fb-title").value.trim(),
      description: document.getElementById("fb-desc").value.trim(),
      crashId: document.getElementById("fb-crash-select").value,
      includeDiagnostics: document.getElementById("fb-include-diag").checked,
    });
    showToast(`Created GitHub issue: ${res.issueUrl}`);
    await refreshState();
  }));
  document.getElementById("btn-fb-copy")?.addEventListener("click", () => safeAction(async () => {
    const b = await previewFeedbackPayload();
    await copyCmdText(`# ${b.title}\n\n${b.body}`, "sanitized report");
  }));
  document.getElementById("btn-open-terms")?.addEventListener("click", () => openTermsModal(true));
  document.getElementById("btn-footer-terms")?.addEventListener("click", () => openTermsModal(true));
  document.getElementById("btn-terms-close")?.addEventListener("click", () => closeTermsModal(false));
  document.getElementById("terms-modal")?.addEventListener("click", ev => {
    if (ev.target && ev.target.id === "terms-modal") closeTermsModal(false);
  });
  document.getElementById("btn-terms-accept")?.addEventListener("click", () => safeAction(async () => {
    const enabled = document.getElementById("terms-modal-crash-chk")
      ? document.getElementById("terms-modal-crash-chk").checked
      : true;
    const res = await apiPost("/api/terms/accept", {
      crashCollectionEnabled: enabled,
      autoSubmitCrashReports: enabled,
    });
    if (STATE && res) {
      if (res.settings) STATE.settings = res.settings;
      if (res.terms) STATE.terms = res.terms;
    }
    closeTermsModal(true);
    showToast(enabled ? "Terms accepted — anonymous crash reporting active" : "Terms accepted — crash reporting disabled");
    await refreshState();
  }));

  document.getElementById("btn-crash-retry-all")?.addEventListener("click", () => safeAction(async () => {
    const res = await apiPost("/api/support/crashes/retry", { force: true });
    const r = res.result || {};
    if (!r.processed) {
      showToast("No pending local crash traces to sync");
    } else if ((r.submitted || 0) + (r.duplicate || 0) > 0) {
      showToast(`Synced ${r.submitted || 0} new / ${r.duplicate || 0} existing crash report(s) to GitHub`);
    } else {
      showToast("No relay URL, GITHUB_TOKEN, or authenticated gh CLI found — reports remain scrubbed locally", true);
    }
    await refreshState();
  }));
  document.getElementById("btn-crash-clear")?.addEventListener("click", () => safeAction(async () => {
    if (!confirm("Delete all locally stored sanitized crash traces?")) return;
    await apiPost("/api/support/crashes/clear", {});
    showToast("Cleared crash log");
    await refreshState();
  }));

  // Global client-side scrubbed error capture (fails silently if crashCollectionEnabled=false)
  let _reportingClientErr = false;
  window.addEventListener("error", ev => {
    if (_reportingClientErr || !STATE || !STATE.settings || STATE.settings.crashCollectionEnabled === false) return;
    _reportingClientErr = true;
    apiPost("/api/support/crashes", {
      source: "frontend",
      errorType: (ev.error && ev.error.name) || "WindowError",
      message: ev.message || "Unhandled script error",
      stack: (ev.error && ev.error.stack) || `${ev.filename || ""}:${ev.lineno || 0}`,
      tab: CURRENT_TAB,
    }).catch(() => {}).finally(() => { _reportingClientErr = false; });
  });
  window.addEventListener("unhandledrejection", ev => {
    if (_reportingClientErr || !STATE || !STATE.settings || STATE.settings.crashCollectionEnabled === false) return;
    const r = ev.reason;
    const msg = (r && r.message) ? r.message : String(r || "Unhandled rejection");
    if (/Failed to fetch|NetworkError/i.test(msg)) return;
    _reportingClientErr = true;
    apiPost("/api/support/crashes", {
      source: "frontend",
      errorType: (r && r.name) || "UnhandledRejection",
      message: msg,
      stack: (r && r.stack) || "",
      tab: CURRENT_TAB,
    }).catch(() => {}).finally(() => { _reportingClientErr = false; });
  });

  const veil = document.getElementById("gate-veil");
  if (veil) veil.addEventListener("click", skipGateIntro);
  window.addEventListener("keydown", ev => {
    if (document.documentElement.classList.contains("hg-gate-boot") && (ev.key === "Escape" || ev.key === " " || ev.key === "Enter")) {
      ev.preventDefault();
      skipGateIntro();
    } else if (ev.key === "Escape") {
      const cwdMod = document.getElementById("cwd-modal");
      const acctMod = document.getElementById("acct-modal");
      const pkgMod = document.getElementById("pkg-modal");
      const plgMod = document.getElementById("plg-modal");
      const termsMod = document.getElementById("terms-modal");
      if (termsMod && termsMod.style.display !== "none") {
        ev.preventDefault();
        closeTermsModal(false);
      } else if (plgMod && plgMod.style.display !== "none") {
        ev.preventDefault();
        closeAddPluginModal();
      } else if (pkgMod && pkgMod.style.display !== "none") {
        ev.preventDefault();
        closePkgModal();
      } else if (CURRENT_TAB === "commands" && ACTIVE_PKG_ID) {
        ev.preventDefault();
        closePkgDetailPage(true);
      } else if (acctMod && acctMod.style.display !== "none") {
        ev.preventDefault();
        closeAddAccountModal();
      } else if (cwdMod && cwdMod.style.display !== "none") {
        ev.preventDefault();
        closeCwdModal();
      } else if (PREVIEW_FS) {
        ev.preventDefault();
        toggleVaultFullscreen(false);
      } else if (GRAPH_FS) {
        ev.preventDefault();
        toggleGraphFullscreen(false);
      } else {
        closeCwdMenus();
      }
    }
  });
  const replayNavBtn = document.getElementById("btn-replay-gate");
  if (replayNavBtn) replayNavBtn.addEventListener("click", () => runGateIntro(true));
  const replaySetBtn = document.getElementById("btn-replay-threshold");
  if (replaySetBtn) replaySetBtn.addEventListener("click", () => runGateIntro(true));

  const guideToggleBtn = document.getElementById("btn-toggle-guide");
  if (guideToggleBtn) {
    guideToggleBtn.addEventListener("click", () => safeAction(() => {
      const hidden = getDismissedGuides().includes(CURRENT_TAB);
      return setGuideDismissed(CURRENT_TAB, !hidden);
    }));
  }
  const resetGuidesBtn = document.getElementById("btn-reset-guides");
  if (resetGuidesBtn) {
    resetGuidesBtn.addEventListener("click", () => safeAction(async () => {
      const res = await apiPost("/api/settings", { dismissedGuides: [] });
      if (res && res.settings && STATE) STATE.settings = res.settings;
      renderPageGuide();
      showToast("All Get Started guides restored");
    }));
  }
  const hideGuidesBtn = document.getElementById("btn-hide-guides");
  if (hideGuidesBtn) {
    hideGuidesBtn.addEventListener("click", () => safeAction(async () => {
      const res = await apiPost("/api/settings", {
        dismissedGuides: [...GUIDE_TAB_ORDER],
      });
      if (res && res.settings && STATE) STATE.settings = res.settings;
      renderPageGuide();
      showToast("All Get Started guides hidden");
    }));
  }
}

initChronoTicks();
wireStaticListeners();
runGateIntro(false);

if (location.hash && location.hash.length > 1) {
  switchTab(location.hash.slice(1), false);
}
window.addEventListener("hashchange", () => {
  if (location.hash && location.hash.length > 1) switchTab(location.hash.slice(1), false);
});

safeAction(refreshState);
safeAction(loadSchedule);

setInterval(() => {
  if (STATE && STATE.jobs && STATE.jobs.some(j => j.status === "running")) {
    apiGet("/api/state").then(next => {
      const wasRunning = STATE.jobs.some(j => j.status === "running");
      const stillRunning = (next.jobs || []).some(j => j.status === "running");
      STATE.jobs = next.jobs || [];
      renderJobsBox(STATE.jobs);
      if (wasRunning && !stillRunning) {
        STATE = next;
        renderAll();
      }
    }).catch(() => {});
  }
}, 2500);

setInterval(() => {
  apiGet("/api/focus").then(renderFocusUI).catch(() => {});
}, 1000);

setInterval(() => {
  if (CURRENT_TAB === "vaults" && VAULT_VIEW === "graph" && !GRAPH_DRAG) {
    loadVaultGraph(true).catch(() => {});
  }
}, 10000);

setInterval(() => {
  if (CURRENT_TAB === "agents") {
    syncLiveNextResetPill();
  }
}, 15000);

setInterval(() => {
  if (STATE && STATE.activeTheme && !document.hidden) {
    refreshPluginTheme(true).catch(() => {});
  }
}, 20000);

window.addEventListener("focus", () => {
  if (STATE && STATE.activeTheme && Date.now() - _lastThemeRefreshAt > 10000) {
    refreshPluginTheme(true).catch(() => {});
  }
});
