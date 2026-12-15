const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
}

const urlParams = new URLSearchParams(window.location.search);
const TARGET_OWNER = urlParams.get("owner");
const INITIAL_TAB = urlParams.get("tab");

let state = {
  me: null,
  zoom: 1,
  soundOn: false,
  audioCtx: null,
  audioTimer: null,
  quizName: "",
  selectedBuiltInIds: [],
  customQuestions: [],
  finalQuestions: [],
  answerStep: 0,
  playOwner: null,
  playStep: 0,
  playAnswers: [],
};

const appEl = document.getElementById("app");
const modalBackdrop = document.getElementById("modal-backdrop");
const modalContent = document.getElementById("modal-content");
const toastEl = document.getElementById("toast");

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  setTimeout(() => toastEl.classList.add("hidden"), 2500);
}

function authHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (tg && tg.initData) {
    headers["X-Telegram-Init-Data"] = tg.initData;
  } else {
    headers["X-Dev-User-Id"] = localStorage.getItem("archa_dev_id") || "999001";
  }
  return headers;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    ...opts,
    headers: { ...authHeaders(), ...(opts.headers || {}) },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Xatolik" }));
    throw new Error(err.detail || "Xatolik yuz berdi");
  }
  return res.json();
}

function escapeHtml(str) {
  return String(str || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

// Snowfall canvas
(function initSnow() {
  const canvas = document.getElementById("snow-canvas");
  const ctx = canvas.getContext("2d");
  let w, h, flakes;
  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    flakes = Array.from({ length: 55 }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: Math.random() * 2.4 + 0.8,
      s: Math.random() * 0.8 + 0.3,
    }));
  }
  function draw() {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "rgba(255,255,255,0.72)";
    ctx.beginPath();
    for (const f of flakes) {
      ctx.moveTo(f.x, f.y);
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      f.y += f.s;
      f.x += Math.sin(f.y * 0.01) * 0.3;
      if (f.y > h) { f.y = -5; f.x = Math.random() * w; }
    }
    ctx.fill();
    requestAnimationFrame(draw);
  }
  window.addEventListener("resize", resize);
  resize();
  draw();
})();

// Gentle Web Audio festive chime
document.getElementById("btn-sound").addEventListener("click", () => {
  state.soundOn = !state.soundOn;
  document.getElementById("btn-sound").textContent = state.soundOn ? "🔊" : "🔇";
  if (state.soundOn) {
    if (!state.audioCtx) state.audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const notes = [659, 659, 659, 659, 659, 659, 659, 784, 523, 587, 659];
    let idx = 0;
    state.audioTimer = setInterval(() => {
      if (!state.soundOn) return;
      const osc = state.audioCtx.createOscillator();
      const gain = state.audioCtx.createGain();
      osc.type = "sine";
      osc.frequency.value = notes[idx % notes.length];
      gain.gain.setValueAtTime(0.03, state.audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, state.audioCtx.currentTime + 0.35);
      osc.connect(gain);
      gain.connect(state.audioCtx.destination);
      osc.start();
      osc.stop(state.audioCtx.currentTime + 0.35);
      idx++;
    }, 450);
  } else if (state.audioTimer) {
    clearInterval(state.audioTimer);
  }
});

// Score-based ornament placement: highest scores near the top, lower scores near the bottom!
function buildTreeSVG(themeId, ornaments = [], themesList = []) {
  const theme = themesList.find((t) => t.id === themeId) || { colors: ["#1e7a48", "#155d36", "#0f4628"] };
  const [c1, c2, c3] = theme.colors;

  const topSlots = [{ x: 130, y: 74 }, { x: 112, y: 98 }, { x: 148, y: 98 }];
  const midSlots = [{ x: 96, y: 134 }, { x: 130, y: 138 }, { x: 164, y: 134 }, { x: 112, y: 162 }, { x: 148, y: 162 }];
  const lowSlots = [{ x: 76, y: 196 }, { x: 108, y: 204 }, { x: 142, y: 204 }, { x: 178, y: 196 }];

  const sorted = [...ornaments].sort((a, b) => b.score - a.score);
  const usedTop = [], usedMid = [], usedLow = [];
  const placed = [];

  for (const o of sorted) {
    let slot = null;
    if (o.score >= 8 && usedTop.length < topSlots.length) {
      slot = topSlots[usedTop.length]; usedTop.push(slot);
    } else if (o.score >= 4 && usedMid.length < midSlots.length) {
      slot = midSlots[usedMid.length]; usedMid.push(slot);
    } else if (usedLow.length < lowSlots.length) {
      slot = lowSlots[usedLow.length]; usedLow.push(slot);
    } else if (usedMid.length < midSlots.length) {
      slot = midSlots[usedMid.length]; usedMid.push(slot);
    } else if (usedTop.length < topSlots.length) {
      slot = topSlots[usedTop.length]; usedTop.push(slot);
    }
    if (slot) placed.push({ o, slot });
  }

  const ornamentsSvg = placed.map(({ o, slot }) => {
    const nick = (o.player_nick || o.player_name || "Do'st").slice(0, 12);
    const initial = nick.replace("@", "")[0]?.toUpperCase() || "D";
    const col = o.ornament_color || "#e63946";
    return `
      <g onclick="showToast('${escapeHtml(nick)}: ${o.score}/11 ball')" style="cursor:pointer">
        <line x1="${slot.x}" y1="${slot.y - 16}" x2="${slot.x}" y2="${slot.y - 10}" stroke="#ffd166" stroke-width="1.5"/>
        <circle cx="${slot.x}" cy="${slot.y}" r="11" fill="${col}" stroke="#fff" stroke-width="1.6"/>
        <text x="${slot.x}" y="${slot.y + 3.5}" text-anchor="middle" fill="#fff" font-size="9.5" font-weight="bold">${escapeHtml(initial)}</text>
        <rect x="${slot.x - 24}" y="${slot.y + 12}" width="48" height="13" rx="6" fill="rgba(9,30,38,0.88)" stroke="rgba(255,255,255,0.28)" stroke-width="0.8"/>
        <text x="${slot.x}" y="${slot.y + 21}" text-anchor="middle" fill="#fff" font-size="8" font-weight="600">${escapeHtml(nick)}</text>
      </g>
    `;
  }).join("");

  const lights = [
    [130, 62, "#ffd166"], [118, 114, "#ff595e"], [142, 114, "#8ac926"],
    [90, 154, "#1982c4"], [130, 152, "#ffd166"], [170, 154, "#ff595e"],
    [66, 212, "#8ac926"], [126, 214, "#ffca3a"], [190, 212, "#1982c4"],
  ].map(([x, y, col], i) => `<circle class="garland-light" style="animation-delay:${i * 0.2}s" cx="${x}" cy="${y}" r="3.4" fill="${col}"/>`).join("");

  return `
    <svg width="260" height="285" viewBox="0 0 260 285" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="starGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="#fff4b8" stop-opacity="1"/>
          <stop offset="100%" stop-color="#ffd166" stop-opacity="0"/>
        </radialGradient>
      </defs>
      <circle cx="130" cy="26" r="24" fill="url(#starGlow)"/>
      <polygon points="130,8 135,20 148,20 138,28 142,40 130,32 118,40 122,28 112,20 125,20" fill="#ffd166"/>
      <polygon points="130,40 80,115 180,115" fill="${c1}"/>
      <polygon points="130,82 62,172 198,172" fill="${c2}"/>
      <polygon points="130,128 42,226 218,226" fill="${c3}"/>
      <rect x="112" y="226" width="36" height="26" rx="4" fill="#6b3e26"/>
      <rect x="102" y="248" width="56" height="18" rx="6" fill="#d9822b"/>
      <rect x="126" y="248" width="8" height="18" fill="#ffd166"/>
      ${lights}
      ${ornamentsSvg}
    </svg>
  `;
}

async function init() {
  try {
    state.me = await api("/api/me");
    document.getElementById("user-points").textContent = state.me.user.points || 0;

    if (TARGET_OWNER && Number(TARGET_OWNER) !== state.me.user.user_id) {
      await loadFriendTree(TARGET_OWNER);
      return;
    }

    if (!state.me.has_tree) {
      state.quizName = state.me.user.display_name || state.me.user.first_name || "";
      state.selectedBuiltInIds = [];
      state.customQuestions = [];
      renderNameStep();
    } else {
      renderDashboard();
      if (INITIAL_TAB === "games") openGamesModal();
      else if (INITIAL_TAB === "letters") openLettersModal();
      else if (INITIAL_TAB === "race") openRaceModal();
    }
  } catch (e) {
    appEl.innerHTML = `<div class="card"><p class="card-title">Xatolik</p><p>${escapeHtml(e.message)}</p></div>`;
  }
}

// ---------- ONBOARDING: 33 BUILT-IN + CUSTOM QUESTION -> 11 QUESTIONS ----------
function renderNameStep() {
  appEl.innerHTML = `
    <div class="tree-stage">${buildTreeSVG("tungi", [], state.me.themes)}</div>
    <div class="card">
      <h2 class="card-title">🎄 Archangga ism qo'yamiz</h2>
      <p class="card-sub">Do'stlaring archangni shu ism bilan ko'radi. Keyin ham o'zgartirsa bo'ladi.</p>
      <input id="inp-tree-name" class="input-field" maxlength="28" value="${escapeHtml(state.quizName)}" placeholder="Ismingizni yozing..." />
      <button class="btn btn-gold" onclick="goQuestionPicker()">Davom etish →</button>
    </div>
  `;
}

window.goQuestionPicker = function () {
  const val = document.getElementById("inp-tree-name").value.trim();
  if (!val) return showToast("Iltimos, ism kiriting");
  state.quizName = val;
  renderQuestionPicker();
};

function totalSelectedCount() {
  return state.selectedBuiltInIds.length + state.customQuestions.length;
}

function renderQuestionPicker() {
  const count = totalSelectedCount();
  const customHtml = state.customQuestions.map((cq, idx) => `
    <div class="picker-item picked" onclick="removeCustomQuestion(${idx})">
      <div class="picker-check">✓</div>
      <div style="flex:1">
        <div style="font-size:11px; color:#1e7a48">Shaxsiy savol (Javob: ${escapeHtml(cq.options[cq.correct_idx].text)})</div>
        <div>${escapeHtml(cq.text)}</div>
      </div>
      <span>🗑️</span>
    </div>
  `).join("");

  const builtInHtml = state.me.all_questions.map((q) => {
    const picked = state.selectedBuiltInIds.includes(q.id);
    const label = q.template.replace("{name}", state.quizName);
    return `
      <div class="picker-item ${picked ? "picked" : ""}" onclick="toggleBuiltInQuestion(${q.id})">
        <div class="picker-check">${picked ? "✓" : ""}</div>
        <div>
          <div style="font-size:11px; color:#6c7378">${escapeHtml(q.category)}</div>
          <div>${escapeHtml(label)}</div>
        </div>
      </div>
    `;
  }).join("");

  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(state.quizName)}ning archasi</h1>
      <span class="badge-pill">Tanlandi: ${count} / 11 ta savol</span>
    </div>
    <div class="card">
      <h2 class="card-title">33 ta savoldan 11 tasini tanlang</h2>
      <p class="card-sub">Tayyor savollardan tanlang yoki o'z shaxsiy savolingizni qo'shing.</p>
      <div class="btn-row">
        <button class="btn btn-soft" onclick="randomPick11()">🎲 Tasodifiy 11 ta</button>
        <button class="btn btn-soft" onclick="openCustomQuestionModal()">➕ Shaxsiy savol</button>
      </div>
      <div class="picker-list">
        ${customHtml}
        ${builtInHtml}
      </div>
      <button class="btn btn-gold" onclick="proceedToAnswers()">
        ${count === 11 ? "Javoblarni belgilash →" : `Yana ${11 - count} ta savol tanlang`}
      </button>
    </div>
  `;
}

window.toggleBuiltInQuestion = function (id) {
  const idx = state.selectedBuiltInIds.indexOf(id);
  if (idx >= 0) {
    state.selectedBuiltInIds.splice(idx, 1);
  } else {
    if (totalSelectedCount() >= 11) return showToast("11 ta savol tanlab bo'lindi!");
    state.selectedBuiltInIds.push(id);
  }
  renderQuestionPicker();
};

window.removeCustomQuestion = function (idx) {
  state.customQuestions.splice(idx, 1);
  renderQuestionPicker();
};

window.randomPick11 = function () {
  const need = Math.max(0, 11 - state.customQuestions.length);
  const shuffled = [...state.me.all_questions].sort(() => Math.random() - 0.5);
  state.selectedBuiltInIds = shuffled.slice(0, need).map((q) => q.id);
  renderQuestionPicker();
};

window.openCustomQuestionModal = function () {
  if (totalSelectedCount() >= 11) return showToast("Allaqachon 11 ta savol tanlangan!");
  openModal(`
    <h2 class="card-title">➕ Shaxsiy savol qo'shish</h2>
    <p class="card-sub">Savol yozing, variantlarni kiriting va to'g'ri javobni belgilang:</p>
    <input id="cq-text" class="input-field" maxlength="140" placeholder="Masalan: Mening eng sevimli rangim?" />
    <div class="custom-opt-row"><input type="radio" name="cq-ans" value="0" checked /><input id="cq-o0" class="input-field" placeholder="1-variant" /></div>
    <div class="custom-opt-row"><input type="radio" name="cq-ans" value="1" /><input id="cq-o1" class="input-field" placeholder="2-variant" /></div>
    <div class="custom-opt-row"><input type="radio" name="cq-ans" value="2" /><input id="cq-o2" class="input-field" placeholder="3-variant (ixtiyoriy)" /></div>
    <div class="custom-opt-row"><input type="radio" name="cq-ans" value="3" /><input id="cq-o3" class="input-field" placeholder="4-variant (ixtiyoriy)" /></div>
    <button class="btn btn-gold" onclick="saveCustomQuestion()">✅ Savolni qo'shish</button>
  `);
};

window.saveCustomQuestion = function () {
  const text = document.getElementById("cq-text").value.trim();
  if (!text) return showToast("Savol matnini yozing");
  const rawOpts = [0, 1, 2, 3].map((i) => document.getElementById(`cq-o${i}`).value.trim());
  const selectedRadio = Number(document.querySelector('input[name="cq-ans"]:checked')?.value || 0);
  const opts = [];
  let correctIdx = 0;
  rawOpts.forEach((txt, idx) => {
    if (txt) {
      if (idx === selectedRadio) correctIdx = opts.length;
      opts.push({ emoji: "✨", text: txt });
    }
  });
  if (opts.length < 2) return showToast("Kamida 2 ta variant yozing");
  state.customQuestions.push({
    category: "Shaxsiy",
    text,
    options: opts,
    correct_idx: correctIdx,
    isCustom: true,
  });
  closeModal();
  renderQuestionPicker();
};

window.proceedToAnswers = function () {
  if (totalSelectedCount() !== 11) return showToast(`Iltimos, aniq 11 ta savol tanlang (hozir ${totalSelectedCount()})`);
  const builtIns = state.selectedBuiltInIds.map((id) => {
    const q = state.me.all_questions.find((x) => x.id === id);
    return {
      category: q.category,
      text: q.template.replace("{name}", state.quizName),
      options: q.options,
      correct_idx: null,
    };
  });
  state.finalQuestions = [...state.customQuestions, ...builtIns];
  // Find first question without a marked answer
  const firstUnanswered = state.finalQuestions.findIndex((q) => q.correct_idx === null);
  if (firstUnanswered === -1) {
    renderQuizReview();
  } else {
    state.answerStep = firstUnanswered;
    renderAnswerStep();
  }
};

function renderAnswerStep() {
  const q = state.finalQuestions[state.answerStep];
  const dots = Array.from({ length: 11 }, (_, i) => {
    const cls = state.finalQuestions[i].correct_idx !== null ? "done" : i === state.answerStep ? "active" : "";
    return `<div class="progress-dot ${cls}"></div>`;
  }).join("");

  const opts = q.options.map((o, idx) => `
    <button class="option-btn ${q.correct_idx === idx ? "selected" : ""}" onclick="selectMyAnswer(${idx})">
      <span class="option-emoji">${o.emoji}</span>
      <span>${escapeHtml(o.text)}</span>
    </button>
  `).join("");

  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(state.quizName)}ning archasi</h1>
      <span class="badge-pill">To'g'ri javobingizni belgilang: ${state.answerStep + 1}/11</span>
    </div>
    <div class="card">
      <div class="progress-dots">${dots}</div>
      <h2 class="card-title">${escapeHtml(q.text)}</h2>
      <div class="options-grid">${opts}</div>
      <div class="btn-row">
        <button class="btn btn-soft" onclick="${state.answerStep === 0 ? "renderQuestionPicker()" : "prevAnswerStep()"}">← Oldingisi</button>
        <button class="btn btn-dark" onclick="nextAnswerStep()">${state.answerStep === 10 ? "Tekshirish →" : "Keyingi →"}</button>
      </div>
    </div>
  `;
}

window.selectMyAnswer = function (idx) {
  state.finalQuestions[state.answerStep].correct_idx = idx;
  tg?.HapticFeedback?.selectionChanged();
  if (state.answerStep < 10) {
    state.answerStep++;
    renderAnswerStep();
  } else {
    renderQuizReview();
  }
};

window.prevAnswerStep = function () {
  if (state.answerStep > 0) { state.answerStep--; renderAnswerStep(); }
};

window.nextAnswerStep = function () {
  if (state.finalQuestions[state.answerStep].correct_idx === null) return showToast("To'g'ri javobni tanlang");
  if (state.answerStep < 10) { state.answerStep++; renderAnswerStep(); }
  else renderQuizReview();
};

function renderQuizReview() {
  const rows = state.finalQuestions.map((q, i) => {
    const cIdx = q.correct_idx ?? 0;
    const opt = q.options[cIdx] || q.options[0];
    return `
      <div class="review-item">
        <div>
          <div class="review-q">${i + 1}. ${escapeHtml(q.text)}</div>
          <div class="review-a">${opt.emoji} ${escapeHtml(opt.text)}</div>
        </div>
        <button class="edit-btn" onclick="jumpAnswerStep(${i})">✏️</button>
      </div>
    `;
  }).join("");

  appEl.innerHTML = `
    <div class="card">
      <h2 class="card-title">11 ta savol va javobingizni tekshiring</h2>
      <p class="card-sub">Barchasi to'g'ri bo'lsa, saqlash tugmasini bosing.</p>
      ${rows}
      <button class="btn btn-gold" onclick="submitMyQuiz()">✅ Saqlash va Archani ochish</button>
    </div>
  `;
}

window.jumpAnswerStep = function (i) {
  state.answerStep = i;
  renderAnswerStep();
};

window.submitMyQuiz = async function () {
  const payloadQuestions = state.finalQuestions.map((q) => ({
    category: q.category,
    text: q.text,
    options: q.options,
    correct_idx: q.correct_idx ?? 0,
  }));
  try {
    await api("/api/quiz", {
      method: "POST",
      body: JSON.stringify({ display_name: state.quizName, questions: payloadQuestions }),
    });
    state.me = await api("/api/me");
    showToast("Archangiz tayyor! 🎄");
    renderDashboard();
  } catch (e) {
    showToast(e.message);
  }
};

// ---------- MAIN DASHBOARD ----------
function renderDashboard() {
  const u = state.me.user;
  const ornaments = state.me.ornaments || [];
  const letters = state.me.letters || [];
  const level = ornaments.length >= 10 ? "Olmos archa 💎" : ornaments.length >= 5 ? "Oltin archa 🥇" : ornaments.length >= 2 ? "Kumush archa 🥈" : "Yangi archa 🌱";

  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(u.display_name)}ning archasi</h1>
      <span class="badge-pill">✨ Do'stlar testi (11 savol) • ${level}</span>
      <p class="tree-sub">${ornaments.length} ta do'st o'ynadi • ${ornaments.length} ta shar osildi</p>
    </div>

    <div class="tree-stage">
      <div class="tree-svg-wrap" id="tree-wrap" style="transform: scale(${state.zoom})">
        ${buildTreeSVG(u.tree_theme, ornaments, state.me.themes)}
      </div>
      <div class="zoom-controls">
        <button class="zoom-btn" onclick="zoomTree(0.12)">+</button>
        <button class="zoom-btn" onclick="zoomTree(-0.12)">−</button>
      </div>
    </div>

    <div class="card">
      <p class="card-sub" style="text-align:center; font-weight:700; color:#1d262b">O'yiningizga taklif qilish uchun bosing 👇</p>
      <div class="btn-row">
        <button class="btn btn-gold" onclick="shareInvite()">✈️ Yuborish</button>
        <button class="btn btn-soft" onclick="copyInvite()">🔗 Havola</button>
      </div>
      <button class="btn btn-soft" onclick="editMyQuiz()">✏️ Javoblarimni o'zgartirish</button>
    </div>

    <div class="menu-item" onclick="openFriendsModal()">
      <div class="menu-left">
        <div class="menu-icon">👥</div>
        <div>
          <div class="menu-title">Do'stlarim archalari</div>
          <div class="menu-desc">Kim tepada, kim pastda?</div>
        </div>
      </div>
      <span class="menu-badge">${ornaments.length}</span>
    </div>

    <div class="menu-item" onclick="openGamesModal()">
      <div class="menu-left">
        <div class="menu-icon">🧩</div>
        <div>
          <div class="menu-title">O'yinlar & Puzzle</div>
          <div class="menu-desc">Yangi yil puzzle, Juftini top, Yozish poygasi</div>
        </div>
      </div>
      <span>›</span>
    </div>

    <div class="menu-item" onclick="openThemesModal()">
      <div class="menu-left">
        <div class="menu-icon">🎨</div>
        <div>
          <div class="menu-title">Archani bezash</div>
          <div class="menu-desc">Archa rangini va dizaynini tanlash</div>
        </div>
      </div>
      <span>›</span>
    </div>

    <div class="menu-item" onclick="openLettersModal()">
      <div class="menu-left">
        <div class="menu-icon">💌</div>
        <div>
          <div class="menu-title">Yangi yil xatlari</div>
          <div class="menu-desc">Do'stlardan kelgan tilaklar</div>
        </div>
      </div>
      <span class="menu-badge">${letters.length}</span>
    </div>

    <div class="menu-item" onclick="openRaceModal()">
      <div class="menu-left">
        <div class="menu-icon">🏆</div>
        <div>
          <div class="menu-title">Viloyatlar poygasi</div>
          <div class="menu-desc">${escapeHtml(u.region)}ni yuqoriga ko'tar</div>
        </div>
      </div>
      <span>›</span>
    </div>

    <div class="menu-item" onclick="openRenameModal()">
      <div class="menu-left">
        <div class="menu-icon">🏷️</div>
        <div>
          <div class="menu-title">Ismni o'zgartirish</div>
          <div class="menu-desc">Hozirgi ism: ${escapeHtml(u.display_name)}</div>
        </div>
      </div>
      <span>›</span>
    </div>

    <button class="btn btn-danger" style="margin-top:8px" onclick="confirmReset()">🗑️ Archani qaytadan yasash</button>
  `;
}

window.zoomTree = function (delta) {
  state.zoom = Math.max(0.75, Math.min(1.4, state.zoom + delta));
  const el = document.getElementById("tree-wrap");
  if (el) el.style.transform = `scale(${state.zoom})`;
};

function getInviteUrl() {
  const bot = state.me.bot_username || "archa_bot";
  return `https://t.me/${bot}?start=ref_${state.me.user.user_id}`;
}

window.shareInvite = function () {
  const link = getInviteUrl();
  const text = `🎄 ${state.me.user.display_name}ning Yangi yil archasi!\nMeni qanchalik yaxshi bilasan? 11 ta savolga javob ber va archamga niking yozilgan shar os!`;
  const shareUrl = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${encodeURIComponent(text)}`;
  if (tg?.openTelegramLink) tg.openTelegramLink(shareUrl);
  else window.open(shareUrl, "_blank");
};

window.copyInvite = function () {
  navigator.clipboard?.writeText(getInviteUrl());
  showToast("Havola nusxalandi! 📋");
};

window.editMyQuiz = function () {
  state.quizName = state.me.user.display_name;
  state.finalQuestions = JSON.parse(JSON.stringify(state.me.my_questions || []));
  renderQuizReview();
};

window.confirmReset = async function () {
  if (!confirm("Barcha do'stlar natijalari o'chib ketadi. Qaytadan yasaysizmi?")) return;
  await api("/api/reset", { method: "POST" });
  state.me = await api("/api/me");
  state.selectedBuiltInIds = [];
  state.customQuestions = [];
  renderNameStep();
};

// ---------- MODALS ----------
function openModal(html) {
  modalContent.innerHTML = html + `<button class="btn btn-dark" style="margin-top:12px" onclick="closeModal()">← Orqaga</button>`;
  modalBackdrop.classList.remove("hidden");
}
window.closeModal = function () { modalBackdrop.classList.add("hidden"); };
modalBackdrop.addEventListener("click", (e) => { if (e.target === modalBackdrop) closeModal(); });

window.openFriendsModal = function () {
  const m = state.me.ornaments || [];
  const p = state.me.played_trees || [];
  const mHtml = m.length
    ? m.map((o, i) => `<div class="list-row"><span>${i + 1}. ${escapeHtml(o.player_nick || o.player_name)}</span><span>${o.score}/11 ⭐</span></div>`).join("")
    : `<p class="card-sub">Hali hech kim o'ynamagan. Havolani ulashing!</p>`;
  const pHtml = p.length
    ? p.map((o) => `<div class="list-row"><span>🎄 ${escapeHtml(o.owner_name)}</span><span>${o.score}/11</span></div>`).join("")
    : `<p class="card-sub">Siz hali boshqalar archasini o'ynamagansiz.</p>`;
  openModal(`<h2 class="card-title">👥 Kim meni yaxshi biladi?</h2>${mHtml}<h2 class="card-title" style="margin-top:14px">🌲 Men o'ynagan archalar</h2>${pHtml}`);
};

window.openThemesModal = function () {
  const count = (state.me.ornaments || []).length;
  const cur = state.me.user.tree_theme;
  const grid = state.me.themes.map((t) => {
    const locked = count < t.unlock_friends;
    return `
      <div class="theme-card ${cur === t.id ? "active" : ""} ${locked ? "locked" : ""}" onclick="${locked ? `showToast('Ochish uchun ${t.unlock_friends} ta do\\'st kerak')` : `setTheme('${t.id}')`}">
        <div style="font-size:24px">${t.emoji}</div>
        <div>${escapeHtml(t.name)}</div>
        <div style="font-size:11px; color:#6c7378">${locked ? `🔒 ${t.unlock_friends} do'st` : cur === t.id ? "✓ Tanlangan" : "Ochiq"}</div>
      </div>
    `;
  }).join("");
  openModal(`<h2 class="card-title">🎨 Archani bezash</h2><p class="card-sub">Ko'proq do'st taklif qilib yangi archalarni oching.</p><div class="theme-grid">${grid}</div>`);
};

window.setTheme = async function (themeId) {
  await api("/api/settings", { method: "POST", body: JSON.stringify({ tree_theme: themeId }) });
  state.me.user.tree_theme = themeId;
  closeModal();
  renderDashboard();
  showToast("Archa dizayni yangilandi! ✨");
};

window.openLettersModal = function () {
  const letters = state.me.letters || [];
  const html = letters.length
    ? letters.map((l) => `<div class="card" style="background:#f3ecdd; margin-bottom:8px"><div style="font-weight:700; font-size:13px">✉️ ${escapeHtml(l.sender)}</div><p style="margin:6px 0 0; font-size:14px">${escapeHtml(l.message)}</p></div>`).join("")
    : `<p class="card-sub">Hali sizga Yangi yil xati yozilmagan. Do'stlaringizga archa havolasini yuboring!</p>`;
  openModal(`<h2 class="card-title">💌 Yangi yil xatlari</h2>${html}`);
};

window.openRenameModal = function () {
  openModal(`
    <h2 class="card-title">🏷️ Ismni o'zgartirish</h2>
    <input id="rename-inp" class="input-field" value="${escapeHtml(state.me.user.display_name)}" maxlength="28" />
    <button class="btn btn-gold" onclick="saveRename()">Saqlash</button>
  `);
};

window.saveRename = async function () {
  const val = document.getElementById("rename-inp").value.trim();
  if (!val) return;
  await api("/api/settings", { method: "POST", body: JSON.stringify({ display_name: val }) });
  state.me.user.display_name = val;
  closeModal();
  renderDashboard();
};

window.openRaceModal = async function () {
  const data = await api("/api/leaderboard");
  const opts = state.me.regions.map((r) => `<option value="${escapeHtml(r)}" ${r === state.me.user.region ? "selected" : ""}>${escapeHtml(r)}</option>`).join("");
  const rows = data.regions.map((r, i) => `<div class="list-row"><span>${i + 1}. ${escapeHtml(r.region)}</span><span>💡 ${r.lights}</span></div>`).join("");
  openModal(`
    <h2 class="card-title">🏆 Viloyatlar poygasi</h2>
    <p class="card-sub">Viloyatingizni tanlang — har bir do'st chiroq qo'shadi!</p>
    <select id="region-sel" class="input-field" onchange="changeRegion(this.value)">${opts}</select>
    ${rows}
  `);
};

window.changeRegion = async function (region) {
  await api("/api/settings", { method: "POST", body: JSON.stringify({ region }) });
  state.me.user.region = region;
  showToast(`Viloyat: ${region}`);
  openRaceModal();
};

// ---------- MINI GAMES + PUZZLE ----------
window.openGamesModal = function () {
  openModal(`
    <h2 class="card-title">🎮 Yangi yil o'yinlari</h2>
    <p class="card-sub">O'ynab ball yig'ing!</p>
    <button class="btn btn-gold" style="margin-bottom:10px" onclick="openPuzzleSetup()">🧩 Yangi yil puzzle (+25 ball)</button>
    <button class="btn btn-soft" style="margin-bottom:10px" onclick="startMemoryGame()">🃏 Juftini top (+20 ball)</button>
    <button class="btn btn-soft" onclick="startTypingGame()">⌨️ Yozish poygasi (+15 ball)</button>
  `);
};

function generateFestiveSceneDataURL(sceneType) {
  const c = document.createElement("canvas");
  c.width = 400;
  c.height = 400;
  const ctx = c.getContext("2d");

  const grad = ctx.createLinearGradient(0, 0, 0, 400);
  if (sceneType === "kamin") {
    grad.addColorStop(0, "#2b1914"); grad.addColorStop(1, "#5c2e1c");
  } else if (sceneType === "sharq") {
    grad.addColorStop(0, "#0b2239"); grad.addColorStop(1, "#1b4965");
  } else if (sceneType === "sharlar") {
    grad.addColorStop(0, "#143642"); grad.addColorStop(1, "#0f4c5c");
  } else {
    grad.addColorStop(0, "#3c1642"); grad.addColorStop(1, "#086375");
  }
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 400, 400);

  // Stars / snow
  ctx.fillStyle = "rgba(255,255,255,0.75)";
  for (let i = 0; i < 45; i++) {
    ctx.beginPath();
    ctx.arc((i * 73) % 400, (i * 47) % 300, (i % 3) + 1.2, 0, Math.PI * 2);
    ctx.fill();
  }

  // Ground
  ctx.fillStyle = "#e8f1f5";
  ctx.fillRect(0, 325, 400, 75);

  // Festive tree in center
  ctx.fillStyle = "#6b3e26";
  ctx.fillRect(182, 290, 36, 45);
  const treeColors = ["#1e7a48", "#166239", "#0f4c2c"];
  [[200, 65, 130, 155], [200, 115, 105, 225], [200, 170, 75, 295]].forEach(([tx, ty, lx, by], i) => {
    ctx.fillStyle = treeColors[i];
    ctx.beginPath();
    ctx.moveTo(tx, ty);
    ctx.lineTo(lx, by);
    ctx.lineTo(400 - lx, by);
    ctx.closePath();
    ctx.fill();
  });

  // Star
  ctx.fillStyle = "#ffd166";
  ctx.beginPath();
  ctx.arc(200, 56, 16, 0, Math.PI * 2);
  ctx.fill();

  // Ornaments & gifts
  const cols = ["#e63946", "#ffd166", "#00bbf9", "#f15bb5", "#ff9f1c"];
  [[180, 145], [220, 160], [160, 210], [235, 215], [140, 265], [205, 260], [260, 268]].forEach(([ox, oy], i) => {
    ctx.fillStyle = cols[i % cols.length];
    ctx.beginPath();
    ctx.arc(ox, oy, 11, 0, Math.PI * 2);
    ctx.fill();
  });

  ctx.fillStyle = "#e63946"; ctx.fillRect(110, 305, 44, 34);
  ctx.fillStyle = "#ffd166"; ctx.fillRect(128, 305, 8, 34);
  ctx.fillStyle = "#2ec4b6"; ctx.fillRect(245, 308, 48, 30);
  ctx.fillStyle = "#fff"; ctx.fillRect(265, 308, 8, 30);

  return c.toDataURL("image/png");
}

let puzzleState = {
  scene: "kamin",
  imgUrl: "",
  gridSize: 3,
  order: [],
  selectedIdx: null,
  moves: 0,
  startTime: 0,
  timerInt: null,
};

window.openPuzzleSetup = function () {
  puzzleState.imgUrl = generateFestiveSceneDataURL("kamin");
  openModal(`
    <h2 class="card-title">🧩 Yangi yil puzzle</h2>
    <p class="card-sub">Rasmni va qiyinlik darajasini tanlang:</p>
    <div class="puzzle-scenes">
      <button class="scene-btn active" onclick="pickPuzzleScene('kamin', this)">🔥 Kamin yonida</button>
      <button class="scene-btn" onclick="pickPuzzleScene('sharq', this)">🕌 Sharq maydoni</button>
      <button class="scene-btn" onclick="pickPuzzleScene('sharlar', this)">🎄 Archa sharlari</button>
      <label class="scene-btn" style="display:block">📷 O'z rasming<input type="file" accept="image/*" style="display:none" onchange="uploadPuzzlePhoto(event)" /></label>
    </div>
    <div class="btn-row">
      <button class="btn btn-soft" onclick="startPuzzle(3)">9 bo'lak (3×3)</button>
      <button class="btn btn-gold" onclick="startPuzzle(4)">16 bo'lak (4×4)</button>
    </div>
    <button class="btn btn-soft" onclick="startPuzzle(5)">25 bo'lak (5×5)</button>
  `);
};

window.pickPuzzleScene = function (scene, btn) {
  document.querySelectorAll(".scene-btn").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  puzzleState.scene = scene;
  puzzleState.imgUrl = generateFestiveSceneDataURL(scene);
};

window.uploadPuzzlePhoto = function (ev) {
  const file = ev.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    puzzleState.imgUrl = e.target.result;
    showToast("Rasmingiz yuklandi! Endi bo'lak sonini tanlang.");
  };
  reader.readAsDataURL(file);
};

window.startPuzzle = function (size) {
  puzzleState.gridSize = size;
  const total = size * size;
  puzzleState.order = Array.from({ length: total }, (_, i) => i).sort(() => Math.random() - 0.5);
  puzzleState.selectedIdx = null;
  puzzleState.moves = 0;
  puzzleState.startTime = Date.now();
  if (puzzleState.timerInt) clearInterval(puzzleState.timerInt);

  openModal(`
    <h2 class="card-title">🧩 Puzzle (${size}×${size})</h2>
    <div style="display:flex; justify-content:space-between; font-size:13px; font-weight:700; margin-bottom:6px">
      <span id="pz-moves">Harakat: 0</span>
      <span id="pz-time">0s</span>
    </div>
    <div id="pz-board" class="puzzle-board" style="grid-template-columns: repeat(${size}, 1fr)"></div>
    <div id="pz-preview" class="hidden" style="text-align:center; margin-bottom:8px">
      <img src="${puzzleState.imgUrl}" style="width:160px; height:160px; object-fit:cover; border-radius:12px" />
    </div>
    <button class="btn btn-soft" onclick="document.getElementById('pz-preview').classList.toggle('hidden')">👁️ Rasmni ko'rish</button>
  `);

  puzzleState.timerInt = setInterval(() => {
    const el = document.getElementById("pz-time");
    if (!el) return clearInterval(puzzleState.timerInt);
    el.textContent = `${Math.floor((Date.now() - puzzleState.startTime) / 1000)}s`;
  }, 500);

  renderPuzzleBoard();
};

function renderPuzzleBoard() {
  const board = document.getElementById("pz-board");
  if (!board) return;
  const N = puzzleState.gridSize;
  board.innerHTML = "";

  puzzleState.order.forEach((pieceIdx, posIdx) => {
    const tile = document.createElement("div");
    tile.className = "puzzle-tile" + (puzzleState.selectedIdx === posIdx ? " selected" : "");
    const row = Math.floor(pieceIdx / N);
    const col = pieceIdx % N;
    const step = N > 1 ? 100 / (N - 1) : 0;
    tile.style.backgroundImage = `url("${puzzleState.imgUrl}")`;
    tile.style.backgroundSize = `${N * 100}% ${N * 100}%`;
    tile.style.backgroundPosition = `${col * step}% ${row * step}%`;

    tile.onclick = async () => {
      if (puzzleState.selectedIdx === null) {
        puzzleState.selectedIdx = posIdx;
        renderPuzzleBoard();
      } else if (puzzleState.selectedIdx === posIdx) {
        puzzleState.selectedIdx = null;
        renderPuzzleBoard();
      } else {
        const a = puzzleState.selectedIdx;
        const b = posIdx;
        [puzzleState.order[a], puzzleState.order[b]] = [puzzleState.order[b], puzzleState.order[a]];
        puzzleState.selectedIdx = null;
        puzzleState.moves++;
        document.getElementById("pz-moves").textContent = `Harakat: ${puzzleState.moves}`;
        renderPuzzleBoard();

        if (puzzleState.order.every((val, idx) => val === idx)) {
          clearInterval(puzzleState.timerInt);
          const res = await api("/api/game-score", { method: "POST", body: JSON.stringify({ game: "puzzle", points: 25 }) });
          document.getElementById("user-points").textContent = res.points;
          showToast("🎉 Puzzle yig'ildi! +25 ball!");
        }
      }
    };
    board.appendChild(tile);
  });
}

window.startMemoryGame = function () {
  const icons = ["🎄", "🎅", "🎁", "❄️", "⛄", "🍊", "🔔", "⭐"];
  const deck = [...icons, ...icons].sort(() => Math.random() - 0.5);
  let opened = [], matched = 0, lock = false;

  openModal(`<h2 class="card-title">🃏 Juftini top</h2><p class="card-sub" id="mem-status">Juftliklarni oching (+20 ball)</p><div class="memory-grid" id="mem-grid"></div>`);
  const grid = document.getElementById("mem-grid");
  deck.forEach((icon) => {
    const btn = document.createElement("button");
    btn.className = "memory-card";
    btn.textContent = "❓";
    btn.onclick = async () => {
      if (lock || btn.classList.contains("open") || btn.classList.contains("matched")) return;
      btn.classList.add("open");
      btn.textContent = icon;
      opened.push({ btn, icon });
      if (opened.length === 2) {
        lock = true;
        const [a, b] = opened;
        if (a.icon === b.icon) {
          a.btn.classList.add("matched");
          b.btn.classList.add("matched");
          matched++;
          opened = [];
          lock = false;
          if (matched === icons.length) {
            const res = await api("/api/game-score", { method: "POST", body: JSON.stringify({ game: "memory", points: 20 }) });
            document.getElementById("user-points").textContent = res.points;
            document.getElementById("mem-status").textContent = "🎉 G'alaba! +20 ball qo'shildi!";
          }
        } else {
          setTimeout(() => {
            a.btn.classList.remove("open"); a.btn.textContent = "❓";
            b.btn.classList.remove("open"); b.btn.textContent = "❓";
            opened = [];
            lock = false;
          }, 600);
        }
      }
    };
    grid.appendChild(btn);
  });
};

window.startTypingGame = function () {
  const sentences = [
    "Yangi yil barchamizga baxt va omad olib kelsin!",
    "Qorbobo archa tagiga chiroyli sovgalar qoydi.",
    "Dostlar bilan bayramni kutish juda maroqli.",
  ];
  const target = sentences[Math.floor(Math.random() * sentences.length)];
  const t0 = Date.now();
  openModal(`
    <h2 class="card-title">⌨️ Yozish poygasi</h2>
    <p class="card-sub">Quyidagi matnni xatosiz tez yozing (+15 ball):</p>
    <div class="card" style="background:#f3ecdd; font-weight:700">${escapeHtml(target)}</div>
    <input id="type-inp" class="input-field" placeholder="Shu yerga yozing..." />
    <div id="type-res" style="font-weight:700; color:#1e7a48"></div>
  `);
  document.getElementById("type-inp").addEventListener("input", async (e) => {
    if (e.target.value === target) {
      const sec = ((Date.now() - t0) / 1000).toFixed(1);
      e.target.disabled = true;
      const res = await api("/api/game-score", { method: "POST", body: JSON.stringify({ game: "typing", points: 15 }) });
      document.getElementById("user-points").textContent = res.points;
      document.getElementById("type-res").textContent = `⚡ Ajoyib! ${sec} soniyada yozdingiz! +15 ball`;
    }
  });
};

// ---------- FRIEND PLAY MODE ----------
async function loadFriendTree(ownerId) {
  try {
    const data = await api(`/api/tree/${ownerId}`);
    state.playOwner = data;
    state.playStep = 0;
    state.playAnswers = Array(data.questions.length).fill(null);

    if (data.already_played) {
      renderFriendResult(data.already_played.score, data.questions.length, true);
    } else {
      renderFriendIntro();
    }
  } catch (e) {
    appEl.innerHTML = `<div class="card"><h2 class="card-title">🎄 Archa topilmadi</h2><p>${escapeHtml(e.message)}</p><button class="btn btn-gold" onclick="location.href='/'">O'z archamni yasash</button></div>`;
  }
}

function renderFriendIntro() {
  const { owner, ornaments, themes, questions } = state.playOwner;
  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(owner.display_name)}ning archasi</h1>
      <span class="badge-pill">🎯 Do'stlar testi (${questions.length} savol)</span>
      <p class="tree-sub">${ornaments.length} ta do'st o'ynagan</p>
    </div>
    <div class="tree-stage">${buildTreeSVG(owner.tree_theme, ornaments, themes)}</div>
    <div class="card">
      <h2 class="card-title">${escapeHtml(owner.display_name)}ni qanchalik yaxshi bilasan?</h2>
      <p class="card-sub">${questions.length} ta savolga javob ber! Natijangga qarab archaga Telegram niking yozilgan shar osiladi.</p>
      <button class="btn btn-gold" onclick="renderFriendQuestion()">🎮 Boshlash</button>
    </div>
  `;
}

window.renderFriendQuestion = function () {
  const { owner, questions } = state.playOwner;
  const q = questions[state.playStep];
  const dots = Array.from({ length: questions.length }, (_, i) => `<div class="progress-dot ${i < state.playStep ? "done" : i === state.playStep ? "active" : ""}"></div>`).join("");
  const opts = q.options.map((o, idx) => `
    <button class="option-btn" onclick="answerFriendQ(${idx})">
      <span class="option-emoji">${o.emoji}</span>
      <span>${escapeHtml(o.text)}</span>
    </button>
  `).join("");

  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(owner.display_name)}ning archasi</h1>
      <span class="badge-pill">Savol ${state.playStep + 1}/${questions.length}</span>
    </div>
    <div class="card">
      <div class="progress-dots">${dots}</div>
      <h2 class="card-title">${escapeHtml(q.text)}</h2>
      <div class="options-grid">${opts}</div>
    </div>
  `;
};

window.answerFriendQ = async function (idx) {
  state.playAnswers[state.playStep] = idx;
  tg?.HapticFeedback?.selectionChanged();
  if (state.playStep < state.playOwner.questions.length - 1) {
    state.playStep++;
    renderFriendQuestion();
  } else {
    const res = await api(`/api/play/${state.playOwner.owner.user_id}`, {
      method: "POST",
      body: JSON.stringify({ answers: state.playAnswers }),
    });
    state.playOwner = await api(`/api/tree/${state.playOwner.owner.user_id}`);
    renderFriendResult(res.score, res.total, false);
  }
};

function renderFriendResult(score, total, already) {
  const { owner, ornaments, themes } = state.playOwner;
  appEl.innerHTML = `
    <div class="tree-header">
      <h1 class="tree-title">${escapeHtml(owner.display_name)}ning archasi</h1>
      <span class="badge-pill">${already ? "Sizning natijangiz" : "🎉 Natija saqlandi!"}</span>
    </div>
    <div class="tree-stage">${buildTreeSVG(owner.tree_theme, ornaments, themes)}</div>
    <div class="card">
      <h2 class="card-title" style="text-align:center">Natija: ${score} / ${total} ⭐</h2>
      <p class="card-sub" style="text-align:center">Telegram nikingiz yozilgan shar ballingizga qarab archaga osildi! Endi ${escapeHtml(owner.display_name)}ga Yangi yil xati yozing:</p>
      <textarea id="letter-txt" class="input-field" rows="3" placeholder="Samimiy tilak yozing..."></textarea>
      <label style="display:flex; align-items:center; gap:8px; font-size:13px; margin-bottom:12px">
        <input type="checkbox" id="letter-anon" /> Sirli (anonim) yuborish
      </label>
      <button class="btn btn-dark" style="margin-bottom:10px" onclick="sendLetterToOwner(${owner.user_id})">💌 Xat yuborish</button>
      <button class="btn btn-gold" onclick="location.href='/'">🎄 O'z archamni yasash</button>
    </div>
  `;
}

window.sendLetterToOwner = async function (ownerId) {
  const msg = document.getElementById("letter-txt").value.trim();
  const anon = document.getElementById("letter-anon").checked;
  if (!msg) return showToast("Xat matnini yozing");
  await api(`/api/letter/${ownerId}`, {
    method: "POST",
    body: JSON.stringify({ message: msg, is_anonymous: anon }),
  });
  document.getElementById("letter-txt").value = "";
  showToast("Yangi yil xati yuborildi! 💌");
};

init();
