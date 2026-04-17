/**
 * Pomodoro Timer - Main Application Logic
 *
 * Features:
 *   - 作業時間選択: 15 / 25 / 35 / 45 分
 *   - 休憩時間選択: 5 / 10 / 15 分
 *   - テーマ: light / dark / focus
 *   - サウンド: start / end / tick の ON/OFF
 *   - 設定の localStorage 保存/復元
 */

// ──────────────────────────────────────────
// デフォルト設定
// ──────────────────────────────────────────
const DEFAULTS = {
  workMinutes: 25,
  breakMinutes: 5,
  theme: "light",
  soundStart: true,
  soundEnd: true,
  soundTick: false,
};

// ──────────────────────────────────────────
// 状態
// ──────────────────────────────────────────
let settings = loadSettings();
let totalSeconds = settings.workMinutes * 60;
let remaining = totalSeconds;
let isRunning = false;
let isBreak = false;
let sessionCount = 0;
let tickInterval = null;
let audioCtx = null;

// ──────────────────────────────────────────
// DOM 参照
// ──────────────────────────────────────────
const timerText       = document.getElementById("timer-text");
const circleFg        = document.getElementById("circle-fg");
const sessionLabel    = document.getElementById("session-label");
const sessionDots     = document.getElementById("session-dots");
const startBtn        = document.getElementById("btn-start");
const resetBtn        = document.getElementById("btn-reset");
const settingsToggle  = document.getElementById("settings-toggle");
const settingsPanel   = document.getElementById("settings-panel");
const workPills       = document.querySelectorAll(".pill[data-work]");
const breakPills      = document.querySelectorAll(".pill[data-break]");
const themeBtns       = document.querySelectorAll(".theme-btn");
const modeTabs        = document.querySelectorAll(".mode-tab");
const toggleStart     = document.getElementById("toggle-start");
const toggleEnd       = document.getElementById("toggle-end");
const toggleTick      = document.getElementById("toggle-tick");

// SVG circle radius (must match HTML)
const RADIUS = 90;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
circleFg.style.strokeDasharray = CIRCUMFERENCE;

// ──────────────────────────────────────────
// 初期化
// ──────────────────────────────────────────
function init() {
  applySettings();
  renderTimer();
  renderSessionDots();
}

// ──────────────────────────────────────────
// 設定の読み込み / 保存
// ──────────────────────────────────────────
function loadSettings() {
  try {
    const saved = localStorage.getItem("pomodoroSettings");
    return saved ? { ...DEFAULTS, ...JSON.parse(saved) } : { ...DEFAULTS };
  } catch {
    return { ...DEFAULTS };
  }
}

function saveSettings() {
  localStorage.setItem("pomodoroSettings", JSON.stringify(settings));
}

// ──────────────────────────────────────────
// 設定を UI に反映
// ──────────────────────────────────────────
function applySettings() {
  // テーマ
  document.documentElement.setAttribute("data-theme", settings.theme);
  themeBtns.forEach(btn => {
    const isActive = btn.dataset.theme === settings.theme;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-pressed", String(isActive));
  });

  // 作業時間ピル
  workPills.forEach(pill => {
    const isActive = Number(pill.dataset.work) === settings.workMinutes;
    pill.classList.toggle("active", isActive);
    pill.setAttribute("aria-pressed", String(isActive));
  });

  // 休憩時間ピル
  breakPills.forEach(pill => {
    const isActive = Number(pill.dataset.break) === settings.breakMinutes;
    pill.classList.toggle("active", isActive);
    pill.setAttribute("aria-pressed", String(isActive));
  });

  // サウンドトグル
  toggleStart.checked = settings.soundStart;
  toggleEnd.checked   = settings.soundEnd;
  toggleTick.checked  = settings.soundTick;

  // タイマーをリセット（現在の作業時間に合わせる）
  if (!isRunning) {
    resetTimer();
  }
}

// ──────────────────────────────────────────
// タイマー表示更新
// ──────────────────────────────────────────
function renderTimer() {
  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;
  timerText.textContent =
    String(mins).padStart(2, "0") + ":" + String(secs).padStart(2, "0");

  // SVG 円形プログレス
  const progress = remaining / totalSeconds;
  const offset = CIRCUMFERENCE * (1 - progress);
  circleFg.style.strokeDashoffset = offset;

  // 休憩中はアクセントカラーをオーバーライド
  circleFg.style.stroke = isBreak
    ? "var(--accent-break)"
    : "var(--progress-fill)";
}

function renderSessionLabel() {
  sessionLabel.textContent = isBreak ? "☕ 休憩中" : "🍅 作業中";
}

function renderSessionDots() {
  sessionDots.innerHTML = "";
  for (let i = 0; i < 4; i++) {
    const dot = document.createElement("span");
    dot.className = "dot" + (i < sessionCount ? " filled" : "");
    sessionDots.appendChild(dot);
  }
}

// ──────────────────────────────────────────
// タイマーロジック
// ──────────────────────────────────────────
function startTimer() {
  if (isRunning) return;
  isRunning = true;
  startBtn.textContent = "一時停止";

  // AudioContext は最初のユーザー操作後に生成
  ensureAudioCtx();
  if (settings.soundStart) playTone(880, "sine", 0.15);

  tickInterval = setInterval(() => {
    if (remaining <= 0) {
      clearInterval(tickInterval);
      isRunning = false;
      handleTimerEnd();
      return;
    }
    remaining--;
    renderTimer();
    if (settings.soundTick && remaining % 60 !== 59) {
      // 毎秒 tick 音
      playTone(1200, "square", 0.03, 0.05);
    }
  }, 1000);
}

function pauseTimer() {
  if (!isRunning) return;
  isRunning = false;
  clearInterval(tickInterval);
  startBtn.textContent = "再開";
}

function resetTimer() {
  clearInterval(tickInterval);
  isRunning = false;
  isBreak = false;
  remaining = settings.workMinutes * 60;
  totalSeconds = remaining;
  startBtn.textContent = "スタート";
  renderTimer();
  renderSessionLabel();
}

function handleTimerEnd() {
  if (settings.soundEnd) playTone(523, "sine", 0.5, 0.8);

  if (!isBreak) {
    // 作業セッション完了
    sessionCount = (sessionCount + 1) % 4; // 4セッション完了後にカウントをリセット（0–3）
    renderSessionDots();
    isBreak = true;
    totalSeconds = settings.breakMinutes * 60;
    remaining = totalSeconds;
    startBtn.textContent = "スタート";
  } else {
    // 休憩完了
    isBreak = false;
    totalSeconds = settings.workMinutes * 60;
    remaining = totalSeconds;
    startBtn.textContent = "スタート";
  }
  renderSessionLabel();
  renderTimer();
}

// ──────────────────────────────────────────
// モードタブ（作業 / 休憩の手動切替）
// ──────────────────────────────────────────
modeTabs.forEach(tab => {
  tab.addEventListener("click", () => {
    modeTabs.forEach(t => {
      t.classList.remove("active");
      t.setAttribute("aria-selected", "false");
    });
    tab.classList.add("active");
    tab.setAttribute("aria-selected", "true");
    clearInterval(tickInterval);
    isRunning = false;
    isBreak = tab.dataset.mode === "break";
    totalSeconds = isBreak
      ? settings.breakMinutes * 60
      : settings.workMinutes * 60;
    remaining = totalSeconds;
    startBtn.textContent = "スタート";
    renderSessionLabel();
    renderTimer();
  });
});

// ──────────────────────────────────────────
// ボタンイベント
// ──────────────────────────────────────────
startBtn.addEventListener("click", () => {
  if (isRunning) {
    pauseTimer();
  } else {
    startTimer();
  }
});

resetBtn.addEventListener("click", () => {
  resetTimer();
});

// ──────────────────────────────────────────
// 設定パネル開閉
// ──────────────────────────────────────────
settingsToggle.addEventListener("click", () => {
  const isOpen = settingsPanel.classList.toggle("open");
  settingsToggle.classList.toggle("open", isOpen);
});

// ──────────────────────────────────────────
// 作業時間ピル
// ──────────────────────────────────────────
workPills.forEach(pill => {
  pill.addEventListener("click", () => {
    workPills.forEach(p => {
      p.classList.remove("active");
      p.setAttribute("aria-pressed", "false");
    });
    pill.classList.add("active");
    pill.setAttribute("aria-pressed", "true");
    settings.workMinutes = Number(pill.dataset.work);
    saveSettings();
    if (!isRunning && !isBreak) resetTimer();
  });
});

// ──────────────────────────────────────────
// 休憩時間ピル
// ──────────────────────────────────────────
breakPills.forEach(pill => {
  pill.addEventListener("click", () => {
    breakPills.forEach(p => {
      p.classList.remove("active");
      p.setAttribute("aria-pressed", "false");
    });
    pill.classList.add("active");
    pill.setAttribute("aria-pressed", "true");
    settings.breakMinutes = Number(pill.dataset.break);
    saveSettings();
    if (!isRunning && isBreak) {
      totalSeconds = settings.breakMinutes * 60;
      remaining = totalSeconds;
      renderTimer();
    }
  });
});

// ──────────────────────────────────────────
// テーマボタン
// ──────────────────────────────────────────
themeBtns.forEach(btn => {
  btn.addEventListener("click", () => {
    settings.theme = btn.dataset.theme;
    saveSettings();
    document.documentElement.setAttribute("data-theme", settings.theme);
    themeBtns.forEach(b => {
      b.classList.remove("active");
      b.setAttribute("aria-pressed", "false");
    });
    btn.classList.add("active");
    btn.setAttribute("aria-pressed", "true");
  });
});

// ──────────────────────────────────────────
// サウンドトグル
// ──────────────────────────────────────────
toggleStart.addEventListener("change", () => {
  settings.soundStart = toggleStart.checked;
  saveSettings();
});
toggleEnd.addEventListener("change", () => {
  settings.soundEnd = toggleEnd.checked;
  saveSettings();
});
toggleTick.addEventListener("change", () => {
  settings.soundTick = toggleTick.checked;
  saveSettings();
});

// ──────────────────────────────────────────
// Web Audio API サウンド
// ──────────────────────────────────────────
function ensureAudioCtx() {
  if (!audioCtx) {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  }
  if (audioCtx.state === "suspended") {
    audioCtx.resume();
  }
}

/**
 * 短いビープ音を鳴らす
 * @param {number} freq   - 周波数 (Hz)
 * @param {string} type   - OscillatorType ("sine" | "square" | "triangle")
 * @param {number} volume - ゲイン (0–1)
 * @param {number} duration - 長さ (秒)
 */
function playTone(freq = 440, type = "sine", volume = 0.3, duration = 0.3) {
  if (!audioCtx) return;
  try {
    const osc  = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain);
    gain.connect(audioCtx.destination);

    osc.type = type;
    osc.frequency.setValueAtTime(freq, audioCtx.currentTime);

    gain.gain.setValueAtTime(volume, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + duration);

    osc.start(audioCtx.currentTime);
    osc.stop(audioCtx.currentTime + duration);
  } catch (e) {
    // AudioContext が使えない環境では無視
  }
}

// ──────────────────────────────────────────
// 起動
// ──────────────────────────────────────────
init();
