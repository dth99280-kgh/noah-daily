/* NOAH Daily — storage.js
 * 버전 정보가 있는 로컬 저장소 관리, 안전한 저장(임시 키 → 검증 → 교체),
 * JSON 백업 내보내기/검증 후 복원, 데이터 초기화.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

  var memoryStore = {};
  var memOnly = false;
  var lastError = null;

  function probe() {
    try {
      var k = '__nd_probe__';
      window.localStorage.setItem(k, '1');
      window.localStorage.removeItem(k);
      return true;
    } catch (e) {
      return false;
    }
  }

  var available = (typeof window !== 'undefined' && window.localStorage) ? probe() : false;
  if (!available) memOnly = true;

  function rawGet(key) {
    if (!memOnly) {
      try { return window.localStorage.getItem(key); } catch (e) { lastError = e; memOnly = true; }
    }
    return Object.prototype.hasOwnProperty.call(memoryStore, key) ? memoryStore[key] : null;
  }

  function rawSet(key, value) {
    if (!memOnly) {
      try { window.localStorage.setItem(key, value); return { ok: true }; }
      catch (e) {
        lastError = e;
        var name = e && e.name ? e.name : '';
        if (name === 'QuotaExceededError' || name === 'NS_ERROR_DOM_QUOTA_REACHED') {
          return { ok: false, error: '저장 공간이 가득 찼어요. 백업을 내려받은 뒤 기록을 정리해 주세요.' };
        }
        if (name === 'SecurityError') {
          memOnly = true;
        } else {
          return { ok: false, error: '저장에 실패했어요. 잠시 후 다시 시도해 주세요.' };
        }
      }
    }
    memoryStore[key] = value;
    return { ok: true, memory: true };
  }

  function rawRemove(key) {
    if (!memOnly) { try { window.localStorage.removeItem(key); } catch (e) { /* ignore */ } }
    delete memoryStore[key];
  }

  function isObj(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
  function asStr(v, def) { return typeof v === 'string' ? v : (def === undefined ? '' : def); }
  function asNum(v, def) {
    var n = Number(v);
    return isFinite(n) ? n : (def === undefined ? 0 : def);
  }
  function asBool(v, def) { return typeof v === 'boolean' ? v : (def === undefined ? false : def); }
  function dateKeyOk(s) { return typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s); }

  var Storage = {
    get available() { return !memOnly; },
    get memoryOnly() { return memOnly; },
    get lastError() { return lastError; },

    /* ── 저장 ─────────────────────────────────────────── */
    save: function (state) {
      state.updatedAt = new Date().toISOString();
      var text;
      try { text = JSON.stringify(state); }
      catch (e) { return { ok: false, error: '데이터를 정리하지 못했어요. 앱을 다시 열어 주세요.' }; }

      var check = rawSet(ND.APP.tmpKey, text);
      if (!check.ok) return check;

      // 임시 키를 다시 읽어 무결성 확인
      var back = rawGet(ND.APP.tmpKey);
      if (back !== text) {
        return { ok: false, error: '저장 내용을 확인하지 못했어요. 다시 시도해 주세요.' };
      }
      var prev = rawGet(ND.APP.storageKey);
      if (prev) rawSet(ND.APP.backupKey, prev);
      var done = rawSet(ND.APP.storageKey, text);
      rawRemove(ND.APP.tmpKey);
      if (!done.ok) return done;
      return { ok: true, memory: !!done.memory };
    },

    /* ── 불러오기 ─────────────────────────────────────── */
    load: function () {
      var primary = rawGet(ND.APP.storageKey);
      if (primary) {
        try {
          var parsed = JSON.parse(primary);
          var res = Storage.validate(parsed, { silent: true });
          if (res.ok) return { ok: true, state: res.state, recovered: false, warnings: res.warnings };
          return Storage._recoverFromBackup(res.errors);
        } catch (e) {
          return Storage._recoverFromBackup(['저장된 데이터를 읽지 못했어요.']);
        }
      }
      var backup = rawGet(ND.APP.backupKey);
      if (backup) {
        try {
          var b = Storage.validate(JSON.parse(backup), { silent: true });
          if (b.ok) return { ok: true, state: b.state, recovered: true, warnings: ['최근 저장분이 손상되어 직전 백업으로 되돌렸어요.'] };
        } catch (e2) { /* ignore */ }
      }
      return { ok: false, empty: true, state: ND.createState() };
    },

    _recoverFromBackup: function (errors) {
      var backup = rawGet(ND.APP.backupKey);
      if (backup) {
        try {
          var b = Storage.validate(JSON.parse(backup), { silent: true });
          if (b.ok) {
            return {
              ok: true, state: b.state, recovered: true,
              warnings: ['저장된 데이터가 손상되어 직전 백업으로 복구했어요.'].concat(errors || [])
            };
          }
        } catch (e) { /* ignore */ }
      }
      return { ok: false, error: '저장된 데이터를 읽지 못했어요. 기존 저장분은 그대로 두었습니다.', state: ND.createState() };
    },

    /* ── 검증 + 복원용 상태 정리 ──────────────────────── */
    validate: function (raw, opts) {
      opts = opts || {};
      var errors = [];
      var warnings = [];

      if (!isObj(raw)) {
        return { ok: false, errors: ['파일 내용이 올바른 JSON 객체가 아니에요.'], warnings: [], state: null, summary: null };
      }

      var tagged = raw.app === ND.APP.name;
      var hasCore = ['tasks', 'habits', 'logs', 'progress', 'inventory', 'ledger', 'occurrences', 'settings', 'habitLog'].some(function (k) {
        return Object.prototype.hasOwnProperty.call(raw, k);
      });
      if (!tagged && !hasCore) {
        return { ok: false, errors: ['NOAH Daily 백업 파일로 보이지 않아요.'], warnings: [], state: null, summary: null };
      }
      if (tagged && raw.schemaVersion !== undefined && asNum(raw.schemaVersion, 0) > ND.APP.schemaVersion) {
        warnings.push('더 새로운 버전에서 만든 백업이에요. 일부 항목이 빠질 수 있어요.');
      }

      var state = ND.createState();
      var now = new Date().toISOString();

      state.createdAt = typeof raw.createdAt === 'string' ? raw.createdAt : now;
      state.updatedAt = typeof raw.updatedAt === 'string' ? raw.updatedAt : now;
      state.onboarded = asBool(raw.onboarded, false);

      /* profile */
      if (isObj(raw.profile)) {
        var p = raw.profile;
        state.profile.nickname = asStr(p.nickname).slice(0, 24);
        var cid = asStr(p.characterId, 'rabbit');
        state.profile.characterId = ND.characterById(cid).id;
        state.profile.characterName = asStr(p.characterName).slice(0, 16) || ND.characterById(cid).defaultName;
      }

      /* settings */
      if (isObj(raw.settings)) {
        var s = raw.settings;
        state.settings.mode = ['light', 'dark', 'system'].indexOf(s.mode) >= 0 ? s.mode : state.settings.mode;
        state.settings.accent = ND.PALETTES[s.accent] ? s.accent : state.settings.accent;
        state.settings.animations = s.animations === 'reduced' ? 'reduced' : 'full';
        state.settings.sound = asBool(s.sound, true);
        state.settings.notifications = asBool(s.notifications, false);
        state.settings.weekStart = s.weekStart === 0 ? 0 : 1;
        state.settings.showCompleted = asBool(s.showCompleted, true);
      }

      /* progress */
      if (isObj(raw.progress)) {
        var pr = raw.progress;
        state.progress.xp = Math.max(0, Math.floor(asNum(pr.xp, 0)));
        state.progress.points = Math.max(0, Math.floor(asNum(pr.points, 0)));
        state.progress.lifetimePoints = Math.max(state.progress.points, Math.floor(asNum(pr.lifetimePoints, state.progress.points)));
        state.progress.bestLevel = Math.max(1, Math.floor(asNum(pr.bestLevel, 1)));
      }

      /* 1.15.0 할 일 단계 정리 — 최대 ND.TASK_STEPS_MAX개 · 빈 글자 버림 · 60자 자르기 · id 없음/중복 재발급 */
      function sanitizeSteps(rawSteps) {
        if (rawSteps === undefined || rawSteps === null) return [];
        if (!Array.isArray(rawSteps)) {
          warnings.push('형식이 맞지 않는 할 일 단계를 비웠어요.');
          return [];
        }
        var out = [];
        var used = {};
        var valid = 0, blank = 0, newId = 0;
        for (var si = 0; si < rawSteps.length; si++) {
          var it = rawSteps[si];
          if (!isObj(it)) { blank++; continue; }
          var stext = asStr(it.text).replace(/\s+/g, ' ').trim().slice(0, ND.TASK_STEP_TEXT_MAX);
          if (!stext) { blank++; continue; }
          valid++;
          if (out.length >= ND.TASK_STEPS_MAX) continue;
          var sid = asStr(it.id);
          if (!sid || used[sid]) {
            do { sid = 'st_' + Math.random().toString(36).slice(2, 9); } while (used[sid]);
            newId++;
          }
          used[sid] = true;
          out.push({ id: sid, text: stext, done: asBool(it.done, false) });
        }
        if (valid > ND.TASK_STEPS_MAX) warnings.push('단계가 많은 할 일 1건은 ' + ND.TASK_STEPS_MAX + '개만 남겼어요.');
        if (blank) warnings.push('빈 단계 ' + blank + '개를 정리했어요.');
        if (newId) warnings.push('빠지거나 겹친 단계 id ' + newId + '개를 새로 붙였어요.');
        return out;
      }

      /* tasks */
      var taskIds = {};
      if (Array.isArray(raw.tasks)) {
        raw.tasks.forEach(function (t) {
          if (!isObj(t) || !asStr(t.title).trim() || !dateKeyOk(t.date)) { warnings.push('형식이 맞지 않는 할 일 1건을 건너뛰었어요.'); return; }
          var id = asStr(t.id) || ('t_' + Math.random().toString(36).slice(2, 9));
          if (taskIds[id]) { warnings.push('중복된 할 일 1건을 건너뛰었어요.'); return; }
          taskIds[id] = true;
          state.tasks.push({
            id: id,
            title: asStr(t.title).slice(0, 120),
            date: t.date,
            time: /^\d{2}:\d{2}$/.test(asStr(t.time)) ? t.time : null,
            priority: ['normal', 'important', 'hard'].indexOf(t.priority) >= 0 ? t.priority : 'normal',
            category: ND.categoryById(asStr(t.category, 'etc')).id,
            memo: asStr(t.memo).slice(0, 1000),
            done: asBool(t.done, false),
            doneAt: asStr(t.doneAt) || null,
            notify: asBool(t.notify, false),
            createdAt: asStr(t.createdAt) || now,
            updatedAt: asStr(t.updatedAt) || now,
            repeat: ND.Storage.sanitizeRepeat(t.repeat),
            seriesId: asStr(t.seriesId) || null,
            isSeries: asBool(t.isSeries, false),
            steps: sanitizeSteps(t.steps)
          });
        });
      } else if (raw.tasks !== undefined) {
        warnings.push('할 일 목록 형식이 맞지 않아 비웠어요.');
      }

      /* occurrences */
      if (isObj(raw.occurrences)) {
        Object.keys(raw.occurrences).forEach(function (k) {
          var o = raw.occurrences[k];
          if (!isObj(o) || !dateKeyOk(o.date)) return;
          state.occurrences[k] = {
            id: asStr(o.id) || k,
            seriesId: asStr(o.seriesId),
            date: o.date,
            done: asBool(o.done, false),
            doneAt: asStr(o.doneAt) || null,
            skipped: asBool(o.skipped, false),
            title: asStr(o.title) || null,
            memo: typeof o.memo === 'string' ? o.memo.slice(0, 1000) : null,
            time: /^\d{2}:\d{2}$/.test(asStr(o.time)) ? o.time : null,
            priority: ['normal', 'important', 'hard'].indexOf(o.priority) >= 0 ? o.priority : null,
            category: (function () {
              var c = asStr(o.category);
              for (var ci = 0; ci < ND.CATEGORIES.length; ci++) if (ND.CATEGORIES[ci].id === c) return c;
              return null;
            })(),
            notify: typeof o.notify === 'boolean' ? o.notify : null,
            createdAt: asStr(o.createdAt) || now,
            steps: Array.isArray(o.steps) ? sanitizeSteps(o.steps) : null
          };
          if (o.steps !== undefined && o.steps !== null && !Array.isArray(o.steps)) {
            warnings.push('형식이 맞지 않는 반복 회차 단계를 비웠어요.');
          }
        });
      }

      /* habits */
      var habitIds = {};
      if (Array.isArray(raw.habits)) {
        raw.habits.forEach(function (h) {
          if (!isObj(h) || !asStr(h.title).trim()) return;
          var id = asStr(h.id) || ('h_' + Math.random().toString(36).slice(2, 9));
          if (habitIds[id]) return;
          habitIds[id] = true;
          var days = Array.isArray(h.days) ? h.days.map(function (d) { return asNum(d, -1); }).filter(function (d) { return d >= 0 && d <= 6; }) : [0, 1, 2, 3, 4, 5, 6];
          state.habits.push({
            id: id,
            title: asStr(h.title).slice(0, 80),
            days: days.length ? days : [0, 1, 2, 3, 4, 5, 6],
            category: ND.categoryById(asStr(h.category, 'health')).id,
            createdAt: asStr(h.createdAt) || now,
            archived: asBool(h.archived, false)
          });
        });
      }

      /* goals (2027 목표) — 습관을 먼저 읽은 뒤에 연결합니다 */
      var knownHabitIds = {};
      state.habits.forEach(function (h) { knownHabitIds[h.id] = true; });
      if (Array.isArray(raw.goals)) {
        var goalIds = {};
        raw.goals.slice(0, 40).forEach(function (g) {
          if (!isObj(g) || !asStr(g.title).trim()) { warnings.push('형식이 맞지 않는 목표 1건을 건너뛰었어요.'); return; }
          var gid = asStr(g.id) || ('goal_' + Math.random().toString(36).slice(2, 9));
          if (goalIds[gid]) return;
          goalIds[gid] = true;
          var status = g.status === 'done' ? 'done' : 'active';
          var mode = g.progressMode === 'manual' ? 'manual' : 'auto';
          var habitIds = Array.isArray(g.habitIds) ? g.habitIds.filter(function (id) { return !!knownHabitIds[asStr(id)]; }) : [];
          state.goals.push({
            id: gid,
            title: asStr(g.title).slice(0, 80),
            category: ND.categoryById(asStr(g.category, 'self')).id,
            reason: asStr(g.reason).slice(0, 300),
            dueDate: dateKeyOk(g.dueDate) ? g.dueDate : (ND.GOAL_DEFAULT_DUE || '2027-12-31'),
            habitIds: habitIds,
            linkCategory: asBool(g.linkCategory, true),
            progressMode: mode,
            manual: Math.max(0, Math.min(100, Math.floor(asNum(g.manual, 0)))),
            status: status,
            doneAt: status === 'done' ? (asStr(g.doneAt) || now) : null,
            createdAt: asStr(g.createdAt) || now,
            updatedAt: asStr(g.updatedAt) || now
          });
        });
      } else if (raw.goals !== undefined) {
        warnings.push('목표 목록 형식이 맞지 않아 비웠어요.');
      }

      /* habitLog */
      if (isObj(raw.habitLog)) {
        Object.keys(raw.habitLog).forEach(function (k) {
          var v = raw.habitLog[k];
          if (!isObj(v)) return;
          var parts = k.split('|');
          if (parts.length !== 2 || !dateKeyOk(parts[1])) return;
          state.habitLog[k] = { done: asBool(v.done, false), doneAt: asStr(v.doneAt) || null };
        });
      }

      /* logs (기분·일기) */
      if (isObj(raw.logs)) {
        Object.keys(raw.logs).forEach(function (k) {
          var v = raw.logs[k];
          if (!isObj(v) || !dateKeyOk(k)) return;
          var mood = asNum(v.mood, 0);
          state.logs[k] = {
            mood: mood >= 1 && mood <= 5 ? mood : null,
            note: asStr(v.note).slice(0, 500),
            updatedAt: asStr(v.updatedAt) || now
          };
        });
      }

      /* ledger */
      if (isObj(raw.ledger)) {
        Object.keys(raw.ledger).forEach(function (k) {
          var v = raw.ledger[k];
          if (!isObj(v)) return;
          state.ledger[k] = {
            xp: Math.max(0, Math.floor(asNum(v.xp, 0))),
            points: Math.max(0, Math.floor(asNum(v.points, 0))),
            kind: asStr(v.kind, 'etc'),
            reason: asStr(v.reason, ''),
            date: dateKeyOk(v.date) ? v.date : (dateKeyOk(asStr(v.at).slice(0, 10)) ? asStr(v.at).slice(0, 10) : now.slice(0, 10)),
            at: asStr(v.at) || now
          };
        });
      }

      /* achievements */
      if (isObj(raw.achievements)) {
        Object.keys(raw.achievements).forEach(function (k) {
          if (!ND.achievementById(k)) return;
          var v = raw.achievements[k];
          state.achievements[k] = {
            at: isObj(v) ? (asStr(v.at) || now) : now,
            seen: isObj(v) ? asBool(v.seen, true) : true
          };
        });
      }

      /* inventory */
      var ownedSet = {};
      ND.SHOP.filter(function (it) { return it.starter; }).forEach(function (it) { ownedSet[it.id] = true; });
      if (isObj(raw.inventory) && Array.isArray(raw.inventory.owned)) {
        raw.inventory.owned.forEach(function (id) {
          if (ND.itemById(asStr(id))) ownedSet[asStr(id)] = true;
        });
      }
      state.inventory.owned = Object.keys(ownedSet);

      if (isObj(raw.inventory) && isObj(raw.inventory.equipped)) {
        ['hat', 'glasses', 'top', 'accessory'].forEach(function (slot) {
          var id = asStr(raw.inventory.equipped[slot]);
          var item = id ? ND.itemById(id) : null;
          state.inventory.equipped[slot] = (item && item.slot === slot && ownedSet[item.id]) ? item.id : null;
        });
      }

      if (isObj(raw.inventory) && isObj(raw.inventory.room)) {
        var room = raw.inventory.room;
        Object.keys(state.inventory.room).forEach(function (slot) {
          var id = asStr(room[slot]);
          if (!id) { state.inventory.room[slot] = null; return; }
          var item = ND.itemById(id);
          if (item && item.slot === slot && ownedSet[item.id]) state.inventory.room[slot] = item.id;
        });
      }
      if (isObj(raw.inventory)) {
        var rs = asStr(raw.inventory.roomSet);
        state.inventory.roomSet = ND.roomSetById(rs) ? rs : null;
      }

      /* 1.10.0 내 방·내 코디 프리셋 — 최대 ND.PRESET_LIMIT개 · 잘못된 ID는 null · 미보유 아이템은 유지(적용 시 건너뜀) */
      function sanitizePresetName(v, fallback) {
        var nm = asStr(v).replace(/\s+/g, ' ').trim().slice(0, 20);
        return nm || fallback;
      }
      function presetId(prefix, used) {
        var pid = prefix + Math.random().toString(36).slice(2, 9);
        while (used[pid]) pid = prefix + Math.random().toString(36).slice(2, 9);
        used[pid] = true;
        return pid;
      }
      if (Array.isArray(raw.roomPresets)) {
        var roomPresetIds = {};
        raw.roomPresets.slice(0, 20).forEach(function (p) {
          if (state.roomPresets.length >= ND.PRESET_LIMIT) return;
          if (!isObj(p)) { warnings.push('형식이 맞지 않는 방 프리셋 1건을 건너뛰었어요.'); return; }
          var pid = asStr(p.id);
          pid = (pid && !roomPresetIds[pid]) ? pid : presetId('rp_', roomPresetIds);
          roomPresetIds[pid] = true;
          var roomIn = isObj(p.room) ? p.room : {};
          var roomOut = {};
          ND.ROOM_PRESET_SLOTS.forEach(function (slot) {
            var id = asStr(roomIn[slot]);
            var item = id ? ND.itemById(id) : null;
            roomOut[slot] = (item && item.slot === slot) ? item.id : null;
          });
          Object.keys(ND.ROOM_PRESET_DEFAULTS || {}).forEach(function (slot) {
            if (!roomOut[slot]) roomOut[slot] = ND.ROOM_PRESET_DEFAULTS[slot];
          });
          state.roomPresets.push({
            id: pid,
            name: sanitizePresetName(p.name, '내 방 ' + (state.roomPresets.length + 1)),
            room: roomOut,
            createdAt: asStr(p.createdAt) || now,
            updatedAt: asStr(p.updatedAt) || now
          });
        });
      } else if (raw.roomPresets !== undefined) {
        warnings.push('방 프리셋 목록 형식이 맞지 않아 비웠어요.');
      }
      if (Array.isArray(raw.outfitPresets)) {
        var outfitPresetIds = {};
        raw.outfitPresets.slice(0, 20).forEach(function (p) {
          if (state.outfitPresets.length >= ND.PRESET_LIMIT) return;
          if (!isObj(p)) { warnings.push('형식이 맞지 않는 코디 프리셋 1건을 건너뛰었어요.'); return; }
          var pid = asStr(p.id);
          pid = (pid && !outfitPresetIds[pid]) ? pid : presetId('op_', outfitPresetIds);
          outfitPresetIds[pid] = true;
          var eqIn = isObj(p.equipped) ? p.equipped : {};
          var eqOut = {};
          ND.OUTFIT_SLOTS.forEach(function (slot) {
            var id = asStr(eqIn[slot]);
            var item = id ? ND.itemById(id) : null;
            eqOut[slot] = (item && item.slot === slot) ? item.id : null;
          });
          state.outfitPresets.push({
            id: pid,
            name: sanitizePresetName(p.name, '내 코디 ' + (state.outfitPresets.length + 1)),
            equipped: eqOut,
            createdAt: asStr(p.createdAt) || now,
            updatedAt: asStr(p.updatedAt) || now
          });
        });
      } else if (raw.outfitPresets !== undefined) {
        warnings.push('코디 프리셋 목록 형식이 맞지 않아 비웠어요.');
      }

      /* 1.14.0 내 루틴 팩 — 최대 ND.ROUTINE_PACK_LIMIT개 · 항목 2~8개(빈 제목 제외) · 이름 최대 20자 · 1.16.0: 항목 steps(체크 해제 상태로 정리) */
      if (Array.isArray(raw.routinePacks)) {
        var routinePackIds = {};
        raw.routinePacks.slice(0, 20).forEach(function (p) {
          if (state.routinePacks.length >= ND.ROUTINE_PACK_LIMIT) return;
          if (!isObj(p)) { warnings.push('형식이 맞지 않는 내 루틴 팩 1건을 건너뛰었어요.'); return; }
          var pkid = asStr(p.id);
          pkid = (pkid && !routinePackIds[pkid]) ? pkid : presetId('rpk_', routinePackIds);
          routinePackIds[pkid] = true;
          var packItems = [];
          if (Array.isArray(p.items)) {
            p.items.slice(0, 20).forEach(function (it) {
              if (packItems.length >= ND.ROUTINE_PACK_ITEMS_MAX || !isObj(it)) return;
              var itTitle = asStr(it.title).replace(/\s+/g, ' ').trim().slice(0, ND.ROUTINE_PACK_TITLE_MAX);
              if (!itTitle) return;
              var itSteps = sanitizeSteps(it.steps).map(function (s) { return { id: s.id, text: s.text, done: false }; });
              packItems.push({
                title: itTitle,
                category: ND.categoryById(asStr(it.category, 'etc')).id,
                priority: ['normal', 'important', 'hard'].indexOf(it.priority) >= 0 ? it.priority : 'normal',
                steps: itSteps
              });
            });
          }
          if (packItems.length < ND.ROUTINE_PACK_ITEMS_MIN) {
            warnings.push('항목이 모자란 내 루틴 팩 1건을 건너뛰었어요.');
            return;
          }
          if (Array.isArray(p.items) && p.items.length > ND.ROUTINE_PACK_ITEMS_MAX) {
            warnings.push('항목이 많은 내 루틴 팩 1건은 ' + ND.ROUTINE_PACK_ITEMS_MAX + '개만 담았어요.');
          }
          state.routinePacks.push({
            id: pkid,
            name: sanitizePresetName(p.name, '내 루틴 ' + (state.routinePacks.length + 1)),
            items: packItems,
            createdAt: asStr(p.createdAt) || now,
            updatedAt: asStr(p.updatedAt) || now
          });
        });
      } else if (raw.routinePacks !== undefined) {
        warnings.push('내 루틴 팩 목록 형식이 맞지 않아 비웠어요.');
      }

      /* 1.17.0 집중 기록 — 완료한 집중 세션만 · 최근 ND.FOCUS_LOG_LIMIT개(오래된 것부터 정리)
       * 잘못된 항목·날짜·음수(0분 이하)·비배열은 조용히 정리합니다(경고 0, 구세이브는 빈 배열). */
      if (Array.isArray(raw.focusLog)) {
        var focusIds = {};
        var focusOut = [];
        var focusCap = ND.FOCUS_LOG_MINUTES_MAX || 1440;
        raw.focusLog.forEach(function (it) {
          if (!isObj(it)) return;
          if (!dateKeyOk(it.date)) return;
          if (it.kind !== undefined && it.kind !== null && it.kind !== 'focus') return;
          var fmins = Math.floor(asNum(it.minutes, 0));
          if (!isFinite(fmins) || fmins <= 0) return;
          if (fmins > focusCap) fmins = focusCap;
          var fid = asStr(it.id);
          if (!fid || focusIds[fid]) {
            do { fid = 'fl_' + Math.random().toString(36).slice(2, 9); } while (focusIds[fid]);
          }
          focusIds[fid] = true;
          var fat = asStr(it.at);
          var fatOk = fat && !isNaN(Date.parse(fat));
          var ftid = asStr(it.taskId).trim();
          focusOut.push({
            id: fid,
            date: it.date,
            at: fatOk ? fat : (it.date + 'T00:00:00.000Z'),
            taskId: ftid ? ftid.slice(0, 80) : null,
            taskTitle: asStr(it.taskTitle).replace(/\s+/g, ' ').trim().slice(0, 120),
            minutes: fmins,
            kind: 'focus'
          });
        });
        var focusLimit = ND.FOCUS_LOG_LIMIT || 500;
        if (focusOut.length > focusLimit) focusOut = focusOut.slice(focusOut.length - focusLimit);
        state.focusLog = focusOut;
      }

      /* meta */
      if (isObj(raw.meta)) {
        if (isObj(raw.meta.notified)) {
          Object.keys(raw.meta.notified).slice(0, 400).forEach(function (k) {
            state.meta.notified[k] = asNum(raw.meta.notified[k], 0);
          });
        }
        state.meta.lastGreetDate = asStr(raw.meta.lastGreetDate);
        state.meta.lastOpenDate = asStr(raw.meta.lastOpenDate);
        if (isObj(raw.meta.reviewSeen)) {
          Object.keys(raw.meta.reviewSeen).slice(0, 10).forEach(function (k) {
            state.meta.reviewSeen[k] = asStr(raw.meta.reviewSeen[k]);
          });
        }
        if (isObj(raw.meta.counters)) {
          state.meta.counters.purchases = Math.max(0, Math.floor(asNum(raw.meta.counters.purchases, 0)));
          state.meta.counters.roomsChanged = Math.max(0, Math.floor(asNum(raw.meta.counters.roomsChanged, 0)));
        }
      }

      var logKeys = Object.keys(state.logs);
      var summary = {
        tasks: state.tasks.length,
        occurrences: Object.keys(state.occurrences).length,
        habits: state.habits.length,
        goals: state.goals.length,
        roomPresets: state.roomPresets.length,
        outfitPresets: state.outfitPresets.length,
        routinePacks: state.routinePacks.length,
        focusLog: state.focusLog.length,
        logs: logKeys.length,
        moods: logKeys.filter(function (k) { return state.logs[k] && state.logs[k].mood; }).length,
        diaries: logKeys.filter(function (k) { return state.logs[k] && state.logs[k].note; }).length,
        owned: state.inventory.owned.length,
        level: ND.levelInfo(state.progress.xp).level,
        points: state.progress.points
      };

      return { ok: true, errors: errors, warnings: warnings, state: state, summary: summary };
    },

    sanitizeRepeat: function (r) {
      if (!isObj(r)) return null;
      var freq = ['daily', 'weekly', 'weekdays', 'monthly', 'custom'].indexOf(r.freq) >= 0 ? r.freq : null;
      if (!freq) return null;
      var days = Array.isArray(r.days) ? r.days.map(function (d) { return asNum(d, -1); }).filter(function (d) { return d >= 0 && d <= 6; }) : [];
      if (freq === 'weekly') days = days.length ? days : [];
      if (freq === 'weekdays' && !days.length) days = [new Date().getDay()];
      return {
        freq: freq,
        interval: Math.max(1, Math.min(30, Math.floor(asNum(r.interval, 1)))),
        days: days,
        endDate: dateKeyOk(r.endDate) ? r.endDate : null
      };
    },

    /* ── 1.24.0 글자 크기 — 상태·백업과 별도 키(기기 화면 설정). 'large'만 저장, 보통은 키 없음 ── */
    getFontPref: function () {
      return rawGet(ND.APP.fontKey) === 'large' ? 'large' : 'normal';
    },

    setFontPref: function (v) {
      if (v === 'large') rawSet(ND.APP.fontKey, 'large');
      else rawRemove(ND.APP.fontKey);
      return Storage.getFontPref();
    },

    /* ── 1.23.0 백업 메타 — 상태(noah-daily.state.v1)와 별도 키에 마지막 백업 시각만 기록 ── */
    recordBackup: function (iso) {
      var at = (typeof iso === 'string' && iso) ? iso : new Date().toISOString();
      var meta = { lastBackupAt: at };
      try { rawSet(ND.APP.backupMetaKey, JSON.stringify(meta)); } catch (e) { /* ignore */ }
      return meta;
    },

    getBackupMeta: function () {
      var txt = rawGet(ND.APP.backupMetaKey);
      if (!txt) return null;
      try {
        var o = JSON.parse(txt);
        if (!isObj(o) || typeof o.lastBackupAt !== 'string') return null;
        if (isNaN(Date.parse(o.lastBackupAt))) return null;
        return { lastBackupAt: o.lastBackupAt };
      } catch (e) { return null; }
    },

    /* ── 백업 내보내기 ────────────────────────────────── */
    exportJSON: function (state) {
      var exportedAt = new Date().toISOString();
      var payload = {
        app: ND.APP.name,
        schemaVersion: ND.APP.schemaVersion,
        appVersion: ND.APP.version,
        format: ND.APP.backupFormat,
        exportedAt: exportedAt,
        summary: {
          tasks: state.tasks.length,
          habits: state.habits.length,
          goals: (state.goals || []).length,
          roomPresets: (state.roomPresets || []).length,
          outfitPresets: (state.outfitPresets || []).length,
          routinePacks: (state.routinePacks || []).length,
          focusLog: (state.focusLog || []).length,
          logs: Object.keys(state.logs).length
        },
        data: state
      };
      var d = new Date();
      var pad = function (n) { return (n < 10 ? '0' : '') + n; };
      var name = 'noah-daily-backup-' + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + '.json';
      /* 1.23.0: 마지막 백업 시각을 별도 메타 키에 기록 (state·schemaVersion 2 는 그대로) */
      Storage.recordBackup(exportedAt);
      return { filename: name, text: JSON.stringify(payload, null, 2), exportedAt: exportedAt };
    },

    /* 파일 내용 → 검증된 상태 (+ 1.23.0: 백업 파일 메타 — 저장 시각·앱 버전) */
    parseBackup: function (text) {
      if (typeof text !== 'string' || !text.trim()) {
        return { ok: false, errors: ['파일이 비어 있어요. NOAH Daily에서 내보낸 JSON 파일을 골라 주세요.'], warnings: [], state: null, summary: null };
      }
      var raw;
      try { raw = JSON.parse(text); }
      catch (e) { return { ok: false, errors: ['JSON 형식이 아니에요. 깨졌거나 NOAH Daily 백업 파일이 아닐 수 있어요.'], warnings: [], state: null, summary: null }; }
      var body = isObj(raw) && isObj(raw.data) ? raw.data : raw;
      if (isObj(raw) && raw.app && raw.app !== ND.APP.name) {
        return { ok: false, errors: ['다른 앱의 백업 파일이에요. NOAH Daily에서 내보낸 파일을 골라 주세요.'], warnings: [], state: null, summary: null };
      }
      /* 1.23.0: data가 있는데 객체가 아니면 백업 파일 형식이 깨진 것 — 빈 상태로 통과시키지 않고 차단 */
      if (isObj(raw) && Object.prototype.hasOwnProperty.call(raw, 'data') && !isObj(raw.data)) {
        return { ok: false, errors: ['백업 파일의 data 형식이 올바르지 않아요. NOAH Daily에서 내보낸 파일인지 확인해 주세요.'], warnings: [], state: null, summary: null };
      }
      var out = Storage.validate(body);
      if (out && out.ok) {
        var exportedAt = (isObj(raw) && typeof raw.exportedAt === 'string' && !isNaN(Date.parse(raw.exportedAt))) ? raw.exportedAt : null;
        var updatedAt = (isObj(body) && typeof body.updatedAt === 'string' && !isNaN(Date.parse(body.updatedAt))) ? body.updatedAt : null;
        out.meta = {
          app: (isObj(raw) && typeof raw.app === 'string') ? raw.app : null,
          appVersion: (isObj(raw) && typeof raw.appVersion === 'string') ? raw.appVersion : null,
          schemaVersion: (isObj(raw) && typeof raw.schemaVersion === 'number') ? raw.schemaVersion : null,
          exportedAt: exportedAt,
          updatedAt: updatedAt,
          savedAt: exportedAt || updatedAt || null
        };
      }
      return out;
    },

    /* 복원 전 현재 상태를 되돌림 지점으로 보관 */
    snapshot: function (state) {
      try {
        rawSet(ND.APP.backupKey + '.manual', JSON.stringify({ at: new Date().toISOString(), data: state }));
        return true;
      } catch (e) { return false; }
    },

    /* 1.24.0: 복원·초기화 직전 스냅샷 조회 — { at, state, summary } (없거나 깨졌으면 null) */
    getSnapshotInfo: function () {
      var txt = rawGet(ND.APP.backupKey + '.manual');
      if (!txt) return null;
      try {
        var obj = JSON.parse(txt);
        if (!isObj(obj) || !isObj(obj.data)) return null;
        var res = Storage.validate(obj.data, { silent: true });
        if (!res.ok) return null;
        var at = (typeof obj.at === 'string' && !isNaN(Date.parse(obj.at))) ? obj.at : null;
        return { at: at, state: res.state, summary: res.summary };
      } catch (e) { return null; }
    },

    clearSnapshot: function () {
      rawRemove(ND.APP.backupKey + '.manual');
      return true;
    },

    restoreSnapshot: function () {
      var txt = rawGet(ND.APP.backupKey + '.manual');
      if (!txt) return null;
      try {
        var obj = JSON.parse(txt);
        var res = Storage.validate(obj.data, { silent: true });
        return res.ok ? res.state : null;
      } catch (e) { return null; }
    },

    hasSnapshot: function () { return !!rawGet(ND.APP.backupKey + '.manual'); },

    /* 복원 적용: 기존 저장분을 백업 키에 남기고 새 상태 저장 */
    applyRestore: function (newState, prevState) {
      if (prevState) {
        try { rawSet(ND.APP.backupKey, JSON.stringify(prevState)); } catch (e) { /* ignore */ }
      }
      return Storage.save(newState);
    },

    clear: function (keepBackup) {
      rawRemove(ND.APP.storageKey);
      rawRemove(ND.APP.tmpKey);
      if (!keepBackup) {
        rawRemove(ND.APP.backupKey);
        rawRemove(ND.APP.backupKey + '.manual');
        rawRemove(ND.APP.backupMetaKey);
        rawRemove(ND.APP.fontKey);
      }
      memoryStore = {};
      return true;
    },

    sizeKB: function () {
      var t = rawGet(ND.APP.storageKey) || '';
      return Math.round((t.length / 1024) * 10) / 10;
    },

    /* 다운로드 트리거 (브라우저) */
    download: function (filename, text) {
      try {
        var blob = new Blob([text], { type: 'application/json;charset=utf-8' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.rel = 'noopener';
        document.body.appendChild(a);
        a.click();
        setTimeout(function () {
          document.body.removeChild(a);
          URL.revokeObjectURL(url);
        }, 1200);
        return true;
      } catch (e) {
        lastError = e;
        return false;
      }
    }
  };

  ND.Storage = Storage;
})();
