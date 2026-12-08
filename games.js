/* ============================================================================
 * PAUK ARCHA ULTIMATE — 70 PLAYABLE MINI APP GAMES + SEASONAL AUDIO ENGINE
 * ============================================================================ */

window.SeasonAudio = (() => {
  let ctx = null;
  let timer = null;
  let enabled = false;
  let currentSeason = 'winter';

  const MELODIES = {
    winter: { tempo: 380, wave: 'sine', notes: [523.25, 659.25, 783.99, 1046.5, 783.99, 659.25, 587.33, 698.46] },
    autumn: { tempo: 460, wave: 'triangle', notes: [293.66, 349.23, 440.0, 392.0, 329.63, 392.0, 440.0, 293.66] },
    summer: { tempo: 260, wave: 'square', notes: [392.0, 493.88, 587.33, 659.25, 587.33, 493.88, 523.25, 587.33] },
    spring: { tempo: 320, wave: 'sine', notes: [440.0, 554.37, 659.25, 880.0, 659.25, 554.37, 587.33, 739.99] },
  };

  function playNote(freq, wave, dur) {
    if (!ctx) return;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = wave;
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(0.04, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.0008, ctx.currentTime + dur);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + dur);
  }

  function start(season) {
    currentSeason = season || currentSeason;
    if (!enabled) return;
    stopLoop();
    try {
      if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
      if (ctx.state === 'suspended') ctx.resume();
    } catch (_) { return; }
    const m = MELODIES[currentSeason] || MELODIES.winter;
    let idx = 0;
    timer = setInterval(() => {
      if (!enabled) return;
      playNote(m.notes[idx % m.notes.length], m.wave, m.tempo / 1000 * 0.9);
      idx++;
    }, m.tempo);
  }

  function stopLoop() {
    if (timer) { clearInterval(timer); timer = null; }
  }

  return {
    setSeason(s) { currentSeason = s; if (enabled) start(s); },
    toggle() {
      enabled = !enabled;
      if (enabled) start(currentSeason); else stopLoop();
      return enabled;
    },
    isEnabled: () => enabled,
  };
})();

/* ============================================================================
 * COMPLETE GAME CATALOG (73 GAMES ACROSS 6 PLAYABLE SECTIONS)
 * ============================================================================ */
window.PAUK_CATALOG = {
  group: [
    { id: 'grp_mafia', name: 'Mafiya', icon: '🕵️‍♂️', cmd: '/mafia', desc: "Guruhda tun/kun bosqichli klassik Mafiya. Rollar bot orqali shaxsiy chatga boradi." },
    { id: 'grp_soz', name: "So'z zanjiri", icon: '🔤', cmd: '/soz', desc: "Oxirgi harfdan yangi o'zbekcha so'z toping! Har bir to'g'ri so'z +5 tanga." },
    { id: 'grp_viktorina', name: 'Viktorina', icon: '🧠', cmd: '/viktorina', desc: "Guruhda 7 savollik tezkor bellashuv. Eng tez topgan ko'proq ball oladi!" },
  ],
  records: [
    { id: 'dino', name: 'Dino yugurish', icon: '🦖', desc: 'Chrome Dino kabi sakrab kaktuslardan o‘ting' },
    { id: 'flappy', name: 'Flappy Bird', icon: '🐦', desc: 'Quvurlar orasidan uchib rekord qo‘ying' },
    { id: 'doodle', name: 'Doodle Jump', icon: '🦘', desc: 'Platformalardan yuqoriga sakrab chiqing' },
    { id: 'snake', name: 'Snake (ilon)', icon: '🐍', desc: 'Olmalarni yeb ilonni uzaytiring' },
    { id: 'subway', name: 'Subway yugurish', icon: '🚇', desc: '3 yo‘lakli cheksiz yugurish va tanga yig‘ish' },
    { id: 'stack', name: 'Stack', icon: '🧱', desc: 'Bloklarni aniq ustma-ust taxlang' },
    { id: 'clicker', name: 'Clicker', icon: '⚡', desc: '15 soniyada maksimal tezlikda bosing!' },
  ],
  twoPlayer: [
    { id: 'p2_stickman', name: 'Stickman jang', icon: '🤺', desc: '2 kishilik qilich va sakrash jangi' },
    { id: 'p2_rps', name: "Tosh-qaychi-qog'oz", icon: '✂️', desc: 'Bitta telefonda 5 raundlik duel' },
    { id: 'p2_ttt', name: 'Krestik-nolik', icon: '⭕', desc: 'Klassik 3x3 X va O bellashuvi' },
    { id: 'p2_tug', name: 'Arqon tortish', icon: '🪢', desc: 'Kim tezroq bossa, arqonni o‘ziga tortadi' },
    { id: 'p2_pong', name: 'Ping-pong', icon: '🏓', desc: 'Yuqori va pastki raketka bilan to‘p urish' },
    { id: 'p2_hockey', name: 'Air hockey', icon: '🏒', desc: 'Tezkor muz shayba darvoza jangi' },
    { id: 'p2_tank', name: 'Tank jangi', icon: '🪖', desc: 'Ikki tank bir-biriga o‘q uzadi' },
    { id: 'p2_react', name: 'Tezkor reaksiya', icon: '🚨', desc: 'Yashil yonganda kim birinchi bosadi!' },
    { id: 'p2_c4', name: '4 ta qatorga', icon: '🔴', desc: 'Connect 4 — 4 ta toshni qatorga tizing' },
    { id: 'p2_football', name: 'Stol futboli', icon: '⚽', desc: '2 kishilik tezkor gol urish' },
    { id: 'p2_duel', name: 'Duel (otishma)', icon: '🤠', desc: 'Signal berilganda birinchi bo‘lib oting!' },
  ],
  seasons: {
    winter: [
      { id: 'w_snowball', name: "Qor to'pi otish", icon: '⛄', desc: 'Nishonlarga qor to‘pi otib ball yig‘ing' },
      { id: 'w_skate', name: 'Konkida yugurish', icon: '⛸️', desc: 'Muz to‘siqlaridan chap-o‘ng qoching' },
      { id: 'w_snowman', name: 'Qorbobo yasash', icon: '☃️', desc: 'To‘g‘ri qismlarni ketma-ket taxlang' },
      { id: 'w_gifts', name: "Sovg'alarni ushlash", icon: '🎁', desc: 'Sovg‘alarni ushlang, muzdan qoching' },
      { id: 'w_penguin', name: 'Muzda sirpanish', icon: '🐧', desc: 'Pingvin bilan baliq yig‘ib sirpaning' },
    ],
    autumn: [
      { id: 'a_leaves', name: "Barglarni yig'ish", icon: '🍁', desc: 'Oltin barglarni savatga yig‘ing' },
      { id: 'a_mushroom', name: "Qo'ziqorin terish", icon: '🍄', desc: 'Foydali qo‘ziqorinlarni bosing, zaharlisini emas' },
      { id: 'a_pumpkin', name: "Qovoq o'ymachiligi", icon: '🎃', desc: 'Belgilangan nuqtalarni tezda o‘yib chiqing' },
      { id: 'a_rain', name: "Yomg'irdan qochish", icon: '🌧️', desc: 'Yomg‘ir va chaqmoqdan soyabon bilan qoching' },
      { id: 'a_apple', name: 'Olma terish', icon: '🍎', desc: 'Pishgan olmalarni ushlang' },
    ],
    summer: [
      { id: 's_volley', name: 'Plyajda voleybol', icon: '🏐', desc: 'To‘pni qumga tushirmay qaytarib turing' },
      { id: 's_icecream', name: "Muzqaymoq yig'ish", icon: '🍦', desc: 'Muzqaymoq sharchalarini baland taxlang' },
      { id: 's_swim', name: 'Suzish poygasi', icon: '🏊', desc: 'Chap-o‘ng bosib raqibdan oldin finishga yeting' },
      { id: 's_watermelon', name: 'Tarvuz kesish', icon: '🍉', desc: 'Uchayotgan tarvuzlarni barmoq bilan kesing' },
      { id: 's_surf', name: 'Sörf', icon: '🏄', desc: 'To‘lqinlarda muvozanat saqlab uching' },
    ],
    spring: [
      { id: 'sp_flower', name: "Gul ekish va o'stirish", icon: '🌷', desc: 'Gullar va quyoshga suv quyib o‘stiring' },
      { id: 'sp_butterfly', name: 'Kapalak ushlash', icon: '🦋', desc: 'Uchayotgan kapalaklarni tezda tuting' },
      { id: 'sp_kite', name: 'Uçurtma uchirish', icon: '🪁', desc: 'Shamol oqimida varrakni baland tuting' },
      { id: 'sp_nest', name: 'Qushlar uyasi', icon: '🪺', desc: 'Bir xil qushlar juftini toping' },
      { id: 'sp_raindrop', name: "Yomg'ir tomchilari", icon: '💧', desc: 'Toza bahor tomchilarini chelakka yig‘ing' },
    ],
  },
  solo: [
    { id: 'solo_sudoku', name: 'Sudoku', icon: '🔢', desc: '4x4 tezkor mantiqiy Sudoku' },
    { id: 'solo_2048', name: '2048', icon: '🧩', desc: 'Raqamlarni qo‘shib 2048 ga yeting' },
    { id: 'solo_memory', name: 'Xotira (juft topish)', icon: '🃏', desc: 'Barcha juft kartalarni oching' },
    { id: 'solo_hangman', name: 'Sartarosh (Hangman)', icon: '🪢', desc: 'O‘zbekcha yashirin so‘zni toping' },
    { id: 'solo_wordle', name: 'Wordle (kunlik so‘z)', icon: '🟩', desc: '5 harfli o‘zbekcha so‘zni 6 urinishda toping' },
    { id: 'solo_jigsaw', name: 'Pazl (jigsaw)', icon: '🖼️', desc: '3x3 slayd pazlni to‘g‘ri tartibda yig‘ing' },
    { id: 'solo_mines', name: 'Minesweeper', icon: '💣', desc: 'Minalarga tushmay kataklarni oching' },
    { id: 'solo_tetris', name: 'Tetris', icon: '🟦', desc: 'Klassik tushuvchi figuralar o‘yini' },
    { id: 'solo_bubble', name: 'Bubble shooter', icon: '🫧', desc: 'Bir xil rangli pufaklarni nishonga oling' },
    { id: 'solo_match3', name: 'Match-3', icon: '🍬', desc: '3 ta bir xil shirinlikni qatorga tizing' },
    { id: 'solo_maze', name: 'Labirint', icon: '🌀', desc: 'Chiqish eshigigacha yo‘l toping' },
    { id: 'solo_solitaire', name: 'Solitaire', icon: '♠️', desc: 'Tezkor karta piramidasini yeching' },
    { id: 'solo_quiz', name: 'Viktorina', icon: '🎓', desc: 'Qiziqarli savol-javob sinovi' },
    { id: 'solo_block', name: 'Block puzzle', icon: '🟧', desc: '8x8 taxtaga blok joylab qator yo‘qoting' },
    { id: 'solo_ballsort', name: 'Sharik saralash', icon: '🧪', desc: 'Rangli shariklarni kolbalarga ajrating' },
    { id: 'solo_pet', name: 'Virtual uy hayvoni', icon: '🐱', desc: 'Pauk-mushukchani boqing, o‘ynating va parvarishlang' },
    { id: 'solo_riddles', name: 'Topishmoqlar', icon: '💡', desc: 'O‘zbek xalq topishmoqlarini toping' },
  ],
  online: [
    { id: 'on_checkers', name: 'Shashka', icon: '⚫', desc: '8x8 online shashka bellashuvi' },
    { id: 'on_chess', name: 'Shaxmat', icon: '♟️', desc: '8x8 online shaxmat taxtasi' },
    { id: 'on_battleship', name: 'Dengiz jangi', icon: '🚢', desc: 'Raqib kemalarini topib cho‘ktiring' },
    { id: 'on_ttt', name: 'Krestik-nolik (online)', icon: '❌', desc: 'Do‘st bilan real-time X-O' },
    { id: 'on_c4', name: '4 ta qatorga', icon: '🟡', desc: 'Online Connect 4 bellashuvi' },
    { id: 'on_domino', name: 'Domino', icon: '🁣', desc: 'Toshlarni moslab birinchi bo‘lib tugating' },
    { id: 'on_durak', name: 'Durak (karta)', icon: '🃏', desc: 'Hujum va himoya karta o‘yini' },
    { id: 'on_uno', name: 'Uno karta', icon: '🟥', desc: 'Rang yoki raqamni moslab kartalarni tashlang' },
    { id: 'on_nard', name: 'Backgammon (nard)', icon: '🎲', desc: 'Zarni tashlab toshlarni finishga olib chiqing' },
    { id: 'on_quiz', name: 'Viktorina duel', icon: '⚔️', desc: '5 savollik real-time bilim dueli' },
    { id: 'on_skribbl', name: 'Rasm chizib topish', icon: '🎨', desc: 'Biri chizadi, ikkinchisi topadi (Skribbl)' },
    { id: 'on_race', name: 'Poyga (online)', icon: '🏎️', desc: 'Tezlik bosib finishga birinchi yeting' },
    { id: 'on_math', name: 'Tezkor matematika', icon: '➕', desc: 'Misolni kim tezroq yechadi?' },
    { id: 'on_word', name: "So'z topish bellashuvi", icon: '📝', desc: 'Aralash harflardan so‘z tuzing' },
    { id: 'on_tank', name: 'Tank jangi (online)', icon: '💥', desc: 'Real-time online tank otishmasi' },
  ],
};

/* ============================================================================
 * GAME LAUNCHER & SHARED HELPERS
 * ============================================================================ */
window.PaukGames = (() => {
  const UZ_WORDS = ['ARCHA', 'QORBO', 'YULDU', 'KITOB', 'QUYOS', 'OLMA', 'BAHOR', 'PAUK', 'DARAX', 'SHAMO', 'TOG', 'OSMON', 'DARYO', 'BALIQ'];
  const UZ_WORDLE = ['ARCHA', 'KITOB', 'OSMON', 'DARYO', 'BAHOR', 'BALIQ', 'CHOYX', 'PAXTA', 'GULLA', 'QORLI'];
  const UZ_QUIZ = [
    { q: "O'zbekiston mustaqilligi qaysi yili e'lon qilingan?", a: ['1990', '1991', '1992', '1989'], c: 1 },
    { q: "Yangi yil qaysi sanada kirib keladi?", a: ['31-dekabr', '1-yanvar', '21-mart', '1-dekabr'], c: 1 },
    { q: "Eng katta qit'a qaysi?", a: ['Afrika', 'Yevropa', 'Osiyo', 'Amerika'], c: 2 },
    { q: "Suv necha gradusda qaynaydi?", a: ['90°C', '100°C', '80°C', '120°C'], c: 1 },
    { q: "Bir haftada necha soat bor?", a: ['144', '168', '120', '192'], c: 1 },
    { q: "O'rgimchakning nechta oyog'i bor?", a: ['6', '8', '10', '4'], c: 1 },
    { q: "Eng tez hayvon qaysi?", a: ['Sher', 'Gepard', 'Burgut', 'Bo‘ri'], c: 1 },
    { q: "Alisher Navoiy qaysi shaharda tug'ilgan?", a: ['Samarqand', 'Hirot', 'Buxoro', 'Toshkent'], c: 1 },
  ];
  const UZ_RIDDLES = [
    { q: "Qishda oq ko'ylak kiyar, bahorda yechib tashlar. U nima?", a: ['Qor', 'Archa', 'Bulut', 'Muz'], c: 0 },
    { q: "Qo'li yo'q, oyog'i yo'q, lekin eshikni ochadi.", a: ['Shamol', 'Suv', 'Kalit', 'Olov'], c: 0 },
    { q: "Kechasi chiqar, kunduzi yashirinar, osmonni bezar.", a: ['Quyosh', 'Yulduzlar', 'Bulut', 'Qush'], c: 1 },
    { q: "O'zi bitta, ko'zi mingta.", a: ['Elak', 'Kitob', 'Archa', 'Oyna'], c: 0 },
    { q: "Qishda ham, yozda ham bir xil yashil kiyimda.", a: ['Terak', 'Archa', 'Olma', 'Chinor'], c: 1 },
    { q: "Tili yo'q, lekin hammani gapirtirar va o'rgatar.", a: ['Telefon', 'Kitob', 'Ruchka', 'Soat'], c: 1 },
  ];

  function mkCanvas(container, w = 340, h = 420, bg = '#0b1020') {
    const wrap = document.createElement('div');
    wrap.style.cssText = 'display:flex;flex-direction:column;align-items:center;gap:8px;width:100%;';
    const hud = document.createElement('div');
    hud.className = 'game-hud';
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    canvas.style.cssText = `width:100%;max-width:${w}px;height:auto;background:${bg};border-radius:16px;border:1px solid rgba(255,255,255,0.15);touch-action:none;display:block;`;
    wrap.appendChild(hud);
    wrap.appendChild(canvas);
    container.innerHTML = '';
    container.appendChild(wrap);
    return { wrap, hud, canvas, ctx: canvas.getContext('2d') };
  }

  function addTouchControls(wrap, buttons) {
    const row = document.createElement('div');
    row.style.cssText = 'display:flex;gap:8px;justify-content:center;flex-wrap:wrap;width:100%;max-width:340px;';
    buttons.forEach(b => {
      const btn = document.createElement('button');
      btn.className = 'g-ctrl-btn';
      btn.textContent = b.label;
      if (b.onDown) {
        btn.addEventListener('pointerdown', e => { e.preventDefault(); b.onDown(); });
        btn.addEventListener('pointerup', e => { e.preventDefault(); if (b.onUp) b.onUp(); });
        btn.addEventListener('pointerleave', () => { if (b.onUp) b.onUp(); });
      } else if (b.onClick) {
        btn.addEventListener('click', b.onClick);
      }
      row.appendChild(btn);
    });
    wrap.appendChild(row);
    return row;
  }

  // ==========================================================================
  // SECTION 2: 7 RECORD GAMES
  // ==========================================================================
  function drawRightDino(ctx, x, y, legPhase) {
    ctx.save();
    ctx.translate(x, y);
    ctx.fillStyle = '#22c55e';
    // Tail (left)
    ctx.fillRect(0, 14, 10, 6);
    ctx.fillRect(4, 10, 8, 8);
    // Body
    ctx.fillRect(10, 8, 16, 18);
    // Head facing RIGHT
    ctx.fillRect(18, -2, 18, 12);
    ctx.fillStyle = '#16a34a';
    ctx.fillRect(22, 7, 12, 3); // jaw
    // Eye
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(28, 1, 3, 3);
    // Tiny arm facing right
    ctx.fillStyle = '#22c55e';
    ctx.fillRect(26, 15, 6, 3);
    // Animated legs
    const l1 = Math.sin(legPhase) > 0 ? 6 : 2;
    const l2 = Math.sin(legPhase) > 0 ? 2 : 6;
    ctx.fillRect(12, 26, 4, l1);
    ctx.fillRect(20, 26, 4, l2);
    ctx.restore();
  }

  function gameDino(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 340, 260, '#0b1324');
    let raf = 0, alive = true, score = 0, speed = 4.4;
    let py = 190, vy = 0, grounded = true, tick = 0;
    const obs = [];

    function jump() { if (grounded && alive) { vy = -11.8; grounded = false; } }
    canvas.addEventListener('pointerdown', jump);
    addTouchControls(wrap, [{ label: '🦖 SAKRASH', onDown: jump }]);

    function loop() {
      if (!alive) return;
      tick++; score = Math.floor(tick / 4); speed = 4.4 + Math.min(5.5, score / 85);
      vy += 0.62; py += vy;
      if (py >= 190) { py = 190; vy = 0; grounded = true; }
      if (tick % Math.max(36, 70 - Math.floor(score / 15)) === 0) {
        const isBird = score > 80 && Math.random() < 0.28;
        obs.push({ x: 360, w: isBird ? 26 : 16 + Math.random() * 12, h: isBird ? 14 : 26 + Math.random() * 18, yOff: isBird ? 38 : 0, isBird });
      }
      const isNight = Math.floor(score / 120) % 2 === 1;
      ctx.fillStyle = isNight ? '#090d1a' : '#0f1d36';
      ctx.fillRect(0, 0, 340, 260);
      ctx.fillStyle = '#1e293b'; ctx.fillRect(0, 222, 340, 38);
      ctx.strokeStyle = '#ff2a4b'; ctx.beginPath(); ctx.moveTo(0, 222); ctx.lineTo(340, 222); ctx.stroke();

      drawRightDino(ctx, 42, py, tick * 0.35);
      for (let i = obs.length - 1; i >= 0; i--) {
        const o = obs[i]; o.x -= speed;
        const oy = 222 - o.h - o.yOff;
        if (o.isBird) {
          ctx.fillStyle = '#f97316';
          ctx.fillRect(o.x, oy, o.w, 8);
          ctx.fillRect(o.x + 6, oy + (tick % 12 < 6 ? -6 : 6), 10, 6);
        } else {
          ctx.fillStyle = '#10b981'; ctx.fillRect(o.x, oy, o.w, o.h);
          ctx.fillRect(o.x - 4, oy + 6, 4, 10); ctx.fillRect(o.x + o.w, oy + 9, 4, 8);
        }
        if (o.x < 72 && o.x + o.w > 48 && py + 28 > oy && py < oy + o.h) {
          alive = false;
          hud.innerHTML = `<span>💥 Tugadi! Ball: <b>${score}</b></span>`;
          onFinish(score);
          return;
        }
        if (o.x < -30) obs.splice(i, 1);
      }
      hud.innerHTML = `<span>🦖 Dino</span><span>Ball: <b>${score}</b></span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameFlappy(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 340, 380, '#0c1b33');
    let raf = 0, alive = true, score = 0, by = 160, vy = 0, tick = 0;
    const pipes = [];
    const flap = () => { if (alive) vy = -6.5; };
    canvas.addEventListener('pointerdown', flap);
    addTouchControls(wrap, [{ label: '🐦 QANOT QOQISH', onDown: flap }]);

    function loop() {
      if (!alive) return;
      tick++; vy += 0.34; by += vy;
      if (tick % 85 === 0) {
        const gapY = 85 + Math.random() * 170;
        pipes.push({ x: 350, gapY, gap: 108, passed: false });
      }
      ctx.clearRect(0, 0, 340, 380);
      for (let i = pipes.length - 1; i >= 0; i--) {
        const p = pipes[i]; p.x -= 2.6;
        ctx.fillStyle = '#10b981';
        ctx.fillRect(p.x, 0, 44, p.gapY - p.gap / 2);
        ctx.fillRect(p.x, p.gapY + p.gap / 2, 44, 380);
        if (!p.passed && p.x + 44 < 80) { p.passed = true; score += 10; }
        if (88 > p.x && 64 < p.x + 44 && (by < p.gapY - p.gap / 2 || by + 22 > p.gapY + p.gap / 2)) {
          alive = false; onFinish(score); return;
        }
        if (p.x < -50) pipes.splice(i, 1);
      }
      if (by < 0 || by > 365) { alive = false; onFinish(score); return; }
      ctx.save();
      ctx.translate(76, by + 10);
      ctx.rotate(Math.max(-0.5, Math.min(0.6, vy * 0.08)));
      ctx.fillStyle = '#fbbf24'; ctx.beginPath(); ctx.arc(0, 0, 12, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fef3c7'; ctx.beginPath(); ctx.ellipse(-3, tick % 10 < 5 ? -3 : 3, 7, 4, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(5, -4, 4, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#0f172a'; ctx.beginPath(); ctx.arc(6, -4, 2, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#ef4444'; ctx.beginPath(); ctx.moveTo(10, -1); ctx.lineTo(18, 2); ctx.lineTo(10, 5); ctx.closePath(); ctx.fill();
      ctx.restore();
      hud.innerHTML = `<span>🐦 Flappy</span><span>Ball: <b>${score}</b></span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameDoodle(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 340, 400, '#0f172a');
    let raf = 0, alive = true, score = 0, px = 160, py = 300, vy = -9, dir = 0;
    const plats = Array.from({ length: 8 }, (_, i) => ({ x: Math.random() * 260, y: 370 - i * 50, w: 68 }));
    plats[0] = { x: 130, y: 360, w: 80 };
    addTouchControls(wrap, [
      { label: '⬅️ CHAP', onDown: () => dir = -1, onUp: () => dir = 0 },
      { label: 'O‘NG ➡️', onDown: () => dir = 1, onUp: () => dir = 0 },
    ]);
    canvas.addEventListener('pointermove', e => {
      const r = canvas.getBoundingClientRect();
      px = ((e.clientX - r.left) / r.width) * 340;
    });

    function loop() {
      if (!alive) return;
      px += dir * 5.5;
      if (px < -15) px = 340; if (px > 345) px = -10;
      vy += 0.35; py += vy;
      if (vy > 0) {
        for (const p of plats) {
          if (px + 14 > p.x && px - 14 < p.x + p.w && py + 16 >= p.y && py + 16 <= p.y + 14) {
            vy = -9.6;
          }
        }
      }
      if (py < 150) {
        const diff = 150 - py; py = 150; score += Math.floor(diff / 2);
        for (const p of plats) {
          p.y += diff;
          if (p.y > 400) { p.y = 0; p.x = Math.random() * 260; }
        }
      }
      if (py > 410) { alive = false; onFinish(score); return; }
      ctx.clearRect(0, 0, 340, 400);
      ctx.fillStyle = '#38bdf8';
      plats.forEach(p => ctx.fillRect(p.x, p.y, p.w, 10));
      ctx.font = '26px sans-serif'; ctx.fillText('🦘', px - 13, py + 14);
      hud.innerHTML = `<span>🦘 Doodle Jump</span><span>Ball: <b>${score}</b></span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameSnake(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 320, 320, '#09111f');
    const S = 16, N = 20;
    let snake = [{ x: 10, y: 10 }, { x: 9, y: 10 }, { x: 8, y: 10 }];
    let dir = { x: 1, y: 0 }, food = { x: 14, y: 10 }, score = 0, alive = true;
    const setD = (x, y) => { if (dir.x !== -x && dir.y !== -y) dir = { x, y }; };
    addTouchControls(wrap, [
      { label: '⬆️', onDown: () => setD(0, -1) },
      { label: '⬅️', onDown: () => setD(-1, 0) },
      { label: '⬇️', onDown: () => setD(0, 1) },
      { label: '➡️', onDown: () => setD(1, 0) },
    ]);
    const iv = setInterval(() => {
      if (!alive) return;
      const head = { x: (snake[0].x + dir.x + N) % N, y: (snake[0].y + dir.y + N) % N };
      if (snake.some(s => s.x === head.x && s.y === head.y)) {
        alive = false; clearInterval(iv); onFinish(score); return;
      }
      snake.unshift(head);
      if (head.x === food.x && head.y === food.y) {
        score += 10;
        food = { x: Math.floor(Math.random() * N), y: Math.floor(Math.random() * N) };
      } else snake.pop();

      ctx.clearRect(0, 0, 320, 320);
      ctx.fillStyle = '#ff2a4b'; ctx.fillRect(food.x * S + 2, food.y * S + 2, S - 4, S - 4);
      snake.forEach((s, i) => {
        ctx.fillStyle = i === 0 ? '#ffd166' : '#22c55e';
        ctx.fillRect(s.x * S + 1, s.y * S + 1, S - 2, S - 2);
      });
      hud.innerHTML = `<span>🐍 Snake</span><span>Ball: <b>${score}</b></span>`;
    }, 125);
    return () => { alive = false; clearInterval(iv); };
  }

  function gameSubway(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 340, 380, '#111827');
    const lanes = [65, 170, 275];
    let lane = 1, raf = 0, alive = true, score = 0, tick = 0, items = [];
    const move = d => { lane = Math.max(0, Math.min(2, lane + d)); };
    addTouchControls(wrap, [
      { label: '⬅️ CHAP YO‘LAK', onDown: () => move(-1) },
      { label: 'O‘NG YO‘LAK ➡️', onDown: () => move(1) },
    ]);
    function loop() {
      if (!alive) return;
      tick++; if (tick % 6 === 0) score++;
      if (tick % 28 === 0) {
        items.push({ lane: Math.floor(Math.random() * 3), y: -30, type: Math.random() < 0.35 ? 'coin' : 'train' });
      }
      ctx.clearRect(0, 0, 340, 380);
      ctx.strokeStyle = 'rgba(255,255,255,0.12)'; ctx.setLineDash([12, 12]);
      [118, 222].forEach(x => { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 380); ctx.stroke(); });
      ctx.setLineDash([]);
      const spd = 4.5 + Math.min(5, score / 120);
      for (let i = items.length - 1; i >= 0; i--) {
        const it = items[i]; it.y += spd;
        ctx.font = it.type === 'coin' ? '22px sans-serif' : '32px sans-serif';
        ctx.fillText(it.type === 'coin' ? '🪙' : '🚇', lanes[it.lane] - 14, it.y);
        if (it.lane === lane && it.y > 300 && it.y < 345) {
          if (it.type === 'coin') { score += 15; items.splice(i, 1); continue; }
          else { alive = false; onFinish(score); return; }
        }
        if (it.y > 410) items.splice(i, 1);
      }
      ctx.save();
      const rx = lanes[lane], ry = 330;
      ctx.fillStyle = '#ef4444'; ctx.fillRect(rx - 10, ry - 14, 20, 22);
      ctx.fillStyle = '#fde68a'; ctx.beginPath(); ctx.arc(rx, ry - 22, 8, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#38bdf8'; ctx.fillRect(rx - 9, ry + 8, 7, tick % 12 < 6 ? 12 : 6); ctx.fillRect(rx + 2, ry + 8, 7, tick % 12 < 6 ? 6 : 12);
      ctx.restore();
      hud.innerHTML = `<span>🚇 Subway</span><span>Ball: <b>${score}</b></span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameStack(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 320, 380, '#101528');
    let blocks = [{ x: 80, w: 160, c: '#ff2a4b' }];
    let cur = { x: 20, w: 160, dir: 3.4, c: '#ffd166' };
    let score = 0, alive = true, raf = 0;

    function drop() {
      if (!alive) return;
      const top = blocks[blocks.length - 1];
      const left = Math.max(top.x, cur.x);
      const right = Math.min(top.x + top.w, cur.x + cur.w);
      const overlap = right - left;
      if (overlap <= 4) { alive = false; onFinish(score); return; }
      score += 10;
      const hue = (score * 9) % 360;
      blocks.push({ x: left, w: overlap, c: `hsl(${hue},85%,58%)` });
      if (blocks.length > 13) blocks.shift();
      cur = { x: 10, w: overlap, dir: (3.4 + score / 45) * (Math.random() < 0.5 ? 1 : -1), c: `hsl(${(hue + 25) % 360},85%,58%)` };
    }
    canvas.addEventListener('pointerdown', drop);
    addTouchControls(wrap, [{ label: '🧱 TASHLASH', onDown: drop }]);

    function loop() {
      if (!alive) return;
      cur.x += cur.dir;
      if (cur.x < 0) { cur.x = 0; cur.dir = Math.abs(cur.dir); }
      if (cur.x + cur.w > 320) { cur.x = 320 - cur.w; cur.dir = -Math.abs(cur.dir); }
      ctx.clearRect(0, 0, 320, 380);
      blocks.forEach((b, i) => {
        ctx.fillStyle = b.c;
        ctx.fillRect(b.x, 350 - i * 24, b.w, 22);
      });
      ctx.fillStyle = cur.c;
      ctx.fillRect(cur.x, 350 - blocks.length * 24, cur.w, 22);
      hud.innerHTML = `<span>🧱 Stack</span><span>Ball: <b>${score}</b></span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameClicker(container, onFinish) {
    let score = 0, left = 15, started = false, iv = null;
    container.innerHTML = `
      <div class="clicker-box">
        <div class="game-hud"><span>⚡ Turbo Clicker</span><span>Vaqt: <b id="clk-t">15s</b> | Ball: <b id="clk-s">0</b></span></div>
        <button id="clk-btn" class="clk-big-btn">🕷 BOS!<br><small>15 soniyada rekord qo‘ying</small></button>
      </div>`;
    const btn = container.querySelector('#clk-btn');
    const tEl = container.querySelector('#clk-t');
    const sEl = container.querySelector('#clk-s');
    btn.addEventListener('pointerdown', e => {
      e.preventDefault();
      if (left <= 0) return;
      if (!started) {
        started = true;
        iv = setInterval(() => {
          left--; tEl.textContent = left + 's';
          if (left <= 0) { clearInterval(iv); btn.disabled = true; onFinish(score); }
        }, 1000);
      }
      score++; sEl.textContent = score;
      btn.style.transform = 'scale(0.93)';
      setTimeout(() => btn.style.transform = 'scale(1)', 60);
    });
    return () => { if (iv) clearInterval(iv); };
  }

  // ==========================================================================
  // SECTION 3: 11 TWO-PLAYER SAME-PHONE GAMES
  // ==========================================================================
  function gameP2Tug(container, onFinish) {
    let pos = 50, done = false;
    container.innerHTML = `
      <div class="p2-split">
        <button class="p2-pad p2-top" id="tug1">🔴 1-O‘YINCHI (BOS!)</button>
        <div class="tug-track"><div class="tug-marker" id="tug-m" style="top:50%">🪢</div></div>
        <button class="p2-pad p2-bot" id="tug2">🔵 2-O‘YINCHI (BOS!)</button>
      </div>`;
    const m = container.querySelector('#tug-m');
    const upd = d => {
      if (done) return;
      pos = Math.max(5, Math.min(95, pos + d));
      m.style.top = pos + '%';
      if (pos <= 8 || pos >= 92) {
        done = true;
        const win = pos <= 8 ? '🔴 1-O‘yinchi' : '🔵 2-O‘yinchi';
        m.textContent = '🏆 ' + win;
        onFinish(50);
      }
    };
    container.querySelector('#tug1').addEventListener('pointerdown', () => upd(-4));
    container.querySelector('#tug2').addEventListener('pointerdown', () => upd(4));
    return () => {};
  }

  function gameP2React(container, onFinish, isDuel = false) {
    let state = 'wait', timer = null;
    container.innerHTML = `
      <div class="p2-split">
        <button class="p2-pad p2-top" id="r1">🔴 1-O‘YINCHI</button>
        <div class="react-mid" id="rmid">${isDuel ? '🤠 Kuting...' : '⏳ Qizil... Kuting!'}</div>
        <button class="p2-pad p2-bot" id="r2">🔵 2-O‘YINCHI</button>
      </div>`;
    const mid = container.querySelector('#rmid');
    timer = setTimeout(() => {
      state = 'go';
      mid.style.background = '#16a34a';
      mid.textContent = isDuel ? '🔫 OTING!' : '🟢 BOSING!';
    }, 1500 + Math.random() * 2500);

    const hit = p => {
      if (state === 'done') return;
      clearTimeout(timer);
      if (state === 'wait') {
        state = 'done';
        mid.style.background = '#dc2626';
        mid.textContent = `❌ ${p}-o‘yinchi erta bosdi! Raqib yutdi!`;
      } else {
        state = 'done';
        mid.textContent = `🏆 ${p}-O‘YINCHI G‘OLIB!`;
      }
      onFinish(40);
    };
    container.querySelector('#r1').addEventListener('pointerdown', () => hit(1));
    container.querySelector('#r2').addEventListener('pointerdown', () => hit(2));
    return () => clearTimeout(timer);
  }

  function gameP2RPS(container, onFinish) {
    const opts = ['🪨', '✂️', '📄'];
    let p1 = null, p2 = null, s1 = 0, s2 = 0;
    container.innerHTML = `
      <div class="p2-split">
        <div class="p2-row" id="rps1">${opts.map((o, i) => `<button class="rps-b" data-i="${i}">${o}</button>`).join('')}</div>
        <div class="react-mid" id="rps-m">🔴 0 : 0 🔵 — Ikkalangiz tanlang</div>
        <div class="p2-row" id="rps2">${opts.map((o, i) => `<button class="rps-b" data-i="${i}">${o}</button>`).join('')}</div>
      </div>`;
    const m = container.querySelector('#rps-m');
    function evalRound() {
      if (p1 === null || p2 === null) return;
      if (p1 === p2) m.textContent = `${opts[p1]} vs ${opts[p2]} — Durrang! (${s1}:${s2})`;
      else if ((p1 === 0 && p2 === 1) || (p1 === 1 && p2 === 2) || (p1 === 2 && p2 === 0)) {
        s1++; m.textContent = `${opts[p1]} vs ${opts[p2]} — 1-o‘yinchi! (${s1}:${s2})`;
      } else {
        s2++; m.textContent = `${opts[p1]} vs ${opts[p2]} — 2-o‘yinchi! (${s1}:${s2})`;
      }
      p1 = null; p2 = null;
      if (s1 >= 3 || s2 >= 3) { m.textContent = `🏆 ${s1 >= 3 ? '1-O‘yinchi' : '2-O‘yinchi'} g‘olib!`; onFinish(45); }
    }
    container.querySelectorAll('#rps1 .rps-b').forEach(b => b.onclick = () => { p1 = +b.dataset.i; evalRound(); });
    container.querySelectorAll('#rps2 .rps-b').forEach(b => b.onclick = () => { p2 = +b.dataset.i; evalRound(); });
    return () => {};
  }

  function gameTTT(container, onFinish, roomCtx = null) {
    let board = Array(9).fill(''), turn = 'X', done = false;
    const wins = [[0,1,2],[3,4,5],[6,7,8],[0,3,6],[1,4,7],[2,5,8],[0,4,8],[2,4,6]];
    container.innerHTML = `<div class="game-hud" id="ttt-h">Navbat: <b>X</b></div><div class="ttt-grid" id="ttt-g"></div>`;
    const g = container.querySelector('#ttt-g');
    const h = container.querySelector('#ttt-h');

    function checkWin() {
      for (const [a,b,c] of wins) {
        if (board[a] && board[a] === board[b] && board[a] === board[c]) {
          done = true; h.innerHTML = `🏆 G‘olib: <b>${board[a]}</b>!`; onFinish(50); return true;
        }
      }
      if (board.every(Boolean)) { done = true; h.innerHTML = '🤝 Durrang!'; onFinish(25); return true; }
      return false;
    }

    function render() {
      g.innerHTML = '';
      board.forEach((v, i) => {
        const c = document.createElement('button');
        c.className = 'ttt-cell';
        c.textContent = v;
        c.onclick = () => {
          if (done || board[i]) return;
          if (roomCtx && roomCtx.mySlot && ((roomCtx.mySlot === 1 && turn !== 'X') || (roomCtx.mySlot === 2 && turn !== 'O'))) return;
          board[i] = turn;
          turn = turn === 'X' ? 'O' : 'X';
          h.innerHTML = `Navbat: <b>${turn}</b>`;
          render();
          if (roomCtx) roomCtx.send({ type: 'state_sync', state: { board, turn } });
          if (!checkWin() && roomCtx && roomCtx.vsBot && turn === 'O') {
            setTimeout(() => {
              const empty = board.map((x, idx) => x ? -1 : idx).filter(x => x >= 0);
              if (empty.length && !done) {
                board[empty[Math.floor(Math.random() * empty.length)]] = 'O';
                turn = 'X'; h.innerHTML = `Navbat: <b>${turn}</b>`; render(); checkWin();
              }
            }, 350);
          }
        };
        g.appendChild(c);
      });
    }
    if (roomCtx) roomCtx.onMsg = msg => {
      if (msg.type === 'state_sync' && msg.state.board) {
        board = msg.state.board; turn = msg.state.turn;
        h.innerHTML = `Navbat: <b>${turn}</b>`; render(); checkWin();
      }
    };
    render();
    return () => {};
  }

  function gameConnect4(container, onFinish, roomCtx = null) {
    const R = 6, C = 7;
    let grid = Array.from({ length: R }, () => Array(C).fill(0));
    let turn = 1, done = false;
    container.innerHTML = `<div class="game-hud" id="c4-h">Navbat: 🔴 1-o‘yinchi</div><div class="c4-grid" id="c4-g"></div>`;
    const g = container.querySelector('#c4-g'), h = container.querySelector('#c4-h');

    function has4(p) {
      const dirs = [[1,0],[0,1],[1,1],[1,-1]];
      for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) if (grid[r][c] === p) {
        for (const [dr, dc] of dirs) {
          let cnt = 1;
          for (let k = 1; k < 4; k++) {
            const nr = r + dr * k, nc = c + dc * k;
            if (nr >= 0 && nr < R && nc >= 0 && nc < C && grid[nr][nc] === p) cnt++;
          }
          if (cnt === 4) return true;
        }
      }
      return false;
    }

    function drop(col) {
      if (done) return;
      for (let r = R - 1; r >= 0; r--) {
        if (!grid[r][col]) {
          grid[r][col] = turn;
          if (has4(turn)) { done = true; h.innerHTML = `🏆 ${turn === 1 ? '🔴 1-o‘yinchi' : '🟡 2-o‘yinchi'} g‘olib!`; onFinish(60); }
          else { turn = turn === 1 ? 2 : 1; h.innerHTML = `Navbat: ${turn === 1 ? '🔴 1-o‘yinchi' : '🟡 2-o‘yinchi'}`; }
          render();
          if (roomCtx) roomCtx.send({ type: 'state_sync', state: { grid, turn } });
          if (!done && roomCtx && roomCtx.vsBot && turn === 2) {
            setTimeout(() => {
              const cols = [0,1,2,3,4,5,6].filter(c => !grid[0][c]);
              if (cols.length) drop(cols[Math.floor(Math.random() * cols.length)]);
            }, 400);
          }
          return;
        }
      }
    }

    function render() {
      g.innerHTML = '';
      for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
        const d = document.createElement('button');
        d.className = 'c4-cell';
        d.textContent = grid[r][c] === 1 ? '🔴' : grid[r][c] === 2 ? '🟡' : '';
        d.onclick = () => {
          if (roomCtx && roomCtx.mySlot && roomCtx.mySlot !== turn) return;
          drop(c);
        };
        g.appendChild(d);
      }
    }
    if (roomCtx) roomCtx.onMsg = msg => {
      if (msg.type === 'state_sync' && msg.state.grid) {
        grid = msg.state.grid; turn = msg.state.turn; render();
      }
    };
    render();
    return () => {};
  }

  function gameP2Paddle(container, onFinish, mode = 'pong') {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 320, 400, mode === 'football' ? '#14532d' : '#0b1224');
    let p1 = 130, p2 = 130, bx = 160, by = 200, vx = 3.2, vy = 3.8, s1 = 0, s2 = 0, raf = 0, alive = true;
    const pw = mode === 'hockey' ? 56 : 70;
    canvas.addEventListener('pointermove', e => {
      const r = canvas.getBoundingClientRect();
      const x = ((e.clientX - r.left) / r.width) * 320 - pw / 2;
      const y = ((e.clientY - r.top) / r.height) * 400;
      if (y < 200) p1 = Math.max(8, Math.min(312 - pw, x));
      else p2 = Math.max(8, Math.min(312 - pw, x));
    });
    function loop() {
      if (!alive) return;
      bx += vx; by += vy;
      if (bx < 10 || bx > 310) vx = -vx;
      if (by < 34 && bx > p1 && bx < p1 + pw) { vy = Math.abs(vy) * 1.04; vx += (bx - (p1 + pw/2)) * 0.06; }
      if (by > 366 && bx > p2 && bx < p2 + pw) { vy = -Math.abs(vy) * 1.04; vx += (bx - (p2 + pw/2)) * 0.06; }
      if (by < 0) { s2++; bx = 160; by = 200; vy = 3.5; vx = (Math.random() - 0.5) * 5; }
      if (by > 400) { s1++; bx = 160; by = 200; vy = -3.5; vx = (Math.random() - 0.5) * 5; }
      if (s1 >= 5 || s2 >= 5) {
        alive = false;
        hud.innerHTML = `🏆 ${s1 >= 5 ? '🔴 Yuqori' : '🔵 Pastki'} g‘olib! (${s1}:${s2})`;
        onFinish(55); return;
      }
      ctx.clearRect(0, 0, 320, 400);
      ctx.strokeStyle = 'rgba(255,255,255,0.2)'; ctx.beginPath(); ctx.moveTo(0, 200); ctx.lineTo(320, 200); ctx.stroke();
      ctx.fillStyle = '#ff2a4b'; ctx.fillRect(p1, 18, pw, 12);
      ctx.fillStyle = '#38bdf8'; ctx.fillRect(p2, 370, pw, 12);
      ctx.fillStyle = '#ffd166'; ctx.beginPath(); ctx.arc(bx, by, 9, 0, Math.PI * 2); ctx.fill();
      hud.innerHTML = `<span>🔴 ${s1}</span><span>${mode === 'football' ? '⚽ Futbol' : mode === 'hockey' ? '🏒 Air Hockey' : '🏓 Ping-Pong'}</span><span>🔵 ${s2}</span>`;
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameP2Arena(container, onFinish, mode = 'tank', roomCtx = null) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 320, 360, '#111827');
    let p1 = { x: 160, y: 45, hp: 5 }, p2 = { x: 160, y: 315, hp: 5 }, bullets = [], raf = 0, alive = true;
    const shoot = who => {
      if (!alive) return;
      bullets.push({ x: who === 1 ? p1.x : p2.x, y: who === 1 ? p1.y + 18 : p2.y - 18, vy: who === 1 ? 6 : -6, who });
      if (roomCtx) roomCtx.send({ type: 'shoot', who, x: who === 1 ? p1.x : p2.x });
    };
    addTouchControls(wrap, [
      { label: '🔴 ⬅️', onDown: () => p1.x = Math.max(20, p1.x - 24) },
      { label: mode === 'stickman' ? '🔴 ⚔️ UR!' : '🔴 💥 OT!', onDown: () => shoot(1) },
      { label: '🔴 ➡️', onDown: () => p1.x = Math.min(300, p1.x + 24) },
      { label: '🔵 ⬅️', onDown: () => p2.x = Math.max(20, p2.x - 24) },
      { label: mode === 'stickman' ? '🔵 ⚔️ UR!' : '🔵 💥 OT!', onDown: () => shoot(2) },
      { label: '🔵 ➡️', onDown: () => p2.x = Math.min(300, p2.x + 24) },
    ]);
    if (roomCtx) roomCtx.onMsg = m => { if (m.type === 'shoot') bullets.push({ x: m.x, y: m.who === 1 ? 63 : 297, vy: m.who === 1 ? 6 : -6, who: m.who }); };

    let tick = 0;
    function loop() {
      if (!alive) return;
      tick++;
      if (roomCtx && roomCtx.vsBot && tick % 45 === 0) {
        p1.x = Math.max(30, Math.min(290, p1.x + (Math.random() - 0.5) * 90));
        shoot(1);
      }
      ctx.clearRect(0, 0, 320, 360);
      ctx.font = '28px sans-serif';
      ctx.fillText(mode === 'stickman' ? '🤺' : '🪖', p1.x - 14, p1.y + 10);
      ctx.fillText(mode === 'stickman' ? '🥷' : '🚜', p2.x - 14, p2.y + 10);
      for (let i = bullets.length - 1; i >= 0; i--) {
        const b = bullets[i]; b.y += b.vy;
        ctx.fillStyle = b.who === 1 ? '#ff2a4b' : '#38bdf8';
        ctx.beginPath(); ctx.arc(b.x, b.y, 5, 0, Math.PI * 2); ctx.fill();
        if (b.who === 1 && Math.abs(b.x - p2.x) < 20 && Math.abs(b.y - p2.y) < 18) { p2.hp--; bullets.splice(i, 1); continue; }
        if (b.who === 2 && Math.abs(b.x - p1.x) < 20 && Math.abs(b.y - p1.y) < 18) { p1.hp--; bullets.splice(i, 1); continue; }
        if (b.y < 0 || b.y > 360) bullets.splice(i, 1);
      }
      hud.innerHTML = `<span>🔴 HP: ${'❤️'.repeat(Math.max(0, p1.hp))}</span><span>🔵 HP: ${'💙'.repeat(Math.max(0, p2.hp))}</span>`;
      if (p1.hp <= 0 || p2.hp <= 0) {
        alive = false; hud.innerHTML = `🏆 ${p1.hp > 0 ? '🔴 1-O‘yinchi' : '🔵 2-O‘yinchi'} g‘olib!`; onFinish(60); return;
      }
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  // ==========================================================================
  // SECTION 4: 20 SEASONAL GAMES (5 Winter, 5 Autumn, 5 Summer, 5 Spring)
  // ==========================================================================

  function gameFruitSlash(container, onFinish) {
    const { hud, canvas, ctx } = mkCanvas(container, 340, 380, '#102a43');
    let fruits = [], trail = [], score = 0, lives = 3, tick = 0, alive = true, raf = 0, slicing = false;
    const pos = e => { const r = canvas.getBoundingClientRect(); return { x: ((e.clientX-r.left)/r.width)*340, y: ((e.clientY-r.top)/r.height)*380 }; };
    canvas.addEventListener('pointerdown', e => { slicing = true; trail = [pos(e)]; });
    canvas.addEventListener('pointerup', () => { slicing = false; trail = []; });
    canvas.addEventListener('pointermove', e => {
      if (!slicing) return;
      const p = pos(e); trail.push(p); if (trail.length > 10) trail.shift();
      for (let i = fruits.length - 1; i >= 0; i--) {
        if (Math.hypot(fruits[i].x - p.x, fruits[i].y - p.y) < 28) {
          if (fruits[i].bomb) lives--; else score += 15;
          fruits.splice(i, 1);
        }
      }
    });
    function loop() {
      if (!alive) return;
      tick++;
      if (tick % 32 === 0) {
        fruits.push({ x: 40 + Math.random() * 260, y: 380, vx: (Math.random() - 0.5) * 3.5, vy: -(9.5 + Math.random() * 2.5), bomb: Math.random() < 0.2 });
      }
      ctx.clearRect(0, 0, 340, 380);
      for (let i = fruits.length - 1; i >= 0; i--) {
        const f = fruits[i]; f.x += f.vx; f.y += f.vy; f.vy += 0.22;
        ctx.font = '30px sans-serif'; ctx.fillText(f.bomb ? '💣' : '🍉', f.x - 15, f.y + 10);
        if (f.y > 410) fruits.splice(i, 1);
      }
      if (trail.length > 1) {
        ctx.strokeStyle = '#38bdf8'; ctx.lineWidth = 5; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(trail[0].x, trail[0].y);
        trail.forEach(p => ctx.lineTo(p.x, p.y)); ctx.stroke();
      }
      hud.innerHTML = `<span>🍉 Tarvuz kesish</span><span>Ball: <b>${score}</b> | ${'❤️'.repeat(Math.max(0, lives))}</span>`;
      if (lives <= 0 || tick > 1200) { alive = false; onFinish(score); return; }
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameBubbleCannon(container, onFinish) {
    const { hud, canvas, ctx } = mkCanvas(container, 320, 380, '#0f172a');
    const cols = ['#ef4444','#38bdf8','#22c55e','#eab308'];
    let targets = Array.from({ length: 18 }, (_, i) => ({ x: 35 + (i % 6) * 50, y: 40 + Math.floor(i / 6) * 42, c: cols[i % 4] }));
    let curCol = cols[0], shot = null, score = 0, alive = true, raf = 0;
    canvas.addEventListener('pointerdown', e => {
      if (shot || !alive) return;
      const r = canvas.getBoundingClientRect();
      const tx = ((e.clientX - r.left) / r.width) * 320, ty = ((e.clientY - r.top) / r.height) * 380;
      const ang = Math.atan2(ty - 350, tx - 160);
      shot = { x: 160, y: 350, vx: Math.cos(ang) * 8, vy: Math.sin(ang) * 8, c: curCol };
      curCol = cols[Math.floor(Math.random() * cols.length)];
    });
    function loop() {
      if (!alive) return;
      ctx.clearRect(0, 0, 320, 380);
      targets.forEach(t => { ctx.fillStyle = t.c; ctx.beginPath(); ctx.arc(t.x, t.y, 16, 0, Math.PI * 2); ctx.fill(); });
      ctx.fillStyle = curCol; ctx.beginPath(); ctx.arc(160, 350, 14, 0, Math.PI * 2); ctx.fill();
      if (shot) {
        shot.x += shot.vx; shot.y += shot.vy;
        if (shot.x < 14 || shot.x > 306) shot.vx = -shot.vx;
        ctx.fillStyle = shot.c; ctx.beginPath(); ctx.arc(shot.x, shot.y, 12, 0, Math.PI * 2); ctx.fill();
        for (let i = targets.length - 1; i >= 0; i--) {
          if (Math.hypot(targets[i].x - shot.x, targets[i].y - shot.y) < 26) {
            if (targets[i].c === shot.c) { score += 20; targets.splice(i, 1); }
            shot = null; break;
          }
        }
        if (shot && shot.y < 10) shot = null;
      }
      hud.innerHTML = `<span>🫧 Bubble Cannon</span><span>Ball: <b>${score}</b></span>`;
      if (!targets.length) { alive = false; onFinish(score + 50); return; }
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  function gameSeasonArcade(container, onFinish, cfg) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 340, 380, cfg.bg);
    let px = 170, score = 0, lives = 3, raf = 0, alive = true, tick = 0, objs = [];
    canvas.addEventListener('pointermove', e => {
      const r = canvas.getBoundingClientRect();
      px = Math.max(20, Math.min(320, ((e.clientX - r.left) / r.width) * 340));
    });
    canvas.addEventListener('pointerdown', e => {
      const r = canvas.getBoundingClientRect();
      const tx = ((e.clientX - r.left) / r.width) * 340;
      const ty = ((e.clientY - r.top) / r.height) * 380;
      px = tx;
      if (cfg.mode === 'tap') {
        for (let i = objs.length - 1; i >= 0; i--) {
          if (Math.hypot(objs[i].x - tx, objs[i].y - ty) < 30) {
            if (objs[i].bad) { lives--; } else { score += 10; }
            objs.splice(i, 1);
          }
        }
      }
    });
    addTouchControls(wrap, [
      { label: '⬅️', onDown: () => px = Math.max(20, px - 34) },
      { label: cfg.mode === 'tap' ? '🎯 NISHONGA BOS' : '🎯 HARAKAT', onDown: () => {} },
      { label: '➡️', onDown: () => px = Math.min(320, px + 34) },
    ]);

    function loop() {
      if (!alive) return;
      tick++;
      if (tick % 24 === 0) {
        const bad = Math.random() < (cfg.badRate || 0.25);
        objs.push({
          x: 24 + Math.random() * 292,
          y: cfg.mode === 'tap' ? (40 + Math.random() * 280) : -20,
          vy: cfg.mode === 'tap' ? 0 : (2.6 + Math.random() * 2.5 + score / 140),
          ttl: 95,
          bad,
        });
      }
      ctx.clearRect(0, 0, 340, 380);
      for (let i = objs.length - 1; i >= 0; i--) {
        const o = objs[i]; o.y += o.vy; o.ttl--;
        ctx.font = '26px sans-serif';
        ctx.fillText(o.bad ? cfg.badIcon : cfg.goodIcon, o.x - 13, o.y + 10);
        if (cfg.mode === 'tap') {
          if (o.ttl <= 0) objs.splice(i, 1);
        } else {
          if (Math.abs(o.x - px) < 26 && Math.abs(o.y - 335) < 26) {
            if (o.bad) lives--; else score += 10;
            objs.splice(i, 1); continue;
          }
          if (o.y > 395) {
            if (!o.bad && cfg.missHurts) lives--;
            objs.splice(i, 1);
          }
        }
      }
      if (cfg.mode !== 'tap') {
        ctx.font = '32px sans-serif'; ctx.fillText(cfg.playerIcon, px - 16, 345);
      }
      hud.innerHTML = `<span>${cfg.title}</span><span>Ball: <b>${score}</b> | ${'❤️'.repeat(Math.max(0, lives))}</span>`;
      if (lives <= 0 || (cfg.mode === 'tap' && tick > 1100)) {
        alive = false; onFinish(score); return;
      }
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);
    return () => { alive = false; cancelAnimationFrame(raf); };
  }

  // ==========================================================================
  // SECTION 5: 17 SOLO GAMES
  // ==========================================================================
  function gameMemory(container, onFinish, emojis = ['🎄','🕷','🎁','⛄','⭐','🔥','💎','🔔']) {
    const deck = [...emojis, ...emojis].sort(() => Math.random() - 0.5);
    let open = [], matched = 0, moves = 0;
    container.innerHTML = `<div class="game-hud" id="mem-h">Urinishlar: 0</div><div class="mem-grid" id="mem-g"></div>`;
    const g = container.querySelector('#mem-g'), h = container.querySelector('#mem-h');
    deck.forEach((em, idx) => {
      const b = document.createElement('button');
      b.className = 'mem-card'; b.textContent = '❓';
      b.onclick = () => {
        if (open.length === 2 || b.classList.contains('done') || open.includes(b)) return;
        b.textContent = em; b.dataset.em = em; open.push(b);
        if (open.length === 2) {
          moves++; h.textContent = `Urinishlar: ${moves}`;
          if (open[0].dataset.em === open[1].dataset.em) {
            open.forEach(x => x.classList.add('done')); matched += 2; open = [];
            if (matched === deck.length) onFinish(Math.max(20, 120 - moves * 3));
          } else {
            const pair = open; open = [];
            setTimeout(() => pair.forEach(x => x.textContent = '❓'), 650);
          }
        }
      };
      g.appendChild(b);
    });
    return () => {};
  }

  function game2048(container, onFinish) {
    let b = Array(16).fill(0), score = 0;
    const addTile = () => {
      const emp = b.map((v, i) => v ? -1 : i).filter(i => i >= 0);
      if (emp.length) b[emp[Math.floor(Math.random() * emp.length)]] = Math.random() < 0.9 ? 2 : 4;
    };
    addTile(); addTile();
    container.innerHTML = `<div class="game-hud" id="g2048-h">2048 | Ball: <b>0</b></div><div class="g2048-grid" id="g2048-g"></div>`;
    const g = container.querySelector('#g2048-g'), h = container.querySelector('#g2048-h');
    function slide(line) {
      let arr = line.filter(Boolean);
      for (let i = 0; i < arr.length - 1; i++) {
        if (arr[i] === arr[i+1]) { arr[i] *= 2; score += arr[i]; arr.splice(i+1, 1); }
      }
      while (arr.length < 4) arr.push(0);
      return arr;
    }
    function move(dir) {
      const prev = b.join(',');
      for (let i = 0; i < 4; i++) {
        let idx = dir === 'L' ? [0,1,2,3].map(c => i*4+c)
                : dir === 'R' ? [3,2,1,0].map(c => i*4+c)
                : dir === 'U' ? [0,1,2,3].map(r => r*4+i)
                : [3,2,1,0].map(r => r*4+i);
        const res = slide(idx.map(k => b[k]));
        idx.forEach((k, j) => b[k] = res[j]);
      }
      if (b.join(',') !== prev) addTile();
      render();
    }
    function render() {
      h.innerHTML = `<span>🧩 2048</span><span>Ball: <b>${score}</b></span>`;
      g.innerHTML = b.map(v => `<div class="g2048-cell v${v}">${v || ''}</div>`).join('');
    }
    addTouchControls(container, [
      { label: '⬆️', onClick: () => move('U') },
      { label: '⬅️', onClick: () => move('L') },
      { label: '⬇️', onClick: () => move('D') },
      { label: '➡️', onClick: () => move('R') },
      { label: '🏁 Tugatish', onClick: () => onFinish(Math.min(200, Math.floor(score / 4))) },
    ]);
    render();
    return () => {};
  }

  function gameSudoku(container, onFinish) {
    const sol = [1,2,3,4, 3,4,1,2, 2,1,4,3, 4,3,2,1];
    const grid = sol.map(v => Math.random() < 0.5 ? v : 0);
    container.innerHTML = `<div class="game-hud">🔢 4x4 Tezkor Sudoku (1–4 raqamlar)</div><div class="mem-grid" id="sud-g"></div>`;
    const g = container.querySelector('#sud-g');
    function render() {
      g.innerHTML = '';
      grid.forEach((v, i) => {
        const b = document.createElement('button');
        b.className = 'mem-card'; b.textContent = v || '';
        b.onclick = () => {
          grid[i] = (grid[i] % 4) + 1;
          render();
          if (grid.every((x, idx) => x === sol[idx])) onFinish(70);
        };
        g.appendChild(b);
      });
    }
    render();
    return () => {};
  }

  function gameHangman(container, onFinish) {
    const word = UZ_WORDS[Math.floor(Math.random() * UZ_WORDS.length)];
    let guessed = new Set(), wrong = 0;
    const alpha = 'ABDEFGHIJKLMNOPQRSTUVXYZ';
    container.innerHTML = `<div class="game-hud" id="hm-h">Xatolar: 0/6</div><div class="hm-word" id="hm-w"></div><div class="hm-kb" id="hm-k"></div>`;
    const wEl = container.querySelector('#hm-w'), hEl = container.querySelector('#hm-h'), kEl = container.querySelector('#hm-k');
    function render() {
      const disp = word.split('').map(ch => guessed.has(ch) ? ch : '_').join(' ');
      wEl.textContent = disp; hEl.textContent = `🪢 Sartarosh | Xatolar: ${wrong}/6`;
      if (!disp.includes('_')) onFinish(60 - wrong * 5);
      else if (wrong >= 6) { wEl.textContent = word; onFinish(10); }
    }
    alpha.split('').forEach(ch => {
      const b = document.createElement('button');
      b.className = 'kb-key'; b.textContent = ch;
      b.onclick = () => {
        b.disabled = true; guessed.add(ch);
        if (!word.includes(ch)) wrong++;
        render();
      };
      kEl.appendChild(b);
    });
    render();
    return () => {};
  }

  function gameWordle(container, onFinish) {
    const target = UZ_WORDLE[Math.floor(Math.random() * UZ_WORDLE.length)];
    let tries = [];
    container.innerHTML = `
      <div class="game-hud">🟩 Wordle (5 harfli so‘z)</div>
      <div id="wd-rows" class="wd-rows"></div>
      <div style="display:flex;gap:6px;margin-top:8px;">
        <input id="wd-in" class="pauk-input" maxlength="5" placeholder="5 harf yozing..." style="text-transform:uppercase">
        <button id="wd-go" class="pauk-btn">OK</button>
      </div>`;
    const rows = container.querySelector('#wd-rows'), inp = container.querySelector('#wd-in');
    container.querySelector('#wd-go').onclick = () => {
      const val = inp.value.trim().toUpperCase();
      if (val.length !== 5) return;
      tries.push(val); inp.value = '';
      rows.innerHTML = tries.map(w => `<div class="wd-row">${w.split('').map((c, i) => {
        const cls = target[i] === c ? 'wd-g' : target.includes(c) ? 'wd-y' : 'wd-b';
        return `<span class="wd-box ${cls}">${c}</span>`;
      }).join('')}</div>`).join('');
      if (val === target) onFinish(90 - tries.length * 10);
      else if (tries.length >= 6) { rows.innerHTML += `<p style="text-align:center">So‘z: <b>${target}</b></p>`; onFinish(15); }
    };
    return () => {};
  }

  function gameJigsaw(container, onFinish) {
    let tiles = [1,2,3,4,5,6,7,0,8], moves = 0;
    container.innerHTML = `<div class="game-hud" id="jig-h">🖼️ 3x3 Pazl | Harakat: 0</div><div class="ttt-grid" id="jig-g"></div>`;
    const g = container.querySelector('#jig-g'), h = container.querySelector('#jig-h');
    function render() {
      g.innerHTML = '';
      tiles.forEach((v, i) => {
        const b = document.createElement('button');
        b.className = 'ttt-cell'; b.textContent = v || '';
        b.onclick = () => {
          const z = tiles.indexOf(0);
          if (Math.abs(Math.floor(i/3) - Math.floor(z/3)) + Math.abs(i%3 - z%3) === 1) {
            [tiles[i], tiles[z]] = [tiles[z], tiles[i]]; moves++;
            h.textContent = `🖼️ 3x3 Pazl | Harakat: ${moves}`; render();
            if (tiles.join(',') === '1,2,3,4,5,6,7,8,0') onFinish(Math.max(30, 100 - moves));
          }
        };
        g.appendChild(b);
      });
    }
    render();
    return () => {};
  }

  function gameMinesweeper(container, onFinish) {
    const N = 6, mines = new Set();
    while (mines.size < 6) mines.add(Math.floor(Math.random() * N * N));
    let opened = 0, done = false;
    container.innerHTML = `<div class="game-hud" id="ms-h">💣 Minesweeper (6 mina)</div><div class="ms-grid" id="ms-g"></div>`;
    const g = container.querySelector('#ms-g'), h = container.querySelector('#ms-h');
    for (let i = 0; i < N * N; i++) {
      const b = document.createElement('button');
      b.className = 'ms-cell';
      b.onclick = () => {
        if (done || b.disabled) return;
        b.disabled = true;
        if (mines.has(i)) { b.textContent = '💣'; done = true; h.textContent = '💥 Mina portladi!'; onFinish(opened * 2); return; }
        const r = Math.floor(i / N), c = i % N;
        let cnt = 0;
        for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) {
          const nr = r + dr, nc = c + dc;
          if (nr >= 0 && nr < N && nc >= 0 && nc < N && mines.has(nr * N + nc)) cnt++;
        }
        b.textContent = cnt || '·'; b.classList.add('open'); opened++;
        if (opened === N * N - mines.size) { done = true; h.textContent = '🏆 G‘alaba!'; onFinish(90); }
      };
      g.appendChild(b);
    }
    return () => {};
  }

  function gameTetris(container, onFinish) {
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 240, 360, '#090d1a');
    const C = 10, R = 15, S = 24;
    let grid = Array.from({ length: R }, () => Array(C).fill(0));
    const shapes = [[[1,1,1,1]], [[1,1],[1,1]], [[0,1,0],[1,1,1]], [[1,0,0],[1,1,1]], [[0,0,1],[1,1,1]]];
    const colors = ['#38bdf8', '#ffd166', '#a855f7', '#ff2a4b', '#22c55e'];
    let cur = null, score = 0, alive = true;
    const spawn = () => {
      const idx = Math.floor(Math.random() * shapes.length);
      cur = { m: shapes[idx], c: colors[idx], x: 3, y: 0 };
      if (hit(cur.m, cur.x, cur.y)) { alive = false; onFinish(score); }
    };
    const hit = (m, ox, oy) => m.some((row, r) => row.some((v, c) => v && (oy+r >= R || ox+c < 0 || ox+c >= C || (oy+r >= 0 && grid[oy+r][ox+c]))));
    const rot = () => {
      const nm = cur.m[0].map((_, i) => cur.m.map(r => r[i]).reverse());
      if (!hit(nm, cur.x, cur.y)) cur.m = nm;
    };
    spawn();
    addTouchControls(wrap, [
      { label: '⬅️', onDown: () => { if (!hit(cur.m, cur.x-1, cur.y)) cur.x--; draw(); } },
      { label: '🔄', onDown: () => { rot(); draw(); } },
      { label: '➡️', onDown: () => { if (!hit(cur.m, cur.x+1, cur.y)) cur.x++; draw(); } },
      { label: '⬇️', onDown: () => step() },
    ]);
    function draw() {
      ctx.clearRect(0, 0, 240, 360);
      grid.forEach((row, r) => row.forEach((v, c) => { if (v) { ctx.fillStyle = v; ctx.fillRect(c*S+1, r*S+1, S-2, S-2); } }));
      if (cur) cur.m.forEach((row, r) => row.forEach((v, c) => { if (v) { ctx.fillStyle = cur.c; ctx.fillRect((cur.x+c)*S+1, (cur.y+r)*S+1, S-2, S-2); } }));
      hud.innerHTML = `<span>🟦 Tetris</span><span>Ball: <b>${score}</b></span>`;
    }
    function step() {
      if (!alive) return;
      if (!hit(cur.m, cur.x, cur.y + 1)) cur.y++;
      else {
        cur.m.forEach((row, r) => row.forEach((v, c) => { if (v && cur.y+r >= 0) grid[cur.y+r][cur.x+c] = cur.c; }));
        grid = grid.filter(r => r.some(v => !v));
        while (grid.length < R) { grid.unshift(Array(C).fill(0)); score += 25; }
        spawn();
      }
      draw();
    }
    const iv = setInterval(step, 480);
    draw();
    return () => { alive = false; clearInterval(iv); };
  }

  function gameMatch3(container, onFinish) {
    const items = ['🍬','🍭','🍩','🍓','⭐'];
    let board = Array.from({ length: 36 }, () => items[Math.floor(Math.random() * items.length)]);
    let sel = -1, score = 0, moves = 15;
    container.innerHTML = `<div class="game-hud" id="m3-h">🍬 Match-3 | Yurish: 15 | Ball: 0</div><div class="ms-grid" id="m3-g"></div>`;
    const g = container.querySelector('#m3-g'), h = container.querySelector('#m3-h');
    function clearMatches() {
      let found = new Set();
      for (let r = 0; r < 6; r++) for (let c = 0; c < 4; c++) {
        const i = r*6+c;
        if (board[i] === board[i+1] && board[i] === board[i+2]) { found.add(i); found.add(i+1); found.add(i+2); }
      }
      for (let c = 0; c < 6; c++) for (let r = 0; r < 4; r++) {
        const i = r*6+c;
        if (board[i] === board[i+6] && board[i] === board[i+12]) { found.add(i); found.add(i+6); found.add(i+12); }
      }
      if (found.size) {
        score += found.size * 5;
        found.forEach(i => board[i] = items[Math.floor(Math.random() * items.length)]);
      }
    }
    function render() {
      h.innerHTML = `<span>🍬 Match-3</span><span>Yurish: ${moves} | Ball: <b>${score}</b></span>`;
      g.innerHTML = '';
      board.forEach((em, i) => {
        const b = document.createElement('button');
        b.className = 'ms-cell' + (sel === i ? ' sel' : '');
        b.textContent = em;
        b.onclick = () => {
          if (sel === -1) sel = i;
          else {
            const adj = Math.abs(Math.floor(sel/6) - Math.floor(i/6)) + Math.abs(sel%6 - i%6) === 1;
            if (adj) { [board[sel], board[i]] = [board[i], board[sel]]; moves--; clearMatches(); }
            sel = -1;
            if (moves <= 0) onFinish(score);
          }
          render();
        };
        g.appendChild(b);
      });
    }
    clearMatches(); render();
    return () => {};
  }

  function gameMaze(container, onFinish) {
    const map = [
      '111111111','100010001','101010101','101000101','101111101','100000001','111011101','100010021','111111111'
    ];
    let pr = 1, pc = 1, steps = 0;
    container.innerHTML = `<div class="game-hud" id="mz-h">🌀 Labirint | Qadam: 0</div><div class="mz-grid" id="mz-g"></div>`;
    const g = container.querySelector('#mz-g'), h = container.querySelector('#mz-h');
    const move = (dr, dc) => {
      if (map[pr+dr][pc+dc] !== '1') {
        pr += dr; pc += dc; steps++;
        h.textContent = `🌀 Labirint | Qadam: ${steps}`; render();
        if (map[pr][pc] === '2') onFinish(Math.max(25, 90 - steps));
      }
    };
    function render() {
      g.innerHTML = '';
      for (let r = 0; r < 9; r++) for (let c = 0; c < 9; c++) {
        const d = document.createElement('div');
        d.className = 'mz-cell ' + (map[r][c] === '1' ? 'wall' : '');
        d.textContent = (r === pr && c === pc) ? '🕷' : (map[r][c] === '2' ? '🚪' : '');
        g.appendChild(d);
      }
    }
    addTouchControls(container, [
      { label: '⬆️', onClick: () => move(-1, 0) },
      { label: '⬅️', onClick: () => move(0, -1) },
      { label: '⬇️', onClick: () => move(1, 0) },
      { label: '➡️', onClick: () => move(0, 1) },
    ]);
    render();
    return () => {};
  }

  function gameQuizOrRiddles(container, onFinish, bank, title) {
    let idx = 0, score = 0;
    const qs = [...bank].sort(() => Math.random() - 0.5).slice(0, 5);
    function render() {
      if (idx >= qs.length) {
        container.innerHTML = `<div class="quiz-box"><h3>🏆 ${title} tugadi!</h3><p>Natija: <b>${score}</b> ball</p></div>`;
        onFinish(score); return;
      }
      const q = qs[idx];
      container.innerHTML = `
        <div class="game-hud"><span>${title}</span><span>${idx+1}/${qs.length} | Ball: <b>${score}</b></span></div>
        <div class="quiz-box">
          <p class="quiz-q">${q.q}</p>
          <div class="quiz-opts">${q.a.map((opt, i) => `<button class="pauk-btn quiz-opt" data-i="${i}">${opt}</button>`).join('')}</div>
        </div>`;
      container.querySelectorAll('.quiz-opt').forEach(b => b.onclick = () => {
        if (+b.dataset.i === q.c) score += 20;
        idx++; render();
      });
    }
    render();
    return () => {};
  }

  function gameBallSort(container, onFinish) {
    let tubes = [['🔴','🔵','🟢'], ['🟢','🔴','🔵'], ['🔵','🟢','🔴'], []];
    let sel = -1, moves = 0;
    container.innerHTML = `<div class="game-hud" id="bs-h">🧪 Shariklarni rang bo‘yicha ajrating</div><div class="tubes-row" id="bs-g"></div>`;
    const g = container.querySelector('#bs-g');
    function render() {
      g.innerHTML = '';
      tubes.forEach((t, i) => {
        const d = document.createElement('button');
        d.className = 'tube' + (sel === i ? ' sel' : '');
        d.innerHTML = t.map(b => `<span>${b}</span>`).join('');
        d.onclick = () => {
          if (sel === -1) { if (t.length) sel = i; }
          else {
            if (sel !== i && t.length < 3) { t.push(tubes[sel].pop()); moves++; }
            sel = -1;
            const won = tubes.every(x => x.length === 0 || (x.length === 3 && x.every(v => v === x[0])));
            if (won) onFinish(Math.max(30, 100 - moves * 2));
          }
          render();
        };
        g.appendChild(d);
      });
    }
    render();
    return () => {};
  }

  function gameVirtualPet(container, onFinish) {
    let hunger = 70, happy = 70, energy = 80, actions = 0;
    function render() {
      const mood = happy > 70 ? '😸 Xursand!' : happy > 40 ? '🐱 Yaxshi' : '😿 Zerikdi';
      container.innerHTML = `
        <div class="pet-box">
          <div style="font-size:64px">🐱🕷</div>
          <h3>PAUK Mushukcha — ${mood}</h3>
          <div class="pet-bars">
            <div>🍖 To‘qlik: <b>${hunger}%</b></div>
            <div>🎾 Quvonch: <b>${happy}%</b></div>
            <div>⚡ Quvvat: <b>${energy}%</b></div>
          </div>
          <div style="display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:12px;">
            <button class="pauk-btn" id="p-feed">🍖 Ovqat berish</button>
            <button class="pauk-btn" id="p-play">🎾 O‘ynatish</button>
            <button class="pauk-btn" id="p-sleep">😴 Uxlatish</button>
            <button class="pauk-btn" id="p-done">🎁 Mukofot olish</button>
          </div>
        </div>`;
      container.querySelector('#p-feed').onclick = () => { hunger = Math.min(100, hunger + 20); actions++; render(); };
      container.querySelector('#p-play').onclick = () => { happy = Math.min(100, happy + 20); energy = Math.max(10, energy - 10); actions++; render(); };
      container.querySelector('#p-sleep').onclick = () => { energy = Math.min(100, energy + 25); hunger = Math.max(10, hunger - 10); actions++; render(); };
      container.querySelector('#p-done').onclick = () => onFinish(Math.min(80, 20 + actions * 8));
    }
    render();
    return () => {};
  }

  // ==========================================================================
  // SECTION 6: ONLINE MULTIPLAYER GAMES (WebSocket + Bot Test Mode)
  // ==========================================================================
  function gameOnlineBoard(container, onFinish, roomCtx, kind) {
    const isChess = kind === 'on_chess';
    const initChess = [
      '♜','♞','♝','♛','♚','♝','♞','♜',
      '♟','♟','♟','♟','♟','♟','♟','♟',
      '','','','','','','','',
      '','','','','','','','',
      '','','','','','','','',
      '','','','','','','','',
      '♙','♙','♙','♙','♙','♙','♙','♙',
      '♖','♘','♗','♕','♔','♗','♘','♖',
    ];
    const initCheckers = Array.from({ length: 64 }, (_, i) => {
      const r = Math.floor(i/8), c = i%8;
      if ((r+c)%2 === 1 && r < 3) return '⚫';
      if ((r+c)%2 === 1 && r > 4) return '🔴';
      return '';
    });
    let board = isChess ? [...initChess] : [...initCheckers];
    let sel = -1, turn = 1;
    container.innerHTML = `<div class="game-hud" id="ob-h">${isChess ? '♟️ Shaxmat' : '⚫ Shashka'} | Navbat: 1-o‘yinchi</div><div class="chess-grid" id="ob-g"></div>`;
    const g = container.querySelector('#ob-g'), h = container.querySelector('#ob-h');

    function render() {
      g.innerHTML = '';
      board.forEach((p, i) => {
        const r = Math.floor(i/8), c = i%8;
        const b = document.createElement('button');
        b.className = 'ch-cell ' + ((r+c)%2 ? 'dark' : 'light') + (sel === i ? ' sel' : '');
        b.textContent = p;
        b.onclick = () => {
          if (sel === -1) { if (p) sel = i; }
          else {
            if (sel !== i) {
              board[i] = board[sel]; board[sel] = '';
              turn = turn === 1 ? 2 : 1;
              h.textContent = `${isChess ? '♟️ Shaxmat' : '⚫ Shashka'} | Navbat: ${turn}-o‘yinchi`;
              if (roomCtx) roomCtx.send({ type: 'state_sync', state: { board, turn } });
            }
            sel = -1;
          }
          render();
        };
        g.appendChild(b);
      });
    }
    if (roomCtx) roomCtx.onMsg = m => { if (m.type === 'state_sync' && m.state.board) { board = m.state.board; turn = m.state.turn; render(); } };
    addTouchControls(container, [{ label: '🏳️ O‘yinni yakunlash (+40)', onClick: () => onFinish(40) }]);
    render();
    return () => {};
  }

  function gameOnlineSkribbl(container, onFinish, roomCtx) {
    const word = UZ_WORDS[Math.floor(Math.random() * UZ_WORDS.length)];
    const { wrap, hud, canvas, ctx } = mkCanvas(container, 320, 280, '#ffffff');
    hud.innerHTML = `<span>🎨 Skribbl | So‘z: <b>${word}</b></span>`;
    let drawing = false;
    ctx.lineWidth = 4; ctx.strokeStyle = '#ff2a4b'; ctx.lineCap = 'round';
    const pos = e => { const r = canvas.getBoundingClientRect(); return [((e.clientX-r.left)/r.width)*320, ((e.clientY-r.top)/r.height)*280]; };
    canvas.addEventListener('pointerdown', e => { drawing = true; const [x,y] = pos(e); ctx.beginPath(); ctx.moveTo(x,y); });
    canvas.addEventListener('pointerup', () => drawing = false);
    canvas.addEventListener('pointermove', e => {
      if (!drawing) return;
      const [x,y] = pos(e); ctx.lineTo(x,y); ctx.stroke();
      if (roomCtx) roomCtx.send({ type: 'draw', x, y });
    });
    if (roomCtx) roomCtx.onMsg = m => { if (m.type === 'draw') { ctx.fillStyle = '#ff2a4b'; ctx.fillRect(m.x, m.y, 4, 4); } };
    addTouchControls(wrap, [
      { label: '🧹 Tozalash', onClick: () => ctx.clearRect(0,0,320,280) },
      { label: '✅ Topildi (+50)', onClick: () => onFinish(50) },
    ]);
    return () => {};
  }

  function gameOnlineMathOrWord(container, onFinish, roomCtx, isMath) {
    let score = 0, round = 0;
    function nextQ() {
      if (round >= 5) { onFinish(score); return; }
      round++;
      let prompt = '', answer = '';
      if (isMath) {
        const a = 5 + Math.floor(Math.random() * 25), b = 3 + Math.floor(Math.random() * 20);
        prompt = `${a} + ${b} = ?`; answer = String(a + b);
      } else {
        answer = UZ_WORDS[Math.floor(Math.random() * UZ_WORDS.length)];
        prompt = `Harflarni tartiblang: ${answer.split('').sort(() => Math.random() - 0.5).join(' ')}`;
      }
      container.innerHTML = `
        <div class="game-hud"><span>${isMath ? '➕ Matematika duel' : '📝 So‘z bellashuvi'}</span><span>${round}/5 | Ball: <b>${score}</b></span></div>
        <div class="quiz-box">
          <h3>${prompt}</h3>
          <div style="display:flex;gap:8px;margin-top:10px;">
            <input id="om-in" class="pauk-input" placeholder="Javobingiz...">
            <button id="om-ok" class="pauk-btn">OK</button>
          </div>
        </div>`;
      container.querySelector('#om-ok').onclick = () => {
        if (container.querySelector('#om-in').value.trim().toUpperCase() === answer) score += 20;
        if (roomCtx) roomCtx.send({ type: 'score', score });
        nextQ();
      };
    }
    nextQ();
    return () => {};
  }

  function gameOnlineCardOrRace(container, onFinish, roomCtx, kind) {
    const titles = {
      on_battleship: '🚢 Dengiz jangi', on_domino: '🁣 Domino', on_durak: '🃏 Durak',
      on_uno: '🟥 Uno karta', on_nard: '🎲 Nard (Backgammon)', on_race: '🏎️ Online Poyga'
    };
    if (kind === 'on_battleship') {
      const ships = new Set([2,3,14,22,23,31]);
      let hits = 0, tries = 0;
      container.innerHTML = `<div class="game-hud" id="bs-h">🚢 Dengiz jangi | Cho‘ktirilgan: 0/6</div><div class="ms-grid" id="bs-g"></div>`;
      const g = container.querySelector('#bs-g'), h = container.querySelector('#bs-h');
      for (let i = 0; i < 36; i++) {
        const b = document.createElement('button');
        b.className = 'ms-cell'; b.textContent = '🌊';
        b.onclick = () => {
          if (b.disabled) return; b.disabled = true; tries++;
          if (ships.has(i)) { b.textContent = '💥'; hits++; } else b.textContent = '•';
          h.textContent = `🚢 Dengiz jangi | Cho‘ktirilgan: ${hits}/6`;
          if (hits === ships.size) onFinish(Math.max(30, 100 - tries * 2));
        };
        g.appendChild(b);
      }
      return () => {};
    }
    let p1 = 0, p2 = 0, done = false;
    container.innerHTML = `
      <div class="quiz-box">
        <h3>${titles[kind] || '🎮 Online Duel'}</h3>
        <p id="cr-s">Siz: <b>0</b> | Raqib: <b>0</b></p>
        <div class="race-bar"><div id="rb1" class="rb-fill" style="width:0%"></div></div>
        <div class="race-bar"><div id="rb2" class="rb-fill blue" style="width:0%"></div></div>
        <button id="cr-btn" class="pauk-btn" style="margin-top:12px;width:100%;">⚡ YURISH / GAZ BOS!</button>
      </div>`;
    const sEl = container.querySelector('#cr-s'), r1 = container.querySelector('#rb1'), r2 = container.querySelector('#rb2');
    const iv = setInterval(() => {
      if (done) return;
      if (roomCtx && roomCtx.vsBot) { p2 = Math.min(100, p2 + 4 + Math.random() * 6); upd(); }
    }, 600);
    function upd() {
      sEl.innerHTML = `Siz: <b>${Math.floor(p1)}</b> | Raqib: <b>${Math.floor(p2)}</b>`;
      r1.style.width = p1 + '%'; r2.style.width = p2 + '%';
      if (!done && (p1 >= 100 || p2 >= 100)) {
        done = true; clearInterval(iv);
        sEl.innerHTML = p1 >= 100 ? '🏆 SIZ G‘OLIB BO‘LDINGIZ!' : '🤖 Raqib g‘olib bo‘ldi!';
        onFinish(p1 >= 100 ? 70 : 25);
      }
    }
    container.querySelector('#cr-btn').onclick = () => {
      if (done) return;
      p1 = Math.min(100, p1 + 8 + Math.random() * 6);
      if (roomCtx) roomCtx.send({ type: 'progress', p: p1 });
      upd();
    };
    if (roomCtx) roomCtx.onMsg = m => { if (m.type === 'progress') { p2 = m.p; upd(); } };
    return () => clearInterval(iv);
  }

  // ==========================================================================
  // MASTER ROUTER FOR ALL 70 MINI APP GAMES
  // ==========================================================================
  function launch(gameId, container, onFinish, roomCtx = null) {
    // Section 2
    if (gameId === 'dino') return gameDino(container, onFinish);
    if (gameId === 'flappy') return gameFlappy(container, onFinish);
    if (gameId === 'doodle') return gameDoodle(container, onFinish);
    if (gameId === 'snake') return gameSnake(container, onFinish);
    if (gameId === 'subway') return gameSubway(container, onFinish);
    if (gameId === 'stack') return gameStack(container, onFinish);
    if (gameId === 'clicker') return gameClicker(container, onFinish);

    // Section 3
    if (gameId === 'p2_stickman') return gameP2Arena(container, onFinish, 'stickman');
    if (gameId === 'p2_rps') return gameP2RPS(container, onFinish);
    if (gameId === 'p2_ttt') return gameTTT(container, onFinish);
    if (gameId === 'p2_tug') return gameP2Tug(container, onFinish);
    if (gameId === 'p2_pong') return gameP2Paddle(container, onFinish, 'pong');
    if (gameId === 'p2_hockey') return gameP2Paddle(container, onFinish, 'hockey');
    if (gameId === 'p2_tank') return gameP2Arena(container, onFinish, 'tank');
    if (gameId === 'p2_react') return gameP2React(container, onFinish, false);
    if (gameId === 'p2_c4') return gameConnect4(container, onFinish);
    if (gameId === 'p2_football') return gameP2Paddle(container, onFinish, 'football');
    if (gameId === 'p2_duel') return gameP2React(container, onFinish, true);

    // Section 4 — 20 Season Games
    const SEASON_CFGS = {
      w_snowball: { title: '⛄ Qor to‘pi', bg: '#0c223d', mode: 'tap', goodIcon: '🎯', badIcon: '💣', badRate: 0.2 },
      w_skate: { title: '⛸️ Konki', bg: '#0e294b', playerIcon: '⛸️', goodIcon: '❄️', badIcon: '🧊', badRate: 0.35 },
      w_snowman: { title: '☃️ Qorbobo', bg: '#0b203a', playerIcon: '☃️', goodIcon: '⚪', badIcon: '🔥', badRate: 0.25 },
      w_gifts: { title: '🎁 Sovg‘alar', bg: '#102542', playerIcon: '🛷', goodIcon: '🎁', badIcon: '🪨', badRate: 0.25, missHurts: true },
      w_penguin: { title: '🐧 Pingvin', bg: '#091f38', playerIcon: '🐧', goodIcon: '🐟', badIcon: '🧊', badRate: 0.3 },
      a_leaves: { title: '🍁 Barglar', bg: '#2b180e', playerIcon: '🧺', goodIcon: '🍁', badIcon: '🕷', badRate: 0.2 },
      a_mushroom: { title: '🍄 Qo‘ziqorin', bg: '#24150c', mode: 'tap', goodIcon: '🍄', badIcon: '☠️', badRate: 0.25 },
      a_pumpkin: { title: '🎃 Qovoq o‘yish', bg: '#2e160a', mode: 'tap', goodIcon: '🎃', badIcon: '🦇', badRate: 0.2 },
      a_rain: { title: '🌧️ Yomg‘irdan qochish', bg: '#1e2430', playerIcon: '☂️', goodIcon: '⭐', badIcon: '⚡', badRate: 0.45 },
      a_apple: { title: '🍎 Olma terish', bg: '#29150d', playerIcon: '🧺', goodIcon: '🍎', badIcon: '🐛', badRate: 0.25 },
      s_volley: { title: '🏐 Plyaj voleybol', bg: '#0b3556', playerIcon: '🖐️', goodIcon: '🏐', badIcon: '🦀', badRate: 0.2, missHurts: true },
      s_icecream: { title: '🍦 Muzqaymoq', bg: '#163759', playerIcon: '🍦', goodIcon: '🍨', badIcon: '☀️', badRate: 0.25 },
      s_swim: { title: '🏊 Suzish', bg: '#063b5c', playerIcon: '🏊', goodIcon: '🏅', badIcon: '🦈', badRate: 0.35 },
      s_watermelon: { title: '🍉 Tarvuz kesish', bg: '#0d364f', mode: 'tap', goodIcon: '🍉', badIcon: '💣', badRate: 0.22 },
      s_surf: { title: '🏄 Sörf', bg: '#084166', playerIcon: '🏄', goodIcon: '🌊', badIcon: '🪨', badRate: 0.32 },
      sp_flower: { title: '🌷 Gul o‘stirish', bg: '#122e1f', mode: 'tap', goodIcon: '🌷', badIcon: '🪲', badRate: 0.2 },
      sp_butterfly: { title: '🦋 Kapalak', bg: '#143322', mode: 'tap', goodIcon: '🦋', badIcon: '🐝', badRate: 0.25 },
      sp_kite: { title: '🪁 Uçurtma', bg: '#11332a', playerIcon: '🪁', goodIcon: '💨', badIcon: '🌩️', badRate: 0.35 },
      sp_raindrop: { title: '💧 Tomchilar', bg: '#0f2f29', playerIcon: '🪣', goodIcon: '💧', badIcon: '🍂', badRate: 0.25 },
    };
    if (gameId === 'sp_nest') return gameMemory(container, onFinish, ['🐦','🕊️','🦜','🦆','🦉','🐤','🪺','🌸']);
    if (gameId === 's_watermelon') return gameFruitSlash(container, onFinish);
    if (SEASON_CFGS[gameId]) return gameSeasonArcade(container, onFinish, SEASON_CFGS[gameId]);

    // Section 5 — 17 Solo Games
    if (gameId === 'solo_sudoku') return gameSudoku(container, onFinish);
    if (gameId === 'solo_2048') return game2048(container, onFinish);
    if (gameId === 'solo_memory') return gameMemory(container, onFinish);
    if (gameId === 'solo_hangman') return gameHangman(container, onFinish);
    if (gameId === 'solo_wordle') return gameWordle(container, onFinish);
    if (gameId === 'solo_jigsaw') return gameJigsaw(container, onFinish);
    if (gameId === 'solo_mines') return gameMinesweeper(container, onFinish);
    if (gameId === 'solo_tetris') return gameTetris(container, onFinish);
    if (gameId === 'solo_bubble') return gameBubbleCannon(container, onFinish);
    if (gameId === 'solo_match3') return gameMatch3(container, onFinish);
    if (gameId === 'solo_maze') return gameMaze(container, onFinish);
    if (gameId === 'solo_solitaire') return gameMemory(container, onFinish, ['♠️','♥️','♦️','♣️','🃏','👑','🅰️','🔟']);
    if (gameId === 'solo_quiz') return gameQuizOrRiddles(container, onFinish, UZ_QUIZ, '🎓 Viktorina');
    if (gameId === 'solo_block') return gameTetris(container, onFinish);
    if (gameId === 'solo_ballsort') return gameBallSort(container, onFinish);
    if (gameId === 'solo_pet') return gameVirtualPet(container, onFinish);
    if (gameId === 'solo_riddles') return gameQuizOrRiddles(container, onFinish, UZ_RIDDLES, '💡 Topishmoqlar');

    // Section 6 — 15 Online Games
    if (gameId === 'on_checkers' || gameId === 'on_chess') return gameOnlineBoard(container, onFinish, roomCtx, gameId);
    if (gameId === 'on_ttt') return gameTTT(container, onFinish, roomCtx);
    if (gameId === 'on_c4') return gameConnect4(container, onFinish, roomCtx);
    if (gameId === 'on_quiz') return gameQuizOrRiddles(container, onFinish, UZ_QUIZ, '⚔️ Viktorina Duel');
    if (gameId === 'on_skribbl') return gameOnlineSkribbl(container, onFinish, roomCtx);
    if (gameId === 'on_math') return gameOnlineMathOrWord(container, onFinish, roomCtx, true);
    if (gameId === 'on_word') return gameOnlineMathOrWord(container, onFinish, roomCtx, false);
    if (gameId === 'on_tank') return gameP2Arena(container, onFinish, 'tank', roomCtx);
    return gameOnlineCardOrRace(container, onFinish, roomCtx, gameId);
  }

  return { launch };
})();
