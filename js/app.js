/* NOAH Daily — app.js
 * 첫 실행 온보딩, 5개 탭(홈·캘린더·캐릭터·기록·통계) 화면, 설정/상점/업적 모달,
 * 이벤트 바인딩, 인앱 알림 및 브라우저 Notification 연동, PWA 설치 안내.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};
  var L = ND.Logic;
  var A = ND.Art;
  var St = ND.Storage;
  var Sound = ND.Sound;

  var state = null;
  var deferredPrompt = null;
  var bootAt = Date.now();
  var notifiedThisSession = {};

  var ui = {
    tab: 'home',
    onboardStep: 0,
    onboardChar: 'rabbit',
    onboardName: '',
    onboardTask: '',
    calYear: new Date().getFullYear(),
    calMonth: new Date().getMonth(),
    calSelected: L.todayKey(),
    charTab: 'room',
    roomSlot: 'bed',
    roomOwn: 'owned',
    setPreview: null,
    roomPresetName: '',
    outfitPresetName: '',
    shopGroup: 'wear',
    shopCat: 'hat',
    shopOwn: 'all',
    shopNewOnly: false,
    share: null,
    monthReport: null,
    monthShare: null,
    monthToken: 0,
    weekShare: null,
    weekToken: 0,
    habitShare: null,
    habitToken: 0,
    roomShare: null,
    roomToken: 0,
    reviewYear: ND.SEASON.reviewYear,
    reviewData: null,
    forceSeason: false,
    recordsFilter: 'all',
    moodFilter: 'all',
    moodMonth: null,
    focusCat: null,
    searchQuery: '',
    searchScope: 'all',
    sortMode: 'time',
    hideDone: false,
    modal: null,
    form: null,
    draft: null,
    packForm: null,
    pose: 'idle',
    poseUntil: 0,
    greetingDone: false,
    pendingImport: null,
    focus: null
  };

  /* ── 작은 도구들 */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) { return A.escape(s); }
  function icon(name, cls) {
    return '<svg class="ic ' + (cls || '') + '" aria-hidden="true" focusable="false"><use href="#i-' + name + '"/></svg>';
  }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  /* 받침에 따라 조사를 고릅니다: josa('몽글','과','와') → '과' */
  function josa(word, withJong, withoutJong) {
    var str = String(word || '');
    if (!str.length) return withoutJong;
    var code = str.charCodeAt(str.length - 1);
    if (code >= 0xAC00 && code <= 0xD7A3) {
      return ((code - 0xAC00) % 28 === 0) ? withoutJong : withJong;
    }
    return withJong;
  }
  function pct(v) { return Math.round((v || 0) * 100); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  /* 1.23.0: 백업 시각 표시 — YYYY.MM.DD HH:MM (기기 현지 시간) */
  function fmtBackupTime(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getFullYear() + '.' + pad(d.getMonth() + 1) + '.' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  function toast(msg, opts) {
    opts = opts || {};
    var root = $('#toast-root');
    if (!root) return;
    var el = document.createElement('div');
    el.className = 'toast toast--' + (opts.tone || 'default');
    el.innerHTML = (opts.icon ? '<span class="toast__icon">' + opts.icon + '</span>' : '') +
      '<span class="toast__text">' + esc(msg) + '</span>';
    if (opts.onClick) {
      el.style.cursor = 'pointer';
      el.addEventListener('click', function () { opts.onClick(); });
    }
    root.appendChild(el);
    setTimeout(function () {
      el.classList.add('is-out');
      setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 300);
    }, opts.duration || 2600);
  }

  function burstConfetti(count) {
    var root = $('#fx-root');
    if (!root) return;
    if (state && state.settings.animations === 'reduced') return;
    var colors = ['#E8927C', '#F7D774', '#8FC7A4', '#9A8CD8', '#6BA3DA', '#F2A0A8'];
    var n = count || 26;
    for (var i = 0; i < n; i++) {
      var d = document.createElement('i');
      d.className = 'confetti';
      d.style.left = (Math.random() * 100).toFixed(1) + '%';
      d.style.background = colors[i % colors.length];
      d.style.animationDuration = (1.8 + Math.random() * 1.6).toFixed(2) + 's';
      d.style.animationDelay = (Math.random() * 0.5).toFixed(2) + 's';
      d.style.width = (6 + Math.random() * 6).toFixed(0) + 'px';
      d.style.height = (10 + Math.random() * 8).toFixed(0) + 'px';
      root.appendChild(d);
      setTimeout(function (node) {
        return function () { if (node.parentNode) node.parentNode.removeChild(node); };
      }(d), 4200);
    }
  }

  /* ── 완료 연출 (말풍선 + 별가루) */
  var cheerTimer = null;

  function motionReduced() {
    if (!state) return false;
    if (state.settings && state.settings.animations === 'reduced') return true;
    try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; }
  }

  function cheerBubble(text) {
    var bubble = $('.hero__bubble');
    if (!bubble || !text) return;
    if (!bubble.getAttribute('data-origin')) bubble.setAttribute('data-origin', bubble.textContent);
    bubble.textContent = text;
    bubble.classList.add('is-cheer');
    if (cheerTimer) clearTimeout(cheerTimer);
    cheerTimer = setTimeout(function () {
      if (!bubble.parentNode) return;
      bubble.classList.remove('is-cheer');
      bubble.textContent = bubble.getAttribute('data-origin') || bubble.textContent;
    }, 2600);
  }

  function sparkleBurst() {
    if (motionReduced()) return;
    var stage = $('.hero__stage');
    if (!stage) return;
    var glyphs = ['✦', '★', '✨', '✦', '⭐'];
    var tones = ['#F2B45F', '#E8927C', '#8FC7A4', '#9A8CD8', '#F2A0A8'];
    for (var i = 0; i < 10; i++) {
      var s = document.createElement('span');
      s.className = 'spark';
      s.textContent = glyphs[i % glyphs.length];
      var ang = (Math.PI * 2 * i) / 10 + (i % 3) * 0.18;
      var dist = 58 + (i % 5) * 12;
      s.style.setProperty('--dx', Math.round(Math.cos(ang) * dist) + 'px');
      s.style.setProperty('--dy', Math.round(Math.sin(ang) * dist - 24) + 'px');
      s.style.fontSize = (12 + (i % 4) * 4) + 'px';
      s.style.color = tones[i % tones.length];
      s.style.animationDelay = ((i % 4) * 0.06).toFixed(2) + 's';
      stage.appendChild(s);
      (function (node) {
        setTimeout(function () { if (node.parentNode) node.parentNode.removeChild(node); }, 1400);
      })(s);
    }
  }

  function floatGain(text) {
    if (motionReduced()) return;
    var stage = $('.hero__stage');
    if (!stage || !text) return;
    var el = document.createElement('span');
    el.className = 'hero__float';
    el.textContent = text;
    stage.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 1500);
  }

  /* 캐릭터 반응 말풍선 + 별/반짝이 + 획득 표시 */
  function celebrateDone(res) {
    if (!state) return;
    var line = L.characterLine(state, 'done');
    cheerBubble(line);
    sparkleBurst();
    if (res && res.award) floatGain('+' + res.award.xp + ' XP');
  }

  /* ── 쓰다듬기·가구 터치 반응 */
  var roomBubbleTimer = null;

  function activeStage() {
    return $('.room-stage') || $('.hero__stage');
  }

  function roomBubble(text) {
    var el = $('.room-bubble');
    if (!el || !text) return;
    if (!el.getAttribute('data-origin')) el.setAttribute('data-origin', el.textContent);
    el.textContent = text;
    el.classList.add('is-cheer');
    if (roomBubbleTimer) clearTimeout(roomBubbleTimer);
    roomBubbleTimer = setTimeout(function () {
      if (!el.parentNode) return;
      el.classList.remove('is-cheer');
      el.textContent = el.getAttribute('data-origin') || el.textContent;
    }, 2800);
  }

  function heartBurst(host, count) {
    if (motionReduced()) return;
    var stage = host || activeStage();
    if (!stage) return;
    var glyphs = ['💛', '💗', '♥', '💖'];
    var n = count || 6;
    for (var i = 0; i < n; i++) {
      var h = document.createElement('span');
      h.className = 'pat-heart';
      h.textContent = glyphs[i % glyphs.length];
      h.style.left = (28 + Math.random() * 44).toFixed(1) + '%';
      h.style.setProperty('--dx', Math.round((Math.random() - 0.5) * 60) + 'px');
      h.style.fontSize = (13 + Math.round(Math.random() * 8)) + 'px';
      h.style.animationDelay = (i * 0.08).toFixed(2) + 's';
      stage.appendChild(h);
      (function (node) {
        setTimeout(function () { if (node.parentNode) node.parentNode.removeChild(node); }, 1700);
      })(h);
    }
  }

  function patReaction(target) {
    var line = L.patLine(state, target || 'char');
    var award = L.patBonus(state);
    setPose(target === 'char' ? 'greet' : 'celebrate', 1800);
    Sound.play('habit');
    commit({ scroll: 'keep' });
    if ($('.room-bubble')) roomBubble(line);
    else cheerBubble(line);
    heartBurst();
    if (award) {
      sparkleBurst();
      toast('+' + award.xp + ' XP · 오늘의 쓰다듬기 보너스', { tone: 'good', icon: '💛', duration: 3000 });
    }
    return { line: line, award: award };
  }

  /* 연속 달성 배지 축하 배너 */
  function showStreakMilestone(entry) {
    var root = $('#fx-root');
    if (!root || !entry) return;
    var m = entry.milestone;
    var div = document.createElement('div');
    div.className = 'streak-banner';
    div.setAttribute('data-act', 'banner-close');
    div.setAttribute('role', 'status');
    div.innerHTML = '<div class="streak-banner__card">' +
      '<span class="streak-banner__badge">' + m.icon + '</span>' +
      '<div class="streak-banner__label">연속 달성 배지</div>' +
      '<div class="streak-banner__title">' + m.days + '일 연속!</div>' +
      '<div class="streak-banner__desc">' + esc(m.name) + ' 배지를 열고<br>별 ' + m.points + '개를 받았어요</div>' +
      '</div>';
    root.appendChild(div);
    Sound.play('levelup');
    burstConfetti(24);
    setTimeout(function () { if (div.parentNode) div.parentNode.removeChild(div); }, 3400);
  }

  function announceStreak(entries) {
    if (!entries || !entries.length) return;
    var top = entries[entries.length - 1];
    entries.slice(0, -1).forEach(function (e, i) {
      setTimeout(function () {
        toast(e.milestone.days + '일 연속 배지 획득! +' + e.milestone.points + ' 별', { tone: 'good', icon: e.milestone.icon, duration: 3000 });
      }, 500 + i * 550);
    });
    setTimeout(function () { showStreakMilestone(top); }, 600 + Math.max(0, entries.length - 1) * 550);
  }

  /* ── 테마 */
  function resolvedMode() {
    var m = state.settings.mode;
    if (m === 'system') {
      try {
        return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      } catch (e) { return 'light'; }
    }
    return m === 'dark' ? 'dark' : 'light';
  }

  function applyTheme() {
    var html = document.documentElement;
    var mode = resolvedMode();
    html.setAttribute('data-mode', mode);
    html.setAttribute('data-accent', state.settings.accent || 'peach');
    html.setAttribute('data-anim', state.settings.animations === 'reduced' ? 'reduced' : 'full');
    /* 1.24.0: 글자 크기 — 크게면 html[data-font="large"] 로 본문·시트·카드·버튼 글자를 약 12.5% 키웁니다
       (기기 화면 설정이라 state·백업과 별도 키 — 백업 복원·초기화에 흔들리지 않음) */
    html.setAttribute('data-font', St.getFontPref() === 'large' ? 'large' : 'normal');
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', mode === 'dark' ? '#1D1A1B' : '#FFFBF7');
    if (Sound) Sound.setEnabled(state.settings.sound);
  }

  /* ── 저장 */
  function save() {
    if (!state) return;
    var res = St.save(state);
    if (!res.ok) toast(res.error || '저장에 실패했어요.', { tone: 'danger', icon: '⚠️' });
    else if (res.memory && !ui.warnedMemory) {
      ui.warnedMemory = true;
      toast('이 브라우저에서는 임시 저장만 됩니다. 설정에서 백업을 내려받아 주세요.', { tone: 'warn', icon: '💾', duration: 4200 });
    }
  }

  function commit(opts) {
    save();
    render(opts);
  }

  /* ── 포즈/표정 */
  function setPose(name, ms) {
    ui.pose = name;
    ui.poseUntil = Date.now() + (ms || 1800);
  }
  function currentPose() {
    if (ui.poseUntil && Date.now() < ui.poseUntil) return ui.pose;
    if (ui.pose !== 'idle') { ui.pose = 'idle'; ui.poseUntil = 0; }
    return 'idle';
  }
  function expressionFor(pose, mood, allDone) {
    if (pose === 'levelup') return 'levelup';
    if (pose === 'celebrate' || pose === 'done') return 'joy';
    if (pose === 'greet') return 'happy';
    if (pose === 'comfort') return 'comfort';
    if (pose === 'rest') return 'sleep';
    if (mood && mood <= 2) return 'comfort';
    if (mood === 3) return 'calm';
    if (mood >= 4) return 'happy';
    if (allDone) return 'happy';
    return 'open';
  }

  /* ── 공통 HTML 조각 */
  function topbar(eyebrow, title, actions) {
    return '<header class="topbar">' +
      '<div><p class="topbar__eyebrow">' + esc(eyebrow) + '</p><h1 class="topbar__title">' + esc(title) + '</h1></div>' +
      '<div class="topbar__actions">' + (actions || '') + '</div></header>';
  }

  function moodEmoji(v) {
    var m = ND.moodByValue(v);
    return m ? m.emoji : '·';
  }

  function priorityTag(p) {
    var pr = ND.priorityById(p);
    if (pr.id === 'normal') return '';
    return '<span class="tag tag--' + pr.id + '">' + esc(pr.label) + '</span>';
  }

  function taskRowHtml(task) {
    var cat = ND.categoryById(task.category);
    var pr = ND.priorityById(task.priority);
    var st = L.stepStats(task.steps);
    var meta = ['<span class="dot" style="background:' + pr.color + '"></span>',
      '<span>' + cat.icon + ' ' + esc(cat.label) + '</span>'];
    /* 1.15.0 하위 체크리스트: 단계가 있으면 ☑ 2/5 진행 칩(누르면 단계 체크 시트) */
    if (st.total) {
      meta.push('<button class="task-steps-chip' + (st.all ? ' is-all' : '') + '" type="button" data-act="task-steps-open" data-id="' + esc(task.id) + '" aria-label="' + esc(task.title) + ' 단계 ' + st.done + '/' + st.total + ' 보기" aria-haspopup="dialog">' +
        '<span class="task-steps-chip__box" aria-hidden="true">' + icon('check', 'ic--sm') + '</span>' +
        '<span class="task-steps-chip__num">' + st.done + '/' + st.total + '</span></button>');
    }
    var extra = priorityTag(task.priority);
    if (task.time) extra += '<span class="tag tag--time">' + icon('clock', 'ic--sm') + L.formatTime(task.time) + '</span>';
    if (task.repeat) extra += '<span class="tag tag--repeat">' + icon('repeat', 'ic--sm') + esc(L.repeatLabel(task.repeat)) + '</span>';
    if (task.memo) extra += '<span class="tag">' + icon('note', 'ic--sm') + '메모</span>';
    var later = L.canPostpone(task)
      ? '<button class="task-later" type="button" data-act="task-postpone" data-id="' + esc(task.id) + '" aria-label="' + esc(task.title) + ' 내일로 미루기" title="내일로 미루기">' +
        '<span class="task-later__txt">내일</span>' + icon('right', 'ic--sm') + '</button>'
      : '';
    var focusBtn = task.done
      ? ''
      : '<button class="task-focus" type="button" data-act="focus-open" data-id="' + esc(task.id) + '" aria-label="' + esc(task.title) + ' 집중 타이머 열기" title="집중 타이머">' + icon('bolt', 'ic--sm') + '</button>';
    return '<div class="task-row' + (task.done ? ' is-done' : '') + '" data-id="' + esc(task.id) + '">' +
      '<button class="task-check" type="button" data-act="task-toggle" data-id="' + esc(task.id) + '" aria-pressed="' + (task.done ? 'true' : 'false') + '" aria-label="' + esc(task.title) + ' 완료 표시">' + icon('check') + '</button>' +
      '<div class="task-main" role="button" tabindex="0" data-act="task-edit" data-id="' + esc(task.id) + '">' +
      '<span class="task-title">' + esc(task.title) + '</span>' +
      '<span class="task-meta">' + meta.join('') + extra + '</span>' +
      '</div>' + focusBtn + later + '</div>';
  }

  function taskEmptyHtml(compact) {
    return '<div class="empty">' +
      '<span class="empty__icon">🌱</span>' +
      '<span class="empty__title">오늘의 할 일이 비어 있어요</span>' +
      '<span class="empty__desc">작은 것 하나부터 적어 볼까요?<br>' + (compact ? '' : '완료하면 경험치와 별 포인트를 받아요.') + '</span>' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="task-new">첫 할 일 추가</button>' +
      '</div>';
  }

  function habitListHtml(habits, dateKey) {
    if (!habits.length) return '';
    return '<div class="habit-list">' + habits.map(function (h) {
      var streak = L.habitStreak(state, h.habit, dateKey);
      var label = L.habitDaysLabel(h.habit.days);
      return '<span class="habit-item">' +
        '<button class="habit-chip' + (h.done ? ' is-done' : '') + '" type="button" data-act="habit-toggle" data-id="' + esc(h.habit.id) + '" aria-pressed="' + (h.done ? 'true' : 'false') + '">' +
        '<span class="habit-chip__check">' + icon('check') + '</span>' +
        '<span>' + esc(h.habit.title) + '</span>' +
        (label !== '매일' ? '<span class="habit-chip__days">' + esc(label) + '</span>' : '') +
        (streak > 1 ? '<span class="habit-chip__streak">🔥 ' + streak + '</span>' : '') +
        '</button>' +
        '<button class="habit-more" type="button" data-act="habit-detail" data-id="' + esc(h.habit.id) + '" aria-label="' + esc(h.habit.title) + ' 상세 보기" aria-haspopup="dialog">' + icon('chart', 'ic--sm') + '</button>' +
        '</span>';
    }).join('') + '</div>';
  }

  function moodRowHtml(current, dateKey, size) {
    return '<div class="mood-row">' + ND.MOODS.map(function (m) {
      return '<button class="mood-btn' + (current === m.value ? ' is-active' : '') + '" type="button" data-act="mood-set" data-value="' + m.value + '" data-key="' + esc(dateKey) + '" aria-pressed="' + (current === m.value ? 'true' : 'false') + '">' +
        '<span>' + m.emoji + '</span><small>' + m.short + '</small></button>';
    }).join('') + '</div>';
  }

  /* ── 홈 */
  /* ── 연말 시즌 · 목표 공통 */
  function seasonInfo() {
    var s = L.seasonState(L.todayKey());
    if (ui.forceSeason) s.active = true;
    return s;
  }

  function goalRowHtml(goal) {
    var p = L.goalProgress(state, goal);
    var cat = ND.categoryById(goal.category);
    var done = goal.status === 'done';
    var pctNum = done ? 100 : p.percent;
    var aria = goal.title + ' 목표 상세 보기 — ' + (done ? '달성 완료' : '진행률 ' + p.percent + '%');
    return '<button class="goal-row goal-row--btn" type="button" role="button" data-act="goal-detail" data-id="' + esc(goal.id) + '" aria-label="' + esc(aria) + '" aria-haspopup="dialog">' +
      '<span class="goal-row__top"><span class="goal-row__title">' + esc(goal.title) + '</span>' +
      '<span class="goal-row__pct">' + (done ? '완료' : p.percent + '%') + '</span>' +
      '<span class="goal-row__go" aria-hidden="true">' + icon('right', 'ic--sm') + '</span></span>' +
      '<span class="goal-bar' + (done ? ' is-done' : '') + '"><i style="width:' + pctNum + '%"></i></span>' +
      '<span class="goal-row__meta">' + cat.icon + ' ' + esc(cat.label) + ' · ' + esc(done ? '목표를 이뤘어요' : L.goalDetailText(p)) + '</span>' +
      '</button>';
  }

  function seasonCardHtml(season) {
    var y = season.reviewYear;
    var gy = season.goalYear;
    var q = L.yearQuickStats(state, y);
    var goals = L.goalList(state);
    var art = season.phase === 'january' ? '🎉' : '🎄';
    var title = season.phase === 'january' ? y + '년, 잘 보냈어요' : y + '년, 돌아보기';
    return '<section class="section"><div class="season-card">' +
      '<span class="season-card__glow"></span><span class="season-card__art" aria-hidden="true">' + art + '</span>' +
      '<div class="season-card__top"><span class="season-card__eyebrow">' + y + ' → ' + gy + '</span>' +
      '<span class="season-card__badge">연말 시즌</span></div>' +
      '<div class="season-card__title">' + title + '</div>' +
      '<div class="season-card__desc">한 해의 작은 실천을 모아 정리하고, 새해 목표를 세워봐요.</div>' +
      '<div class="season-card__stats">' +
      '<span>✅ ' + num(q.tasks) + '개 완료</span>' +
      '<span>🌿 습관 ' + num(q.habits) + '회</span>' +
      '<span>📖 기록 ' + num(q.diaryDays) + '일</span>' +
      (goals.length ? '<span>🎯 목표 ' + goals.length + '개</span>' : '') +
      '</div>' +
      '<div class="btn-row">' +
      '<button class="btn btn--primary btn--sm" type="button" data-act="review-open">결산 보기</button>' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="goals-open">' + gy + ' 목표</button>' +
      '</div></div></section>';
  }

  function goalCardHtml() {
    var gy = ND.SEASON.goalYear;
    var goals = L.goalList(state);
    if (!goals.length) return '';
    return '<section class="section"><div class="card goal-card">' +
      '<div class="goal-card__head"><h2>' + gy + ' 목표</h2>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="goals-open">관리</button></div>' +
      goals.map(goalRowHtml).join('') +
      '</div></section>';
  }

  function viewHome() {
    var t = L.todayKey();
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var day = L.dayInfo(state, t);
    var goal = L.dailyGoalStatus(state, t);
    var tasks = L.sortTasks(day.tasks, ui.sortMode);
    var visibleTasks = ui.hideDone ? tasks.filter(function (x) { return !x.done; }) : tasks;
    var log = day.log;
    var pose = currentPose();
    var allDone = tasks.length > 0 && day.doneCount === tasks.length;
    var expression = expressionFor(pose, log ? log.mood : null, allDone);
    var line = L.characterLine(state, this_line_kind(day, pose));
    var next = L.nextReminder(state, t);
    var important = L.importantToday(state, t);
    var name = state.profile.characterName || ch.defaultName;
    var greeting = (state.profile.nickname ? state.profile.nickname + '님, ' : '') + hourGreeting();

    var html = '';
    html += topbar((L.parseKey(t).getMonth() + 1) + '월 ' + L.parseKey(t).getDate() + '일 ' + ND.WEEKDAYS_FULL[L.weekdayOf(t)],
      greeting,
      '<button class="icon-btn" type="button" data-act="share-open" aria-label="오늘의 달성 공유 카드">' + icon('share') + '</button>' +
      '<button class="icon-btn" type="button" data-act="achievements-open" aria-label="업적">' + icon('trophy') + '</button>' +
      '<button class="icon-btn" type="button" data-act="settings-open" aria-label="설정">' + icon('settings') + '</button>');

    /* 캐릭터 카드 */
    html += '<section class="hero">' +
      '<p class="hero__bubble" aria-live="polite">' + esc(line) + '</p>' +
      '<div class="hero__stage is-tappable" data-act="char-pat" role="button" tabindex="0" aria-label="' + esc(name) + ' 쓰다듬기">' + A.portraitSvg(ch.id, {
        expression: expression,
        pose: pose === 'idle' ? 'idle' : pose,
        equipped: state.inventory.equipped,
        reduced: state.settings.animations === 'reduced',
        flat: true
      }) +
      (L.patDone(state, t) ? '' : '<span class="pat-hint" aria-hidden="true">' + icon('heart', 'ic--sm') + '쓰다듬기</span>') +
      '</div>' +
      '<div class="hero__info">' +
      '<div class="hero__row">' +
      '<div class="hero__name">' + esc(name) + '<span class="badge">Lv.' + lv.level + '</span></div>' +
      '<span class="hero__points">' + icon('star', 'ic--sm ic--fill') + num(state.progress.points) + '</span>' +
      '</div>' +
      '<div class="xp"><div class="xp__bar"><i style="width:' + Math.round(lv.ratio * 100) + '%"></i></div>' +
      '<div class="xp__labels"><span>' + num(lv.total) + ' XP</span><span>' + (lv.maxed ? '최고 레벨' : '다음 레벨까지 ' + num(lv.remain) + ' XP') + '</span></div></div>' +
      '</div></section>';

    /* 연말 시즌 · 목표 */
    var season = seasonInfo();
    if (season.active) html += seasonCardHtml(season);
    html += goalCardHtml();

    /* 오늘 진행 */
    html += '<section class="section"><div class="card progress-card">' +
      '<div class="progress-card__top">' +
      '<div class="progress-card__value">' + day.doneCount + '<small>/' + tasks.length + ' 완료</small></div>' +
      '<span class="pill pill--brand">' + (tasks.length ? pct(day.doneCount / tasks.length) + '%' : '0%') + '</span>' +
      '</div>' +
      '<div class="bar"><i style="width:' + (tasks.length ? Math.round(day.doneCount / tasks.length * 100) : 0) + '%"></i></div>' +
      '<div class="goal-row">' +
      (goal.complete
        ? '<span class="pill pill--good">' + icon('sparkle', 'ic--sm') + '일일 목표 달성!</span>'
        : '<span class="pill">일일 목표까지 ' + Math.max(0, goal.total - goal.done) + '개</span>') +
      (day.habits.length ? '<span class="pill">습관 ' + day.habitDone + '/' + day.habits.length + '</span>' : '') +
      (important.length ? '<button class="pill pill--brand" type="button" data-act="scroll-important">' + icon('flag', 'ic--sm') + '중요 ' + important.length + '개</button>' : '') +
      (next ? '<span class="pill pill--xp">' + icon('bell', 'ic--sm') + esc(next.time) + ' ' + esc(next.title) + '</span>' : '') +
      '</div></div></section>';

    /* 오늘의 집중 타이머 바로가기 */
    html += focusLinkHtml();

    /* 주간 리포트 바로가기 */
    var wr = L.weekReport(state);
    html += '<button class="week-link" type="button" data-act="weekly-report">' +
      '<span class="week-link__icon">📊</span>' +
      '<span class="week-link__body"><span class="week-link__title">이번 주 리포트</span>' +
      '<span class="week-link__sub">최근 7일 ' + wr.totalDone + '개 완료 · 평균 ' + pct(wr.avgRate) + '% · 최고 ' + wr.bestStreak + '일 연속</span></span>' +
      icon('right') + '</button>';

    /* 오늘의 할 일 */
    html += '<section class="section">' +
      '<div class="section-head"><h2>오늘의 할 일</h2><div class="section-head__right">' +
      '<button class="tool-btn" type="button" data-act="sort-toggle" aria-label="정렬 바꾸기">' + (ui.sortMode === 'priority' ? '중요도순' : '시간순') + '</button>' +
      '<button class="tool-btn" type="button" data-act="done-toggle">' + (ui.hideDone ? '완료 보기' : '완료 숨기기') + '</button>' +
      '<span class="muted">' + day.doneCount + '/' + tasks.length + '</span></div></div>' +
      '<form class="quick-add" data-form="quick-add">' +
      '<input class="input" type="text" name="title" data-field="quickTitle" placeholder="할 일을 적어 보세요" aria-label="할 일 빠른 추가" autocomplete="off" enterkeyhint="done">' +
      '<button class="quick-add__btn" type="submit" aria-label="할 일 추가">' + icon('plus') + '</button>' +
      '</form>' +
      '<div class="task-list">' + (visibleTasks.length ? visibleTasks.map(taskRowHtml).join('') : (tasks.length ? '<div class="empty" style="padding:18px"><span class="empty__title">완료한 할 일 ' + tasks.length + '개를 숨겼어요</span><button class="btn btn--ghost btn--sm" type="button" data-act="done-toggle">완료한 할 일 보기</button></div>' : taskEmptyHtml())) + '</div>' +
      '</section>';

    /* 중요 일정 */
    if (important.length) {
      html += '<section class="section" id="important-section"><div class="section-head"><h2>중요한 일정</h2><span class="muted">' + important.length + '개 남음</span></div>' +
        '<div class="task-list">' + important.slice(0, 3).map(taskRowHtml).join('') + '</div></section>';
    }

    /* 습관 */
    if (day.habits.length) {
      html += '<section class="section"><div class="section-head"><h2>오늘의 습관</h2>' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="habit-manage">습관 관리</button></div>' +
        habitListHtml(day.habits, t) + '</section>';
    } else {
      html += '<section class="section"><div class="section-head"><h2>오늘의 습관</h2></div>' +
        '<div class="empty" style="padding:18px"><span class="empty__title">매일 이어갈 습관을 만들어 보세요</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="habit-new">습관 추가</button></div></section>';
    }

    /* 기분 + 일기 */
    html += '<section class="section"><div class="section-head"><h2>오늘의 기분</h2><span class="muted">선택 사항</span></div>' +
      '<div class="card mood-card">' + moodRowHtml(log ? log.mood : null, t) + '</div></section>';

    html += '<section class="section"><div class="card note-card">' +
      '<div class="note-card__head"><div><div class="strong">한 줄 일기</div><div class="muted" style="font-size:11.5px">' + esc(L.humanDate(t)) + '</div></div>' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="diary-open" data-key="' + t + '">' + (log && log.note ? '수정' : '쓰기') + '</button></div>' +
      '<p class="note-card__text' + (log && log.note ? '' : ' is-empty') + '">' + (log && log.note ? esc(log.note) : '오늘 하루를 한 줄로 남겨 보세요.') + '</p>' +
      '</div></section>';

    return html;
  }

  function this_line_kind(day, pose) {
    if (pose === 'levelup') return 'levelup';
    if (pose === 'celebrate' || pose === 'done') return 'done';
    if (pose === 'comfort') return 'comfort';
    if (!day.tasks.length && !day.habits.length) return 'empty';
    if (day.tasks.length && day.doneCount === day.tasks.length) return 'done';
    return 'greet';
  }

  function hourGreeting() {
    var h = new Date().getHours();
    if (h < 5) return '늦은 밤이에요';
    if (h < 11) return '좋은 아침이에요';
    if (h < 15) return '점심 잘 보내셨어요';
    if (h < 19) return '오후도 화이팅';
    return '수고했어요';
  }

  /* ── 캘린더 */
  function viewCalendar() {
    var y = ui.calYear, m = ui.calMonth;
    var weeks = L.monthMatrix(state, y, m);
    var order = state.settings.weekStart === 0 ? [0, 1, 2, 3, 4, 5, 6] : ND.WEEKDAYS_MON_FIRST;
    var sel = ui.calSelected;
    var day = L.dayInfo(state, sel);

    var html = topbar('한 달의 흐름', '캘린더',
      '<button class="icon-btn" type="button" data-act="cal-today" aria-label="오늘로 이동">' + icon('flag') + '</button>' +
      '<button class="icon-btn" type="button" data-act="settings-open" aria-label="설정">' + icon('settings') + '</button>');

    html += '<div class="cal-head">' +
      '<div class="cal-title">' + y + '년 ' + (m + 1) + '월</div>' +
      '<div class="cal-nav">' +
      '<button class="icon-btn" type="button" data-act="cal-prev" aria-label="이전 달">' + icon('left') + '</button>' +
      '<button class="icon-btn" type="button" data-act="cal-next" aria-label="다음 달">' + icon('right') + '</button>' +
      '</div></div>';

    /* 이번 달 히트맵 요약 */
    var mh = L.monthHeat(state, y, m);
    html += '<div class="heat-sum">' +
      '<span class="heat-sum__item"><b>' + mh.active + '</b>일 실천</span>' +
      '<span class="heat-sum__item">평균 <b>' + pct(mh.avgRate) + '%</b></span>' +
      '<span class="heat-sum__item">완벽한 날 <b>' + mh.perfect + '</b></span>' +
      '</div>';

    html += '<div class="cal"><div class="cal-weekdays">' + order.map(function (d) {
      var cls = d === 0 ? ' is-sun' : (d === 6 ? ' is-sat' : '');
      return '<span class="' + cls.trim() + '">' + ND.WEEKDAYS[d] + '</span>';
    }).join('') + '</div><div class="cal-grid">';

    weeks.forEach(function (week) {
      week.forEach(function (cell) {
        var info = L.calendarDots(state, cell.key);
        var heat = L.dayHeat(state, cell.key);
        var wk = L.weekdayOf(cell.key);
        var cls = ['cal-cell'];
        if (!cell.inMonth) cls.push('is-out');
        if (wk === 0) cls.push('is-sun');
        if (wk === 6) cls.push('is-sat');
        if (cell.key === L.todayKey()) cls.push('is-today');
        if (cell.key === sel) cls.push('is-selected');
        var dots = '<span class="cal-cell__dots">';
        var shown = Math.min(3, info.tasks);
        for (var di = 0; di < shown; di++) {
          dots += '<i class="' + (di < info.done ? 'is-done' : '') + '"></i>';
        }
        if (info.tasks > 3) dots += '<i class="is-more">+</i>';
        if (info.mood) dots += '<i class="is-mood" style="background:' + ND.moodByValue(info.mood).color + '"></i>';
        dots += '</span>';
        html += '<button class="' + cls.join(' ') + ' " type="button" data-act="cal-select" data-key="' + cell.key + '" data-heat="' + heat.level + '" aria-label="' + esc(L.humanDate(cell.key)) + ' 달성 ' + pct(heat.rate) + '%">' +
          '<span class="cal-cell__day">' + cell.day + '</span>' + dots +
          '</button>';
      });
    });
    html += '</div></div>';

    /* 히트맵 범례 */
    html += '<div class="cal-legend cal-legend--heat">' +
      '<span class="cal-legend__label">' + icon('sparkle', 'ic--sm') + '달성 히트맵</span>' +
      '<i class="cal-legend__sw" data-heat="0"></i>' +
      '<i class="cal-legend__sw" data-heat="1"></i>' +
      '<i class="cal-legend__sw" data-heat="2"></i>' +
      '<i class="cal-legend__sw" data-heat="3"></i>' +
      '<i class="cal-legend__sw" data-heat="4"></i>' +
      '<span class="cal-legend__hint">진할수록 많이 완료</span>' +
      '</div>';

    /* 선택한 날 상세 */
    var selHeat = L.dayHeat(state, sel);
    var selMood = day.log && day.log.mood ? ND.moodByValue(day.log.mood) : null;
    html += '<div class="day-panel">' +
      '<div class="day-panel__head"><div><div class="day-panel__date">' + esc(L.humanDate(sel)) + (day.isToday ? ' · 오늘' : '') + '</div>' +
      '<div class="day-panel__sub">' + (day.tasks.length ? '할 일 ' + day.doneCount + '/' + day.tasks.length + ' 완료' : '할 일 없음') +
      (day.stepTotal ? ' · 단계 ' + day.stepDone + '/' + day.stepTotal : '') +
      (day.habits.length ? ' · 습관 ' + day.habitDone + '/' + day.habits.length : '') + '</div></div>' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="task-new" data-date="' + sel + '">' + icon('plus', 'ic--sm') + '할 일</button></div>';

    html += '<div class="day-chips">' +
      '<span class="day-chip day-chip--rate" data-heat="' + selHeat.level + '">' + icon('sparkle', 'ic--sm') + '달성 <b>' + pct(selHeat.rate) + '%</b></span>' +
      '<span class="day-chip">' + icon('check', 'ic--sm') + '할 일 <b>' + day.doneCount + '/' + day.tasks.length + '</b></span>' +
      (day.stepTotal ? '<span class="day-chip">☑ 단계 <b>' + day.stepDone + '/' + day.stepTotal + '</b></span>' : '') +
      '<span class="day-chip">🌿 습관 <b>' + day.habitDone + '/' + day.habits.length + '</b></span>' +
      (selMood ? '<span class="day-chip is-mood">' + selMood.emoji + ' ' + esc(selMood.label) + '</span>' : '') +
      (day.log && day.log.note ? '<span class="day-chip">' + icon('note', 'ic--sm') + '한 줄 일기</span>' : '') +
      '</div>';

    html += (day.tasks.length
      ? '<div class="dd-sec"><div class="dd-sec__head">할 일 <span>' + day.doneCount + '/' + day.tasks.length + '</span></div>' +
        '<div class="task-list">' + day.tasks.map(taskRowHtml).join('') + '</div></div>'
      : '<div class="empty" style="padding:18px"><span class="empty__title">이 날은 비어 있어요</span><span class="empty__desc">일정을 추가해 보세요.</span></div>');

    if (day.habits.length) {
      html += '<div class="dd-sec"><div class="dd-sec__head">습관 <span>' + day.habitDone + '/' + day.habits.length + '</span></div>' +
        habitListHtml(day.habits, sel) + '</div>';
    }

    html += '<div class="dd-sec"><div class="dd-sec__head">기분 · 한 줄 일기 <span>' + (day.log ? '기록됨' : '미기록') + '</span></div>' +
      '<div class="card mood-card">' +
      '<div class="row row--between"><div class="strong text-sm">' + esc(L.relativeDay(sel)) + '의 마음</div>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="diary-open" data-key="' + sel + '">' + (day.log ? '수정' : '기록') + '</button></div>' +
      moodRowHtml(day.log ? day.log.mood : null, sel) +
      (day.log && day.log.note ? '<p class="note-card__text">' + esc(day.log.note) + '</p>' : '<p class="note-card__text is-empty">아직 기록이 없어요.</p>') +
      '</div></div>';
    html += '</div>';

    return html;
  }

  /* ── 캐릭터 */
  function viewCharacter() {
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var t = L.todayKey();
    var log = L.getLog(state, t);
    var day = L.dayInfo(state, t);
    var allDone = day.tasks.length > 0 && day.doneCount === day.tasks.length;
    var pose = currentPose();
    var expression = expressionFor(pose, log ? log.mood : null, allDone);
    var name = state.profile.characterName || ch.defaultName;
    var themeItem = L.currentThemeItem(state);
    var previewSet = ui.setPreview ? ND.roomSetById(ui.setPreview) : null;
    if (!previewSet) ui.setPreview = null;
    var previewStatus = previewSet ? L.roomSetStatus(state, previewSet.id) : null;

    var html = topbar('나의 작은 친구', '캐릭터',
      '<button class="icon-btn" type="button" data-act="shop-open" aria-label="상점">' + icon('bag') + '</button>' +
      '<button class="icon-btn" type="button" data-act="settings-open" aria-label="설정">' + icon('settings') + '</button>');

    var roomLine = L.patDone(state, t) ? L.characterLine(state, 'greet') : ND.PAT_LINES.hint;
    html += '<div class="room-card">' +
      '<div class="room-stage' + (previewSet ? ' is-preview' : '') + '">' +
      A.roomSvg(previewSet ? previewState(previewSet) : state, { pose: pose, expression: expression, reduced: state.settings.animations === 'reduced', interactive: !previewSet }) +
      '<span class="room-stage__badge">' + esc(ch.species) + ' · ' + esc(name) + '</span>' +
      (previewSet ? '<span class="room-stage__preview-tag">' + icon('eye', 'ic--sm') + '미리보기</span>' : '') +
      (previewSet || L.patDone(state, t) ? '' : '<span class="pat-hint pat-hint--room" aria-hidden="true">' + icon('heart', 'ic--sm') + '쓰다듬기</span>') +
      '</div>' +
      '<p class="room-bubble" aria-live="polite">' + esc(roomLine) + '</p>' +
      '<div class="char-meta">' +
      '<div class="hero__row"><div><div class="hero__name">' + esc(name) + '<span class="badge">Lv.' + lv.level + '</span></div>' +
      '<div class="muted text-sm">' + esc(ch.personality) + ' · ' + esc(ch.emotion) + '</div></div>' +
      '<span class="hero__points">' + icon('star', 'ic--sm ic--fill') + num(state.progress.points) + '</span></div>' +
      '<div class="xp"><div class="xp__bar"><i style="width:' + Math.round(lv.ratio * 100) + '%"></i></div>' +
      '<div class="xp__labels"><span>' + num(lv.total) + ' XP</span><span>' + (lv.maxed ? '최고 레벨' : '다음 레벨까지 ' + num(lv.remain) + ' XP') + '</span></div></div>' +
      '<div class="btn-row">' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="char-pick-open">캐릭터 변경</button>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="shop-open">상점 열기</button>' +
      '</div></div></div>';

    if (previewSet) {
      html += '<div class="preview-banner">' +
        '<div class="preview-banner__top"><span class="preview-banner__title">' + icon('eye', 'ic--sm') + '「' + esc(previewSet.name) + '」 미리보기</span>' +
        '<span class="preview-banner__meta">' + (previewStatus.missing.length ? previewStatus.owned + '/' + previewStatus.total + ' 보유' : '모두 보유') + '</span></div>' +
        '<p class="preview-banner__desc">' + esc(previewSet.desc) + (previewStatus.missing.length ? ' · ' + missingSetText(previewStatus) : '') + '</p>' +
        '<div class="btn-row mt-8">' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="room-preview-close">미리보기 닫기</button>' +
        (previewStatus.missing.length
          ? '<button class="btn btn--primary btn--sm" type="button" data-act="set-shop" data-id="' + previewSet.id + '">부족한 아이템 보기</button>'
          : '<button class="btn btn--primary btn--sm" type="button" data-act="room-set" data-id="' + previewSet.id + '">이 세트로 적용</button>') +
        '</div></div>';
    }

    /* 탭: 방 꾸미기 / 옷장 */
    html += '<div class="section"><div class="seg" role="tablist">' +
      '<button class="seg__btn' + (ui.charTab === 'room' ? ' is-active' : '') + '" type="button" data-act="char-tab" data-tab="room" role="tab" aria-selected="' + (ui.charTab === 'room') + '">' + icon('home', 'ic--sm') + '방 꾸미기</button>' +
      '<button class="seg__btn' + (ui.charTab === 'wear' ? ' is-active' : '') + '" type="button" data-act="char-tab" data-tab="wear" role="tab" aria-selected="' + (ui.charTab === 'wear') + '">' + icon('sparkle', 'ic--sm') + '옷장</button>' +
      '</div></div>';

    if (ui.charTab === 'room') {
      html += '<section class="section">' + roomCardEntryHtml() + '</section>';
      html += '<section class="section">' + roomPresetSectionHtml() + '</section>';
      html += '<section class="section">';
      html += '<div class="section-head"><h2>방 테마 세트</h2><span class="muted">눌러서 바로 적용 · 미리보기 가능</span></div>';
      html += '<div class="set-grid">' + ND.ROOM_SETS.map(roomSetCardHtml).join('') + '</div>';
      html += '<div class="slot-strip">' + ND.ROOM_SLOTS.map(function (slot) {
        var current = state.inventory.room[slot.id];
        var item = current ? ND.itemById(current) : null;
        return '<button class="slot-chip' + (ui.roomSlot === slot.id ? ' is-active' : '') + '" type="button" data-act="slot-select" data-slot="' + slot.id + '">' +
          slot.icon + ' ' + esc(item ? item.name : slot.label) + '</button>';
      }).join('') + '</div>';

      html += roomSlotPanel();
      html += '<div class="row row--between mt-12"><span class="muted text-sm">바꾼 꾸미기는 자동 저장돼요.</span>' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="room-reset">기본 배치로</button></div>';
      html += '</section>';
    } else {
      html += '<section class="section">' + outfitPresetSectionHtml() + wardrobeHtml() +
        '<div class="row mt-12"><button class="btn btn--soft btn--block" type="button" data-act="shop-open">상점에서 새 옷 보기</button></div>' +
        '</section>';
    }

    /* 테마 */
    html += themeSectionHtml();

    return html;
  }

  /* 1.13.0: 「방 꾸미기」 화면의 내 방 자랑 카드 입구 (방 프리셋·방 테마 세트와 겹치지 않게 맨 위에 단독으로) */
  function roomCardEntryHtml() {
    var rs = ND.ShareCard && ND.ShareCard.roomStats ? ND.ShareCard.roomStats(state) : null;
    var sub = rs ? (rs.themeName ? rs.themeName + ' 테마 · ' : rs.bgName + ' · ') + '지금 꾸민 방을 PNG 한 장으로' : '지금 꾸민 방을 PNG 한 장으로';
    return '<button class="week-link month-link room-card-link" type="button" data-act="room-card-open">' +
      '<span class="week-link__icon" aria-hidden="true">📸</span>' +
      '<span class="week-link__body"><span class="week-link__title">방 자랑 카드</span>' +
      '<span class="week-link__sub">' + esc(sub) + '</span></span>' +
      icon('right') + '</button>';
  }

  /* 방 세트 미리보기용 가상 상태 (실제 저장값은 건드리지 않음) */
  function previewState(set) {
    var room = {};
    var cur = state.inventory.room || {};
    Object.keys(cur).forEach(function (k) { room[k] = cur[k]; });
    Object.keys(set.items).forEach(function (slot) { room[slot] = set.items[slot]; });
    return {
      profile: state.profile,
      settings: state.settings,
      inventory: { room: room, equipped: state.inventory.equipped }
    };
  }

  function missingSetText(status) {
    var names = status.missing.map(function (id) {
      var it = ND.itemById(id);
      return it ? it.name : id;
    });
    return status.missing.length + '개 부족 (' + names.join(', ') + ')';
  }

  function roomSetCardHtml(set) {
    var st = L.roomSetStatus(state, set.id);
    if (!st) return '';
    var meta = st.active ? '적용 중' : (st.missing.length ? st.owned + '/' + st.total + ' 보유' : '바로 적용할 수 있어요');
    var previewing = ui.setPreview === set.id;
    return '<div class="set-card' + (st.active ? ' is-active' : '') + (previewing ? ' is-previewing' : '') + '">' +
      '<button class="set-card__hit" type="button" data-act="room-set" data-id="' + set.id + '" aria-label="' + esc(set.name) + ' 세트 적용">' +
      '<span class="set-card__art">' + A.roomSetPreview(set) + '</span>' +
      '<span class="set-card__body"><span class="set-card__name">' + esc(set.name) + '</span>' +
      '<span class="set-card__meta">' + esc(meta) + '</span></span></button>' +
      '<div class="set-card__actions">' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="room-preview" data-id="' + set.id + '">' + icon('eye', 'ic--sm') + '미리보기</button>' +
      (st.active
        ? '<button class="btn btn--soft btn--sm" type="button" disabled>적용 중</button>'
        : '<button class="btn btn--primary btn--sm" type="button" data-act="room-set" data-id="' + set.id + '">' + (st.missing.length ? '적용' : '적용') + '</button>') +
      '</div></div>';
  }

  /* ── 내 방·내 코디 프리셋 (1.10.0 · 각 최대 3개) */
  function roomPresetSectionHtml() {
    var list = state.roomPresets || [];
    var full = list.length >= ND.PRESET_LIMIT;
    var nextName = L.presetDefaultName('내 방', list);
    var ph = full ? '이름 (같으면 덮어쓰기)' : '이름 (비우면 ' + nextName + ')';
    var html = '<div class="preset-sec preset-sec--room">' +
      '<div class="section-head"><h2>내 방 프리셋</h2><span class="muted">' + list.length + '/' + ND.PRESET_LIMIT + ' 저장</span></div>' +
      '<p class="preset-sec__hint">지금 배치한 배경·벽지·바닥·가구 6칸을 이름으로 저장해 두고 원탭으로 불러와요.</p>';
    if (list.length) {
      html += '<div class="set-grid preset-grid">' + list.map(roomPresetCardHtml).join('') + '</div>';
    } else {
      html += '<div class="preset-empty">' + icon('home', 'ic--sm') + ' 아직 저장한 방 프리셋이 없어요. 마음에 드는 방이 완성되면 아래에 이름을 붙여 저장해 보세요.</div>';
    }
    html += '<form class="preset-save" data-form="room-preset-save">' +
      '<input class="input preset-save__input" type="text" data-field="roomPresetName" maxlength="20" autocomplete="off" enterkeyhint="done" ' +
      'placeholder="' + esc(ph) + '" aria-label="내 방 프리셋 이름" value="' + esc(ui.roomPresetName || '') + '">' +
      '<button class="btn btn--primary btn--sm preset-save__btn" type="submit">' + icon('star', 'ic--sm') + '지금 방 저장</button>' +
      '</form>' +
      '<p class="preset-sec__foot">' + (full ? '3개를 모두 채웠어요 · 같은 이름으로 저장하면 덮어써요.' : '최대 3개까지 저장 · 같은 이름으로 저장하면 덮어써요.') + '</p>' +
      '</div>';
    return html;
  }

  function roomPresetCardHtml(p) {
    var active = L.roomPresetActive(state, p);
    var missing = L.roomPresetMissing(state, p);
    var meta = active ? '지금 이 방' : (missing.length ? missing.length + '개 미보유' : '눌러서 적용');
    return '<div class="set-card preset-card' + (active ? ' is-active' : '') + '" data-preset-id="' + esc(p.id) + '">' +
      '<button class="set-card__hit" type="button" data-act="room-preset-apply" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 방 프리셋 적용">' +
      '<span class="set-card__art preset-card__art">' + A.roomPresetPreview(p, state.profile.characterId, state.inventory.equipped) + '</span>' +
      '<span class="set-card__body"><span class="set-card__name">' + esc(p.name) + '</span>' +
      '<span class="set-card__meta">' + esc(meta) + '</span></span></button>' +
      '<div class="set-card__actions">' +
      '<button class="btn btn--primary btn--sm" type="button" data-act="room-preset-apply" data-id="' + esc(p.id) + '">' + (active ? '다시 적용' : '적용') + '</button>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="room-preset-delete" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 프리셋 삭제">' + icon('trash', 'ic--sm') + '삭제</button>' +
      '</div></div>';
  }

  function outfitPresetSectionHtml() {
    var list = state.outfitPresets || [];
    var full = list.length >= ND.PRESET_LIMIT;
    var nextName = L.presetDefaultName('내 코디', list);
    var ph = full ? '이름 (같으면 덮어쓰기)' : '이름 (비우면 ' + nextName + ')';
    var html = '<div class="preset-sec preset-sec--outfit">' +
      '<div class="section-head"><h2>내 코디 프리셋</h2><span class="muted">' + list.length + '/' + ND.PRESET_LIMIT + ' 저장</span></div>' +
      '<p class="preset-sec__hint">지금 입고 있는 모자·안경·상의·액세서리 조합을 저장해 두고 원탭으로 갈아입어요. 캐릭터는 그대로예요.</p>';
    if (list.length) {
      html += '<div class="set-grid preset-grid">' + list.map(outfitPresetCardHtml).join('') + '</div>';
    } else {
      html += '<div class="preset-empty">' + icon('sparkle', 'ic--sm') + ' 아직 저장한 코디 프리셋이 없어요. 오늘의 코디가 마음에 들면 아래에 이름을 붙여 저장해 보세요.</div>';
    }
    html += '<form class="preset-save" data-form="outfit-preset-save">' +
      '<input class="input preset-save__input" type="text" data-field="outfitPresetName" maxlength="20" autocomplete="off" enterkeyhint="done" ' +
      'placeholder="' + esc(ph) + '" aria-label="내 코디 프리셋 이름" value="' + esc(ui.outfitPresetName || '') + '">' +
      '<button class="btn btn--primary btn--sm preset-save__btn" type="submit">' + icon('star', 'ic--sm') + '지금 코디 저장</button>' +
      '</form>' +
      '<p class="preset-sec__foot">' + (full ? '3개를 모두 채웠어요 · 같은 이름으로 저장하면 덮어써요.' : '최대 3개까지 저장 · 같은 이름으로 저장하면 덮어써요.') + '</p>' +
      '</div>';
    return html;
  }

  function outfitPresetCardHtml(p) {
    var active = L.outfitPresetActive(state, p);
    var missing = L.outfitPresetMissing(state, p);
    var meta = active ? '지금 이 코디' : (missing.length ? missing.length + '개 미보유' : '눌러서 입히기');
    return '<div class="set-card preset-card preset-card--outfit' + (active ? ' is-active' : '') + '" data-preset-id="' + esc(p.id) + '">' +
      '<button class="set-card__hit" type="button" data-act="outfit-preset-apply" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 코디 프리셋 적용">' +
      '<span class="set-card__art preset-card__art preset-card__art--outfit">' +
      A.portraitSvg(state.profile.characterId, { equipped: p.equipped, expression: 'open', reduced: state.settings.animations === 'reduced' }) +
      '</span>' +
      '<span class="set-card__body"><span class="set-card__name">' + esc(p.name) + '</span>' +
      '<span class="set-card__meta">' + esc(meta) + '</span></span></button>' +
      '<div class="set-card__actions">' +
      '<button class="btn btn--primary btn--sm" type="button" data-act="outfit-preset-apply" data-id="' + esc(p.id) + '">' + (active ? '다시 입기' : '적용') + '</button>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="outfit-preset-delete" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 프리셋 삭제">' + icon('trash', 'ic--sm') + '삭제</button>' +
      '</div></div>';
  }

  function themeSectionHtml() {
    var themes = ND.SHOP.filter(function (it) { return it.cat === 'theme'; });
    var ownedThemes = themes.filter(function (it) { return L.owns(state, it.id); });
    var themeItem = L.currentThemeItem(state);
    return '<section class="section"><div class="section-head"><h2>앱 테마</h2>' +
      '<span class="muted">' + esc(themeItem ? themeItem.name : '웜 피치') + ' · ' + ownedThemes.length + '/' + themes.length + ' 보유</span></div>' +
      '<div class="theme-grid">' + themes.map(function (it) {
        var pal = ND.PALETTES[it.themeId];
        var owned = L.owns(state, it.id);
        var active = state.settings.accent === it.themeId;
        return '<button class="theme-card' + (active ? ' is-active' : '') + (owned ? '' : ' is-locked') + '" type="button" data-act="' + (owned ? 'theme-set' : 'theme-shop') + '" data-id="' + it.id + '" aria-pressed="' + active + '" aria-label="' + esc(it.name) + (active ? ' 테마 사용 중' : owned ? ' 테마 적용' : ' 테마 잠금') + '">' +
          '<span class="theme-card__chip" style="background:linear-gradient(135deg,' + pal.light.soft + ' 0%,' + pal.light.brand + ' 100%)"></span>' +
          '<span class="theme-card__body"><span class="theme-card__name">' + esc(it.name) + '</span>' +
          '<span class="theme-card__meta">' + (active ? '사용 중' : owned ? '눌러서 적용' : icon('lock', 'ic--sm') + ' ' + num(it.price) + '별') + '</span></span>' +
          (active ? '<span class="theme-card__check">' + icon('check', 'ic--sm') + '</span>' : '') +
          '</button>';
      }).join('') + '</div></section>';
  }

  function roomSlotPanel() {
    var slot = ui.roomSlot;
    var slotDef = null;
    ND.ROOM_SLOTS.forEach(function (s) { if (s.id === slot) slotDef = s; });
    var all = ND.itemsBySlot(slot);
    var ownedItems = all.filter(function (it) { return L.owns(state, it.id); });
    var items = ui.roomOwn === 'all' ? all : ownedItems;
    var current = state.inventory.room[slot];
    var optional = ['decorA', 'decorB', 'light', 'chair', 'desk', 'bed'].indexOf(slot) >= 0;

    var html = '<div class="item-panel">' +
      '<div class="item-panel__head"><span class="item-panel__title">' + (slotDef ? slotDef.icon + ' ' + esc(slotDef.label) : '아이템') +
      ' 아이템</span><span class="muted text-sm">보유 ' + ownedItems.length + ' / 전체 ' + all.length + '</span></div>' +
      '<div class="filter-row filter-row--tight">' +
      '<button class="opt' + (ui.roomOwn === 'owned' ? ' is-active' : '') + '" type="button" data-act="room-own" data-value="owned">보유 중 ' + ownedItems.length + '</button>' +
      '<button class="opt' + (ui.roomOwn === 'all' ? ' is-active' : '') + '" type="button" data-act="room-own" data-value="all">전체 ' + all.length + '</button>' +
      '</div>';

    html += '<div class="carousel">';
    if (optional) {
      html += '<button class="item-card' + (!current ? ' is-on' : '') + '" type="button" data-act="room-clear" data-slot="' + slot + '">' +
        '<span class="item-card__art" style="font-size:26px;color:var(--text-mute)">—</span>' +
        '<span class="item-card__name">비우기</span><span class="item-card__state">' + (!current ? '사용 중' : '놓지 않음') + '</span></button>';
    }
    html += items.map(function (it) {
      var on = current === it.id;
      var owned = L.owns(state, it.id);
      if (!owned) {
        return '<button class="item-card is-locked" type="button" data-act="item-shop" data-cat="' + it.cat + '" data-id="' + it.id + '">' +
          '<span class="item-card__art">' + A.itemPreview(it, state) + '</span>' +
          '<span class="item-card__name">' + esc(it.name) + '</span>' +
          '<span class="item-card__state">' + icon('lock', 'ic--sm') + ' ' + num(it.price) + '별 · 상점</span></button>';
      }
      return '<button class="item-card' + (on ? ' is-on' : '') + '" type="button" data-act="room-place" data-id="' + it.id + '">' +
        '<span class="item-card__art">' + A.itemPreview(it, state) + '</span>' +
        '<span class="item-card__name">' + esc(it.name) + '</span>' +
        '<span class="item-card__state">' + (on ? '사용 중' : '눌러서 적용') + '</span></button>';
    }).join('');
    html += '</div>';
    if (!items.length) {
      html += '<p class="muted text-sm mt-8">이 슬롯에 놓을 수 있는 아이템이 아직 없어요. 상점에서 구매할 수 있어요.</p>';
    }
    html += '</div>';
    return html;
  }

  function wardrobeHtml() {
    var slots = [
      { id: 'hat', label: '모자', icon: '🎩' },
      { id: 'glasses', label: '안경', icon: '👓' },
      { id: 'top', label: '상의', icon: '🧥' },
      { id: 'accessory', label: '액세서리', icon: '🎀' }
    ];
    return slots.map(function (slot) {
      var owned = ND.itemsBySlot(slot.id).filter(function (it) { return L.owns(state, it.id); });
      var current = state.inventory.equipped[slot.id];
      var chips = '<button class="mini-item' + (!current ? ' is-on' : ' is-off') + '" type="button" data-act="wear-clear" data-slot="' + slot.id + '">벗기</button>' +
        (owned.length ? owned.map(function (it) {
          var on = current === it.id;
          return '<button class="mini-item' + (on ? ' is-on' : '') + '" type="button" data-act="wear-set" data-id="' + it.id + '">' +
            '<span class="mini-item__swatch" style="background:' + (it.tint || 'var(--surface-3)') + '"></span>' + esc(it.name) + '</button>';
        }).join('') : '<span class="mini-item is-off">아직 없는 옷이에요</span>');
      return '<div class="wardrobe-row"><div class="wardrobe-row__head">' +
        '<span class="wardrobe-row__title">' + slot.icon + ' ' + slot.label + '</span>' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="shop-open" data-cat="' + slot.id + '">상점</button></div>' +
        '<div class="chip-list">' + chips + '</div></div>';
    }).join('');
  }

  /* ── 기록 */
  function recordsKindLabel(id) {
    if (id === 'mood') return '기분';
    if (id === 'diary') return '일기';
    if (id === 'tasks') return '할 일';
    return '';
  }

  /* 1.25.0: 최근 45일 기록에 실제로 있는 기분만 필터 칩으로 보여 줍니다. */
  function recordsMoodStats() {
    var today = L.todayKey();
    return L.moodRangeStats(state, L.addDays(today, -44), today);
  }

  /* 1.25.0 + 1.27.0: 기분 필터 — 유효한 기분 값이면 보고 있는 기간에 없어도 유지합니다(빈 상태에서 원인 안내 + 칩으로 해제). */
  function recordsMoodValue() {
    if (ui.moodFilter === 'all' || ui.moodFilter === null || ui.moodFilter === undefined) return 'all';
    var v = Number(ui.moodFilter);
    if (!ND.moodByValue(v)) { ui.moodFilter = 'all'; return 'all'; }
    return v;
  }

  /* 1.26.0: 보고 있는 달(YYYY-MM) — null이면 이번 달. 이번 달을 넘거나 기분 기록이 있는 첫 달보다 이전으로는 가지 않습니다. */
  function moodMonthInfo() {
    var b = L.moodMonthBounds(state);
    var cur = b.current, sel = ui.moodMonth;
    if (typeof sel !== 'string' || !/^\d{4}-\d{2}$/.test(sel) || sel > cur) sel = cur;
    if (!b.earliest || sel < b.earliest) sel = b.earliest || cur;
    ui.moodMonth = (sel === cur) ? null : sel;
    return { sel: sel, cur: cur, earliest: b.earliest, canPrev: !!(b.earliest && sel > b.earliest), canNext: sel < cur };
  }

  /* 1.27.0: 보고 있는 달이 과거 달이면 그 달의 하루 기록 범위를 돌려줍니다(이번 달이면 null → 기존 최근 45일 타임라인). */
  function recordsMonthScope() {
    var info = moodMonthInfo();
    if (info.sel === info.cur) return null;
    var y = Number(info.sel.slice(0, 4)), m = Number(info.sel.slice(5, 7)) - 1;
    return { key: info.sel, year: y, month: m, label: y + '년 ' + (m + 1) + '월', lastDay: new Date(y, m + 1, 0).getDate() };
  }

  /* 1.32.0: 그 달의 메모만 있는 날 수 — 기분 없이 trim한 메모가 있는 지난날·오늘(1.31.0 달력 점과 같은 기준) */
  function monthMemoOnlyCount(y, m, last) {
    var today = L.todayKey(), logs = (state && state.logs) || {}, n = 0, pad = function (v) { return (v < 10 ? '0' : '') + v; };
    for (var day = 1; day <= last; day++) {
      var key = y + '-' + pad(m + 1) + '-' + pad(day), rec = logs[key];
      if (key <= today && rec && !(rec.mood && ND.moodByValue(Number(rec.mood))) && rec.note && String(rec.note).trim()) n++;
    }
    return n;
  }

  /* 1.25.0 + 1.26.0: 월별 기분 요약 미니 카드 — ‹ › 달 이동 · 지난달 요약 · 빈 달 안내 */
  function monthMoodMiniHtml() {
    var info = moodMonthInfo();
    var d = L.moodMonthStats(state, Number(info.sel.slice(0, 4)), Number(info.sel.slice(5, 7)) - 1);
    var isCur = info.sel === info.cur;
    var memoOnly = monthMemoOnlyCount(d.year, d.month, d.days);
    var monthLbl = d.year + '년 ' + (d.month + 1) + '월';
    var html = '<section class="section" id="month-mood-mini"><div class="section-head month-mood__head"><h2>' + (isCur ? '이번 달 기분 요약' : '월별 기분 요약') + '</h2>' +
      '<div class="month-mood__nav" role="group" aria-label="월 이동">' +
      '<button class="icon-btn month-mood__arrow" type="button" data-act="mood-month-prev" aria-label="이전 달"' + (info.canPrev ? '' : ' disabled') + '>' + icon('left') + '</button>' +
      '<span class="muted month-mood__month" id="month-mood-month" aria-live="polite">' + esc(monthLbl) + '</span>' +
      '<button class="icon-btn month-mood__arrow" type="button" data-act="mood-month-next" aria-label="다음 달"' + (info.canNext ? '' : ' disabled') + '>' + icon('right') + '</button>' +
      '</div></div>';
    /* 1.33.0: 기분 기록이 0일이어도 메모만 있는 날이 있으면 「메모만 N일」과 미니 달력(점만)을 보여 줍니다 */
    if (!d.total && memoOnly) {
      return html + '<div class="card card--pad month-mood month-mood--memo" id="month-mood-memo">' +
        '<div class="month-mood__empty">' +
        '<span class="month-mood__empty-icon" aria-hidden="true">📝</span>' +
        '<span class="month-mood__empty-body"><b class="month-mood__empty-title">' + (isCur ? '이번 달은 ' : esc(monthLbl) + '에는 ') +
        '기분 기록 없이 <span class="month-mood__memo-only" id="month-mood-memo-only">메모만 ' + memoOnly + '일</span></b>' +
        '<span class="month-mood__empty-desc">메모만 있는 날짜를 눌러 그날 메모를 보거나 기분을 더해요.</span></span></div>' +
        monthMoodCalendarHtml(info, d) +
        (isCur ? '<button class="btn btn--soft btn--sm month-mood__cta" type="button" data-act="diary-open" data-key="' + L.todayKey() + '">오늘 기분 남기기</button>'
          : '<button class="btn btn--soft btn--sm month-mood__cta" type="button" data-act="mood-month-current">이번 달 보기</button>') +
        '</div></section>';
    }
    if (!d.total) {
      /* 1.34.0: 진짜 빈 달 카드에도 미니 달력(지난날·오늘은 눌러 기록 추가 · 미래 날 불가)과 가장 최근 지난날 빠른 버튼을 둡니다 */
      /* 1.36.0: 이번 달 빈 카드 빠른 버튼을 최근 지난날 2개(어제·그제)로 넓힘 — 달 안의 지난날만, 오늘이 1일이면 오늘로 조정 · 과거 달은 말일 그대로 */
      var tKey = L.todayKey(), tDay = Number(tKey.slice(8, 10));
      var quicks = [];
      if (isCur) {
        if (tDay > 1) quicks.push({ key: L.addDays(tKey, -1), rel: '어제' });
        if (tDay > 2) quicks.push({ key: L.addDays(tKey, -2), rel: '그제' });
        if (!quicks.length) quicks.push({ key: tKey, rel: '' });
      } else {
        quicks.push({ key: info.sel + '-' + L.pad2(d.days), rel: '' });
      }
      var emptyExtra = monthMoodCalendarHtml(info, d) +
        '<div class="month-mood__quicks">' + quicks.map(function (q) {
          var qDay = Number(q.key.slice(8, 10));
          return '<button class="btn btn--soft btn--sm month-mood__quick" type="button" data-act="diary-open" data-key="' + q.key + '">' +
            (q.rel ? q.rel + '(' + (d.month + 1) + '월 ' + qDay + '일)' : (d.month + 1) + '월 ' + qDay + '일') + '에 메모 남기기</button>';
        }).join('') + '</div>';
      if (!isCur) {
        return html + '<div class="card card--pad month-mood is-empty month-mood--past" id="month-mood-empty">' +
          '<div class="month-mood__empty">' +
          '<span class="month-mood__empty-icon" aria-hidden="true">🗓️</span>' +
          '<span class="month-mood__empty-body"><b class="month-mood__empty-title">' + esc(monthLbl) + '에는 기분 기록이 없어요</b>' +
          '<span class="month-mood__empty-desc">이 달 지난날에 기분이나 메모를 남길 수 있어요.</span></span></div>' +
          emptyExtra +
          '<button class="btn btn--soft btn--sm month-mood__cta" type="button" data-act="mood-month-current">이번 달 보기</button>' +
          '</div></section>';
      }
      /* 1.35.0: 이번 달 빈 카드 설명도 메모 진입을 함께 안내하고 과거 빈 달 설명과 톤을 맞춤 */
      return html + '<div class="card card--pad month-mood is-empty">' +
        '<div class="month-mood__empty">' +
        '<span class="month-mood__empty-icon" aria-hidden="true">🙂</span>' +
        '<span class="month-mood__empty-body"><b class="month-mood__empty-title">이번 달 기분 기록이 아직 없어요</b>' +
        '<span class="month-mood__empty-desc">오늘 기분이나 메모를 남기면 이번 달 기록이 여기에 보여요.</span></span></div>' +
        emptyExtra +
        '<button class="btn btn--soft btn--sm month-mood__cta" type="button" data-act="diary-open" data-key="' + tKey + '">오늘 기분 남기기</button>' +
        '</div></section>';
    }
    var present = d.rows.filter(function (r) { return r.count > 0; });
    var segs = present.map(function (r) {
      return '<i class="month-mood__seg" data-mood="' + r.value + '" style="width:' + (r.ratio * 100).toFixed(2) + '%;background:' + r.color + '"></i>';
    }).join('');
    var aria = (isCur ? '이번 달' : monthLbl) + ' 기분 분포: ' + present.map(function (r) { return r.short + ' ' + r.count + '일'; }).join(', ');
    var legend = present.map(function (r) {
      return '<span class="month-mood__legend-item" data-mood="' + r.value + '"><i class="month-mood__dot" style="background:' + r.color + '"></i>' + esc(r.short) + ' ' + r.count + '</span>';
    }).join('');
    return html + '<div class="card card--pad month-mood">' +
      '<div class="month-mood__grid">' +
      '<div class="month-mood__stat"><span class="month-mood__label">기분 기록</span><span class="month-mood__value" id="month-mood-total">' + d.total + '<small>일</small></span>' + (memoOnly ? '<span class="month-mood__label month-mood__memo-only" id="month-mood-memo-only">메모만 ' + memoOnly + '일</span>' : '') + '</div>' +
      '<div class="month-mood__stat"><span class="month-mood__label">가장 많은 기분</span><span class="month-mood__value" id="month-mood-top">' + d.top.emoji + ' ' + esc(d.top.label) + '<small>' + d.top.count + '회</small></span></div>' +
      '</div>' +
      '<div class="month-mood__stack" id="month-mood-stack" role="img" aria-label="' + esc(aria) + '">' + segs + '</div>' +
      '<div class="month-mood__legend" id="month-mood-legend">' + legend + '</div>' +
      monthMoodCalendarHtml(info, d) +
      monthMoodCompareHtml(info, d) +
      (isCur ? '' : '<button class="btn btn--soft btn--sm month-mood__cta" type="button" data-act="mood-month-current">이번 달 보기</button>') +
      '</div></section>';
  }

  /* 1.27.0: 전달 대비 기분 변화 한 줄 — 기록 일수 증감 · 가장 많은 기분 변화 (L.moodMonthCompare) */
  function monthMoodCompareHtml(info, d) {
    var c = L.moodMonthCompare(state, d.year, d.month);
    var isCur = info.sel === info.cur;
    if (!c.prevHasData) {
      var noneLbl = isCur ? '지난달 같은 기간' : c.prevLabel;
      return '<div class="month-mood__cmp is-none" id="month-mood-cmp"><span class="month-mood__cmp-none">' +
        esc(noneLbl) + '에는 기분 기록이 없어 비교할 수 없어요</span></div>';
    }
    var baseLbl = isCur ? '지난달 같은 기간' : c.prevLabel;
    var daysHtml;
    if (c.daysDiff > 0) daysHtml = baseLbl + '보다 기록 <b>' + c.daysDiff + '일</b> 늘었어요';
    else if (c.daysDiff < 0) daysHtml = baseLbl + '보다 기록 <b>' + (-c.daysDiff) + '일</b> 줄었어요';
    else daysHtml = baseLbl + '과 기록 일수가 같아요';
    function moodTag(mo) {
      return '<b class="month-mood__cmp-mood">' + mo.emoji + ' ' + esc(mo.label) + '</b>';
    }
    var topHtml = c.topSame
      ? '가장 많은 기분은 ' + moodTag(c.curTop) + ' 그대로예요'
      : '가장 많은 기분은 ' + moodTag(c.prevTop) + ' → ' + moodTag(c.curTop);
    return '<div class="month-mood__cmp" id="month-mood-cmp">' +
      '<span class="month-mood__cmp-row" data-kind="days" data-diff="' + c.daysDiff + '">' + daysHtml + '</span>' +
      '<span class="month-mood__cmp-row" data-kind="top" data-from="' + c.prevTop.value + '" data-to="' + c.curTop.value + '">' + topHtml + '</span>' +
      monthMoodAvgRowHtml(c, isCur) +
      '</div>';
  }

  /* 1.28.0: 평균 기분 변화 한 줄 — 기분 값(1~5)의 단순 평균을 소수 첫째 자리로 반올림해 전달과 비교(기준을 문구에 밝힘) */
  function monthMoodAvgRowHtml(c, isCur) {
    if (!c.prevHasData || !c.hasData) return '';
    var curR = Math.round(c.curAverage * 10) / 10;
    var prevR = Math.round(c.prevAverage * 10) / 10;
    var dR = Math.round((curR - prevR) * 10) / 10;
    var trend = dR > 0 ? 'up' : (dR < 0 ? 'down' : 'same');
    var base = (isCur ? '지난달 같은 기간' : c.prevLabel) + ' 평균 ';
    var tail = dR === 0
      ? '과 비슷해요'
      : '보다 ' + (Math.abs(dR) >= 0.5 ? '많이' : '조금') + (dR > 0 ? ' 나아졌어요' : ' 낮아졌어요');
    return '<span class="month-mood__cmp-row" data-kind="avg" data-trend="' + trend + '" data-cur="' + curR.toFixed(1) + '" data-prev="' + prevR.toFixed(1) + '" data-diff="' + dR.toFixed(1) + '">' +
      '<span class="month-mood__cmp-avg-line">평균 기분(5점 만점) <b>' + curR.toFixed(1) + '점</b></span> ' +
      '<span class="month-mood__cmp-avg-line">' + base + '<b>' + prevR.toFixed(1) + '점</b>' + tail + '</span></span>';
  }

  /* 1.28.0: 그 달의 기분 미니 달력 — 1일~말일 7열(일~토) · 기분 기록일은 그 기분 색+이모지 · 없는 날은 빈 칸 · 오늘은 테두리
   * 1.29.0: 기분 기록이 있는 날은 버튼(그날 기분·일기 시트 열기 — data-act="diary-open")
   * 1.30.0: 기록 없는 지난날·오늘도 버튼(그날 새 기록 추가 — aria-label "… · 기록 추가") · 미래 날은 장식 span(is-future)
   * 1.31.0: 기분 없이 메모만 있는 날은 빈 칸에 작은 점(.mood-cal__memo-dot) + aria-label "… · 메모 있음 · 기록 보기"
   * 1.34.0: 빈 달 달력 aria "기록 없음" · 안내 "날짜를 눌러 그날 기록을 남겨요" (기분·메모 0일일 때) */
  function monthMoodCalendarHtml(info, d) {
    var y = d.year, m = d.month, last = d.days;
    var today = L.todayKey();
    var pad2 = function (n) { return (n < 10 ? '0' : '') + n; };
    var logs = (state && state.logs) || {};
    var first = new Date(y, m, 1).getDay();
    var cells = [], b, memoN = 0;
    for (b = 0; b < first; b++) cells.push('<span class="mood-cal__cell is-blank" aria-hidden="true"></span>');
    for (var day = 1; day <= last; day++) {
      var key = y + '-' + pad2(m + 1) + '-' + pad2(day);
      var rec = logs[key];
      var mo = (key <= today && rec && rec.mood) ? ND.moodByValue(Number(rec.mood)) : null;
      var memo = !mo && key <= today && rec && rec.note && String(rec.note).trim();
      if (memo) memoN++;
      var cls = 'mood-cal__cell ' + (mo ? 'is-filled' : (memo ? 'is-empty is-memo' : 'is-empty')) + (key === today ? ' is-today' : '');
      var inner = '<span class="mood-cal__num">' + day + '</span>' + (mo ? '<span class="mood-cal__emoji">' + mo.emoji + '</span>' : (memo ? '<span class="mood-cal__memo-dot" aria-hidden="true"></span>' : ''));
      var cur = key === today ? ' aria-current="date"' : '';
      if (mo) {
        var lbl = (m + 1) + '월 ' + day + '일 · ' + mo.label + ' · 기록 보기';
        cells.push('<button type="button" class="' + cls + '" data-act="diary-open" data-key="' + key + '" data-day="' + day + '" data-mood="' + mo.value + '"' +
          ' aria-label="' + esc(lbl) + '"' + cur + ' style="background:' + mo.color + '">' + inner + '</button>');
      } else if (key <= today) {
        var addLbl = (m + 1) + '월 ' + day + '일 · ' + (memo ? '메모 있음 · 기록 보기' : '기록 추가');
        cells.push('<button type="button" class="' + cls + '" data-act="diary-open" data-key="' + key + '" data-day="' + day + '" data-mood=""' +
          ' aria-label="' + esc(addLbl) + '"' + cur + '>' + inner + '</button>');
      } else {
        cells.push('<span class="' + cls + ' is-future" data-day="' + day + '" data-key="' + key + '" data-mood="" aria-hidden="true">' + inner + '</span>');
      }
    }
    for (b = (first + last) % 7; b && b < 7; b++) cells.push('<span class="mood-cal__cell is-blank" aria-hidden="true"></span>');
    var dows = ND.WEEKDAYS.map(function (w, i) {
      return '<span class="mood-cal__dow' + (i === 0 ? ' is-sun' : (i === 6 ? ' is-sat' : '')) + '">' + w + '</span>';
    }).join('');
    var present = d.rows.filter(function (r) { return r.count > 0; });
    var todayDay = info.sel === today.slice(0, 7) ? Number(today.slice(8, 10)) : 0;
    var aria = d.year + '년 ' + (d.month + 1) + '월 기분 달력: ' +
      (d.total ? d.total + '일 기록' + (present.length ? ' (' + present.map(function (r) { return r.short + ' ' + r.count + '일'; }).join(', ') + ')' : '') : (memoN ? '메모만 ' + memoN + '일' : '기록 없음')) +
      (todayDay ? ' · 오늘 ' + todayDay + '일' : '');
    /* 1.34.0: 기분·메모가 모두 없는 빈 달 달력은 점 안내 대신 날짜를 눌러 기록을 남기라고 안내합니다 */
    var hintTxt = (d.total || memoN) ? '점(•)은 메모만 있는 날 · 날짜를 눌러 보거나 남겨요' : '날짜를 눌러 그날 기록을 남겨요';
    return '<div class="mood-cal" id="month-mood-cal" role="group" data-month="' + esc(info.sel) + '" data-total="' + d.total + '" aria-label="' + esc(aria) + '">' +
      '<div class="mood-cal__dows" aria-hidden="true">' + dows + '</div>' +
      '<div class="mood-cal__grid">' + cells.join('') + '</div>' +
      '<span class="mood-cal__hint" aria-hidden="true">' + hintTxt + '</span>' +
      '</div>';
  }

  /* 기록 탭의 필터 칩(기록 종류 · 기분) · 기분 차트 · 월별 기분 요약 · 하루 기록 목록 (검색 중에는 숨겨짐) */
  function recordsRestHtml() {
    var filters = [
      { id: 'all', label: '전체' },
      { id: 'mood', label: '기분' },
      { id: 'diary', label: '일기' },
      { id: 'tasks', label: '할 일' }
    ];
    var today = L.todayKey();
    /* 1.27.0: 과거 달을 보는 동안에는 「하루 기록」 타임라인도 그 달의 기록만 (이번 달이면 기존 최근 45일 그대로) */
    var scope = recordsMonthScope();
    var dates = [];
    if (scope) {
      for (var d = scope.lastDay; d >= 1; d--) {
        var mk = scope.key + '-' + (d < 10 ? '0' : '') + d;
        if (mk <= today && L.dayInfo(state, mk).hasContent) dates.push(mk);
      }
    } else {
      for (var i = 0; i < 45; i++) {
        var k = L.addDays(today, -i);
        if (L.dayInfo(state, k).hasContent) dates.push(k);
      }
    }
    var monthLast = scope ? (scope.lastDay < 10 ? '0' : '') + scope.lastDay : '';
    var moodStats = scope ? L.moodRangeStats(state, scope.key + '-01', scope.key + '-' + monthLast) : recordsMoodStats();
    var moodVal = recordsMoodValue();
    var moodActive = moodVal !== 'all';
    var moodObj = moodActive ? ND.moodByValue(moodVal) : null;
    /* 1.27.0: 「매우 좋음」처럼 두 낱말 기분 이름이 따옴표 안에서 줄바꿈되지 않도록 묶습니다 */
    var moodLbl = moodObj ? esc(moodObj.label).replace(/ /g, '\u00a0') : '';
    /* 1.27.0: 기분 칩은 보고 있는 기간에 있는 기분 — 고른 기분이 그 기간에 없어도 칩을 남겨 원인을 보여 줍니다 */
    var moodChips = moodStats.rows.filter(function (r) { return r.count > 0 || (moodActive && r.value === Number(moodVal)); });
    var kindLbl = recordsKindLabel(ui.recordsFilter);
    var filtered = dates.filter(function (k) {
      var rec = state.logs[k] || null;
      if (ui.recordsFilter === 'mood' && !(rec && rec.mood)) return false;
      if (ui.recordsFilter === 'diary' && !(rec && rec.note)) return false;
      if (ui.recordsFilter === 'tasks' && !(L.dayInfo(state, k).doneCount > 0)) return false;
      if (moodActive && !(rec && Number(rec.mood) === Number(moodVal))) return false;
      return true;
    });
    var singleKind = (kindLbl && !(ui.recordsFilter === 'mood' && moodObj)) ? kindLbl : '';

    var html = '<div class="filter-row" id="records-kind-filter">' + filters.map(function (f) {
      var on = ui.recordsFilter === f.id;
      return '<button class="opt' + (on ? ' is-active' : '') + '" type="button" data-act="records-filter" data-filter="' + f.id + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + f.label + '</button>';
    }).join('') + '</div>';

    /* 1.25.0 + 1.27.0: 기분 필터 칩 — 전체 + 보고 있는 기간에 실제로 있는 기분(고른 기분은 없어도 유지) */
    if (moodChips.length) {
      html += '<div class="filter-row mood-filter-row" id="mood-filter-row" role="group" aria-label="기분별 필터">' +
        '<button class="opt mood-chip' + (!moodActive ? ' is-active' : '') + '" type="button" data-act="mood-filter" data-mood="all" aria-pressed="' + (!moodActive ? 'true' : 'false') + '">전체</button>' +
        moodChips.map(function (m) {
          var on = moodActive && Number(moodVal) === m.value;
          return '<button class="opt mood-chip' + (on ? ' is-active' : '') + '" type="button" data-act="mood-filter" data-mood="' + m.value + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
            '<span class="mood-chip__emoji" aria-hidden="true">' + m.emoji + '</span>' + esc(m.short) + '</button>';
        }).join('') + '</div>';
    }

    /* 기분 추이 */
    var series = L.moodSeries(state, 14);
    var logged = series.filter(function (d) { return d.mood; }).length;
    html += '<section class="section"><div class="card mood-chart">' +
      '<div class="row row--between"><div class="strong">최근 2주 기분</div><span class="muted text-sm">' + logged + '일 기록</span></div>' +
      moodChartSvg(series) +
      '<div class="mood-chart__axis"><span>' + esc(L.humanDate(series[0].key)) + '</span><span>오늘</span></div>' +
      '</div></section>';

    /* 1.25.0: 이번 달 기분 요약 미니 카드 */
    html += monthMoodMiniHtml();

    html += '<section class="section" id="daily-records"><div class="section-head"><h2>하루 기록</h2>' +
      '<div class="section-head__right">' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="share-open">' + icon('share', 'ic--sm') + '공유 카드</button>' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="diary-open" data-key="' + today + '">오늘 기록</button></div></div>';

    /* 1.27.0: 과거 달을 보는 동안 — 머리에 보고 있는 달과 그 달 기록 개수, 「최근 45일 보기」로 범위를 되돌립니다 */
    if (scope) {
      html += '<div class="record-scope" id="record-scope">' +
        '<span class="record-scope__label"><span aria-hidden="true">🗓️</span> <b class="record-scope__month">' + esc(scope.label) + '</b> · 기록 <b class="record-scope__count">' + num(dates.length) + '개</b></span>' +
        '<button class="btn btn--soft btn--sm record-scope__btn" type="button" data-act="records-recent">최근 45일 보기</button></div>';
    }

    /* 1.25.0 + 1.27.0: 결과 개수 — 적용한 조건(보고 있는 달/최근 45일 · 종류 · 기분)을 함께 보여 줍니다. */
    var cond = [scope ? scope.label : '최근 45일'];
    if (singleKind) cond.push(singleKind);
    if (moodObj) cond.push(moodObj.emoji + ' ' + moodObj.short);
    html += '<div class="record-result" id="record-result" aria-live="polite">' +
      '<span class="record-result__count">결과 <b>' + num(filtered.length) + '</b>개</span>' +
      '<span class="record-result__cond">' + esc(cond.join(' · ')) + (filtered.length > 30 ? ' · 최신 30개 표시' : '') + '</span></div>';

    if (!filtered.length) {
      if (!dates.length) {
        if (scope) {
          html += '<div class="empty record-empty" id="records-empty"><span class="empty__icon">🗓️</span>' +
            '<span class="empty__title">' + esc(scope.label) + '에는 기록이 없어요</span>' +
            '<span class="empty__desc">이 달에는 기분·일기·할 일 기록이 없어요.<br>다른 달을 골라 보거나 최근 45일로 돌아와 보세요.</span>' +
            '<button class="btn btn--soft btn--sm" type="button" data-act="records-recent">최근 45일 보기</button></div>';
        } else {
          html += '<div class="empty" id="records-empty"><span class="empty__icon">🫧</span><span class="empty__title">아직 기록이 없어요</span><span class="empty__desc">기분과 한 줄 일기를 남기면<br>여기에 차곡차곡 쌓여요.</span></div>';
        }
      } else {
        var title, desc, btn;
        if (moodObj && !singleKind) {
          title = (scope ? scope.label + '에는 ' : '') + '「' + moodLbl + '」 기분 기록이 없어요';
          desc = '다른 기분을 골라 보거나 기분 필터를 지워 보세요.';
          btn = '<button class="btn btn--soft btn--sm" type="button" data-act="mood-filter-reset">기분 필터 지우기</button>';
        } else if (!moodObj && singleKind) {
          title = (scope ? scope.label + '에는 ' : '') + singleKind + ' 기록이 없어요';
          desc = '다른 종류를 골라 보거나 필터를 지워 보세요.';
          btn = '<button class="btn btn--soft btn--sm" type="button" data-act="records-filter-reset">필터 지우기</button>';
        } else {
          title = '조건에 맞는 기록이 없어요';
          desc = (scope ? scope.label + '에 ' : '') + '기분 「' + moodLbl + '」과 ' + singleKind + ' 필터를 함께 적용했어요. 다른 조건을 골라 보거나 필터를 지워 보세요.';
          btn = '<button class="btn btn--soft btn--sm" type="button" data-act="records-filter-reset">필터 지우기</button>';
        }
        html += '<div class="empty record-empty" id="record-empty"><span class="empty__icon">🔎</span><span class="empty__title">' + esc(title) + '</span><span class="empty__desc">' + desc + '</span>' + btn + '</div>';
      }
    } else {
      html += '<div class="timeline">';
      filtered.slice(0, 30).forEach(function (k) {
        var info = L.dayInfo(state, k);
        var log = info.log;
        var mood = log && log.mood ? ND.moodByValue(log.mood) : null;
        html += '<button class="record-card" type="button" data-act="diary-open" data-key="' + k + '">' +
          '<span class="record-card__mood" style="background:' + (mood ? mood.color + '33' : 'var(--surface-2)') + '">' + (mood ? mood.emoji : '📝') + '</span>' +
          '<span class="record-card__body">' +
          '<span class="record-card__date">' + esc(recordDateLabel(k)) + '</span>' +
          (log && log.note ? '<span class="record-card__note">' + esc(log.note) + '</span>' : '<span class="record-card__empty">일기 없음</span>') +
          '<span class="record-card__meta">' + (info.tasks.length ? '할 일 ' + info.doneCount + '/' + info.tasks.length : '할 일 없음') +
          (info.stepTotal ? ' · 단계 ' + info.stepDone + '/' + info.stepTotal : '') +
          (info.habits.length ? ' · 습관 ' + info.habitDone + '/' + info.habits.length : '') + '</span>' +
          '</span>' +
          '<span class="muted">' + icon('right') + '</span>' +
          '</button>';
      });
      html += '</div>';
    }
    html += '</section>';
    return html;
  }

  function viewRecords() {
    var searching = !!L.searchKey(ui.searchQuery);
    var html = '<div class="records-tab' + (searching ? ' is-searching' : '') + '" id="records-tab">';
    html += topbar('마음과 하루의 기록', '기록',
      '<button class="icon-btn" type="button" data-act="share-open" aria-label="오늘의 달성 공유 카드">' + icon('share') + '</button>' +
      '<button class="icon-btn" type="button" data-act="settings-open" aria-label="설정">' + icon('settings') + '</button>');

    /* 1.18.0 기록 검색 — 탭 상단 입력·범위 칩·결과(렌더링을 분리해 입력칸을 다시 그리지 않음) */
    html += recordSearchHtml();
    html += '<div class="records-rest" id="records-rest">' + recordsRestHtml() + '</div>';
    html += '</div>';
    return html;
  }

  /* 1.25.0 + 1.26.0: 기록 탭 필터(기록 종류 · 기분 · 월)를 바꾸면 검색 결과와 아래 기록 영역을 함께 최신으로 맞춥니다. */
  function refreshRecordsViews(keepScroll) {
    if (!L.searchKey(ui.searchQuery)) { render(keepScroll ? { scroll: 'keep' } : undefined); return; }
    var rest = $('#records-rest');
    if (rest) rest.innerHTML = recordsRestHtml();
    updateSearchView();
  }

  /* 1.26.0: 다시 그린 뒤 같은 버튼으로 초점을 돌려줍니다(스크롤 유지). */
  function refocusAfter(sel, fallback) {
    var el = $(sel) || (fallback ? $(fallback) : null);
    if (el && !el.disabled && el.focus) { try { el.focus({ preventScroll: true }); } catch (e) { el.focus(); } }
  }

  /* ── 기록 검색 (1.18.0) ─
     입력할 때는 화면 전체를 다시 그리지 않고 결과 상자(#record-search-results)만 바꿉니다.
     그래서 한글 IME 조합 중에도 입력칸이 다시 만들어지지 않고 커서·조합이 끊기지 않습니다. */
  var SEARCH_SCOPES = [
    { id: 'all', label: '전체' },
    { id: 'diary', label: '일기' },
    { id: 'task', label: '할 일' },
    { id: 'habit', label: '습관' }
  ];

  function searchScopeLabel(id) {
    for (var i = 0; i < SEARCH_SCOPES.length; i++) if (SEARCH_SCOPES[i].id === id) return SEARCH_SCOPES[i].label;
    return '전체';
  }

  function searchScopeOf(id) {
    for (var i = 0; i < SEARCH_SCOPES.length; i++) if (SEARCH_SCOPES[i].id === id) return id;
    return 'all';
  }

  /* 글자 안의 일치 부분을 <mark>로 감쌉니다(나머지는 esc로 안전하게). */
  function searchHighlightHtml(text, query) {
    var s = String(text == null ? '' : text);
    var ranges = L.searchMatchRanges(s, query);
    if (!ranges.length) return esc(s);
    var out = '', pos = 0;
    for (var i = 0; i < ranges.length; i++) {
      out += esc(s.slice(pos, ranges[i][0])) + '<mark class="search-mark">' + esc(s.slice(ranges[i][0], ranges[i][1])) + '</mark>';
      pos = ranges[i][1];
    }
    return out + esc(s.slice(pos));
  }

  function searchGuideHtml() {
    return '<div class="search-guide">' +
      '<span class="search-guide__icon" aria-hidden="true">' + icon('search') + '</span>' +
      '<span class="search-guide__body">' +
      '<span class="search-guide__title">찾고 싶은 단어를 입력해 보세요</span>' +
      '<span class="search-guide__desc">일기·할 일·습관에서 지난 날짜까지 모두 찾아요.</span>' +
      '</span></div>';
  }

  function searchItemHtml(it, q) {
    var isDiary = it.kind === 'diary';
    var isHabit = it.kind === 'habit';
    var kindLabel = isDiary ? '일기' : (isHabit ? '습관' : '할 일');
    var emoji = isDiary ? '📝' : (isHabit ? '🌿' : '✅');
    var titleHtml = isDiary
      ? searchHighlightHtml(L.searchSnippet(it.title, q, ND.SEARCH_SNIPPET || 72), q)
      : searchHighlightHtml(it.title, q);
    var detailHtml = '';
    if (it.via === 'step' || it.via === 'memo') {
      var tag = it.via === 'step' ? '단계' : '메모';
      detailHtml = '<span class="search-item__detail"><span class="search-item__detail-tag">' + tag + '</span>' +
        searchHighlightHtml(L.searchSnippet(it.detail, q, 60), q) + '</span>';
    }
    var meta = [];
    var cat = ND.categoryById(it.category || 'etc');
    if (isDiary) {
      if (it.mood) { var m = ND.moodByValue(it.mood); if (m) meta.push(m.emoji + ' ' + esc(m.label)); }
    } else if (isHabit) {
      meta.push(cat.icon + ' ' + esc(cat.label));
      if (it.repeat) meta.push(esc(it.repeat));
    } else {
      meta.push(cat.icon + ' ' + esc(cat.label));
      meta.push(it.done ? '완료' : '미완료');
      if (it.repeat) meta.push('반복 ' + esc(it.repeat));
      else if (it.occurrence) meta.push('반복 일정');
    }
    var metaHtml = meta.length
      ? '<span class="search-item__meta">' + meta.map(function (x) { return '<span class="search-item__meta-item">' + x + '</span>'; }).join('<span class="search-item__dot" aria-hidden="true">·</span>') + '</span>'
      : '';
    return '<button class="search-item" type="button" data-act="search-open" data-kind="' + it.kind + '" data-key="' + esc(it.date) + '">' +
      '<span class="search-item__icon search-item__icon--' + it.kind + '" aria-hidden="true">' + emoji + '</span>' +
      '<span class="search-item__body">' +
      '<span class="search-item__top"><span class="search-item__date">' + esc(recordDateLabel(it.date)) + '</span>' +
      '<span class="search-chip search-chip--' + it.kind + '">' + kindLabel + '</span></span>' +
      '<span class="search-item__title">' + titleHtml + '</span>' +
      detailHtml + metaHtml +
      '</span>' +
      '<span class="search-item__go" aria-hidden="true">' + icon('right') + '</span>' +
      '</button>';
  }

  function searchEmptyHtml(res) {
    var other = res.allTotal - res.total;
    var moodObj = res.mood ? ND.moodByValue(res.mood) : null;
    var desc, btns = [];
    if (res.scope !== 'all' && other > 0) {
      desc = '다른 범위에 ' + num(other) + '개가 있어요.';
      btns.push('<button class="btn btn--soft btn--sm" type="button" data-act="search-scope-all">전체에서 보기</button>');
    } else if (moodObj) {
      desc = '기분 필터 ' + moodObj.emoji + ' ' + esc(moodObj.label) + '을 함께 적용했어요.<br>다른 기분을 골라 보거나 기분 필터를 지워 보세요.';
    } else {
      desc = '다른 단어로 찾아보거나<br>검색 범위를 바꿔 보세요.';
    }
    if (moodObj) btns.push('<button class="btn btn--soft btn--sm" type="button" data-act="mood-filter-reset">기분 필터 지우기</button>');
    var btnHtml = btns.length ? '<div class="btn-row mt-8">' + btns.join('') + '</div>' : '';
    return '<div class="empty search-empty">' +
      '<span class="empty__icon" aria-hidden="true">🔍</span>' +
      '<span class="empty__title">「' + esc(res.query) + '」 검색 결과가 없어요</span>' +
      '<span class="empty__desc">' + desc + '</span>' + btnHtml +
      '</div>';
  }

  function searchMoodValue() {
    if (ui.moodFilter === 'all' || ui.moodFilter === null || ui.moodFilter === undefined) return null;
    var v = Number(ui.moodFilter);
    return ND.moodByValue(v) ? v : null;
  }

  function searchResultsHtml() {
    var q = L.searchKey(ui.searchQuery);
    if (!q) return searchGuideHtml();
    var mv = searchMoodValue();
    var res = L.searchRecords(state, ui.searchQuery, ui.searchScope, mv ? { mood: mv } : null);
    if (!res.total) return searchEmptyHtml(res);
    var moodObj = mv ? ND.moodByValue(mv) : null;
    var html = '<div class="search-summary">' +
      '<span class="search-summary__count">「' + esc(res.query) + '」 검색 결과 <b>' + num(res.total) + '</b>개</span>' +
      (moodObj ? '<button class="search-mood" type="button" data-act="mood-filter-reset" aria-label="기분 필터 ' + esc(moodObj.label) + ' 지우기">' + moodObj.emoji + ' ' + esc(moodObj.short) + ' ✕</button>' : '') +
      '<span class="search-summary__scope">' + esc(res.scope === 'all' ? '전체 기록' : searchScopeLabel(res.scope)) + '에서</span></div>';
    if (res.limited > 0) {
      html += '<p class="search-more">전체 ' + num(res.total) + '개 중 최신 ' + num(res.items.length) + '개만 보여요.</p>';
    }
    html += '<div class="search-list">' + res.items.map(function (it) { return searchItemHtml(it, q); }).join('') + '</div>';
    return html;
  }

  function recordSearchHtml() {
    var val = String(ui.searchQuery || '');
    var scopes = SEARCH_SCOPES.map(function (s) {
      var on = ui.searchScope === s.id;
      return '<button class="opt record-search__scope' + (on ? ' is-active' : '') + '" type="button" data-act="search-scope" data-scope="' + s.id + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + s.label + '</button>';
    }).join('');
    return '<section class="record-search" id="record-search" aria-label="기록 검색">' +
      '<div class="record-search__bar">' +
      '<span class="record-search__icon" aria-hidden="true">' + icon('search') + '</span>' +
      '<input class="input record-search__input" id="record-search-input" type="text" inputmode="search" enterkeyhint="search" role="searchbox" data-field="recordSearch" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="80" placeholder="일기·할 일 검색" aria-label="일기·할 일 검색" value="' + esc(val) + '">' +
      '<button class="record-search__clear" id="record-search-clear" type="button" data-act="search-clear" aria-label="검색어 지우기"' + (val.length ? '' : ' hidden') + '>' + icon('close', 'ic--sm') + '</button>' +
      '</div>' +
      '<div class="record-search__scopes" role="group" aria-label="검색 범위">' + scopes + '</div>' +
      '<div class="record-search__results" id="record-search-results" aria-live="polite">' + searchResultsHtml() + '</div>' +
      '</section>';
  }

  function syncSearchScopeChips() {
    $$('.record-search__scope').forEach(function (b) {
      var on = b.getAttribute('data-scope') === ui.searchScope;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }

  /* 검색 결과 상자만 다시 그립니다(입력칸·칩·아래 기록 영역은 건드리지 않음). */
  function updateSearchView() {
    var root = $('#records-tab');
    if (!root) return;
    var input = $('#record-search-input');
    if (input) ui.searchQuery = input.value;
    var searching = !!L.searchKey(ui.searchQuery);
    root.classList.toggle('is-searching', searching);
    var clear = $('#record-search-clear');
    if (clear) clear.hidden = !(input && input.value.length > 0);
    syncSearchScopeChips();
    var host = $('#record-search-results');
    if (host) host.innerHTML = searchResultsHtml();
  }

  /* 검색 결과에서 날짜 상세(캘린더)로 이동 — 그 날의 상세 패널이 바로 보이게 스크롤합니다. */
  function openDayDetail(key) {
    if (!key) return;
    var d = L.parseKey(key);
    ui.tab = 'calendar';
    ui.calYear = d.getFullYear();
    ui.calMonth = d.getMonth();
    ui.calSelected = key;
    render();
    var panel = document.querySelector('.day-panel');
    if (panel) {
      var top = panel.getBoundingClientRect().top + window.scrollY - 12;
      window.scrollTo(0, Math.max(0, top));
    }
  }

  function shortDate(key) {
    var d = L.parseKey(key);
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 달성';
  }

  function recordDateLabel(key) {
    var rel = L.relativeDay(key);
    var human = L.humanDate(key);
    return rel === human ? human : rel + ' · ' + human;
  }

  function moodChartSvg(series) {
    var w = 300, h = 88, padX = 8, padY = 10;
    var step = (w - padX * 2) / Math.max(1, series.length - 1);
    var points = [];
    var dots = '';
    var bands = '';
    for (var b = 1; b <= 5; b++) {
      var y = padY + ((5 - b) / 4) * (h - padY * 2);
      bands += '<line x1="0" y1="' + y.toFixed(1) + '" x2="' + w + '" y2="' + y.toFixed(1) + '" stroke="var(--line)" stroke-width="1" stroke-dasharray="3 5"/>';
    }
    series.forEach(function (d, i) {
      if (!d.mood) return;
      var x = padX + i * step;
      var y = padY + ((5 - d.mood) / 4) * (h - padY * 2);
      points.push([x, y]);
      var mood = ND.moodByValue(d.mood);
      dots += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="4.2" fill="' + mood.color + '" stroke="var(--surface)" stroke-width="1.6"/>';
    });
    var path = points.map(function (p, i) {
      return (i === 0 ? 'M' : 'L') + p[0].toFixed(1) + ' ' + p[1].toFixed(1);
    }).join(' ');
    var area = points.length > 1
      ? path + ' L' + points[points.length - 1][0].toFixed(1) + ' ' + (h - padY) + ' L' + points[0][0].toFixed(1) + ' ' + (h - padY) + ' Z'
      : '';
    return '<svg class="mood-chart__svg" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="최근 2주 기분 추이">' +
      bands +
      (area ? '<path d="' + area + '" fill="var(--brand-soft)" opacity="0.65"/>' : '') +
      (points.length > 1 ? '<path d="' + path + '" fill="none" stroke="var(--brand-strong)" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>' : '') +
      dots +
      (points.length ? '' : '<text x="' + (w / 2) + '" y="' + (h / 2) + '" text-anchor="middle" font-size="12" fill="var(--text-mute)">기분을 기록하면 여기에 보여요</text>') +
      '</svg>';
  }

  /* ── 주간 리포트 (최근 7일 날짜별 루틴 달성률 + 연속 배지) ──
   * 1.19.0: 한 줄 총평 · 지난주 비교 한 줄 · 진행 중 안내 · 공유 카드 버튼 */
  function weekRangeLabel(r) {
    var f = L.parseKey(r.from), t = L.parseKey(r.to);
    return (f.getMonth() + 1) + '월 ' + f.getDate() + '일 ~ ' + (t.getMonth() + 1) + '월 ' + t.getDate() + '일';
  }

  function weeklyReportHtml() {
    var r = L.weekReport(state);
    var line = L.weekReportLine(r);
    var badges = L.streakBadges(state);
    var today = L.todayKey();
    var cmp = r.compare;
    var trend = !cmp.hasPrev ? '🕰️'
      : (cmp.rateDiff > 0 || (cmp.rateDiff === 0 && cmp.doneDiff > 0) ? '📈'
        : (cmp.rateDiff < 0 || (cmp.rateDiff === 0 && cmp.doneDiff < 0) ? '📉' : '➖'));
    var inProgress = r.to === today;
    return '<section class="section" id="weekly-report">' +
      '<div class="section-head"><h2>이번 주 리포트</h2><span class="muted">최근 7일 · 루틴 달성률</span></div>' +
      '<div class="card weekly-report">' +
      '<div class="wr-sum">' +
      '<div class="wr-sum__item"><span class="wr-sum__label">총 완료</span><span class="wr-sum__value">' + r.totalDone + '<small>개</small></span><span class="wr-sum__sub">할 일+습관</span></div>' +
      '<div class="wr-sum__item"><span class="wr-sum__label">최고 연속</span><span class="wr-sum__value">' + r.bestStreak + '<small>일</small></span><span class="wr-sum__sub">' + (r.currentStreak > 0 ? '지금 ' + r.currentStreak + '일째' : '오늘부터 시작') + '</span></div>' +
      '<div class="wr-sum__item"><span class="wr-sum__label">평균 달성률</span><span class="wr-sum__value">' + pct(r.avgRate) + '<small>%</small></span><span class="wr-sum__sub">루틴 있던 ' + r.activeDays + '일</span></div>' +
      '</div>' +
      '<div class="wr-chart" role="img" aria-label="최근 7일 날짜별 루틴 달성률 차트">' +
      r.days.map(function (d) {
        var h = d.total ? Math.max(d.done ? 6 : 0, Math.round(d.rate * 100)) : 0;
        return '<div class="wr-col' + (d.key === today ? ' is-today' : '') + (d.total ? '' : ' is-empty') + '">' +
          '<span class="wr-col__pct">' + (d.total ? pct(d.rate) + '%' : '–') + '</span>' +
          '<div class="wr-col__track"><div class="wr-col__fill" style="height:' + h + '%"></div></div>' +
          '<span class="wr-col__day">' + d.weekday + '</span>' +
          '<span class="wr-col__date">' + d.label + '</span>' +
          '</div>';
      }).join('') +
      '</div>' +
      '<p class="wr-note">날마다의 루틴 달성률 · 7일 합계 ' + r.totalDone + '/' + r.totalAll + ' 완료' +
      (r.bestDay ? ' · 최고 ' + r.bestDay.weekday + '요일 ' + pct(r.bestDay.rate) + '%' : '') + '</p>' +
      '<div class="wr-line" id="weekly-line">' +
      '<span class="wr-line__label">이번 주 한 줄 총평</span>' +
      '<div class="wr-line__body"><span class="wr-line__emoji" aria-hidden="true">' + line.emoji + '</span>' +
      '<span class="wr-line__text">' + esc(line.text) + '</span></div></div>' +
      '<div class="wr-cmp' + (cmp.hasPrev ? '' : ' is-none') + '" id="weekly-compare">' +
      '<span class="wr-cmp__icon" aria-hidden="true">' + trend + '</span>' +
      '<span class="wr-cmp__body"><span class="wr-cmp__text">' + esc(cmp.text) + '</span>' +
      '<span class="wr-cmp__sub">지난주 ' + esc(cmp.prevLabel) +
      (cmp.hasPrev ? ' · 달성률 ' + cmp.prevAvgPct + '% · 완료 ' + cmp.prevDone + '개' : '') + '</span></span></div>' +
      (inProgress ? '<p class="wr-progress" id="weekly-progress">⏳ 오늘은 아직 진행 중이에요. 오늘 완료를 더하면 총평이 바뀔 수 있어요.</p>' : '') +
      '<button class="btn btn--soft btn--sm wr-share-btn" type="button" data-act="week-share-open" id="weekly-share-btn">' + icon('share', 'ic--sm') + '이번 주 리포트 공유 카드</button>' +
      '</div>' +
      '<div class="wr-badges">' + badges.map(function (b) {
        return '<div class="wr-badge' + (b.unlocked ? ' is-on' : '') + '" title="' + esc(b.desc) + '">' +
          '<span class="wr-badge__icon">' + (b.unlocked ? b.icon : '🔒') + '</span>' +
          '<span class="wr-badge__name">' + b.days + '일 연속</span>' +
          '<span class="wr-badge__pts">+' + b.points + ' 별</span></div>';
      }).join('') + '</div>' +
      '<p class="muted text-sm mt-8">3·7·14·30일 연속을 채우면 배지와 보너스 별을 한 번씩 받아요.</p>' +
      '</section>';
  }

  /* ── 집중 기록 (1.17.0) — 이번 주 요일별 막대 + 요약 + 최근 10개 ── */
  function focusLogDateLabel(key) {
    var today = L.todayKey();
    if (key === today) return '오늘 · ' + L.humanDate(key);
    if (key === L.addDays(today, -1)) return '어제 · ' + L.humanDate(key);
    return L.humanDate(key);
  }

  function focusLogItemHtml(it, catId) {
    var title = String(it.taskTitle || '').trim();
    var label = title || (it.taskId ? '고른 할 일' : '할 일 없이 집중');
    var isFree = !title;
    return '<li class="fl-item"' + (catId ? ' data-cat="' + esc(catId) + '"' : '') + '>' +
      '<span class="fl-item__main">' +
      '<span class="fl-item__task' + (isFree ? ' is-free' : '') + '">' + esc(label) + '</span>' +
      '<span class="fl-item__date">' + esc(focusLogDateLabel(it.date)) + '</span>' +
      '</span>' +
      '<span class="fl-item__min">' + num(Math.max(0, Math.floor(Number(it.minutes) || 0))) + '<small>분</small></span>' +
      '</li>';
  }

  /* 1.25.0: 분 → '3시간 10분' / '45분' */
  function focusDurationText(min) {
    var m = Math.max(0, Math.floor(Number(min) || 0));
    if (m < 60) return num(m) + '분';
    var h = Math.floor(m / 60), r = m % 60;
    return r ? num(h) + '시간 ' + num(r) + '분' : num(h) + '시간';
  }

  function shortMonthDay(key) {
    var d = L.parseKey(key);
    return (d.getMonth() + 1) + '.' + d.getDate();
  }

  /* 1.26.0: 집중 카테고리 필터 — 30일 분포에 없는 유효 카테고리도 빈 상태로 보여 줍니다. */
  function focusCatFilter(s30) {
    if (!s30.hasData || !ui.focusCat) return null;
    if (String(ui.focusCat) === 'general') return { id: 'general', label: '일반 집중', icon: '🎯' };
    var c = ND.categoryById(String(ui.focusCat));
    return { id: c.id, label: c.label, icon: c.icon };
  }

  function focusCatBarHtml(cat, sess) {
    return '<div class="focus-cat-bar" id="focus-cat-bar" role="group" aria-label="집중 카테고리 필터">' +
      '<button class="opt focus-cat-chip is-active" type="button" data-act="focus-cat-clear" aria-label="카테고리 필터 ' + esc(cat.label) + ' 해제">' + cat.icon + ' ' + esc(cat.label) + ' <span aria-hidden="true">✕</span></button>' +
      '<button class="opt focus-cat-chip" type="button" data-act="focus-cat-reset">전체</button>' +
      '<span class="focus-cat-result" id="focus-cat-result" aria-live="polite">' + (sess.hasData
        ? '최근 30일 · ' + esc(cat.label) + ' ' + num(sess.totalCount) + '개 세션 · ' + focusDurationText(sess.totalMinutes)
        : '최근 30일 · ' + esc(cat.label) + ' 기록 없음') + '</span>' +
      '</div>';
  }

  function focusCatEmptyHtml(cat) {
    return '<div class="empty focus-cat-empty" id="focus-cat-empty">' +
      '<span class="empty__icon">🔎</span>' +
      '<span class="empty__title">최근 30일 ' + esc(cat.label) + ' 집중 기록이 없어요</span>' +
      '<span class="empty__desc">다른 카테고리를 골라 보거나 전체 기록으로 돌아와 보세요.</span>' +
      '<button class="btn btn--soft" type="button" data-act="focus-cat-reset">전체 기록 보기</button>' +
      '</div>';
  }

  /* 1.25.0 + 1.26.0: 최근 30일 집중 합계 · 카테고리별 분포(눌러서 최근 기록 거르기) · 가장 집중한 요일 한 줄 */
  function focusRange30Html(s) {
    s = s || L.focusRangeStats(state, 30);
    var range = shortMonthDay(s.from) + ' ~ ' + shortMonthDay(s.to);
    var html = '<div class="focus-30" id="focus-30">' +
      '<div class="focus-30__head"><span class="focus-30__title">최근 30일 집중</span><span class="focus-30__range">' + esc(range) + '</span></div>';
    if (!s.hasData) {
      return html + '<p class="focus-30__empty" id="focus-30-empty">최근 30일에는 집중 기록이 없어요. 집중 타이머를 끝까지 마치면 여기에 요약이 쌓여요.</p></div>';
    }
    html += '<div class="focus-30__sum">' +
      '<span class="focus-30__total" id="focus-30-total">' + focusDurationText(s.totalMinutes) + '</span>' +
      '<span class="focus-30__sub" id="focus-30-sub">' + num(s.totalMinutes) + '분 · ' + num(s.totalCount) + '회 · ' + s.activeDays + '일 집중</span></div>';
    html += '<div class="fc-list" id="focus-30-cats">' + s.categories.map(function (c) {
      var p = Math.round(c.ratio * 100);
      var on = ui.focusCat === c.id;
      return '<button class="fc-row fc-row--btn' + (on ? ' is-active' : '') + '" type="button" data-act="focus-cat" data-cat="' + c.id + '" data-min="' + c.minutes + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc(c.label + ' ' + focusDurationText(c.minutes) + ' · ' + c.count + '회, 기록 거르기') + '">' +
        '<span class="fc-row__top"><span class="fc-row__name">' + c.icon + ' ' + esc(c.label) + '</span>' +
        '<span class="fc-row__val">' + focusDurationText(c.minutes) + '<small>' + p + '% · ' + c.count + '회</small></span></span>' +
        '<span class="bar fc-row__bar"><i style="width:' + Math.max(4, p) + '%"></i></span>' +
        '</button>';
    }).join('') + '</div>';
    if (s.bestWeekday) {
      html += '<p class="focus-30__best" id="focus-30-best">가장 집중한 요일은 <b>' + esc(s.bestWeekday.full) + '</b> · ' + focusDurationText(s.bestWeekday.minutes) + ' (' + Math.round(s.bestWeekday.ratio * 100) + '%)</p>';
    }
    return html + '</div>';
  }

  function focusLogHtml() {
    var list = Array.isArray(state.focusLog) ? state.focusLog : [];
    var head = '<section class="section" id="focus-log"><div class="section-head"><h2>집중 기록</h2>' +
      '<span class="muted">' + (list.length ? '이번 주 · 요일별 집중 시간' : '기록 없음') + '</span></div>';
    if (!list.length) {
      return head + '<div class="card card--pad empty focus-log-empty" style="padding:18px">' +
        '<span class="empty__icon">⏱️</span>' +
        '<span class="empty__title">아직 집중 기록이 없어요</span>' +
        '<span class="empty__desc">집중 타이머를 끝까지 마치면<br>이번 주 기록이 여기에 쌓여요.</span>' +
        '<button class="btn btn--soft" type="button" data-act="focus-open">집중 시작하기</button>' +
        '</div></section>';
    }
    var w = L.focusLogWeek(state);
    var totals = L.focusLogTotals(state);
    var s30 = L.focusRangeStats(state, 30);
    var fcat = focusCatFilter(s30);
    if (fcat && ui.focusCat !== fcat.id) ui.focusCat = fcat.id;
    var fSess = fcat ? L.focusCatSessions(state, fcat.id, 30) : null;
    var recent = fcat ? fSess.items.slice(0, 10) : L.focusLogRecent(state, 10);
    var today = w.today;
    var weekRange = state.settings.weekStart === 0 ? '일~토' : '월~일';
    var todayValue = today.count ? num(today.count) + '회 · ' + num(today.minutes) + '분' : '아직 없어요';
    var bestTxt = w.bestDay ? ' · 이번 주 최고 ' + w.bestDay.weekday + '요일 ' + num(w.bestDay.minutes) + '분' : '';
    var recentLabel = fcat
      ? esc(fcat.label) + ' ' + num(fSess.totalCount) + '개' + (fSess.totalCount > 10 ? ' · 최신 10개' : '')
      : (list.length > 10 ? '최근 10개' : '최근 ' + list.length + '개');
    var chart = w.days.map(function (d) {
      var h = w.maxMinutes && d.minutes ? Math.max(8, Math.round(d.minutes / w.maxMinutes * 100)) : 0;
      return '<div class="fl-col' + (d.isToday ? ' is-today' : '') + (d.minutes ? '' : ' is-empty') + '" data-date="' + d.key + '">' +
        '<span class="fl-col__min">' + (d.minutes ? num(d.minutes) + '분' : '–') + '</span>' +
        '<div class="fl-col__track"><div class="fl-col__fill" style="height:' + h + '%"></div></div>' +
        '<span class="fl-col__day">' + d.weekday + '</span>' +
        '<span class="fl-col__date">' + d.label + '</span>' +
        '</div>';
    }).join('');
    return head +
      '<div class="card focus-log">' +
      '<div class="fl-sum">' +
      '<div class="fl-sum__item"><span class="fl-sum__label">이번 주</span><span class="fl-sum__value">' + num(w.totalCount) + '회 · ' + num(w.totalMinutes) + '분</span><span class="fl-sum__sub">' + weekRange + '</span></div>' +
      '<div class="fl-sum__item"><span class="fl-sum__label">오늘</span><span class="fl-sum__value' + (today.count ? '' : ' is-zero') + '">' + todayValue + '</span><span class="fl-sum__sub">' + (today.count ? '완료한 집중' : '아직 기록 전') + '</span></div>' +
      '<div class="fl-sum__item"><span class="fl-sum__label">누적</span><span class="fl-sum__value">' + num(totals.count) + '회 · ' + num(totals.minutes) + '분</span><span class="fl-sum__sub">지금까지</span></div>' +
      '</div>' +
      '<div class="fl-chart" role="img" aria-label="이번 주 요일별 집중 시간 · 합계 ' + w.totalCount + '회 ' + w.totalMinutes + '분">' + chart + '</div>' +
      '<p class="fl-note">끝까지 마친 집중만 기록해요 · 휴식·초기화는 세지 않아요' + bestTxt + '</p>' +
      focusRange30Html(s30) +
      '<div class="fl-recent">' +
      '<div class="fl-recent__head"><span class="fl-recent__title">최근 기록</span><span class="muted">' + recentLabel + '</span></div>' +
      (fcat ? focusCatBarHtml(fcat, fSess) : '') +
      (fcat && !fSess.hasData
        ? focusCatEmptyHtml(fcat)
        : '<ul class="fl-list">' + recent.map(function (it) { return focusLogItemHtml(it, fcat ? fcat.id : null); }).join('') + '</ul>') +
      '</div>' +
      '</div></section>';
  }

  /* ── 통계 */
  function viewStats() {
    var o = L.overview(state);
    var lv = o.level;
    var achievedCount = L.achievementList(state).filter(function (a) { return a.unlocked; }).length;

    var html = topbar('성장과 성취', '통계',
      '<button class="icon-btn" type="button" data-act="share-open" aria-label="오늘의 달성 공유 카드">' + icon('share') + '</button>' +
      '<button class="icon-btn" type="button" data-act="achievements-open" aria-label="업적">' + icon('trophy') + '</button>' +
      '<button class="icon-btn" type="button" data-act="settings-open" aria-label="설정">' + icon('settings') + '</button>');

    html += '<section class="level-card">' +
      '<div class="level-card__top">' +
      '<div class="level-orb">Lv.' + lv.level + '</div>' +
      '<div><div class="level-card__name">' + esc(state.profile.characterName || '나의 캐릭터') + josa(state.profile.characterName || '나의 캐릭터', '과', '와') + ' 함께 Lv.' + lv.level + '</div>' +
      '<div class="level-card__sub">최고 레벨 ' + o.bestLevel + ' · 누적 ' + num(lv.total) + ' XP</div></div>' +
      '</div>' +
      '<div class="xp"><div class="xp__bar"><i style="width:' + Math.round(lv.ratio * 100) + '%"></i></div>' +
      '<div class="xp__labels"><span>' + (lv.maxed ? '최고 레벨에 도달했어요' : '다음 레벨까지 ' + num(lv.remain) + ' XP') + '</span><span>' + Math.round(lv.ratio * 100) + '%</span></div></div>' +
      '<div class="goal-row">' +
      '<span class="pill pill--star">' + icon('star', 'ic--sm ic--fill') + '보유 ' + num(o.points) + '</span>' +
      '<span class="pill">누적 별 ' + num(o.lifetimePoints) + '</span>' +
      '<span class="pill pill--good">' + (o.dayStreak > 0 ? '🔥 ' + o.dayStreak + '일 연속' : '오늘부터 시작') + '</span>' +
      '</div></section>';

    html += '<div class="stat-grid">' +
      statCard('오늘 완료', o.today.done + '<small>/' + o.today.total + '</small>', '완료율 ' + pct(o.today.rate) + '%') +
      statCard('주간 완료율', pct(o.week.rate) + '<small>%</small>', o.week.done + '/' + o.week.total + ' 완료') +
      statCard('월간 완료율', pct(o.month.rate) + '<small>%</small>', o.month.done + '/' + o.month.total + ' 완료') +
      statCard('누적 완료', num(o.completed) + '<small>개</small>', '습관 완료 ' + num(o.habitCompleted) + '회') +
      statCard('습관 달성률', pct(o.habitWeek.rate) + '<small>%</small>', '이번 주 ' + o.habitWeek.done + '/' + o.habitWeek.scheduled) +
      statCard('이번 달 습관', pct(o.habitMonth.rate) + '<small>%</small>', o.habitMonth.done + '/' + o.habitMonth.scheduled) +
      '</div>';

    /* 주간 리포트: 7일 날짜별 달성률 차트 + 이번 주 요약 + 연속 배지 */
    html += weeklyReportHtml();

    /* 집중 기록 (1.17.0): 이번 주 요일별 집중 분 + 요약 + 최근 10개 */
    html += focusLogHtml();

    /* 기분 추이 */
    var moodSeries = L.moodSeries(state, 14);
    var moodDays = moodSeries.filter(function (d) { return d.mood; }).length;
    html += '<section class="section"><div class="section-head"><h2>기분 추이</h2><span class="muted">' + moodDays + '일 기록</span></div>' +
      '<div class="card mood-chart">' + moodChartSvg(moodSeries) +
      '<div class="mood-chart__axis"><span>' + esc(L.humanDate(moodSeries[0].key)) + '</span><span>오늘</span></div></div></section>';

    /* 이번 달 리포트 입구 (1.12.0) — 이번 달 섹션(기분 분포·카테고리) 바로 위 */
    html += monthLinkHtml();

    /* 이번 달 기분 분포 + 카테고리별 달성률 */
    html += moodDistHtml();
    html += categoryRateHtml();

    /* 습관별 통계 (1.20.0: 행을 누르면 습관 상세 시트 — 12주 잔디밭·요일별 달성률) */
    if (state.habits.length) {
      html += '<section class="section" id="habit-stats"><div class="section-head"><h2>습관별 기록</h2><span class="muted">눌러서 자세히 보기</span></div><div class="stack">';
      state.habits.forEach(function (h) {
        var w = L.habitWeekStats(state, h, L.todayKey());
        var m = L.habitMonthStats(state, h, L.todayKey());
        var streak = L.habitStreak(state, h, L.todayKey());
        var cat = ND.categoryById(h.category);
        html += '<div class="habit-stat" data-habit-id="' + esc(h.id) + '">' +
          '<button class="habit-stat__hit" type="button" role="button" data-act="habit-detail" data-id="' + esc(h.id) + '" aria-label="' + esc(h.title) + ' 상세 보기 — 최근 12주 잔디밭과 요일별 달성률" aria-haspopup="dialog">' +
          '<span class="habit-stat__title">' + cat.icon + ' ' + esc(h.title) + '</span>' +
          '<span class="habit-stat__nums">' + (streak > 0 ? '🔥 ' + streak + '일 · ' : '') + '주 ' + pct(w.rate) + '% · 월 ' + pct(m.rate) + '%</span>' +
          '<span class="habit-stat__bar bar"><i style="width:' + Math.round(w.rate * 100) + '%"></i></span>' +
          '</button>' +
          '<button class="btn btn--ghost btn--sm habit-stat__edit" type="button" data-act="habit-edit" data-id="' + h.id + '" aria-label="' + esc(h.title) + ' 수정">' + icon('pencil', 'ic--sm') + '</button>' +
          '</div>';
      });
      html += '</div></section>';
    }

    /* 업적 */
    var list = L.achievementList(state);
    html += '<section class="section"><div class="section-head"><h2>업적</h2>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="achievements-open">전체 보기</button></div>' +
      '<div class="ach-grid">' + list.slice(0, 8).map(function (a) {
        return '<div class="ach' + (a.unlocked ? '' : ' is-locked') + (a.unlocked && !a.seen ? ' is-new' : '') + '">' +
          '<span class="ach__icon">' + a.def.icon + '</span>' +
          '<span class="ach__name">' + esc(a.def.name) + '</span></div>';
      }).join('') + '</div>' +
      '<p class="muted text-sm mt-8">' + achievedCount + ' / ' + ND.ACHIEVEMENTS.length + ' 개 달성</p></section>';

    /* 성장 기록 */
    var created = state.createdAt ? state.createdAt.slice(0, 10) : L.todayKey();
    html += '<section class="section"><div class="section-head"><h2>성장 기록</h2></div>' +
      '<div class="card card--pad stack stack--sm">' +
      '<div class="row row--between"><span class="text-sm text-soft">함께한 날</span><span class="strong">' + Math.max(1, L.diffDays(created, L.todayKey()) + 1) + '일째</span></div>' +
      '<div class="row row--between"><span class="text-sm text-soft">최고 레벨</span><span class="strong">Lv.' + o.bestLevel + '</span></div>' +
      '<div class="row row--between"><span class="text-sm text-soft">누적 경험치</span><span class="strong">' + num(lv.total) + ' XP</span></div>' +
      '<div class="row row--between"><span class="text-sm text-soft">누적 별 포인트</span><span class="strong">' + num(o.lifetimePoints) + ' 개</span></div>' +
      '<div class="row row--between"><span class="text-sm text-soft">구매한 아이템</span><span class="strong">' + Math.max(0, state.inventory.owned.length - ND.SHOP.filter(function (i) { return i.starter; }).length) + '개</span></div>' +
      '</div></section>';

    return html;
  }

  /* ── 이번 달 기분 분포 카드 */
  function moodDistHtml() {
    var d = L.moodMonthStats(state);
    var html = '<section class="section" id="mood-dist"><div class="section-head"><h2>이번 달 기분 분포</h2>' +
      '<span class="muted">' + (d.total ? d.total + '일 기록 · 평균 ' + d.average.toFixed(1) : '기록 없음') + '</span></div>';
    if (!d.total) {
      return html + '<div class="card card--pad empty" style="padding:18px">' +
        '<span class="empty__icon">🙂</span>' +
        '<span class="empty__title">이번 달 기분을 아직 기록하지 않았어요</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="diary-open" data-key="' + L.todayKey() + '">오늘 기분 남기기</button>' +
        '</div></section>';
    }
    var rows = d.rows.map(function (r) {
      var p = Math.round(r.ratio * 100);
      return '<div class="mood-dist__row' + (r.count ? '' : ' is-zero') + '" data-mood="' + r.value + '">' +
        '<span class="mood-dist__emoji" aria-hidden="true">' + r.emoji + '</span>' +
        '<span class="mood-dist__label">' + esc(r.short) + '</span>' +
        '<span class="bar mood-dist__bar"><i style="width:' + (r.count ? Math.max(4, p) : 0) + '%;background:' + r.color + '"></i></span>' +
        '<span class="mood-dist__count">' + r.count + '<small>회</small></span>' +
        '</div>';
    }).join('');
    var top = d.top ? '<p class="mood-dist__top">이번 달은 <b>' + d.top.emoji + ' ' + esc(d.top.label) + '</b>이 가장 많았어요 · ' + d.top.count + '회</p>' : '';
    return html + '<div class="card card--pad mood-dist">' + rows + top + '</div></section>';
  }

  /* ── 이번 달 카테고리별 완료율 카드 */
  function categoryRateHtml() {
    var c = L.categoryMonthStats(state);
    var html = '<section class="section" id="cat-rate"><div class="section-head"><h2>카테고리별 달성률</h2>' +
      '<span class="muted">이번 달 할 일 ' + c.done + '/' + c.total + '</span></div>';
    if (!c.rows.length) {
      return html + '<div class="card card--pad empty" style="padding:18px">' +
        '<span class="empty__icon">🗂️</span>' +
        '<span class="empty__title">이번 달 할 일이 아직 없어요</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="task-new">할 일 추가</button>' +
        '</div></section>';
    }
    var rows = c.rows.map(function (r) {
      var p = Math.round(r.rate * 100);
      return '<div class="cat-stat" data-cat="' + r.id + '" data-rate="' + p + '">' +
        '<div class="cat-stat__top">' +
        '<span class="cat-stat__name">' + r.icon + ' ' + esc(r.label) + '</span>' +
        '<span class="cat-stat__num"><b>' + p + '%</b> · ' + r.done + '/' + r.total + '</span></div>' +
        '<div class="bar cat-stat__bar"><i style="width:' + (r.done ? Math.max(4, p) : 0) + '%"></i></div>' +
        '</div>';
    }).join('');
    var best = c.rows[0].rate > 0
      ? '<p class="cat-stat__best">가장 잘 지킨 카테고리는 <b>' + c.rows[0].icon + ' ' + esc(c.rows[0].label) + '</b> (' + Math.round(c.rows[0].rate * 100) + '%)이에요</p>'
      : '<p class="cat-stat__best">아직 완료한 할 일이 없어요. 하나만 끝내도 달라져요.</p>';
    return html + '<div class="card card--pad cat-rate">' + rows + best + '</div></section>';
  }

  /* ── 이번 달 리포트 (1.12.0) ─
   * 통계 탭의 「이번 달 리포트 보기」 → 12월 1일~오늘 요약 · 지난달 같은 기간 비교 ·
   * 한 줄 총평 · 1080×1440 공유 카드(별도 미리보기 시트의 PNG 저장). */
  function monthLinkHtml() {
    var r = L.monthReport(state);
    var range = r.monthLabel + ' 1일' + (r.uptoDay > 1 ? '~' + r.uptoDay + '일' : '');
    var sub = r.hasData
      ? '루틴 달성률 ' + pct(r.avgRate) + '% · 완료 ' + r.done + '개 · 완벽한 날 ' + r.perfectDays + '일'
      : '아직 기록이 없어요 · 첫 실천을 남겨 볼까요?';
    return '<section class="section" id="month-report-link">' +
      '<div class="section-head"><h2>이번 달 리포트</h2><span class="muted">' + esc(range) + ' · 지난달 비교</span></div>' +
      '<button class="week-link month-link" type="button" data-act="month-report-open">' +
      '<span class="week-link__icon" aria-hidden="true">🗓️</span>' +
      '<span class="week-link__body"><span class="week-link__title">이번 달 리포트 보기</span>' +
      '<span class="week-link__sub">' + esc(sub) + '</span></span>' +
      icon('right') + '</button></section>';
  }

  function monthRangeLabel(r) {
    return r.monthLabel + ' 1일' + (r.uptoDay > 1 ? '~' + r.uptoDay + '일' : '');
  }

  function monthMoodBlock(r) {
    var m = r.moods;
    var head = '<div class="review-block__head"><h3>이번 달 기분</h3>' +
      '<span>' + (m.total ? m.total + '일 기록 · 평균 ' + m.average.toFixed(1) : '기록 없음') + '</span></div>';
    if (!m.total) {
      return '<div class="review-block">' + head + '<p class="goal-empty">이번 달 기분을 아직 기록하지 않았어요.</p></div>';
    }
    var rows = m.rows.map(function (x) {
      return '<div class="review-mood"><span class="review-mood__emoji">' + x.emoji + '</span>' +
        '<span class="review-mood__label">' + esc(x.short) + '</span>' +
        '<span class="review-mood__bar"><i style="width:' + Math.round(x.ratio * 100) + '%;background:' + x.color + '"></i></span>' +
        '<span class="review-mood__count">' + x.count + '</span></div>';
    }).join('');
    var top = m.top ? '<p class="month-mood-top">가장 많았던 기분은 <b>' + m.top.emoji + ' ' + esc(m.top.label) + '</b>이에요 · ' + m.top.count + '회</p>' : '';
    return '<div class="review-block">' + head + '<div class="review-moods">' + rows + '</div>' + top + '</div>';
  }

  function openMonthReport() {
    Sound.play('open');
    ui.monthReport = L.monthReport(state);
    openModal('month');
  }

  function modalMonthReport() {
    var r = ui.monthReport || L.monthReport(state);
    var line = L.monthReportLine(r);
    var ch = ND.characterById(state.profile.characterId);
    var cmp = r.compare;
    var range = monthRangeLabel(r);
    var strongMonth = r.hasData && r.avgRate >= 0.8;
    var body = '';

    body += '<div class="review-hero month-hero">' +
      '<div class="review-hero__year">MONTHLY REPORT · ' + r.year + '.' + ('0' + (r.month + 1)).slice(-2) + '</div>' +
      '<div class="review-hero__art">' + A.portraitSvg(ch.id, {
        expression: r.hasData ? (strongMonth ? 'celebrate' : 'happy') : 'happy',
        pose: r.hasData && strongMonth ? 'celebrate' : 'idle',
        equipped: state.inventory.equipped,
        flat: true,
        reduced: state.settings.animations === 'reduced'
      }) + '</div>' +
      '<div class="review-hero__line"><span class="review-hero__emoji" aria-hidden="true">' + line.emoji + '</span> ' + esc(line.text) + '</div>' +
      '<div class="review-hero__quote">' + esc(L.characterLine(state, r.hasData ? 'done' : 'idle')) + '</div>' +
      '</div>';

    if (!r.hasData) {
      body += '<div class="card card--pad empty month-empty" style="padding:18px;margin-top:12px">' +
        '<span class="empty__icon">🗓️</span>' +
        '<span class="empty__title">이번 달 첫 실천을 기다리고 있어요</span>' +
        '<span class="empty__desc">' + range + '까지 완료한 할 일·습관이나 기분 기록이 없어요.<br>작은 실천 하나면 이곳에 리포트가 차곡차곡 쌓여요.</span>' +
        '<div class="btn-row mt-12"><button class="btn btn--soft btn--sm" type="button" data-act="task-new">할 일 추가</button>' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="habit-new">습관 추가</button></div></div>';
      return modalShell({
        title: r.year + '년 ' + r.monthLabel + ' 리포트',
        sub: range + ' · 아직 기록이 없어요',
        body: body,
        foot: '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>'
      });
    }

    /* 지난달 같은 기간 비교 한 줄 */
    var trend = !cmp.hasPrev ? '🕰️'
      : (cmp.rateDiff > 0 || (cmp.rateDiff === 0 && cmp.doneDiff > 0) ? '📈'
        : (cmp.rateDiff < 0 || (cmp.rateDiff === 0 && cmp.doneDiff < 0) ? '📉' : '➖'));
    body += '<div class="month-cmp' + (cmp.hasPrev ? '' : ' is-none') + '" id="month-compare">' +
      '<span class="month-cmp__icon" aria-hidden="true">' + trend + '</span>' +
      '<span class="month-cmp__body"><span class="month-cmp__text">' + esc(cmp.text) + '</span>' +
      '<span class="month-cmp__sub">지난달 같은 기간 ' + esc(cmp.prevLabel) +
      (cmp.hasPrev ? ' · 달성률 ' + cmp.prevAvgPct + '% · 완료 ' + cmp.prevDone + '개' : '') + '</span></span></div>';

    body += '<div class="review-grid">' +
      '<div class="review-stat"><span class="review-stat__label">루틴 달성률</span>' +
      '<span class="review-stat__value">' + pct(r.avgRate) + '<small>%</small></span>' +
      '<span class="review-stat__sub">' + (r.scheduledDays ? '루틴 있던 ' + r.scheduledDays + '일 평균' : '루틴 기록 없음') + '</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">완료 수</span>' +
      '<span class="review-stat__value">' + r.done + '<small>개</small></span>' +
      '<span class="review-stat__sub">할 일 ' + r.tasksDone + ' · 습관 ' + r.habitsDone + '</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">완벽한 날</span>' +
      '<span class="review-stat__value">' + r.perfectDays + '<small>일</small></span>' +
      '<span class="review-stat__sub">달성률 87.5% 이상</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">최고 연속</span>' +
      '<span class="review-stat__value">' + r.bestStreak + '<small>일</small></span>' +
      '<span class="review-stat__sub">' + (r.bestStreak ? '완료한 날이 이어진 기록' : '아직 이어진 날이 없어요') + '</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">가장 활발한 요일</span>' +
      '<span class="review-stat__value">' + (r.bestWeekday ? esc(r.bestWeekday.label) + '요일' : '–') + '</span>' +
      '<span class="review-stat__sub">' + (r.bestWeekday ? '완료 ' + r.bestWeekday.done + '개' : '완료한 날이 없어요') + '</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">가장 잘 지킨 카테고리</span>' +
      '<span class="review-stat__value">' + (r.topCategory ? r.topCategory.icon + ' ' + esc(r.topCategory.label) : '–') + '</span>' +
      '<span class="review-stat__sub">' + (r.topCategory ? r.topCategory.done + '/' + r.topCategory.total + ' · ' + pct(r.topCategory.rate) + '%' : '완료한 할 일이 없어요') + '</span></div>' +
      '</div>';

    body += monthMoodBlock(r);

    body += '<div class="review-foot-note">' + r.from + ' ~ ' + r.to + ' 기록을 모았어요.<br>' +
      '루틴 달성률은 루틴(할 일+습관)이 있던 날들의 평균이고, 완벽한 날은 달력 히트맵 4단계(달성률 87.5% 이상) 기준이에요.</div>';

    return modalShell({
      title: r.year + '년 ' + r.monthLabel + ' 리포트',
      sub: range + ' · 이번 달 누적 기록',
      body: body,
      foot: '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        '<button class="btn btn--primary" type="button" data-act="month-share-open">' + icon('share', 'ic--sm') + '공유 카드</button>'
    });
  }

  /* 이번 달 리포트 공유 카드 미리보기 시트 (PNG 저장) */
  function openMonthShare() {
    if (!ND.ShareCard || !ND.ShareCard.monthPng) {
      toast('공유 카드를 불러오지 못했어요.', { tone: 'danger', icon: '⚠️' });
      return;
    }
    Sound.play('open');
    ui.monthShare = { status: 'loading', dataUrl: '', bytes: 0, blob: null };
    ui.monthToken = (ui.monthToken || 0) + 1;
    var token = ui.monthToken;
    var back = ui.modal && ui.modal.type === 'month' ? ui.modal : null;
    openModal('monthshare', {});
    ui.returnTo = back;
    ND.ShareCard.monthPng(state).then(function (info) {
      if (token !== ui.monthToken || !ui.modal || ui.modal.type !== 'monthshare') return;
      ui.monthShare = { status: 'ready', dataUrl: info.dataUrl, bytes: info.bytes, blob: info.blob, w: info.width, h: info.height };
      renderModal();
    }).catch(function (err) {
      if (token !== ui.monthToken || !ui.modal || ui.modal.type !== 'monthshare') return;
      ui.monthShare = { status: 'error', error: (err && err.message) || '카드를 만들지 못했어요.', dataUrl: '', bytes: 0 };
      renderModal();
    });
  }

  function modalMonthShare() {
    var sh = ui.monthShare || { status: 'loading' };
    var r = ui.monthReport || L.monthReport(state);
    var lv = ND.levelInfo(state.progress.xp);
    var name = state.profile.characterName || ND.characterById(state.profile.characterId).defaultName;
    var body = '';

    if (sh.status === 'ready' && sh.dataUrl) {
      body += '<div class="share-preview"><img src="' + sh.dataUrl + '" alt="' + esc(r.monthLabel) + ' 리포트 공유 카드 미리보기" width="1080" height="1440"></div>';
      body += '<div class="share-chips">' + [
        '📊 루틴 달성률 ' + pct(r.avgRate) + '%',
        icon('check', 'ic--sm') + ' 완료 ' + r.done + '개',
        '✨ 완벽한 날 ' + r.perfectDays + '일',
        r.moods.top ? r.moods.top.emoji + ' ' + esc(r.moods.top.label) : '🙂 기분 기록 없음',
        '🐾 ' + esc(name) + ' Lv.' + lv.level
      ].map(function (x) { return '<span class="share-chip">' + x + '</span>'; }).join('') + '</div>';
      body += '<p class="field__hint mt-8">1080×1440 PNG · ' + Math.round((sh.bytes || 0) / 1024) + 'KB · ' + esc(monthRangeLabel(r)) + ' 기록으로 만든 카드예요. 저장한 뒤 사진처럼 올리거나 보낼 수 있어요.</p>' +
        '<p class="field__hint">폰에서는 저장 버튼이 안 보이면 이미지를 길게 눌러 이미지 저장을 골라 주세요.</p>';
    } else if (sh.status === 'error') {
      body += '<div class="empty"><span class="empty__icon">🖼️</span><span class="empty__title">카드를 만들지 못했어요</span>' +
        '<span class="empty__desc">' + esc(sh.error) + '</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="month-share-open">다시 만들기</button></div>';
    } else {
      body += '<div class="share-loading" role="status"><span class="share-loading__ring" aria-hidden="true"></span>' +
        '<span class="strong">이번 달 리포트 카드를 만드는 중…</span><span class="muted text-sm">잠시만 기다려 주세요.</span></div>';
    }

    var foot = sh.status === 'ready'
      ? '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        '<button class="btn btn--primary" type="button" data-act="month-share-save">PNG 저장</button>'
      : '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>';

    return modalShell({
      title: r.monthLabel + ' 리포트 공유 카드',
      sub: monthRangeLabel(r) + ' 기록을 한 장으로 모았어요',
      body: body,
      foot: foot
    });
  }

  /* 1.19.0: 이번 주 리포트 공유 카드 미리보기 시트 (PNG 저장 · 지원 기기면 공유) */
  function openWeekShare() {
    if (!ND.ShareCard || !ND.ShareCard.weekPng) {
      toast('공유 카드를 불러오지 못했어요.', { tone: 'danger', icon: '⚠️' });
      return;
    }
    Sound.play('open');
    ui.weekShare = { status: 'loading', dataUrl: '', bytes: 0, blob: null };
    ui.weekToken = (ui.weekToken || 0) + 1;
    var token = ui.weekToken;
    openModal('weekshare', {});
    ND.ShareCard.weekPng(state).then(function (info) {
      if (token !== ui.weekToken || !ui.modal || ui.modal.type !== 'weekshare') return;
      ui.weekShare = { status: 'ready', dataUrl: info.dataUrl, bytes: info.bytes, blob: info.blob, w: info.width, h: info.height };
      renderModal();
    }).catch(function (err) {
      if (token !== ui.weekToken || !ui.modal || ui.modal.type !== 'weekshare') return;
      ui.weekShare = { status: 'error', error: (err && err.message) || '카드를 만들지 못했어요.', dataUrl: '', bytes: 0 };
      renderModal();
    });
  }

  function modalWeekShare() {
    var sh = ui.weekShare || { status: 'loading' };
    var r = L.weekReport(state);
    var cmp = r.compare;
    var lv = ND.levelInfo(state.progress.xp);
    var name = state.profile.characterName || ND.characterById(state.profile.characterId).defaultName;
    var range = weekRangeLabel(r);
    var body = '';

    if (sh.status === 'ready' && sh.dataUrl) {
      body += '<div class="share-preview"><img src="' + sh.dataUrl + '" alt="이번 주 리포트 공유 카드 미리보기" width="1080" height="1440"></div>';
      body += '<div class="share-chips">' + [
        '📊 평균 달성률 ' + pct(r.avgRate) + '%',
        icon('check', 'ic--sm') + ' 완료 ' + r.totalDone + '개',
        '🔥 최고 연속 ' + r.bestStreak + '일',
        cmp.hasPrev ? '📈 ' + esc(cmp.short) : '🕰️ 지난주 기록 없음',
        '🐾 ' + esc(name) + ' Lv.' + lv.level
      ].map(function (x) { return '<span class="share-chip">' + x + '</span>'; }).join('') + '</div>';
      body += '<p class="field__hint mt-8">1080×1440 PNG · ' + Math.round((sh.bytes || 0) / 1024) + 'KB · ' + esc(range) + ' 기록으로 만든 카드예요. 저장한 뒤 사진처럼 올리거나 보낼 수 있어요.</p>' +
        '<p class="field__hint">폰에서는 저장 버튼이 안 보이면 이미지를 길게 눌러 이미지 저장을 골라 주세요.</p>';
    } else if (sh.status === 'error') {
      body += '<div class="empty"><span class="empty__icon">🖼️</span><span class="empty__title">카드를 만들지 못했어요</span>' +
        '<span class="empty__desc">' + esc(sh.error) + '</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="week-share-open">다시 만들기</button></div>';
    } else {
      body += '<div class="share-loading" role="status"><span class="share-loading__ring" aria-hidden="true"></span>' +
        '<span class="strong">이번 주 리포트 카드를 만드는 중…</span><span class="muted text-sm">잠시만 기다려 주세요.</span></div>';
    }

    var foot = sh.status === 'ready'
      ? '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        (ND.ShareCard && ND.ShareCard.canSystemShare() ? '<button class="btn btn--soft" type="button" data-act="week-share-system">공유</button>' : '') +
        '<button class="btn btn--primary" type="button" data-act="week-share-save">PNG 저장</button>'
      : '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>';

    return modalShell({
      title: '이번 주 리포트 공유 카드',
      sub: range + ' 기록을 한 장으로 모았어요',
      body: body,
      foot: foot
    });
  }

  /* 1.13.0: 내 방 자랑 카드 미리보기 시트 (1080×1440 PNG 저장 · 지원 기기면 공유) */
  function openRoomShare() {
    if (!ND.ShareCard || !ND.ShareCard.roomPng) {
      toast('방 자랑 카드를 불러오지 못했어요.', { tone: 'danger', icon: '⚠️' });
      return;
    }
    Sound.play('open');
    ui.roomShare = { status: 'loading', dataUrl: '', bytes: 0, blob: null };
    ui.roomToken = (ui.roomToken || 0) + 1;
    var token = ui.roomToken;
    openModal('roomshare', {});
    ND.ShareCard.roomPng(state).then(function (info) {
      if (token !== ui.roomToken || !ui.modal || ui.modal.type !== 'roomshare') return;
      ui.roomShare = { status: 'ready', dataUrl: info.dataUrl, bytes: info.bytes, blob: info.blob, w: info.width, h: info.height };
      renderModal();
    }).catch(function (err) {
      if (token !== ui.roomToken || !ui.modal || ui.modal.type !== 'roomshare') return;
      ui.roomShare = { status: 'error', error: (err && err.message) || '카드를 만들지 못했어요.', dataUrl: '', bytes: 0 };
      renderModal();
    });
  }

  function modalRoomShare() {
    var sh = ui.roomShare || { status: 'loading' };
    var s = ND.ShareCard ? ND.ShareCard.roomStats(state) : null;
    var body = '';

    if (sh.status === 'ready' && sh.dataUrl) {
      body += '<div class="share-preview"><img src="' + sh.dataUrl + '" alt="내 방 자랑 카드 미리보기" width="1080" height="1440"></div>';
      body += '<div class="share-chips">' + [
        '🏠 ' + esc(s.roomLabel) + (s.hasTheme ? ' 테마' : ''),
        '🛋 가구 ' + s.furnCount + '/6',
        s.wearCount ? '👗 코디 ' + s.wearCount + '종' : '👗 기본 모습',
        '🐾 ' + esc(s.characterName) + ' Lv.' + s.level
      ].map(function (x) { return '<span class="share-chip">' + x + '</span>'; }).join('') + '</div>';
      body += '<p class="field__hint mt-8">1080×1440 PNG · ' + Math.round((sh.bytes || 0) / 1024) + 'KB · 지금 꾸민 방으로 만든 카드예요. 저장한 뒤 사진처럼 올리거나 보낼 수 있어요.</p>' +
        '<p class="field__hint">폰에서는 저장 버튼이 안 보이면 이미지를 길게 눌러 이미지 저장을 골라 주세요.</p>';
    } else if (sh.status === 'error') {
      body += '<div class="empty"><span class="empty__icon">🖼️</span><span class="empty__title">카드를 만들지 못했어요</span>' +
        '<span class="empty__desc">' + esc(sh.error) + '</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="room-card-open">다시 만들기</button></div>';
    } else {
      body += '<div class="share-loading" role="status"><span class="share-loading__ring" aria-hidden="true"></span>' +
        '<span class="strong">내 방 자랑 카드를 만드는 중…</span><span class="muted text-sm">잠시만 기다려 주세요.</span></div>';
    }

    var foot = '';
    if (sh.status === 'ready') {
      foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        (ND.ShareCard && ND.ShareCard.canSystemShare() ? '<button class="btn btn--soft" type="button" data-act="room-share-system">공유</button>' : '') +
        '<button class="btn btn--primary" type="button" data-act="room-share-save">PNG 저장</button>';
    } else {
      foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>';
    }

    return modalShell({
      title: '내 방 자랑 카드',
      sub: '지금 꾸민 방을 한 장으로 모았어요',
      body: body,
      foot: foot
    });
  }

  function statCard(label, value, sub) {
    return '<div class="stat-card"><span class="stat-card__label">' + label + '</span>' +
      '<span class="stat-card__value">' + value + '</span>' +
      '<span class="stat-card__sub">' + sub + '</span></div>';
  }

  /* ── 화면 렌더 */
  function render(opts) {
    opts = opts || {};
    if (!state) return;
    var screen = $('#screen');
    if (!screen) return;
    var keep = opts.scroll === 'keep' ? window.scrollY : 0;

    var html = '';
    if (ui.tab === 'home') html = viewHome();
    else if (ui.tab === 'calendar') html = viewCalendar();
    else if (ui.tab === 'character') html = viewCharacter();
    else if (ui.tab === 'records') html = viewRecords();
    else html = viewStats();

    screen.innerHTML = html;
    screen.hidden = false;
    var nav = $('#nav');
    if (nav) {
      nav.hidden = false;
      $$('.nav-item', nav).forEach(function (b) {
        var on = b.getAttribute('data-tab') === ui.tab;
        b.classList.toggle('is-active', on);
        if (on) b.setAttribute('aria-current', 'page');
        else b.removeAttribute('aria-current');
      });
    }

    if (keep) window.scrollTo(0, keep);
    else window.scrollTo({ top: 0, behavior: 'auto' });

    if (ui.modal) renderModal();
  }

  function switchTab(tab) {
    ui.tab = tab;
    Sound.play('tap');
    render();
  }

  /* ── 모달 */
  function openModal(type, data) {
    ui.modal = { type: type, data: data || {} };
    ui.returnTo = null;
    ui.focusPending = true;
    renderModal();
    document.body.style.overflow = 'hidden';
  }

  function closeModal() {
    if (ui.returnTo) {
      ui.modal = ui.returnTo;
      ui.returnTo = null;
      ui.focusPending = false;
      renderModal();
      return;
    }
    /* 1.22.0: 목표 상세 → 습관 상세·목표 수정처럼 시트가 겹쳐 열린 경우 부모 시트로 돌아갑니다 */
    if (ui.modal && ui.modal.back) {
      ui.modal = ui.modal.back;
      ui.focusPending = false;
      renderModal();
      return;
    }
    ui.modal = null;
    var root = $('#modal-root');
    if (root) root.innerHTML = '';
    document.body.style.overflow = '';
  }

  function modalShell(opts) {
    return '<div class="modal-backdrop" data-act="modal-backdrop">' +
      '<div class="modal' + (opts.center ? ' modal--center' : '') + '" role="dialog" aria-modal="true" aria-labelledby="modal-title">' +
      (opts.center ? '' : '<div class="modal-grab"></div>') +
      '<div class="modal__head"><div>' +
      '<div class="modal__title" id="modal-title">' + opts.title + '</div>' +
      (opts.sub ? '<div class="modal__sub">' + opts.sub + '</div>' : '') +
      '</div><button class="icon-btn" type="button" data-act="modal-close" aria-label="닫기">' + icon('close') + '</button></div>' +
      '<div class="modal__body">' + opts.body + '</div>' +
      (opts.foot ? '<div class="modal__foot">' + opts.foot + '</div>' : '') +
      '</div></div>';
  }

  function renderModal() {
    var root = $('#modal-root');
    if (!root || !ui.modal) return;
    var m = ui.modal;
    var html = '';
    if (m.type === 'task') html = modalTask();
    else if (m.type === 'habit') html = modalHabit();
    else if (m.type === 'diary') html = modalDiary();
    else if (m.type === 'settings') html = modalSettings();
    else if (m.type === 'shop') html = modalShop();
    else if (m.type === 'achievements') html = modalAchievements();
    else if (m.type === 'charpick') html = modalCharPick();
    else if (m.type === 'confirm') html = modalConfirm();
    else if (m.type === 'import') html = modalImport();
    else if (m.type === 'snapundo') html = modalSnapUndo();
    else if (m.type === 'reset') html = modalReset();
    else if (m.type === 'info') html = modalInfo();
    else if (m.type === 'privacy') html = modalPrivacy();
    else if (m.type === 'profile') html = modalProfile();
    else if (m.type === 'habits') html = modalHabits();
    else if (m.type === 'habitdetail') html = modalHabitDetail();
    else if (m.type === 'review') html = modalReview();
    else if (m.type === 'goals') html = modalGoals();
    else if (m.type === 'goaldetail') html = modalGoalDetail();
    else if (m.type === 'goal') html = modalGoal();
    else if (m.type === 'share') html = modalShare();
    else if (m.type === 'focus') html = modalFocus();
    else if (m.type === 'month') html = modalMonthReport();
    else if (m.type === 'monthshare') html = modalMonthShare();
    else if (m.type === 'weekshare') html = modalWeekShare();
    else if (m.type === 'habitshare') html = modalHabitShare();
    else if (m.type === 'roomshare') html = modalRoomShare();
    else if (m.type === 'packedit') html = modalPackEdit();
    else if (m.type === 'steps') html = modalSteps();

    root.innerHTML = html;
    var focusEl = ui.focusPending ? root.querySelector('[data-autofocus]') : null;
    ui.focusPending = false;
    if (focusEl) setTimeout(function () { try { focusEl.focus(); } catch (e) { } }, 60);
  }

  /* ── 할 일 편집 */
  function blankTaskForm(dateKey) {
    return {
      id: null,
      isOccurrence: false,
      seriesId: null,
      title: '',
      date: dateKey || L.todayKey(),
      time: '',
      priority: 'normal',
      category: 'etc',
      memo: '',
      notify: false,
      scope: 'one',
      repeatFreq: 'none',
      repeatInterval: 1,
      repeatDays: [],
      steps: [],
      stepDraft: ''
    };
  }

  function openTaskEditor(taskId, dateKey) {
    var form = blankTaskForm(dateKey);
    if (taskId) {
      var view = findTaskView(taskId);
      if (view) {
        form.id = view.id;
        form.isOccurrence = !!view.isOccurrence;
        form.seriesId = view.seriesId || null;
        form.title = view.title;
        form.date = view.date;
        form.time = view.time || '';
        form.priority = view.priority;
        form.category = view.category;
        form.memo = view.memo || '';
        form.notify = !!view.notify;
        form.steps = (view.steps || []).map(function (s) { return { id: s.id, text: s.text, done: !!s.done }; });
        if (view.repeat) {
          form.repeatFreq = view.repeat.freq;
          form.repeatInterval = view.repeat.interval || 1;
          form.repeatDays = (view.repeat.days || []).slice();
        }
      }
    }
    ui.form = form;
    ui.draft = { id: form.id, isOccurrence: form.isOccurrence, seriesId: form.seriesId };
    openModal('task');
  }

  function findTaskView(id) {
    if (!id) return null;
    var list;
    if (String(id).indexOf('|') > 0) {
      var parts = String(id).split('|');
      list = L.tasksForDate(state, parts[1]);
      for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
      return null;
    }
    for (var j = 0; j < state.tasks.length; j++) {
      var t = state.tasks[j];
      if (t.id === id) {
        return {
          id: t.id, isOccurrence: false, title: t.title, date: t.date, time: t.time,
          priority: t.priority, category: t.category, memo: t.memo, done: t.done,
          notify: t.notify, repeat: t.repeat,
          steps: L.taskSteps(state, { id: t.id, isOccurrence: false })
        };
      }
    }
    return null;
  }

  function readTaskForm() {
    var f = ui.form;
    if (!f) return;
    if (!Array.isArray(f.steps)) f.steps = [];
    $$('#modal-root [data-field]').forEach(function (inp) {
      var k = inp.getAttribute('data-field');
      if (k.indexOf('repeat.') === 0) {
        var rk = k.slice(7);
        if (rk === 'interval') f.repeatInterval = clamp(Number(inp.value) || 1, 1, 30);
        return;
      }
      if (k === 'stepText') {
        var si = Number(inp.getAttribute('data-index'));
        if (f.steps[si]) f.steps[si].text = String(inp.value || '').slice(0, ND.TASK_STEP_TEXT_MAX);
        return;
      }
      if (k === 'stepDraft') { f.stepDraft = String(inp.value || '').slice(0, ND.TASK_STEP_TEXT_MAX); return; }
      f[k] = inp.value;
    });
  }

  /* ── 1.15.0 할 일 하위 체크리스트 — 추가·수정 모달의 「단계 나누기(선택)」 · 1.16.0: 단계 순서 ↑/↓ ── */
  function taskStepsFieldHtml(f) {
    var steps = f.steps || [];
    var max = ND.TASK_STEPS_MAX;
    var full = steps.length >= max;
    var canMove = steps.length >= 2;
    var html = '<div class="field task-steps">' +
      '<div class="task-steps__head"><span class="field__label">단계 나누기<span class="task-steps__opt">(선택)</span></span>' +
      '<span class="task-steps__count' + (full ? ' is-full' : '') + '">' + steps.length + '/' + max + '</span></div>';
    if (steps.length) {
      html += '<div class="task-steps__list">' + steps.map(function (s, i) {
        var upOff = i === 0, downOff = i === steps.length - 1;
        return '<div class="task-step-row" data-step-row="' + i + '">' +
          '<span class="task-step-row__num' + (s.done ? ' is-done' : '') + '" aria-hidden="true">' + (s.done ? icon('check', 'ic--sm') : (i + 1)) + '</span>' +
          '<input class="input task-step-row__text' + (s.done ? ' is-done' : '') + '" type="text" data-field="stepText" data-index="' + i + '" value="' + esc(s.text) + '" placeholder="예: 준비물 챙기기" maxlength="' + ND.TASK_STEP_TEXT_MAX + '" aria-label="단계 ' + (i + 1) + (s.done ? ' (완료)' : '') + '" enterkeyhint="done">' +
          '<button class="icon-btn task-step-row__del" type="button" data-act="task-step-remove" data-index="' + i + '" aria-label="단계 ' + (i + 1) + ' 빼기">' + icon('trash') + '</button>' +
          (canMove
            ? '<div class="task-step-row__order">' +
              '<button class="task-step-move" type="button" data-act="task-step-up" data-index="' + i + '" aria-label="단계 ' + (i + 1) + ' 위로 옮기기"' + (upOff ? ' disabled' : '') + '>' + icon('down', 'ic--sm is-up') + '위로</button>' +
              '<button class="task-step-move" type="button" data-act="task-step-down" data-index="' + i + '" aria-label="단계 ' + (i + 1) + ' 아래로 옮기기"' + (downOff ? ' disabled' : '') + '>' + icon('down', 'ic--sm') + '아래로</button>' +
              '</div>'
            : '') +
          '</div>';
      }).join('') + '</div>';
    } else {
      html += '<div class="task-steps__empty">아직 단계가 없어요. 필요할 때만 나눠도 괜찮아요.</div>';
    }
    html += '<div class="task-step-add">' +
      '<input class="input task-step-add__input" type="text" data-field="stepDraft" value="' + esc(f.stepDraft || '') + '" placeholder="예: 물컵 꺼내기" maxlength="' + ND.TASK_STEP_TEXT_MAX + '" aria-label="새 단계" autocomplete="off" enterkeyhint="done">' +
      '<button class="btn btn--soft btn--sm task-step-add__btn' + (full ? ' is-off' : '') + '" type="button" data-act="task-step-add" aria-label="단계 추가">' + icon('plus', 'ic--sm') + '추가</button>' +
      '</div>' +
      '<span class="field__hint">목록의 진행 칩을 누르면 단계마다 체크해요. 단계 체크에는 XP·별이 없고, 할 일을 완료할 때 보상을 받아요.</span>' +
      '</div>';
    return html;
  }

  /* 1.16.0 모달을 다시 그리며 본문 스크롤을 지키고, 원하는 요소에 포커스를 다시 둡니다 */
  function renderModalKeepScroll(focusSel) {
    var bodyEl = document.querySelector('#modal-root .modal__body');
    var sc = bodyEl ? bodyEl.scrollTop : 0;
    renderModal();
    var nb = document.querySelector('#modal-root .modal__body');
    if (nb && sc) nb.scrollTop = sc;
    if (focusSel) {
      var fe = document.querySelector('#modal-root ' + focusSel);
      if (fe) { try { fe.focus(); } catch (e) { } }
    }
  }

  /* 1.16.0 단계 순서 바꾸기 — 입력 중인 글자를 먼저 읽고, 순서를 바꿔 다시 그린 뒤 같은 버튼에 포커스를 둡니다 */
  function reorderTaskStep(el, dir) {
    readTaskForm();
    var f = ui.form;
    if (!f || !Array.isArray(f.steps)) return;
    var idx = Number(el.getAttribute('data-index'));
    if (!(idx >= 0 && idx < f.steps.length)) return;
    var res = L.moveTaskStep(f.steps, f.steps[idx].id, dir);
    if (!res.ok) return;
    f.steps = res.steps;
    Sound.play('tap');
    renderModalKeepScroll('[data-act="task-step-' + dir + '"][data-index="' + res.to + '"]');
  }

  /* ── 1.14.0 내 루틴 팩 (할 일 추가 모달 안 · 만들기/편집 시트) ── */
  function myPackSectionHtml() {
    var list = state.routinePacks || [];
    var dateKey = (ui.form && ui.form.date) || L.todayKey();
    var full = list.length >= ND.ROUTINE_PACK_LIMIT;
    var html = '<div class="field pack-mine-field">' +
      '<div class="pack-mine__head"><span class="field__label">내 루틴 팩</span>' +
      '<span class="pack-mine__count">' + list.length + '/' + ND.ROUTINE_PACK_LIMIT + '</span></div>';
    if (list.length) {
      html += '<div class="pack-row">' + list.map(function (p) {
        var st = L.routinePackStatus(state, p.id, dateKey);
        var have = st.filter(function (x) { return x.exists; }).length;
        var all = have === st.length;
        var preview = (p.items || []).map(function (it) { return it.title; }).join(' · ');
        var packSteps = 0;
        (p.items || []).forEach(function (it) { packSteps += (it.steps || []).length; });
        return '<div class="my-pack' + (all ? ' is-done' : '') + '" data-pack-id="' + esc(p.id) + '">' +
          '<button class="my-pack__hit" type="button" data-act="my-pack-add" data-pack="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 루틴 팩 추가">' +
          '<span class="pack-btn__icon my-pack__icon" aria-hidden="true">🧺</span>' +
          '<span class="pack-btn__body"><span class="pack-btn__name">' + esc(p.name) + '</span>' +
          '<span class="pack-btn__meta">' + (all ? '모두 추가됨' : st.length + '종' + (packSteps ? ' · 단계 ' + packSteps + '개' : '') + ' · ' + esc(preview)) + '</span></span></button>' +
          '<button class="icon-btn my-pack__tool" type="button" data-act="my-pack-edit" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 루틴 팩 편집">' + icon('pencil') + '</button>' +
          '<button class="icon-btn my-pack__tool my-pack__tool--del" type="button" data-act="my-pack-delete" data-id="' + esc(p.id) + '" aria-label="' + esc(p.name) + ' 루틴 팩 삭제">' + icon('trash') + '</button>' +
          '</div>';
      }).join('') + '</div>';
    } else {
      html += '<div class="pack-empty">' + icon('star', 'ic--sm') + '<span>아직 만든 루틴 팩이 없어요. 자주 하는 일을 묶어 두고 한 번에 추가해 보세요.</span></div>';
    }
    html += '<button class="btn btn--soft btn--sm pack-new-btn' + (full ? ' is-full' : '') + '" type="button" data-act="my-pack-new">' + icon('plus', 'ic--sm') + '새 루틴 팩</button>' +
      '<span class="field__hint">' + (full
        ? '5개를 모두 채웠어요 · 하나를 지우면 더 만들 수 있어요.'
        : '한 번 탭하면 선택한 날짜에 항목이 한꺼번에 추가되고, 이미 있는 항목은 건너뛰어요. 팩마다 항목 ' + ND.ROUTINE_PACK_ITEMS_MIN + '~' + ND.ROUTINE_PACK_ITEMS_MAX + '개 · 최대 ' + ND.ROUTINE_PACK_LIMIT + '개') + '</span>' +
      '</div>';
    return html;
  }

  function openPackEditor(packId) {
    var pack = packId ? L.routinePackById(state, packId) : null;
    if (packId && !pack) { toast('내 루틴 팩을 찾지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
    if (pack) {
      ui.packForm = {
        id: pack.id, name: pack.name, mode: 'manual',
        items: pack.items.map(function (it) { return { title: it.title, category: it.category, priority: it.priority, steps: L.copySteps(it.steps) }; })
      };
    } else {
      ui.packForm = {
        id: null, name: '', mode: 'manual',
        items: [
          { title: '', category: 'etc', priority: 'normal', steps: [] },
          { title: '', category: 'etc', priority: 'normal', steps: [] }
        ]
      };
    }
    ui.returnTo = (ui.modal && ui.modal.type === 'task') ? ui.modal : null;
    ui.modal = { type: 'packedit', data: {} };
    ui.focusPending = true;
    renderModal();
    document.body.style.overflow = 'hidden';
  }

  /* 편집 중인 항목 입력값을 ui.packForm으로 읽음(직접 적기 모드일 때만 항목 입력이 DOM에 있음) */
  function readPackForm() {
    var f = ui.packForm;
    if (!f) return;
    var nameEl = $('#modal-root [data-field="packName"]');
    if (nameEl) f.name = nameEl.value.slice(0, ND.ROUTINE_PACK_NAME_MAX);
    var rows = $$('#modal-root [data-pack-item]');
    if (!rows.length) return;
    var next = f.items.map(function (it) { return { title: it.title, category: it.category, priority: it.priority, steps: L.copySteps(it.steps) }; });
    rows.forEach(function (row) {
      var i = Number(row.getAttribute('data-pack-item'));
      if (!next[i]) return;
      var t = row.querySelector('[data-field="packItemTitle"]');
      var c = row.querySelector('[data-field="packItemCategory"]');
      var p = row.querySelector('[data-field="packItemPriority"]');
      if (t) next[i].title = t.value.slice(0, ND.ROUTINE_PACK_TITLE_MAX);
      if (c) next[i].category = c.value;
      if (p) next[i].priority = p.value;
    });
    f.items = next;
  }

  function modalPackEdit() {
    var f = ui.packForm;
    var today = L.todayKey();
    var todayTasks = f.mode === 'today' ? L.tasksForDate(state, today) : [];
    var picked = {};
    f.items.forEach(function (it) { var k = L.normalizeTitle(it.title); if (k) picked[k] = true; });

    var body = '<div class="form-stack">';
    body += '<div class="field"><label class="field__label" for="pack-name">팩 이름</label>' +
      '<input class="input" id="pack-name" type="text" data-field="packName" data-autofocus value="' + esc(f.name) + '" placeholder="예: 아침 준비" maxlength="' + ND.ROUTINE_PACK_NAME_MAX + '" autocomplete="off" enterkeyhint="done"></div>';

    body += '<div class="field pack-edit">' +
      '<div class="pack-edit__head"><span class="field__label">항목</span>' +
      '<span class="pack-edit__count">' + f.items.length + '/' + ND.ROUTINE_PACK_ITEMS_MAX + ' · 최소 ' + ND.ROUTINE_PACK_ITEMS_MIN + '개</span></div>' +
      '<div class="seg pack-edit__mode">' +
      '<button class="seg__btn' + (f.mode !== 'today' ? ' is-active' : '') + '" type="button" data-act="my-pack-mode" data-mode="manual" aria-pressed="' + (f.mode !== 'today') + '">' + icon('pencil', 'ic--sm') + '직접 적기</button>' +
      '<button class="seg__btn' + (f.mode === 'today' ? ' is-active' : '') + '" type="button" data-act="my-pack-mode" data-mode="today" aria-pressed="' + (f.mode === 'today') + '">' + icon('note', 'ic--sm') + '오늘 할 일에서 담기</button>' +
      '</div>';

    if (f.mode === 'today') {
      if (!todayTasks.length) {
        body += '<div class="pack-empty">' + icon('sun', 'ic--sm') + '<span>오늘 할 일이 없어요. 「직접 적기」에서 새로 담아 주세요.</span></div>';
      } else {
        body += '<div class="pack-picks" role="group" aria-label="오늘 할 일에서 고르기">' + todayTasks.map(function (t) {
          var on = !!picked[L.normalizeTitle(t.title)];
          var c = ND.categoryById(t.category);
          return '<button class="pack-pick' + (on ? ' is-active' : '') + '" type="button" role="checkbox" aria-checked="' + on + '" data-act="my-pack-today-toggle" data-id="' + esc(t.id) + '">' +
            '<span class="pack-pick__box" aria-hidden="true">' + (on ? icon('check', 'ic--sm') : '') + '</span>' +
            '<span class="pack-pick__body"><span class="pack-pick__title">' + c.icon + ' ' + esc(t.title) + '</span>' +
            '<span class="pack-pick__meta">' + esc(c.label) + ' · ' + esc(ND.priorityById(t.priority).label) + (t.done ? ' · 완료함' : '') + (L.stepStats(t.steps).total ? ' · 단계 ' + L.stepStats(t.steps).total + '개' : '') + '</span></span></button>';
        }).join('') + '</div>' +
          '<span class="field__hint">고른 항목은 「직접 적기」 목록에 담겨요. 다시 누르면 빠져요.</span>';
      }
    } else {
      if (!f.items.length) {
        body += '<div class="pack-empty">' + icon('plus', 'ic--sm') + '<span>아직 항목이 없어요. 아래 「항목 추가」로 담아 주세요.</span></div>';
      } else {
        body += '<div class="pack-items">' + f.items.map(function (it, i) {
        return '<div class="pack-item" data-pack-item="' + i + '">' +
          '<div class="pack-item__top">' +
          '<span class="pack-item__num" aria-hidden="true">' + (i + 1) + '</span>' +
          '<input class="input pack-item__title" type="text" data-field="packItemTitle" data-index="' + i + '" value="' + esc(it.title) + '" placeholder="예: 물 한 잔 마시기" maxlength="' + ND.ROUTINE_PACK_TITLE_MAX + '" aria-label="항목 ' + (i + 1) + ' 제목" enterkeyhint="done">' +
          '<button class="icon-btn pack-item__del" type="button" data-act="my-pack-item-remove" data-index="' + i + '" aria-label="항목 ' + (i + 1) + ' 빼기">' + icon('trash') + '</button>' +
          '</div>' +
          '<div class="pack-item__opts">' +
          '<select class="input pack-item__sel" data-field="packItemCategory" data-index="' + i + '" aria-label="항목 ' + (i + 1) + ' 카테고리">' + ND.CATEGORIES.map(function (c) {
            return '<option value="' + c.id + '"' + (it.category === c.id ? ' selected' : '') + '>' + c.icon + ' ' + esc(c.label) + '</option>';
          }).join('') + '</select>' +
          '<select class="input pack-item__sel" data-field="packItemPriority" data-index="' + i + '" aria-label="항목 ' + (i + 1) + ' 중요도">' + ND.PRIORITIES.map(function (p) {
            return '<option value="' + p.id + '"' + (it.priority === p.id ? ' selected' : '') + '>' + esc(p.label) + ' · +' + p.xp + 'XP</option>';
          }).join('') + '</select>' +
          '</div>' +
          (function () {
            var stp = it.steps || [];
            return '<div class="pack-item__steps' + (stp.length ? '' : ' is-none') + '">' + (stp.length ? icon('check', 'ic--sm') : icon('close', 'ic--sm')) +
              '<span class="pack-item__steps-txt">' + (stp.length ? '단계 ' + stp.length + '개 · ' + esc(stp.map(function (s) { return s.text; }).join(' · ')) : '단계 없음') + '</span></div>';
          })() +
          '</div>';
        }).join('') + '</div>';
      }
      body += '<button class="btn btn--soft btn--sm pack-add-item' + (f.items.length >= ND.ROUTINE_PACK_ITEMS_MAX ? ' is-off' : '') + '" type="button" data-act="my-pack-item-add">' + icon('plus', 'ic--sm') + '항목 추가</button>';
    }
    body += '</div></div>';

    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="my-pack-save">' + (f.id ? '수정 저장' : '팩 저장') + '</button>';
    return modalShell({
      title: f.id ? '루틴 팩 편집' : '새 루틴 팩',
      sub: '자주 하는 일을 묶어 두고 한 번에 추가해요',
      body: body,
      foot: foot
    });
  }

  function modalTask() {
    var f = ui.form;
    var isOcc = !!(ui.draft && ui.draft.isOccurrence);
    var body = '<div class="form-stack">';

    if (isOcc) {
      body += '<div class="field"><span class="field__label">수정 범위</span><div class="opt-row">' +
        '<button class="opt' + (f.scope !== 'series' ? ' is-active' : '') + '" type="button" data-act="task-scope" data-scope="one">이 일정만</button>' +
        '<button class="opt' + (f.scope === 'series' ? ' is-active' : '') + '" type="button" data-act="task-scope" data-scope="series">전체 반복</button>' +
        '</div>' + (f.scope === 'series' ? '<span class="field__hint">반복 전체의 내용이 바뀌어요.</span>' : '') + '</div>';
    }

    body += '<div class="field"><label class="field__label" for="t-title">할 일</label>' +
      '<input class="input" id="t-title" type="text" data-field="title" data-autofocus value="' + esc(f.title) + '" placeholder="예: 물 1L 마시기" maxlength="120" enterkeyhint="done"></div>';

    body += taskStepsFieldHtml(f);

    if (!f.id) {
      body += '<div class="field pack-field"><span class="field__label">추천 루틴 팩</span>' +
        '<div class="pack-row">' + ND.ROUTINE_PACKS.map(function (p) {
          var items = L.packItems(state, p.id, f.date);
          var have = items.filter(function (x) { return x.exists; }).length;
          var full = have === items.length;
          return '<button class="pack-btn' + (full ? ' is-done' : '') + '" type="button" data-act="pack-add" data-pack="' + p.id + '" aria-label="' + esc(p.name) + ' 팩 추가">' +
            '<span class="pack-btn__icon">' + p.icon + '</span>' +
            '<span class="pack-btn__body"><span class="pack-btn__name">' + esc(p.name) + '</span>' +
            '<span class="pack-btn__meta">' + (full ? '모두 추가됨' : items.length + '종 · ' + esc(p.desc)) + '</span></span></button>';
        }).join('') + '</div>' +
        '<span class="field__hint">한 번 탭하면 선택한 날짜에 바로 추가되고, 이미 있는 항목은 건너뛰어요.</span></div>';
      body += myPackSectionHtml();
    }

    body += '<div class="field__row">' +
      '<div class="field"><label class="field__label" for="t-date">날짜</label><input class="input" id="t-date" type="date" data-field="date" value="' + esc(f.date) + '"></div>' +
      '<div class="field"><label class="field__label" for="t-time">시간</label><input class="input" id="t-time" type="time" data-field="time" value="' + esc(f.time) + '"></div>' +
      '</div>';

    body += '<div class="field"><span class="field__label">중요도</span><div class="opt-row">' + ND.PRIORITIES.map(function (p) {
      return '<button class="opt' + (f.priority === p.id ? ' is-active' : '') + '" type="button" data-act="task-priority" data-value="' + p.id + '">' + esc(p.label) + ' · +' + p.xp + 'XP</button>';
    }).join('') + '</div></div>';

    body += '<div class="field"><span class="field__label">카테고리</span><div class="opt-row">' + ND.CATEGORIES.map(function (c) {
      return '<button class="opt' + (f.category === c.id ? ' is-active' : '') + '" type="button" data-act="task-category" data-value="' + c.id + '">' + c.icon + ' ' + esc(c.label) + '</button>';
    }).join('') + '</div></div>';

    body += '<div class="field"><span class="field__label">반복</span><div class="opt-row">' +
      '<button class="opt' + (f.repeatFreq === 'none' ? ' is-active' : '') + '" type="button" data-act="task-repeat" data-value="none">반복 없음</button>' +
      ND.REPEAT_TYPES.map(function (r) {
        return '<button class="opt' + (f.repeatFreq === r.id ? ' is-active' : '') + '" type="button" data-act="task-repeat" data-value="' + r.id + '">' + r.label + '</button>';
      }).join('') + '</div>';

    if (f.repeatFreq === 'weekdays' || f.repeatFreq === 'weekly') {
      body += '<div class="opt-row mt-8">' + [1, 2, 3, 4, 5, 6, 0].map(function (d) {
        return '<button class="opt opt--day' + (f.repeatDays.indexOf(d) >= 0 ? ' is-active' : '') + '" type="button" data-act="task-day" data-day="' + d + '">' + ND.WEEKDAYS[d] + '</button>';
      }).join('') + '</div>';
      if (f.repeatFreq === 'weekly' && !f.repeatDays.length) {
        body += '<span class="field__hint">요일을 고르지 않으면 시작일의 요일과 같아요.</span>';
      }
    }
    if (f.repeatFreq === 'custom') {
      body += '<div class="row mt-8"><span class="field__hint">' +
        '<input class="input" type="number" min="1" max="30" data-field="repeat.interval" value="' + f.repeatInterval + '" style="width:74px;display:inline-block;min-height:40px;margin-right:6px">일마다 반복</span></div>';
    }
    body += '</div>';

    body += '<div class="field"><label class="field__label" for="t-memo">메모</label>' +
      '<textarea class="textarea" id="t-memo" data-field="memo" placeholder="잊지 말아야 할 내용을 적어 두세요" maxlength="1000">' + esc(f.memo) + '</textarea></div>';

    body += '<div class="setting-row" style="border:none;padding:2px"><div><div class="setting-row__label">시간에 알림 받기</div>' +
      '<div class="setting-row__desc">앱이 열려 있을 때 지정 시간에 알려드려요.</div></div>' +
      '<button class="switch' + (f.notify ? ' is-on' : '') + '" type="button" data-act="task-notify" role="switch" aria-checked="' + (!!f.notify) + '" aria-label="알림 사용"></button></div>';

    body += '</div>';

    body += '<div class="form-sep" style="margin-top:4px"></div>' +
      '<div class="btn-row">' +
      (f.id ? '<button class="btn btn--danger-ghost btn--sm" type="button" data-act="task-delete">이 일정 삭제</button>' : '') +
      (f.seriesId ? '<button class="btn btn--danger-ghost btn--sm" type="button" data-act="task-series-delete">반복 전체 삭제</button>' : '') +
      '</div>';

    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="task-save">저장</button>';

    return modalShell({
      title: f.id ? '할 일 수정' : '새 할 일',
      sub: f.repeatFreq !== 'none' ? '반복 일정은 회차마다 따로 완료할 수 있어요' : '작은 실천 하나를 적어 보세요',
      body: body,
      foot: foot
    });
  }

  /* ── 1.15.0 단계 체크 시트 — 누를 때마다 바로 저장 · XP·별 포인트 지급 없음 ── */
  function modalSteps() {
    var id = ui.modal && ui.modal.data ? ui.modal.data.id : null;
    var view = id ? findTaskView(id) : null;
    if (!view) {
      return modalShell({
        title: '단계 체크',
        body: '<div class="empty" style="padding:18px"><span class="empty__title">할 일을 찾지 못했어요</span><span class="empty__desc">목록에서 다시 열어 주세요.</span></div>',
        foot: '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>'
      });
    }
    var steps = view.steps || [];
    var st = L.stepStats(steps);
    var p = st.total ? Math.round(st.done / st.total * 100) : 0;
    var stateText = st.all ? (view.done ? '완료한 할 일 · 단계 모두 체크' : '단계 모두 체크')
      : (view.done ? '완료한 할 일' : '체크할 때마다 바로 저장돼요');
    var note = view.done
      ? '할 일을 완료했어요. 단계는 언제든 다시 바꿀 수 있어요.'
      : (st.all ? '단계를 모두 체크했어요! 목록에서 할 일 완료를 누르면 XP와 별 포인트를 받아요.'
        : '단계 체크는 진행 기록만 남겨요. XP와 별 포인트는 할 일을 완료할 때 드려요.');
    var cat = ND.categoryById(view.category);
    var max = ND.TASK_STEPS_MAX;
    var full = steps.length >= max;
    var body = '<div class="steps-sheet">' +
      '<div class="steps-sheet__task"><span class="steps-sheet__cat">' + cat.icon + ' ' + esc(cat.label) + '</span>' +
      (view.time ? '<span class="steps-sheet__time">' + icon('clock', 'ic--sm') + L.formatTime(view.time) + '</span>' : '') +
      (view.done ? '<span class="steps-sheet__done">' + icon('check', 'ic--sm') + '완료함</span>' : '') + '</div>' +
      '<div class="steps-sheet__top"><span class="steps-sheet__count">' + st.done + '<small>/' + st.total + '</small></span>' +
      '<span class="steps-sheet__state">' + esc(stateText) + '</span></div>' +
      '<div class="bar"><i style="width:' + p + '%"></i></div>' +
      (steps.length
        ? '<div class="steps-sheet__list" role="group" aria-label="' + esc(view.title) + ' 단계">' + steps.map(function (s) {
          return '<div class="step-line" data-step-id="' + esc(s.id) + '">' +
            '<button class="step-row' + (s.done ? ' is-done' : '') + '" type="button" data-act="step-toggle" data-id="' + esc(view.id) + '" data-step="' + esc(s.id) + '" role="checkbox" aria-checked="' + (s.done ? 'true' : 'false') + '">' +
            '<span class="step-row__box" aria-hidden="true">' + icon('check', 'ic--sm') + '</span>' +
            '<span class="step-row__text">' + esc(s.text) + '</span></button>' +
            '<button class="icon-btn step-remove" type="button" data-act="step-remove" data-id="' + esc(view.id) + '" data-step="' + esc(s.id) + '" aria-label="' + esc(s.text) + ' 단계 빼기">' + icon('trash') + '</button></div>';
        }).join('') + '</div>'
        : '<div class="task-steps__empty">아직 단계가 없어요. 아래에서 첫 단계를 적어 보세요.</div>') +
      '<div class="task-step-add steps-sheet__add">' +
      '<input class="input task-step-add__input" type="text" data-field="sheetStepDraft" value="" placeholder="예: 물컵 꺼내기" maxlength="' + ND.TASK_STEP_TEXT_MAX + '" aria-label="새 단계" autocomplete="off" enterkeyhint="done">' +
      '<button class="btn btn--soft btn--sm task-step-add__btn' + (full ? ' is-off' : '') + '" type="button" data-act="step-add" data-id="' + esc(view.id) + '" aria-label="단계 추가">' + icon('plus', 'ic--sm') + '추가</button>' +
      '</div>' +
      '<p class="steps-sheet__note' + (st.all && !view.done ? ' is-ready' : '') + '">' + esc(note) + '</p>' +
      '</div>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="task-steps-edit" data-id="' + esc(view.id) + '">' + icon('pencil', 'ic--sm') + '할 일 수정</button>' +
      '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>';
    return modalShell({ title: '단계 체크', sub: esc(view.title), body: body, foot: foot });
  }

  /* ── 습관 편집 */
  function modalHabit() {
    var f = ui.form;
    var preset = L.habitPresetOf(f.days);
    var body = '<div class="form-stack">' +
      '<div class="field"><label class="field__label" for="h-title">습관 이름</label>' +
      '<input class="input" id="h-title" type="text" data-field="title" data-autofocus value="' + esc(f.title) + '" placeholder="예: 하루 20분 운동" maxlength="80"></div>' +
      '<div class="field"><span class="field__label">반복</span><div class="opt-row">' +
      ND.HABIT_PRESETS.map(function (p) {
        return '<button class="opt' + (preset === p.id ? ' is-active' : '') + '" type="button" data-act="habit-preset" data-preset="' + p.id + '">' + esc(p.label) + '</button>';
      }).join('') + '</div>' +
      '<div class="opt-row mt-8">' +
      [1, 2, 3, 4, 5, 6, 0].map(function (d) {
        return '<button class="opt opt--day' + (f.days.indexOf(d) >= 0 ? ' is-active' : '') + '" type="button" data-act="habit-day" data-day="' + d + '">' + ND.WEEKDAYS[d] + '</button>';
      }).join('') + '</div>' +
      '<span class="field__hint">' + esc(L.habitDaysLabel(f.days)) + '에만 오늘의 습관과 달성률에 들어가요. 요일을 직접 고르면 자유롭게 바뀌어요.</span></div>' +
      '<div class="field"><span class="field__label">카테고리</span><div class="opt-row">' + ND.CATEGORIES.map(function (c) {
        return '<button class="opt' + (f.category === c.id ? ' is-active' : '') + '" type="button" data-act="habit-category" data-value="' + c.id + '">' + c.icon + ' ' + esc(c.label) + '</button>';
      }).join('') + '</div></div>' +
      '<p class="field__hint">습관 완료도 회차별로 한 번만 보상이 지급돼요.</p>' +
      '</div>';
    var foot = (f.id ? '<button class="btn btn--danger-ghost" type="button" data-act="habit-delete">삭제</button>' : '') +
      '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="habit-save">저장</button>';
    return modalShell({ title: f.id ? '습관 수정' : '새 습관', body: body, foot: foot });
  }

  function readHabitForm() {
    var f = ui.form;
    $$('#modal-root [data-field]').forEach(function (inp) { f[inp.getAttribute('data-field')] = inp.value; });
  }

  function modalHabits() {
    var t = L.todayKey();
    var body = '<div class="stack">';
    if (!state.habits.length) {
      body += '<div class="empty"><span class="empty__icon">🌿</span><span class="empty__title">아직 습관이 없어요</span>' +
        '<span class="empty__desc">매일 이어가고 싶은 작은 행동을 등록해 보세요.</span></div>';
    } else {
      state.habits.forEach(function (h) {
        var streak = L.habitStreak(state, h, t);
        var week = L.habitWeekStats(state, h, t);
        body += '<div class="habit-stat">' +
          '<div class="habit-stat__title">' + ND.categoryById(h.category).icon + ' ' + esc(h.title) + '</div>' +
          '<div class="row" style="gap:6px">' +
          '<button class="btn btn--ghost btn--sm" type="button" data-act="habit-edit" data-id="' + h.id + '" aria-label="' + esc(h.title) + ' 수정">' + icon('pencil', 'ic--sm') + '</button>' +
          '<button class="btn btn--danger-ghost btn--sm" type="button" data-act="habit-delete" data-id="' + h.id + '" aria-label="' + esc(h.title) + ' 삭제">' + icon('trash', 'ic--sm') + '</button>' +
          '</div>' +
          '<div class="habit-stat__bar bar"><i style="width:' + Math.round(week.rate * 100) + '%"></i></div>' +
          '<div class="row row--between" style="grid-column:1/-1"><span class="habit-stat__nums">' +
          esc(L.habitDaysLabel(h.days)) + '</span>' +
          '<span class="habit-stat__nums">' + (streak > 0 ? '🔥 ' + streak + '일 연속 · ' : '') + '주 ' + pct(week.rate) + '%</span></div>' +
          '</div>';
      });
    }
    body += '</div>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
      '<button class="btn btn--primary" type="button" data-act="habit-new">새 습관</button>';
    return modalShell({ title: '습관 관리', sub: '고른 요일에만 달성률이 계산돼요', body: body, foot: foot });
  }

  /* ── 1.20.0 습관 상세 시트 — 12주 잔디밭 · 요일별 달성률 · 최근 기록 ── */
  function mdLabel(key) {
    var d = L.parseKey(key);
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일';
  }

  function openHabitDetail(id) {
    var h = id ? L.habitById(state, id) : null;
    if (!h) { toast('습관을 찾지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
    Sound.play('open');
    /* 1.22.0: 목표 상세에서 연결한 습관을 열면 닫을 때 목표 상세로 돌아옵니다 */
    var back = (ui.modal && ui.modal.type === 'goaldetail') ? ui.modal : null;
    openModal('habitdetail', { id: h.id });
    if (back) ui.modal.back = back;
  }

  function modalHabitDetail() {
    var id = ui.modal && ui.modal.data ? ui.modal.data.id : null;
    var h = id ? L.habitById(state, id) : null;
    if (!h) {
      return modalShell({
        title: '습관 상세',
        body: '<div class="empty"><span class="empty__icon">🌿</span><span class="empty__title">습관을 찾지 못했어요</span><span class="empty__desc">이미 삭제한 습관이에요.</span></div>',
        foot: '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>'
      });
    }
    var d = L.habitDetail(state, h, L.todayKey());
    var cat = ND.categoryById(h.category);
    var g = d.grid;

    /* 1.21.0: 오늘이 목표 요일이면 오늘 상태 칩이 바로 체크/해제 버튼이 됩니다(쉬는 날은 안내만). */
    var todayChip;
    var todayHint;
    if (d.scheduledToday) {
      todayChip = '<button class="hd-today hd-today--btn ' + (d.doneToday ? 'is-done' : 'is-todo') + '" id="habit-today" type="button" data-act="habit-detail-toggle" data-id="' + esc(h.id) + '" aria-pressed="' + (d.doneToday ? 'true' : 'false') + '" aria-label="' + esc(h.title + (d.doneToday ? ' 오늘 체크 해제' : ' 오늘 완료 체크')) + '">' +
        icon(d.doneToday ? 'check' : 'clock', 'ic--sm') + (d.doneToday ? '오늘 완료' : '오늘 미완료') + '</button>';
      todayHint = d.doneToday ? '오늘 상태를 누르면 체크를 해제해요.' : '오늘 상태를 누르면 바로 체크해요.';
    } else {
      todayChip = '<span class="hd-today is-rest" id="habit-today">' + icon('moon', 'ic--sm') + '오늘은 쉬는 날</span>';
      todayHint = '오늘은 쉬는 날이에요. 목표 요일에 체크할 수 있어요.';
    }

    var body = '<div class="hd" id="habit-detail">' +
      '<div class="hd-head">' +
      '<div class="hd-head__row"><span class="hd-head__title">' + esc(h.title) + '</span>' + todayChip + '</div>' +
      '<div class="hd-head__tags">' +
      '<span class="hd-tag" id="habit-tag-cat">' + cat.icon + ' ' + esc(cat.label) + '</span>' +
      '<span class="hd-tag" id="habit-tag-days">' + icon('repeat', 'ic--sm') + ' ' + esc(d.daysLabel) + '</span>' +
      '</div>' +
      '<p class="hd-head__hint" id="habit-today-hint">' + esc(todayHint) + '</p>' +
      '</div>';

    if (!d.hasRecord) {
      body += '<div class="hd-empty" id="habit-detail-empty">' +
        '<span class="hd-empty__icon" aria-hidden="true">🌱</span>' +
        '<span class="hd-empty__text"><b>아직 완료 기록이 없어요.</b> 목표 요일에 체크하면 잔디가 하나씩 심어져요.</span>' +
        '</div>';
    }

    body += '<div class="hd-sum" id="habit-sum">' +
      '<div class="hd-sum__item"><span class="hd-sum__label">현재 연속</span><span class="hd-sum__value">' + d.streak + '<small>일</small></span><span class="hd-sum__sub">' + (d.streak > 0 ? '이어지는 중' : '오늘부터 시작') + '</span></div>' +
      '<div class="hd-sum__item"><span class="hd-sum__label">최고 연속</span><span class="hd-sum__value">' + d.bestStreak + '<small>일</small></span><span class="hd-sum__sub">' + (d.bestStreak > 0 ? '최고 기록' : '아직 없음') + '</span></div>' +
      '<div class="hd-sum__item"><span class="hd-sum__label">최근 30일</span><span class="hd-sum__value">' + (d.last30.pct == null ? '–' : d.last30.pct + '<small>%</small>') + '</span><span class="hd-sum__sub">' + (d.last30.scheduled ? d.last30.done + '/' + d.last30.scheduled + '회 달성' : '예정일 없음') + '</span></div>' +
      '</div>';

    var grassCells = g.cells.map(function (c) {
      return '<i class="hd-cell is-' + c.state + (c.today ? ' is-today' : '') + '" data-key="' + c.key + '" data-state="' + c.state + '"' + (c.today ? ' data-today="1"' : '') + '></i>';
    }).join('');
    var rowLabels = g.rowOrder.map(function (w) {
      return '<span class="hd-grass__wd' + (w === 0 ? ' is-sun' : (w === 6 ? ' is-sat' : '')) + '">' + ND.WEEKDAYS[w] + '</span>';
    }).join('');
    body += '<div class="hd-block" id="habit-grass">' +
      '<div class="hd-block__head"><h3 class="hd-block__title">12주 잔디밭</h3><span class="hd-block__note" id="habit-grass-range">' + esc(mdLabel(g.first) + ' ~ ' + mdLabel(d.today)) + '</span></div>' +
      '<div class="hd-grass" role="img" aria-label="' + esc(h.title + ' 최근 12주 잔디밭 · 완료 ' + g.counts.done + '일 · 미완료 ' + g.counts.miss + '일') + '">' +
      '<div class="hd-grass__rows" aria-hidden="true">' + rowLabels + '</div>' +
      '<div class="hd-grass__grid" id="habit-grass-grid" aria-hidden="true">' + grassCells + '</div>' +
      '</div>' +
      '<div class="hd-legend" aria-hidden="true">' +
      '<span class="hd-legend__item"><i class="hd-cell is-done"></i>완료</span>' +
      '<span class="hd-legend__item"><i class="hd-cell is-miss"></i>미완료</span>' +
      '<span class="hd-legend__item"><i class="hd-cell is-off"></i>예정 없음</span>' +
      '<span class="hd-legend__item"><i class="hd-cell is-future"></i>미래</span>' +
      '<span class="hd-legend__item"><i class="hd-cell is-miss is-today"></i>오늘</span>' +
      '</div>' +
      '<p class="hd-note">12주 84칸 · 완료 ' + g.counts.done + '일 · 미완료 ' + g.counts.miss + '일</p>' +
      '</div>';

    var wdCells = d.weekday.map(function (w) {
      var cls = 'hd-wd__cell' + (w.has ? ' is-on' : (w.isTarget ? ' is-none' : ' is-off'));
      var sub = w.has ? (w.done + '/' + w.scheduled) : (w.isTarget ? '아직 없음' : '쉬는 날');
      var p = w.has ? w.pct : 0;
      return '<div class="' + cls + '" data-wd="' + w.wd + '" data-target="' + (w.isTarget ? '1' : '0') + '" data-rate="' + (w.has ? w.pct : '') + '"' + (w.has ? ' data-done="' + w.done + '" data-sched="' + w.scheduled + '"' : '') + '>' +
        '<span class="hd-wd__day">' + w.label + '</span>' +
        '<span class="hd-wd__pct">' + (w.has ? w.pct + '<small>%</small>' : '–') + '</span>' +
        '<span class="hd-wd__sub">' + sub + '</span>' +
        '<span class="hd-wd__bar" aria-hidden="true"><i style="width:' + (w.has ? Math.max(w.done ? 4 : 0, p) : 0) + '%"></i></span>' +
        '</div>';
    }).join('');
    var wdNote = d.bestWeekday
      ? '가장 잘 지킨 요일은 ' + d.bestWeekday.label + '요일 ' + d.bestWeekday.pct + '%예요.'
      : (d.hasRecord ? '최근 12주에는 완료한 목표 요일이 없어요.' : '아직 완료한 목표 요일이 없어요.');
    body += '<div class="hd-block" id="habit-weekday">' +
      '<div class="hd-block__head"><h3 class="hd-block__title">요일별 달성률</h3><span class="hd-block__note">목표 요일만 · 최근 12주</span></div>' +
      '<div class="hd-wd">' + wdCells + '</div>' +
      '<p class="hd-note" id="habit-weekday-note">' + esc(wdNote) + '</p>' +
      '</div>';

    var recentRows = d.recent.map(function (r) {
      return '<li class="hd-recent__item' + (r.done ? ' is-done' : ' is-miss') + (r.isToday ? ' is-today' : '') + '" data-key="' + r.key + '" data-done="' + (r.done ? '1' : '0') + '">' +
        '<span class="hd-recent__date">' + esc(L.humanDate(r.key)) + (r.isToday ? '<b class="hd-recent__now">오늘</b>' : '') + '</span>' +
        '<span class="hd-recent__status">' + (r.done ? icon('check', 'ic--sm') + '완료' : '미완료') + '</span>' +
        '</li>';
    }).join('');
    var monthNote = d.month.scheduled ? '이번 달 ' + d.month.done + '/' + d.month.scheduled + '회' : '이번 달 예정 없음';
    body += '<div class="hd-block" id="habit-recent">' +
      '<div class="hd-block__head"><h3 class="hd-block__title">최근 기록</h3><span class="hd-block__note" id="habit-month-count">' + esc(monthNote) + '</span></div>' +
      (d.recent.length
        ? '<ul class="hd-recent">' + recentRows + '</ul>'
        : '<div class="hd-empty hd-empty--sm" id="habit-recent-empty"><span class="hd-empty__text">아직 기록이 없어요. 목표 요일에 체크하면 여기에 쌓여요.</span></div>') +
      '</div>';

    body += '</div>';

    var foot = '<button class="btn btn--ghost" type="button" data-act="habit-edit" data-id="' + esc(h.id) + '">' + icon('pencil', 'ic--sm') + '습관 수정</button>' +
      '<button class="btn btn--soft hd-share-btn" type="button" data-act="habit-share-open" data-id="' + esc(h.id) + '">' + icon('share', 'ic--sm') + '공유 카드</button>' +
      '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>';
    return modalShell({ title: '습관 상세', sub: '최근 12주 잔디밭 · 요일별 달성률', body: body, foot: foot });
  }

  /* 1.21.0: 상세 시트에서 오늘 체크/해제 뒤 화면과 모달을 다시 그리되, 모달 스크롤 위치와 포커스는 지킵니다. */
  function commitHabitDetail() {
    var bodyEl = document.querySelector('#modal-root .modal__body');
    var sc = bodyEl ? bodyEl.scrollTop : 0;
    commit({ scroll: 'keep' });
    var nb = document.querySelector('#modal-root .modal__body');
    if (nb && sc) nb.scrollTop = sc;
    var chip = document.querySelector('#modal-root #habit-today');
    if (chip && chip.tagName === 'BUTTON') {
      try { chip.focus({ preventScroll: true }); } catch (e) { try { chip.focus(); } catch (e2) { } }
    }
  }

  /* 1.21.0: 습관 리포트 공유 카드 미리보기 시트 (1080×1440 PNG 저장 · 지원 기기면 공유) */
  function openHabitShare(id) {
    var h = id ? L.habitById(state, id) : null;
    if (!h) { toast('습관을 찾지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
    if (!ND.ShareCard || !ND.ShareCard.habitPng) {
      toast('공유 카드를 불러오지 못했어요.', { tone: 'danger', icon: '⚠️' });
      return;
    }
    Sound.play('open');
    var back = (ui.modal && ui.modal.type === 'habitdetail') ? ui.modal
      : ((ui.modal && ui.modal.type === 'habitshare') ? ui.returnTo : null);
    ui.habitShare = { id: h.id, status: 'loading', dataUrl: '', bytes: 0, blob: null };
    ui.habitToken = (ui.habitToken || 0) + 1;
    var token = ui.habitToken;
    openModal('habitshare', { id: h.id });
    ui.returnTo = back;
    ND.ShareCard.habitPng(state, h.id).then(function (info) {
      if (token !== ui.habitToken || !ui.modal || ui.modal.type !== 'habitshare') return;
      ui.habitShare = { id: h.id, status: 'ready', dataUrl: info.dataUrl, bytes: info.bytes, blob: info.blob, w: info.width, h: info.height };
      renderModal();
    }).catch(function (err) {
      if (token !== ui.habitToken || !ui.modal || ui.modal.type !== 'habitshare') return;
      ui.habitShare = { id: h.id, status: 'error', error: (err && err.message) || '카드를 만들지 못했어요.', dataUrl: '', bytes: 0 };
      renderModal();
    });
  }

  function modalHabitShare() {
    var sh = ui.habitShare || { status: 'loading' };
    var id = sh.id || (ui.modal && ui.modal.data ? ui.modal.data.id : null);
    var h = id ? L.habitById(state, id) : null;
    if (!h) {
      return modalShell({
        title: '습관 리포트 공유 카드',
        body: '<div class="empty"><span class="empty__icon">🌿</span><span class="empty__title">습관을 찾지 못했어요</span><span class="empty__desc">이미 삭제한 습관이에요.</span></div>',
        foot: '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>'
      });
    }
    var d = L.habitDetail(state, h, L.todayKey());
    var lv = ND.levelInfo(state.progress.xp);
    var name = state.profile.characterName || ND.characterById(state.profile.characterId).defaultName;
    var range = mdLabel(d.grid.first) + ' ~ ' + mdLabel(d.today);
    var titleChip = h.title.length > 14 ? h.title.slice(0, 13) + '…' : h.title;
    var body = '';

    if (sh.status === 'ready' && sh.dataUrl) {
      body += '<div class="share-preview"><img src="' + sh.dataUrl + '" alt="' + esc(h.title) + ' 습관 리포트 공유 카드 미리보기" width="1080" height="1440"></div>';
      body += '<div class="share-chips">' + [
        '🌿 ' + esc(titleChip),
        '🔥 현재 ' + d.streak + '일 연속',
        '🏆 최고 ' + d.bestStreak + '일',
        '📊 최근 30일 ' + (d.last30.pct == null ? '–' : d.last30.pct + '%'),
        '🐾 ' + esc(name) + ' Lv.' + lv.level
      ].map(function (x) { return '<span class="share-chip">' + x + '</span>'; }).join('') + '</div>';
      body += '<p class="field__hint mt-8">1080×1440 PNG · ' + Math.round((sh.bytes || 0) / 1024) + 'KB · ' + esc(range) + ' 기록으로 만든 카드예요. 저장한 뒤 사진처럼 올리거나 보낼 수 있어요.</p>' +
        '<p class="field__hint">폰에서는 저장 버튼이 안 보이면 이미지를 길게 눌러 이미지 저장을 골라 주세요.</p>';
    } else if (sh.status === 'error') {
      body += '<div class="empty"><span class="empty__icon">🖼️</span><span class="empty__title">카드를 만들지 못했어요</span>' +
        '<span class="empty__desc">' + esc(sh.error) + '</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="habit-share-open" data-id="' + esc(h.id) + '">다시 만들기</button></div>';
    } else {
      body += '<div class="share-loading" role="status"><span class="share-loading__ring" aria-hidden="true"></span>' +
        '<span class="strong">습관 리포트 카드를 만드는 중…</span><span class="muted text-sm">잠시만 기다려 주세요.</span></div>';
    }

    var foot = sh.status === 'ready'
      ? '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        (ND.ShareCard && ND.ShareCard.canSystemShare() ? '<button class="btn btn--soft" type="button" data-act="habit-share-system">공유</button>' : '') +
        '<button class="btn btn--primary" type="button" data-act="habit-share-save">PNG 저장</button>'
      : '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>';

    return modalShell({
      title: '습관 리포트 공유 카드',
      sub: esc(h.title) + ' · 최근 12주 기록을 한 장으로 모았어요',
      body: body,
      foot: foot
    });
  }

  /* ── 기분/일기 */
  /* ── 연말 결산 */
  function openReview() {
    var season = seasonInfo();
    ui.reviewYear = season.reviewYear;
    ui.reviewData = L.yearReview(state, ui.reviewYear);
    ui.reviewLine = L.reviewLine(ui.reviewData, state);
    L.markReviewSeen(state, ui.reviewYear);
    save();
    openModal('review');
  }

  function modalReview() {
    var r = ui.reviewData || L.yearReview(state, ui.reviewYear || ND.SEASON.reviewYear);
    var line = ui.reviewLine || L.reviewLine(r, state);
    var ch = ND.characterById(state.profile.characterId);
    var gy = ND.SEASON.goalYear;
    var body = '';

    body += '<div class="review-hero">' +
      '<div class="review-hero__year">' + r.year + ' YEAR IN REVIEW</div>' +
      '<div class="review-hero__art">' + A.portraitSvg(ch.id, {
        expression: r.hasEnough ? 'celebrate' : 'happy',
        pose: r.hasEnough ? 'celebrate' : 'idle',
        equipped: state.inventory.equipped,
        flat: true,
        reduced: state.settings.animations === 'reduced'
      }) + '</div>' +
      '<div class="review-hero__line"><span class="review-hero__emoji" aria-hidden="true">' + line.emoji + '</span> ' + esc(line.text) + '</div>' +
      '<div class="review-hero__quote">' + esc(r.hasData ? L.reviewCharacterLine(state) : L.characterLine(state, 'comfort')) + '</div>' +
      '</div>';

    if (!r.hasData) {
      body += '<div class="btn-row mt-12"><button class="btn btn--soft" type="button" data-act="task-new">할 일 추가</button>' +
        '<button class="btn btn--soft" type="button" data-act="goals-open">' + gy + ' 목표</button></div>' +
        '<p class="review-foot-note">기록이 조금 더 쌓이면 완료한 할 일·습관·기분이 여기에 모여요.</p>';
      return modalShell({
        title: r.year + ' 돌아보기',
        sub: '기록이 조금 더 쌓이면 더 풍성해져요',
        body: body,
        foot: '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>'
      });
    }

    body += '<div class="review-grid">' +
      '<div class="review-stat"><span class="review-stat__label">완료한 할 일</span>' +
      '<span class="review-stat__value">' + num(r.tasks.done) + '<small>개</small></span>' +
      '<span class="review-stat__sub">계획 ' + num(r.tasks.total) + '개 중 ' + pct(r.tasks.rate) + '%</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">습관 달성률</span>' +
      '<span class="review-stat__value">' + pct(r.habits.rate) + '<small>%</small></span>' +
      '<span class="review-stat__sub">' + (r.habits.bestStreak ? '최장 ' + r.habits.bestStreak + '일 연속' : '습관 ' + r.habits.count + '개') + '</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">기록한 날</span>' +
      '<span class="review-stat__value">' + num(r.activeDays) + '<small>일</small></span>' +
      '<span class="review-stat__sub">한 줄 일기 ' + num(r.diaries) + '편</span></div>' +
      '<div class="review-stat"><span class="review-stat__label">지금 레벨</span>' +
      '<span class="review-stat__value">Lv.' + r.xp.level + '</span>' +
      '<span class="review-stat__sub">올해 경험치 +' + num(r.xp.earned) + ' XP</span></div>' +
      '</div>';

    /* 가장 활발한 달 */
    var maxMonth = 0;
    r.months.forEach(function (m) { if (m.done > maxMonth) maxMonth = m.done; });
    if (maxMonth > 0) {
      body += '<div class="review-block"><div class="review-block__head"><h3>가장 활발한 달</h3>' +
        '<span>' + (r.bestMonth ? r.bestMonth.month + '월 · ' + r.bestMonth.done + '개' : '') + '</span></div>' +
        '<div class="review-months">' + r.months.map(function (m) {
          var h = maxMonth ? Math.max(3, Math.round(m.done / maxMonth * 42)) : 3;
          return '<div class="review-month' + (r.bestMonth && r.bestMonth.month === m.month ? ' is-best' : '') + '" title="' + m.month + '월 ' + m.done + '개">' +
            '<i class="review-month__bar" style="height:' + h + 'px"></i>' +
            '<span class="review-month__label">' + m.month + '</span></div>';
        }).join('') + '</div></div>';
    }

    /* 카테고리 */
    if (r.categories.length) {
      var top = r.categories[0].count || 1;
      body += '<div class="review-block"><div class="review-block__head"><h3>무엇에 시간을 썼나요</h3>' +
        '<span>완료 ' + num(r.tasks.done) + '개</span></div>' +
        r.categories.map(function (c) {
          return '<div class="cat-row"><div class="cat-row__top"><span class="cat-row__name">' + c.icon + ' ' + esc(c.label) + '</span>' +
            '<span class="cat-row__count">' + c.count + '개 · ' + pct(c.ratio) + '%</span></div>' +
            '<div class="cat-row__bar"><i style="width:' + Math.max(4, Math.round(c.count / top * 100)) + '%"></i></div></div>';
        }).join('') + '</div>';
    }

    /* 기분 */
    if (r.moods.total) {
      body += '<div class="review-block"><div class="review-block__head"><h3>마음의 날씨</h3><span>' + r.moods.total + '일 기록</span></div>' +
        '<div class="review-moods">' + r.moods.list.map(function (m) {
          return '<div class="review-mood"><span class="review-mood__emoji">' + m.emoji + '</span>' +
            '<span class="review-mood__label">' + esc(m.short) + '</span>' +
            '<span class="review-mood__bar"><i style="width:' + Math.round(m.ratio * 100) + '%;background:' + m.color + '"></i></span>' +
            '<span class="review-mood__count">' + m.count + '</span></div>';
        }).join('') + '</div></div>';
    }

    /* 요일 */
    if (r.bestWeekday) {
      body += '<div class="review-block"><div class="review-block__head"><h3>가장 바쁜 요일</h3>' +
        '<span>' + esc(r.bestWeekday.label) + '요일 · ' + r.bestWeekday.done + '개</span></div>' +
        '<div class="review-weekdays">' + r.weekdays.map(function (w) {
          return '<div class="review-weekday' + (r.bestWeekday.wd === w.wd ? ' is-best' : '') + '">' +
            '<span class="review-weekday__label">' + w.label + '</span>' +
            '<span class="review-weekday__value">' + (w.done || '·') + '</span></div>';
        }).join('') + '</div></div>';
    }

    /* 업적 */
    body += '<div class="review-block"><div class="review-block__head"><h3>올해의 업적</h3><span>' + r.achievementCount + '개</span></div>' +
      (r.achievements.length
        ? '<div class="review-achv">' + r.achievements.map(function (a) { return '<span>' + a.icon + ' ' + esc(a.name) + '</span>'; }).join('') + '</div>'
        : '<p class="goal-empty">올해 열린 업적은 아직 없어요. 작은 실천 하나면 바로 열려요.</p>') +
      '</div>';

    /* 별 포인트 */
    body += '<div class="review-block"><div class="review-block__head"><h3>별 포인트</h3><span>올해 획득 ' + num(r.xp.pointsEarned) + '개</span></div>' +
      '<div class="review-grid" style="margin-top:0">' +
      '<div class="review-stat"><span class="review-stat__label">의상에 썼어요</span><span class="review-stat__value">' + num(r.spent.wear) + '<small>개</small></span></div>' +
      '<div class="review-stat"><span class="review-stat__label">방에 썼어요</span><span class="review-stat__value">' + num(r.spent.room) + '<small>개</small></span></div>' +
      '</div></div>';

    body += '<div class="review-foot-note">' + r.from + ' ~ ' + r.upto + ' 기록을 모았어요.<br>' +
      (r.bestDayStreak >= 2 ? '가장 길게 이어진 날은 ' + r.bestDayStreak + '일 연속이었어요.<br>' : '') +
      '별 포인트 사용량은 지금 가진 아이템 가격을 합해 계산했어요.</div>';

    return modalShell({
      title: r.year + ' 돌아보기',
      sub: '한 해의 작은 실천을 모아봤어요',
      body: body,
      foot: '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        '<button class="btn btn--primary" type="button" data-act="goals-open">' + gy + ' 목표 세우기</button>'
    });
  }

  /* ── 2027 목표 */
  /* 1.22.0 목표 상세 시트 — 진행률 · 연결한 습관 · 할 일 · 이유(읽기 전용 계산 · 새 저장 필드 없음) */
  function openGoalDetail(id) {
    var g = id ? L.goalById(state, id) : null;
    if (!g) { toast('목표를 찾지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
    Sound.play('open');
    var prev = (ui.modal && ui.modal.type === 'goals') ? ui.modal : null;
    openModal('goaldetail', { id: g.id });
    if (prev) ui.modal.back = prev;
  }

  function goalRateSub(st) {
    return st.scheduled ? st.done + '/' + st.scheduled + '회' : '예정일 없음';
  }

  function modalGoalDetail() {
    var id = ui.modal && ui.modal.data ? ui.modal.data.id : null;
    var g = id ? L.goalById(state, id) : null;
    if (!g) {
      return modalShell({
        title: '목표 상세',
        body: '<div class="empty"><span class="empty__icon">🎯</span><span class="empty__title">목표를 찾지 못했어요</span><span class="empty__desc">이미 삭제한 목표예요.</span></div>',
        foot: '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>'
      });
    }
    var d = L.goalDetail(state, g, L.todayKey());
    var p = d.progress;
    var done = d.done;
    var pctNum = done ? 100 : p.percent;
    var statusChip = done
      ? '<span class="gd-status is-done" id="goal-detail-status">' + icon('check', 'ic--sm') + '달성 완료</span>'
      : '<span class="gd-status is-active" id="goal-detail-status">진행 중</span>';

    var body = '<div class="gd" id="goal-detail">' +
      '<div class="gd-head">' +
      '<div class="gd-head__row"><span class="gd-head__title" id="goal-detail-title">' + esc(g.title) + '</span>' + statusChip + '</div>' +
      '<div class="gd-head__tags">' +
      '<span class="gd-tag" id="goal-detail-cat">' + d.categoryIcon + ' ' + esc(d.categoryLabel) + '</span>' +
      '<span class="gd-tag" id="goal-detail-period">' + icon('calendar', 'ic--sm') + ' ' + esc(d.periodLabel) + '</span>' +
      '<span class="gd-tag gd-tag--dday is-' + d.ddayState + '" id="goal-detail-dday">' + esc(d.ddayLabel) + '</span>' +
      '</div>' +
      '<p class="gd-head__hint" id="goal-detail-hint">' + esc(d.ddayHint) + '</p>' +
      '</div>';

    var rateTiles = [
      { label: '이번 주', st: d.week, id: 'goal-rate-week' },
      { label: '이번 달', st: d.month, id: 'goal-rate-month' },
      { label: '최근 30일', st: d.last30, id: 'goal-rate-30' }
    ].map(function (x) {
      return '<div class="gd-sum__item" id="' + x.id + '">' +
        '<span class="gd-sum__label">' + x.label + '</span>' +
        '<span class="gd-sum__value">' + (x.st.pct == null ? '–' : x.st.pct + '<small>%</small>') + '</span>' +
        '<span class="gd-sum__sub">' + esc(goalRateSub(x.st)) + '</span></div>';
    }).join('');

    body += '<div class="gd-block gd-prog" id="goal-progress">' +
      '<div class="gd-prog__top"><span class="gd-block__title">진행률</span>' +
      '<span class="gd-prog__pct" id="goal-progress-pct">' + pctNum + '<small>%</small></span></div>' +
      '<div class="goal-bar gd-prog__bar' + (done ? ' is-done' : '') + '" role="img" aria-label="목표 진행률 ' + pctNum + '%"><i style="width:' + pctNum + '%"></i></div>' +
      '<p class="gd-prog__detail" id="goal-progress-detail">' + esc(d.progressText) + '</p>' +
      (p.source === 'none'
        ? '<div class="gd-empty gd-empty--sm" id="goal-progress-empty"><span class="gd-empty__icon" aria-hidden="true">🌱</span><span class="gd-empty__text"><b>아직 진행 기록이 없어요.</b> 연결한 습관을 체크하거나 같은 카테고리 할 일을 마치면 진행률이 채워져요.</span></div>'
        : '') +
      '<div class="gd-sum" id="goal-habit-rates">' + rateTiles + '</div>' +
      '<p class="gd-note" id="goal-rates-note">' + (d.habitCount
        ? '연결한 습관 ' + d.habitCount + '개의 달성률을 합쳐 계산했어요.'
        : '연결한 습관이 없어 습관 달성률은 아직 없어요.') + '</p>' +
      '</div>';

    var habitRows = d.habits.map(function (h) {
      var aria = h.title + ' 상세 보기 — ' + (h.streak > 0 ? h.streak + '일 연속 · ' : '') + '최근 30일 ' + (h.last30.pct == null ? '기록 없음' : h.last30.pct + '%');
      return '<button class="gd-habit" type="button" role="button" data-act="habit-detail" data-id="' + esc(h.id) + '" aria-label="' + esc(aria) + '" aria-haspopup="dialog">' +
        '<span class="gd-habit__top">' +
        '<span class="gd-habit__title">' + h.categoryIcon + ' ' + esc(h.title) + '</span>' +
        '<span class="gd-habit__today is-' + h.todayState + '">' + esc(h.todayLabel) + '</span>' +
        '</span>' +
        '<span class="gd-habit__stats">' +
        '<span class="gd-habit__stat" data-stat="streak">' + (h.streak > 0 ? '🔥 ' + h.streak + '일 연속' : '연속 0일') + '</span>' +
        '<span class="gd-habit__stat" data-stat="last7">최근 7일 ' + (h.last7.pct == null ? '–' : h.last7.pct + '%') + '</span>' +
        '<span class="gd-habit__stat" data-stat="last30">최근 30일 ' + (h.last30.pct == null ? '–' : h.last30.pct + '%') + '</span>' +
        '</span>' +
        '<span class="gd-habit__bar" aria-hidden="true"><i style="width:' + (h.last30.pct || 0) + '%"></i></span>' +
        '<span class="gd-habit__go" aria-hidden="true">' + icon('right', 'ic--sm') + '</span>' +
        '</button>';
    }).join('');

    body += '<div class="gd-block" id="goal-habits">' +
      '<div class="gd-block__head"><h3 class="gd-block__title">연결한 습관</h3>' +
      '<span class="gd-block__note">' + (d.habitCount ? d.habitCount + '개 · 눌러서 자세히' : '연결 없음') + '</span></div>' +
      (d.habitCount
        ? '<div class="gd-habits">' + habitRows + '</div>' +
          '<p class="gd-note">습관을 누르면 12주 기록을 자세히 볼 수 있어요.</p>'
        : '<div class="gd-empty" id="goal-habits-empty"><span class="gd-empty__icon" aria-hidden="true">🌿</span><span class="gd-empty__text"><b>연결한 습관이 없어요.</b> 목표를 수정해서 함께할 습관을 골라보세요.</span></div>') +
      '</div>';

    var taskNote = !d.linkCategory ? '할 일 연결 꺼짐'
      : (d.taskTotal ? d.taskDone + '/' + d.taskTotal + ' 완료' : '기간 내 할 일 없음');
    var taskBody;
    if (!d.linkCategory) {
      taskBody = '<div class="gd-empty gd-empty--sm" id="goal-tasks-empty"><span class="gd-empty__icon" aria-hidden="true">✅</span><span class="gd-empty__text">같은 카테고리 할 일 포함이 꺼져 있어요. 목표를 수정해서 켜면 할 일 완료율도 진행률에 들어가요.</span></div>';
    } else if (d.taskTotal > 0) {
      taskBody = '<ul class="gd-tasks" id="goal-task-list">' + d.tasks.map(function (x) {
        return '<li class="gd-task' + (x.done ? ' is-done' : '') + '" data-done="' + (x.done ? '1' : '0') + '">' +
          '<span class="gd-task__mark" aria-hidden="true">' + (x.done ? icon('check', 'ic--sm') : '') + '</span>' +
          '<span class="gd-task__title">' + esc(x.title) + '</span>' +
          '<span class="gd-task__date">' + esc(mdLabel(x.date)) + '</span>' +
          '</li>';
      }).join('') + '</ul>' +
        (d.taskTotal > d.tasks.length ? '<p class="gd-note">할 일 ' + d.taskTotal + '개 중 ' + d.tasks.length + '개만 보여줘요.</p>' : '');
    } else {
      taskBody = '<div class="gd-empty gd-empty--sm" id="goal-tasks-empty"><span class="gd-empty__icon" aria-hidden="true">✅</span><span class="gd-empty__text">이 기간에 \u201c' + esc(d.categoryLabel) + '\u201d 할 일이 없어요. 할 일을 마치면 완료율이 진행률에 함께 들어가요.</span></div>';
    }
    body += '<div class="gd-block" id="goal-tasks">' +
      '<div class="gd-block__head"><h3 class="gd-block__title">연결한 할 일</h3><span class="gd-block__note" id="goal-tasks-note">' + esc(taskNote) + '</span></div>' +
      taskBody + '</div>';

    body += '<div class="gd-block" id="goal-reason">' +
      '<div class="gd-block__head"><h3 class="gd-block__title">목표 이유</h3><span class="gd-block__note">왜 세웠나요</span></div>' +
      (d.reason
        ? '<p class="gd-reason" id="goal-reason-text">' + esc(d.reason) + '</p>'
        : '<div class="gd-empty gd-empty--sm" id="goal-reason-empty"><span class="gd-empty__icon" aria-hidden="true">💭</span><span class="gd-empty__text">적어 둔 이유가 없어요. 목표를 수정해서 한 줄 남겨보세요.</span></div>') +
      '</div>';
    body += '</div>';

    var foot = '<button class="btn btn--ghost" type="button" data-act="goal-edit" data-id="' + esc(g.id) + '">' + icon('pencil', 'ic--sm') + '목표 수정</button>' +
      '<button class="btn btn--soft" type="button" id="goal-done-btn" data-act="goal-done" data-id="' + esc(g.id) + '">' + icon(done ? 'refresh' : 'check', 'ic--sm') + (done ? '되돌리기' : '완료') + '</button>' +
      '<button class="btn btn--primary" type="button" data-act="modal-close">닫기</button>';
    return modalShell({ title: '목표 상세', sub: '진행률 · 연결한 습관 · 할 일', body: body, foot: foot });
  }

  /* 1.22.0: 목표 상세에서 달성/해제를 누르면 화면과 시트를 다시 그리되, 시트 스크롤과 버튼 포커스는 지킵니다. */
  function commitGoalDetail() {
    var bodyEl = document.querySelector('#modal-root .modal__body');
    var sc = bodyEl ? bodyEl.scrollTop : 0;
    commit({ scroll: 'keep' });
    var nb = document.querySelector('#modal-root .modal__body');
    if (nb && sc) nb.scrollTop = sc;
    var btn = document.querySelector('#modal-root #goal-done-btn');
    if (btn) {
      try { btn.focus({ preventScroll: true }); } catch (e) { try { btn.focus(); } catch (e2) { } }
    }
  }

  function goalItemHtml(goal) {
    var p = L.goalProgress(state, goal);
    var cat = ND.categoryById(goal.category);
    var done = goal.status === 'done';
    var habitNames = (goal.habitIds || []).map(function (id) {
      var h = L.habitById(state, id);
      return h ? h.title : null;
    }).filter(Boolean);
    var aria = goal.title + ' 목표 상세 보기 — ' + (done ? '달성 완료' : '진행률 ' + p.percent + '%');
    return '<div class="goal-item' + (done ? ' is-done' : '') + '">' +
      '<button class="goal-item__hit" type="button" role="button" data-act="goal-detail" data-id="' + esc(goal.id) + '" aria-label="' + esc(aria) + '" aria-haspopup="dialog">' +
      '<span class="goal-item__head"><span class="goal-item__title">' + esc(goal.title) + '</span>' +
      (done ? '<span class="goal-done-badge">완료</span>' : '<span class="goal-item__cat">' + cat.icon + ' ' + esc(cat.label) + '</span>') + '</span>' +
      (goal.reason ? '<span class="goal-item__reason">' + esc(goal.reason) + '</span>' : '') +
      '<span class="goal-bar' + (done ? ' is-done' : '') + '"><i style="width:' + (done ? 100 : p.percent) + '%"></i></span>' +
      '<span class="goal-item__detail">' + (done ? '완료한 목표예요' : p.percent + '% · ' + esc(L.goalDetailText(p))) + '</span>' +
      (habitNames.length ? '<span class="goal-item__detail">연결한 습관 · ' + esc(habitNames.join(', ')) + '</span>' : '') +
      '<span class="goal-item__detail">목표일 ' + esc(goal.dueDate) + (goal.progressMode === 'manual' ? ' · 직접 맞춤' : '') + '</span>' +
      '</button>' +
      '<div class="goal-item__actions">' +
      '<button class="btn btn--soft btn--sm" type="button" data-act="goal-edit" data-id="' + goal.id + '">수정</button>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="goal-done" data-id="' + goal.id + '">' + (done ? '되돌리기' : '완료') + '</button>' +
      '<button class="btn btn--danger-ghost btn--sm" type="button" data-act="goal-delete" data-id="' + goal.id + '">삭제</button>' +
      '</div></div>';
  }

  function modalGoals() {
    var list = L.goalList(state);
    var gy = ND.SEASON.goalYear;
    var body = '<div class="row row--between" style="margin-bottom:10px">' +
      '<span class="muted text-sm">' + list.length + ' / ' + ND.GOAL_LIMIT + '개</span>' +
      '<button class="btn btn--primary btn--sm" type="button" data-act="goal-new"' + (list.filter(function (g) { return g.status !== 'done'; }).length >= ND.GOAL_LIMIT ? ' disabled' : '') + '>새 목표</button></div>';

    if (!list.length) {
      body += '<div class="empty" style="padding:18px"><span class="empty__icon">🎯</span>' +
        '<span class="empty__title">' + gy + '년에 이루고 싶은 것을 적어보세요</span>' +
        '<span class="empty__desc">목표는 최대 ' + ND.GOAL_LIMIT + '개까지. 습관·할 일과 연결하면<br>진행률이 자동으로 채워져요.</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="goal-new">첫 목표 세우기</button></div>';
    } else {
      body += '<div class="goal-manage">' + list.map(goalItemHtml).join('') + '</div>';
    }

    body += '<div class="section-head" style="margin-top:18px"><h2>추천 습관</h2><span class="muted">한 번 눌러 추가</span></div>' +
      '<div class="tpl-grid">' + ND.HABIT_TEMPLATES.map(function (t) {
        var has = state.habits.some(function (h) { return h.title === t.title; });
        return '<button class="tpl-chip' + (has ? ' is-on' : '') + '" type="button" data-act="tpl-add" data-id="' + t.id + '">' +
          '<span class="tpl-chip__title"><span aria-hidden="true">' + t.emoji + '</span><span>' + esc(t.title) + '</span></span>' +
          '<span class="tpl-chip__desc">' + (has ? '이미 추가됨' : esc(t.desc)) + '</span></button>';
      }).join('') + '</div>' +
      '<p class="field__hint mt-8">추천 습관을 누르면 내 습관에 바로 추가되고, 아래 \u201c수정\u201d에서 목표와 연결할 수 있어요.</p>';

    return modalShell({ title: gy + ' 목표', sub: '작은 목표부터 하나씩', body: body });
  }

  function blankGoalForm() {
    return {
      id: null, title: '', category: 'self', dueDate: ND.GOAL_DEFAULT_DUE,
      reason: '', habitIds: [], linkCategory: true, progressMode: 'auto', manual: 0
    };
  }

  function openGoalEditor(id, fromGoals) {
    var f = blankGoalForm();
    if (id) {
      var g = L.goalById(state, id);
      if (g) {
        f = {
          id: g.id, title: g.title, category: g.category, dueDate: g.dueDate,
          reason: g.reason || '', habitIds: (g.habitIds || []).slice(),
          linkCategory: g.linkCategory !== false, progressMode: g.progressMode || 'auto', manual: g.manual || 0
        };
      }
    }
    var prev = ui.modal;
    ui.form = f;
    openModal('goal');
    if (fromGoals) ui.returnTo = { type: 'goals', data: {} };
    else if (prev && prev.type === 'goaldetail') ui.modal.back = prev;
  }

  function readGoalForm() {
    var f = ui.form;
    if (!f) return;
    $$('#modal-root [data-field]').forEach(function (inp) {
      var k = inp.getAttribute('data-field');
      if (k === 'manual') f.manual = clamp(Number(inp.value) || 0, 0, 100);
      else if (['title', 'reason', 'dueDate'].indexOf(k) >= 0) f[k] = inp.value;
    });
  }

  function modalGoal() {
    var f = ui.form;
    var gy = ND.SEASON.goalYear;
    var body = '<div class="form-stack">' +
      '<div class="field"><label class="field__label" for="g-title">목표</label>' +
      '<input class="input" id="g-title" type="text" data-field="title" data-autofocus value="' + esc(f.title) + '" maxlength="80" placeholder="예: 매일 30분 운동하기"></div>' +
      '<div class="field"><span class="field__label">카테고리</span><div class="opt-row">' + ND.CATEGORIES.map(function (c) {
        return '<button class="opt' + (f.category === c.id ? ' is-active' : '') + '" type="button" data-act="goal-category" data-value="' + c.id + '">' + c.icon + ' ' + esc(c.label) + '</button>';
      }).join('') + '</div></div>' +
      '<div class="field"><label class="field__label" for="g-due">목표일</label>' +
      '<input class="input" id="g-due" type="date" data-field="dueDate" value="' + esc(f.dueDate) + '">' +
      '<span class="field__hint">보통 ' + gy + '년 12월 31일로 두면 좋아요.</span></div>' +
      '<div class="field"><label class="field__label" for="g-reason">이유 (선택)</label>' +
      '<textarea class="textarea" id="g-reason" data-field="reason" maxlength="300" placeholder="왜 이 목표를 세웠나요? 한 줄이면 충분해요.">' + esc(f.reason) + '</textarea></div>';

    body += '<div class="field"><span class="field__label">함께할 습관</span>';
    if (state.habits.length) {
      body += '<div class="opt-row">' + state.habits.map(function (h) {
        var on = f.habitIds.indexOf(h.id) >= 0;
        return '<button class="opt' + (on ? ' is-active' : '') + '" type="button" data-act="goal-habit" data-id="' + h.id + '">' + ND.categoryById(h.category).icon + ' ' + esc(h.title) + '</button>';
      }).join('') + '</div>' +
        '<span class="field__hint">고른 습관의 달성 기록으로 진행률을 계산해요.</span>';
    } else {
      body += '<p class="goal-empty">아직 습관이 없어요. 목표 화면의 추천 습관에서 하나 골라보세요.</p>';
    }
    body += '</div>';

    body += '<div class="setting-row" style="border:none;padding:2px"><div><div class="setting-row__label">같은 카테고리 할 일도 포함</div>' +
      '<div class="setting-row__desc">' + esc(ND.categoryById(f.category).label) + ' 할 일의 완료율도 진행률에 넣어요.</div></div>' +
      '<button class="switch' + (f.linkCategory ? ' is-on' : '') + '" type="button" data-act="goal-linkcat" role="switch" aria-checked="' + (!!f.linkCategory) + '" aria-label="같은 카테고리 할 일 포함"></button></div>';

    body += '<div class="field"><span class="field__label">진행률 계산</span><div class="seg">' +
      '<button class="seg__btn' + (f.progressMode !== 'manual' ? ' is-active' : '') + '" type="button" data-act="goal-mode" data-value="auto">자동 계산</button>' +
      '<button class="seg__btn' + (f.progressMode === 'manual' ? ' is-active' : '') + '" type="button" data-act="goal-mode" data-value="manual">직접 맞추기</button></div></div>';

    if (f.progressMode === 'manual') {
      body += '<div class="field"><span class="field__label">진행률 <span class="range-value">' + f.manual + '%</span></span>' +
        '<input class="goal-range" type="range" min="0" max="100" step="5" data-field="manual" value="' + f.manual + '" aria-label="목표 진행률">' +
        '<div class="range-row"><button class="btn btn--ghost btn--sm" type="button" data-act="goal-manual-step" data-step="-10">-10</button>' +
        '<span class="range-value">' + f.manual + '%</span>' +
        '<button class="btn btn--ghost btn--sm" type="button" data-act="goal-manual-step" data-step="10">+10</button></div></div>';
    }

    body += '<p class="field__hint">목표는 최대 ' + ND.GOAL_LIMIT + '개까지 세울 수 있어요.</p></div>';

    var foot = (f.id ? '<button class="btn btn--danger-ghost" type="button" data-act="goal-delete" data-id="' + f.id + '">삭제</button>' : '') +
      '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="goal-save">저장</button>';
    return modalShell({ title: f.id ? '목표 수정' : '새 목표', sub: '이루고 싶은 것을 적어보세요', body: body, foot: foot });
  }

  function modalDiary() {
    var key = ui.modal.data.key || L.todayKey();
    var log = state.logs[key] || null;
    /* 1.31.0: 기분·메모가 하나도 없는 진짜 빈 날은 지울 기록이 없어 「기록 삭제」를 숨긴다 */
    var hasRec = !!(log && ((log.mood && ND.moodByValue(Number(log.mood))) || (log.note && String(log.note).trim())));
    var body = '<div class="form-stack">' +
      '<div class="field"><span class="field__label">' + esc(L.longDate(key)) + '의 기분</span>' +
      moodRowHtml(log ? log.mood : null, key) + '</div>' +
      '<div class="field"><label class="field__label" for="d-note">한 줄 일기</label>' +
      '<textarea class="textarea" id="d-note" data-field="note" placeholder="오늘 하루는 어땠나요? (선택)" maxlength="500">' + esc(log ? log.note : '') + '</textarea>' +
      '<span class="field__hint">기분과 일기는 남기지 않아도 괜찮아요.</span></div>' +
      '</div>';
    var foot = (hasRec ? '<button class="btn btn--danger-ghost" type="button" data-act="diary-clear">기록 삭제</button>' : '') +
      '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
      '<button class="btn btn--primary" type="button" data-act="diary-save">저장</button>';
    return modalShell({ title: '기분과 한 줄 일기', sub: esc(L.relativeDay(key)), body: body, foot: foot });
  }

  /* ── 오늘의 집중 타이머 (뽀모도로) */
  var focusTimer = null;

  function focusEnsure() {
    if (!ui.focus) {
      var p0 = ND.FOCUS_PRESETS[0];
      ui.focus = {
        presetId: p0.id, kind: p0.kind, duration: p0.min * 60, remaining: p0.min * 60,
        endsAt: 0, running: false, status: 'idle', taskId: null, taskTitle: '',
        award: null, doneKind: null, completedAt: null
      };
    }
    return ui.focus;
  }

  function focusPresetOf(f) { return ND.focusPresetById((f || focusEnsure()).presetId); }

  /* 남은 시간은 끝나는 시각(endsAt)에서 계산해 탭이 느려져도 틀어지지 않습니다 */
  function focusRemainSec(f) {
    if (!f) return 0;
    if (f.running && f.endsAt) return Math.max(0, Math.ceil((f.endsAt - Date.now()) / 1000));
    return Math.max(0, f.remaining || 0);
  }

  function focusClock(sec) {
    var s = Math.max(0, Math.floor(sec));
    return L.pad2(Math.floor(s / 60)) + ':' + L.pad2(s % 60);
  }

  function focusStateLabel(f) {
    if (!f) return '';
    if (f.status === 'done') return f.doneKind === 'break' ? '휴식 끝!' : '집중 완료!';
    if (f.running) return f.kind === 'break' ? '쉬는 중' : '집중하는 중';
    if (f.status === 'paused') return '잠깐 멈췄어요';
    return f.kind === 'break' ? '휴식 준비' : '준비됐어요';
  }

  function focusCheerLine(f) {
    var pool = (ND.FOCUS_LINES && ND.FOCUS_LINES[f.doneKind === 'break' ? 'break' : 'focus']) || ND.FOCUS_LINES.focus;
    var seed = Math.floor(Date.now() / 1000) + (state ? state.progress.xp : 0);
    return pool[Math.abs(seed) % pool.length];
  }

  function focusOpen(opts) {
    var f = focusEnsure();
    opts = opts || {};
    if (opts.taskId !== undefined) {
      f.taskId = opts.taskId || null;
      f.taskTitle = opts.taskTitle || '';
    }
    ui.focus = f;
    Sound.play('open');
    if (ui.modal && ui.modal.type === 'focus') renderModal();
    else openModal('focus', {});
    if (f.running) focusStartTicker();
  }

  function focusStartTicker() {
    if (focusTimer) return;
    focusTimer = setInterval(focusTick, 250);
  }

  function focusStopTicker() {
    if (focusTimer) { clearInterval(focusTimer); focusTimer = null; }
  }

  function focusTick() {
    var f = ui.focus;
    if (!f || !f.running) { focusStopTicker(); return; }
    var rem = focusRemainSec(f);
    if (rem <= 0) { focusComplete(); return; }
    if (rem !== f.remaining) {
      f.remaining = rem;
      focusPaint();
    }
  }

  function focusPaint() {
    var f = ui.focus;
    if (!f) return;
    var rem = focusRemainSec(f);
    var timeEl = $('#focus-time');
    if (timeEl) timeEl.textContent = focusClock(rem);
    var ring = $('#focus-ring');
    if (ring) {
      var C = 2 * Math.PI * 54;
      var ratio = f.duration ? clamp(rem / f.duration, 0, 1) : 0;
      ring.setAttribute('stroke-dasharray', C.toFixed(1) + ' ' + C.toFixed(1));
      ring.setAttribute('stroke-dashoffset', (C * (1 - ratio)).toFixed(1));
    }
    var label = $('#focus-state');
    if (label) label.textContent = focusStateLabel(f);
    var wrap = $('.focus');
    if (wrap) {
      wrap.setAttribute('data-status', f.status);
      wrap.classList.toggle('is-break', f.kind === 'break');
    }
    var btn = $('#focus-toggle');
    if (btn) {
      var txt = f.running ? '일시정지' : (f.status === 'done' ? '다시 시작' : (rem < f.duration ? '이어서' : '시작'));
      var span = $('#focus-toggle-label');
      if (span) span.textContent = txt;
      btn.setAttribute('aria-label', (f.kind === 'break' ? '휴식' : '집중') + ' 타이머 ' + txt);
      btn.classList.toggle('is-running', !!f.running);
    }
    var linkTime = $('#focus-link-time');
    if (linkTime) linkTime.textContent = focusClock(rem);
    var linkTitle = $('#focus-link-title');
    if (linkTitle) linkTitle.textContent = '오늘의 집중' + (f.running ? ' · 진행 중' : '');
    var linkSub = $('#focus-link-sub');
    if (linkSub) linkSub.textContent = focusLinkSub(f, rem);
    var linkToday = $('.focus-link__today');
    if (linkToday) {
      var ft = L.focusLogToday(state);
      linkToday.textContent = '오늘 ' + num(ft.count) + '회 · ' + num(ft.minutes) + '분';
    }
  }

  function focusLinkSub(f, rem) {
    if (f.status === 'done') return f.doneKind === 'break' ? '휴식 마쳤어요 · 다시 집중해 볼까요?' : '집중 완료 · 다음 집중도 준비됐어요';
    if (f.running) return (f.kind === 'break' ? '쉬는 중 · ' : '집중 중 · ') + focusClock(rem) + ' 남음';
    if (f.status === 'paused') return '잠깐 멈춤 · ' + focusClock(rem) + ' 남음';
    var p = focusPresetOf(f);
    return p.label + ' · ' + (L.focusDone(state) ? '오늘 집중 보너스 받음' : '오늘 첫 집중 +' + ND.REWARDS.focus.xp + ' XP');
  }

  function focusLinkHtml() {
    var f = focusEnsure();
    var rem = focusRemainSec(f);
    var ft = L.focusLogToday(state);
    var todayLine = ft.count
      ? '<span class="focus-link__today">오늘 ' + num(ft.count) + '회 · ' + num(ft.minutes) + '분</span>'
      : '';
    return '<button class="focus-link" id="focus-link" type="button" data-act="focus-open">' +
      '<span class="focus-link__icon" aria-hidden="true">' + icon('bolt') + '</span>' +
      '<span class="focus-link__body">' +
      '<span class="focus-link__title" id="focus-link-title">오늘의 집중' + (f.running ? ' · 진행 중' : '') + '</span>' +
      '<span class="focus-link__sub" id="focus-link-sub">' + esc(focusLinkSub(f, rem)) + '</span>' +
      todayLine + '</span>' +
      '<span class="focus-link__time" id="focus-link-time">' + focusClock(rem) + '</span>' +
      '</button>';
  }

  function focusStart() {
    var f = focusEnsure();
    var p = focusPresetOf(f);
    f.kind = p.kind;
    if (!f.duration) f.duration = p.min * 60;
    if (!f.remaining || f.remaining <= 0) f.remaining = f.duration;
    f.endsAt = Date.now() + f.remaining * 1000;
    f.running = true;
    f.status = 'running';
    Sound.unlock();
    Sound.play('focus');
    focusStartTicker();
    focusPaint();
  }

  function focusPause() {
    var f = focusEnsure();
    f.remaining = focusRemainSec(f);
    f.running = false;
    f.endsAt = 0;
    f.status = 'paused';
    focusStopTicker();
    Sound.play('tap');
    focusPaint();
  }

  function focusReset(silent) {
    var f = focusEnsure();
    var p = focusPresetOf(f);
    f.kind = p.kind;
    f.duration = p.min * 60;
    f.remaining = f.duration;
    f.running = false;
    f.endsAt = 0;
    f.status = 'idle';
    f.award = null;
    f.doneKind = null;
    f.completedAt = null;
    focusStopTicker();
    if (!silent) Sound.play('tap');
    if (ui.modal && ui.modal.type === 'focus') renderModal();
    focusPaint();
  }

  function focusSetPreset(id) {
    var f = focusEnsure();
    if (!ND.focusPresetById(id)) return;
    f.presetId = id;
    focusReset(true);
    Sound.play('tap');
  }

  function focusToggle() {
    var f = focusEnsure();
    if (f.running) { focusPause(); return; }
    if (f.status === 'done') focusReset(true);
    focusStart();
  }

  function focusComplete() {
    var f = focusEnsure();
    if (!f.running) return;
    f.remaining = 0;
    f.running = false;
    f.endsAt = 0;
    f.status = 'done';
    f.doneKind = f.kind;
    f.completedAt = new Date().toISOString();
    focusStopTicker();

    var mine = f.kind !== 'break';
    var p = focusPresetOf(f);

    /* 1.17.0 집중 기록 — 완료한 집중 세션만 남깁니다(휴식·중간 초기화는 기록하지 않음) */
    var logRes = null;
    if (mine) {
      var logTitle = f.taskTitle || '';
      if (f.taskId && !logTitle) {
        var tv = findTaskView(f.taskId);
        if (tv) logTitle = tv.title;
      }
      logRes = L.addFocusLog(state, {
        date: L.todayKey(), at: f.completedAt,
        taskId: f.taskId || null, taskTitle: logTitle,
        minutes: Math.max(1, Math.round((f.duration || p.min * 60) / 60)),
        kind: 'focus'
      });
    }

    var bonus = mine ? L.focusBonus(state) : null;
    f.award = bonus ? { xp: bonus.xp, points: bonus.points } : null;

    Sound.play(mine ? 'focusend' : 'breakend');
    if (bonus) {
      toast('첫 집중 완료! +' + bonus.xp + ' XP' + (bonus.points ? ' · 별 ' + bonus.points + '개' : '') +
        (logRes ? ' · 집중 ' + logRes.entry.minutes + '분을 기록했어요 · 오늘 ' + logRes.todayCount + '회' : ''), { tone: 'good', icon: '✨', duration: 3600 });
    } else if (mine) {
      toast(p.min + '분 집중 완료! ' + (L.focusDone(state) ? '오늘 첫 집중 보너스는 이미 받았어요' : '') +
        (logRes ? ' · 오늘 ' + logRes.todayCount + '회 · ' + logRes.todayMinutes + '분' : ''), { tone: 'good', icon: '⏱️', duration: 3200 });
    } else {
      toast('휴식 완료! ' + p.min + '분 잘 쉬었어요', { tone: 'good', icon: '🌿', duration: 3000 });
    }

    if (mine) setPose('celebrate', 2200);

    commit({ scroll: 'keep' });
    if (ui.modal && ui.modal.type === 'focus') renderModal();
    focusPaint();

    /* 화면을 다시 그린 뒤에 축하 표시를 올려야 말풍선·별가루가 지워지지 않습니다 */
    if (ui.tab === 'home') {
      if ($('.hero__bubble')) cheerBubble(focusCheerLine(f));
      sparkleBurst();
      if (bonus) floatGain('+' + bonus.xp + ' XP');
    }
    burstConfetti(mine ? 18 : 10);
    if (bonus && bonus.levelUp && bonus.newLevels && bonus.newLevels.length) {
      setTimeout(function () { showLevelUp({ level: bonus.newLevels[bonus.newLevels.length - 1].level }); }, 320);
    }
  }

  function modalFocus() {
    var f = focusEnsure();
    var p = focusPresetOf(f);
    var rem = focusRemainSec(f);
    var C = 2 * Math.PI * 54;
    var ratio = f.duration ? clamp(rem / f.duration, 0, 1) : 0;
    var tasks = L.tasksForDate(state, L.todayKey());
    var hasTask = false;
    var options = '<option value="">선택 안 함</option>' + tasks.map(function (t) {
      if (t.id === f.taskId) hasTask = true;
      return '<option value="' + esc(t.id) + '"' + (t.id === f.taskId ? ' selected' : '') + '>' +
        ND.categoryById(t.category).icon + ' ' + esc(t.title) + (t.done ? ' (완료)' : '') + '</option>';
    }).join('');
    if (f.taskId && !hasTask) f.taskTitle = f.taskTitle || '';
    var taskName = f.taskId ? (f.taskTitle || '고른 할 일') : '';

    var doneChip = '';
    if (f.status === 'done') {
      doneChip = '<div class="focus__done">' +
        '<span class="focus__done-emoji" aria-hidden="true">' + (f.doneKind === 'break' ? '🌿' : '🎉') + '</span>' +
        '<span>' + (f.doneKind === 'break' ? '휴식 끝! 다시 집중해 볼까요?' : (f.award ? '집중 완료! +' + f.award.xp + ' XP 보너스' : '집중 완료! 오늘 보너스는 이미 받았어요')) + '</span></div>';
    }

    /* 1.17.0 오늘 기록 합계 — 기록이 있을 때만 한 줄 */
    var ft = L.focusLogToday(state);
    var todayRow = ft.count
      ? '<div class="focus__today"><span class="focus__today-label">오늘 기록</span>' +
        '<span class="focus__today-value">' + num(ft.count) + '회 · ' + num(ft.minutes) + '분</span></div>'
      : '';

    var body = '<div class="focus" data-status="' + f.status + (f.kind === 'break' ? ' is-break' : '') + '">' +
      '<div class="seg focus__segs">' + ND.FOCUS_PRESETS.map(function (x) {
        return '<button class="seg__btn' + (x.id === f.presetId ? ' is-active' : '') + '" type="button" data-act="focus-preset" data-preset="' + x.id + '" aria-pressed="' + (x.id === f.presetId) + '">' + esc(x.label) + '</button>';
      }).join('') + '</div>' +
      '<div class="focus__stage">' +
      '<svg class="focus__ring" viewBox="0 0 128 128" role="img" aria-label="남은 시간 ' + focusClock(rem) + '">' +
      '<circle class="focus__ring-bg" cx="64" cy="64" r="54" fill="none" stroke-width="9"/>' +
      '<circle id="focus-ring" class="focus__ring-fill" cx="64" cy="64" r="54" fill="none" stroke-width="9" stroke-linecap="round"' +
      ' stroke-dasharray="' + C.toFixed(1) + ' ' + C.toFixed(1) + '" stroke-dashoffset="' + (C * (1 - ratio)).toFixed(1) + '"/>' +
      '</svg>' +
      '<div class="focus__center">' +
      '<div class="focus__time" id="focus-time">' + focusClock(rem) + '</div>' +
      '<div class="focus__state" id="focus-state">' + focusStateLabel(f) + '</div>' +
      '</div></div>' +
      '<div class="focus__taskbox">' +
      '<label class="field__label" for="focus-task">무엇에 집중할까요? <span class="muted">(선택)</span></label>' +
      '<select class="select" id="focus-task">' + options + '</select>' +
      '<div class="focus__taskname" id="focus-taskname">' + esc(taskName || '할 일을 고르면 함께 보여 드려요') + '</div>' +
      '</div>' +
      todayRow +
      doneChip +
      '<div class="focus__btns">' +
      '<button class="btn btn--primary' + (f.running ? ' is-running' : '') + '" id="focus-toggle" type="button" data-act="focus-toggle" aria-label="' + (f.kind === 'break' ? '휴식' : '집중') + ' 타이머 ' + (f.running ? '일시정지' : '시작') + '">' + icon('bolt', 'ic--sm') + '<span id="focus-toggle-label">' + (f.running ? '일시정지' : (f.status === 'done' ? '다시 시작' : (rem < f.duration ? '이어서' : '시작'))) + '</span></button>' +
      '<button class="btn btn--ghost" type="button" data-act="focus-reset">초기화</button>' +
      '</div>' +
      '<p class="focus__hint">' + (f.kind === 'break'
        ? '잠깐 쉬어 가는 시간이에요. 휴식에는 경험치가 없어요.'
        : '집중을 마치면 축하 말풍선·효과음과 함께 <b>하루 첫 집중 +' + ND.REWARDS.focus.xp + ' XP</b>를 드려요.') +
      '</p>' +
      '</div>';

    return modalShell({ title: '오늘의 집중', sub: esc(p.label) + ' · 뽀모도로', body: body });
  }

  /* ── 설정 */
  function modalSettings() {
    var perm = notifPermission();
    var permText = perm === 'granted' ? '허용됨' : perm === 'denied' ? '차단됨 (브라우저 설정에서 허용)' : perm === 'unsupported' ? '이 브라우저는 지원하지 않아요' : '아직 허용하지 않음';
    var ownedThemes = ND.SHOP.filter(function (it) { return it.cat === 'theme' && L.owns(state, it.id); });
    var storageKB = St.sizeKB();
    var installBtn = deferredPrompt
      ? '<button class="btn btn--soft btn--sm" type="button" data-act="install-app">설치</button>'
      : '<button class="btn btn--ghost btn--sm" type="button" data-act="install-help">방법 보기</button>';

    var body = '<div class="setting-group">' +
      '<div class="setting-group__title">모양</div>' +
      '<div class="field"><span class="field__label">화면 모드</span><div class="seg">' +
      [['light', '라이트', 'sun'], ['dark', '다크', 'moon'], ['system', '시스템', 'monitor']].map(function (m) {
        return '<button class="seg__btn' + (state.settings.mode === m[0] ? ' is-active' : '') + '" type="button" data-act="set-mode" data-value="' + m[0] + '">' + icon(m[2], 'ic--sm') + m[1] + '</button>';
      }).join('') + '</div></div>' +
      '<div class="field mt-12"><span class="field__label">글자 크기</span><div class="seg seg--font">' +
      [['normal', '보통'], ['large', '크게']].map(function (f) {
        var on = St.getFontPref() === f[0];
        return '<button class="seg__btn' + (on ? ' is-active' : '') + '" type="button" data-act="set-font" data-value="' + f[0] + '" aria-pressed="' + on + '">' + f[1] + '</button>';
      }).join('') + '</div><span class="field__hint">고르는 즉시 본문·시트·카드·버튼 글자가 바뀌고, 다음에 열어도 그대로 유지돼요.</span></div>' +
      '<div class="field mt-12"><span class="field__label">컬러 테마</span><div class="swatch-row">' + ownedThemes.map(function (it) {
        var pal = ND.PALETTES[it.themeId];
        return '<button class="swatch' + (state.settings.accent === it.themeId ? ' is-active' : '') + '" type="button" data-act="theme-set" data-id="' + it.id + '" style="background:' + pal.light.brand + '" aria-label="' + esc(it.name) + '"></button>';
      }).join('') + '<button class="swatch" type="button" data-act="shop-open" style="background:var(--surface-3);color:var(--text-mute);font-weight:800" aria-label="테마 상점">+</button></div></div>' +
      '<div class="field mt-12"><span class="field__label">애니메이션</span><div class="seg">' +
      '<button class="seg__btn' + (state.settings.animations !== 'reduced' ? ' is-active' : '') + '" type="button" data-act="set-anim" data-value="full">전체</button>' +
      '<button class="seg__btn' + (state.settings.animations === 'reduced' ? ' is-active' : '') + '" type="button" data-act="set-anim" data-value="reduced">감소</button>' +
      '</div><span class="field__hint">기기가 불편하면 애니메이션을 줄일 수 있어요.</span></div>' +
      '</div>';

    body += '<div class="setting-group"><div class="setting-group__title">알림과 소리</div>' +
      '<div class="setting-row"><div><div class="setting-row__label">효과음</div><div class="setting-row__desc">완료·레벨업·구매 소리</div></div>' +
      '<button class="switch' + (state.settings.sound ? ' is-on' : '') + '" type="button" data-act="toggle-sound" role="switch" aria-checked="' + state.settings.sound + '" aria-label="효과음"></button></div>' +
      '<div class="setting-row"><div><div class="setting-row__label">시간 알림</div><div class="setting-row__desc">' + esc(permText) + '</div></div>' +
      '<button class="switch' + (state.settings.notifications ? ' is-on' : '') + '" type="button" data-act="toggle-notify" role="switch" aria-checked="' + state.settings.notifications + '" aria-label="시간 알림"></button></div>' +
      '<p class="field__hint mt-8">웹 앱은 앱이 열려 있을 때만 정시 알림을 확인해요. 홈 화면에 추가하면 더 편하게 쓸 수 있어요.</p>' +
      '<div class="btn-row mt-8"><button class="btn btn--ghost btn--sm" type="button" data-act="notify-test">알림 미리보기</button>' +
      '<button class="btn btn--ghost btn--sm" type="button" data-act="notify-refresh">권한 확인</button></div>' +
      '</div>';

    body += '<div class="setting-group"><div class="setting-group__title">캐릭터</div>' +
      '<div class="setting-row setting-row--tap" data-act="char-pick-open"><div><div class="setting-row__label">캐릭터 변경</div>' +
      '<div class="setting-row__desc">' + esc(ND.characterById(state.profile.characterId).species) + ' · ' + esc(state.profile.characterName) + '</div></div>' + icon('right') + '</div>' +
      '<div class="setting-row setting-row--tap" data-act="profile-open"><div><div class="setting-row__label">이름 바꾸기</div>' +
      '<div class="setting-row__desc">' + (state.profile.nickname ? '호칭: ' + esc(state.profile.nickname) : '호칭을 정하면 인사말이 바뀌어요') + '</div></div>' + icon('right') + '</div>' +
      '</div>';

    body += '<div class="setting-group"><div class="setting-group__title">연말 시즌</div>' +
      '<div class="setting-row setting-row--tap" data-act="review-open"><div><div class="setting-row__label">' + ND.SEASON.reviewYear + ' 돌아보기</div>' +
      '<div class="setting-row__desc">한 해의 완료·습관·기분·일기를 모아 봐요</div></div>' + icon('right') + '</div>' +
      '<div class="setting-row setting-row--tap" data-act="goals-open"><div><div class="setting-row__label">' + ND.SEASON.goalYear + ' 목표</div>' +
      '<div class="setting-row__desc">' + (state.goals && state.goals.length ? state.goals.length + '개 세웠어요' : '새해 목표를 최대 ' + ND.GOAL_LIMIT + '개까지') + '</div></div>' + icon('right') + '</div>' +
      '</div>';

    var bmeta = St.getBackupMeta();
    var lastBackupAt = bmeta ? fmtBackupTime(bmeta.lastBackupAt) : '';
    var lastBackupText = lastBackupAt ? '마지막 백업 · ' + lastBackupAt : '아직 백업한 적 없어요';
    /* 1.24.0: 복원·초기화 직전 스냅샷이 있으면 되돌리기 줄, 없으면 안내 줄 */
    var snapInfo = St.getSnapshotInfo();
    var snapRow = '';
    if (snapInfo) {
      var snapAt = fmtBackupTime(snapInfo.at);
      var ss = snapInfo.summary || {};
      snapRow = '<div class="setting-row setting-row--tap" data-act="snapshot-open" id="snapshot-row">' +
        '<div><div class="setting-row__label">직전 기록으로 되돌리기</div>' +
        '<div class="setting-row__desc" id="snapshot-desc">' + (snapAt ? snapAt + ' · ' : '') + '할 일 ' + (ss.tasks || 0) + '개 · 습관 ' + (ss.habits || 0) + '개 · Lv.' + (ss.level || 1) + '</div>' +
        '<div class="backup-last" id="snapshot-summary">별 ' + num(ss.points || 0) + '개 · 백업 복원·초기화 직전에 보관한 기록</div></div>' + icon('refresh') + '</div>';
    } else {
      snapRow = '<div class="setting-row" id="snapshot-none"><div><div class="setting-row__label">직전 기록으로 되돌리기</div>' +
        '<div class="setting-row__desc">되돌릴 기록이 없어요. 백업을 복원하거나 기록을 초기화하면 그 전 기록이 여기에 보관돼요.</div></div></div>';
    }
    body += '<div class="setting-group"><div class="setting-group__title">데이터</div>' +
      '<div class="setting-row setting-row--tap" data-act="data-export"><div><div class="setting-row__label">백업 내보내기</div>' +
      '<div class="setting-row__desc">JSON 파일로 저장 (할 일·습관·기록·꾸미기 포함)</div>' +
      '<div class="backup-last" id="backup-last">' + lastBackupText + '</div></div>' + icon('download') + '</div>' +
      '<div class="setting-row setting-row--tap" data-act="data-import"><div><div class="setting-row__label">백업 불러오기</div>' +
      '<div class="setting-row__desc">복원 전에 데이터를 검사하고 기존 데이터를 보관해요</div></div>' + icon('upload') + '</div>' +
      snapRow +
      '<div class="setting-row"><div><div class="setting-row__label">저장 공간</div><div class="setting-row__desc">약 ' + storageKB + 'KB 사용 중 · ' + (St.memoryOnly ? '임시 저장 모드' : '이 기기에 저장됨') + '</div></div></div>' +
      '<div class="setting-row setting-row--tap" data-act="data-reset"><div><div class="setting-row__label" style="color:var(--danger)">기록 초기화</div>' +
      '<div class="setting-row__desc">삭제 범위를 직접 고를 수 있어요</div></div>' + icon('trash') + '</div>' +
      '</div>';

    body += '<div class="setting-group"><div class="setting-group__title">앱</div>' +
      '<div class="setting-row"><div><div class="setting-row__label">홈 화면에 추가</div><div class="setting-row__desc">앱처럼 전체 화면으로 열 수 있어요</div></div>' + installBtn + '</div>' +
      '<div class="setting-row setting-row--tap" data-act="info-open"><div><div class="setting-row__label">앱 정보</div>' +
      '<div class="setting-row__desc">버전 ' + ND.APP.version + ' · 오프라인 사용 가능</div></div>' + icon('info') + '</div>' +
      '<div class="setting-row setting-row--tap" data-act="privacy-open"><div><div class="setting-row__label">개인정보 안내</div>' +
      '<div class="setting-row__desc">기록은 이 기기 안에만 저장돼요</div></div>' + icon('lock') + '</div>' +
      '</div>';

    return modalShell({ title: '설정', body: body });
  }

  /* ── 오늘의 달성 공유 카드 */
  function openShare() {
    if (!ND.ShareCard) {
      toast('공유 카드를 불러오지 못했어요.', { tone: 'danger', icon: '⚠️' });
      return;
    }
    Sound.play('open');
    ui.share = { status: 'loading', dataUrl: '', bytes: 0, blob: null };
    ui.shareToken = (ui.shareToken || 0) + 1;
    var token = ui.shareToken;
    openModal('share', {});
    ND.ShareCard.png(state).then(function (info) {
      if (token !== ui.shareToken || !ui.modal || ui.modal.type !== 'share') return;
      ui.share = { status: 'ready', dataUrl: info.dataUrl, bytes: info.bytes, blob: info.blob, w: info.width, h: info.height };
      renderModal();
    }).catch(function (err) {
      if (token !== ui.shareToken || !ui.modal || ui.modal.type !== 'share') return;
      ui.share = { status: 'error', error: (err && err.message) || '카드를 만들지 못했어요.', dataUrl: '', bytes: 0 };
      renderModal();
    });
  }

  function modalShare() {
    var sh = ui.share || { status: 'loading' };
    var s = ND.ShareCard ? ND.ShareCard.stats(state) : null;
    var body = '';

    if (sh.status === 'ready' && sh.dataUrl) {
      body += '<div class="share-preview"><img src="' + sh.dataUrl + '" alt="오늘의 달성 공유 카드 미리보기" width="1080" height="1440"></div>';
      body += '<div class="share-chips">' + [
        icon('check', 'ic--sm') + ' 할 일 ' + s.done + '/' + s.total,
        '🌿 습관 ' + s.habitsDone + '/' + s.habitsTotal,
        s.moodLabel ? s.moodEmoji + ' ' + s.moodLabel : '🙂 기분 미기록',
        '🐾 ' + esc(s.characterName) + ' Lv.' + s.level,
        '🎯 ' + s.goalYear + ' 목표 ' + s.goals.length + '개'
      ].map(function (x) { return '<span class="share-chip">' + x + '</span>'; }).join('') + '</div>';
      body += '<p class="field__hint mt-8">1080×1440 PNG · ' + Math.round((sh.bytes || 0) / 1024) + 'KB · 오늘 기록으로 만든 카드예요. 저장한 뒤 사진처럼 올리거나 보낼 수 있어요.</p>' +
        '<p class="field__hint">폰에서는 저장 버튼이 안 보이면 이미지를 길게 눌러 이미지 저장을 골라 주세요.</p>';
    } else if (sh.status === 'error') {
      body += '<div class="empty"><span class="empty__icon">🖼️</span><span class="empty__title">카드를 만들지 못했어요</span>' +
        '<span class="empty__desc">' + esc(sh.error) + '</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="share-open">다시 만들기</button></div>';
    } else {
      body += '<div class="share-loading" role="status"><span class="share-loading__ring" aria-hidden="true"></span>' +
        '<span class="strong">오늘의 달성 카드를 만드는 중…</span><span class="muted text-sm">잠시만 기다려 주세요.</span></div>';
    }

    var foot = '';
    if (sh.status === 'ready') {
      foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>' +
        (ND.ShareCard && ND.ShareCard.canSystemShare() ? '<button class="btn btn--soft" type="button" data-act="share-system">공유</button>' : '') +
        '<button class="btn btn--primary" type="button" data-act="share-save">PNG 저장</button>';
    } else {
      foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">닫기</button>';
    }

    return modalShell({
      title: '오늘의 달성 공유 카드',
      sub: '오늘 기록을 한 장으로 모았어요',
      body: body,
      foot: foot
    });
  }

  /* ── 상점 */
  function modalShop() {
    var group = ui.shopGroup;
    var cats = ND.SHOP_CATS.filter(function (c) {
      var g = null;
      ND.SHOP_GROUPS.forEach(function (gg) { if (gg.id === group) g = gg; });
      return g && g.cats.indexOf(c.id) >= 0;
    });
    if (!cats.some(function (c) { return c.id === ui.shopCat; })) ui.shopCat = cats.length ? cats[0].id : 'hat';
    var allNew = ND.SHOP.filter(function (it) { return it.isNew; });
    if (!allNew.length) ui.shopNewOnly = false;
    var base = ui.shopNewOnly ? allNew : ND.itemsByCat(ui.shopCat);
    var ownedInBase = base.filter(function (it) { return L.owns(state, it.id); });
    var unownedInBase = base.filter(function (it) { return !L.owns(state, it.id); });
    var items = ui.shopOwn === 'owned' ? ownedInBase : (ui.shopOwn === 'unowned' ? unownedInBase : base);
    var lv = ND.levelInfo(state.progress.xp).level;
    var catLabel = '';
    ND.SHOP_CATS.forEach(function (c) { if (c.id === ui.shopCat) catLabel = c.label; });

    var body = '<div class="points-bar"><span>' + icon('star', 'ic--sm ic--fill') + ' 별 포인트 ' + num(state.progress.points) + '개</span>' +
      '<span>Lv.' + lv + '</span></div>' +
      '<div class="shop-bar">' +
      '<button class="shop-new-toggle' + (ui.shopNewOnly ? ' is-active' : '') + '" type="button" data-act="shop-new-toggle" aria-pressed="' + (ui.shopNewOnly ? 'true' : 'false') + '">✨ 새 아이템 ' + allNew.length + '종</button>' +
      '<span class="shop-bar__count">' + (ui.shopNewOnly ? '새 아이템' : catLabel) + ' ' + items.length + '종 보기 · 내 보유 ' + ownedInBase.length + '종</span></div>' +
      '<div class="shop-tabs">' + ND.SHOP_GROUPS.map(function (g) {
        return '<button class="seg__btn' + (!ui.shopNewOnly && group === g.id ? ' is-active' : '') + '" type="button" data-act="shop-group" data-value="' + g.id + '">' + g.label + '</button>';
      }).join('') + '</div>' +
      '<div class="shop-cats"' + (ui.shopNewOnly ? ' hidden' : '') + '>' + cats.map(function (c) {
        return '<button class="shop-cat' + (!ui.shopNewOnly && ui.shopCat === c.id ? ' is-active' : '') + '" type="button" data-act="shop-cat" data-value="' + c.id + '">' + c.label + '</button>';
      }).join('') + '</div>' +
      '<div class="filter-row filter-row--tight">' +
      '<button class="opt' + (ui.shopOwn === 'all' ? ' is-active' : '') + '" type="button" data-act="shop-own" data-value="all">전체 ' + base.length + '</button>' +
      '<button class="opt' + (ui.shopOwn === 'owned' ? ' is-active' : '') + '" type="button" data-act="shop-own" data-value="owned">보유 중 ' + ownedInBase.length + '</button>' +
      '<button class="opt' + (ui.shopOwn === 'unowned' ? ' is-active' : '') + '" type="button" data-act="shop-own" data-value="unowned">미보유 ' + unownedInBase.length + '</button>' +
      '</div>';

    if (!items.length) {
      body += '<div class="empty"><span class="empty__icon">🛍️</span><span class="empty__title">' +
        (ui.shopOwn === 'owned' ? '아직 보유한 아이템이 없어요' : ui.shopOwn === 'unowned' ? '이 카테고리를 다 모았어요' : '아이템이 없어요') +
        '</span><span class="empty__desc">필터를 바꾸거나 다른 카테고리를 살펴 보세요.</span>' +
        '<button class="btn btn--soft btn--sm" type="button" data-act="shop-own" data-value="all">전체 보기</button></div>';
    }

    body += '<div class="shop-grid">' + items.map(function (it) {
      var st = shopItemState(it);
      var stateText = st.equipped ? '사용 중' : st.owned ? '보유' : '구매 가능';
      var action = '';
      if (!st.owned && st.locked) {
        action = '<button class="btn btn--ghost btn--sm" type="button" disabled>' + icon('lock', 'ic--sm') + 'Lv.' + it.unlockLevel + '</button>';
      } else if (!st.owned) {
        action = '<button class="btn btn--primary btn--sm" type="button" data-act="shop-buy" data-id="' + it.id + '">구매</button>';
      } else if (it.cat === 'theme') {
        action = st.equipped
          ? '<button class="btn btn--soft btn--sm" type="button" disabled>사용 중</button>'
          : '<button class="btn btn--soft btn--sm" type="button" data-act="theme-set" data-id="' + it.id + '">적용</button>';
      } else if (['hat', 'glasses', 'top', 'accessory'].indexOf(it.cat) >= 0) {
        action = st.equipped
          ? '<button class="btn btn--soft btn--sm" type="button" data-act="wear-clear" data-slot="' + it.slot + '">해제</button>'
          : '<button class="btn btn--soft btn--sm" type="button" data-act="wear-set" data-id="' + it.id + '">입기</button>';
      } else {
        action = st.equipped
          ? '<button class="btn btn--soft btn--sm" type="button" data-act="room-clear" data-slot="' + it.slot + '">비우기</button>'
          : '<button class="btn btn--soft btn--sm" type="button" data-act="room-place" data-id="' + it.id + '">놓기</button>';
      }
      return '<div class="shop-item' + (st.owned ? ' is-owned' : '') + (st.locked && !st.owned ? ' is-locked' : '') + '">' +
        (it.isNew && !st.owned ? '<span class="shop-item__badge">NEW</span>' : '') +
        '<div class="shop-item__art">' + A.itemPreview(it, state) + '</div>' +
        '<div class="shop-item__name">' + esc(it.name) + '</div>' +
        '<div class="shop-item__desc">' + esc(it.desc || '') + '</div>' +
        '<div class="shop-item__foot">' +
        (st.owned ? '<span class="pill">' + stateText + '</span>' : '<span class="shop-price">' + icon('star', 'ic--sm ic--fill') + num(it.price) + '</span>') +
        action + '</div></div>';
    }).join('') + '</div>';

    return modalShell({
      title: '상점',
      sub: '별 포인트로 꾸미기 아이템을 구매해요',
      body: body
    });
  }

  function shopItemState(item) {
    var owned = L.owns(state, item.id);
    var lv = ND.levelInfo(state.progress.xp).level;
    var equipped = false;
    if (item.cat === 'theme') equipped = state.settings.accent === item.themeId;
    else if (['hat', 'glasses', 'top', 'accessory'].indexOf(item.cat) >= 0) equipped = state.inventory.equipped[item.slot] === item.id;
    else equipped = state.inventory.room[item.slot] === item.id;
    return { owned: owned, locked: item.unlockLevel > lv, equipped: equipped };
  }

  /* ── 업적 */
  function modalAchievements() {
    var list = L.achievementList(state);
    var done = list.filter(function (a) { return a.unlocked; }).length;
    var body = '<p class="muted text-sm" style="margin-bottom:10px">' + done + ' / ' + list.length + ' 개 달성</p>' +
      '<div class="wr-badges wr-badges--modal">' + L.streakBadges(state).map(function (b) {
        return '<div class="wr-badge' + (b.unlocked ? ' is-on' : '') + '">' +
          '<span class="wr-badge__icon">' + (b.unlocked ? b.icon : '🔒') + '</span>' +
          '<span class="wr-badge__name">' + b.days + '일 연속</span>' +
          '<span class="wr-badge__pts">+' + b.points + ' 별</span></div>';
      }).join('') + '</div>' +
      '<p class="muted text-sm" style="margin:6px 0 12px">연속 달성 배지는 3·7·14·30일마다 한 번씩 열려요.</p>' +
      '<div class="ach-list">' + list.map(function (a) {
        return '<div class="ach-row' + (a.unlocked ? '' : ' is-locked') + '">' +
          '<span class="ach-row__icon">' + a.def.icon + '</span>' +
          '<div><div class="ach-row__name">' + esc(a.def.name) + '</div>' +
          '<div class="ach-row__desc">' + esc(a.def.desc) + '</div></div>' +
          '<span class="ach-row__state">' + (a.unlocked ? (a.at ? shortDate(L.keyOf(new Date(a.at))) : '달성') : '미달성') + '</span>' +
          '</div>';
      }).join('') + '</div>';
    L.markAchievementsSeen(state);
    save();
    return modalShell({ title: '업적', sub: '조건을 채우면 자동으로 달성돼요', body: body });
  }

  /* ── 캐릭터 선택 */
  function modalCharPick() {
    var sel = ui.onboardChar || state.profile.characterId;
    var nameVal = ui.onboardName !== '' ? ui.onboardName : (state.profile.characterName || ND.characterById(sel).defaultName);
    var body = '<div class="pick-grid">' + ND.CHARACTERS.map(function (ch) {
      var on = sel === ch.id;
      return '<button class="pick-card' + (on ? ' is-active' : '') + '" type="button" data-act="char-pick" data-id="' + ch.id + '">' +
        '<span class="pick-card__art">' + A.portraitSvg(ch.id, { expression: 'happy', pose: 'idle', motif: false }) + '</span>' +
        '<span class="pick-card__name">' + esc(ch.species) + '</span>' +
        '<span class="pick-card__meta">' + esc(ch.personality) + '</span></button>';
    }).join('') + '</div>' +
      '<div class="field mt-16"><label class="field__label" for="c-name">이름</label>' +
      '<input class="input" id="c-name" type="text" data-field="charName" data-autofocus value="' + esc(nameVal) + '" maxlength="16" placeholder="' + esc(ND.characterById(sel).defaultName) + '">' +
      '<span class="field__hint">이름은 언제든 바꿀 수 있어요.</span></div>' +
      '<p class="field__hint mt-8">캐릭터를 바꿔도 레벨·경험치·구매 내역은 그대로 이어져요.</p>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="char-pick-confirm">' + (state.onboarded ? '변경' : '시작하기') + '</button>';
    return modalShell({ title: '캐릭터 선택', sub: '함께 지낼 친구를 골라 주세요', body: body, foot: foot });
  }

  /* ── 확인 */
  function askConfirm(opts) {
    ui.returnTo = ui.modal;
    ui.modal = { type: 'confirm', data: opts };
    ui.focusPending = false;
    renderModal();
    document.body.style.overflow = 'hidden';
  }

  function modalConfirm() {
    var d = ui.modal.data;
    var body = '<p class="text-sm text-soft" style="line-height:1.65">' + esc(d.desc || '') + '</p>' +
      (d.list ? '<ul style="margin-top:10px;display:grid;gap:6px">' + d.list.map(function (l) {
        return '<li class="text-sm text-mute">· ' + esc(l) + '</li>';
      }).join('') + '</ul>' : '');
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn ' + (d.danger ? 'btn--danger' : 'btn--primary') + '" type="button" data-act="confirm-ok">' + esc(d.okLabel || '확인') + '</button>';
    return modalShell({ title: esc(d.title || '확인'), body: body, foot: foot, center: true });
  }

  /* ── 백업/복원 (1.23.0: 미리보기 확인 시트 → 「덮어쓰기」/「취소」) ── */
  function modalImport() {
    var res = ui.pendingImport;
    var body = '';
    var foot = '';
    var title = '백업 불러오기';
    var sub = '';
    if (!res) {
      body = '<p class="text-sm text-soft">NOAH Daily에서 내보낸 JSON 파일을 선택해 주세요.</p>' +
        '<p class="field__hint mt-8">파일을 고르면 바로 덮어쓰지 않고, 파일 안에 담긴 내용을 먼저 보여 드려요.</p>' +
        '<button class="btn btn--soft btn--block mt-12" type="button" data-act="data-import-pick" data-autofocus>파일 선택</button>';
      foot = '<button class="btn btn--ghost btn--block" type="button" data-act="modal-close">닫기</button>';
    } else if (!res.ok) {
      body = '<div class="import-preview import-preview--error" id="import-error">' +
        (res.fileName ? '<p class="import-preview__file">' + icon('note', 'ic--sm') + ' ' + esc(res.fileName) + '</p>' : '') +
        '<p class="import-preview__error-title">이 파일은 복원할 수 없어요.</p>' +
        '<ul class="import-preview__errors">' + (res.errors || []).map(function (er) { return '<li>' + esc(er) + '</li>'; }).join('') + '</ul>' +
        '<p class="import-preview__safe">기존 데이터는 그대로 두었어요. 다른 파일을 골라 다시 시도해 주세요.</p>' +
        '</div>' +
        '<button class="btn btn--ghost btn--block mt-12" type="button" data-act="data-import-pick">다른 파일 선택</button>';
      foot = '<button class="btn btn--ghost btn--block" type="button" data-act="modal-close">닫기</button>';
    } else {
      title = '백업 미리보기';
      sub = '덮어쓰기 전에 내용을 확인해 주세요';
      var s = res.summary || {};
      var meta = res.meta || {};
      var saved = fmtBackupTime(meta.savedAt);
      var rows = [
        ['저장 시각', '<span id="import-saved-at">' + (saved || '알 수 없음') + '</span>' + (meta.appVersion ? ' <small class="import-ver">v' + esc(meta.appVersion) + '</small>' : '')],
        ['할 일', s.tasks + '개'],
        ['습관', s.habits + '개'],
        ['일기', (s.diaries != null ? s.diaries : s.logs) + '편 · 기분 ' + (s.moods != null ? s.moods : 0) + '일'],
        ['목표', (s.goals || 0) + '개'],
        ['레벨 / 별', 'Lv.' + s.level + ' · ' + num(s.points) + '개'],
        ['집중 기록', (s.focusLog || 0) + '개'],
        ['내 루틴 팩', (s.routinePacks || 0) + '개'],
        ['방·코디 프리셋', (s.roomPresets || 0) + ' / ' + (s.outfitPresets || 0) + '개'],
        ['반복 회차 기록', (s.occurrences || 0) + '개'],
        ['아이템', (s.owned || 0) + '개']
      ];
      body = '<p class="text-sm text-soft">아래 내용으로 이 기기의 기록을 덮어쓸게요.</p>' +
        (res.fileName ? '<p class="import-preview__file">' + icon('note', 'ic--sm') + ' ' + esc(res.fileName) + '</p>' : '') +
        '<div class="card card--pad mt-12 stack stack--sm" id="import-preview">' +
        rows.map(function (r) { return '<div class="row row--between"><span class="text-sm text-mute">' + r[0] + '</span><span class="strong">' + r[1] + '</span></div>'; }).join('') +
        '</div>' +
        (res.warnings && res.warnings.length ? '<div class="prose mt-12"><p class="text-sm" style="color:var(--warn)">참고</p><ul>' +
          res.warnings.map(function (w) { return '<li>' + esc(w) + '</li>'; }).join('') + '</ul></div>' : '') +
        '<p class="field__hint mt-12">덮어쓰기 전 데이터는 되돌림용으로 보관돼요. 문제가 생기면 설정 → 데이터의 「직전 기록으로 되돌리기」로 되돌릴 수 있어요.</p>';
      foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
        '<button class="btn btn--primary" type="button" data-act="import-apply" id="import-apply-btn">덮어쓰기</button>';
    }
    return modalShell({ title: title, sub: sub, body: body, foot: foot });
  }

  /* ── 1.24.0: 직전 기록으로 되돌리기 (복원·초기화 직전 스냅샷 확인 시트) ── */
  function modalSnapUndo() {
    var info = St.getSnapshotInfo();
    if (!info) {
      return modalShell({
        title: '직전 기록으로 되돌리기',
        body: '<div class="empty"><span class="empty__icon">↩️</span><span class="empty__title">되돌릴 기록이 없어요</span>' +
          '<span class="empty__desc">백업을 복원하거나 기록을 초기화하면 그 전 기록이 여기에 보관돼요.</span></div>',
        foot: '<button class="btn btn--ghost btn--block" type="button" data-act="modal-close">닫기</button>'
      });
    }
    var at = fmtBackupTime(info.at);
    var s = info.summary || {};
    var rows = [
      ['보관 시각', '<span id="snap-at">' + (at || '알 수 없음') + '</span>'],
      ['할 일', s.tasks + '개'],
      ['습관', s.habits + '개'],
      ['목표', (s.goals || 0) + '개'],
      ['일기 · 기분', (s.diaries || 0) + '편 · ' + (s.moods || 0) + '일'],
      ['레벨 / 별', 'Lv.' + s.level + ' · ' + num(s.points) + '개']
    ];
    var body = '<p class="text-sm text-soft">아래 기록으로 지금 데이터를 되돌릴게요.</p>' +
      '<div class="card card--pad mt-12 stack stack--sm" id="snap-preview">' +
      rows.map(function (r) { return '<div class="row row--between"><span class="text-sm text-mute">' + r[0] + '</span><span class="strong">' + r[1] + '</span></div>'; }).join('') +
      '</div>' +
      '<p class="field__hint mt-12">되돌리면 지금 기록은 이 내용으로 바뀌어요. 지금 기록이 필요하면 먼저 설정에서 백업을 내려받아 주세요.</p>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="snap-undo-apply" id="snap-undo-btn">되돌리기</button>';
    return modalShell({ title: '직전 기록으로 되돌리기', sub: '되돌리기 전에 내용을 확인해 주세요', body: body, foot: foot });
  }

  function modalReset() {
    var opt = ui.resetOption || 'records';
    var body = '<div class="form-stack">' +
      '<button class="radio-card' + (opt === 'records' ? ' is-active' : '') + '" type="button" data-act="reset-option" data-value="records">' +
      '<span class="radio-card__dot"></span><span><span class="radio-card__label">기록만 초기화</span>' +
      '<span class="radio-card__desc">할 일·습관·기분/일기·집중 기록을 지우고 레벨·별·아이템은 유지해요.</span></span></button>' +
      '<button class="radio-card' + (opt === 'progress' ? ' is-active' : '') + '" type="button" data-act="reset-option" data-value="progress">' +
      '<span class="radio-card__dot"></span><span><span class="radio-card__label">성장만 초기화</span>' +
      '<span class="radio-card__desc">레벨·경험치·별 포인트·업적을 지우고 기록은 남겨요.</span></span></button>' +
      '<button class="radio-card' + (opt === 'all' ? ' is-active' : '') + '" type="button" data-act="reset-option" data-value="all">' +
      '<span class="radio-card__dot"></span><span><span class="radio-card__label">전체 초기화</span>' +
      '<span class="radio-card__desc">모든 데이터를 지우고 처음 상태로 돌아가요.</span></span></button>' +
      '<p class="field__hint">삭제 전 데이터는 되돌림용으로 보관돼요. 설정 → 데이터의 「직전 기록으로 되돌리기」로 되돌릴 수 있어요.</p>' +
      '</div>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--danger" type="button" data-act="reset-apply">삭제하기</button>';
    return modalShell({ title: '기록 초기화', sub: '지울 범위를 골라 주세요', body: body, foot: foot });
  }

  /* ── 정보 */
  function modalInfo() {
    var body = '<div class="prose">' +
      '<p><strong>NOAH Daily ' + ND.APP.version + '</strong><br>캐릭터와 함께 성장하는 일상 관리 앱</p>' +
      '<p>할 일·습관·기분·한 줄 일기를 한 곳에서 관리하고, 실천할 때마다 경험치와 별 포인트를 받아 캐릭터와 방을 꾸밀 수 있어요.</p>' +
      '<ul>' +
      '<li>인터넷 없이도 핵심 기능을 쓸 수 있어요 (오프라인 저장).</li>' +
      '<li>데이터는 이 기기의 브라우저 저장소에만 보관돼요.</li>' +
      '<li>웹 앱이라 안드로이드 홈 화면 위젯과 앱을 꺼둔 상태의 정시 알림은 지원하지 않아요.</li>' +
      '<li>설정 → 백업 내보내기로 JSON 파일을 보관해 두면 기기를 바꿔도 복원할 수 있어요.</li>' +
      '</ul>' +
      '<p class="text-mute">만든 사람: 기헌님의 기획 「NOAH Daily」를 바탕으로 제작</p>' +
      '</div>';
    return modalShell({ title: '앱 정보', body: body });
  }

  function modalPrivacy() {
    var body = '<div class="prose">' +
      '<p>NOAH Daily는 계정도, 서버도 없이 동작해요.</p>' +
      '<ul>' +
      '<li>할 일·습관·기분·일기·구매 내역은 모두 이 브라우저의 로컬 저장소에만 저장돼요.</li>' +
      '<li>어떤 내용도 외부로 전송되지 않아요.</li>' +
      '<li>브라우저 데이터를 지우면 기록도 함께 사라지니, 가끔 백업 파일을 내려받아 두세요.</li>' +
      '<li>백업 파일에는 일기 같은 개인 기록이 들어 있어요. 다른 사람과 공유하지 마세요.</li>' +
      '<li>시간 알림을 켜면 브라우저 알림 권한을 요청해요. 알림은 이 기기에서만 표시돼요.</li>' +
      '</ul>' +
      '<p class="text-mute">기록 초기화는 삭제 범위를 직접 고른 뒤 확인을 거쳐 실행돼요.</p>' +
      '</div>';
    return modalShell({ title: '개인정보 안내', body: body });
  }

  function modalProfile() {
    var body = '<div class="form-stack">' +
      '<div class="field"><label class="field__label" for="p-nick">호칭</label>' +
      '<input class="input" id="p-nick" type="text" data-field="nickname" data-autofocus value="' + esc(state.profile.nickname || '') + '" maxlength="24" placeholder="예: 기헌">' +
      '<span class="field__hint">홈 인사말에 사용돼요. 비워두면 인사말만 표시돼요.</span></div>' +
      '<div class="field"><label class="field__label" for="p-char">캐릭터 이름</label>' +
      '<input class="input" id="p-char" type="text" data-field="characterName" value="' + esc(state.profile.characterName || '') + '" maxlength="16"></div>' +
      '</div>';
    var foot = '<button class="btn btn--ghost" type="button" data-act="modal-close">취소</button>' +
      '<button class="btn btn--primary" type="button" data-act="profile-save">저장</button>';
    return modalShell({ title: '이름 바꾸기', body: body, foot: foot, center: true });
  }

  /* ── 레벨업 연출 */
  function showLevelUp(info) {
    var root = $('#fx-root');
    if (!root) return;
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var level = info && info.level ? info.level : lv.level;
    var div = document.createElement('div');
    div.className = 'levelup';
    div.setAttribute('data-act', 'levelup-close');
    div.innerHTML = '<div class="levelup__card">' +
      '<div class="levelup__art">' + A.portraitSvg(ch.id, { expression: 'levelup', pose: 'levelup', flat: true }) + '</div>' +
      '<div class="levelup__label">LEVEL UP</div>' +
      '<div class="levelup__level">Lv.' + level + '</div>' +
      '<div class="levelup__desc">' + esc(state.profile.characterName || ch.species) + josa(state.profile.characterName || ch.species, '과', '와') + ' 함께 한 뼘 자랐어요<br>별 포인트 ' + ND.REWARDS.levelUpPoints + '개를 받았어요</div>' +
      '</div>';
    root.appendChild(div);
    Sound.play('levelup');
    burstConfetti(34);
    setTimeout(function () {
      if (div.parentNode) div.parentNode.removeChild(div);
    }, 4200);
  }

  /* ── 동작(액션) */
  var ACTIONS = {
    tab: function (el) { switchTab(el.getAttribute('data-tab')); },
    'modal-close': function () { closeModal(); },
    'modal-backdrop': function () { },
    'confirm-ok': function () {
      var d = ui.modal && ui.modal.data;
      ui.returnTo = null;
      if (d && d.action) {
        d.action();
        if (ui.modal && ui.modal.type === 'confirm') closeModal();
      } else {
        closeModal();
      }
    },
    'sort-toggle': function () {
      ui.sortMode = ui.sortMode === 'priority' ? 'time' : 'priority';
      Sound.play('tap');
      render({ scroll: 'keep' });
    },
    'done-toggle': function () {
      ui.hideDone = !ui.hideDone;
      Sound.play('tap');
      render({ scroll: 'keep' });
    },
    'scroll-important': function () {
      var el = document.getElementById('important-section');
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    },
    'weekly-report': function () {
      ui.tab = 'stats';
      Sound.play('tap');
      render({ scroll: 'keep' });
      setTimeout(function () {
        var el = document.getElementById('weekly-report');
        if (el) el.scrollIntoView({ behavior: motionReduced() ? 'auto' : 'smooth', block: 'start' });
      }, 60);
    },
    'banner-close': function (el) {
      var overlay = el.closest('.streak-banner');
      if (overlay && overlay.parentNode) overlay.parentNode.removeChild(overlay);
    },

    /* 추천 루틴 팩: 한 번 태료 3종 추가 (중복 제외) */
    'pack-add': function (el) {
      var packId = el.getAttribute('data-pack');
      var dateKey = (ui.form && ui.form.date) || L.todayKey();
      if (ui.modal && ui.modal.type === 'task') readTaskForm();
      dateKey = (ui.form && ui.form.date) || dateKey;
      var res = L.addRoutinePack(state, packId, dateKey);
      if (!res.ok) {
        toast((res.errors && res.errors[0]) || '루틴 팩을 추가하지 못했어요', { tone: 'danger', icon: '⚠️' });
        return;
      }
      Sound.play('open');
      if (res.added.length) {
        toast(res.pack.name + ' ' + res.added.length + '개를 추가했어요' + (res.skipped.length ? ' (이미 있던 ' + res.skipped.length + '개 제외)' : ''), { tone: 'good', icon: res.pack.icon, duration: 3200 });
        burstConfetti(12);
      } else {
        toast('이미 이 팩의 항목이 모두 있어요', { icon: 'ℹ️' });
      }
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'task') renderModal();
    },

    /* 1.14.0 내 루틴 팩: 만들기·편집·삭제·원탭 추가 */
    'my-pack-new': function () {
      if (ui.modal && ui.modal.type === 'task') readTaskForm();
      if ((state.routinePacks || []).length >= ND.ROUTINE_PACK_LIMIT) {
        toast('내 루틴 팩은 최대 ' + ND.ROUTINE_PACK_LIMIT + '개까지 만들 수 있어요. 하나를 지우면 더 만들 수 있어요.', { tone: 'warn', icon: '🧺', duration: 3600 });
        return;
      }
      Sound.play('open');
      openPackEditor(null);
    },
    'my-pack-edit': function (el) {
      if (ui.modal && ui.modal.type === 'task') readTaskForm();
      Sound.play('tap');
      openPackEditor(el.getAttribute('data-id'));
    },
    'my-pack-delete': function (el) {
      var pack = L.routinePackById(state, el.getAttribute('data-id'));
      if (!pack) return;
      if (ui.modal && ui.modal.type === 'task') readTaskForm();
      askConfirm({
        title: '「' + pack.name + '」 루틴 팩을 지울까요?',
        desc: '저장해 둔 루틴 팩만 지워져요. 이미 오늘 할 일로 추가한 항목은 그대로 남아요.',
        okLabel: '지우기', danger: true,
        action: function () {
          L.deleteRoutinePack(state, pack.id);
          ui.modal = { type: 'task', data: {} };
          ui.focusPending = false;
          toast('「' + pack.name + '」 루틴 팩을 지웠어요', { icon: '🗑️' });
          commit({ scroll: 'keep' });
        }
      });
    },
    'my-pack-add': function (el) {
      var packId = el.getAttribute('data-pack');
      if (ui.modal && ui.modal.type === 'task') readTaskForm();
      var dateKey = (ui.form && ui.form.date) || L.todayKey();
      var res = L.addMyRoutinePack(state, packId, dateKey);
      if (!res.ok) {
        toast((res.errors && res.errors[0]) || '루틴 팩을 추가하지 못했어요', { tone: 'danger', icon: '⚠️' });
        return;
      }
      Sound.play('open');
      if (res.added.length) {
        toast('「' + res.pack.name + '」 ' + res.added.length + '개를 추가했어요' + (res.skipped.length ? ' (이미 있던 ' + res.skipped.length + '개 제외)' : ''), { tone: 'good', icon: '🧺', duration: 3200 });
        burstConfetti(12);
      } else {
        toast('이미 이 팩의 항목이 모두 있어요', { icon: 'ℹ️' });
      }
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'task') renderModal();
    },
    'my-pack-mode': function (el) {
      if (!ui.packForm) return;
      readPackForm();
      ui.packForm.mode = el.getAttribute('data-mode') === 'today' ? 'today' : 'manual';
      Sound.play('tap');
      renderModal();
    },
    'my-pack-item-add': function () {
      if (!ui.packForm) return;
      readPackForm();
      if (ui.packForm.mode === 'today') ui.packForm.mode = 'manual';
      if (ui.packForm.items.length >= ND.ROUTINE_PACK_ITEMS_MAX) {
        toast('항목은 최대 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개까지 담을 수 있어요.', { tone: 'warn', icon: '🧺' });
        return;
      }
      ui.packForm.items.push({ title: '', category: 'etc', priority: 'normal', steps: [] });
      Sound.play('tap');
      renderModal();
      var inputs = $$('#modal-root [data-field="packItemTitle"]');
      var last = inputs[inputs.length - 1];
      if (last) { try { last.focus(); } catch (e) { } }
    },
    'my-pack-item-remove': function (el) {
      if (!ui.packForm) return;
      readPackForm();
      var idx = Number(el.getAttribute('data-index'));
      if (!(idx >= 0 && idx < ui.packForm.items.length)) return;
      if (ui.packForm.items.length <= ND.ROUTINE_PACK_ITEMS_MIN) {
        toast('항목은 최소 ' + ND.ROUTINE_PACK_ITEMS_MIN + '개는 있어야 해요.', { tone: 'warn', icon: '🧺' });
        return;
      }
      ui.packForm.items.splice(idx, 1);
      Sound.play('tap');
      renderModal();
    },
    'my-pack-today-toggle': function (el) {
      if (!ui.packForm) return;
      readPackForm();
      var f = ui.packForm;
      var view = findTaskView(el.getAttribute('data-id'));
      if (!view) return;
      var nk = L.normalizeTitle(view.title);
      var at = -1;
      for (var i = 0; i < f.items.length; i++) if (L.normalizeTitle(f.items[i].title) === nk) { at = i; break; }
      if (at >= 0) {
        f.items.splice(at, 1);
      } else {
        /* 처음 열었을 때의 빈 입력줄은 고르기 시작하면 비워 줍니다 */
        f.items = f.items.filter(function (it) { return String(it.title || '').trim(); });
        if (f.items.length >= ND.ROUTINE_PACK_ITEMS_MAX) {
          toast('항목은 최대 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개까지 담을 수 있어요.', { tone: 'warn', icon: '🧺' });
          renderModal();
          return;
        }
        f.items.push({ title: view.title, category: view.category || 'etc', priority: view.priority || 'normal', steps: L.freshSteps(view.steps) });
      }
      Sound.play('tap');
      renderModal();
    },
    'my-pack-save': function () {
      var f = ui.packForm;
      if (!f) return;
      readPackForm();
      var items = f.items.map(function (it) {
        return { title: String(it.title || '').replace(/\s+/g, ' ').trim(), category: it.category, priority: it.priority, steps: it.steps || [] };
      });
      if (items.length < ND.ROUTINE_PACK_ITEMS_MIN) {
        toast('항목은 최소 ' + ND.ROUTINE_PACK_ITEMS_MIN + '개 이상 담아 주세요.', { tone: 'warn', icon: '🧺' });
        return;
      }
      if (items.length > ND.ROUTINE_PACK_ITEMS_MAX) {
        toast('항목은 최대 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개까지 담을 수 있어요.', { tone: 'warn', icon: '🧺' });
        return;
      }
      if (f.mode !== 'today') {
        for (var i = 0; i < items.length; i++) {
          if (!items[i].title) {
            toast('빈 항목이 있어요. 제목을 적거나 그 항목을 빼 주세요.', { tone: 'warn', icon: '🧺', duration: 3200 });
            var inp = $('#modal-root [data-field="packItemTitle"][data-index="' + i + '"]');
            if (inp) { try { inp.focus(); } catch (e) { } }
            return;
          }
        }
      }
      var res = L.saveRoutinePack(state, { id: f.id, name: f.name, items: items });
      if (!res.ok) {
        toast(res.error || '루틴 팩을 저장하지 못했어요.', { tone: 'warn', icon: '🧺', duration: 3600 });
        return;
      }
      Sound.play(res.updated ? 'tap' : 'complete');
      toast('「' + res.pack.name + '」 루틴 팩을 ' + (res.updated ? '수정했어요' : '저장했어요'), { tone: 'good', icon: '🧺' });
      ui.packForm = null;
      closeModal();
      commit({ scroll: 'keep' });
    },

    /* 오늘의 집중 타이머 */
    'focus-open': function (el) {
      var id = el.getAttribute('data-id');
      if (id) {
        var v = findTaskView(id);
        focusOpen({ taskId: id, taskTitle: v ? v.title : '' });
      } else {
        focusOpen();
      }
    },
    'focus-preset': function (el) { focusSetPreset(el.getAttribute('data-preset')); },
    'focus-toggle': function () { focusToggle(); },
    'focus-reset': function () { focusReset(false); },

    /* 할 일 */
    'task-new': function (el) {
      var date = el.getAttribute('data-date');
      openTaskEditor(null, date || L.todayKey());
    },
    'task-edit': function (el) { openTaskEditor(el.getAttribute('data-id')); },
    /* 1.15.0 하위 체크리스트: 진행 칩 → 단계 체크 시트, 단계 추가/빼기/토글 */
    'task-steps-open': function (el) {
      Sound.play('tap');
      openModal('steps', { id: el.getAttribute('data-id') });
    },
    'task-steps-edit': function (el) {
      Sound.play('tap');
      openTaskEditor(el.getAttribute('data-id'));
    },
    'task-step-add': function () {
      readTaskForm();
      var f = ui.form;
      if (!f) return;
      if (!Array.isArray(f.steps)) f.steps = [];
      var res = L.addTaskStep(f.steps, f.stepDraft || '');
      if (!res.ok) {
        toast(res.error, { tone: 'warn', icon: '☑️', duration: 2800 });
        var di = $('#modal-root [data-field="stepDraft"]');
        if (di) { try { di.focus(); } catch (e) { } }
        return;
      }
      f.steps = res.steps;
      f.stepDraft = '';
      Sound.play('tap');
      var bodyEl = document.querySelector('#modal-root .modal__body');
      var sc = bodyEl ? bodyEl.scrollTop : 0;
      renderModal();
      var nb = document.querySelector('#modal-root .modal__body');
      if (nb && sc) nb.scrollTop = sc;
      var inp = $('#modal-root [data-field="stepDraft"]');
      if (inp) { try { inp.focus(); } catch (e) { } }
    },
    'task-step-remove': function (el) {
      readTaskForm();
      var f = ui.form;
      if (!f || !Array.isArray(f.steps)) return;
      var idx = Number(el.getAttribute('data-index'));
      if (!(idx >= 0 && idx < f.steps.length)) return;
      var res = L.removeTaskStep(f.steps, f.steps[idx].id);
      if (!res.ok) return;
      f.steps = res.steps;
      Sound.play('tap');
      var bodyEl = document.querySelector('#modal-root .modal__body');
      var sc = bodyEl ? bodyEl.scrollTop : 0;
      renderModal();
      var nb = document.querySelector('#modal-root .modal__body');
      if (nb && sc) nb.scrollTop = sc;
    },
    /* 1.16.0 단계 순서 바꾸기 — 수정 모달의 ↑/↓ */
    'task-step-up': function (el) { reorderTaskStep(el, 'up'); },
    'task-step-down': function (el) { reorderTaskStep(el, 'down'); },
    /* 1.16.0 단계 체크 시트에서 바로 추가·빼기 — 즉시 저장되고 시트·뒤 목록 칩에 반영 */
    'step-add': function (el) {
      var view = findTaskView(el.getAttribute('data-id'));
      if (!view) return;
      var inp = document.querySelector('.steps-sheet [data-field="sheetStepDraft"]');
      var res = L.addStepToTask(state, view, inp ? inp.value : '');
      if (!res.ok) {
        toast(res.error || '단계를 추가하지 못했어요.', { tone: 'warn', icon: '☑️', duration: 2800 });
        if (inp) { try { inp.focus(); } catch (e) { } }
        return;
      }
      Sound.play('tap');
      save();
      var bodyEl = document.querySelector('#modal-root .modal__body');
      var sc = bodyEl ? bodyEl.scrollTop : 0;
      render({ scroll: 'keep' });
      var nb = document.querySelector('#modal-root .modal__body');
      if (nb && sc) nb.scrollTop = sc;
      var inp2 = document.querySelector('#modal-root [data-field="sheetStepDraft"]');
      if (inp2) { try { inp2.focus(); } catch (e) { } }
    },
    'step-remove': function (el) {
      var view = findTaskView(el.getAttribute('data-id'));
      if (!view) return;
      var res = L.removeStepFromTask(state, view, el.getAttribute('data-step'));
      if (!res.ok) return;
      Sound.play('tap');
      save();
      /* 연달아 빼도 같은 안내가 쌓이지 않게 — 같은 토스트가 떠 있으면 새로 띄우지 않음 */
      var dupToast = Array.prototype.some.call(document.querySelectorAll('#toast-root .toast'), function (t) {
        return (t.innerText || '').indexOf('단계를 뺐어요') >= 0;
      });
      if (!dupToast) toast('단계를 뺐어요', { icon: '🗑️', duration: 2000 });
      var bodyEl = document.querySelector('#modal-root .modal__body');
      var sc = bodyEl ? bodyEl.scrollTop : 0;
      render({ scroll: 'keep' });
      var nb = document.querySelector('#modal-root .modal__body');
      if (nb && sc) nb.scrollTop = sc;
    },
    'step-toggle': function (el) {
      var view = findTaskView(el.getAttribute('data-id'));
      if (!view) return;
      var before = L.stepStats(view.steps);
      var res = L.toggleTaskStep(state, view, el.getAttribute('data-step'));
      if (!res.ok) return;
      Sound.play('tap');
      if (res.stats.all && !before.all && !view.done) {
        toast('단계를 모두 체크했어요 · 할 일 완료를 누르면 보상을 받아요', { tone: 'good', icon: '☑️', duration: 3000 });
      }
      save();
      var bodyEl = document.querySelector('.modal__body');
      var sc = bodyEl ? bodyEl.scrollTop : 0;
      render({ scroll: 'keep' });
      var nb = document.querySelector('.modal__body');
      if (nb && sc) nb.scrollTop = sc;
    },
    'task-postpone': function (el) {
      var id = el.getAttribute('data-id');
      var view = findTaskView(id);
      if (!view) return;
      var res = L.postponeTask(state, view);
      if (!res.ok) { toast(res.error || '미루지 못했어요', { tone: 'danger', icon: '⚠️' }); return; }
      Sound.play('tap');
      commit({ scroll: 'keep' });
      toast(res.mode === 'occurrence-merge'
        ? '내일 같은 반복 일정이 이미 있어 오늘 회차만 건너뛰었어요'
        : L.relativeDay(res.to) + '로 옮겼어요', {
        tone: 'good', icon: '🌤️', duration: 4200,
        onClick: function () {
          L.undoPostpone(state, res);
          commit({ scroll: 'keep' });
          toast('원래 날짜로 되돌렸어요', { icon: '↩️' });
        }
      });
    },

    /* 캐릭터 쓰다듬기 · 방 가구 터치 */
    'char-pat': function () { patReaction('char'); },
    'furniture-tap': function (el) { patReaction(el.getAttribute('data-slot') || 'decorA'); },
    'task-toggle': function (el) {
      var id = el.getAttribute('data-id');
      var view = findTaskView(id);
      if (!view) return;
      var res = L.toggleTask(state, view);
      if (res.ok && res.done) {
        setPose('celebrate', 2000);
        Sound.play('complete');
        if (res.award) {
          toast('+' + res.award.xp + ' XP · 별 ' + res.award.points + '개', { tone: 'good', icon: '✨' });
        } else if (res.already) {
          toast('이미 보상을 받은 할 일이에요 (중복 지급 없음)', { icon: 'ℹ️' });
        }
        if (res.daily) {
          setTimeout(function () {
            toast('일일 목표 달성! +' + res.daily.xp + ' XP · 별 ' + res.daily.points + '개', { tone: 'good', icon: '🎉', duration: 3200 });
          }, 700);
        }
        if (res.weekly) {
          setTimeout(function () {
            toast('주간 목표 달성! +' + res.weekly.xp + ' XP · 별 ' + res.weekly.points + '개', { tone: 'good', icon: '🏅', duration: 3200 });
          }, 1200);
        }
        handleAchievements(res.achievements);
        commit({ scroll: 'keep' });
        celebrateDone(res);
        if (res.streakMilestones && res.streakMilestones.length) announceStreak(res.streakMilestones);
        if (res.levelUp) setTimeout(function () { showLevelUp(res.levelUp); }, 260);
      } else if (res.ok) {
        Sound.play('tap');
        setPose('idle', 0);
        commit({ scroll: 'keep' });
      }
    },
    'task-save': function () {
      readTaskForm();
      var f = ui.form;
      var res = L.saveTask(state, {
        id: f.id,
        title: f.title,
        date: f.date,
        time: f.time,
        priority: f.priority,
        category: f.category,
        memo: f.memo,
        notify: f.notify,
        steps: f.steps,
        repeat: f.repeatFreq === 'none' ? null : { freq: f.repeatFreq, interval: f.repeatInterval, days: f.repeatDays },
        scope: f.scope
      });
      if (!res.ok) {
        toast(res.errors[0] || '저장하지 못했어요.', { tone: 'danger', icon: '⚠️' });
        return;
      }
      Sound.play('open');
      closeModal();
      if (res.date && res.date !== L.todayKey()) {
        var d = L.parseKey(res.date);
        ui.calYear = d.getFullYear();
        ui.calMonth = d.getMonth();
        ui.calSelected = res.date;
      }
      toast('저장했어요', { tone: 'good', icon: '✅' });
      commit();
    },
    'task-delete': function () {
      var f = ui.form;
      var target = f.id;
      var isOcc = f.isOccurrence;
      readTaskForm();
      askConfirm({
        title: '할 일을 삭제할까요?',
        desc: isOcc ? '이 날짜의 반복 일정만 삭제돼요. 이미 받은 경험치와 별 포인트는 그대로 남아요.' : '삭제해도 이미 받은 경험치와 별 포인트는 유지돼요.',
        okLabel: '삭제',
        danger: true,
        action: function () {
          L.deleteTask(state, target);
          closeModal();
          Sound.play('delete');
          toast('삭제했어요', { icon: '🗑️' });
          commit();
        }
      });
    },
    'task-series-delete': function () {
      var f = ui.form;
      var seriesId = f.seriesId || f.id;
      readTaskForm();
      askConfirm({
        title: '반복 일정 전체를 삭제할까요?',
        desc: '앞으로의 반복 회차와 지난 회차 기록이 함께 사라져요. 이미 받은 보상은 유지돼요.',
        okLabel: '전체 삭제',
        danger: true,
        action: function () {
          L.deleteSeries(state, seriesId);
          closeModal();
          Sound.play('delete');
          toast('반복 일정을 삭제했어요', { icon: '🗑️' });
          commit();
        }
      });
    },
    'task-priority': function (el) {
      readTaskForm();
      ui.form.priority = el.getAttribute('data-value');
      Sound.play('tap');
      renderModal();
    },
    'task-category': function (el) {
      readTaskForm();
      ui.form.category = el.getAttribute('data-value');
      Sound.play('tap');
      renderModal();
    },
    'task-repeat': function (el) {
      readTaskForm();
      ui.form.repeatFreq = el.getAttribute('data-value');
      if (ui.form.repeatFreq === 'none') ui.form.repeatDays = [];
      Sound.play('tap');
      renderModal();
    },
    'task-day': function (el) {
      readTaskForm();
      var d = Number(el.getAttribute('data-day'));
      var idx = ui.form.repeatDays.indexOf(d);
      if (idx >= 0) ui.form.repeatDays.splice(idx, 1);
      else ui.form.repeatDays.push(d);
      Sound.play('tap');
      renderModal();
    },
    'task-notify': function () {
      readTaskForm();
      ui.form.notify = !ui.form.notify;
      renderModal();
    },
    'task-scope': function (el) {
      readTaskForm();
      ui.form.scope = el.getAttribute('data-scope');
      renderModal();
    },

    /* 습관 */
    'habit-manage': function () { openModal('habits'); },
    'habit-detail': function (el) { openHabitDetail(el.getAttribute('data-id')); },
    /* 1.21.0: 상세 시트에서 오늘만 바로 체크/해제 — 홈·캘린더와 같은 L.toggleHabit(state, id, today)를 부릅니다. 과거 날짜 수정은 없음. */
    'habit-detail-toggle': function (el) {
      var id = el.getAttribute('data-id') || (ui.modal && ui.modal.data && ui.modal.data.id);
      var h = id ? L.habitById(state, id) : null;
      if (!h) return;
      var today = L.todayKey();
      if (!L.habitScheduled(h, today)) {
        toast('오늘은 쉬는 날이에요. 목표 요일에 체크할 수 있어요.', { icon: '🌙' });
        return;
      }
      var res = L.toggleHabit(state, id, today);
      if (res.ok && res.done) {
        Sound.play('habit');
        if (res.award) toast('+' + res.award.xp + ' XP · 별 ' + res.award.points + '개', { tone: 'good', icon: '🌿' });
        else if (res.already) toast('이미 보상을 받은 습관이에요', { icon: 'ℹ️' });
        setPose('celebrate', 1800);
        handleAchievements(res.achievements);
        commitHabitDetail();
        celebrateDone(res);
        if (res.streakMilestones && res.streakMilestones.length) announceStreak(res.streakMilestones);
        if (res.levelUp) setTimeout(function () { showLevelUp(res.levelUp); }, 240);
      } else if (res.ok) {
        Sound.play('tap');
        toast('오늘 체크를 해제했어요', { icon: '↩️' });
        commitHabitDetail();
      }
    },
    'habit-share-open': function (el) {
      openHabitShare(el.getAttribute('data-id') || (ui.modal && ui.modal.data && ui.modal.data.id));
    },
    'habit-share-save': function () {
      var sh = ui.habitShare;
      if (!sh || sh.status !== 'ready' || !sh.dataUrl) {
        toast('카드가 아직 준비되지 않았어요.', { tone: 'warn', icon: '🖼️' });
        return;
      }
      try {
        var a = document.createElement('a');
        a.href = sh.dataUrl;
        a.download = ND.ShareCard.habitFileName(state);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
        Sound.play('complete');
        toast('PNG 카드를 저장했어요 · ' + ND.ShareCard.habitFileName(state), { tone: 'good', icon: '📸', duration: 3600 });
      } catch (e) {
        toast('저장이 막혔어요. 이미지를 길게 눌러 저장해 주세요.', { tone: 'warn', icon: '📌' });
      }
    },
    'habit-share-system': function () {
      var sh = ui.habitShare;
      if (!sh || !sh.id) return;
      ND.ShareCard.habitSystemShare(state, sh.id).then(function () {
        toast('공유 화면을 열었어요', { icon: '📤' });
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        toast('이 브라우저에서는 바로 공유할 수 없어요. PNG로 저장해 주세요.', { tone: 'warn', icon: '📌' });
      });
    },
    'habit-new': function () {
      ui.form = { id: null, title: '', days: [1, 2, 3, 4, 5], category: 'health' };
      openModal('habit');
    },
    'habit-edit': function (el) {
      var id = el.getAttribute('data-id');
      var h = null;
      state.habits.forEach(function (x) { if (x.id === id) h = x; });
      if (!h) return;
      ui.form = { id: h.id, title: h.title, days: h.days.slice(), category: h.category };
      openModal('habit');
    },
    'habit-day': function (el) {
      readHabitForm();
      var d = Number(el.getAttribute('data-day'));
      var i = ui.form.days.indexOf(d);
      if (i >= 0) ui.form.days.splice(i, 1);
      else ui.form.days.push(d);
      Sound.play('tap');
      renderModal();
    },
    'habit-preset': function (el) {
      readHabitForm();
      var id = el.getAttribute('data-preset');
      var def = null;
      ND.HABIT_PRESETS.forEach(function (p) { if (p.id === id) def = p; });
      if (!def) return;
      ui.form.days = def.days.slice();
      Sound.play('tap');
      renderModal();
    },
    'habit-category': function (el) {
      readHabitForm();
      ui.form.category = el.getAttribute('data-value');
      renderModal();
    },
    'habit-save': function () {
      readHabitForm();
      var res = L.saveHabit(state, ui.form);
      if (!res.ok) { toast(res.errors[0], { tone: 'danger', icon: '⚠️' }); return; }
      closeModal();
      Sound.play('open');
      toast('습관을 저장했어요', { tone: 'good', icon: '🌿' });
      commit();
    },
    'habit-delete': function (el) {
      var id = ui.form && ui.form.id ? ui.form.id : el.getAttribute('data-id');
      askConfirm({
        title: '습관을 삭제할까요?',
        desc: '이 습관의 완료 기록도 함께 사라져요. 받은 보상은 유지돼요.',
        okLabel: '삭제', danger: true,
        action: function () {
          L.deleteHabit(state, id);
          closeModal();
          toast('습관을 삭제했어요', { icon: '🗑️' });
          commit();
        }
      });
    },
    'habit-toggle': function (el) {
      var id = el.getAttribute('data-id');
      var key = (ui.tab === 'calendar') ? ui.calSelected : L.todayKey();
      var res = L.toggleHabit(state, id, key);
      if (res.ok && res.done) {
        Sound.play('habit');
        if (res.award) toast('+' + res.award.xp + ' XP · 별 ' + res.award.points + '개', { tone: 'good', icon: '🌿' });
        else if (res.already) toast('이미 보상을 받은 습관이에요', { icon: 'ℹ️' });
        setPose('celebrate', 1800);
        handleAchievements(res.achievements);
        commit({ scroll: 'keep' });
        celebrateDone(res);
        if (res.streakMilestones && res.streakMilestones.length) announceStreak(res.streakMilestones);
        if (res.levelUp) setTimeout(function () { showLevelUp(res.levelUp); }, 240);
      } else if (res.ok) {
        Sound.play('tap');
        commit({ scroll: 'keep' });
      }
    },

    /* 기분/일기 */
    'mood-set': function (el) {
      var v = Number(el.getAttribute('data-value'));
      var key = el.getAttribute('data-key') || L.todayKey();
      var cur = state.logs[key] && state.logs[key].mood;
      L.setMood(state, key, cur === v ? null : v);
      Sound.play('tap');
      if (cur !== v) setPose(v <= 2 ? 'comfort' : 'done', v <= 2 ? 2600 : 1400);
      if (ui.modal && ui.modal.type === 'diary') renderModal();
      commit({ scroll: 'keep' });
    },
    'diary-open': function (el) {
      openModal('diary', { key: el.getAttribute('data-key') || L.todayKey() });
    },
    'diary-save': function () {
      var key = ui.modal.data.key || L.todayKey();
      var note = '';
      var ta = $('#modal-root [data-field="note"]');
      if (ta) note = ta.value;
      var cur = state.logs[key];
      if (note.trim() || (cur && cur.mood)) {
        if (cur && cur.mood) L.setMood(state, key, cur.mood);
        L.setNote(state, key, note);
      } else {
        L.clearLog(state, key);
      }
      var ach = L.evaluateAchievements(state);
      closeModal();
      Sound.play('open');
      toast('기록했어요', { tone: 'good', icon: '🫧' });
      handleAchievements(ach);
      commit({ scroll: 'keep' });
    },
    'diary-clear': function () {
      var key = ui.modal.data.key;
      askConfirm({
        title: '이 날의 기록을 지울까요?',
        desc: '기분과 한 줄 일기가 함께 삭제돼요.',
        okLabel: '삭제', danger: true,
        action: function () {
          L.clearLog(state, key);
          closeModal();
          toast('기록을 지웠어요', { icon: '🗑️' });
          commit({ scroll: 'keep' });
        }
      });
    },

    /* 캘린더 */
    'cal-prev': function () {
      ui.calMonth--;
      if (ui.calMonth < 0) { ui.calMonth = 11; ui.calYear--; }
      Sound.play('tap');
      render();
    },
    'cal-next': function () {
      ui.calMonth++;
      if (ui.calMonth > 11) { ui.calMonth = 0; ui.calYear++; }
      Sound.play('tap');
      render();
    },
    'cal-today': function () {
      var d = new Date();
      ui.calYear = d.getFullYear();
      ui.calMonth = d.getMonth();
      ui.calSelected = L.todayKey();
      render();
    },
    'cal-select': function (el) {
      var key = el.getAttribute('data-key');
      ui.calSelected = key;
      var d = L.parseKey(key);
      ui.calYear = d.getFullYear();
      ui.calMonth = d.getMonth();
      Sound.play('tap');
      render();
    },
    'records-filter': function (el) {
      ui.recordsFilter = el.getAttribute('data-filter');
      refreshRecordsViews();
    },
    /* 1.25.0: 기분 필터 — 전체 + 실제로 기록이 있는 기분별 */
    'mood-filter': function (el) {
      var v = el.getAttribute('data-mood');
      ui.moodFilter = (v && v !== 'all') ? Number(v) : 'all';
      Sound.play('tap');
      refreshRecordsViews();
    },
    'mood-filter-reset': function () {
      ui.moodFilter = 'all';
      Sound.play('tap');
      refreshRecordsViews();
    },
    'records-filter-reset': function () {
      ui.recordsFilter = 'all';
      ui.moodFilter = 'all';
      Sound.play('tap');
      refreshRecordsViews();
    },
    /* 1.26.0: 기록 탭 월별 기분 요약 — ‹ › 한 달씩 이동 · 이번 달로 복귀 */
    'mood-month-prev': function () {
      var info = moodMonthInfo();
      if (!info.canPrev) return;
      var next = L.shiftMonthKey(info.sel, -1);
      ui.moodMonth = (next === info.cur) ? null : next;
      Sound.play('tap');
      refreshRecordsViews(true);
      refocusAfter('#month-mood-mini [data-act="mood-month-prev"]:not([disabled])', '#month-mood-mini [data-act="mood-month-next"]:not([disabled])');
    },
    'mood-month-next': function () {
      var info = moodMonthInfo();
      if (!info.canNext) return;
      var next = L.shiftMonthKey(info.sel, 1);
      ui.moodMonth = (next === info.cur) ? null : next;
      Sound.play('tap');
      refreshRecordsViews(true);
      refocusAfter('#month-mood-mini [data-act="mood-month-next"]:not([disabled])', '#month-mood-mini [data-act="mood-month-prev"]:not([disabled])');
    },
    'mood-month-current': function () {
      ui.moodMonth = null;
      Sound.play('tap');
      refreshRecordsViews(true);
      refocusAfter('#month-mood-mini [data-act="mood-month-prev"]:not([disabled])');
    },
    /* 1.27.0: 하루 기록을 최근 45일 범위로 되돌리기 (보던 과거 달 → 이번 달) */
    'records-recent': function () {
      ui.moodMonth = null;
      Sound.play('tap');
      refreshRecordsViews(true);
      refocusAfter('#month-mood-mini [data-act="mood-month-prev"]:not([disabled])', '#daily-records .section-head .btn');
    },
    /* 1.26.0: 최근 30일 집중 카테고리 분포 줄 → 최근 기록 거르기(다시 누르면 해제) */
    'focus-cat': function (el) {
      var id = el.getAttribute('data-cat');
      ui.focusCat = (ui.focusCat === id) ? null : id;
      Sound.play('tap');
      render({ scroll: 'keep' });
      if (ui.focusCat) refocusAfter('#focus-30-cats [data-cat="' + ui.focusCat + '"]', '#focus-cat-bar [data-act="focus-cat-reset"]');
      else refocusAfter('#focus-30-cats [data-cat="' + id + '"]');
    },
    'focus-cat-clear': function () {
      var prev = ui.focusCat;
      ui.focusCat = null;
      Sound.play('tap');
      render({ scroll: 'keep' });
      if (prev) refocusAfter('#focus-30-cats [data-cat="' + prev + '"]');
    },
    'focus-cat-reset': function () {
      ui.focusCat = null;
      Sound.play('tap');
      render({ scroll: 'keep' });
      refocusAfter('#focus-30-cats .fc-row');
    },
    /* 기록 검색 (1.18.0) — 결과 상자만 바꾸고 입력칸은 유지 */
    'search-scope': function (el) {
      ui.searchScope = searchScopeOf(el.getAttribute('data-scope'));
      Sound.play('tap');
      updateSearchView();
    },
    'search-scope-all': function () {
      ui.searchScope = 'all';
      Sound.play('tap');
      updateSearchView();
    },
    'search-clear': function () {
      ui.searchQuery = '';
      var inp = $('#record-search-input');
      if (inp) { inp.value = ''; inp.focus(); }
      Sound.play('tap');
      updateSearchView();
    },
    'search-open': function (el) {
      var kind = el.getAttribute('data-kind');
      var key = el.getAttribute('data-key');
      if (!key) return;
      Sound.play('open');
      if (kind === 'diary') openModal('diary', { key: key });
      else openDayDetail(key);
    },

    /* 연말 시즌 · 목표 */
    'review-open': function () { openReview(); },
    /* 이번 달 리포트 (1.12.0) */
    'month-report-open': function () { openMonthReport(); },
    'month-share-open': function () { openMonthShare(); },
    'week-share-open': function () { openWeekShare(); },
    'week-share-save': function () {
      var sh = ui.weekShare;
      if (!sh || sh.status !== 'ready' || !sh.dataUrl) {
        toast('카드가 아직 준비되지 않았어요.', { tone: 'warn', icon: '🖼️' });
        return;
      }
      try {
        var a = document.createElement('a');
        a.href = sh.dataUrl;
        a.download = ND.ShareCard.weekFileName(state);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
        Sound.play('complete');
        toast('PNG 카드를 저장했어요 · ' + ND.ShareCard.weekFileName(state), { tone: 'good', icon: '📸', duration: 3600 });
      } catch (e) {
        toast('저장이 막혔어요. 이미지를 길게 눌러 저장해 주세요.', { tone: 'warn', icon: '📌' });
      }
    },
    'week-share-system': function () {
      ND.ShareCard.weekSystemShare(state).then(function () {
        toast('공유 화면을 열었어요', { icon: '📤' });
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        toast('이 브라우저에서는 바로 공유할 수 없어요. PNG로 저장해 주세요.', { tone: 'warn', icon: '📌' });
      });
    },
    /* 내 방 자랑 카드 (1.13.0) */
    'room-card-open': function () { openRoomShare(); },
    'room-share-save': function () {
      var sh = ui.roomShare;
      if (!sh || sh.status !== 'ready' || !sh.dataUrl) {
        toast('카드가 아직 준비되지 않았어요.', { tone: 'warn', icon: '🖼️' });
        return;
      }
      try {
        var a = document.createElement('a');
        a.href = sh.dataUrl;
        a.download = ND.ShareCard.roomFileName(state);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
        Sound.play('complete');
        toast('PNG 카드를 저장했어요 · ' + ND.ShareCard.roomFileName(state), { tone: 'good', icon: '📸', duration: 3600 });
      } catch (e) {
        toast('저장이 막혔어요. 이미지를 길게 눌러 저장해 주세요.', { tone: 'warn', icon: '📌' });
      }
    },
    'room-share-system': function () {
      ND.ShareCard.roomSystemShare(state).then(function () {
        toast('공유 화면을 열었어요', { icon: '📤' });
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        toast('이 브라우저에서는 바로 공유할 수 없어요. PNG로 저장해 주세요.', { tone: 'warn', icon: '📌' });
      });
    },
    'month-share-save': function () {
      var sh = ui.monthShare;
      if (!sh || sh.status !== 'ready' || !sh.dataUrl) {
        toast('카드가 아직 준비되지 않았어요.', { tone: 'warn', icon: '🖼️' });
        return;
      }
      try {
        var a = document.createElement('a');
        a.href = sh.dataUrl;
        a.download = ND.ShareCard.monthFileName(state);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
        Sound.play('complete');
        toast('PNG 카드를 저장했어요 · ' + ND.ShareCard.monthFileName(state), { tone: 'good', icon: '🖼️', duration: 3600 });
      } catch (e) {
        toast('저장이 막혔어요. 이미지를 길게 눌러 저장해 주세요.', { tone: 'warn', icon: '📌' });
      }
    },
    'goals-open': function () { Sound.play('open'); openModal('goals'); },
    'goal-detail': function (el) { openGoalDetail(el.getAttribute('data-id')); },
    'goal-new': function () { Sound.play('open'); openGoalEditor(null, ui.modal && ui.modal.type === 'goals'); },
    'goal-edit': function (el) { openGoalEditor(el.getAttribute('data-id'), ui.modal && ui.modal.type === 'goals'); },
    'goal-category': function (el) {
      readGoalForm();
      ui.form.category = el.getAttribute('data-value');
      Sound.play('tap');
      renderModal();
    },
    'goal-habit': function (el) {
      readGoalForm();
      var id = el.getAttribute('data-id');
      var idx = ui.form.habitIds.indexOf(id);
      if (idx >= 0) ui.form.habitIds.splice(idx, 1);
      else ui.form.habitIds.push(id);
      Sound.play('tap');
      renderModal();
    },
    'goal-linkcat': function () {
      readGoalForm();
      ui.form.linkCategory = !ui.form.linkCategory;
      renderModal();
    },
    'goal-mode': function (el) {
      readGoalForm();
      ui.form.progressMode = el.getAttribute('data-value');
      Sound.play('tap');
      renderModal();
    },
    'goal-manual-step': function (el) {
      readGoalForm();
      ui.form.manual = clamp((Number(ui.form.manual) || 0) + Number(el.getAttribute('data-step')), 0, 100);
      ui.form.progressMode = 'manual';
      Sound.play('tap');
      renderModal();
    },
    'goal-save': function () {
      readGoalForm();
      var res = L.saveGoal(state, ui.form);
      if (!res.ok) {
        toast(res.errors[0] || '목표를 저장하지 못했어요.', { tone: 'danger', icon: '⚠️' });
        return;
      }
      closeModal();
      Sound.play('complete');
      toast(res.created ? '목표를 세웠어요' : '목표를 저장했어요', { tone: 'good', icon: '🎯' });
      commit();
    },
    'goal-done': function (el) {
      var res = L.toggleGoalDone(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error, { tone: 'danger' }); return; }
      Sound.play(res.done ? 'complete' : 'tap');
      toast(res.done ? '목표를 이뤘어요! 정말 멋져요' : '목표를 다시 진행 중으로 되돌렸어요', { tone: 'good', icon: res.done ? '🎉' : '🎯' });
      if (res.done) burstConfetti(18);
      if (ui.modal && ui.modal.type === 'goaldetail') commitGoalDetail();
      else commit({ scroll: 'keep' });
    },
    'goal-delete': function (el) {
      var id = (ui.form && ui.modal && ui.modal.type === 'goal') ? ui.form.id : el.getAttribute('data-id');
      if (!id) return;
      readGoalForm();
      askConfirm({
        title: '목표를 삭제할까요?',
        desc: '목표만 사라지고 습관·할 일·기록은 그대로 남아요.',
        okLabel: '삭제', danger: true,
        action: function () {
          L.deleteGoal(state, id);
          ui.returnTo = null;
          ui.modal = { type: 'goals', data: {} };
          toast('목표를 삭제했어요', { icon: '🗑️' });
          commit({ scroll: 'keep' });
        }
      });
    },
    'tpl-add': function (el) {
      var res = L.addHabitFromTemplate(state, el.getAttribute('data-id'));
      if (!res.ok) {
        toast(res.error || '습관을 추가하지 못했어요.', { tone: res.duplicate ? 'warn' : 'danger', icon: '🌿' });
        return;
      }
      Sound.play('complete');
      toast('습관에 추가했어요 · ' + res.title, { tone: 'good', icon: '🌿' });
      commit({ scroll: 'keep' });
    },

    /* 캐릭터 / 꾸미기 */
    'char-tab': function (el) {
      ui.charTab = el.getAttribute('data-tab');
      Sound.play('tap');
      render();
    },
    'slot-select': function (el) {
      ui.roomSlot = el.getAttribute('data-slot');
      Sound.play('tap');
      render();
    },
    'room-place': function (el) {
      var res = L.equipRoom(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error, { tone: 'danger', icon: '⚠️' }); return; }
      Sound.play('buy');
      var it = ND.itemById(el.getAttribute('data-id'));
      if (it) ui.roomSlot = it.slot;
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'shop') renderModal();
    },
    'room-clear': function (el) {
      var slot = el.getAttribute('data-slot');
      L.clearRoomSlot(state, slot);
      Sound.play('tap');
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'shop') renderModal();
    },
    'room-set': function (el) {
      var setId = el.getAttribute('data-id');
      var res = L.applyRoomSet(state, setId);
      if (!res.ok) {
        if (res.code === 'missing' && res.set) {
          var names = res.missing.map(function (id) {
            var it = ND.itemById(id);
            return it ? it.name : id;
          });
          ui.setPreview = res.set.id;
          toast(res.set.name + ' 세트에 ' + res.missing.length + '개가 부족해요 · ' + names.join(', '), { tone: 'warn', icon: '🛍️', duration: 4400 });
          commit({ scroll: 'keep' });
        } else {
          toast(res.error || '세트를 적용하지 못했어요.', { tone: 'danger', icon: '⚠️' });
        }
        return;
      }
      Sound.play('buy');
      ui.setPreview = null;
      toast('방 테마를 바꿨어요', { tone: 'good', icon: '🏠' });
      commit({ scroll: 'keep' });
    },
    'room-preview': function (el) {
      var id = el.getAttribute('data-id');
      ui.setPreview = ui.setPreview === id ? null : id;
      Sound.play('tap');
      render({ scroll: 'keep' });
    },
    'room-preview-close': function () {
      ui.setPreview = null;
      Sound.play('tap');
      render({ scroll: 'keep' });
    },
    /* 1.10.0 내 방·내 코디 프리셋 */
    'room-preset-save': function () {
      var res = L.saveRoomPreset(state, ui.roomPresetName || '');
      if (!res.ok) {
        toast(res.error || '방 프리셋을 저장하지 못했어요.', { tone: 'warn', icon: '⭐', duration: 3600 });
        return;
      }
      ui.roomPresetName = '';
      Sound.play(res.overwritten ? 'tap' : 'complete');
      toast((res.overwritten ? '「' + res.preset.name + '」 방 프리셋을 덮어썼어요' : '「' + res.preset.name + '」 방 프리셋을 저장했어요'), { tone: 'good', icon: '🏠' });
      commit({ scroll: 'keep' });
    },
    'room-preset-apply': function (el) {
      var res = L.applyRoomPreset(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error || '방 프리셋을 적용하지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
      Sound.play('buy');
      ui.setPreview = null;
      var msg = '「' + res.preset.name + '」 방을 불러왔어요';
      if (res.missing.length) {
        toast(msg + ' · ' + res.missing.length + '개는 아직 없어서 빼고 적용했어요 (' + res.missing.map(function (m) { return m.name; }).join(', ') + ')', { tone: 'warn', icon: '🛍️', duration: 4600 });
      } else {
        toast(msg, { tone: 'good', icon: '🏠' });
      }
      commit({ scroll: 'keep' });
    },
    'room-preset-delete': function (el) {
      var preset = L.roomPresetById(state, el.getAttribute('data-id'));
      if (!preset) return;
      askConfirm({
        title: '「' + preset.name + '」 프리셋을 지울까요?',
        desc: '저장해 둔 방 프리셋만 지워져요. 지금 꾸며 놓은 방과 가구는 그대로 남아요.',
        okLabel: '지우기', danger: true,
        action: function () {
          L.deleteRoomPreset(state, preset.id);
          closeModal();
          toast('「' + preset.name + '」 방 프리셋을 지웠어요', { icon: '🗑️' });
          commit({ scroll: 'keep' });
        }
      });
    },
    'outfit-preset-save': function () {
      var res = L.saveOutfitPreset(state, ui.outfitPresetName || '');
      if (!res.ok) {
        toast(res.error || '코디 프리셋을 저장하지 못했어요.', { tone: 'warn', icon: '⭐', duration: 3600 });
        return;
      }
      ui.outfitPresetName = '';
      Sound.play(res.overwritten ? 'tap' : 'complete');
      toast((res.overwritten ? '「' + res.preset.name + '」 코디 프리셋을 덮어썼어요' : '「' + res.preset.name + '」 코디 프리셋을 저장했어요'), { tone: 'good', icon: '✨' });
      commit({ scroll: 'keep' });
    },
    'outfit-preset-apply': function (el) {
      var res = L.applyOutfitPreset(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error || '코디 프리셋을 적용하지 못했어요.', { tone: 'danger', icon: '⚠️' }); return; }
      Sound.play('buy');
      var msg = '「' + res.preset.name + '」 코디를 입었어요';
      if (res.missing.length) {
        toast(msg + ' · ' + res.missing.length + '개는 아직 없어서 빼고 입혔어요 (' + res.missing.map(function (m) { return m.name; }).join(', ') + ')', { tone: 'warn', icon: '🛍️', duration: 4600 });
      } else {
        toast(msg, { tone: 'good', icon: '✨' });
      }
      commit({ scroll: 'keep' });
    },
    'outfit-preset-delete': function (el) {
      var preset = L.outfitPresetById(state, el.getAttribute('data-id'));
      if (!preset) return;
      askConfirm({
        title: '「' + preset.name + '」 프리셋을 지울까요?',
        desc: '저장해 둔 코디 프리셋만 지워져요. 지금 입고 있는 옷은 그대로 남아요.',
        okLabel: '지우기', danger: true,
        action: function () {
          L.deleteOutfitPreset(state, preset.id);
          closeModal();
          toast('「' + preset.name + '」 코디 프리셋을 지웠어요', { icon: '🗑️' });
          commit({ scroll: 'keep' });
        }
      });
    },
    'set-shop': function (el) {
      var set = ND.roomSetById(el.getAttribute('data-id'));
      if (!set) return;
      var st = L.roomSetStatus(state, set.id);
      var firstId = st.missing[0];
      var first = firstId ? ND.itemById(firstId) : null;
      ui.setPreview = set.id;
      ui.shopNewOnly = false;
      if (first) {
        ui.shopCat = first.cat;
        ND.SHOP_GROUPS.forEach(function (g) { if (g.cats.indexOf(first.cat) >= 0) ui.shopGroup = g.id; });
      }
      ui.shopOwn = 'unowned';
      openModal('shop');
      toast(set.name + ' 세트에 ' + st.missing.length + '개가 부족해요. 미보유 아이템만 보여드릴게요.', { tone: 'warn', icon: '🛍️', duration: 3600 });
    },
    'room-own': function (el) {
      ui.roomOwn = el.getAttribute('data-value');
      Sound.play('tap');
      render({ scroll: 'keep' });
    },
    'item-shop': function (el) {
      var it = ND.itemById(el.getAttribute('data-id'));
      if (!it) return;
      ui.shopNewOnly = false;
      ui.shopCat = it.cat;
      ND.SHOP_GROUPS.forEach(function (g) { if (g.cats.indexOf(it.cat) >= 0) ui.shopGroup = g.id; });
      ui.shopOwn = 'unowned';
      openModal('shop');
    },
    'theme-shop': function (el) {
      var it = ND.itemById(el.getAttribute('data-id'));
      if (!it) return;
      ui.shopNewOnly = false;
      ui.shopGroup = 'theme';
      ui.shopCat = 'theme';
      ui.shopOwn = 'unowned';
      openModal('shop');
      toast(it.name + ' 테마는 상점에서 ' + it.price + '별에 살 수 있어요.', { icon: '🎨', duration: 3400 });
    },
    'room-reset': function () {
      askConfirm({
        title: '기본 배치로 돌아갈까요?',
        desc: '방에 놓은 가구와 벽지·바닥이 처음 상태로 돌아가요. 구매한 아이템은 그대로 남아요.',
        okLabel: '초기화',
        action: function () {
          L.resetRoom(state);
          closeModal();
          toast('기본 배치로 돌아갔어요', { icon: '🏠' });
          commit();
        }
      });
    },
    'wear-set': function (el) {
      var res = L.equip(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error, { tone: 'danger', icon: '⚠️' }); return; }
      Sound.play('buy');
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'shop') renderModal();
    },
    'wear-clear': function (el) {
      var slot = el.getAttribute('data-slot');
      state.inventory.equipped[slot] = null;
      Sound.play('tap');
      commit({ scroll: 'keep' });
      if (ui.modal && ui.modal.type === 'shop') renderModal();
    },
    'theme-set': function (el) {
      var res = L.applyTheme(state, el.getAttribute('data-id'));
      if (!res.ok) { toast(res.error, { tone: 'danger', icon: '⚠️' }); return; }
      applyTheme();
      Sound.play('buy');
      toast('테마를 적용했어요', { tone: 'good', icon: '🎨' });
      commit({ scroll: 'keep' });
      if (ui.modal && (ui.modal.type === 'shop' || ui.modal.type === 'settings')) renderModal();
    },

    /* 캐릭터 선택 */
    'char-pick-open': function () {
      ui.onboardChar = state.profile.characterId;
      ui.onboardName = state.profile.characterName || '';
      openModal('charpick');
    },
    'char-pick': function (el) {
      var id = el.getAttribute('data-id');
      ui.onboardChar = id;
      var input = $('#modal-root [data-field="charName"]');
      if (input) ui.onboardName = input.value;
      renderModal();
      var nameInput = $('#modal-root [data-field="charName"]');
      if (nameInput && !nameInput.value.trim()) nameInput.placeholder = ND.characterById(id).defaultName;
    },
    'char-pick-confirm': function () {
      var input = $('#modal-root [data-field="charName"]');
      var name = input ? input.value.trim() : '';
      var id = ui.onboardChar || state.profile.characterId;
      state.profile.characterId = ND.characterById(id).id;
      state.profile.characterName = (name || ND.characterById(id).defaultName).slice(0, 16);
      closeModal();
      save();
      setPose('greet', 2200);
      Sound.play('complete');
      if (state.onboarded) {
        toast(state.profile.characterName + josa(state.profile.characterName, '과', '와') + ' 함께하게 되었어요', { tone: 'good', icon: '🐾' });
        render();
      } else {
        ui.onboardStep = 3;
        renderOnboarding();
      }
    },

    /* 상점 */
    'shop-open': function (el) {
      var cat = el.getAttribute('data-cat');
      if (cat) {
        ui.shopCat = cat;
        var grp = null;
        ND.SHOP_GROUPS.forEach(function (g) { if (g.cats.indexOf(cat) >= 0) grp = g.id; });
        if (grp) ui.shopGroup = grp;
        ui.shopNewOnly = false;
      }
      openModal('shop');
    },
    'shop-group': function (el) {
      ui.shopGroup = el.getAttribute('data-value');
      ui.shopNewOnly = false;
      var g = null;
      ND.SHOP_GROUPS.forEach(function (x) { if (x.id === ui.shopGroup) g = x; });
      if (g) ui.shopCat = g.cats[0];
      Sound.play('tap');
      renderModal();
    },
    'shop-cat': function (el) {
      ui.shopCat = el.getAttribute('data-value');
      ui.shopNewOnly = false;
      Sound.play('tap');
      renderModal();
    },
    'shop-own': function (el) {
      ui.shopOwn = el.getAttribute('data-value') || 'all';
      Sound.play('tap');
      renderModal();
    },
    'shop-new-toggle': function () {
      ui.shopNewOnly = !ui.shopNewOnly;
      Sound.play('tap');
      renderModal();
    },
    'shop-buy': function (el) {
      var id = el.getAttribute('data-id');
      var item = ND.itemById(id);
      if (!item) return;
      if (state.progress.points < item.price) {
        Sound.play('error');
        toast('별 포인트가 ' + (item.price - state.progress.points) + '개 부족해요. 할 일을 완료해 모아 보세요!', { tone: 'warn', icon: '⭐' });
        return;
      }
      askConfirm({
        title: esc(item.name) + ' 구매',
        desc: '별 포인트 ' + item.price + '개를 사용해요. 구매한 아이템은 영구 소유되고, 캐릭터를 바꿔도 그대로 남아요.',
        okLabel: '구매하기',
        action: function () {
          var res = L.buyItem(state, id);
          if (!res.ok) { toast(res.error, { tone: 'danger', icon: '⚠️' }); return; }
          Sound.play('buy');
          toast(item.name + ' 구매 완료!', { tone: 'good', icon: '🎁' });
          handleAchievements(res.achievements);
          save();
          ui.modal = { type: 'shop', data: {} };
          ui.returnTo = null;
          ui.focusPending = false;
          renderModal();
        }
      });
    },

    /* 업적 */
    'achievements-open': function () { openModal('achievements'); },

    /* 오늘의 달성 공유 카드 */
    'share-open': function () { openShare(); },
    'share-save': function () {
      var sh = ui.share;
      if (!sh || sh.status !== 'ready' || !sh.dataUrl) {
        toast('카드가 아직 준비되지 않았어요.', { tone: 'warn', icon: '🖼️' });
        return;
      }
      try {
        var a = document.createElement('a');
        a.href = sh.dataUrl;
        a.download = ND.ShareCard.fileName(state);
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
        Sound.play('complete');
        toast('PNG 카드를 저장했어요 · ' + ND.ShareCard.fileName(state), { tone: 'good', icon: '🖼️', duration: 3600 });
      } catch (e) {
        toast('저장이 막혔어요. 이미지를 길게 눌러 저장해 주세요.', { tone: 'warn', icon: '📌' });
      }
    },
    'share-system': function () {
      ND.ShareCard.systemShare(state).then(function () {
        toast('공유 화면을 열었어요', { icon: '📤' });
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        toast('이 브라우저에서는 바로 공유할 수 없어요. PNG로 저장해 주세요.', { tone: 'warn', icon: '📌' });
      });
    },

    /* 설정 */
    'settings-open': function () { openModal('settings'); },
    'set-mode': function (el) {
      state.settings.mode = el.getAttribute('data-value');
      applyTheme();
      save();
      Sound.play('tap');
      renderModal();
    },
    'set-anim': function (el) {
      state.settings.animations = el.getAttribute('data-value');
      applyTheme();
      save();
      renderModal();
    },
    'set-font': function (el) {
      St.setFontPref(el.getAttribute('data-value') === 'large' ? 'large' : 'normal');
      applyTheme();
      Sound.play('tap');
      renderModal();
    },
    'toggle-sound': function () {
      state.settings.sound = !state.settings.sound;
      Sound.setEnabled(state.settings.sound);
      if (state.settings.sound) Sound.play('tap');
      save();
      renderModal();
    },
    'toggle-notify': function () {
      if (state.settings.notifications) {
        state.settings.notifications = false;
        save();
        renderModal();
        return;
      }
      requestNotifications();
    },
    'notify-test': function () {
      if (!notifSupported()) {
        toast('이 브라우저는 알림을 지원하지 않아요. 앱 안에서 알려드릴게요.', { tone: 'warn', icon: '🔔' });
        return;
      }
      if (notifPermission() !== 'granted') {
        requestNotifications();
        return;
      }
      sendNotification('NOAH Daily', '이렇게 알려드려요. 지정한 시간에 할 일을 알려드릴게요.');
      toast('알림을 보냈어요', { tone: 'good', icon: '🔔' });
    },
    'notify-refresh': function () {
      renderModal();
      toast('알림 권한: ' + notifPermission(), { icon: '🔔' });
    },
    'install-app': function () {
      if (!deferredPrompt) {
        toast('브라우저 메뉴에서 "홈 화면에 추가"를 골라 주세요.', { icon: '📲', duration: 4200 });
        return;
      }
      deferredPrompt.prompt();
      deferredPrompt.userChoice.then(function (choice) {
        if (choice && choice.outcome === 'accepted') toast('앱을 설치했어요!', { tone: 'good', icon: '📲' });
        deferredPrompt = null;
      });
    },
    'install-help': function () {
      askConfirm({
        title: '홈 화면에 추가하기',
        desc: 'Android Chrome: 오른쪽 위 ⋮ 메뉴 → 홈 화면에 추가\niPhone Safari: 공유 버튼 → 홈 화면에 추가\n\n홈 화면 아이콘으로 열면 주소창 없이 앱처럼 쓸 수 있어요.',
        okLabel: '확인'
      });
    },
    'profile-open': function () { openModal('profile'); },
    'profile-save': function () {
      var nick = $('#modal-root [data-field="nickname"]');
      var cname = $('#modal-root [data-field="characterName"]');
      state.profile.nickname = nick ? nick.value.trim().slice(0, 24) : '';
      if (cname && cname.value.trim()) state.profile.characterName = cname.value.trim().slice(0, 16);
      closeModal();
      toast('저장했어요', { tone: 'good', icon: '✅' });
      commit({ scroll: 'keep' });
    },

    /* 데이터 */
    'data-export': function () {
      var out = St.exportJSON(state);
      var ok = St.download(out.filename, out.text);
      if (ok) {
        /* 1.23.0: 마지막 백업 시각이 설정 화면에 바로 보이도록 다시 그립니다 */
        if (ui.modal && ui.modal.type === 'settings') renderModalKeepScroll('[data-act="data-export"]');
        toast('백업 파일을 내려받았어요', { tone: 'good', icon: '💾' });
      } else {
        toast('다운로드를 시작하지 못했어요. 브라우저 설정을 확인해 주세요.', { tone: 'danger', icon: '⚠️' });
      }
    },
    'data-import': function () {
      ui.pendingImport = null;
      ui.modal = { type: 'import', data: {} };
      renderModal();
      document.body.style.overflow = 'hidden';
    },
    'data-import-pick': function () {
      var input = $('#import-file');
      if (input) {
        input.value = '';
        input.click();
      }
    },
    'snapshot-open': function () {
      if (!St.getSnapshotInfo()) {
        toast('되돌릴 직전 기록이 없어요.', { tone: 'warn', icon: '↩️' });
        if (ui.modal && ui.modal.type === 'settings') renderModalKeepScroll('[data-act="snapshot-open"]');
        return;
      }
      ui.modal = { type: 'snapundo', data: {} };
      renderModal();
      document.body.style.overflow = 'hidden';
    },
    'snap-undo-apply': function () {
      var info = St.getSnapshotInfo();
      if (!info) {
        toast('되돌릴 직전 기록이 없어요.', { tone: 'warn', icon: '↩️' });
        closeModal();
        render();
        return;
      }
      var prev = JSON.parse(JSON.stringify(state));
      var applied = St.applyRestore(info.state, prev);
      if (!applied.ok) {
        toast(applied.error || '되돌리지 못했어요.', { tone: 'danger', icon: '⚠️' });
        return;
      }
      state = info.state;
      St.clearSnapshot();
      closeModal();
      applyTheme();
      toast('직전 기록으로 되돌렸어요', { tone: 'good', icon: '↩️' });
      setPose('celebrate', 2200);
      render();
    },
    'import-apply': function () {
      var res = ui.pendingImport;
      if (!res || !res.ok) return;
      St.snapshot(state);
      var prev = JSON.parse(JSON.stringify(state));
      var applied = St.applyRestore(res.state, prev);
      if (!applied.ok) {
        toast(applied.error || '복원하지 못했어요.', { tone: 'danger', icon: '⚠️' });
        return;
      }
      state = res.state;
      ui.pendingImport = null;
      closeModal();
      applyTheme();
      toast('백업을 복원했어요', { tone: 'good', icon: '📥' });
      setPose('celebrate', 2200);
      render();
    },
    'data-reset': function () {
      ui.resetOption = ui.resetOption || 'records';
      openModal('reset');
    },
    'reset-option': function (el) {
      ui.resetOption = el.getAttribute('data-value');
      renderModal();
    },
    'reset-apply': function () {
      var option = ui.resetOption || 'records';
      St.snapshot(state);
      if (option === 'records') {
        L.resetRecords(state);
        closeModal();
        save();
        toast('기록을 초기화했어요', { icon: '🧹' });
        render();
      } else if (option === 'progress') {
        L.resetProgress(state);
        closeModal();
        save();
        toast('성장 기록을 초기화했어요', { icon: '🧹' });
        render();
      } else {
        state = ND.createState();
        closeModal();
        save();
        ui.onboardStep = 0;
        ui.onboardChar = 'rabbit';
        ui.onboardName = '';
        ui.onboardTask = '';
        applyTheme();
        renderOnboarding();
        toast('처음 상태로 돌아갔어요', { icon: '🧹' });
      }
    },

    /* 정보 */
    'info-open': function () { openModal('info'); },
    'privacy-open': function () { openModal('privacy'); },

    /* 레벨업 닫기 */
    'levelup-close': function (el) {
      var overlay = el.closest('.levelup');
      if (overlay && overlay.parentNode) overlay.parentNode.removeChild(overlay);
    },

    /* 온보딩 */
    'ob-next': function () {
      if (ui.onboardStep === 2) {
        var input = $('#ob-name');
        if (input) ui.onboardName = input.value;
      }
      ui.onboardStep = Math.min(3, ui.onboardStep + 1);
      Sound.play('tap');
      renderOnboarding();
    },
    'ob-back': function () {
      ui.onboardStep = Math.max(0, ui.onboardStep - 1);
      renderOnboarding();
    },
    'ob-char': function (el) {
      ui.onboardChar = el.getAttribute('data-id');
      var n = $('#ob-name');
      if (n) ui.onboardName = n.value;
      Sound.play('tap');
      renderOnboarding();
    },
    'ob-skip': function () {
      ui.onboardStep = 2;
      renderOnboarding();
    },
    'ob-finish': function () {
      var t = $('#ob-task');
      finishOnboarding(t ? t.value : '');
    },
    'ob-skip-task': function () {
      finishOnboarding('');
    }
  };

  function handleAchievements(list) {
    if (!list || !list.length) return;
    list.forEach(function (a, i) {
      setTimeout(function () {
        toast('업적 달성: ' + a.name + ' (+' + a.points + ' 별)', { tone: 'good', icon: a.icon, duration: 3200 });
      }, 300 + i * 900);
      Sound.play('buy');
    });
  }

  /* ── 알림 */
  function notifSupported() {
    return typeof window.Notification !== 'undefined';
  }
  function notifPermission() {
    if (!notifSupported()) return 'unsupported';
    return window.Notification.permission;
  }
  function requestNotifications() {
    if (!notifSupported()) {
      toast('이 브라우저에서는 알림을 쓸 수 없어요. 앱 안 알림으로 대신할게요.', { tone: 'warn', icon: '🔔' });
      return;
    }
    window.Notification.requestPermission().then(function (perm) {
      if (perm === 'granted') {
        state.settings.notifications = true;
        save();
        toast('알림을 켰어요. 앱이 열려 있을 때 알려드릴게요.', { tone: 'good', icon: '🔔', duration: 3600 });
        sendNotification('NOAH Daily', '알림이 준비됐어요. 지정한 시간에 할 일을 알려드릴게요.');
      } else {
        state.settings.notifications = false;
        save();
        toast('알림 권한이 허용되지 않았어요. 브라우저 설정에서 바꿀 수 있어요.', { tone: 'warn', icon: '🔕' });
      }
      renderModal();
    }).catch(function () {
      toast('알림 권한을 요청하지 못했어요.', { tone: 'danger' });
    });
  }

  function sendNotification(title, body, taskId) {
    try {
      if (notifSupported() && notifPermission() === 'granted') {
        var n = new window.Notification(title, { body: body, tag: 'noah-' + Date.now(), icon: 'icons/icon-192.png' });
        n.onclick = function () {
          window.focus();
          n.close();
          if (taskId) openTaskEditor(taskId);
        };
      }
    } catch (e) { /* ignore */ }
  }

  function checkNotifications() {
    if (!state) return;
    var due = L.dueNotifications(state, new Date());
    if (!due.length) return;
    var active = document.activeElement;
    var typing = active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA');
    due.forEach(function (t) {
      L.markNotified(state, t, L.todayKey());
      if (notifiedThisSession[t.id]) return;
      notifiedThisSession[t.id] = true;
      var body = L.formatTime(t.time) + ' · ' + t.title;
      if (state.settings.notifications) sendNotification('NOAH Daily', body, t.id);
      toast('알림 · ' + t.title + ' (눌러서 열기)', {
        tone: 'warn', icon: '⏰', duration: 6000,
        onClick: function () { openTaskEditor(t.id); }
      });
      Sound.play('open');
    });
    save();
    if (ui.tab === 'home' && !typing) render({ scroll: 'keep' });
  }

  /* ── 온보딩 */
  function renderOnboarding() {
    var host = $('#onboarding');
    if (!host) return;
    host.hidden = false;
    if ($('#screen')) $('#screen').hidden = true;
    if ($('#nav')) $('#nav').hidden = true;

    var step = ui.onboardStep;
    var body = '';
    var foot = '';

    if (step === 0) {
      body = '<div class="welcome">' +
        '<svg class="welcome__logo" viewBox="0 0 120 120" aria-hidden="true">' +
        '<circle cx="60" cy="60" r="56" fill="var(--brand-soft)"/>' +
        '<ellipse cx="46" cy="44" rx="9" ry="17" fill="#FFF6EE" stroke="#EBD3C4" stroke-width="1.5"/>' +
        '<ellipse cx="74" cy="44" rx="9" ry="17" fill="#FFF6EE" stroke="#EBD3C4" stroke-width="1.5"/>' +
        '<ellipse cx="46" cy="46" rx="4.4" ry="11" fill="#F8C4C9"/>' +
        '<ellipse cx="74" cy="46" rx="4.4" ry="11" fill="#F8C4C9"/>' +
        '<ellipse cx="60" cy="64" rx="30" ry="27" fill="#FFF6EE" stroke="#EBD3C4" stroke-width="1.5"/>' +
        '<ellipse cx="50" cy="63" rx="3.4" ry="4.2" fill="#7A5A4C"/><ellipse cx="70" cy="63" rx="3.4" ry="4.2" fill="#7A5A4C"/>' +
        '<circle cx="51.4" cy="61.4" r="1.2" fill="#fff"/><circle cx="71.4" cy="61.4" r="1.2" fill="#fff"/>' +
        '<ellipse cx="40" cy="70" rx="5" ry="3" fill="#F7B3B8" opacity=".7"/><ellipse cx="80" cy="70" rx="5" ry="3" fill="#F7B3B8" opacity=".7"/>' +
        '<path d="M56 71q4 4 8 0" stroke="#7A5A4C" stroke-width="2" fill="none" stroke-linecap="round"/>' +
        '<path d="M60 74v3" stroke="#7A5A4C" stroke-width="1.6" stroke-linecap="round"/>' +
        '</svg>' +
        '<div class="welcome__name">NOAH Daily</div>' +
        '<div class="welcome__sub">오늘의 작은 실천이\n나와 캐릭터를 함께 성장시킨다</div>' +
        '<div class="welcome__note">회원가입 없이 바로 시작해요</div>' +
        '</div>';
      foot = '<button class="btn btn--primary btn--block" type="button" data-act="ob-next">시작하기</button>';
    } else if (step === 1) {
      body = '<div class="onboard__body">' +
        '<div><div class="onboard__title">매일 쓰고 싶은<br>작은 습관 앱</div>' +
        '<p class="onboard__desc">할 일과 습관을 가볍게 관리하고,\n실천할 때마다 캐릭터가 자라요.</p></div>' +
        '<div class="stack">' + ND.ONBOARDING.intro.map(function (it) {
          return '<div class="card card--pad row" style="align-items:flex-start;gap:12px">' +
            '<span style="font-size:22px">' + it.icon + '</span>' +
            '<div><div class="strong">' + esc(it.title) + '</div>' +
            '<div class="text-sm text-mute" style="white-space:pre-line;line-height:1.55">' + esc(it.desc) + '</div></div></div>';
        }).join('') + '</div></div>';
      foot = '<button class="btn btn--primary btn--block" type="button" data-act="ob-next">다음</button>' +
        '<button class="btn btn--ghost btn--block" type="button" data-act="ob-back">이전</button>';
    } else if (step === 2) {
      var sel = ui.onboardChar;
      var nameVal = ui.onboardName || '';
      body = '<div class="onboard__body" style="align-content:start">' +
        '<div><div class="onboard__title">함께할 친구를<br>골라 주세요</div>' +
        '<p class="onboard__desc">모두 같은 성장 데이터를 함께 써요.</p></div>' +
        '<div class="pick-grid">' + ND.CHARACTERS.map(function (ch) {
          return '<button class="pick-card' + (sel === ch.id ? ' is-active' : '') + '" type="button" data-act="ob-char" data-id="' + ch.id + '">' +
            '<span class="pick-card__art">' + A.portraitSvg(ch.id, { expression: 'happy' }) + '</span>' +
            '<span class="pick-card__name">' + esc(ch.species) + '</span>' +
            '<span class="pick-card__meta">' + esc(ch.personality) + '</span></button>';
        }).join('') + '</div>' +
        '<div class="field"><label class="field__label" for="ob-name">이름 (선택)</label>' +
        '<input class="input" id="ob-name" type="text" data-field="obName" value="' + esc(nameVal) + '" maxlength="16" placeholder="' + esc(ND.characterById(sel).defaultName) + '">' +
        '</div></div>';
      foot = '<button class="btn btn--primary btn--block" type="button" data-act="ob-next">이 친구로 시작</button>' +
        '<button class="btn btn--ghost btn--block" type="button" data-act="ob-back">이전</button>';
    } else {
      body = '<div class="onboard__body" style="align-content:start">' +
        '<div><div class="onboard__title">첫 번째 할 일을<br>정해 볼까요?</div>' +
        '<p class="onboard__desc">완료하면 경험치와 별 포인트를 받아요.\n나중에 더 추가할 수 있어요.</p></div>' +
        '<div class="field"><label class="field__label" for="ob-task">오늘의 할 일</label>' +
        '<input class="input" id="ob-task" type="text" data-field="obTask" data-autofocus value="' + esc(ui.onboardTask) + '" maxlength="120" placeholder="예: 물 1L 마시기"></div>' +
        '<div class="card card--pad stack stack--sm" style="background:var(--brand-tint);border-color:transparent">' +
        '<div class="strong text-sm">' + esc(ui.onboardName || ND.characterById(ui.onboardChar).defaultName) + josa(ui.onboardName || ND.characterById(ui.onboardChar).defaultName, '이', '가') + ' 기다리고 있어요</div>' +
        '<div class="text-sm text-soft">' + esc(ND.characterById(ui.onboardChar).lines.greet[0]) + '</div></div>' +
        '</div>';
      foot = '<button class="btn btn--primary btn--block" type="button" data-act="ob-finish">시작하기</button>' +
        '<button class="btn btn--ghost btn--block" type="button" data-act="ob-skip-task">나중에 할게요</button>';
    }

    host.innerHTML = '<div class="onboard__top">' +
      '<div class="dots">' + [0, 1, 2, 3].map(function (i) {
        return '<i class="' + (step >= i ? 'is-on' : '') + '"></i>';
      }).join('') + '</div>' +
      (step > 0 && step < 3 ? '<button class="onboard__skip" type="button" data-act="ob-skip">건너뛰기</button>' : '<span></span>') +
      '</div>' +
      (step === 0 ? body : '<div style="flex:1">' + body + '</div>') +
      '<div class="onboard__foot">' + foot + '</div>';
  }

  function finishOnboarding(taskTitle) {
    state.onboarded = true;
    state.profile.characterId = ND.characterById(ui.onboardChar).id;
    state.profile.characterName = (ui.onboardName || '').trim() || ND.characterById(ui.onboardChar).defaultName;
    state.progress.points += ND.REWARDS.welcomeStars;
    state.progress.lifetimePoints += ND.REWARDS.welcomeStars;
    state.ledger['welcome:' + L.todayKey()] = {
      xp: 0, points: ND.REWARDS.welcomeStars, kind: 'welcome',
      reason: '첫 만남 선물', date: L.todayKey(), at: new Date().toISOString()
    };
    if (taskTitle && taskTitle.trim()) {
      L.saveTask(state, {
        title: taskTitle.trim(), date: L.todayKey(), time: '', priority: 'normal',
        category: 'self', memo: '', notify: false, repeat: null
      });
    }
    state.meta.lastGreetDate = L.todayKey();
    L.evaluateAchievements(state);
    Sound.play('levelup');
    save();
    var host = $('#onboarding');
    if (host) { host.hidden = true; host.innerHTML = ''; }
    setPose('celebrate', 2600);
    render();
    setTimeout(function () {
      toast('반가워요! 별 포인트 ' + ND.REWARDS.welcomeStars + '개를 선물로 드렸어요', { tone: 'good', icon: '🎁', duration: 4000 });
    }, 400);
  }

  /* ── 이벤트 */
  function bindEvents() {
    document.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-act]') : null;
      if (!el) return;
      var act = el.getAttribute('data-act');
      if (act === 'modal-backdrop') {
        if (e.target === el) closeModal();
        return;
      }
      var fn = ACTIONS[act];
      if (!fn) return;
      e.preventDefault();
      fn(el, e);
    });

    document.addEventListener('submit', function (e) {
      var form = e.target.closest('[data-form]');
      if (!form) return;
      e.preventDefault();
      var kind = form.getAttribute('data-form');
      if (kind === 'quick-add') {
        var input = form.querySelector('input[name="title"]');
        var title = input ? input.value.trim() : '';
        if (!title) { if (input) input.focus(); return; }
        var date = ui.tab === 'calendar' ? ui.calSelected : L.todayKey();
        var res = L.saveTask(state, { title: title, date: date, time: '', priority: 'normal', category: 'etc', memo: '', notify: false, repeat: null });
        if (!res.ok) { toast(res.errors[0], { tone: 'danger' }); return; }
        input.value = '';
        Sound.play('open');
        toast('할 일을 추가했어요', { tone: 'good', icon: '➕' });
        commit({ scroll: 'keep' });
        var again = $('.quick-add input');
        if (again) again.focus();
      } else if (kind === 'room-preset-save' && ACTIONS['room-preset-save']) {
        ACTIONS['room-preset-save'](form);
      } else if (kind === 'outfit-preset-save' && ACTIONS['outfit-preset-save']) {
        ACTIONS['outfit-preset-save'](form);
      }
    });

    document.addEventListener('input', function (e) {
      var el = e.target;
      if (!el || !el.getAttribute) return;
      var field = el.getAttribute('data-field');
      if (!field) return;
      if (field === 'obName') ui.onboardName = el.value;
      else if (field === 'obTask') ui.onboardTask = el.value;
      else if (field === 'roomPresetName') ui.roomPresetName = el.value.slice(0, 20);
      else if (field === 'outfitPresetName') ui.outfitPresetName = el.value.slice(0, 20);
      else if (field === 'manual' && ui.form) {
        ui.form.manual = clamp(Number(el.value) || 0, 0, 100);
        $$('#modal-root .range-value').forEach(function (n) { n.textContent = ui.form.manual + '%'; });
      }
      else if (field === 'quickTitle') { /* submit 시 읽음 */ }
      else if (field === 'recordSearch') {
        /* 입력 중에는 결과 상자만 다시 그립니다 — 입력칸을 다시 그리지 않아 한글 조합이 끊기지 않음 */
        ui.searchQuery = el.value;
        updateSearchView();
      }
    });

    document.addEventListener('change', function (e) {
      var input = e.target;
      if (input && input.id === 'import-file') {
        var file = input.files && input.files[0];
        if (!file) return;
        var reader = new FileReader();
        reader.onload = function () {
          var res = St.parseBackup(String(reader.result || ''));
          res.fileName = file.name;
          ui.pendingImport = res;
          ui.modal = { type: 'import', data: {} };
          renderModal();
          document.body.style.overflow = 'hidden';
          if (!res.ok) toast('파일을 확인해 주세요', { tone: 'danger', icon: '⚠️' });
        };
        reader.onerror = function () { toast('파일을 읽지 못했어요.', { tone: 'danger' }); };
        reader.readAsText(file, 'utf-8');
      }
      if (input && input.getAttribute && input.getAttribute('data-field') === 'notify') {
        /* noop */
      }
      if (input && input.id === 'focus-task') {
        var f = focusEnsure();
        f.taskId = input.value || null;
        var v = f.taskId ? findTaskView(f.taskId) : null;
        f.taskTitle = v ? v.title : '';
        var nameEl = $('#focus-taskname');
        if (nameEl) nameEl.textContent = f.taskTitle || '할 일을 고르면 함께 보여 드려요';
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && ui.modal) closeModal();
      /* 단계 입력줄에서 Enter → 새 단계 추가 (수정 모달의 단계 입력줄 · 단계 체크 시트) */
      if (e.key === 'Enter' && e.target && e.target.getAttribute) {
        var ef = e.target.getAttribute('data-field');
        if (ef === 'stepDraft' && ui.modal && ui.modal.type === 'task') {
          e.preventDefault();
          ACTIONS['task-step-add']();
        } else if (ef === 'sheetStepDraft' && ui.modal && ui.modal.type === 'steps') {
          e.preventDefault();
          var sa = document.querySelector('#modal-root [data-act="step-add"]');
          if (sa) ACTIONS['step-add'](sa);
        }
      }
    });

    /* role="button"인 요소(방 가구·캐릭터·할 일 줄)도 키보드로 반응 */
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ' && e.key !== 'Spacebar') return;
      /* 안에 든 실제 버튼·입력칸은 자기 기본 동작(Enter로 누르기)을 그대로 쓰게 둡니다 */
      if (e.target && e.target.closest && e.target.closest('button, a, input, select, textarea')) return;
      var el = e.target && e.target.closest ? e.target.closest('[data-act][role="button"]') : null;
      if (!el) return;
      var fn = ACTIONS[el.getAttribute('data-act')];
      if (!fn) return;
      e.preventDefault();
      fn(el, e);
    });

    /* 시스템 다크모드 변화 */
    try {
      var mq = window.matchMedia('(prefers-color-scheme: dark)');
      var handler = function () { if (state && state.settings.mode === 'system') applyTheme(); };
      if (mq.addEventListener) mq.addEventListener('change', handler);
      else if (mq.addListener) mq.addListener(handler);
    } catch (err) { /* ignore */ }

    document.addEventListener('visibilitychange', function () {
      if (!document.hidden) checkNotifications();
    });

    window.addEventListener('beforeinstallprompt', function (e) {
      e.preventDefault();
      deferredPrompt = e;
    });
  }

  /* ── 시작 */
  function hideBoot() {
    var boot = $('#boot');
    if (boot) {
      boot.classList.add('is-hidden');
      setTimeout(function () { if (boot.parentNode) boot.parentNode.removeChild(boot); }, 420);
    }
    var app = $('#app');
    if (app) app.setAttribute('aria-busy', 'false');
  }

  function start() {
    var loaded = St.load();
    state = loaded.state || ND.createState();
    if (loaded.recovered) {
      setTimeout(function () {
        toast('저장 데이터를 복구했어요. 필요한 내용은 백업으로 남겨 두세요.', { tone: 'warn', icon: '🛟', duration: 4600 });
      }, 700);
    } else if (loaded.error) {
      setTimeout(function () {
        toast(loaded.error, { tone: 'danger', icon: '⚠️', duration: 4600 });
      }, 700);
    }
    applyTheme();

    if (!state.onboarded) {
      ui.onboardChar = state.profile.characterId || 'rabbit';
      ui.onboardName = '';
      ui.onboardStep = 0;
      renderOnboarding();
      hideBoot();
    } else {
      ui.calSelected = L.todayKey();
      ui.calYear = new Date().getFullYear();
      ui.calMonth = new Date().getMonth();
      setPose('greet', 2400);
      render();
      hideBoot();
      setTimeout(function () { render({ scroll: 'keep' }); }, 2500);
    }

    state.meta.lastOpenDate = L.todayKey();
    save();
    bindEvents();
    setInterval(checkNotifications, 30000);
    setTimeout(checkNotifications, 1200);

    if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
      navigator.serviceWorker.register('sw.js').catch(function () { /* 오프라인 캐시는 없어도 동작 */ });
    }

    ND.App = {
      getState: function () { return state; },
      setState: function (s) {
        state = s;
        applyTheme();
        var host = $('#onboarding');
        if (host) { host.hidden = true; host.innerHTML = ''; }
        var nav = $('#nav');
        if (nav) nav.hidden = false;
        render();
      },
      render: render,
      ui: ui,
      actions: ACTIONS,
      showLevelUp: showLevelUp,
      toast: toast,
      focus: {
        open: function (opts) { focusOpen(opts); },
        close: function () { if (ui.modal && ui.modal.type === 'focus') closeModal(); },
        snapshot: function () {
          var f = ui.focus;
          if (!f) return null;
          return {
            presetId: f.presetId, kind: f.kind, duration: f.duration,
            remaining: focusRemainSec(f), running: !!f.running, status: f.status,
            taskId: f.taskId, taskTitle: f.taskTitle, award: f.award, doneKind: f.doneKind,
            doneToday: L.focusDone(state)
          };
        },
        /* 남은 시간 조정 (테스트·시간을 당겨 볼 때) */
        setRemaining: function (sec) {
          var f = focusEnsure();
          var s = Math.max(0, Math.floor(Number(sec) || 0));
          f.remaining = s;
          if (f.running) f.endsAt = Date.now() + s * 1000;
          focusPaint();
          if (f.running && s <= 0) focusComplete();
        }
      }
    };
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
