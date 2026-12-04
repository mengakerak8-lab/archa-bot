// === 22 TA O'YIN MODULI (Yangi yil Super-App) ===
const GAMES_LIST = [
  // 7 ta ommabop
  { id: "g2048", cat: "pop", icon: "🔢", name: "2048 Qishki" },
  { id: "snake", cat: "pop", icon: "🐍", name: "Qishki Ilon" },
  { id: "memory", cat: "pop", icon: "🃏", name: "Xotira kartalari" },
  { id: "mines", cat: "pop", icon: "💣", name: "Muzli Mayin" },
  { id: "whack", cat: "pop", icon: "👾", name: "Grinchni ushla" },
  { id: "reaction", cat: "pop", icon: "⚡", name: "Tez reaksiya" },
  { id: "simon", cat: "pop", icon: "💡", name: "Archa chiroqlari" },
  // 3 ta qish vibeli
  { id: "snowball", cat: "winter", icon: "⛄", name: "Qorbo‘ron" },
  { id: "gifts", cat: "winter", icon: "🎁", name: "Sovg‘a ushlash" },
  { id: "sleigh", cat: "winter", icon: "🛷", name: "Qorbobo chanasi" },
  // 7 ta do'stlar bilan (2 kishilik)
  { id: "checkers", cat: "2p", icon: "⚫", name: "Shashka (2P)" },
  { id: "xo", cat: "2p", icon: "❌", name: "X - O (2P)" },
  { id: "connect4", cat: "2p", icon: "🔴", name: "4 Qator (2P)" },
  { id: "rps", cat: "2p", icon: "✂️", name: "Tosh-Qaychi (2P)" },
  { id: "tapduel", cat: "2p", icon: "👆", name: "Tez bosish (2P)" },
  { id: "pong", cat: "2p", icon: "🏓", name: "Ping-Pong (2P)" },
  { id: "mathduel", cat: "2p", icon: "🧮", name: "Hisob dueli (2P)" },
  // 5 ta rekordli bellashuv (guruh/kanalga tashlanadigan)
  { id: "dino", cat: "rec", icon: "🦖", name: "Qishki Dino" },
  { id: "flappy", cat: "rec", icon: "🎅", name: "Uchuvchi Santa" },
  { id: "stack", cat: "rec", icon: "🧊", name: "Muz Minorasi" },
  { id: "jump", cat: "rec", icon: "⛷️", name: "Qor Tepalik" },
  { id: "speed10", cat: "rec", icon: "🔥", name: "10s Rekord" }
];

let activeGameCleanup = null;
let currentGameId = null;
let currentRoomId = null;

function initGamesMenu() {
  const cats = [
    { key: "rec", title: "🏆 Rekordli bellashuv (5 ta) — Do‘stlar/Guruhga tashla!" },
    { key: "2p", title: "⚔️ Do‘stlar bilan (7 ta) — 2 kishilik" },
    { key: "winter", title: "❄️ Qish vibeli o‘yinlar (3 ta)" },
    { key: "pop", title: "🔥 Ommabop o‘yinlar (7 ta)" }
  ];
  const box = document.getElementById("gamesMenuBox");
  box.innerHTML = cats.map(c => {
    const items = GAMES_LIST.filter(g => g.cat === c.key);
    return `
      <div class="card">
        <div class="q-text" style="font-size:14px; margin-bottom:10px;">${c.title}</div>
        <div style="display:grid; grid-template-columns:repeat(2,1fr); gap:8px;">
          ${items.map(g => `
            <button class="opt-btn" style="text-align:center; padding:12px 6px;" onclick="openGame('${g.id}')">
              <div style="font-size:24px; margin-bottom:4px;">${g.icon}</div>
              <div style="font-size:12px;">${g.name}</div>
            </button>
          `).join("")}
        </div>
      </div>
    `;
  }).join("");
}

function closeGame() {
  if (activeGameCleanup) { activeGameCleanup(); activeGameCleanup = null; }
  document.getElementById("gameStageCard").classList.add("hidden");
  document.getElementById("gamesMenuBox").classList.remove("hidden");
}

function openGame(gameId, forcedRoom) {
  if (activeGameCleanup) { activeGameCleanup(); activeGameCleanup = null; }
  const g = GAMES_LIST.find(x => x.id === gameId);
  if (!g) return;
  currentGameId = gameId;
  currentRoomId = forcedRoom || ("r" + String(user.id).slice(-5));

  document.getElementById("gamesMenuBox").classList.add("hidden");
  document.getElementById("gameStageCard").classList.remove("hidden");
  document.getElementById("gameTitle").textContent = `${g.icon} ${g.name}`;
  const stage = document.getElementById("gameStage");
  stage.innerHTML = "";

  const recBox = document.getElementById("gameRecordBox");
  if (g.cat === "rec") {
    recBox.classList.remove("hidden");
    loadGameLeaderboard();
  } else {
    recBox.classList.add("hidden");
  }

  const runners = {
    g2048: run2048, snake: runSnake, memory: runMemory, mines: runMines,
    whack: runWhack, reaction: runReaction, simon: runSimon,
    snowball: runSnowball, gifts: runGifts, sleigh: runSleigh,
    checkers: runCheckers, xo: runXO, connect4: runConnect4, rps: runRPS,
    tapduel: runTapDuel, pong: runPong, mathduel: runMathDuel,
    dino: runDino, flappy: runFlappy, stack: runStack, jump: runJump, speed10: runSpeed10
  };
  if (runners[gameId]) activeGameCleanup = runners[gameId](stage) || null;
}

async function loadGameLeaderboard() {
  const res = await fetch(`/api/scores/${currentGameId}/${currentRoomId}`);
  const data = await res.json();
  if (data.bot_username) botUsername = data.bot_username;
  renderLeaderboard(data.scores || []);
}

async function submitRecord(score) {
  if (!currentGameId || !currentRoomId) return;
  const g = GAMES_LIST.find(x => x.id === currentGameId);
  if (!g || g.cat !== "rec") return;
  const res = await fetch("/api/scores", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      game_id: currentGameId, room_id: currentRoomId,
      user_id: user.id, user_name: user.first_name, score: Math.floor(score)
    })
  });
  const data = await res.json();
  renderLeaderboard(data.scores || []);
}

function renderLeaderboard(scores) {
  const el = document.getElementById("gameLeaderboard");
  if (!scores.length) {
    el.innerHTML = `<p style="font-size:12px; color:#94a3b8;">Hali rekord yo‘q — birinchi bo‘lib o‘ynang!</p>`;
    return;
  }
  el.innerHTML = scores.map((s, i) => `
    <div class="list-row" style="padding:7px 10px; font-size:13px;">
      <span>${i===0?"🥇":i===1?"🥈":i===2?"🥉":(i+1)+"."} ${s.user_name}</span>
      <span class="score-badge ${i===0?'perfect':''}">${s.score}</span>
    </div>
  `).join("");
}

function shareGameChallenge() {
  const g = GAMES_LIST.find(x => x.id === currentGameId);
  const link = botUsername
    ? `https://t.me/${botUsername}?start=game_${currentGameId}_${currentRoomId}`
    : `${location.origin}?game=${currentGameId}&room=${currentRoomId}`;
  const text = `🏆 "${g.name}" o‘yinida mening rekordimni yangilay olasanmi? Guruh va do‘stlar bilan bellashamiz! 🔥`;
  const url = `https://t.me/share/url?url=${encodeURIComponent(link)}&text=${encodeURIComponent(text)}`;
  if (tg) tg.openTelegramLink(url); else window.open(url, "_blank");
}

// ==========================================
// 1. 2048
// ==========================================
function run2048(el) {
  let b = Array(16).fill(0), score = 0;
  function add() {
    const emp = b.map((v,i)=>v===0?i:-1).filter(i=>i>=0);
    if (emp.length) b[emp[Math.floor(Math.random()*emp.length)]] = Math.random()<0.9?2:4;
  }
  function slide(row) {
    let r = row.filter(v=>v);
    for (let i=0;i<r.length-1;i++) if (r[i]===r[i+1]) { r[i]*=2; score+=r[i]; r.splice(i+1,1); }
    while (r.length<4) r.push(0);
    return r;
  }
  function move(dir) {
    let old = b.join();
    for (let i=0;i<4;i++) {
      let idx = [0,1,2,3].map(j => dir===0?i*4+j : dir===1?i*4+(3-j) : dir===2?j*4+i : (3-j)*4+i);
      let vals = slide(idx.map(k=>b[k]));
      idx.forEach((k,j)=>b[k]=vals[j]);
    }
    if (old !== b.join()) { add(); draw(); }
  }
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Ball: <b>${score}</b></div>
      <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;background:rgba(0,0,0,0.3);padding:8px;border-radius:12px;">
        ${b.map(v=>`<div style="aspect-ratio:1;display:flex;align-items:center;justify-content:center;border-radius:8px;font-weight:800;font-size:18px;background:${v?'#2563eb':'rgba(255,255,255,0.08)'};">${v||''}</div>`).join("")}
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px;">
        <div></div><button class="btn btn-secondary" id="m2u">⬆️</button><div></div>
        <button class="btn btn-secondary" id="m2l">⬅️</button><button class="btn btn-secondary" id="m2d">⬇️</button><button class="btn btn-secondary" id="m2r">➡️</button>
      </div>`;
    el.querySelector("#m2l").onclick = ()=>move(0);
    el.querySelector("#m2r").onclick = ()=>move(1);
    el.querySelector("#m2u").onclick = ()=>move(2);
    el.querySelector("#m2d").onclick = ()=>move(3);
  }
  add(); add(); draw();
}

// ==========================================
// 2. SNAKE
// ==========================================
function runSnake(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Ball: <b id="snSc">0</b></div>
    <canvas id="snC" width="280" height="280" style="display:block;margin:0 auto;background:#091324;border-radius:12px;border:1px solid #334155;"></canvas>
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:8px;">
      <div></div><button class="btn btn-secondary" id="su">⬆️</button><div></div>
      <button class="btn btn-secondary" id="sl">⬅️</button><button class="btn btn-secondary" id="sd">⬇️</button><button class="btn btn-secondary" id="sr">➡️</button>
    </div>`;
  const ctx = el.querySelector("#snC").getContext("2d");
  let s = [{x:7,y:7}], d = {x:1,y:0}, food = {x:10,y:7}, sc = 0;
  el.querySelector("#su").onclick = ()=>{ if(d.y!==1) d={x:0,y:-1}; };
  el.querySelector("#sd").onclick = ()=>{ if(d.y!==-1) d={x:0,y:1}; };
  el.querySelector("#sl").onclick = ()=>{ if(d.x!==1) d={x:-1,y:0}; };
  el.querySelector("#sr").onclick = ()=>{ if(d.x!==-1) d={x:1,y:0}; };
  const tm = setInterval(() => {
    const h = {x:(s[0].x+d.x+14)%14, y:(s[0].y+d.y+14)%14};
    if (s.some(p=>p.x===h.x&&p.y===h.y)) { s=[{x:7,y:7}]; sc=0; }
    else {
      s.unshift(h);
      if (h.x===food.x && h.y===food.y) { sc++; food={x:Math.floor(Math.random()*14),y:Math.floor(Math.random()*14)}; }
      else s.pop();
    }
    el.querySelector("#snSc").textContent = sc;
    ctx.clearRect(0,0,280,280);
    ctx.fillStyle = "#ef4444"; ctx.fillRect(food.x*20+2, food.y*20+2, 16, 16);
    ctx.fillStyle = "#22c55e"; s.forEach(p=>ctx.fillRect(p.x*20+1, p.y*20+1, 18, 18));
  }, 170);
  return () => clearInterval(tm);
}

// ==========================================
// 3. MEMORY
// ==========================================
function runMemory(el) {
  const em = ["🎄","🎅","⛄","🎁","🔔","❄️","🦌","⭐"];
  let cards = [...em, ...em].sort(()=>Math.random()-0.5);
  let open = [], matched = new Set(), moves = 0;
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Urinishlar: <b>${moves}</b></div>
      <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:7px;">
        ${cards.map((c,i)=>`<button class="opt-btn" style="text-align:center;font-size:24px;padding:14px 0;" data-i="${i}">${open.includes(i)||matched.has(i)?c:"❓"}</button>`).join("")}
      </div>`;
    el.querySelectorAll("button").forEach(btn => btn.onclick = () => {
      const i = Number(btn.dataset.i);
      if (open.length===2 || open.includes(i) || matched.has(i)) return;
      open.push(i); draw();
      if (open.length===2) {
        moves++;
        if (cards[open[0]]===cards[open[1]]) { matched.add(open[0]); matched.add(open[1]); open=[]; draw(); if(matched.size===16) showToast("🎉 Barakalla! "+moves+" urinishda topdingiz!"); }
        else setTimeout(()=>{ open=[]; draw(); }, 600);
      }
    });
  }
  draw();
}

// ==========================================
// 4. MINESWEEPER (5x5)
// ==========================================
function runMines(el) {
  let mines = new Set(); while(mines.size<4) mines.add(Math.floor(Math.random()*25));
  let rev = new Set(), over = false;
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Muz ostida 4 ta mina bor 💣</div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:6px;">
        ${Array.from({length:25},(_,i)=>{
          let txt = "❄️";
          if (rev.has(i)) {
            if (mines.has(i)) txt = "💥";
            else {
              let r=Math.floor(i/5), c=i%5, cnt=0;
              for(let dr=-1;dr<=1;dr++) for(let dc=-1;dc<=1;dc++){
                let nr=r+dr, nc=c+dc;
                if(nr>=0&&nr<5&&nc>=0&&nc<5&&mines.has(nr*5+nc)) cnt++;
              }
              txt = cnt || "✅";
            }
          }
          return `<button class="opt-btn" style="text-align:center;padding:12px 0;" data-i="${i}">${txt}</button>`;
        }).join("")}
      </div>
      <button class="btn btn-secondary" id="mRes">🔄 Qaytadan</button>`;
    el.querySelector("#mRes").onclick = ()=>runMines(el);
    el.querySelectorAll("[data-i]").forEach(b=>b.onclick=()=>{
      if(over) return;
      const i = Number(b.dataset.i); rev.add(i);
      if(mines.has(i)) { over=true; showToast("💥 Mina portladi!"); }
      else if(rev.size===21) { over=true; showToast("🎉 G‘alaba!"); }
      draw();
    });
  }
  draw();
}

// ==========================================
// 5. WHACK-A-GRINCH
// ==========================================
function runWhack(el) {
  let sc = 0, active = -1, left = 20;
  el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Ball: <b id="wSc">0</b> | Vaqt: <b id="wTm">20</b>s</div>
    <div id="wGr" style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;"></div>`;
  const gr = el.querySelector("#wGr");
  function draw() {
    gr.innerHTML = Array.from({length:9},(_,i)=>`<button class="opt-btn" style="text-align:center;font-size:28px;padding:18px 0;" data-i="${i}">${i===active?"👾":"🕳️"}</button>`).join("");
    gr.querySelectorAll("button").forEach(b=>b.onclick=()=>{
      if(Number(b.dataset.i)===active) { sc++; active=-1; el.querySelector("#wSc").textContent=sc; draw(); }
    });
  }
  const t1 = setInterval(()=>{ active=Math.floor(Math.random()*9); draw(); }, 750);
  const t2 = setInterval(()=>{ left--; el.querySelector("#wTm").textContent=left; if(left<=0){ clearInterval(t1); clearInterval(t2); showToast("👾 Natija: "+sc); } }, 1000);
  draw();
  return ()=>{ clearInterval(t1); clearInterval(t2); };
}

// ==========================================
// 6. REACTION TEST
// ==========================================
function runReaction(el) {
  let state = "wait", t0 = 0, timer = null;
  function setUI(bg, txt) {
    el.innerHTML = `<button id="rBtn" style="width:100%;height:190px;border-radius:16px;border:none;font-size:18px;font-weight:800;color:#fff;background:${bg};cursor:pointer;">${txt}</button>`;
    el.querySelector("#rBtn").onclick = () => {
      if (state === "wait") {
        state = "ready"; setUI("#dc2626", "Yashil rangni kuting...");
        timer = setTimeout(()=>{ state="go"; t0=performance.now(); setUI("#16a34a", "HOZIR BOSING! ⚡"); }, 1200 + Math.random()*2500);
      } else if (state === "ready") {
        clearTimeout(timer); state="wait"; setUI("#475569", "Erta bosdingiz! Qayta urinish");
      } else if (state === "go") {
        const ms = Math.round(performance.now() - t0);
        state="wait"; setUI("#2563eb", `⚡ ${ms} ms! Yana sinab ko‘rish`);
      }
    };
  }
  setUI("#2563eb", "Boshlash uchun bosing ⚡");
  return ()=>clearTimeout(timer);
}

// ==========================================
// 7. SIMON SAYS (ARCHA CHIROQLARI)
// ==========================================
function runSimon(el) {
  const cols = ["#ef4444","#22c55e","#3b82f6","#eab308"];
  let seq = [], idx = 0, busy = false;
  el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Bosqich: <b id="simLv">0</b></div>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      ${cols.map((c,i)=>`<button id="sb${i}" style="height:85px;border-radius:14px;border:none;background:${c};opacity:0.45;cursor:pointer;"></button>`).join("")}
    </div>
    <button class="btn btn-primary" id="simGo">Boshlash ▶️</button>`;
  function flash(i) { const b = el.querySelector("#sb"+i); b.style.opacity="1"; setTimeout(()=>b.style.opacity="0.45", 350); }
  function next() {
    seq.push(Math.floor(Math.random()*4)); idx=0; busy=true;
    el.querySelector("#simLv").textContent = seq.length;
    seq.forEach((v,k)=>setTimeout(()=>{ flash(v); if(k===seq.length-1) busy=false; }, (k+1)*550));
  }
  el.querySelector("#simGo").onclick = ()=>{ seq=[]; next(); };
  [0,1,2,3].forEach(i=>el.querySelector("#sb"+i).onclick=()=>{
    if(busy || !seq.length) return;
    flash(i);
    if(seq[idx]===i) { idx++; if(idx===seq.length) setTimeout(next, 600); }
    else { showToast("❌ Xato! Bosqich: "+seq.length); seq=[]; }
  });
}

// ==========================================
// 8. QORBO'RON (SNOWBALL TOSS)
// ==========================================
function runSnowball(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Ball: <b id="sbSc">0</b></div>
    <canvas id="sbC" width="300" height="240" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;"></canvas>
    <p style="text-align:center;font-size:12px;color:#94a3b8;margin-top:6px;">Qorboboni nishonga olib bosing ⛄</p>`;
  const c = el.querySelector("#sbC"), ctx = c.getContext("2d");
  let tx = 150, td = 3, sc = 0;
  c.onclick = (e) => {
    const r = c.getBoundingClientRect(), x = e.clientX - r.left;
    if (Math.abs(x - tx) < 28) { sc++; td = (td>0?1:-1)*Math.min(8, 3+sc*0.3); el.querySelector("#sbSc").textContent=sc; }
  };
  const tm = setInterval(()=>{
    tx += td; if(tx<25||tx>275) td*=-1;
    ctx.clearRect(0,0,300,240);
    ctx.font = "36px sans-serif"; ctx.textAlign="center"; ctx.fillText("⛄", tx, 90);
    ctx.fillStyle="#e2e8f0"; ctx.fillRect(0, 210, 300, 30);
  }, 30);
  return ()=>clearInterval(tm);
}

// ==========================================
// 9. SOVG'A USHLASH (CATCH GIFTS)
// ==========================================
function runGifts(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Sovg‘alar: <b id="gfSc">0</b></div>
    <canvas id="gfC" width="300" height="260" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;touch-action:none;"></canvas>`;
  const c = el.querySelector("#gfC"), ctx = c.getContext("2d");
  let px = 150, sc = 0, items = [];
  c.onpointermove = (e)=>{ const r=c.getBoundingClientRect(); px = Math.max(25, Math.min(275, e.clientX-r.left)); };
  const tm = setInterval(()=>{
    if(Math.random()<0.07) items.push({x:20+Math.random()*260, y:0, bad:Math.random()<0.25});
    ctx.clearRect(0,0,300,260);
    ctx.font="26px sans-serif"; ctx.textAlign="center";
    ctx.fillText("🛷", px, 245);
    items.forEach(it=>{
      it.y += 4;
      ctx.fillText(it.bad?"💣":"🎁", it.x, it.y);
      if(it.y>220 && it.y<250 && Math.abs(it.x-px)<28) {
        if(it.bad) { sc=Math.max(0,sc-3); } else sc++;
        it.y = 999; el.querySelector("#gfSc").textContent=sc;
      }
    });
    items = items.filter(it=>it.y<270);
  }, 35);
  return ()=>clearInterval(tm);
}

// ==========================================
// 10. QORBOBO CHANASI (SLEIGH DODGE)
// ==========================================
function runSleigh(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Masofa: <b id="slSc">0</b>m</div>
    <canvas id="slC" width="300" height="240" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;touch-action:none;"></canvas>`;
  const c = el.querySelector("#slC"), ctx = c.getContext("2d");
  let px = 150, sc = 0, obs = [];
  c.onpointermove = (e)=>{ const r=c.getBoundingClientRect(); px = Math.max(20, Math.min(280, e.clientX-r.left)); };
  const tm = setInterval(()=>{
    sc++; el.querySelector("#slSc").textContent=sc;
    if(Math.random()<0.08) obs.push({x:20+Math.random()*260, y:0});
    ctx.clearRect(0,0,300,240);
    ctx.font="24px sans-serif"; ctx.textAlign="center";
    ctx.fillText("🎅", px, 220);
    for(const o of obs) {
      o.y += 5; ctx.fillText("🌲", o.x, o.y);
      if(o.y>198 && o.y<228 && Math.abs(o.x-px)<22) { sc=0; obs=[]; showToast("🌲 Daraxtga urildingiz!"); break; }
    }
    obs = obs.filter(o=>o.y<260);
  }, 40);
  return ()=>clearInterval(tm);
}

// ==========================================
// 11. SHASHKA (2P)
// ==========================================
function runCheckers(el) {
  let b = Array.from({length:8},(_,r)=>Array.from({length:8},(_,c)=>(r+c)%2===1?(r<3?2:r>4?1:0):0));
  let turn = 1, sel = null;
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Navbat: <b>${turn===1?"🔴 Qizil":"⚪ Oq"}</b></div>
      <div style="display:grid;grid-template-columns:repeat(8,1fr);border:2px solid #475569;">
        ${b.flatMap((row,r)=>row.map((v,c)=>`<div data-r="${r}" data-c="${c}" style="aspect-ratio:1;display:flex;align-items:center;justify-content:center;font-size:18px;background:${sel&&sel[0]===r&&sel[1]===c?'#f59e0b':(r+c)%2?'#1e293b':'#cbd5e1'};cursor:pointer;">${v===1?'🔴':v===2?'⚪':''}</div>`)).join("")}
      </div>`;
    el.querySelectorAll("[data-r]").forEach(cell=>cell.onclick=()=>{
      const r=Number(cell.dataset.r), c=Number(cell.dataset.c);
      if (b[r][c]===turn) { sel=[r,c]; return draw(); }
      if (sel && b[r][c]===0 && (r+c)%2===1) {
        const dr = r-sel[0], dc = c-sel[1];
        const dir = turn===1?-1:1;
        if (dr===dir && Math.abs(dc)===1) { b[r][c]=turn; b[sel[0]][sel[1]]=0; sel=null; turn=turn===1?2:1; draw(); }
        else if (Math.abs(dr)===2 && Math.abs(dc)===2) {
          const mr=sel[0]+dr/2, mc=sel[1]+dc/2;
          if (b[mr][mc] && b[mr][mc]!==turn) { b[mr][mc]=0; b[r][c]=turn; b[sel[0]][sel[1]]=0; sel=null; turn=turn===1?2:1; draw(); }
        }
      }
    });
  }
  draw();
}

// ==========================================
// 12. X - O (2P)
// ==========================================
function runXO(el) {
  let b = Array(9).fill(""), t = "X", over = false;
  const wins = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Navbat: <b>${t}</b></div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;">
        ${b.map((v,i)=>`<button class="opt-btn" style="height:72px;text-align:center;font-size:28px;" data-i="${i}">${v}</button>`).join("")}
      </div><button class="btn btn-secondary" id="xoR">🔄 Qaytadan</button>`;
    el.querySelector("#xoR").onclick=()=>runXO(el);
    el.querySelectorAll("[data-i]").forEach(btn=>btn.onclick=()=>{
      const i = Number(btn.dataset.i);
      if(over || b[i]) return;
      b[i]=t;
      if(wins.some(w=>w.every(k=>b[k]===t))) { over=true; showToast("🏆 "+t+" yutdi!"); }
      else if(b.every(Boolean)) { over=true; showToast("🤝 Durrang!"); }
      else t = t==="X"?"O":"X";
      draw();
    });
  }
  draw();
}

// ==========================================
// 13. CONNECT 4 (2P)
// ==========================================
function runConnect4(el) {
  let b = Array.from({length:6},()=>Array(7).fill(0)), t = 1;
  function draw() {
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">Navbat: <b>${t===1?"🔴":"🟡"}</b></div>
      <div style="display:grid;grid-template-columns:repeat(7,1fr);gap:4px;background:#1e3a8a;padding:6px;border-radius:10px;">
        ${b.flatMap((row,r)=>row.map((v,c)=>`<div data-c="${c}" style="aspect-ratio:1;border-radius:50%;background:${v===1?'#ef4444':v===2?'#facc15':'#0f172a'};cursor:pointer;"></div>`)).join("")}
      </div><button class="btn btn-secondary" id="c4R">🔄 Qaytadan</button>`;
    el.querySelector("#c4R").onclick=()=>runConnect4(el);
    el.querySelectorAll("[data-c]").forEach(cell=>cell.onclick=()=>{
      const c = Number(cell.dataset.c);
      for(let r=5;r>=0;r--) if(!b[r][c]) { b[r][c]=t; t=t===1?2:1; draw(); break; }
    });
  }
  draw();
}

// ==========================================
// 14. TOSH-QAYCHI-QOG'OZ (2P)
// ==========================================
function runRPS(el) {
  let p1 = null;
  const opts = ["🪨","✂️","📄"];
  function draw(msg) {
    el.innerHTML = `<div style="text-align:center;margin-bottom:10px;font-weight:700;">${msg}</div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;">
        ${opts.map((o,i)=>`<button class="opt-btn" style="font-size:32px;text-align:center;padding:16px 0;" data-i="${i}">${o}</button>`).join("")}
      </div>`;
    el.querySelectorAll("button").forEach(b=>b.onclick=()=>{
      const v = Number(b.dataset.i);
      if (p1===null) { p1=v; draw("2-o‘yinchi tanlasin 👇"); }
      else {
        let res = p1===v?"🤝 Durrang!":((p1===0&&v===1)||(p1===1&&v===2)||(p1===2&&v===0))?"🏆 1-o‘yinchi yutdi!":"🏆 2-o‘yinchi yutdi!";
        const m = `${opts[p1]} vs ${opts[v]} — ${res}`;
        p1=null; draw(m + " (Yana: 1-o‘yinchi)");
      }
    });
  }
  draw("1-o‘yinchi tanlasin 👇");
}

// ==========================================
// 15. TAP DUEL (2P)
// ==========================================
function runTapDuel(el) {
  let pos = 50;
  function draw() {
    el.innerHTML = `
      <button id="td1" style="width:100%;height:85px;border:none;border-radius:14px;background:#ef4444;color:#fff;font-size:18px;font-weight:800;">🔴 1-O‘YINCHI BOS!</button>
      <div style="height:18px;background:#3b82f6;border-radius:99px;overflow:hidden;margin:12px 0;">
        <div style="height:100%;width:${pos}%;background:#ef4444;transition:width 0.08s;"></div>
      </div>
      <button id="td2" style="width:100%;height:85px;border:none;border-radius:14px;background:#3b82f6;color:#fff;font-size:18px;font-weight:800;">🔵 2-O‘YINCHI BOS!</button>`;
    el.querySelector("#td1").onclick=()=>{ pos+=5; if(pos>=100){showToast("🔴 1-o‘yinchi yutdi!");pos=50;} draw(); };
    el.querySelector("#td2").onclick=()=>{ pos-=5; if(pos<=0){showToast("🔵 2-o‘yinchi yutdi!");pos=50;} draw(); };
  }
  draw();
}

// ==========================================
// 16. PING-PONG (2P)
// ==========================================
function runPong(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">🔴 <b id="p1s">0</b> : <b id="p2s">0</b> 🔵</div>
    <canvas id="pgC" width="300" height="280" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;touch-action:none;"></canvas>`;
  const c = el.querySelector("#pgC"), ctx = c.getContext("2d");
  let p1=150, p2=150, bx=150, by=140, vx=3, vy=3, s1=0, s2=0;
  c.onpointermove = (e)=>{
    const r=c.getBoundingClientRect(), x=e.clientX-r.left, y=e.clientY-r.top;
    if(y<140) p1=x; else p2=x;
  };
  const tm = setInterval(()=>{
    bx+=vx; by+=vy;
    if(bx<8||bx>292) vx*=-1;
    if(by<24 && Math.abs(bx-p1)<38) vy=Math.abs(vy);
    if(by>256 && Math.abs(bx-p2)<38) vy=-Math.abs(vy);
    if(by<0) { s2++; bx=150; by=140; el.querySelector("#p2s").textContent=s2; }
    if(by>280) { s1++; bx=150; by=140; el.querySelector("#p1s").textContent=s1; }
    ctx.clearRect(0,0,300,280);
    ctx.fillStyle="#ef4444"; ctx.fillRect(p1-32, 10, 64, 10);
    ctx.fillStyle="#3b82f6"; ctx.fillRect(p2-32, 260, 64, 10);
    ctx.fillStyle="#fff"; ctx.beginPath(); ctx.arc(bx,by,7,0,7); ctx.fill();
  }, 25);
  return ()=>clearInterval(tm);
}

// ==========================================
// 17. MATH DUEL (2P)
// ==========================================
function runMathDuel(el) {
  let s1=0, s2=0, ans=0;
  function next() {
    const a=2+Math.floor(Math.random()*12), b=2+Math.floor(Math.random()*12); ans=a+b;
    const opts = [ans, ans+1, ans-1, ans+2].sort(()=>Math.random()-0.5);
    el.innerHTML = `<div style="text-align:center;margin-bottom:8px;">1P: <b>${s1}</b> | 2P: <b>${s2}</b></div>
      <div style="text-align:center;font-size:24px;font-weight:800;margin-bottom:10px;">${a} + ${b} = ?</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
        ${opts.map(o=>`<button class="opt-btn" style="text-align:center;font-size:18px;" data-v="${o}">${o}</button>`).join("")}
      </div>`;
    el.querySelectorAll("button").forEach(btn=>btn.onclick=()=>{
      if(Number(btn.dataset.v)===ans) { s1++; showToast("✅ To‘g‘ri!"); next(); }
      else { s2++; showToast("❌ Xato!"); next(); }
    });
  }
  next();
}

// ==========================================
// 18. QISHKI DINO (REKORDLI)
// ==========================================
function runDino(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Ball: <b id="dnSc">0</b></div>
    <canvas id="dnC" width="300" height="170" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;"></canvas>
    <button class="btn btn-primary" id="dnJ">⬆️ Sakrash (yoki ekranga bosing)</button>`;
  const c = el.querySelector("#dnC"), ctx = c.getContext("2d");
  let y=125, vy=0, ox=310, sc=0, dead=false;
  function jump() { if(dead){ dead=false; sc=0; ox=310; } else if(y>=125) vy=-11; }
  c.onclick = jump; el.querySelector("#dnJ").onclick = jump;
  const tm = setInterval(()=>{
    if(dead) return;
    sc++; el.querySelector("#dnSc").textContent = Math.floor(sc/4);
    vy += 0.75; y = Math.min(125, y+vy);
    ox -= (4.5 + sc*0.004); if(ox<-20) ox = 310 + Math.random()*80;
    if(ox>25 && ox<62 && y>100) {
      dead = true; const finalSc = Math.floor(sc/4);
      showToast("🦖 O‘yin tugadi! Rekord: " + finalSc);
      submitRecord(finalSc);
    }
    ctx.clearRect(0,0,300,170);
    ctx.fillStyle="#e2e8f0"; ctx.fillRect(0,145,300,25);
    ctx.font="28px sans-serif"; ctx.fillText("🦖", 35, y+18); ctx.fillText("⛄", ox, 143);
  }, 30);
  return ()=>clearInterval(tm);
}

// ==========================================
// 19. UCHUVCHI SANTA / FLAPPY (REKORDLI)
// ==========================================
function runFlappy(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Ball: <b id="flSc">0</b></div>
    <canvas id="flC" width="300" height="230" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;"></canvas>`;
  const c = el.querySelector("#flC"), ctx = c.getContext("2d");
  let y=110, vy=0, px=300, gap=80, sc=0, dead=false;
  c.onclick = ()=>{ if(dead){ dead=false; y=110; vy=0; px=300; sc=0; } else vy=-6.2; };
  const tm = setInterval(()=>{
    if(dead) return;
    vy+=0.42; y+=vy; px-=3.5;
    if(px<-30) { px=310; gap=50+Math.random()*100; sc++; el.querySelector("#flSc").textContent=sc; }
    if(y<0||y>220||(px<65&&px>25&&(y<gap||y>gap+72))) {
      dead=true; showToast("🎅 Natija: "+sc); submitRecord(sc);
    }
    ctx.clearRect(0,0,300,230);
    ctx.fillStyle="#16a34a"; ctx.fillRect(px,0,30,gap); ctx.fillRect(px,gap+72,30,230);
    ctx.font="24px sans-serif"; ctx.fillText("🎅", 38, y);
  }, 30);
  return ()=>clearInterval(tm);
}

// ==========================================
// 20. MUZ MINORASI / STACK (REKORDLI)
// ==========================================
function runStack(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Qavat: <b id="stSc">0</b></div>
    <canvas id="stC" width="300" height="220" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;"></canvas>
    <button class="btn btn-primary" id="stDrop">🧊 Qo‘yish</button>`;
  const c = el.querySelector("#stC"), ctx = c.getContext("2d");
  let base={x:100,w:100}, cur={x:0,w:100,d:4}, sc=0;
  function drop() {
    const left = Math.max(base.x, cur.x), right = Math.min(base.x+base.w, cur.x+cur.w);
    const nw = right - left;
    if (nw <= 4) { showToast("🧊 Minora quladi! Rekord: "+sc); submitRecord(sc); sc=0; base={x:100,w:100}; cur={x:0,w:100,d:4}; }
    else { sc++; base={x:left,w:nw}; cur={x:0,w:nw,d:4+sc*0.25}; }
    el.querySelector("#stSc").textContent=sc;
  }
  c.onclick=drop; el.querySelector("#stDrop").onclick=drop;
  const tm = setInterval(()=>{
    cur.x += cur.d; if(cur.x<0||cur.x+cur.w>300) cur.d*=-1;
    ctx.clearRect(0,0,300,220);
    ctx.fillStyle="#38bdf8"; ctx.fillRect(base.x, 160, base.w, 26);
    ctx.fillStyle="#bae6fd"; ctx.fillRect(cur.x, 128, cur.w, 26);
  }, 25);
  return ()=>clearInterval(tm);
}

// ==========================================
// 21. QOR TEPALIK / JUMP (REKORDLI)
// ==========================================
function runJump(el) {
  el.innerHTML = `<div style="text-align:center;margin-bottom:6px;">Balandlik: <b id="jpSc">0</b></div>
    <canvas id="jpC" width="300" height="240" style="display:block;margin:0 auto;background:#0f172a;border-radius:12px;touch-action:none;"></canvas>`;
  const c = el.querySelector("#jpC"), ctx = c.getContext("2d");
  let px=150, py=180, vy=-8, sc=0, plats=[{x:120,y:210},{x:60,y:150},{x:180,y:90},{x:110,y:30}];
  c.onpointermove = (e)=>{ const r=c.getBoundingClientRect(); px=e.clientX-r.left; };
  const tm = setInterval(()=>{
    vy+=0.4; py+=vy;
    if(py<100) { const dy=100-py; py=100; sc+=Math.round(dy); plats.forEach(p=>p.y+=dy); }
    plats.forEach(p=>{
      if(vy>0 && py>p.y-14 && py<p.y+6 && px>p.x-25 && px<p.x+55) vy=-9.5;
      if(p.y>240) { p.y=0; p.x=20+Math.random()*210; }
    });
    if(py>250) { showToast("⛷️ Rekord: "+sc); submitRecord(sc); py=180; vy=-8; sc=0; }
    el.querySelector("#jpSc").textContent=sc;
    ctx.clearRect(0,0,300,240);
    ctx.fillStyle="#38bdf8"; plats.forEach(p=>ctx.fillRect(p.x,p.y,60,8));
    ctx.font="24px sans-serif"; ctx.fillText("⛷️", px-12, py);
  }, 30);
  return ()=>clearInterval(tm);
}

// ==========================================
// 22. 10 SONIYADA BOSISH (REKORDLI)
// ==========================================
function runSpeed10(el) {
  let cnt=0, left=10, tm=null;
  el.innerHTML = `<div style="text-align:center;margin-bottom:10px;">Vaqt: <b id="spTm">10</b>s | Bosishlar: <b id="spCn">0</b></div>
    <button id="spBtn" style="width:100%;height:170px;border-radius:18px;border:none;background:linear-gradient(135deg,#f59e0b,#ef4444);color:#fff;font-size:26px;font-weight:900;cursor:pointer;">🔥 TEZ BOS!</button>`;
  el.querySelector("#spBtn").onclick = () => {
    if (!tm && left===10) {
      tm = setInterval(()=>{
        left--; el.querySelector("#spTm").textContent=left;
        if(left<=0) { clearInterval(tm); tm=null; showToast("🔥 10 soniyada: "+cnt); submitRecord(cnt); left=10; cnt=0; }
      }, 1000);
    }
    if (left>0) { cnt++; el.querySelector("#spCn").textContent=cnt; }
  };
  return ()=>clearInterval(tm);
}
