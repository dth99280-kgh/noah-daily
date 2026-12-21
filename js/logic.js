/* NOAH Daily — logic.js
 * 할 일·반복 일정(회차 독립 관리)·습관·경험치/별 포인트(중복 지급 방지)·기분/일기·통계·업적·상점·방 꾸미기.
 * 모든 화면이 하나의 상태(state)를 공유합니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

  /* ── 날짜 유틸 ──────────────────────────────────────── */
  function pad2(n) { return (n < 10 ? '0' : '') + n; }

  function keyOf(d) {
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  function parseKey(key) {
    var p = String(key || '').split('-');
    var y = Number(p[0]), m = Number(p[1]), d = Number(p[2]);
    if (!y || !m || !d) return new Date();
    return new Date(y, m - 1, d);
  }

  function todayKey() { return keyOf(new Date()); }

  function addDays(key, n) {
    var d = parseKey(key);
    d.setDate(d.getDate() + n);
    return keyOf(d);
  }

  function diffDays(a, b) {
    var da = parseKey(a), db = parseKey(b);
    return Math.round((db.getTime() - da.getTime()) / 86400000);
  }

  function weekdayOf(key) { return parseKey(key).getDay(); }

  function startOfWeek(key, weekStart) {
    var ws = (weekStart === 0) ? 0 : 1;
    var d = parseKey(key);
    var diff = (d.getDay() - ws + 7) % 7;
    d.setDate(d.getDate() - diff);
    return keyOf(d);
  }

  function endOfWeek(key, weekStart) {
    return addDays(startOfWeek(key, weekStart), 6);
  }

  function startOfMonth(key) {
    var d = parseKey(key);
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-01';
  }

  function endOfMonth(key) {
    var d = parseKey(key);
    var last = new Date(d.getFullYear(), d.getMonth() + 1, 0);
    return keyOf(last);
  }

  function humanDate(key) {
    var d = parseKey(key);
    return (d.getMonth() + 1) + '월 ' + d.getDate() + '일 (' + ND.WEEKDAYS[d.getDay()] + ')';
  }

  function longDate(key) {
    var d = parseKey(key);
    return d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + ND.WEEKDAYS_FULL[d.getDay()];
  }

  function relativeDay(key) {
    var t = todayKey();
    var diff = diffDays(t, key);
    if (diff === 0) return '오늘';
    if (diff === -1) return '어제';
    if (diff === 1) return '내일';
    if (diff === -2) return '그제';
    if (diff === 2) return '모레';
    return humanDate(key);
  }

  function formatTime(t) {
    if (!t) return '';
    var p = t.split(':');
    var h = Number(p[0]), m = p[1];
    var ampm = h < 12 ? '오전' : '오후';
    var hh = h % 12;
    if (hh === 0) hh = 12;
    return ampm + ' ' + hh + ':' + m;
  }

  function nowMinutes() {
    var d = new Date();
    return d.getHours() * 60 + d.getMinutes();
  }

  function minutesOf(t) {
    if (!t) return null;
    var p = t.split(':');
    return Number(p[0]) * 60 + Number(p[1]);
  }

  function uid(prefix) {
    return (prefix || 'id') + '_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  }

  /* ── 기록 검색 도우미 (1.18.0) ─────────────────────────
     검색어와 글자 모두 공백을 하나로 접고 앞뒤를 다듬은 뒤 소문자로 비교합니다.
     대소문자·앞뒤 공백·여러 칸 공백을 무시하기 위해서입니다. */
  function searchNorm(s) {
    return String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  }
  function searchKeyOf(s) { return searchNorm(s).toLowerCase(); }
  function searchHas(text, q) { return searchKeyOf(text).indexOf(q) >= 0; }
  function searchDateOk(k) { return /^\d{4}-\d{2}-\d{2}$/.test(String(k || '')); }

  /* 1.26.0: 집중 세션의 카테고리 — 연결된 할 일의 현재 카테고리, 없거나 지워졌으면 「일반 집중」 */
  function focusCatOf(it, taskById) {
    var catId = 'general', catLabel = '일반 집중', catIcon = '🎯';
    var linked = (it && it.taskId) ? taskById[it.taskId] : null;
    if (linked) {
      var c = ND.categoryById(linked.category || 'etc');
      catId = c.id; catLabel = c.label; catIcon = c.icon;
    }
    return { id: catId, label: catLabel, icon: catIcon };
  }

  var Logic = {
    uid: uid,
    pad2: pad2,
    keyOf: keyOf,
    parseKey: parseKey,
    todayKey: todayKey,
    addDays: addDays,
    diffDays: diffDays,
    weekdayOf: weekdayOf,
    startOfWeek: startOfWeek,
    endOfWeek: endOfWeek,
    startOfMonth: startOfMonth,
    endOfMonth: endOfMonth,
    humanDate: humanDate,
    longDate: longDate,
    relativeDay: relativeDay,
    formatTime: formatTime,

    /* ── 보상 원장: 같은 키는 최초 1회만 지급 ─────────── */
    hasAward: function (state, key) {
      return Object.prototype.hasOwnProperty.call(state.ledger, key);
    },

    awardOnce: function (state, key, xp, points, kind, reason, dateKey) {
      if (Logic.hasAward(state, key)) return null;
      var now = new Date().toISOString();
      var beforeLevel = ND.levelInfo(state.progress.xp).level;
      state.ledger[key] = {
        xp: Math.max(0, Math.floor(xp || 0)),
        points: Math.max(0, Math.floor(points || 0)),
        kind: kind || 'etc',
        reason: reason || '',
        date: dateKey || todayKey(),
        at: now
      };
      state.progress.xp += state.ledger[key].xp;
      state.progress.points += state.ledger[key].points;
      state.progress.lifetimePoints += state.ledger[key].points;

      var afterLevel = ND.levelInfo(state.progress.xp).level;
      var newLevels = [];
      for (var l = beforeLevel + 1; l <= afterLevel; l++) {
        var lk = 'level:' + l;
        if (Logic.hasAward(state, lk)) continue;
        state.ledger[lk] = {
          xp: 0, points: ND.REWARDS.levelUpPoints, kind: 'level',
          reason: '레벨 ' + l + ' 달성', date: todayKey(), at: now
        };
        state.progress.points += ND.REWARDS.levelUpPoints;
        state.progress.lifetimePoints += ND.REWARDS.levelUpPoints;
        newLevels.push({ level: l, points: ND.REWARDS.levelUpPoints });
      }
      if (afterLevel > (state.progress.bestLevel || 1)) state.progress.bestLevel = afterLevel;

      return {
        xp: state.ledger[key].xp,
        points: state.ledger[key].points,
        level: afterLevel,
        levelUp: newLevels.length > 0,
        newLevels: newLevels
      };
    },

    /* ── 반복 일정 판정 ─────────────────────────────── */
    seriesStart: function (task) { return task.date; },

    matchesRepeat: function (task, key) {
      var r = task.repeat;
      if (!r) return false;
      var start = task.date;
      if (key < start) return false;
      if (r.endDate && key > r.endDate) return false;
      var wd = weekdayOf(key);
      var diff = diffDays(start, key);
      if (diff < 0) return false;
      if (r.freq === 'daily') return diff % Math.max(1, r.interval || 1) === 0;
      if (r.freq === 'custom') return diff % Math.max(1, r.interval || 1) === 0;
      if (r.freq === 'weekly') {
        var startWd = weekdayOf(start);
        var base = (wd === startWd);
        var days = r.days || [];
        if (days.length) base = days.indexOf(wd) >= 0;
        if (!base) return false;
        var weeks = Math.floor(diff / 7);
        return weeks % Math.max(1, r.interval || 1) === 0;
      }
      if (r.freq === 'weekdays') return (r.days || []).indexOf(wd) >= 0;
      if (r.freq === 'monthly') {
        var sd = parseKey(start).getDate();
        var target = parseKey(key).getDate();
        var lastDay = Number(endOfMonth(key).slice(8, 10));
        if (sd > lastDay) return target === lastDay;
        return target === sd;
      }
      return false;
    },

    repeatLabel: function (repeat) {
      if (!repeat) return '';
      var f = repeat.freq;
      if (f === 'daily') return (repeat.interval || 1) === 1 ? '매일' : repeat.interval + '일마다';
      if (f === 'custom') return (repeat.interval || 1) + '일마다';
      if (f === 'weekly') {
        if (repeat.days && repeat.days.length) {
          return '매주 ' + repeat.days.map(function (d) { return ND.WEEKDAYS[d]; }).join('·');
        }
        return '매주 ' + ND.WEEKDAYS[weekdayOf(todayKey())];
      }
      if (f === 'weekdays') {
        var orders = [1, 2, 3, 4, 5, 6, 0];
        var picked = orders.filter(function (d) { return (repeat.days || []).indexOf(d) >= 0; });
        if (picked.length === 7) return '매일';
        if (picked.join(',') === '1,2,3,4,5') return '평일';
        if (picked.join(',') === '0,6') return '주말';
        return picked.map(function (d) { return ND.WEEKDAYS[d]; }).join('·') + '요일';
      }
      if (f === 'monthly') return '매월 ' + parseKey(repeat.startDate || todayKey()).getDate() + '일';
      return '';
    },

    occurrenceId: function (seriesId, key) { return seriesId + '|' + key; },

    /* 특정 날짜의 할 일 목록 (반복 회차 가상 객체 + 일반 할 일 병합) */
    tasksForDate: function (state, key) {
      var out = [];
      var i;

      for (i = 0; i < state.tasks.length; i++) {
        var t = state.tasks[i];
        if (t.isSeries && t.repeat) continue;
        if (t.date !== key) continue;
        out.push({
          id: t.id, seriesId: null, isOccurrence: false,
          title: t.title, date: t.date, time: t.time, priority: t.priority,
          category: t.category, memo: t.memo, done: !!t.done, doneAt: t.doneAt,
          notify: !!t.notify, repeat: t.repeat, createdAt: t.createdAt,
          steps: Logic.cleanSteps(t.steps)
        });
      }

      for (i = 0; i < state.tasks.length; i++) {
        var s = state.tasks[i];
        if (!s.isSeries || !s.repeat) continue;
        if (!Logic.matchesRepeat(s, key)) continue;
        var oid = Logic.occurrenceId(s.id, key);
        var rec = state.occurrences[oid] || null;
        if (rec && rec.skipped) continue;
        out.push({
          id: oid,
          seriesId: s.id,
          isOccurrence: true,
          title: (rec && rec.title) || s.title,
          date: key,
          time: (rec && rec.time) || s.time,
          priority: (rec && rec.priority) || s.priority,
          category: (rec && rec.category) || s.category,
          memo: (rec && rec.memo !== null && rec.memo !== undefined) ? rec.memo : s.memo,
          done: !!(rec && rec.done),
          doneAt: rec ? rec.doneAt : null,
          notify: (rec && rec.notify !== null && rec.notify !== undefined) ? rec.notify : !!s.notify,
          repeat: s.repeat,
          createdAt: s.createdAt,
          steps: Logic.cleanSteps((rec && Array.isArray(rec.steps)) ? rec.steps : s.steps)
        });
      }

      return Logic.sortTasks(out);
    },

    sortTasks: function (list, mode) {
      var weight = { hard: 0, important: 1, normal: 2 };
      return list.slice().sort(function (a, b) {
        var ad = a.done ? 1 : 0, bd = b.done ? 1 : 0;
        if (ad !== bd) return ad - bd;
        var ap = weight[a.priority] === undefined ? 2 : weight[a.priority];
        var bp = weight[b.priority] === undefined ? 2 : weight[b.priority];
        var at = a.time ? a.time : '99:99';
        var bt = b.time ? b.time : '99:99';
        if (mode === 'priority') {
          if (ap !== bp) return ap - bp;
          if (at !== bt) return at < bt ? -1 : 1;
        } else {
          if (at !== bt) return at < bt ? -1 : 1;
          if (ap !== bp) return ap - bp;
        }
        return (a.createdAt || '') < (b.createdAt || '') ? -1 : 1;
      });
    },

    tasksInRange: function (state, fromKey, toKey) {
      var out = [];
      var d = fromKey;
      var guard = 0;
      while (d <= toKey && guard < 800) {
        var list = Logic.tasksForDate(state, d);
        for (var i = 0; i < list.length; i++) out.push(list[i]);
        d = addDays(d, 1);
        guard++;
      }
      return out;
    },

    findTask: function (state, id) {
      for (var i = 0; i < state.tasks.length; i++) if (state.tasks[i].id === id) return state.tasks[i];
      return null;
    },

    /* ── 1.15.0 할 일 하위 체크리스트(단계) ───────────────
       steps: [{ id, text, done }] — 0~ND.TASK_STEPS_MAX개 · text 최대 ND.TASK_STEP_TEXT_MAX자
       단계 체크는 진행 기록만 저장하고 XP·별 포인트를 지급하지 않습니다(원장을 건드리지 않음). */
    stepText: function (text) {
      return String(text == null ? '' : text).replace(/\s+/g, ' ').trim().slice(0, ND.TASK_STEP_TEXT_MAX);
    },

    copySteps: function (steps) {
      var out = [];
      if (!Array.isArray(steps)) return out;
      for (var i = 0; i < steps.length; i++) {
        var s = steps[i];
        if (!s) continue;
        out.push({ id: s.id, text: s.text, done: !!s.done });
      }
      return out;
    },

    /* 단계 목록 정리: 잘못된 항목·빈 글자는 버리고, 공백 정리·60자 자르기, id가 없거나 겹치면 새로 붙임, 10개까지 */
    cleanSteps: function (steps) {
      var out = [];
      var used = {};
      var list = Array.isArray(steps) ? steps : [];
      for (var i = 0; i < list.length; i++) {
        if (out.length >= ND.TASK_STEPS_MAX) break;
        var s = list[i];
        if (!s || typeof s !== 'object') continue;
        var text = Logic.stepText(s.text);
        if (!text) continue;
        var id = typeof s.id === 'string' ? s.id : '';
        if (!id || used[id]) {
          do { id = uid('st'); } while (used[id]);
        }
        used[id] = true;
        out.push({ id: id, text: text, done: !!s.done });
      }
      return out;
    },

    stepStats: function (steps) {
      var list = Array.isArray(steps) ? steps : [];
      var done = 0;
      for (var i = 0; i < list.length; i++) if (list[i] && list[i].done) done++;
      return { total: list.length, done: done, all: list.length > 0 && done === list.length };
    },

    /* 단계 추가 — 원래 목록은 두고 새 배열을 돌려줍니다 */
    addTaskStep: function (steps, text) {
      var list = Logic.cleanSteps(steps);
      if (list.length >= ND.TASK_STEPS_MAX) {
        return { ok: false, code: 'max', error: '단계는 최대 ' + ND.TASK_STEPS_MAX + '개까지 나눌 수 있어요.' };
      }
      var t = Logic.stepText(text);
      if (!t) return { ok: false, code: 'empty', error: '단계 내용을 적어 주세요.' };
      var step = { id: uid('st'), text: t, done: false };
      list.push(step);
      return { ok: true, steps: list, step: step };
    },

    /* 단계 글자 고치기 */
    updateTaskStep: function (steps, id, text) {
      var list = Logic.copySteps(steps);
      var idx = -1;
      for (var i = 0; i < list.length; i++) if (list[i].id === id) { idx = i; break; }
      if (idx < 0) return { ok: false, code: 'missing', error: '단계를 찾지 못했어요.' };
      var t = Logic.stepText(text);
      if (!t) return { ok: false, code: 'empty', error: '단계 내용을 적어 주세요.' };
      list[idx].text = t;
      return { ok: true, steps: list, step: list[idx] };
    },

    /* 단계 빼기 */
    removeTaskStep: function (steps, id) {
      var list = Logic.copySteps(steps);
      var next = list.filter(function (s) { return s.id !== id; });
      if (next.length === list.length) return { ok: false, code: 'missing', error: '단계를 찾지 못했어요.' };
      return { ok: true, steps: next, removed: list.length - next.length };
    },

    /* 1.16.0 단계 순서 바꾸기 — dir: 'up' | 'down'. 원래 목록은 두고 새 배열을 돌려줍니다(처음/마지막이면 code:'edge') */
    moveTaskStep: function (steps, id, dir) {
      if (dir !== 'up' && dir !== 'down') return { ok: false, code: 'dir', error: '옮길 방향을 확인해 주세요.' };
      var list = Logic.copySteps(steps);
      var idx = -1;
      for (var i = 0; i < list.length; i++) if (list[i].id === id) { idx = i; break; }
      if (idx < 0) return { ok: false, code: 'missing', error: '단계를 찾지 못했어요.' };
      var to = idx + (dir === 'down' ? 1 : -1);
      if (to < 0) return { ok: false, code: 'edge', error: '이미 첫 번째 단계예요.' };
      if (to >= list.length) return { ok: false, code: 'edge', error: '이미 마지막 단계예요.' };
      var tmp = list[idx]; list[idx] = list[to]; list[to] = tmp;
      return { ok: true, steps: list, from: idx, to: to };
    },

    /* 1.16.0 팩·다른 할 일로 옮겨 담기용 단계 — 글자만 살리고 새 id·체크 해제(루틴 템플릿) */
    freshSteps: function (steps) {
      var list = Logic.cleanSteps(steps);
      var out = [];
      for (var i = 0; i < list.length; i++) out.push({ id: uid('st'), text: list[i].text, done: false });
      return out;
    },

    /* 할 일(반복 회차 포함)의 지금 단계 목록 — 회차는 rec.steps가 있으면 그것을, 없으면 반복 원본의 단계를 물려받습니다 */
    taskSteps: function (state, view) {
      if (!view) return [];
      if (view.isOccurrence) {
        var rec = state.occurrences[view.id];
        if (rec && Array.isArray(rec.steps)) return Logic.cleanSteps(rec.steps);
        var series = null;
        if (view.seriesId) series = Logic.findTask(state, view.seriesId);
        if (!series) {
          var parts = String(view.id || '').split('|');
          series = parts[0] ? Logic.findTask(state, parts[0]) : null;
        }
        return Logic.cleanSteps(series ? series.steps : (view.steps || []));
      }
      var t = Logic.findTask(state, view.id);
      return Logic.cleanSteps(t ? t.steps : (view.steps || []));
    },

    /* 1.16.0 할 일(회차 포함)의 단계 목록을 상태에 바로 반영 — 저장은 앱이 함. view가 없으면 false */
    writeTaskSteps: function (state, view, steps) {
      if (!view) return false;
      var now = new Date().toISOString();
      var clean = Logic.cleanSteps(steps);
      if (view.isOccurrence) {
        var rec = state.occurrences[view.id] || {
          id: view.id, seriesId: view.seriesId, date: view.date, done: false, doneAt: null,
          skipped: false, createdAt: now
        };
        rec.steps = clean;
        state.occurrences[view.id] = rec;
        return true;
      }
      var t = Logic.findTask(state, view.id);
      if (!t) return false;
      t.steps = clean;
      t.updatedAt = now;
      return true;
    },

    /* 단계 완료 토글 — 상태에만 반영합니다(저장은 앱이 함). 원장·XP·별 포인트·업적은 건드리지 않습니다 */
    toggleTaskStep: function (state, view, stepId) {
      if (!view) return { ok: false, error: '할 일을 찾지 못했어요.' };
      var steps = Logic.taskSteps(state, view);
      var idx = -1;
      for (var i = 0; i < steps.length; i++) if (steps[i].id === stepId) { idx = i; break; }
      if (idx < 0) return { ok: false, error: '단계를 찾지 못했어요.' };
      steps[idx].done = !steps[idx].done;
      if (!Logic.writeTaskSteps(state, view, steps)) return { ok: false, error: '할 일을 찾지 못했어요.' };
      return { ok: true, step: steps[idx], done: steps[idx].done, steps: steps, stats: Logic.stepStats(steps) };
    },

    /* 1.16.0 단계 체크 시트에서 바로 추가 — 상태에 반영(저장은 앱이 함). 실패하면 code:'empty' | 'max' | 'missing' */
    addStepToTask: function (state, view, text) {
      if (!view) return { ok: false, code: 'missing', error: '할 일을 찾지 못했어요.' };
      var res = Logic.addTaskStep(Logic.taskSteps(state, view), text);
      if (!res.ok) return res;
      if (!Logic.writeTaskSteps(state, view, res.steps)) return { ok: false, code: 'missing', error: '할 일을 찾지 못했어요.' };
      var steps = Logic.taskSteps(state, view);
      var step = res.step;
      for (var i = 0; i < steps.length; i++) if (steps[i].id === res.step.id) { step = steps[i]; break; }
      return { ok: true, step: step, steps: steps, stats: Logic.stepStats(steps) };
    },

    /* 1.16.0 단계 체크 시트에서 바로 빼기 — 상태에 반영(저장은 앱이 함) */
    removeStepFromTask: function (state, view, stepId) {
      if (!view) return { ok: false, code: 'missing', error: '할 일을 찾지 못했어요.' };
      var res = Logic.removeTaskStep(Logic.taskSteps(state, view), stepId);
      if (!res.ok) return res;
      if (!Logic.writeTaskSteps(state, view, res.steps)) return { ok: false, code: 'missing', error: '할 일을 찾지 못했어요.' };
      var steps = Logic.taskSteps(state, view);
      return { ok: true, steps: steps, removed: res.removed, stats: Logic.stepStats(steps) };
    },

    /* ── 할 일 저장/수정/삭제 ───────────────────────── */
    saveTask: function (state, data) {
      var now = new Date().toISOString();
      var errors = [];
      var title = String(data.title || '').trim();
      if (!title) errors.push('할 일 이름을 적어 주세요.');
      if (!data.date) errors.push('날짜를 골라 주세요.');
      if (title.length > 120) title = title.slice(0, 120);
      if (errors.length) return { ok: false, errors: errors };

      var repeat = ND.Storage.sanitizeRepeat(data.repeat);
      /* steps: 넘기지 않으면 기존 단계를 그대로 둡니다(새 할 일은 빈 배열). 넘기면 정리해서 반영 */
      var steps = data.steps === undefined ? null : Logic.cleanSteps(data.steps);
      var base = {
        title: title,
        date: data.date,
        time: data.time || null,
        priority: data.priority || 'normal',
        category: data.category || 'etc',
        memo: (data.memo || '').slice(0, 1000),
        notify: !!data.notify,
        updatedAt: now
      };
      if (steps !== null) base.steps = steps;

      /* 1) 반복 회차 수정 */
      if (data.id && /^\w+\|\d{4}-\d{2}-\d{2}$/.test(String(data.id))) {
        var occId = data.id;
        var parts = occId.split('|');
        var series = Logic.findTask(state, parts[0]);
        if (!series) return { ok: false, errors: ['반복 일정을 찾지 못했어요.'] };
        var rec = state.occurrences[occId] || {
          id: occId, seriesId: series.id, date: parts[1], done: false, doneAt: null,
          skipped: false, createdAt: now
        };
        var scope = data.scope || 'one';
        if (scope === 'series') {
          Object.assign(series, base);
          series.repeat = repeat || series.repeat;
          return { ok: true, mode: 'series', id: series.id };
        }
        rec.title = base.title;
        rec.time = base.time;
        rec.priority = base.priority;
        rec.category = base.category;
        rec.memo = base.memo;
        rec.notify = base.notify;
        if (steps !== null) rec.steps = steps;
        if (base.date !== rec.date) {
          // 회차 날짜 변경: 기존 회차는 건너뛰고 새 날짜에 별도 할 일로 옮김
          rec.skipped = true;
          state.occurrences[occId] = rec;
          var moved = {
            id: uid('t'), title: base.title, date: base.date, time: base.time, priority: base.priority,
            category: base.category, memo: base.memo, done: rec.done, doneAt: rec.doneAt,
            notify: base.notify, createdAt: now, updatedAt: now, repeat: null, seriesId: null, isSeries: false,
            steps: steps !== null ? steps : Logic.cleanSteps(Array.isArray(rec.steps) ? rec.steps : series.steps)
          };
          state.tasks.push(moved);
          return { ok: true, mode: 'moved', id: moved.id, date: base.date };
        }
        state.occurrences[occId] = rec;
        return { ok: true, mode: 'occurrence', id: occId };
      }

      /* 2) 기존 일반 할 일/반복 원본 수정 */
      if (data.id) {
        var t = Logic.findTask(state, data.id);
        if (!t) return { ok: false, errors: ['할 일을 찾지 못했어요.'] };
        Object.assign(t, base);
        t.repeat = repeat;
        t.isSeries = !!repeat;
        return { ok: true, mode: t.isSeries ? 'series' : 'task', id: t.id };
      }

      /* 3) 새 할 일 */
      var task = {
        id: uid('t'),
        title: base.title,
        date: base.date,
        time: base.time,
        priority: base.priority,
        category: base.category,
        memo: base.memo,
        done: false,
        doneAt: null,
        notify: base.notify,
        createdAt: now,
        updatedAt: now,
        repeat: repeat,
        seriesId: null,
        isSeries: !!repeat,
        steps: steps || []
      };
      state.tasks.push(task);
      return { ok: true, mode: repeat ? 'series' : 'task', id: task.id, task: task };
    },

    deleteTask: function (state, id) {
      /* 반복 회차 */
      if (/^\w+\|\d{4}-\d{2}-\d{2}$/.test(String(id))) {
        var parts = id.split('|');
        var rec = state.occurrences[id] || { id: id, seriesId: parts[0], date: parts[1], done: false, skipped: false };
        rec.skipped = true;
        state.occurrences[id] = rec;
        return { ok: true, mode: 'occurrence' };
      }
      var idx = -1;
      for (var i = 0; i < state.tasks.length; i++) if (state.tasks[i].id === id) { idx = i; break; }
      if (idx < 0) return { ok: false, errors: ['할 일을 찾지 못했어요.'] };
      var removed = state.tasks.splice(idx, 1)[0];
      if (removed.isSeries) {
        Object.keys(state.occurrences).forEach(function (k) {
          if (state.occurrences[k].seriesId === removed.id) delete state.occurrences[k];
        });
      }
      // 획득한 경험치/포인트는 원장(ledger)에 남겨 그대로 유지
      return { ok: true, mode: removed.isSeries ? 'series' : 'task', removed: removed };
    },

    skipOccurrence: function (state, id) {
      return Logic.deleteTask(state, id);
    },

    /* 반복 시리즈 전체 삭제 */
    deleteSeries: function (state, seriesId) {
      var idx = -1;
      for (var i = 0; i < state.tasks.length; i++) if (state.tasks[i].id === seriesId) { idx = i; break; }
      if (idx >= 0) state.tasks.splice(idx, 1);
      Object.keys(state.occurrences).forEach(function (k) {
        if (state.occurrences[k].seriesId === seriesId) delete state.occurrences[k];
      });
      return { ok: true };
    },

    /* ── 완료 토글 + 보상 ───────────────────────────── */
    toggleTask: function (state, view) {
      if (!view) return { ok: false };
      var now = new Date().toISOString();
      /* 전달받은 화면 객체가 오래되었어도 저장된 상태를 기준으로 뒤집습니다. */
      var currentDone = false;
      if (view.isOccurrence) {
        var prevRec = state.occurrences[view.id];
        currentDone = !!(prevRec && prevRec.done);
      } else {
        var prevTask = Logic.findTask(state, view.id);
        if (!prevTask) return { ok: false };
        currentDone = !!prevTask.done;
      }
      var done = !currentDone;
      var xp = 0, points = 0;
      var result = { ok: true, done: done, award: null, already: false, daily: null, weekly: null, achievements: [], streakMilestones: [], levelUp: null };

      if (view.isOccurrence) {
        var rec = state.occurrences[view.id] || {
          id: view.id, seriesId: view.seriesId, date: view.date, done: false, doneAt: null,
          skipped: false, createdAt: now
        };
        rec.done = done;
        rec.doneAt = done ? now : null;
        state.occurrences[view.id] = rec;
      } else {
        var t = Logic.findTask(state, view.id);
        if (!t) return { ok: false };
        t.done = done;
        t.doneAt = done ? now : null;
        t.updatedAt = now;
      }

      if (done) {
        var pr = ND.priorityById(view.priority);
        xp = pr.xp; points = pr.points;
        var key = (view.isOccurrence ? 'occ:' : 'task:') + view.id;
        var before = ND.levelInfo(state.progress.xp).level;
        var award = Logic.awardOnce(state, key, xp, points, 'task', view.title, view.date);
        if (!award) {
          result.already = true;
        } else {
          result.award = award;
        }
        result.daily = Logic.grantDailyBonus(state, view.date);
        result.weekly = Logic.grantWeeklyBonus(state, view.date);
        result.achievements = Logic.evaluateAchievements(state);
        result.streakMilestones = Logic.grantStreakMilestones(state);
        var after = ND.levelInfo(state.progress.xp).level;
        if (after > before) {
          var levels = [];
          for (var l = before + 1; l <= after; l++) levels.push({ level: l, points: ND.REWARDS.levelUpPoints });
          result.levelUp = { level: after, newLevels: levels };
        }
      }
      return result;
    },

    /* 일일 목표: 그날 할 일을 모두 완료 → 1회 보너스 */
    grantDailyBonus: function (state, key) {
      var list = Logic.tasksForDate(state, key);
      if (!list.length) return null;
      for (var i = 0; i < list.length; i++) if (!list[i].done) return null;
      var award = Logic.awardOnce(state, 'daily:' + key, ND.REWARDS.dailyGoal.xp, ND.REWARDS.dailyGoal.points, 'daily', '일일 목표 달성', key);
      return award;
    },

    dailyGoalStatus: function (state, key) {
      var list = Logic.tasksForDate(state, key);
      var done = list.filter(function (t) { return t.done; }).length;
      return {
        total: list.length,
        done: done,
        rate: list.length ? done / list.length : 0,
        complete: list.length > 0 && done === list.length,
        granted: Logic.hasAward(state, 'daily:' + key)
      };
    },

    /* 주간 목표: 이번 주 할 일 80% 이상 완료 → 주 1회 보너스 */
    grantWeeklyBonus: function (state, key) {
      var ws = startOfWeek(key, state.settings.weekStart);
      var we = endOfWeek(key, state.settings.weekStart);
      var today = todayKey();
      var from = ws;
      var to = we < today ? we : today;
      if (to < from) return null;
      var list = Logic.tasksInRange(state, from, to);
      if (list.length < ND.REWARDS.weeklyGoalMinTasks) return null;
      var done = list.filter(function (t) { return t.done; }).length;
      if (done / list.length < ND.REWARDS.weeklyGoalRate) return null;
      if (Logic.hasAward(state, 'weekly:' + ws)) return null;
      return Logic.awardOnce(state, 'weekly:' + ws, ND.REWARDS.weeklyGoal.xp, ND.REWARDS.weeklyGoal.points, 'weekly', '주간 목표 달성', key);
    },

    weeklyGoalStatus: function (state, key) {
      var ws = startOfWeek(key, state.settings.weekStart);
      var we = endOfWeek(key, state.settings.weekStart);
      var today = todayKey();
      var to = we < today ? we : today;
      var list = to >= ws ? Logic.tasksInRange(state, ws, to) : [];
      var done = list.filter(function (t) { return t.done; }).length;
      return {
        weekStart: ws, weekEnd: we,
        total: list.length, done: done,
        rate: list.length ? done / list.length : 0,
        target: ND.REWARDS.weeklyGoalRate,
        granted: Logic.hasAward(state, 'weekly:' + ws)
      };
    },

    /* ── 습관 ───────────────────────────────────────── */
    habitKey: function (habitId, key) { return habitId + '|' + key; },

    habitScheduled: function (habit, key) {
      if (habit.archived) return false;
      var start = habit.createdAt ? keyOf(new Date(habit.createdAt)) : key;
      if (key < start) return false;
      return (habit.days || []).indexOf(weekdayOf(key)) >= 0;
    },

    habitDone: function (state, habit, key) {
      var rec = state.habitLog[Logic.habitKey(habit.id, key)];
      return !!(rec && rec.done);
    },

    saveHabit: function (state, data) {
      var title = String(data.title || '').trim();
      if (!title) return { ok: false, errors: ['습관 이름을 적어 주세요.'] };
      var days = Array.isArray(data.days) ? data.days.filter(function (d) { return d >= 0 && d <= 6; }) : [];
      if (!days.length) return { ok: false, errors: ['목표 요일을 하나 이상 골라 주세요.'] };
      var now = new Date().toISOString();
      if (data.id) {
        var h = null;
        for (var i = 0; i < state.habits.length; i++) if (state.habits[i].id === data.id) h = state.habits[i];
        if (!h) return { ok: false, errors: ['습관을 찾지 못했어요.'] };
        h.title = title.slice(0, 80);
        h.days = days;
        h.category = data.category || h.category;
        return { ok: true, id: h.id };
      }
      var habit = {
        id: uid('h'), title: title.slice(0, 80), days: days,
        category: data.category || 'health', createdAt: now, archived: false
      };
      state.habits.push(habit);
      return { ok: true, id: habit.id, habit: habit };
    },

    deleteHabit: function (state, habitId) {
      var idx = -1;
      for (var i = 0; i < state.habits.length; i++) if (state.habits[i].id === habitId) { idx = i; break; }
      if (idx >= 0) state.habits.splice(idx, 1);
      Object.keys(state.habitLog).forEach(function (k) {
        if (k.indexOf(habitId + '|') === 0) delete state.habitLog[k];
      });
      return { ok: true };
    },

    toggleHabit: function (state, habitId, key) {
      var habit = null;
      for (var i = 0; i < state.habits.length; i++) if (state.habits[i].id === habitId) habit = state.habits[i];
      if (!habit) return { ok: false };
      var now = new Date().toISOString();
      var k = Logic.habitKey(habitId, key);
      var rec = state.habitLog[k] || { done: false, doneAt: null };
      var done = !rec.done;
      rec.done = done;
      rec.doneAt = done ? now : null;
      state.habitLog[k] = rec;
      var result = { ok: true, done: done, award: null, already: false, achievements: [], streakMilestones: [], levelUp: null };

      if (done) {
        var before = ND.levelInfo(state.progress.xp).level;
        var award = Logic.awardOnce(state, 'habit:' + k, ND.REWARDS.habit.xp, ND.REWARDS.habit.points, 'habit', '습관: ' + habit.title, key);
        if (!award) result.already = true;
        else result.award = award;
        result.achievements = Logic.evaluateAchievements(state);
        result.streakMilestones = Logic.grantStreakMilestones(state);
        var after = ND.levelInfo(state.progress.xp).level;
        if (after > before) result.levelUp = { level: after };
      }
      return result;
    },

    habitStreak: function (state, habit, key) {
      var d = key;
      var streak = 0;
      var guard = 0;
      var start = habit.createdAt ? keyOf(new Date(habit.createdAt)) : d;
      while (d >= start && guard < 400) {
        if (Logic.habitScheduled(habit, d)) {
          if (Logic.habitDone(state, habit, d)) streak++;
          else break;
        }
        d = addDays(d, -1);
        guard++;
      }
      return streak;
    },

    habitBestStreak: function (state, habit) {
      var best = 0;
      var start = habit.createdAt ? keyOf(new Date(habit.createdAt)) : todayKey();
      var d = start;
      var run = 0;
      var guard = 0;
      var today = todayKey();
      while (d <= today && guard < 500) {
        if (Logic.habitScheduled(habit, d)) {
          if (Logic.habitDone(state, habit, d)) { run++; if (run > best) best = run; }
          else if (d !== today) { run = 0; }
        }
        d = addDays(d, 1);
        guard++;
      }
      return best;
    },

    habitRangeStats: function (state, habit, fromKey, toKey) {
      var scheduled = 0, done = 0;
      var d = fromKey;
      var guard = 0;
      while (d <= toKey && guard < 400) {
        if (Logic.habitScheduled(habit, d)) {
          scheduled++;
          if (Logic.habitDone(state, habit, d)) done++;
        }
        d = addDays(d, 1);
        guard++;
      }
      return { scheduled: scheduled, done: done, rate: scheduled ? done / scheduled : 0 };
    },

    habitWeekStats: function (state, habit, key) {
      var ws = startOfWeek(key, state.settings.weekStart);
      return Logic.habitRangeStats(state, habit, ws, addDays(ws, 6));
    },

    habitMonthStats: function (state, habit, key) {
      return Logic.habitRangeStats(state, habit, startOfMonth(key), endOfMonth(key));
    },

    /* ── 1.20.0 습관 상세 — 12주 잔디밭 · 요일별 달성률 · 최근 기록 ─────
     * 기존 저장 구조(state.habits · state.habitLog · state.settings.weekStart)만 읽어 계산합니다.
     * state를 바꾸지 않는 읽기 전용이고, 새 저장 필드는 없습니다.
     * grid: 이번 주를 마지막 열로 하는 12열 × 7행 = 84칸(주 시작 요일 설정 반영).
     *   오늘 이후 칸은 future, 목표 요일이 아니거나 시작 전인 날은 off,
     *   목표 요일 완료는 done, 목표 요일 미완료는 miss. */
    habitDetail: function (state, habit, key) {
      var today = key || todayKey();
      var ws = (state && state.settings && state.settings.weekStart === 0) ? 0 : 1;
      var currentWeekStart = startOfWeek(today, ws);
      var first = addDays(currentWeekStart, -77);   /* 12주 전 주 시작 */
      var last = addDays(first, 83);                /* 이번 주 끝(오늘 이후는 future) */
      var rowOrder = [];                            /* 위→아래: 주 시작 요일부터 7일 */
      for (var r = 0; r < 7; r++) rowOrder.push((ws + r) % 7);
      var targetDays = Array.isArray(habit.days) ? habit.days : [];
      var createdKey = habit.createdAt ? keyOf(new Date(habit.createdAt)) : null;

      var cells = [];
      var counts = { done: 0, miss: 0, off: 0, future: 0 };
      var wdAgg = {};
      [1, 2, 3, 4, 5, 6, 0].forEach(function (w) { wdAgg[w] = { scheduled: 0, done: 0 }; });
      for (var d = 0; d < 84; d++) {
        var k = addDays(first, d);
        var st;
        if (k > today) {
          st = 'future';
        } else if (Logic.habitScheduled(habit, k)) {
          st = Logic.habitDone(state, habit, k) ? 'done' : 'miss';
          wdAgg[weekdayOf(k)].scheduled++;
          if (st === 'done') wdAgg[weekdayOf(k)].done++;
        } else {
          st = 'off';
        }
        counts[st]++;
        cells.push({ key: k, state: st, wd: weekdayOf(k), col: Math.floor(d / 7), row: d % 7, today: k === today });
      }

      /* 요일별 달성률: 월~일 7칸, 목표 요일인 날만 모수(그 요일이 목표가 아니면 scheduled 0 → 표시 없음) */
      var weekday = [1, 2, 3, 4, 5, 6, 0].map(function (w) {
        var a = wdAgg[w];
        var isTarget = targetDays.indexOf(w) >= 0;
        return {
          wd: w, label: ND.WEEKDAYS[w], isTarget: isTarget,
          scheduled: a.scheduled, done: a.done, has: a.scheduled > 0,
          rate: a.scheduled ? a.done / a.scheduled : 0,
          pct: a.scheduled ? Math.round(a.done / a.scheduled * 100) : null
        };
      });
      var bestWeekday = null;
      weekday.forEach(function (w) {
        if (!w.isTarget || !w.has || w.done <= 0) return;
        if (!bestWeekday || w.rate > bestWeekday.rate || (w.rate === bestWeekday.rate && w.scheduled > bestWeekday.scheduled)) bestWeekday = w;
      });

      /* 최근 기록: 오늘부터 거꾸로 목표 요일인 날만 최대 10개 */
      var recent = [];
      var cursor = today;
      var guard = 0;
      while (recent.length < 10 && guard < 400) {
        if (createdKey && cursor < createdKey) break;
        if (Logic.habitScheduled(habit, cursor)) {
          recent.push({
            key: cursor, wd: weekdayOf(cursor), weekday: ND.WEEKDAYS[weekdayOf(cursor)],
            done: Logic.habitDone(state, habit, cursor), isToday: cursor === today
          });
        }
        cursor = addDays(cursor, -1);
        guard++;
      }

      var totalDone = 0;
      var log = state.habitLog || {};
      Object.keys(log).forEach(function (lk) {
        if (lk.indexOf(habit.id + '|') === 0 && log[lk] && log[lk].done) totalDone++;
      });

      var streak = Logic.habitStreak(state, habit, today);
      var bestStreak = Logic.habitBestStreak(state, habit);
      var last30 = Logic.habitRangeStats(state, habit, addDays(today, -29), today);
      var week = Logic.habitWeekStats(state, habit, today);
      var month = Logic.habitMonthStats(state, habit, today);
      var scheduledToday = Logic.habitScheduled(habit, today);
      var doneToday = scheduledToday && Logic.habitDone(state, habit, today);
      var hasRecord = totalDone > 0;

      return {
        habitId: habit.id, title: habit.title, category: habit.category || 'health',
        days: targetDays.slice(), daysLabel: Logic.habitDaysLabel(targetDays),
        today: today, createdKey: createdKey,
        scheduledToday: scheduledToday, doneToday: doneToday, restToday: !scheduledToday,
        streak: streak, bestStreak: bestStreak,
        last30: {
          from: addDays(today, -29), to: today, scheduled: last30.scheduled, done: last30.done,
          rate: last30.rate, pct: last30.scheduled ? Math.round(last30.rate * 100) : null
        },
        week: { scheduled: week.scheduled, done: week.done, rate: week.rate, pct: week.scheduled ? Math.round(week.rate * 100) : null },
        month: {
          scheduled: month.scheduled, done: month.done, rate: month.rate,
          pct: month.scheduled ? Math.round(month.rate * 100) : null,
          label: (parseKey(today).getMonth() + 1) + '월'
        },
        totalDone: totalDone, hasRecord: hasRecord, empty: !hasRecord,
        grid: {
          weeks: 12, weekStart: ws, first: first, last: last, today: today,
          rowOrder: rowOrder, cells: cells, counts: counts
        },
        weekday: weekday, bestWeekday: bestWeekday,
        recent: recent
      };
    },

    habitsForDate: function (state, key) {
      var out = [];
      for (var i = 0; i < state.habits.length; i++) {
        var h = state.habits[i];
        if (!Logic.habitScheduled(h, key)) continue;
        out.push({ habit: h, done: Logic.habitDone(state, h, key) });
      }
      return out;
    },

    /* 습관 반복 요일 문구/프리셋 */
    habitDaysLabel: function (days) {
      var set = (days || []).slice().sort(function (a, b) { return a - b; });
      var key = set.join(',');
      if (key === '0,1,2,3,4,5,6') return '매일';
      if (key === '1,2,3,4,5') return '평일';
      if (key === '0,6') return '주말';
      var order = [1, 2, 3, 4, 5, 6, 0];
      var picked = order.filter(function (d) { return set.indexOf(d) >= 0; });
      if (!picked.length) return '요일 없음';
      return picked.map(function (d) { return ND.WEEKDAYS[d]; }).join('·') + '요일';
    },

    habitPresetOf: function (days) {
      var key = (days || []).slice().sort(function (a, b) { return a - b; }).join(',');
      if (key === '0,1,2,3,4,5,6') return 'daily';
      if (key === '1,2,3,4,5') return 'weekday';
      if (key === '0,6') return 'weekend';
      return 'custom';
    },

    /* ── 월간 달성 히트맵 ──────────────────────────── */
    /* 그날 루틴(할 일+습관) 달성 정도를 0~4 단계로 */
    dayHeat: function (state, key) {
      var s = Logic.routineStats(state, key);
      var level = 0;
      if (s.total > 0 && s.done > 0) level = Math.max(1, Math.min(4, Math.round(s.rate * 4)));
      return { level: level, rate: s.rate, total: s.total, done: s.done, empty: s.total === 0 };
    },

    /* 한 달 히트맵 요약 (실천한 날·평균·완벽한 날) */
    monthHeat: function (state, year, month) {
      var last = new Date(year, month + 1, 0).getDate();
      var today = todayKey();
      var days = [], active = 0, perfect = 0, rateSum = 0, scheduledDays = 0, doneSum = 0, totalSum = 0;
      for (var i = 1; i <= last; i++) {
        var k = year + '-' + pad2(month + 1) + '-' + pad2(i);
        if (k > today) break;
        var h = Logic.dayHeat(state, k);
        days.push({ key: k, level: h.level, rate: h.rate, total: h.total, done: h.done });
        totalSum += h.total;
        doneSum += h.done;
        if (h.done > 0) active++;
        if (h.level === 4) perfect++;
        if (h.total > 0) { scheduledDays++; rateSum += h.rate; }
      }
      return {
        year: year, month: month, days: days,
        active: active, perfect: perfect, scheduledDays: scheduledDays,
        avgRate: scheduledDays ? rateSum / scheduledDays : 0,
        rate: totalSum ? doneSum / totalSum : 0,
        total: totalSum, done: doneSum
      };
    },

    /* ── 할 일 내일로 미루기 ────────────────────────── */
    canPostpone: function (task, key) {
      if (!task || task.done) return false;
      return (task.date || '') <= (key || todayKey());
    },

    postponeTask: function (state, view, targetKey) {
      if (!view) return { ok: false, error: '할 일을 찾지 못했어요.' };
      var now = new Date().toISOString();
      var today = todayKey();
      var from = view.date || today;
      var to = targetKey || addDays(from > today ? from : today, 1);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(to)) return { ok: false, error: '날짜를 확인해 주세요.' };

      /* 반복 일정의 한 회차: 그 날짜만 건너뛰고 내일로 별도 할 일을 만듭니다 */
      if (view.isOccurrence) {
        var occId = view.id;
        var parts = String(occId).split('|');
        var series = Logic.findTask(state, parts[0]);
        if (!series) return { ok: false, error: '반복 일정을 찾지 못했어요.' };
        var rec = state.occurrences[occId] || {
          id: occId, seriesId: series.id, date: parts[1], done: false, doneAt: null,
          skipped: false, createdAt: now
        };
        rec.skipped = true;
        state.occurrences[occId] = rec;
        /* 내일에 같은 반복 회차가 이미 있으면 옮길 것이 없으니 오늘 회차만 건너뜁니다 */
        var nextOccId = Logic.occurrenceId(series.id, to);
        var nextRec = state.occurrences[nextOccId];
        if (to >= today && Logic.matchesRepeat(series, to) && !(nextRec && nextRec.skipped)) {
          return { ok: true, mode: 'occurrence-merge', from: from, to: to, occurrenceId: occId, seriesId: series.id };
        }
        var moved = {
          id: uid('t'), title: view.title, date: to, time: view.time || null,
          priority: view.priority || 'normal', category: view.category || 'etc',
          memo: view.memo || '', done: false, doneAt: null, notify: !!(view.notify),
          createdAt: now, updatedAt: now, repeat: null, seriesId: null, isSeries: false,
          steps: Logic.cleanSteps(view.steps)
        };
        state.tasks.push(moved);
        return { ok: true, mode: 'occurrence', from: from, to: to, id: moved.id, occurrenceId: occId, seriesId: series.id };
      }

      var t = Logic.findTask(state, view.id);
      if (!t) return { ok: false, error: '할 일을 찾지 못했어요.' };
      t.date = to;
      t.updatedAt = now;
      return { ok: true, mode: 'task', from: from, to: to, id: t.id };
    },

    undoPostpone: function (state, res) {
      if (!res || !res.ok) return { ok: false };
      if (res.mode === 'task') {
        var t = Logic.findTask(state, res.id);
        if (!t) return { ok: false };
        t.date = res.from;
        t.updatedAt = new Date().toISOString();
        return { ok: true, mode: 'task', date: res.from };
      }
      if (res.mode === 'occurrence-merge') {
        var mrec = state.occurrences[res.occurrenceId];
        if (mrec) {
          mrec.skipped = false;
          if (!mrec.done && !mrec.doneAt && !mrec.title && !mrec.memo && mrec.notify === null && !mrec.priority && !mrec.category
              && !(mrec.steps && mrec.steps.length)) {
            delete state.occurrences[res.occurrenceId];
          }
        }
        return { ok: true, mode: 'occurrence-merge', date: res.from };
      }
      if (res.mode === 'occurrence') {
        var movedId = res.id;
        for (var i = 0; i < state.tasks.length; i++) {
          if (state.tasks[i].id === movedId) { state.tasks.splice(i, 1); break; }
        }
        var rec = state.occurrences[res.occurrenceId];
        if (rec) {
          rec.skipped = false;
          if (!rec.done && !rec.doneAt && !rec.title && !rec.memo && rec.notify === null && !rec.priority && !rec.category
              && !(rec.steps && rec.steps.length)) {
            delete state.occurrences[res.occurrenceId];
          }
        }
        return { ok: true, mode: 'occurrence', date: res.from };
      }
      return { ok: false };
    },

    /* ── 쓰다듬기·가구 터치 (하루 1회 보너스) ──────── */
    patBonus: function (state, key) {
      var k = key || todayKey();
      var award = Logic.awardOnce(state, 'pat:' + k, ND.REWARDS.pat.xp, ND.REWARDS.pat.points, 'pat', '쓰다듬기 보너스', k);
      return award;
    },

    patDone: function (state, key) {
      return Logic.hasAward(state, 'pat:' + (key || todayKey()));
    },

    /* ── 집중 타이머 (하루 첫 집중 완료 +5 XP) ────────── */
    focusBonus: function (state, key) {
      var k = key || todayKey();
      return Logic.awardOnce(state, 'focus:' + k, ND.REWARDS.focus.xp, ND.REWARDS.focus.points, 'focus', '첫 집중 완료 보너스', k);
    },

    focusDone: function (state, key) {
      return Logic.hasAward(state, 'focus:' + (key || todayKey()));
    },

    /* ── 집중 기록 (1.17.0) — 완료한 집중 세션만 쌓입니다 ──
     * state.focusLog: { id, date, at, taskId, taskTitle, minutes, kind:'focus' } · 최근 ND.FOCUS_LOG_LIMIT개
     * 휴식(kind:'break')·음수/0분은 기록하지 않습니다. */
    addFocusLog: function (state, opts) {
      if (!state) return null;
      opts = opts || {};
      if (opts.kind && opts.kind !== 'focus') return null;
      var cap = ND.FOCUS_LOG_MINUTES_MAX || 1440;
      var minutes = Math.floor(Number(opts.minutes));
      if (!isFinite(minutes) || minutes <= 0) return null;
      if (minutes > cap) minutes = cap;
      if (!Array.isArray(state.focusLog)) state.focusLog = [];
      var date = (typeof opts.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(opts.date)) ? opts.date : todayKey();
      var at = (typeof opts.at === 'string' && !isNaN(Date.parse(opts.at))) ? opts.at : new Date().toISOString();
      var taskId = (typeof opts.taskId === 'string' && opts.taskId.trim()) ? opts.taskId.trim().slice(0, 80) : null;
      var taskTitle = typeof opts.taskTitle === 'string' ? opts.taskTitle.replace(/\s+/g, ' ').trim().slice(0, 120) : '';
      var used = {};
      for (var i = 0; i < state.focusLog.length; i++) if (state.focusLog[i]) used[state.focusLog[i].id] = true;
      var id = uid('fl');
      while (used[id]) id = uid('fl');
      var entry = {
        id: id, date: date, at: at,
        taskId: taskId, taskTitle: taskTitle,
        minutes: minutes, kind: 'focus'
      };
      state.focusLog.push(entry);
      var limit = ND.FOCUS_LOG_LIMIT || 500;
      var trimmed = 0;
      if (state.focusLog.length > limit) {
        trimmed = state.focusLog.length - limit;
        state.focusLog = state.focusLog.slice(trimmed);
      }
      var today = Logic.focusLogToday(state, date);
      return { ok: true, entry: entry, total: state.focusLog.length, trimmed: trimmed, todayCount: today.count, todayMinutes: today.minutes };
    },

    focusLogToday: function (state, key) {
      var k = key || todayKey();
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      var count = 0, minutes = 0;
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        if (!it || it.date !== k) continue;
        count++;
        minutes += Math.max(0, Math.floor(Number(it.minutes) || 0));
      }
      return { key: k, count: count, minutes: minutes };
    },

    focusLogTotals: function (state) {
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      var count = 0, minutes = 0;
      for (var i = 0; i < list.length; i++) {
        if (!list[i]) continue;
        count++;
        minutes += Math.max(0, Math.floor(Number(list[i].minutes) || 0));
      }
      return { count: count, minutes: minutes };
    },

    /* 이번 주(설정의 주 시작 요일 기준) 요일별 집중 분 — 7칸 */
    focusLogWeek: function (state, refKey) {
      var ws = startOfWeek(refKey || todayKey(), state && state.settings ? state.settings.weekStart : 1);
      var today = todayKey();
      var byKey = {};
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        if (!it || typeof it.date !== 'string') continue;
        if (!byKey[it.date]) byKey[it.date] = { count: 0, minutes: 0 };
        byKey[it.date].count++;
        byKey[it.date].minutes += Math.max(0, Math.floor(Number(it.minutes) || 0));
      }
      var days = [];
      var totalCount = 0, totalMinutes = 0, maxMinutes = 0, bestDay = null;
      for (var d = 0; d < 7; d++) {
        var k = addDays(ws, d);
        var agg = byKey[k] || { count: 0, minutes: 0 };
        var pk = parseKey(k);
        var wd = ND.WEEKDAYS[pk.getDay()];
        var day = {
          key: k, weekday: wd, label: (pk.getMonth() + 1) + '/' + pk.getDate(), dayNum: pk.getDate(),
          count: agg.count, minutes: agg.minutes, isToday: k === today
        };
        days.push(day);
        totalCount += agg.count;
        totalMinutes += agg.minutes;
        if (agg.minutes > maxMinutes) maxMinutes = agg.minutes;
        if (agg.minutes > 0 && (!bestDay || agg.minutes > bestDay.minutes)) {
          bestDay = { key: k, weekday: wd, minutes: agg.minutes };
        }
      }
      return {
        start: ws, end: addDays(ws, 6), days: days,
        totalCount: totalCount, totalMinutes: totalMinutes, maxMinutes: maxMinutes, bestDay: bestDay,
        today: Logic.focusLogToday(state, today)
      };
    },

    /* 최근 기록 — 최신순(완료 시각 내림차순, 같으면 나중에 쌓인 것부터) */
    focusLogRecent: function (state, limit) {
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      var arr = list.map(function (it, i) { return { it: it, i: i }; });
      arr.sort(function (a, b) {
        var aa = String((a.it && a.it.at) || ''), bb = String((b.it && b.it.at) || '');
        if (aa !== bb) return aa < bb ? 1 : -1;
        return b.i - a.i;
      });
      var n = Math.floor(Number(limit));
      if (!(n > 0)) n = 10;
      if (n > 50) n = 50;
      return arr.slice(0, n).map(function (x) { return x.it; });
    },

    /* ── 최근 N일 집중 기록 집계 (1.25.0) — 기존 state.focusLog만 읽습니다 ──
     * 연결된 할 일(state.tasks의 taskId)의 카테고리별 분포 · 할 일이 없거나 찾을 수 없으면 「일반 집중」.
     * 요일별(0=일~6=토) 합계로 가장 집중한 요일을 고릅니다. 휴식·0분 이하는 세지 않습니다. */
    focusRangeStats: function (state, days, refKey) {
      var n = Math.floor(Number(days));
      if (!(n > 0)) n = 30;
      if (n > 366) n = 366;
      var to = (typeof refKey === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(refKey)) ? refKey : todayKey();
      var from = addDays(to, -(n - 1));
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      var tasks = (state && Array.isArray(state.tasks)) ? state.tasks : [];
      var taskById = {};
      for (var ti = 0; ti < tasks.length; ti++) if (tasks[ti] && tasks[ti].id) taskById[tasks[ti].id] = tasks[ti];
      var catAgg = {};
      var weekMinutes = [0, 0, 0, 0, 0, 0, 0];
      var weekCount = [0, 0, 0, 0, 0, 0, 0];
      var activeDays = {};
      var totalMinutes = 0, totalCount = 0;
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        if (!it || typeof it.date !== 'string') continue;
        if (it.kind && it.kind !== 'focus') continue;
        if (it.date < from || it.date > to) continue;
        var m = Math.max(0, Math.floor(Number(it.minutes) || 0));
        if (m <= 0) continue;
        totalMinutes += m;
        totalCount++;
        activeDays[it.date] = true;
        var fc = focusCatOf(it, taskById);
        var catId = fc.id;
        if (!catAgg[catId]) catAgg[catId] = { id: catId, label: fc.label, icon: fc.icon, minutes: 0, count: 0 };
        catAgg[catId].minutes += m;
        catAgg[catId].count++;
        var wd = parseKey(it.date).getDay();
        weekMinutes[wd] += m;
        weekCount[wd]++;
      }
      var categories = Object.keys(catAgg).map(function (id) {
        var c = catAgg[id];
        return {
          id: c.id, label: c.label, icon: c.icon, minutes: c.minutes, count: c.count,
          ratio: totalMinutes ? c.minutes / totalMinutes : 0
        };
      });
      categories.sort(function (a, b) {
        if (b.minutes !== a.minutes) return b.minutes - a.minutes;
        if (b.count !== a.count) return b.count - a.count;
        return a.label < b.label ? -1 : 1;
      });
      var bestWeekday = null;
      for (var d = 0; d < 7; d++) {
        if (weekMinutes[d] > 0 && (!bestWeekday || weekMinutes[d] > bestWeekday.minutes)) {
          bestWeekday = {
            index: d, label: ND.WEEKDAYS[d], full: ND.WEEKDAYS_FULL[d],
            minutes: weekMinutes[d], count: weekCount[d],
            ratio: totalMinutes ? weekMinutes[d] / totalMinutes : 0
          };
        }
      }
      return {
        days: n, from: from, to: to,
        totalMinutes: totalMinutes, totalCount: totalCount,
        activeDays: Object.keys(activeDays).length,
        categories: categories,
        weekdays: weekMinutes, weekdayCounts: weekCount,
        bestWeekday: bestWeekday,
        hasData: totalCount > 0
      };
    },

    /* ── 카테고리별 최근 N일 집중 세션 (1.26.0) — focusRangeStats와 같은 기준 ──
     * catId는 focusRangeStats.categories의 id('general'은 할 일 없음·지워진 할 일).
     * 최근 N일(from~to)의 같은 카테고리 세션만 최신순(완료 시각 내림차순)으로 돌려줍니다. state는 변경하지 않습니다. */
    focusCatSessions: function (state, catId, days, refKey) {
      var n = Math.floor(Number(days));
      if (!(n > 0)) n = 30;
      if (n > 366) n = 366;
      var to = (typeof refKey === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(refKey)) ? refKey : todayKey();
      var from = addDays(to, -(n - 1));
      var cat;
      if (String(catId || 'general') === 'general') {
        cat = { id: 'general', label: '일반 집중', icon: '🎯' };
      } else {
        var cc = ND.categoryById(String(catId));
        cat = { id: cc.id, label: cc.label, icon: cc.icon };
      }
      var want = cat.id;
      var list = (state && Array.isArray(state.focusLog)) ? state.focusLog : [];
      var tasks = (state && Array.isArray(state.tasks)) ? state.tasks : [];
      var taskById = {};
      for (var ti = 0; ti < tasks.length; ti++) if (tasks[ti] && tasks[ti].id) taskById[tasks[ti].id] = tasks[ti];
      var rows = [], totalMinutes = 0;
      for (var i = 0; i < list.length; i++) {
        var it = list[i];
        if (!it || typeof it.date !== 'string') continue;
        if (it.kind && it.kind !== 'focus') continue;
        if (it.date < from || it.date > to) continue;
        var m = Math.max(0, Math.floor(Number(it.minutes) || 0));
        if (m <= 0) continue;
        if (focusCatOf(it, taskById).id !== want) continue;
        totalMinutes += m;
        rows.push({ it: it, i: i });
      }
      rows.sort(function (a, b) {
        var aa = String((a.it && a.it.at) || ''), bb = String((b.it && b.it.at) || '');
        if (aa !== bb) return aa < bb ? 1 : -1;
        return b.i - a.i;
      });
      return {
        catId: cat.id, label: cat.label, icon: cat.icon, days: n, from: from, to: to,
        totalMinutes: totalMinutes, totalCount: rows.length,
        items: rows.map(function (r) { return r.it; }),
        hasData: rows.length > 0
      };
    },

    /* ── 월별 기분 기록 범위 (1.26.0) — 이번 달(current)과 기분 기록이 있는 첫 달(earliest, 없으면 null) ── */
    moodMonthBounds: function (state) {
      var logs = (state && state.logs) || {};
      var cur = todayKey().slice(0, 7);
      var earliest = null;
      Object.keys(logs).forEach(function (k) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(k) || k.slice(0, 7) > cur) return;
        var rec = logs[k];
        if (!rec || !rec.mood) return;
        if (!ND.moodByValue(Number(rec.mood))) return;
        var mk = k.slice(0, 7);
        if (!earliest || mk < earliest) earliest = mk;
      });
      return { current: cur, earliest: earliest };
    },

    /* ── 월 키 이동 (1.26.0) — 'YYYY-MM'을 ±delta개월, 잘못된 값은 null ── */
    shiftMonthKey: function (key, delta) {
      var m = /^(\d{4})-(\d{2})$/.exec(String(key || ''));
      if (!m) return null;
      var d = new Date(Number(m[1]), Number(m[2]) - 1 + (Number(delta) || 0), 1);
      return d.getFullYear() + '-' + pad2(d.getMonth() + 1);
    },

    /* ── 기간별 기분 기록 집계 (1.25.0) — 기록 탭 기분 필터가 실제 있는 기분만 보여 주도록 ── */
    moodRangeStats: function (state, from, to) {
      var logs = (state && state.logs) || {};
      var counts = {};
      var total = 0;
      Object.keys(logs).forEach(function (k) {
        if (typeof from === 'string' && k < from) return;
        if (typeof to === 'string' && k > to) return;
        var rec = logs[k];
        if (!rec || !rec.mood) return;
        var v = Number(rec.mood);
        if (!ND.moodByValue(v)) return;
        counts[v] = (counts[v] || 0) + 1;
        total++;
      });
      var rows = ND.MOODS.map(function (mo) {
        var c = counts[mo.value] || 0;
        return {
          value: mo.value, label: mo.label, short: mo.short, emoji: mo.emoji, color: mo.color,
          count: c, ratio: total ? c / total : 0
        };
      });
      return {
        from: from || null, to: to || null, total: total, counts: counts, rows: rows,
        present: rows.filter(function (r) { return r.count > 0; })
      };
    },

    /* ── 월별 기분 분포 (1.26.0: 연·월을 주면 그 달, 생략하면 이번 달 · 1.27.0: untilDay로 그 달 N일까지만) ── */
    moodMonthStats: function (state, year, month, untilDay) {
      var y = year === undefined ? parseKey(todayKey()).getFullYear() : year;
      var m = month === undefined ? parseKey(todayKey()).getMonth() : month;
      var logs = (state && state.logs) || {};
      var pad = function (n) { return (n < 10 ? '0' : '') + n; };
      var last = new Date(y, m + 1, 0).getDate();
      var upto = last;
      if (untilDay !== undefined && untilDay !== null) {
        var ud = Math.floor(Number(untilDay));
        upto = isFinite(ud) ? Math.max(0, Math.min(last, ud)) : last;
      }
      var today = todayKey();
      var counts = {};
      var total = 0;
      var sum = 0;
      for (var d = 1; d <= upto; d++) {
        var key = y + '-' + pad(m + 1) + '-' + pad(d);
        if (key > today) break;
        var rec = logs[key];
        if (!rec || !rec.mood) continue;
        var v = Number(rec.mood);
        if (!ND.moodByValue(v)) continue;
        counts[v] = (counts[v] || 0) + 1;
        total++;
        sum += v;
      }
      var rows = ND.MOODS.map(function (mo) {
        var c = counts[mo.value] || 0;
        return {
          value: mo.value, label: mo.label, short: mo.short, emoji: mo.emoji, color: mo.color,
          count: c, ratio: total ? c / total : 0
        };
      });
      var top = null;
      rows.forEach(function (r) { if (r.count > 0 && (!top || r.count > top.count)) top = r; });
      return {
        year: y, month: m, total: total, average: total ? sum / total : 0, top: top, rows: rows,
        days: last, dayCount: upto, until: today
      };
    },

    /* ── 전달 대비 기분 변화 (1.27.0) ──────────────────────────────────────
     * 이번 달은 「지난달 같은 기간」(1일~오늘 날짜, 말일 보정)과, 지난 달은 그 전달 전체와 비교합니다.
     * 1.12.0 이번 달 리포트(monthCompare)와 같은 비교 창이며, 기존 moodMonthStats만으로 계산합니다. */
    moodMonthCompare: function (state, year, month) {
      var today = todayKey();
      var tp = parseKey(today);
      var y = (year === undefined || year === null) ? tp.getFullYear() : Number(year);
      var m = (month === undefined || month === null) ? tp.getMonth() : Number(month);
      var isThisMonth = (y === tp.getFullYear() && m === tp.getMonth());
      var cur = Logic.moodMonthStats(state, y, m);
      var py = m === 0 ? y - 1 : y;
      var pm = m === 0 ? 11 : m - 1;
      var prevLast = new Date(py, pm + 1, 0).getDate();
      var prevUpto = isThisMonth ? Math.min(tp.getDate(), prevLast) : prevLast;
      var prev = Logic.moodMonthStats(state, py, pm, prevUpto);
      return {
        year: y, month: m, isThisMonth: isThisMonth,
        prevYear: py, prevMonth: pm, prevLabel: (pm + 1) + '월',
        curTotal: cur.total, prevTotal: prev.total,
        daysDiff: cur.total - prev.total,
        curTop: cur.top, prevTop: prev.top,
        topSame: !!(cur.top && prev.top && cur.top.value === prev.top.value),
        prevHasData: prev.total > 0, hasData: cur.total > 0,
        uptoDay: isThisMonth ? Math.min(tp.getDate(), cur.days) : cur.days, prevUptoDay: prevUpto,
        curAverage: cur.average, prevAverage: prev.average
      };
    },

    /* ── 할 일 카테고리별 완료율 (기간 지정 · 1.12.0에서 분리) ── */
    categoryRangeStats: function (state, from, to) {
      var list = (from && to && from <= to) ? Logic.tasksInRange(state, from, to) : [];
      var by = {};
      list.forEach(function (t) {
        var id = t.category || 'etc';
        if (!by[id]) by[id] = { id: id, total: 0, done: 0 };
        by[id].total++;
        if (t.done) by[id].done++;
      });
      var rows = ND.CATEGORIES.map(function (c) {
        var b = by[c.id];
        if (!b || !b.total) return null;
        return {
          id: c.id, label: c.label, icon: c.icon,
          total: b.total, done: b.done, rate: b.total ? b.done / b.total : 0
        };
      }).filter(Boolean);
      rows.sort(function (a, b) {
        if (b.rate !== a.rate) return b.rate - a.rate;
        if (b.total !== a.total) return b.total - a.total;
        return a.label < b.label ? -1 : 1;
      });
      var total = 0, done = 0;
      rows.forEach(function (r) { total += r.total; done += r.done; });
      return { from: from, to: to, rows: rows, total: total, done: done, rate: total ? done / total : 0 };
    },

    /* ── 이번 달 할 일 카테고리별 완료율 ──────────────── */
    categoryMonthStats: function (state, year, month) {
      var y = year === undefined ? parseKey(todayKey()).getFullYear() : year;
      var m = month === undefined ? parseKey(todayKey()).getMonth() : month;
      var pad = function (n) { return (n < 10 ? '0' : '') + n; };
      var from = y + '-' + pad(m + 1) + '-01';
      var to = y + '-' + pad(m + 1) + '-' + pad(new Date(y, m + 1, 0).getDate());
      var today = todayKey();
      if (today < to) to = today; /* 아직 오지 않은 날은 모수에서 뺍니다 */
      var res = Logic.categoryRangeStats(state, from, to);
      return {
        year: y, month: m, from: from, to: to, rows: res.rows, total: res.total, done: res.done,
        rate: res.rate
      };
    },

    patLine: function (state, target) {
      var pool = (ND.PAT_LINES && ND.PAT_LINES[target]) || ND.PAT_LINES.generic;
      var seed = state.progress.xp + new Date().getMinutes() + (target ? target.length : 0) + Math.floor(Math.random() * 3);
      return pool[Math.abs(seed) % pool.length];
    },

    /* ── 기분 & 한 줄 일기 ─────────────────────────── */
    getLog: function (state, key) {
      return state.logs[key] || null;
    },

    setMood: function (state, key, mood) {
      var rec = state.logs[key] || { mood: null, note: '', updatedAt: null };
      rec.mood = (mood === null || mood === undefined) ? null : Number(mood);
      rec.updatedAt = new Date().toISOString();
      state.logs[key] = rec;
      Logic.evaluateAchievements(state);
      return rec;
    },

    setNote: function (state, key, note) {
      var rec = state.logs[key] || { mood: null, note: '', updatedAt: null };
      rec.note = String(note || '').slice(0, 500);
      rec.updatedAt = new Date().toISOString();
      if (!rec.mood && !rec.note) delete state.logs[key];
      else state.logs[key] = rec;
      Logic.evaluateAchievements(state);
      return rec;
    },

    clearLog: function (state, key) {
      delete state.logs[key];
      return true;
    },

    moodSeries: function (state, days) {
      var out = [];
      var d = addDays(todayKey(), -(days - 1));
      for (var i = 0; i < days; i++) {
        var rec = state.logs[d] || null;
        out.push({ key: d, mood: rec ? rec.mood : null, note: rec ? rec.note : '' });
        d = addDays(d, 1);
      }
      return out;
    },

    /* ── 통계 ───────────────────────────────────────── */
    rangeStats: function (state, fromKey, toKey) {
      var list = Logic.tasksInRange(state, fromKey, toKey);
      var done = list.filter(function (t) { return t.done; }).length;
      return { total: list.length, done: done, rate: list.length ? done / list.length : 0, from: fromKey, to: toKey };
    },

    completedCount: function (state) {
      var n = 0;
      var ledger = state.ledger;
      Object.keys(ledger).forEach(function (k) {
        if (ledger[k].kind === 'task') n++;
      });
      return n;
    },

    habitCompletedCount: function (state) {
      var n = 0;
      Object.keys(state.ledger).forEach(function (k) {
        if (state.ledger[k].kind === 'habit') n++;
      });
      return n;
    },

    dayStreak: function (state) {
      var days = {};
      Object.keys(state.ledger).forEach(function (k) {
        var e = state.ledger[k];
        if (e.kind === 'task' || e.kind === 'habit') {
          if (e.date) days[e.date] = true;
        }
      });
      var streak = 0;
      var d = todayKey();
      var guard = 0;
      if (!days[d]) d = addDays(d, -1);
      while (days[d] && guard < 400) {
        streak++;
        d = addDays(d, -1);
        guard++;
      }
      return streak;
    },

    overview: function (state) {
      var today = todayKey();
      var ws = startOfWeek(today, state.settings.weekStart);
      var ms = startOfMonth(today);
      var todayList = Logic.tasksForDate(state, today);
      var todayDone = todayList.filter(function (t) { return t.done; }).length;
      var week = Logic.rangeStats(state, ws, addDays(ws, 6));
      var month = Logic.rangeStats(state, ms, endOfMonth(today));
      var habitWeek = { scheduled: 0, done: 0 };
      state.habits.forEach(function (h) {
        var s = Logic.habitWeekStats(state, h, today);
        habitWeek.scheduled += s.scheduled;
        habitWeek.done += s.done;
      });
      var habitMonth = { scheduled: 0, done: 0 };
      state.habits.forEach(function (h) {
        var s = Logic.habitMonthStats(state, h, today);
        habitMonth.scheduled += s.scheduled;
        habitMonth.done += s.done;
      });
      var lv = ND.levelInfo(state.progress.xp);
      var moods = Logic.moodSeries(state, 14);
      return {
        today: { key: today, total: todayList.length, done: todayDone, rate: todayList.length ? todayDone / todayList.length : 0 },
        week: week,
        month: month,
        habitWeek: { scheduled: habitWeek.scheduled, done: habitWeek.done, rate: habitWeek.scheduled ? habitWeek.done / habitWeek.scheduled : 0 },
        habitMonth: { scheduled: habitMonth.scheduled, done: habitMonth.done, rate: habitMonth.scheduled ? habitMonth.done / habitMonth.scheduled : 0 },
        completed: Logic.completedCount(state),
        habitCompleted: Logic.habitCompletedCount(state),
        level: lv,
        points: state.progress.points,
        lifetimePoints: state.progress.lifetimePoints,
        bestLevel: state.progress.bestLevel || lv.level,
        dayStreak: Logic.dayStreak(state),
        moods: moods
      };
    },

    /* 최근 7일 완료 그래프 데이터 */
    weekBars: function (state, endKey) {
      var e = endKey || todayKey();
      var out = [];
      for (var i = 6; i >= 0; i--) {
        var k = addDays(e, -i);
        var list = Logic.tasksForDate(state, k);
        var done = list.filter(function (t) { return t.done; }).length;
        out.push({ key: k, weekday: ND.WEEKDAYS[weekdayOf(k)], total: list.length, done: done, rate: list.length ? done / list.length : 0 });
      }
      return out;
    },

    /* ── 주간 리포트 (할 일 + 습관 = 루틴) ──────────── */
    routineStats: function (state, key) {
      var tasks = Logic.tasksForDate(state, key);
      var tasksDone = tasks.filter(function (t) { return t.done; }).length;
      var habits = Logic.habitsForDate(state, key);
      var habitsDone = habits.filter(function (h) { return h.done; }).length;
      var total = tasks.length + habits.length;
      var done = tasksDone + habitsDone;
      return {
        key: key, total: total, done: done, rate: total ? done / total : 0,
        tasksTotal: tasks.length, tasksDone: tasksDone,
        habitsTotal: habits.length, habitsDone: habitsDone
      };
    },

    /* 최근 7일 날짜별 루틴 달성률 + 이번 주 요약 (1.3.0 · 1.19.0 총평·지난주 비교용 확장) */
    weekPeriod: function (state, endKey) {
      var end = endKey || todayKey();
      var days = [];
      var totalDone = 0, totalAll = 0;
      var tasksDone = 0, tasksTotal = 0, habitsDone = 0, habitsTotal = 0;
      for (var i = 6; i >= 0; i--) {
        var k = addDays(end, -i);
        var s = Logic.routineStats(state, k);
        var d = parseKey(k);
        days.push({
          key: k,
          weekday: ND.WEEKDAYS[d.getDay()],
          label: (d.getMonth() + 1) + '/' + d.getDate(),
          dayNum: d.getDate(),
          total: s.total, done: s.done, rate: s.rate,
          tasksTotal: s.tasksTotal, tasksDone: s.tasksDone,
          habitsTotal: s.habitsTotal, habitsDone: s.habitsDone
        });
        totalDone += s.done;
        totalAll += s.total;
        tasksDone += s.tasksDone; tasksTotal += s.tasksTotal;
        habitsDone += s.habitsDone; habitsTotal += s.habitsTotal;
      }

      var active = days.filter(function (d) { return d.total > 0; });
      var avgRate = 0;
      if (active.length) {
        avgRate = active.reduce(function (a, d) { return a + d.rate; }, 0) / active.length;
      }

      /* 이번 주 안에서 가장 길게 이어진 '완료한 날' 연속 */
      var bestStreak = 0, run = 0;
      days.forEach(function (d) {
        if (d.done > 0) { run++; if (run > bestStreak) bestStreak = run; }
        else run = 0;
      });

      var bestDay = null, perfectDays = 0, zeroDays = 0;
      days.forEach(function (d) {
        if (!d.total) return;
        if (d.done === 0) zeroDays++;
        if (d.done === d.total) perfectDays++;
        if (d.done === 0) return;
        if (!bestDay || d.rate > bestDay.rate || (d.rate === bestDay.rate && d.key > bestDay.key)) bestDay = d;
      });

      /* 가장 활발한 요일 — 완료 수가 가장 많은 날(같으면 달성률 → 날짜) */
      var bestWeekday = null;
      days.forEach(function (d) {
        if (!d.done) return;
        if (!bestWeekday || d.done > bestWeekday.done ||
            (d.done === bestWeekday.done && (d.rate > bestWeekday.rate || (d.rate === bestWeekday.rate && d.key > bestWeekday.key)))) {
          bestWeekday = { key: d.key, wd: weekdayOf(d.key), weekday: d.weekday, done: d.done, rate: d.rate };
        }
      });

      /* 가장 잘 지킨 카테고리 — 이번 주 할 일의 카테고리별 완료율 1위 (완료 0이면 없음) */
      var cats = Logic.categoryRangeStats(state, days[0].key, end);
      var topCategory = (cats.rows.length && cats.rows[0].rate > 0) ? cats.rows[0] : null;

      return {
        from: days[0].key, to: end,
        days: days,
        totalDone: totalDone,
        totalAll: totalAll,
        tasksDone: tasksDone, tasksTotal: tasksTotal,
        habitsDone: habitsDone, habitsTotal: habitsTotal,
        rate: totalAll ? totalDone / totalAll : 0,
        avgRate: avgRate,
        activeDays: active.length,
        perfectDays: perfectDays,
        zeroDays: zeroDays,
        bestStreak: bestStreak,
        currentStreak: Logic.dayStreak(state),
        bestDay: bestDay,
        bestWeekday: bestWeekday,
        topCategory: topCategory,
        hasData: totalAll > 0
      };
    },

    /* 최근 7일 리포트 + 지난주(7일 전 같은 요일까지 7일) 비교 */
    weekReport: function (state, endKey) {
      var end = endKey || todayKey();
      var cur = Logic.weekPeriod(state, end);
      var prev = Logic.weekPeriod(state, addDays(end, -7));
      cur.compare = Logic.weekCompare(cur, prev);
      cur.prevFrom = prev.from;
      cur.prevTo = prev.to;
      return cur;
    },

    /* 지난주와 한 줄 비교: 「지난주보다 달성률 +12%p · 완료 +8개」 */
    weekCompare: function (cur, prev) {
      var f = parseKey(prev.from), t = parseKey(prev.to);
      var prevLabel = (f.getMonth() + 1) + '월 ' + f.getDate() + '일~' + (t.getMonth() + 1) + '월 ' + t.getDate() + '일';
      var base = {
        prevLabel: prevLabel, prevFrom: prev.from, prevTo: prev.to,
        prevAvgPct: Math.round(prev.avgRate * 100), prevDone: prev.totalDone,
        prevTotal: prev.totalAll, prevActiveDays: prev.activeDays
      };
      if (!prev.totalAll) {
        base.hasPrev = false;
        base.text = '지난주에는 기록이 없어 비교할 수 없어요.';
        base.rateDiff = 0; base.doneDiff = 0;
        base.short = '지난주 기록 없음';
        return base;
      }
      var rateDiff = Math.round((cur.avgRate - prev.avgRate) * 100);
      var doneDiff = cur.totalDone - prev.totalDone;
      var ratePart = rateDiff > 0 ? '+' + rateDiff + '%p' : (rateDiff < 0 ? rateDiff + '%p' : '그대로');
      var donePart = doneDiff > 0 ? '+' + doneDiff + '개' : (doneDiff < 0 ? doneDiff + '개' : '그대로');
      base.hasPrev = true;
      base.rateDiff = rateDiff;
      base.doneDiff = doneDiff;
      base.text = '지난주보다 달성률 ' + ratePart + ' · 완료 ' + donePart;
      base.short = '달성률 ' + ratePart + ' · 완료 ' + donePart;
      return base;
    },

    /* 이번 주 한 줄 총평 — 조건별 문구 16종 (결정적: 같은 데이터면 같은 문장)
     * 위에서부터 먼저 맞는 조건 하나를 고르고, 문장에는 그 주의 숫자를 담습니다. */
    weekReportLine: function (report) {
      var r = report || {};
      var p = Math.round((r.avgRate || 0) * 100);
      var cmp = r.compare || {};
      var done = r.totalDone || 0;
      var active = r.activeDays || 0;
      var perfect = r.perfectDays || 0;
      var streak = r.bestStreak || 0;
      var bw = r.bestWeekday || null;
      var tc = r.topCategory || null;

      if (!r.totalAll) {
        return { key: 'empty', emoji: '🌱', text: '이번 주는 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?' };
      }
      if (active >= 5 && (r.avgRate || 0) >= 0.9) {
        return { key: 'perfect-week', emoji: '🏆', text: '이번 주 평균 달성률 ' + p + '%! 완벽에 가까운 한 주였어요.' };
      }
      if (active >= 5 && (r.avgRate || 0) >= 0.75) {
        return { key: 'steady-high', emoji: '🌟', text: '평균 달성률 ' + p + '%로 꾸준함이 빛난 한 주였어요.' };
      }
      if (streak >= 7) {
        return { key: 'full-streak', emoji: '🔥', text: '7일 연속 달성! 완료 ' + done + '개로 하루도 빠짐없이 흐름을 이어 갔어요.' };
      }
      if (streak >= 5) {
        return { key: 'streak', emoji: '💫', text: '최고 ' + streak + '일 연속 달성! 흐름을 길게 이어 갔어요.' };
      }
      if (perfect >= 3) {
        return { key: 'perfect-days', emoji: '✨', text: '루틴을 100% 해낸 날이 ' + perfect + '일! 완벽한 날이 많았어요.' };
      }
      if (perfect >= 1) {
        return { key: 'perfect-day', emoji: '🌈', text: '루틴을 100% 해낸 날이 ' + perfect + '일 있었어요. 그날의 집중력이 멋졌어요.' };
      }
      if (tc && tc.rate >= 0.8 && tc.done >= 3) {
        return { key: 'category', emoji: '💪', text: '가장 잘 지킨 건 ' + tc.icon + ' ' + tc.label + '. ' + Math.round(tc.rate * 100) + '% 달성했어요.' };
      }
      if (bw && bw.done >= 4) {
        return { key: 'weekday', emoji: '📅', text: bw.weekday + '요일이 가장 활발했어요. 완료 ' + bw.done + '개를 해냈어요.' };
      }
      if (cmp.hasPrev && cmp.rateDiff >= 5) {
        return { key: 'up-rate', emoji: '📈', text: '지난주보다 달성률 +' + cmp.rateDiff + '%p 올랐어요. 성장하는 한 주였어요.' };
      }
      if (cmp.hasPrev && cmp.doneDiff >= 3) {
        return { key: 'up-done', emoji: '🚀', text: '지난주보다 완료가 +' + cmp.doneDiff + '개 늘었어요. 쌓이는 성과가 보여요.' };
      }
      if (done >= 15) {
        return { key: 'many-done', emoji: '🎯', text: '이번 주 완료 ' + done + '개! 알찬 한 주를 보냈어요.' };
      }
      if (cmp.hasPrev && cmp.rateDiff <= -5) {
        return { key: 'down-rate', emoji: '🌤️', text: '지난주보다 달성률 ' + cmp.rateDiff + '%p. 잠시 쉬어 간 한 주였어요. 다음 주에 다시 이어 가요.' };
      }
      if (cmp.hasPrev && cmp.rateDiff === 0 && cmp.doneDiff === 0) {
        return { key: 'same-pace', emoji: '➖', text: '지난주와 같은 흐름이에요. 평균 달성률 ' + p + '%. 꾸준함도 실력이죠.' };
      }
      if (done > 0) {
        return { key: 'done', emoji: '🌿', text: '완료 ' + done + '개. 작은 실천이 이번 주를 채웠어요.' };
      }
      return { key: 'start', emoji: '🪴', text: '이번 주는 시작 단계예요. 할 일·습관 ' + (r.totalAll || 0) + '개 중 하나만 완료해도 달라지기 시작해요.' };
    },

    /* ── 이번 달 리포트 (1.12.0) ──────────────────────────
     * 새 저장 필드 없이 기존 기록(할 일·습관·기분·일기)만 계산합니다.
     * asOfKey는 기준 날짜(기본 오늘) — 1일·말일 경계를 확인할 때 씁니다. */
    monthPeriod: function (state, year, month, uptoDay) {
      var last = new Date(year, month + 1, 0).getDate();
      var day = Math.max(0, Math.min(last, Number(uptoDay) || 0));
      var days = [];
      var totalAll = 0, totalDone = 0, tasksTotal = 0, tasksDone = 0, habitsTotal = 0, habitsDone = 0;
      var activeDays = 0, perfectDays = 0, scheduledDays = 0, rateSum = 0;
      var bestStreak = 0, run = 0;
      var wdDone = [0, 0, 0, 0, 0, 0, 0];
      for (var i = 1; i <= day; i++) {
        var k = year + '-' + pad2(month + 1) + '-' + pad2(i);
        var s = Logic.routineStats(state, k);
        var wd = parseKey(k).getDay();
        var level = 0;
        if (s.total > 0 && s.done > 0) level = Math.max(1, Math.min(4, Math.round(s.rate * 4)));
        days.push({
          key: k, day: i, wd: wd, weekday: ND.WEEKDAYS[wd],
          total: s.total, done: s.done, rate: s.rate, level: level,
          tasksTotal: s.tasksTotal, tasksDone: s.tasksDone,
          habitsTotal: s.habitsTotal, habitsDone: s.habitsDone
        });
        totalAll += s.total; totalDone += s.done;
        tasksTotal += s.tasksTotal; tasksDone += s.tasksDone;
        habitsTotal += s.habitsTotal; habitsDone += s.habitsDone;
        if (s.total > 0) { scheduledDays++; rateSum += s.rate; }
        if (s.done > 0) { activeDays++; run++; if (run > bestStreak) bestStreak = run; } else { run = 0; }
        /* 달력 히트맵 요약의 '완벽한 날'과 같은 기준 — 4단계(달성률 87.5% 이상) */
        if (s.total > 0 && level === 4) perfectDays++;
        wdDone[wd] += s.done;
      }
      var bestWeekday = null;
      for (var w = 0; w < 7; w++) {
        if (wdDone[w] > 0 && (!bestWeekday || wdDone[w] > bestWeekday.done)) {
          bestWeekday = { wd: w, label: ND.WEEKDAYS[w], done: wdDone[w] };
        }
      }
      return {
        year: year, month: month, lastDay: last, dayCount: day,
        from: year + '-' + pad2(month + 1) + '-01',
        to: year + '-' + pad2(month + 1) + '-' + pad2(day || 1),
        days: days, total: totalAll, done: totalDone,
        rate: totalAll ? totalDone / totalAll : 0,
        avgRate: scheduledDays ? rateSum / scheduledDays : 0,
        scheduledDays: scheduledDays, activeDays: activeDays, perfectDays: perfectDays,
        bestStreak: bestStreak, bestWeekday: bestWeekday, wdDone: wdDone,
        tasksTotal: tasksTotal, tasksDone: tasksDone, habitsTotal: habitsTotal, habitsDone: habitsDone
      };
    },

    monthReport: function (state, year, month, asOfKey) {
      var today = asOfKey || todayKey();
      var tp = parseKey(today);
      var y = (year === undefined || year === null) ? tp.getFullYear() : Number(year);
      var m = (month === undefined || month === null) ? tp.getMonth() : Number(month);
      var last = new Date(y, m + 1, 0).getDate();
      var first = y + '-' + pad2(m + 1) + '-01';
      var isFuture = first > today;
      var isThisMonth = (y === tp.getFullYear() && m === tp.getMonth());
      var uptoDay = isFuture ? 0 : (isThisMonth ? Math.min(last, tp.getDate()) : last);
      var cur = Logic.monthPeriod(state, y, m, uptoDay);
      cur.monthLabel = (m + 1) + '월';
      cur.uptoDay = cur.dayCount;
      cur.isThisMonth = isThisMonth;
      cur.isFuture = isFuture;

      /* 지난달 같은 기간(1일~같은 날짜, 말일 보정은 monthPeriod가 합니다) */
      var py = m === 0 ? y - 1 : y;
      var pm = m === 0 ? 11 : m - 1;
      var prevLast = new Date(py, pm + 1, 0).getDate();
      /* 이번 달이 아직 진행 중이면 같은 날짜까지, 다 지난 달이면 지난달 전체와 비교합니다 */
      var prevDay = cur.dayCount >= cur.lastDay ? prevLast : Math.min(cur.dayCount, prevLast);
      var prev = Logic.monthPeriod(state, py, pm, prevDay);
      prev.monthLabel = (pm + 1) + '월';

      /* 기분 · 일기 */
      var moodCounts = {}, moodTotal = 0, moodSum = 0, diaryDays = 0;
      Object.keys(state.logs).forEach(function (k) {
        if (k < cur.from || k > cur.to) return;
        var rec = state.logs[k];
        if (!rec) return;
        if (rec.mood && ND.moodByValue(Number(rec.mood))) {
          var v = Number(rec.mood);
          moodCounts[v] = (moodCounts[v] || 0) + 1;
          moodTotal++; moodSum += v;
        }
        if (rec.note && rec.note.trim()) diaryDays++;
      });
      var moodRows = ND.MOODS.map(function (mo) {
        var c = moodCounts[mo.value] || 0;
        return {
          value: mo.value, label: mo.label, short: mo.short, emoji: mo.emoji, color: mo.color,
          count: c, ratio: moodTotal ? c / moodTotal : 0
        };
      });
      var topMood = null;
      moodRows.forEach(function (row) { if (row.count > 0 && (!topMood || row.count > topMood.count)) topMood = row; });
      cur.moods = { total: moodTotal, average: moodTotal ? moodSum / moodTotal : 0, top: topMood, rows: moodRows };
      cur.diaryDays = diaryDays;

      /* 카테고리 */
      var cats = cur.dayCount ? Logic.categoryRangeStats(state, cur.from, cur.to) : { rows: [], total: 0, done: 0, rate: 0 };
      cur.categories = cats.rows;
      cur.topCategory = (cats.rows.length && cats.rows[0].rate > 0) ? cats.rows[0] : null;

      cur.hasData = cur.total > 0 || moodTotal > 0 || diaryDays > 0;
      cur.records = cur.done + moodTotal + diaryDays;
      cur.compare = Logic.monthCompare(cur, prev);
      return cur;
    },

    /* 지난달 같은 기간과 한 줄 비교: 「지난달보다 달성률 +12%p · 완료 +8개」 */
    monthCompare: function (cur, prev) {
      var prevLabel = prev.monthLabel + ' 1일' + (prev.dayCount > 1 ? '~' + prev.dayCount + '일' : '');
      var base = {
        prevLabel: prevLabel, prevDayCount: prev.dayCount,
        prevAvgPct: Math.round(prev.avgRate * 100), prevDone: prev.done,
        prevTotal: prev.total, prevHasData: prev.total > 0
      };
      if (!prev.total) {
        base.hasPrev = false;
        base.text = '지난달 같은 기간에는 기록이 없어 비교할 수 없어요.';
        base.rateDiff = 0; base.doneDiff = 0; base.short = '지난달 기록 없음';
        return base;
      }
      var rateDiff = Math.round((cur.avgRate - prev.avgRate) * 100);
      var doneDiff = cur.done - prev.done;
      var ratePart = rateDiff > 0 ? '+' + rateDiff + '%p' : (rateDiff < 0 ? rateDiff + '%p' : '그대로');
      var donePart = doneDiff > 0 ? '+' + doneDiff + '개' : (doneDiff < 0 ? doneDiff + '개' : '그대로');
      base.hasPrev = true;
      base.rateDiff = rateDiff;
      base.doneDiff = doneDiff;
      base.text = '지난달보다 달성률 ' + ratePart + ' · 완료 ' + donePart;
      base.short = '달성률 ' + ratePart + ' · 완료 ' + donePart;
      return base;
    },

    /* 이번 달 한 줄 총평 — 조건별 문구 8종 */
    monthReportLine: function (report) {
      var ml = report.monthLabel || ((report.month + 1) + '월');
      if (!report.hasData) {
        return { emoji: '🌱', text: ml + '은 아직 기록이 없어요. 작은 실천 하나로 시작해 볼까요?' };
      }
      var p = Math.round(report.avgRate * 100);
      if (report.scheduledDays >= 5 && report.avgRate >= 0.8) {
        return { emoji: '🏆', text: '이번 달 루틴 달성률 ' + p + '%! 스스로와의 약속을 정말 잘 지켰어요.' };
      }
      if (report.bestStreak >= 7) {
        return { emoji: '🔥', text: '최고 ' + report.bestStreak + '일 연속 달성! 꾸준함이 한 달을 만들었어요.' };
      }
      if (report.perfectDays >= 3) {
        return { emoji: '✨', text: '완벽한 날이 ' + report.perfectDays + '일! 루틴을 다 해낸 날이 많았어요.' };
      }
      if (report.topCategory && report.topCategory.rate >= 0.8 && report.topCategory.done >= 3) {
        var tc = report.topCategory;
        return { emoji: '💪', text: '가장 잘 지킨 건 ' + tc.icon + ' ' + tc.label + '. ' + Math.round(tc.rate * 100) + '% 달성했어요.' };
      }
      if (report.moods.total >= 5 && report.moods.average >= 4) {
        return { emoji: '🫧', text: '기분 좋은 날이 많았어요. 마음까지 잘 챙긴 한 달이었네요.' };
      }
      if (report.done > 0) {
        return { emoji: '🌿', text: '완료 ' + report.done + '개. 작은 실천이 모여 한 달이 됐어요.' };
      }
      return { emoji: '🌱', text: '이번 달은 시작 단계예요. 하나만 완료해도 달라지기 시작해요.' };
    },

    /* ── 연속 달성 배지 (중복 없이 1회씩) ────────────── */
    grantStreakMilestones: function (state) {
      var streak = Logic.dayStreak(state);
      var out = [];
      for (var i = 0; i < ND.STREAK_MILESTONES.length; i++) {
        var m = ND.STREAK_MILESTONES[i];
        if (streak < m.days) continue;
        var award = Logic.awardOnce(state, 'streak:' + m.days, 0, m.points, 'streak', m.days + '일 연속 달성', todayKey());
        if (award) out.push({ milestone: m, award: award });
      }
      return out;
    },

    streakBadges: function (state) {
      return ND.STREAK_MILESTONES.map(function (m) {
        var rec = state.ledger['streak:' + m.days] || null;
        return { days: m.days, points: m.points, icon: m.icon, name: m.name, desc: m.desc, unlocked: !!rec, at: rec ? rec.at : null };
      });
    },

    hasStreakBadge: function (state, days) {
      return Logic.hasAward(state, 'streak:' + days);
    },

    /* ── 추천 루틴 팩 ───────────────────────────────── */
    normalizeTitle: function (title) {
      return String(title || '').replace(/\s+/g, '').toLowerCase();
    },

    packItems: function (state, packId, key) {
      var pack = ND.packById(packId);
      if (!pack) return [];
      var existing = {};
      Logic.tasksForDate(state, key).forEach(function (t) { existing[Logic.normalizeTitle(t.title)] = true; });
      return pack.items.map(function (it) {
        return { item: it, exists: !!existing[Logic.normalizeTitle(it.title)] };
      });
    },

    addRoutinePack: function (state, packId, key) {
      var pack = ND.packById(packId);
      if (!pack) return { ok: false, errors: ['추천 루틴 팩을 찾지 못했어요.'] };
      var dateKey = key || todayKey();
      if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) return { ok: false, errors: ['날짜를 골라 주세요.'] };
      var existing = {};
      Logic.tasksForDate(state, dateKey).forEach(function (t) { existing[Logic.normalizeTitle(t.title)] = true; });
      var added = [], skipped = [];
      pack.items.forEach(function (it) {
        var nk = Logic.normalizeTitle(it.title);
        if (existing[nk]) { skipped.push(it.title); return; }
        var res = Logic.saveTask(state, {
          title: it.title, date: dateKey, time: it.time || '', priority: it.priority || 'normal',
          category: it.category || 'etc', memo: '', notify: false, repeat: null, steps: Logic.freshSteps(it.steps || [])
        });
        if (res.ok) { added.push(it.title); existing[nk] = true; }
      });
      return { ok: true, pack: pack, date: dateKey, added: added, skipped: skipped };
    },

    /* ── 내 루틴 팩 (1.14.0 · 최대 ND.ROUTINE_PACK_LIMIT개) ──────── */
    routinePackCleanName: function (name) {
      return String(name == null ? '' : name).replace(/\s+/g, ' ').trim().slice(0, ND.ROUTINE_PACK_NAME_MAX);
    },

    /* 빈 이름이면 '내 루틴 1'처럼 아직 쓰지 않은 가장 작은 번호 */
    routinePackDefaultName: function (list) {
      var used = {};
      (list || []).forEach(function (p) { used[p.name] = true; });
      for (var n = 1; n <= 99; n++) {
        if (!used['내 루틴 ' + n]) return '내 루틴 ' + n;
      }
      return '내 루틴 ' + ((list || []).length + 1);
    },

    routinePackById: function (state, id) {
      var list = (state && state.routinePacks) || [];
      for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
      return null;
    },

    /* 항목 정리: 빈 제목은 버리고, 제목 공백 정리·최대 60자, 카테고리·중요도는 아는 값만 · 1.16.0: steps도 담기(체크 해제·새 id) */
    routinePackCleanItems: function (items) {
      var out = [];
      (Array.isArray(items) ? items : []).forEach(function (it) {
        if (!it) return;
        var title = String(it.title == null ? '' : it.title).replace(/\s+/g, ' ').trim().slice(0, ND.ROUTINE_PACK_TITLE_MAX);
        if (!title) return;
        var pr = ['normal', 'important', 'hard'].indexOf(it.priority) >= 0 ? it.priority : 'normal';
        out.push({ title: title, category: ND.categoryById(it.category).id, priority: pr, steps: Logic.freshSteps(it.steps) });
      });
      return out;
    },

    /* 저장(새로 만들기 또는 id 편집) — 이름 최대 20자(비면 '내 루틴 N'), 항목 2~8개, 최대 5팩 */
    saveRoutinePack: function (state, input) {
      if (!Array.isArray(state.routinePacks)) state.routinePacks = [];
      var list = state.routinePacks;
      var inp = input || {};
      var items = Logic.routinePackCleanItems(inp.items);
      var target = inp.id ? Logic.routinePackById(state, inp.id) : null;
      if (inp.id && !target) return { ok: false, code: 'missing', error: '내 루틴 팩을 찾지 못했어요.' };
      if (items.length < ND.ROUTINE_PACK_ITEMS_MIN) {
        return { ok: false, code: 'min', error: '항목은 최소 ' + ND.ROUTINE_PACK_ITEMS_MIN + '개 이상 담아 주세요.' };
      }
      if (items.length > ND.ROUTINE_PACK_ITEMS_MAX) {
        return { ok: false, code: 'max', error: '항목은 최대 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개까지 담을 수 있어요.' };
      }
      var now = new Date().toISOString();
      var clean = Logic.routinePackCleanName(inp.name);
      if (target) {
        if (clean) target.name = clean;
        target.items = items;
        target.updatedAt = now;
        return { ok: true, updated: true, pack: target };
      }
      if (list.length >= ND.ROUTINE_PACK_LIMIT) {
        return { ok: false, code: 'limit', error: '내 루틴 팩은 최대 ' + ND.ROUTINE_PACK_LIMIT + '개까지 저장할 수 있어요. 하나를 지우면 더 만들 수 있어요.' };
      }
      var pack = {
        id: 'rpk_' + Math.random().toString(36).slice(2, 9),
        name: clean || Logic.routinePackDefaultName(list),
        items: items,
        createdAt: now, updatedAt: now
      };
      list.push(pack);
      return { ok: true, updated: false, pack: pack };
    },

    deleteRoutinePack: function (state, id) {
      var list = state.routinePacks || [];
      var next = list.filter(function (p) { return p.id !== id; });
      state.routinePacks = next;
      return { ok: next.length < list.length };
    },

    /* 선택한 날짜에 이미 있는 항목인지 미리 봅니다 */
    routinePackStatus: function (state, packId, key) {
      var pack = Logic.routinePackById(state, packId);
      if (!pack) return [];
      var existing = {};
      Logic.tasksForDate(state, key).forEach(function (t) { existing[Logic.normalizeTitle(t.title)] = true; });
      return (pack.items || []).map(function (it) {
        return { item: it, exists: !!existing[Logic.normalizeTitle(it.title)] };
      });
    },

    /* 내 루틴 팩 원탭 추가 — 같은 날 같은 제목(공백·대소문자 무시)은 건너뜁니다 */
    addMyRoutinePack: function (state, packId, key) {
      var pack = Logic.routinePackById(state, packId);
      if (!pack) return { ok: false, errors: ['내 루틴 팩을 찾지 못했어요.'] };
      var dateKey = key || todayKey();
      if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) return { ok: false, errors: ['날짜를 골라 주세요.'] };
      var existing = {};
      Logic.tasksForDate(state, dateKey).forEach(function (t) { existing[Logic.normalizeTitle(t.title)] = true; });
      var added = [], skipped = [];
      (pack.items || []).forEach(function (it) {
        var nk = Logic.normalizeTitle(it.title);
        if (!nk || existing[nk]) { skipped.push(it.title); return; }
        var res = Logic.saveTask(state, {
          title: it.title, date: dateKey, time: '', priority: it.priority || 'normal',
          category: it.category || 'etc', memo: '', notify: false, repeat: null, steps: Logic.freshSteps(it.steps || [])
        });
        if (res.ok) { added.push(it.title); existing[nk] = true; }
        else skipped.push(it.title);
      });
      return { ok: true, pack: pack, date: dateKey, added: added, skipped: skipped };
    },

    /* ── 업적 ───────────────────────────────────────── */
    evaluateAchievements: function (state) {
      var newly = [];
      var ctx = Logic._achvContext(state);
      for (var i = 0; i < ND.ACHIEVEMENTS.length; i++) {
        var a = ND.ACHIEVEMENTS[i];
        if (state.achievements[a.id]) continue;
        if (Logic._achvCheck(a, state, ctx)) {
          var now = new Date().toISOString();
          state.achievements[a.id] = { at: now, seen: false };
          if (a.points) {
            var key = 'achv:' + a.id;
            if (!Logic.hasAward(state, key)) {
              state.ledger[key] = { xp: 0, points: a.points, kind: 'achv', reason: '업적: ' + a.name, date: todayKey(), at: now };
              state.progress.points += a.points;
              state.progress.lifetimePoints += a.points;
            }
          }
          newly.push(a);
        }
      }
      return newly;
    },

    _achvContext: function (state) {
      var completed = Logic.completedCount(state);
      var bestStreak = 0;
      state.habits.forEach(function (h) {
        var b = Logic.habitBestStreak(state, h);
        if (b > bestStreak) bestStreak = b;
      });
      var moodDays = 0, diaryDays = 0;
      Object.keys(state.logs).forEach(function (k) {
        if (state.logs[k].mood) moodDays++;
        if (state.logs[k].note && state.logs[k].note.trim()) diaryDays++;
      });
      var perfect = false;
      var today = todayKey();
      var checked = [today, addDays(today, -1), addDays(today, -2)];
      for (var i = 0; i < checked.length; i++) {
        if (Logic.hasAward(state, 'daily:' + checked[i])) { perfect = true; break; }
      }
      var roomOwned = state.inventory.owned.filter(function (id) {
        var it = ND.itemById(id);
        return it && ['furniture', 'wallpaper', 'floor', 'background'].indexOf(it.cat) >= 0 && !it.starter;
      }).length;
      return {
        completed: completed,
        bestStreak: bestStreak,
        moodDays: moodDays,
        diaryDays: diaryDays,
        perfect: perfect,
        level: ND.levelInfo(state.progress.xp).level,
        purchases: state.meta.counters.purchases || 0,
        roomOwned: roomOwned,
        lifetimePoints: state.progress.lifetimePoints,
        dayStreak: Logic.dayStreak(state)
      };
    },

    _achvCheck: function (a, state, ctx) {
      switch (a.check) {
        case 'firstTask': return ctx.completed >= 1;
        case 'tasks10': return ctx.completed >= 10;
        case 'tasks50': return ctx.completed >= 50;
        case 'tasks100': return ctx.completed >= 100;
        case 'habitStreak7': return ctx.bestStreak >= 7;
        case 'firstDiary': return ctx.diaryDays >= 1;
        case 'mood7': return ctx.moodDays >= 7;
        case 'perfectDay': return ctx.perfect;
        case 'level5': return ctx.level >= 5;
        case 'level10': return ctx.level >= 10;
        case 'firstPurchase': return ctx.purchases >= 1;
        case 'decorator': return ctx.roomOwned >= 5;
        case 'starCollector': return ctx.lifetimePoints >= 200;
        default: return false;
      }
    },

    achievementList: function (state) {
      return ND.ACHIEVEMENTS.map(function (a) {
        return {
          def: a,
          unlocked: !!state.achievements[a.id],
          at: state.achievements[a.id] ? state.achievements[a.id].at : null,
          seen: state.achievements[a.id] ? state.achievements[a.id].seen : true
        };
      });
    },

    unseenAchievements: function (state) {
      return ND.ACHIEVEMENTS.filter(function (a) {
        var rec = state.achievements[a.id];
        return rec && !rec.seen;
      });
    },

    markAchievementsSeen: function (state) {
      Object.keys(state.achievements).forEach(function (k) { state.achievements[k].seen = true; });
    },

    /* ── 상점 ───────────────────────────────────────── */
    owns: function (state, itemId) {
      return state.inventory.owned.indexOf(itemId) >= 0;
    },

    buyItem: function (state, itemId) {
      var item = ND.itemById(itemId);
      if (!item) return { ok: false, error: '아이템을 찾지 못했어요.' };
      if (Logic.owns(state, itemId)) return { ok: false, error: '이미 가지고 있는 아이템이에요.' };
      var lv = ND.levelInfo(state.progress.xp).level;
      if (item.unlockLevel > lv) return { ok: false, error: '레벨 ' + item.unlockLevel + '부터 살 수 있어요.' };
      if (state.progress.points < item.price) {
        return { ok: false, error: '별 포인트가 ' + (item.price - state.progress.points) + '개 부족해요.' };
      }
      state.progress.points -= item.price;
      state.inventory.owned.push(item.id);
      state.meta.counters.purchases = (state.meta.counters.purchases || 0) + 1;
      var result = { ok: true, item: item, achievements: [] };

      // 자동 장착: 비어 있는 슬롯이면 바로 입히기
      if (['hat', 'glasses', 'top', 'accessory'].indexOf(item.slot) >= 0) {
        if (!state.inventory.equipped[item.slot]) state.inventory.equipped[item.slot] = item.id;
      }
      if (['background', 'wallpaper', 'floor', 'light', 'decorA', 'bed', 'desk', 'chair', 'decorB'].indexOf(item.slot) >= 0) {
        if (!state.inventory.room[item.slot]) state.inventory.room[item.slot] = item.id;
      }
      result.achievements = Logic.evaluateAchievements(state);
      return result;
    },

    equip: function (state, itemId) {
      var item = ND.itemById(itemId);
      if (!item) return { ok: false, error: '아이템을 찾지 못했어요.' };
      if (['hat', 'glasses', 'top', 'accessory'].indexOf(item.slot) < 0) return { ok: false, error: '입을 수 없는 아이템이에요.' };
      if (!Logic.owns(state, itemId)) return { ok: false, error: '아직 가지고 있지 않아요.' };
      if (state.inventory.equipped[item.slot] === itemId) {
        state.inventory.equipped[item.slot] = null;
        return { ok: true, equipped: false, slot: item.slot };
      }
      state.inventory.equipped[item.slot] = itemId;
      return { ok: true, equipped: true, slot: item.slot };
    },

    equipRoom: function (state, itemId) {
      var item = ND.itemById(itemId);
      if (!item) return { ok: false, error: '아이템을 찾지 못했어요.' };
      if (!item.slot || ['background', 'wallpaper', 'floor', 'light', 'decorA', 'bed', 'desk', 'chair', 'decorB'].indexOf(item.slot) < 0) {
        return { ok: false, error: '방에 놓을 수 없는 아이템이에요.' };
      }
      if (!Logic.owns(state, itemId)) return { ok: false, error: '아직 가지고 있지 않아요.' };
      state.inventory.room[item.slot] = itemId;
      state.meta.counters.roomsChanged = (state.meta.counters.roomsChanged || 0) + 1;
      return { ok: true, slot: item.slot };
    },

    clearRoomSlot: function (state, slot) {
      if (slot === 'wallpaper' || slot === 'floor' || slot === 'background') return { ok: false, error: '기본 배경은 비울 수 없어요.' };
      state.inventory.room[slot] = null;
      return { ok: true };
    },

    resetRoom: function (state) {
      var defaults = {
        background: 'bg_room', wallpaper: 'wp_cream', floor: 'fl_wood',
        light: 'fd_light_basic', decorA: 'fd_decor_plant', bed: 'fd_bed_basic',
        desk: 'fd_desk_basic', chair: 'fd_chair_basic', decorB: null
      };
      var room = {};
      Object.keys(defaults).forEach(function (slot) {
        var id = defaults[slot];
        room[slot] = (id && Logic.owns(state, id)) ? id : null;
      });
      state.inventory.room = room;
      return { ok: true };
    },

    applyTheme: function (state, itemId) {
      var item = ND.itemById(itemId);
      if (!item || item.cat !== 'theme') return { ok: false, error: '테마를 찾지 못했어요.' };
      if (!Logic.owns(state, itemId)) return { ok: false, error: '아직 가지고 있지 않은 테마예요.' };
      state.settings.accent = item.themeId;
      return { ok: true, accent: item.themeId };
    },

    currentThemeItem: function (state) {
      for (var i = 0; i < ND.SHOP.length; i++) {
        var it = ND.SHOP[i];
        if (it.cat === 'theme' && it.themeId === state.settings.accent) return it;
      }
      return null;
    },

    /* ── 연말 시즌 · 결산 ─────────────────────────────── */
    seasonState: function (key) {
      var k = key || todayKey();
      var d = parseKey(k);
      var y = d.getFullYear();
      var m = d.getMonth() + 1;
      var ry = ND.SEASON.reviewYear;
      var gy = ND.SEASON.goalYear;
      if (y === ry && m === ND.SEASON.fromMonth) return { active: true, phase: 'december', reviewYear: ry, goalYear: gy, key: k };
      if (y === ry + 1 && m === ND.SEASON.toMonth) return { active: true, phase: 'january', reviewYear: ry, goalYear: gy, key: k };
      return { active: false, phase: 'off', reviewYear: ry, goalYear: gy, key: k };
    },

    /* 홈 카드용 가벼운 집계 (원장·기록만 훑습니다) */
    yearQuickStats: function (state, year) {
      var y = Number(year) || ND.SEASON.reviewYear;
      var prefix = y + '-';
      var tasks = 0, habit = 0, points = 0, xp = 0;
      Object.keys(state.ledger).forEach(function (k) {
        var e = state.ledger[k];
        if (!e || !e.date || e.date.indexOf(prefix) !== 0) return;
        if (e.kind === 'task') tasks++;
        if (e.kind === 'habit') habit++;
        points += e.points || 0;
        xp += e.xp || 0;
      });
      var moodDays = 0, diaryDays = 0;
      Object.keys(state.logs).forEach(function (k) {
        if (k.indexOf(prefix) !== 0) return;
        var rec = state.logs[k];
        if (rec && rec.mood) moodDays++;
        if (rec && rec.note && rec.note.trim()) diaryDays++;
      });
      return { year: y, tasks: tasks, habits: habit, points: points, xp: xp, moodDays: moodDays, diaryDays: diaryDays };
    },

    /* 2026 돌아보기: 저장된 기록에서 한 해를 계산합니다. */
    yearReview: function (state, year) {
      var y = Number(year) || ND.SEASON.reviewYear;
      var from = y + '-01-01';
      var to = y + '-12-31';
      var today = todayKey();
      var upto = to > today ? today : to;
      var result = {
        year: y, from: from, to: to, upto: upto, started: upto >= from,
        hasData: false, hasEnough: false,
        tasks: { total: 0, done: 0, rate: 0 },
        activeDays: 0, bestDayStreak: 0, bestDayFrom: '', bestDayTo: '',
        categories: [], topCategory: null,
        habits: { count: 0, scheduled: 0, done: 0, rate: 0, bestStreak: 0, bestHabit: null },
        moods: { total: 0, top: null, list: [], positiveRatio: 0 },
        diaries: 0,
        xp: { earned: 0, level: 1, bestLevel: 1, pointsEarned: 0 },
        spent: { total: 0, wear: 0, room: 0, theme: 0 },
        achievements: [], achievementCount: 0,
        months: [], bestMonth: null,
        weekdays: [], bestWeekday: null,
        records: 0
      };
      if (!result.started) return result;

      var tasks = Logic.tasksInRange(state, from, upto);
      var doneTasks = tasks.filter(function (t) { return t.done; });
      result.tasks.total = tasks.length;
      result.tasks.done = doneTasks.length;
      result.tasks.rate = tasks.length ? doneTasks.length / tasks.length : 0;

      var months = [], weekdays = [], i;
      for (i = 0; i < 12; i++) months.push({ month: i + 1, label: (i + 1) + '월', done: 0, active: 0 });
      for (i = 0; i < 7; i++) weekdays.push({ wd: i, label: ND.WEEKDAYS[i], done: 0 });
      var catMap = {};
      var activeMap = {};
      doneTasks.forEach(function (t) {
        var d = parseKey(t.date);
        months[d.getMonth()].done++;
        weekdays[d.getDay()].done++;
        activeMap[t.date] = true;
        var c = t.category || 'etc';
        catMap[c] = (catMap[c] || 0) + 1;
      });
      result.months = months;
      result.weekdays = weekdays;

      var cdefs = ND.CATEGORIES.map(function (c) {
        var n = catMap[c.id] || 0;
        return { id: c.id, label: c.label, icon: c.icon, count: n, ratio: doneTasks.length ? n / doneTasks.length : 0 };
      }).filter(function (c) { return c.count > 0; });
      cdefs.sort(function (a, b) { return b.count - a.count; });
      result.categories = cdefs;
      result.topCategory = cdefs.length ? cdefs[0] : null;

      var bestM = null;
      months.forEach(function (m) { if (m.done > 0 && (!bestM || m.done > bestM.done)) bestM = m; });
      result.bestMonth = bestM;
      var bestW = null;
      weekdays.forEach(function (w) { if (w.done > 0 && (!bestW || w.done > bestW.done)) bestW = w; });
      result.bestWeekday = bestW;

      /* 습관: 달성률 · 최장 연속 */
      var hs = { count: 0, scheduled: 0, done: 0, bestStreak: 0, bestHabit: null };
      state.habits.forEach(function (h) {
        hs.count++;
        var st = Logic.habitRangeStats(state, h, from, upto);
        hs.scheduled += st.scheduled;
        hs.done += st.done;
        var run = 0, best = 0, d = from, guard = 0;
        var created = h.createdAt ? keyOf(new Date(h.createdAt)) : from;
        if (created > d) d = created;
        while (d <= upto && guard < 400) {
          if (Logic.habitScheduled(h, d)) {
            if (Logic.habitDone(state, h, d)) { run++; if (run > best) best = run; }
            else run = 0;
          }
          d = addDays(d, 1);
          guard++;
        }
        if (best > hs.bestStreak) { hs.bestStreak = best; hs.bestHabit = h.title; }
        Object.keys(state.habitLog).forEach(function (k) {
          if (k.indexOf(h.id + '|') !== 0) return;
          var day = k.split('|')[1];
          if (day >= from && day <= upto && state.habitLog[k].done) activeMap[day] = true;
        });
      });
      hs.rate = hs.scheduled ? hs.done / hs.scheduled : 0;
      result.habits = hs;

      /* 기분 · 일기 */
      var moodCounts = {};
      var moodTotal = 0, positive = 0;
      Object.keys(state.logs).forEach(function (k) {
        if (k < from || k > upto) return;
        var rec = state.logs[k];
        if (!rec) return;
        if (rec.mood) {
          moodCounts[rec.mood] = (moodCounts[rec.mood] || 0) + 1;
          moodTotal++;
          if (rec.mood >= 4) positive++;
          activeMap[k] = true;
        }
        if (rec.note && rec.note.trim()) {
          result.diaries++;
          activeMap[k] = true;
        }
      });
      var moodList = ND.MOODS.map(function (m) {
        var n = moodCounts[m.value] || 0;
        return { value: m.value, label: m.label, short: m.short, emoji: m.emoji, color: m.color, count: n, ratio: moodTotal ? n / moodTotal : 0 };
      });
      var topMood = null;
      moodList.forEach(function (m) { if (m.count > 0 && (!topMood || m.count > topMood.count)) topMood = m; });
      result.moods = { total: moodTotal, top: topMood, list: moodList, positiveRatio: moodTotal ? positive / moodTotal : 0 };

      /* 원장: 연도 안의 경험치·별 */
      Object.keys(state.ledger).forEach(function (k) {
        var e = state.ledger[k];
        if (!e || !e.date || e.date < from || e.date > upto) return;
        result.xp.earned += e.xp || 0;
        result.xp.pointsEarned += e.points || 0;
        if ((e.kind === 'task' || e.kind === 'habit') && e.date) activeMap[e.date] = true;
      });
      var lv = ND.levelInfo(state.progress.xp);
      result.xp.level = lv.level;
      result.xp.bestLevel = Math.max(state.progress.bestLevel || 1, lv.level);

      /* 업적 */
      Object.keys(state.achievements).forEach(function (id) {
        var a = ND.achievementById(id);
        var rec = state.achievements[id];
        if (!a || !rec || !rec.at) return;
        if (rec.at.slice(0, 10) >= from && rec.at.slice(0, 10) <= upto) {
          result.achievements.push({ id: id, name: a.name, icon: a.icon, points: a.points, at: rec.at });
          activeMap[rec.at.slice(0, 10)] = true;
        }
      });
      result.achievementCount = result.achievements.length;

      /* 구매(별 포인트 사용): 보유 아이템 가격 합계 */
      state.inventory.owned.forEach(function (id) {
        var it = ND.itemById(id);
        if (!it || it.starter || !it.price) return;
        result.spent.total += it.price;
        if (['hat', 'glasses', 'top', 'accessory'].indexOf(it.cat) >= 0) result.spent.wear += it.price;
        else if (it.cat === 'theme') result.spent.theme += it.price;
        else result.spent.room += it.price;
      });

      months.forEach(function (m) {
        var prefix = y + '-' + pad2(m.month) + '-';
        m.active = 0;
        Object.keys(activeMap).forEach(function (k) { if (k.indexOf(prefix) === 0) m.active++; });
      });

      /* 활동일 · 최장 연속 */
      var days = Object.keys(activeMap).sort();
      result.activeDays = days.length;
      var streak = 0, bestStart = '', bestEnd = '', curStart = '', prev = null;
      days.forEach(function (k) {
        if (prev && diffDays(prev, k) === 1) {
          streak++;
        } else {
          streak = 1;
          curStart = k;
        }
        if (streak > result.bestDayStreak) {
          result.bestDayStreak = streak;
          bestStart = curStart;
          bestEnd = k;
        }
        prev = k;
      });
      result.bestDayFrom = bestStart;
      result.bestDayTo = bestEnd;

      result.records = doneTasks.length + hs.done + result.diaries + moodTotal;
      result.hasData = result.records > 0;
      result.hasEnough = result.records >= 5;
      return result;
    },

    /* 올해의 한 줄 (조건 → 문구 템플릿 8종) */
    reviewLine: function (review, state) {
      var y = review.year;
      var name = (state && state.profile && state.profile.characterName) ? state.profile.characterName : '캐릭터';
      if (!review.hasData) {
        return { emoji: '🌱', text: y + '년은 아직 기록이 적어요. 남은 날들에 작은 실천 하나씩 남겨볼까요?' };
      }
      if (review.tasks.done >= 150) {
        return { emoji: '🏆', text: review.tasks.done + '번의 완료! 정말 대단한 한 해였어요.' };
      }
      if (review.habits.scheduled >= 20 && review.habits.rate >= 0.75) {
        return { emoji: '🔥', text: '습관 달성률 ' + Math.round(review.habits.rate * 100) + '%. 꾸준함이 빛난 한 해였어요.' };
      }
      if (review.diaries >= 30) {
        return { emoji: '📖', text: '마음의 기록 ' + review.diaries + '일. 스스로를 잘 돌본 한 해였어요.' };
      }
      if (review.bestMonth && review.bestMonth.done >= 15) {
        return { emoji: '📅', text: review.bestMonth.month + '월에 가장 많이 움직였어요. 그 기세를 기억해요.' };
      }
      if (review.moods.top && review.moods.total >= 10 && review.moods.top.value >= 4) {
        return { emoji: '🫧', text: '기분 좋은 날이 ' + review.moods.top.count + '일. 따뜻한 한 해였네요.' };
      }
      if (review.tasks.done > 0) {
        return { emoji: '✨', text: '작은 실천 ' + review.tasks.done + '개가 모여 ' + y + '년이 됐어요.' };
      }
      return { emoji: '🎄', text: '한 해의 마지막 페이지를 넘기면, 새해 첫 장이 기다려요.' };
    },

    reviewCharacterLine: function (state) {
      var ch = ND.characterById(state.profile.characterId);
      var pool = (ch.lines && ch.lines.review) || ch.lines.idle;
      var seed = ND.SEASON.reviewYear + (state.progress.points || 0);
      return pool[Math.abs(seed) % pool.length];
    },

    markReviewSeen: function (state, year) {
      if (!state.meta.reviewSeen) state.meta.reviewSeen = {};
      state.meta.reviewSeen[String(year)] = new Date().toISOString();
      return true;
    },

    /* ── 2027 목표 ───────────────────────────────────── */
    habitById: function (state, id) {
      for (var i = 0; i < state.habits.length; i++) if (state.habits[i].id === id) return state.habits[i];
      return null;
    },

    goalById: function (state, id) {
      if (!Array.isArray(state.goals)) return null;
      for (var i = 0; i < state.goals.length; i++) if (state.goals[i].id === id) return state.goals[i];
      return null;
    },

    goalList: function (state) {
      var list = Array.isArray(state.goals) ? state.goals.slice() : [];
      list.sort(function (a, b) {
        var ad = a.status === 'done' ? 1 : 0, bd = b.status === 'done' ? 1 : 0;
        if (ad !== bd) return ad - bd;
        return (a.createdAt || '') < (b.createdAt || '') ? -1 : 1;
      });
      return list;
    },

    saveGoal: function (state, data) {
      var errors = [];
      var title = String(data.title || '').trim();
      if (!title) errors.push('목표를 한 문장으로 적어 주세요.');
      if (title.length > 80) title = title.slice(0, 80);
      if (!Array.isArray(state.goals)) state.goals = [];
      var existing = data.id ? Logic.goalById(state, data.id) : null;
      if (data.id && !existing) errors.push('목표를 찾지 못했어요.');
      if (!data.id) {
        var active = state.goals.filter(function (g) { return g.status !== 'done'; }).length;
        if (active >= ND.GOAL_LIMIT) errors.push('목표는 최대 ' + ND.GOAL_LIMIT + '개까지 세울 수 있어요.');
      }
      if (errors.length) return { ok: false, errors: errors };

      var now = new Date().toISOString();
      var habitIds = (Array.isArray(data.habitIds) ? data.habitIds : []).filter(function (id) {
        return !!Logic.habitById(state, id);
      });
      var fields = {
        title: title,
        category: ND.categoryById(data.category || 'self').id,
        reason: String(data.reason || '').slice(0, 300),
        dueDate: /^\d{4}-\d{2}-\d{2}$/.test(data.dueDate || '') ? data.dueDate : (ND.GOAL_DEFAULT_DUE || '2027-12-31'),
        habitIds: habitIds,
        linkCategory: data.linkCategory !== false,
        progressMode: data.progressMode === 'manual' ? 'manual' : 'auto',
        manual: Math.max(0, Math.min(100, Math.round(Number(data.manual) || 0))),
        updatedAt: now
      };
      if (existing) {
        Object.keys(fields).forEach(function (k) { existing[k] = fields[k]; });
        return { ok: true, id: existing.id, goal: existing, created: false };
      }
      var goal = {
        id: uid('goal'),
        createdAt: now,
        status: 'active',
        doneAt: null
      };
      Object.keys(fields).forEach(function (k) { goal[k] = fields[k]; });
      state.goals.push(goal);
      return { ok: true, id: goal.id, goal: goal, created: true };
    },

    deleteGoal: function (state, id) {
      if (!Array.isArray(state.goals)) return { ok: false };
      var idx = -1;
      for (var i = 0; i < state.goals.length; i++) if (state.goals[i].id === id) { idx = i; break; }
      if (idx < 0) return { ok: false, error: '목표를 찾지 못했어요.' };
      state.goals.splice(idx, 1);
      return { ok: true };
    },

    toggleGoalDone: function (state, id) {
      var g = Logic.goalById(state, id);
      if (!g) return { ok: false, error: '목표를 찾지 못했어요.' };
      var done = g.status !== 'done';
      g.status = done ? 'done' : 'active';
      g.doneAt = done ? new Date().toISOString() : null;
      g.updatedAt = g.doneAt || new Date().toISOString();
      return { ok: true, done: done, goal: g };
    },

    setGoalManual: function (state, id, value) {
      var g = Logic.goalById(state, id);
      if (!g) return { ok: false, error: '목표를 찾지 못했어요.' };
      g.manual = Math.max(0, Math.min(100, Math.round(Number(value) || 0)));
      g.progressMode = 'manual';
      g.updatedAt = new Date().toISOString();
      return { ok: true, goal: g };
    },

    goalProgress: function (state, goal, today) {
      var t = today || todayKey();
      var start = goal.createdAt ? keyOf(new Date(goal.createdAt)) : t;
      var end = (goal.dueDate && goal.dueDate < t) ? goal.dueDate : t;
      if (end < start) end = start;
      var habitDone = 0, habitScheduled = 0, linkedHabits = 0;
      (goal.habitIds || []).forEach(function (hid) {
        var h = Logic.habitById(state, hid);
        if (!h) return;
        linkedHabits++;
        var s = Logic.habitRangeStats(state, h, start, end);
        habitDone += s.done;
        habitScheduled += s.scheduled;
      });
      var taskDone = 0, taskTotal = 0;
      if (goal.linkCategory) {
        var list = Logic.tasksInRange(state, start, end).filter(function (x) { return x.category === goal.category; });
        taskTotal = list.length;
        taskDone = list.filter(function (x) { return x.done; }).length;
      }
      var autoTotal = habitScheduled + taskTotal;
      var autoDone = habitDone + taskDone;
      var source = 'auto';
      var ratio;
      if (goal.status === 'done') {
        ratio = 1; source = 'done';
      } else if (goal.progressMode === 'manual') {
        ratio = Math.max(0, Math.min(100, Number(goal.manual) || 0)) / 100; source = 'manual';
      } else if (autoTotal > 0) {
        ratio = autoDone / autoTotal;
      } else {
        ratio = 0; source = 'none';
      }
      return {
        ratio: ratio, percent: Math.round(ratio * 100), source: source,
        habitDone: habitDone, habitScheduled: habitScheduled, linkedHabits: linkedHabits,
        taskDone: taskDone, taskTotal: taskTotal, autoTotal: autoTotal, autoDone: autoDone,
        start: start, end: end
      };
    },

    goalDetailText: function (progress) {
      if (progress.source === 'done') return '완료한 목표예요';
      if (progress.source === 'manual') return '직접 맞춘 진행률';
      if (progress.source === 'none') return '연결된 습관·할 일 기록이 아직 없어요';
      var parts = [];
      if (progress.habitScheduled) parts.push('습관 ' + progress.habitDone + '/' + progress.habitScheduled);
      if (progress.taskTotal) parts.push('할 일 ' + progress.taskDone + '/' + progress.taskTotal);
      return parts.length ? parts.join(' · ') + ' 자동 계산' : '연결된 기록이 아직 없어요';
    },

    /* ── 1.22.0 목표 상세 — 진행률 · 연결한 습관 · 할 일 · 이유 ─────
     * 기존 state.goals · state.habits · state.habitLog · state.tasks만 읽어 계산합니다.
     * 새 저장 필드 없음 · state를 바꾸지 않는 읽기 전용입니다.
     * 진행률은 기존 goalProgress를 그대로 쓰고, 연결한 습관의 이번 주·이번 달·최근 30일 달성률과
     * 습관별 연속 일수·최근 7일/30일 달성률·오늘 완료 여부, 같은 카테고리 할 일 목록을 모읍니다. */
    goalDetail: function (state, goal, today) {
      if (!goal) return null;
      var t = today || todayKey();
      var p = Logic.goalProgress(state, goal, t);
      var cat = ND.categoryById(goal.category);
      var createdKey = goal.createdAt ? keyOf(new Date(goal.createdAt)) : t;
      var due = (goal.dueDate && /^\d{4}-\d{2}-\d{2}$/.test(goal.dueDate)) ? goal.dueDate : (ND.GOAL_DEFAULT_DUE || '2027-12-31');
      var done = goal.status === 'done';
      var daysLeft = diffDays(t, due);
      var dateLabel = function (k) {
        var dd = parseKey(k);
        return dd.getFullYear() + '.' + pad2(dd.getMonth() + 1) + '.' + pad2(dd.getDate());
      };
      var ddayLabel, ddayState, ddayHint;
      if (done) {
        ddayState = 'done';
        var doneKey = goal.doneAt ? keyOf(new Date(goal.doneAt)) : t;
        ddayLabel = (parseKey(doneKey).getMonth() + 1) + '월 ' + parseKey(doneKey).getDate() + '일 달성';
        ddayHint = '목표를 이뤘어요. 되돌리기를 누르면 다시 진행 중으로 바뀌어요.';
      } else if (daysLeft > 0) {
        ddayState = 'active';
        ddayLabel = 'D-' + daysLeft;
        ddayHint = '목표일까지 ' + daysLeft + '일 남았어요.';
      } else if (daysLeft === 0) {
        ddayState = 'today';
        ddayLabel = 'D-DAY';
        ddayHint = '오늘이 목표일이에요. 여기까지의 기록을 돌아봐요.';
      } else {
        ddayState = 'over';
        ddayLabel = 'D+' + (-daysLeft);
        ddayHint = '목표일에서 ' + (-daysLeft) + '일 지났어요. 조금만 더 이어가요.';
      }

      var habits = [];
      (goal.habitIds || []).forEach(function (hid) {
        var h = Logic.habitById(state, hid);
        if (!h) return;
        var hd = Logic.habitDetail(state, h, t);
        var l7 = Logic.habitRangeStats(state, h, addDays(t, -6), t);
        var hc = ND.categoryById(h.category || 'health');
        habits.push({
          id: h.id, title: h.title, category: h.category || 'health',
          categoryIcon: hc.icon, categoryLabel: hc.label, daysLabel: hd.daysLabel,
          streak: hd.streak, bestStreak: hd.bestStreak,
          last7: { scheduled: l7.scheduled, done: l7.done, rate: l7.rate, pct: l7.scheduled ? Math.round(l7.rate * 100) : null },
          last30: hd.last30,
          scheduledToday: hd.scheduledToday, doneToday: hd.doneToday, restToday: hd.restToday,
          todayState: hd.doneToday ? 'done' : (hd.restToday ? 'rest' : 'todo'),
          todayLabel: hd.doneToday ? '오늘 완료' : (hd.restToday ? '오늘은 쉬는 날' : '오늘 미완료')
        });
      });

      var ws = startOfWeek(t, (state && state.settings && state.settings.weekStart === 0) ? 0 : 1);
      var monthFrom = startOfMonth(t), monthTo = endOfMonth(t);
      var agg = function (fromKey, toKey) {
        var dd = 0, sd = 0;
        habits.forEach(function (item) {
          var h = Logic.habitById(state, item.id);
          if (!h) return;
          var s = Logic.habitRangeStats(state, h, fromKey, toKey);
          dd += s.done; sd += s.scheduled;
        });
        return { scheduled: sd, done: dd, rate: sd ? dd / sd : 0, pct: sd ? Math.round(dd / sd * 100) : null };
      };
      var week = agg(ws, addDays(ws, 6));
      var month = agg(monthFrom, monthTo);
      var last30 = agg(addDays(t, -29), t);

      var linkCategory = goal.linkCategory !== false;
      var taskList = [];
      if (linkCategory) {
        taskList = Logic.tasksInRange(state, p.start, p.end).filter(function (x) { return x.category === goal.category; });
      }
      var taskDone = taskList.filter(function (x) { return x.done; }).length;
      var recentTasks = taskList.slice().sort(function (a, b) {
        var ad = a.done ? 1 : 0, bd = b.done ? 1 : 0;
        if (ad !== bd) return ad - bd;
        if (a.date !== b.date) return a.date < b.date ? 1 : -1;
        return (a.time || '') < (b.time || '') ? -1 : 1;
      }).slice(0, 5).map(function (x) {
        return { id: x.id, title: x.title, date: x.date, done: !!x.done };
      });

      return {
        goalId: goal.id, title: goal.title, category: cat.id, categoryIcon: cat.icon, categoryLabel: cat.label,
        reason: goal.reason || '',
        done: done, status: done ? 'done' : 'active',
        createdAtKey: createdKey, dueDate: due,
        periodLabel: dateLabel(createdKey) + ' ~ ' + dateLabel(due),
        daysLeft: daysLeft, ddayLabel: ddayLabel, ddayState: ddayState, ddayHint: ddayHint,
        progressMode: goal.progressMode === 'manual' ? 'manual' : 'auto',
        linkCategory: linkCategory,
        progress: p, progressText: Logic.goalDetailText(p),
        habits: habits, habitCount: habits.length,
        week: week, month: month, last30: last30,
        tasks: recentTasks, taskTotal: taskList.length, taskDone: taskDone
      };
    },

    addHabitFromTemplate: function (state, templateId) {
      var tpl = ND.habitTemplateById(templateId);
      if (!tpl) return { ok: false, error: '추천 습관을 찾지 못했어요.' };
      var dup = state.habits.some(function (h) { return h.title === tpl.title; });
      if (dup) return { ok: false, duplicate: true, error: '이미 같은 습관이 있어요.' };
      var res = Logic.saveHabit(state, { title: tpl.title, days: tpl.days.slice(), category: tpl.category });
      if (!res.ok) return res;
      return { ok: true, id: res.id, title: tpl.title, template: tpl };
    },

    /* ── 방 테마 세트 ─────────────────────────────────── */
    roomSetStatus: function (state, setId) {
      var set = ND.roomSetById(setId);
      if (!set) return null;
      var slots = Object.keys(set.items);
      var missing = [], owned = 0, active = true;
      slots.forEach(function (slot) {
        var id = set.items[slot];
        if (Logic.owns(state, id)) owned++;
        else missing.push(id);
        if (!state.inventory.room || state.inventory.room[slot] !== id) active = false;
      });
      return { set: set, slots: slots, owned: owned, total: slots.length, missing: missing, active: active };
    },

    applyRoomSet: function (state, setId) {
      var status = Logic.roomSetStatus(state, setId);
      if (!status) return { ok: false, error: '테마 세트를 찾지 못했어요.' };
      if (status.missing.length) {
        return { ok: false, code: 'missing', missing: status.missing, set: status.set };
      }
      status.slots.forEach(function (slot) { state.inventory.room[slot] = status.set.items[slot]; });
      state.inventory.roomSet = status.set.id;
      state.meta.counters.roomsChanged = (state.meta.counters.roomsChanged || 0) + 1;
      return { ok: true, setId: status.set.id, applied: status.slots };
    },

    /* ── 내 방·내 코디 프리셋 (1.10.0 · 각 최대 ND.PRESET_LIMIT개) ── */
    presetCleanName: function (name) {
      return String(name == null ? '' : name).replace(/\s+/g, ' ').trim().slice(0, 20);
    },

    /* 빈 이름이면 '내 방 1'·'내 코디 1' 처럼 아직 쓰지 않은 가장 작은 번호 */
    presetDefaultName: function (prefix, list) {
      var used = {};
      (list || []).forEach(function (p) { used[p.name] = true; });
      for (var n = 1; n <= 99; n++) {
        if (!used[prefix + ' ' + n]) return prefix + ' ' + n;
      }
      return prefix + ' ' + ((list || []).length + 1);
    },

    roomPresetSnapshot: function (state) {
      var room = (state.inventory && state.inventory.room) || {};
      var out = {};
      ND.ROOM_PRESET_SLOTS.forEach(function (slot) { out[slot] = room[slot] || null; });
      return out;
    },

    outfitPresetSnapshot: function (state) {
      var eq = (state.inventory && state.inventory.equipped) || {};
      var out = {};
      ND.OUTFIT_SLOTS.forEach(function (slot) { out[slot] = eq[slot] || null; });
      return out;
    },

    roomPresetById: function (state, id) {
      var list = state.roomPresets || [];
      for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
      return null;
    },

    outfitPresetById: function (state, id) {
      var list = state.outfitPresets || [];
      for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
      return null;
    },

    /* 저장: id 지정 또는 같은 이름이면 덮어쓰기, 아니면 새로 추가(최대 3개) */
    saveRoomPreset: function (state, name, id) {
      if (!Array.isArray(state.roomPresets)) state.roomPresets = [];
      var list = state.roomPresets;
      var clean = Logic.presetCleanName(name);
      var now = new Date().toISOString();
      var target = id ? Logic.roomPresetById(state, id) : null;
      if (!target && clean) {
        for (var i = 0; i < list.length; i++) if (list[i].name === clean) { target = list[i]; break; }
      }
      if (target) {
        if (clean) target.name = clean;
        target.room = Logic.roomPresetSnapshot(state);
        target.updatedAt = now;
        return { ok: true, overwritten: true, preset: target };
      }
      if (list.length >= ND.PRESET_LIMIT) {
        return { ok: false, code: 'limit', error: '내 방 프리셋은 최대 ' + ND.PRESET_LIMIT + '개까지 저장할 수 있어요. 같은 이름으로 저장하면 덮어써요.' };
      }
      var preset = {
        id: 'rp_' + Math.random().toString(36).slice(2, 9),
        name: clean || Logic.presetDefaultName('내 방', list),
        room: Logic.roomPresetSnapshot(state),
        createdAt: now, updatedAt: now
      };
      list.push(preset);
      return { ok: true, overwritten: false, preset: preset };
    },

    saveOutfitPreset: function (state, name, id) {
      if (!Array.isArray(state.outfitPresets)) state.outfitPresets = [];
      var list = state.outfitPresets;
      var clean = Logic.presetCleanName(name);
      var now = new Date().toISOString();
      var target = id ? Logic.outfitPresetById(state, id) : null;
      if (!target && clean) {
        for (var i = 0; i < list.length; i++) if (list[i].name === clean) { target = list[i]; break; }
      }
      if (target) {
        if (clean) target.name = clean;
        target.equipped = Logic.outfitPresetSnapshot(state);
        target.updatedAt = now;
        return { ok: true, overwritten: true, preset: target };
      }
      if (list.length >= ND.PRESET_LIMIT) {
        return { ok: false, code: 'limit', error: '내 코디 프리셋은 최대 ' + ND.PRESET_LIMIT + '개까지 저장할 수 있어요. 같은 이름으로 저장하면 덮어써요.' };
      }
      var preset = {
        id: 'op_' + Math.random().toString(36).slice(2, 9),
        name: clean || Logic.presetDefaultName('내 코디', list),
        equipped: Logic.outfitPresetSnapshot(state),
        createdAt: now, updatedAt: now
      };
      list.push(preset);
      return { ok: true, overwritten: false, preset: preset };
    },

    /* 적용: 보유 중인 아이템만 반영하고 미보유 아이템은 건너뛰어 따로 알려 줍니다. */
    applyRoomPreset: function (state, id) {
      var preset = Logic.roomPresetById(state, id);
      if (!preset) return { ok: false, error: '방 프리셋을 찾지 못했어요.' };
      var room = state.inventory.room;
      var missing = [], applied = [];
      ND.ROOM_PRESET_SLOTS.forEach(function (slot) {
        var pid = preset.room ? preset.room[slot] : null;
        var locked = slot === 'background' || slot === 'wallpaper' || slot === 'floor';
        if (!pid) {
          if (!locked) { room[slot] = null; applied.push(slot); }
          return;
        }
        var item = ND.itemById(pid);
        if (!item || item.slot !== slot) return;
        if (!Logic.owns(state, pid)) { missing.push({ slot: slot, id: pid, name: item.name }); return; }
        room[slot] = pid;
        applied.push(slot);
      });
      state.inventory.roomSet = null;
      state.meta.counters.roomsChanged = (state.meta.counters.roomsChanged || 0) + 1;
      return { ok: true, preset: preset, applied: applied, missing: missing };
    },

    applyOutfitPreset: function (state, id) {
      var preset = Logic.outfitPresetById(state, id);
      if (!preset) return { ok: false, error: '코디 프리셋을 찾지 못했어요.' };
      var eq = state.inventory.equipped;
      var missing = [], applied = [];
      ND.OUTFIT_SLOTS.forEach(function (slot) {
        var pid = preset.equipped ? preset.equipped[slot] : null;
        if (!pid) { eq[slot] = null; applied.push(slot); return; }
        var item = ND.itemById(pid);
        if (!item || item.slot !== slot) return;
        if (!Logic.owns(state, pid)) { missing.push({ slot: slot, id: pid, name: item.name }); return; }
        eq[slot] = pid;
        applied.push(slot);
      });
      return { ok: true, preset: preset, applied: applied, missing: missing };
    },

    deleteRoomPreset: function (state, id) {
      var list = state.roomPresets || [];
      var next = list.filter(function (p) { return p.id !== id; });
      state.roomPresets = next;
      return { ok: next.length < list.length };
    },

    deleteOutfitPreset: function (state, id) {
      var list = state.outfitPresets || [];
      var next = list.filter(function (p) { return p.id !== id; });
      state.outfitPresets = next;
      return { ok: next.length < list.length };
    },

    /* 지금 상태와 같은 프리셋인지 (카드 '지금 이 방/지금 이 코디' 표시) */
    roomPresetActive: function (state, preset) {
      if (!preset || !preset.room) return false;
      var room = state.inventory.room || {};
      return ND.ROOM_PRESET_SLOTS.every(function (slot) { return (preset.room[slot] || null) === (room[slot] || null); });
    },

    outfitPresetActive: function (state, preset) {
      if (!preset || !preset.equipped) return false;
      var eq = state.inventory.equipped || {};
      return ND.OUTFIT_SLOTS.every(function (slot) { return (preset.equipped[slot] || null) === (eq[slot] || null); });
    },

    /* 프리셋에 담긴 미보유 아이템 (적용 전 안내용) */
    roomPresetMissing: function (state, preset) {
      var out = [];
      if (!preset || !preset.room) return out;
      ND.ROOM_PRESET_SLOTS.forEach(function (slot) {
        var pid = preset.room[slot];
        if (!pid) return;
        var item = ND.itemById(pid);
        if (item && item.slot === slot && !Logic.owns(state, pid)) out.push({ slot: slot, id: pid, name: item.name });
      });
      return out;
    },

    outfitPresetMissing: function (state, preset) {
      var out = [];
      if (!preset || !preset.equipped) return out;
      ND.OUTFIT_SLOTS.forEach(function (slot) {
        var pid = preset.equipped[slot];
        if (!pid) return;
        var item = ND.itemById(pid);
        if (item && item.slot === slot && !Logic.owns(state, pid)) out.push({ slot: slot, id: pid, name: item.name });
      });
      return out;
    },

    /* ── 캐릭터 감정/대사 ──────────────────────────── */
    characterLine: function (state, kind) {
      var ch = ND.characterById(state.profile.characterId);
      var pool = (ch.lines && ch.lines[kind]) || ch.lines.idle;
      var seed = state.progress.xp + new Date().getDate() + (kind === 'done' ? state.progress.points : 0);
      return pool[Math.abs(seed) % pool.length];
    },

    characterExpression: function (state, key) {
      var log = state.logs[key || todayKey()];
      if (log && log.mood) {
        if (log.mood <= 2) return 'comfort';
        if (log.mood === 3) return 'calm';
        if (log.mood >= 4) return 'happy';
      }
      var t = key || todayKey();
      var list = Logic.tasksForDate(state, t);
      if (list.length && list.every(function (x) { return x.done; })) return 'celebrate';
      var habitDone = Logic.habitsForDate(state, t).filter(function (h) { return h.done; }).length;
      if (habitDone >= 2) return 'happy';
      return 'idle';
    },

    /* ── 캘린더 ─────────────────────────────────────── */
    monthMatrix: function (state, year, month) {
      var ws = state.settings.weekStart === 0 ? 0 : 1;
      var first = new Date(year, month, 1);
      var lastDay = new Date(year, month + 1, 0).getDate();
      var lead = (first.getDay() - ws + 7) % 7;
      var cells = [];
      var i;
      for (i = 0; i < lead; i++) {
        var dPrev = new Date(year, month, 1 - (lead - i));
        cells.push({ key: keyOf(dPrev), day: dPrev.getDate(), inMonth: false });
      }
      for (i = 1; i <= lastDay; i++) {
        cells.push({ key: year + '-' + pad2(month + 1) + '-' + pad2(i), day: i, inMonth: true });
      }
      while (cells.length % 7 !== 0) {
        var dNext = new Date(year, month + 1, cells.length - lead - lastDay + 1);
        cells.push({ key: keyOf(dNext), day: dNext.getDate(), inMonth: false });
      }
      var weeks = [];
      for (i = 0; i < cells.length; i += 7) weeks.push(cells.slice(i, i + 7));
      return weeks;
    },

    dayInfo: function (state, key) {
      var tasks = Logic.tasksForDate(state, key);
      var habits = Logic.habitsForDate(state, key);
      var log = state.logs[key] || null;
      var stepTotal = 0, stepDone = 0;
      for (var i = 0; i < tasks.length; i++) {
        var st = Logic.stepStats(tasks[i].steps);
        stepTotal += st.total; stepDone += st.done;
      }
      return {
        key: key,
        isToday: key === todayKey(),
        tasks: tasks,
        doneCount: tasks.filter(function (t) { return t.done; }).length,
        stepTotal: stepTotal,
        stepDone: stepDone,
        habits: habits,
        habitDone: habits.filter(function (h) { return h.done; }).length,
        log: log,
        hasContent: tasks.length > 0 || habits.length > 0 || !!log
      };
    },

    calendarDots: function (state, key) {
      var info = Logic.dayInfo(state, key);
      return {
        tasks: info.tasks.length,
        done: info.doneCount,
        habits: info.habits.length,
        habitDone: info.habitDone,
        mood: info.log && info.log.mood ? info.log.mood : null,
        note: !!(info.log && info.log.note)
      };
    },

    /* ── 홈: 중요 일정 / 다음 알림 ──────────────────── */
    importantToday: function (state, key) {
      var list = Logic.tasksForDate(state, key || todayKey());
      return list.filter(function (t) {
        return !t.done && (t.priority === 'important' || t.priority === 'hard');
      });
    },

    nextReminder: function (state, key) {
      var k = key || todayKey();
      var nowM = nowMinutes();
      var list = Logic.tasksForDate(state, k).filter(function (t) {
        return !t.done && t.time && minutesOf(t.time) >= nowM;
      });
      list = Logic.sortTasks(list);
      return list.length ? list[0] : null;
    },

    /* 알림이 필요한 항목 (앱이 열려 있을 때 1분 단위 확인) */
    dueNotifications: function (state, nowDate) {
      var now = nowDate || new Date();
      var key = keyOf(now);
      var nowM = now.getHours() * 60 + now.getMinutes();
      var list = Logic.tasksForDate(state, key);
      var out = [];
      for (var i = 0; i < list.length; i++) {
        var t = list[i];
        if (t.done || !t.time || !t.notify) continue;
        var m = minutesOf(t.time);
        if (m !== nowM) continue;
        var nk = 'notify:' + t.id + '|' + key;
        if (state.meta.notified[nk]) continue;
        out.push(t);
      }
      return out;
    },

    markNotified: function (state, task, key) {
      state.meta.notified['notify:' + task.id + '|' + (key || todayKey())] = Date.now();
      var keys = Object.keys(state.meta.notified);
      if (keys.length > 300) {
        keys.slice(0, keys.length - 300).forEach(function (k) { delete state.meta.notified[k]; });
      }
    },

    /* ── 초기화 ─────────────────────────────────────── */
    resetProgress: function (state) {
      state.progress.xp = 0;
      state.progress.points = 0;
      state.progress.lifetimePoints = 0;
      state.progress.bestLevel = 1;
      state.achievements = {};
      Object.keys(state.ledger).forEach(function (k) {
        if (['level', 'achv', 'daily', 'weekly', 'welcome', 'streak'].indexOf(state.ledger[k].kind) >= 0) delete state.ledger[k];
      });
      return true;
    },

    resetRecords: function (state) {
      state.tasks = [];
      state.occurrences = {};
      state.habits = [];
      state.habitLog = {};
      state.logs = {};
      state.focusLog = [];
      // 보상 원장은 유지해 중복 지급을 막음
      return true;
    },

    resetAll: function (state) {
      var fresh = ND.createState();
      fresh.onboarded = true;
      fresh.profile = state.profile;
      fresh.settings = state.settings;
      return fresh;
    },

    /* ── 기록 검색 (1.18.0) ───────────────────────────────
       일기(state.logs[date].note) · 할 일(제목 · 단계 글자 · 메모) · 습관 이름을
       날짜와 완료 여부에 관계없이 찾습니다. 상태를 바꾸지 않는 읽기 전용 조회라
       XP·별 포인트·원장·업적은 건드리지 않습니다. */
    searchKey: function (q) { return searchKeyOf(q); },

    /* 일치 부분이 보이도록 앞뒤를 잘라 미리보기 문자열을 만듭니다(최대 maxLen자 + 양끝 …). */
    searchSnippet: function (text, query, maxLen) {
      var src = searchNorm(text);
      var q = searchKeyOf(query);
      var max = Math.max(8, Math.floor(Number(maxLen) || (ND.SEARCH_SNIPPET || 72)));
      if (!q) return src.length > max ? src.slice(0, max - 1) + '…' : src;
      if (src.length <= max) return src;
      var idx = src.toLowerCase().indexOf(q);
      if (idx < 0) return src.slice(0, max - 1) + '…';
      var len = Math.max(max, q.length + 4);
      var start = Math.max(0, idx - Math.floor((len - q.length) / 2));
      var end = Math.min(src.length, start + len);
      if (end === src.length) start = Math.max(0, src.length - len);
      /* 낱말 중간에서 잘리지 않게 가까운 공백으로 경계를 옮깁니다(일치 부분은 자르지 않음) */
      if (start > 0) {
        var sp = src.indexOf(' ', start);
        if (sp >= 0 && sp < idx) start = sp + 1;
      }
      if (end < src.length) {
        var sp2 = src.lastIndexOf(' ', end);
        if (sp2 > end - 14 && sp2 > idx + q.length) end = sp2;
      }
      var body = src.slice(start, end).trim();
      return (start > 0 ? '…' : '') + body + (end < src.length ? '…' : '');
    },

    /* text 안에서 query와 같은 부분의 위치 [start, end) 목록(대소문자 무시 · 겹치지 않게). */
    searchMatchRanges: function (text, query) {
      var src = searchNorm(text);
      var q = searchKeyOf(query);
      if (!q || !src) return [];
      var hay = src.toLowerCase();
      var out = [];
      var from = 0;
      var idx;
      while ((idx = hay.indexOf(q, from)) >= 0) {
        out.push([idx, idx + q.length]);
        from = idx + q.length;
        if (out.length >= 60) break;
      }
      return out;
    },

    /* 습관 검색 결과에 보여 줄 날짜 — 오늘 이전(오늘 포함) 가장 가까운 예정일, 없으면 앞날, 그래도 없으면 오늘. */
    habitSearchDate: function (habit, refKey) {
      var today = refKey || todayKey();
      if (!habit) return today;
      var i, k;
      for (i = 0; i <= 7; i++) {
        k = addDays(today, -i);
        if (Logic.habitScheduled(habit, k)) return k;
      }
      for (i = 1; i <= 7; i++) {
        k = addDays(today, i);
        if (Logic.habitScheduled(habit, k)) return k;
      }
      return today;
    },

    /* 반복 일정 검색 결과에 보여 줄 날짜 — 오늘 이전(오늘 포함) 가장 가까운 예정일(최대 62일 전), 없으면 다음 예정일(최대 62일 뒤). */
    seriesSearchDate: function (series, refKey) {
      var today = refKey || todayKey();
      if (!series) return today;
      var i, k;
      for (i = 0; i <= 62; i++) {
        k = addDays(today, -i);
        if (Logic.matchesRepeat(series, k)) return k;
      }
      for (i = 1; i <= 62; i++) {
        k = addDays(today, i);
        if (Logic.matchesRepeat(series, k)) return k;
      }
      return series.date || today;
    },

    /* searchRecords(state, 검색어, 범위, opts) → { query, key, scope, mood, empty, total, allTotal,
         counts: { diary, task, habit }, items, limit, limited }
       범위: 'all' | 'diary' | 'task' | 'habit' (모르는 값은 'all').
       opts.mood(1~5)를 주면 그 기분이 기록된 일기만 남깁니다(기록 탭 기분 필터 + 검색어 조합, 1.25.0).
       결과는 날짜 내림차순(같은 날은 일기 → 할 일 → 습관 → 제목순)이며 최신 ND.SEARCH_LIMIT개까지만 담습니다.
       items의 각 항목: { kind, date, title, ... } — diary: { mood }, task: { via:'title'|'step'|'memo', detail, taskId, done, category, repeat, series }, habit: { habitId, repeat, category } */
    searchRecords: function (state, rawQuery, scope, opts) {
      var q = searchKeyOf(rawQuery);
      var sc = (scope === 'diary' || scope === 'task' || scope === 'habit') ? scope : 'all';
      var moodOpt = (opts && opts.mood !== undefined && opts.mood !== null && opts.mood !== '' && opts.mood !== 'all') ? Number(opts.mood) : null;
      if (moodOpt !== null && !ND.moodByValue(moodOpt)) moodOpt = null;
      var out = {
        query: searchNorm(rawQuery), key: q, scope: sc, mood: moodOpt, empty: !q,
        total: 0, allTotal: 0, counts: { diary: 0, task: 0, habit: 0 },
        items: [], limit: ND.SEARCH_LIMIT || 100, limited: 0
      };
      if (!q || !state) return out;

      var items = [];
      var today = todayKey();
      var logs = state.logs || {};
      Object.keys(logs).forEach(function (k) {
        if (!searchDateOk(k)) return;
        var rec = logs[k];
        if (!rec || !rec.note) return;
        if (moodOpt !== null && Number(rec.mood) !== moodOpt) return;
        var note = searchNorm(rec.note);
        if (!note || !searchHas(note, q)) return;
        items.push({ kind: 'diary', date: k, title: note, mood: rec.mood || null });
      });

      function matchTask(title, steps, memo) {
        var tn = searchNorm(title);
        if (tn && searchHas(tn, q)) return { via: 'title', detail: '' };
        var list = Array.isArray(steps) ? steps : [];
        for (var i = 0; i < list.length; i++) {
          var st = searchNorm(list[i] && list[i].text);
          if (st && searchHas(st, q)) return { via: 'step', detail: st };
        }
        var mn = searchNorm(memo);
        if (mn && searchHas(mn, q)) return { via: 'memo', detail: mn };
        return null;
      }

      var tasks = Array.isArray(state.tasks) ? state.tasks : [];
      tasks.forEach(function (t) {
        if (!t || moodOpt !== null) return;
        if (t.isSeries && t.repeat) {
          var ms = matchTask(t.title, t.steps, t.memo);
          if (!ms) return;
          items.push({
            kind: 'task', date: Logic.seriesSearchDate(t, today), title: searchNorm(t.title),
            via: ms.via, detail: ms.detail, taskId: t.id, done: false,
            category: t.category || 'etc', repeat: Logic.repeatLabel(t.repeat), series: true, startDate: t.date || ''
          });
          return;
        }
        if (!searchDateOk(t.date)) return;
        var m = matchTask(t.title, t.steps, t.memo);
        if (!m) return;
        items.push({
          kind: 'task', date: t.date, title: searchNorm(t.title), via: m.via, detail: m.detail,
          taskId: t.id, done: !!t.done, category: t.category || 'etc',
          repeat: t.repeat ? Logic.repeatLabel(t.repeat) : '', series: false
        });
      });

      /* 반복 회차별로 제목을 따로 바꾼 기록(예: 이 날만 '친구와 산책')은 그 회차 날짜로 따로 찾습니다. */
      var occ = state.occurrences || {};
      Object.keys(occ).forEach(function (oid) {
        var rec = occ[oid];
        if (!rec || rec.skipped || !rec.title || moodOpt !== null) return;
        var parts = String(oid).split('|');
        if (parts.length !== 2 || !searchDateOk(parts[1])) return;
        var series = Logic.findTask(state, parts[0]);
        if (!series || !series.isSeries || !series.repeat) return;
        if (!Logic.matchesRepeat(series, parts[1])) return;
        if (rec.title === series.title) return;
        var tn = searchNorm(rec.title);
        if (!tn || !searchHas(tn, q)) return;
        items.push({
          kind: 'task', date: parts[1], title: tn, via: 'title', detail: '', taskId: oid, done: !!rec.done,
          category: rec.category || series.category || 'etc', repeat: '', series: false, occurrence: true
        });
      });

      var habits = Array.isArray(state.habits) ? state.habits : [];
      habits.forEach(function (h) {
        if (!h || h.archived || moodOpt !== null) return;
        var ht = searchNorm(h.title);
        if (!ht || !searchHas(ht, q)) return;
        items.push({
          kind: 'habit', date: Logic.habitSearchDate(h, today), title: ht, habitId: h.id,
          repeat: Logic.habitDaysLabel(h.days || []), category: h.category || 'health'
        });
      });

      var kindOrder = { diary: 0, task: 1, habit: 2 };
      items.sort(function (a, b) {
        if (a.date !== b.date) return a.date < b.date ? 1 : -1;
        if (kindOrder[a.kind] !== kindOrder[b.kind]) return kindOrder[a.kind] - kindOrder[b.kind];
        if (a.title !== b.title) return a.title < b.title ? -1 : 1;
        return 0;
      });

      var counts = { diary: 0, task: 0, habit: 0 };
      for (var ci = 0; ci < items.length; ci++) counts[items[ci].kind]++;
      out.counts = counts;
      out.allTotal = items.length;
      var filtered = sc === 'all' ? items : items.filter(function (it) { return it.kind === sc; });
      out.total = filtered.length;
      out.limit = ND.SEARCH_LIMIT || 100;
      out.items = filtered.slice(0, out.limit);
      out.limited = Math.max(0, out.total - out.items.length);
      return out;
    },

    /* 백업 요약 문구 */
    summaryText: function (state) {
      var lv = ND.levelInfo(state.progress.xp);
      return [
        '할 일 ' + state.tasks.length + '개',
        '습관 ' + state.habits.length + '개',
        '기록 ' + Object.keys(state.logs).length + '일',
        '레벨 ' + lv.level,
        '별 ' + state.progress.points + '개'
      ].join(' · ');
    }
  };

  ND.Logic = Logic;
})();
