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
          notify: !!t.notify, repeat: t.repeat, createdAt: t.createdAt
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
          createdAt: s.createdAt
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
        if (base.date !== rec.date) {
          // 회차 날짜 변경: 기존 회차는 건너뛰고 새 날짜에 별도 할 일로 옮김
          rec.skipped = true;
          state.occurrences[occId] = rec;
          var moved = {
            id: uid('t'), title: base.title, date: base.date, time: base.time, priority: base.priority,
            category: base.category, memo: base.memo, done: rec.done, doneAt: rec.doneAt,
            notify: base.notify, createdAt: now, updatedAt: now, repeat: null, seriesId: null, isSeries: false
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
        isSeries: !!repeat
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
      var result = { ok: true, done: done, award: null, already: false, daily: null, weekly: null, achievements: [], levelUp: null };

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
      var result = { ok: true, done: done, award: null, already: false, achievements: [], levelUp: null };

      if (done) {
        var before = ND.levelInfo(state.progress.xp).level;
        var award = Logic.awardOnce(state, 'habit:' + k, ND.REWARDS.habit.xp, ND.REWARDS.habit.points, 'habit', '습관: ' + habit.title, key);
        if (!award) result.already = true;
        else result.award = award;
        result.achievements = Logic.evaluateAchievements(state);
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

    habitsForDate: function (state, key) {
      var out = [];
      for (var i = 0; i < state.habits.length; i++) {
        var h = state.habits[i];
        if (!Logic.habitScheduled(h, key)) continue;
        out.push({ habit: h, done: Logic.habitDone(state, h, key) });
      }
      return out;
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
        case 'streak3': return ctx.dayStreak >= 3;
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
      return {
        key: key,
        isToday: key === todayKey(),
        tasks: tasks,
        doneCount: tasks.filter(function (t) { return t.done; }).length,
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
        if (['level', 'achv', 'daily', 'weekly', 'welcome'].indexOf(state.ledger[k].kind) >= 0) delete state.ledger[k];
      });
      return true;
    },

    resetRecords: function (state) {
      state.tasks = [];
      state.occurrences = {};
      state.habits = [];
      state.habitLog = {};
      state.logs = {};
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
