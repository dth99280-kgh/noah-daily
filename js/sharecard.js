/* NOAH Daily — sharecard.js
 * 오늘의 달성 공유 카드(1080×1440 PNG).
 * SVG로 카드를 그리고 → 이미지로 굽고 → 캔버스에 그려 PNG로 만듭니다.
 * 외부 라이브러리·네트워크 없이 오프라인에서도 동작합니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

  var W = 1080;
  var H = 1440;
  var PAD = 72;
  var INNER = W - PAD * 2;               /* 936 */
  var FONT = "'Noto Sans KR','Noto Sans CJK KR','Apple SD Gothic Neo','Malgun Gothic','Segoe UI',Roboto,sans-serif";
  var INK = '#3B2F29';
  var MUTE = '#8D7C71';
  var LINE = 'rgba(120, 96, 82, 0.14)';

  function esc(s) { return ND.Art && ND.Art.escape ? ND.Art.escape(s) : String(s == null ? '' : s); }
  function num(n) { return String(n == null ? 0 : n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function clip(s, max) {
    var str = String(s == null ? '' : s);
    if (str.length <= max) return str;
    return str.slice(0, max - 1) + '…';
  }
  function paletteOf(state) {
    var id = (state && state.settings && state.settings.accent) || 'peach';
    return ND.PALETTES[id] || ND.PALETTES.peach;
  }

  /* ── 카드에 들어갈 수치 (테스트·미리보기에서도 사용) ── */
  function characterLine(state, day) {
    try {
      var kind = (day.tasks.length && day.doneCount === day.tasks.length) ? 'done' : (day.tasks.length || day.habits.length ? 'greet' : 'empty');
      return ND.Logic.characterLine(state, kind) || '';
    } catch (e) { return ''; }
  }

  function stats(state) {
    var L = ND.Logic;
    var t = L.todayKey();
    var day = L.dayInfo(state, t);
    var lv = ND.levelInfo(state.progress.xp);
    var ch = ND.characterById(state.profile.characterId);
    var log = day.log;
    var mood = log && log.mood ? ND.moodByValue(log.mood) : null;
    var all = L.goalList(state);
    var goals = [];
    all.forEach(function (g) {
      if (goals.length >= 3) return;
      var p = L.goalProgress(state, g);
      goals.push({
        id: g.id,
        title: g.title,
        status: g.status,
        percent: g.status === 'done' ? 100 : p.percent,
        detail: L.goalDetailText(p),
        ratio: g.status === 'done' ? 1 : p.ratio
      });
    });
    var d = L.parseKey(t);
    return {
      key: t,
      dateLabel: d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + ND.WEEKDAYS_FULL[L.weekdayOf(t)],
      shortDate: d.getFullYear() + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + ('0' + d.getDate()).slice(-2),
      done: day.doneCount,
      total: day.tasks.length,
      habitsDone: day.habitDone,
      habitsTotal: day.habits.length,
      streak: L.dayStreak(state),
      xp: lv.total,
      xpRatio: lv.ratio,
      level: lv.level,
      remain: lv.remain,
      maxed: lv.maxed,
      points: state.progress.points,
      characterId: ch.id,
      species: ch.species,
      characterName: state.profile.characterName || ch.defaultName,
      moodValue: mood ? mood.value : null,
      moodLabel: mood ? mood.label : '',
      moodEmoji: mood ? mood.emoji : '',
      moodColor: mood ? mood.color : '',
      note: log && log.note ? log.note : '',
      characterLine: characterLine(state, day),
      goalYear: ND.SEASON.goalYear,
      goals: goals
    };
  }

  /* ── 카드 SVG ─────────────────────────────────────── */
  function build(state, opts) {
    opts = opts || {};
    var s = stats(state);
    var pal = paletteOf(state);
    var l = pal.light;
    var brand = l.brand, strong = l.strong, soft = l.soft, tint = l.tint, ink = l.ink;

    var uid = 'sc' + Math.random().toString(36).slice(2, 8);
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" font-family="' + esc(FONT) + '">');
    out.push('<defs>' +
      '<linearGradient id="' + uid + 'bg" x1="0" y1="0" x2="0.3" y2="1">' +
      '<stop offset="0%" stop-color="#FFFDFA"/>' +
      '<stop offset="52%" stop-color="#FFF9F3"/>' +
      '<stop offset="100%" stop-color="' + tint + '"/>' +
      '</linearGradient>' +
      '<linearGradient id="' + uid + 'hero" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF"/>' +
      '<stop offset="100%" stop-color="' + soft + '"/>' +
      '</linearGradient>' +
      '</defs>');

    /* 배경 */
    out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + uid + 'bg)"/>');
    out.push('<circle cx="985" cy="70" r="215" fill="' + soft + '" opacity="0.55"/>');
    out.push('<circle cx="60" cy="1345" r="180" fill="' + soft + '" opacity="0.5"/>');
    out.push('<circle cx="1010" cy="1230" r="86" fill="' + brand + '" opacity="0.10"/>');
    out.push('<rect x="26" y="26" width="' + (W - 52) + '" height="' + (H - 52) + '" rx="46" fill="none" stroke="' + brand + '" stroke-opacity="0.20" stroke-width="3"/>');

    /* 상단 브랜드 · 날짜 */
    out.push('<rect x="' + PAD + '" y="72" width="252" height="56" rx="28" fill="' + brand + '"/>');
    out.push('<text x="' + (PAD + 126) + '" y="110" font-size="27" font-weight="700" fill="' + l.onBrand + '" text-anchor="middle" letter-spacing="1.5">NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="110" font-size="26" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.shortDate) + '</text>');

    out.push('<text x="' + PAD + '" y="228" font-size="66" font-weight="800" fill="' + INK + '" letter-spacing="-1">오늘의 달성</text>');
    out.push('<text x="' + PAD + '" y="274" font-size="27" font-weight="600" fill="' + MUTE + '">' + esc(s.dateLabel) + '</text>');

    /* 캐릭터 패널 */
    var panelY = 316, panelH = 402;
    out.push('<rect x="' + PAD + '" y="' + (panelY + 10) + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="' + ink + '" opacity="0.06"/>');
    out.push('<rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="url(#' + uid + 'hero)" stroke="' + brand + '" stroke-opacity="0.22" stroke-width="2"/>');
    out.push('<circle cx="' + (PAD + 205) + '" cy="' + (panelY + 200) + '" r="150" fill="#FFFFFF" opacity="0.75"/>');
    out.push('<circle cx="' + (PAD + 205) + '" cy="' + (panelY + 200) + '" r="150" fill="' + brand + '" opacity="0.07"/>');

    /* 캐릭터: viewBox 200×210 비율 유지 */
    var portrait = ND.Art.portraitSvg(s.characterId, {
      expression: s.moodValue === null ? 'happy' : ND.Art.expressionFromMood(s.moodValue),
      pose: 'idle',
      equipped: state.inventory.equipped,
      flat: true,
      reduced: true,
      embed: true
    });
    var pw = 300, ph = Math.round(pw * 210 / 200);
    var px = PAD + 205 - pw / 2;
    var py = panelY + 200 - ph / 2 + 6;
    out.push(portrait.replace('<svg ', '<svg x="' + Math.round(px) + '" y="' + Math.round(py) + '" width="' + pw + '" height="' + ph + '" '));

    /* 이름 · 레벨 */
    var infoX = PAD + 400;
    out.push('<text x="' + infoX + '" y="' + (panelY + 108) + '" font-size="46" font-weight="800" fill="' + INK + '">' + esc(clip(s.characterName, 10)) + '</text>');
    out.push('<rect x="' + infoX + '" y="' + (panelY + 130) + '" width="132" height="44" rx="22" fill="' + strong + '"/>');
    out.push('<text x="' + (infoX + 66) + '" y="' + (panelY + 160) + '" font-size="25" font-weight="800" fill="#FFFFFF" text-anchor="middle">Lv.' + s.level + '</text>');
    out.push('<text x="' + (infoX + 152) + '" y="' + (panelY + 160) + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(s.species) + '</text>');

    /* XP 바 */
    var barX = infoX, barY = panelY + 196, barW = W - PAD - 36 - barX, barH = 16;
    out.push('<rect x="' + barX + '" y="' + barY + '" width="' + barW + '" height="' + barH + '" rx="8" fill="' + ink + '" opacity="0.10"/>');
    out.push('<rect x="' + barX + '" y="' + barY + '" width="' + Math.max(8, Math.round(barW * Math.min(1, s.xpRatio))) + '" height="' + barH + '" rx="8" fill="' + brand + '"/>');
    out.push('<text x="' + barX + '" y="' + (barY + 50) + '" font-size="22" font-weight="700" fill="' + MUTE + '">' + num(s.xp) + ' XP</text>');
    out.push('<text x="' + (barX + barW) + '" y="' + (barY + 50) + '" font-size="22" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + (s.maxed ? '최고 레벨' : '다음 레벨까지 ' + num(s.remain) + ' XP') + '</text>');

    /* 기분 · 연속 */
    out.push('<line x1="' + infoX + '" y1="' + (panelY + 268) + '" x2="' + (W - PAD - 36) + '" y2="' + (panelY + 268) + '" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + infoX + '" y="' + (panelY + 306) + '" font-size="23" font-weight="700" fill="' + MUTE + '">오늘의 기분</text>');
    if (s.moodValue) {
      out.push('<circle cx="' + (infoX + 28) + '" cy="' + (panelY + 346) + '" r="28" fill="' + s.moodColor + '" opacity="0.18"/>');
      out.push('<text x="' + (infoX + 28) + '" y="' + (panelY + 361) + '" font-size="34" text-anchor="middle">' + esc(s.moodEmoji) + '</text>');
      out.push('<text x="' + (infoX + 72) + '" y="' + (panelY + 362) + '" font-size="30" font-weight="800" fill="' + INK + '">' + esc(s.moodLabel) + '</text>');
    } else {
      out.push('<circle cx="' + (infoX + 28) + '" cy="' + (panelY + 346) + '" r="24" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (infoX + 72) + '" y="' + (panelY + 362) + '" font-size="28" font-weight="700" fill="' + MUTE + '">아직 기록 전</text>');
    }
    var streakText = s.streak > 0 ? s.streak + '일 연속 달성' : '오늘도 한 걸음';
    out.push('<rect x="' + (W - PAD - 36 - 246) + '" y="' + (panelY + 326) + '" width="246" height="52" rx="26" fill="' + soft + '"/>');
    out.push('<text x="' + (W - PAD - 36 - 123) + '" y="' + (panelY + 360) + '" font-size="24" font-weight="800" fill="' + ink + '" text-anchor="middle">' + esc(streakText) + '</text>');

    /* 수치 타일 */
    var tileY = 748, tileH = 142, gap = 20;
    var tileW = Math.floor((INNER - gap * 2) / 3);
    var tiles = [
      { label: '완료한 할 일', value: s.done, sub: '/ ' + s.total },
      { label: '완료한 습관', value: s.habitsDone, sub: '/ ' + s.habitsTotal },
      { label: '모은 별', value: num(s.points), sub: '개' }
    ];
    tiles.forEach(function (tile, i) {
      var x = PAD + i * (tileW + gap);
      out.push('<rect x="' + x + '" y="' + (tileY + 8) + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="' + ink + '" opacity="0.05"/>');
      out.push('<rect x="' + x + '" y="' + tileY + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (x + 32) + '" y="' + (tileY + 52) + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(tile.label) + '</text>');
      out.push('<text x="' + (x + 32) + '" y="' + (tileY + 116) + '" font-size="52" font-weight="800" fill="' + INK + '">' + esc(String(tile.value)) +
        '<tspan font-size="26" font-weight="700" fill="' + MUTE + '"> ' + esc(tile.sub) + '</tspan></text>');
    });

    /* 목표 */
    var goalHeadY = 952;
    out.push('<text x="' + PAD + '" y="' + goalHeadY + '" font-size="34" font-weight="800" fill="' + INK + '">' + s.goalYear + ' 목표</text>');
    out.push('<text x="' + (W - PAD) + '" y="' + goalHeadY + '" font-size="23" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + (s.goals.length ? s.goals.length + '개 진행 중' : '아직 세운 목표가 없어요') + '</text>');

    var rowY = goalHeadY + 24;
    var rowH = s.goals.length >= 3 ? 102 : 108;
    var step = rowH + 10;
    if (!s.goals.length) {
      out.push('<rect x="' + PAD + '" y="' + rowY + '" width="' + INNER + '" height="248" rx="30" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (PAD + 32) + '" y="' + (rowY + 64) + '" font-size="28" font-weight="700" fill="' + INK + '">새해 목표를 세워 보세요</text>');
      out.push('<text x="' + (PAD + 32) + '" y="' + (rowY + 106) + '" font-size="23" font-weight="600" fill="' + MUTE + '">홈의 목표 카드에서 최대 3개까지 세울 수 있어요.</text>');
      out.push('<line x1="' + (PAD + 32) + '" y1="' + (rowY + 138) + '" x2="' + (W - PAD - 32) + '" y2="' + (rowY + 138) + '" stroke="' + LINE + '" stroke-width="2" stroke-dasharray="6 8"/>');
      out.push('<text x="' + (PAD + 32) + '" y="' + (rowY + 182) + '" font-size="23" font-weight="700" fill="' + strong + '">예: 물 2L 마시기 · 하루 30분 걷기</text>');
      out.push('<text x="' + (PAD + 32) + '" y="' + (rowY + 216) + '" font-size="22" font-weight="600" fill="' + MUTE + '">오늘의 작은 실천이 목표를 채워요.</text>');
      rowY += 248;
    } else {
      s.goals.forEach(function (g) {
        out.push('<rect x="' + PAD + '" y="' + rowY + '" width="' + INNER + '" height="' + rowH + '" rx="28" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
        out.push('<text x="' + (PAD + 30) + '" y="' + (rowY + 40) + '" font-size="27" font-weight="800" fill="' + INK + '">' + esc(clip(g.title, 24)) + '</text>');
        out.push('<text x="' + (W - PAD - 30) + '" y="' + (rowY + 40) + '" font-size="25" font-weight="800" fill="' + strong + '" text-anchor="end">' + (g.status === 'done' ? '완료' : g.percent + '%') + '</text>');
        var bw = INNER - 60;
        out.push('<rect x="' + (PAD + 30) + '" y="' + (rowY + 56) + '" width="' + bw + '" height="13" rx="7" fill="' + ink + '" opacity="0.10"/>');
        out.push('<rect x="' + (PAD + 30) + '" y="' + (rowY + 56) + '" width="' + Math.max(7, Math.round(bw * Math.min(1, g.ratio))) + '" height="13" rx="7" fill="' + brand + '"/>');
        out.push('<text x="' + (PAD + 30) + '" y="' + (rowY + 92) + '" font-size="21" font-weight="600" fill="' + MUTE + '">' + esc(clip(g.detail, 46)) + '</text>');
        rowY += step;
      });
      rowY -= 10;
    }

    /* 한 줄 일기 · 캐릭터 한미디 (자리가 남을 때만) */
    var cursor = rowY;
    if (s.note && cursor + 92 < 1310) {
      out.push('<rect x="' + PAD + '" y="' + (cursor + 16) + '" width="' + INNER + '" height="76" rx="26" fill="' + soft + '" opacity="0.7"/>');
      out.push('<text x="' + (PAD + 26) + '" y="' + (cursor + 50) + '" font-size="21" font-weight="700" fill="' + ink + '">오늘의 한 줄</text>');
      out.push('<text x="' + (PAD + 26) + '" y="' + (cursor + 78) + '" font-size="23" font-weight="700" fill="' + INK + '">' + esc(clip(s.note.replace(/\s+/g, ' '), 38)) + '</text>');
      cursor += 100;
    }
    if (s.characterLine && cursor + 150 < 1330) {
      var bubbleH = (cursor + 210 < 1330) ? 176 : 112;
      var bubbleTop = cursor + 22;
      var labelY = bubbleTop + Math.round(bubbleH * 0.42);
      var lineY = bubbleTop + Math.round(bubbleH * 0.72);
      out.push('<rect x="' + PAD + '" y="' + bubbleTop + '" width="' + INNER + '" height="' + bubbleH + '" rx="32" fill="' + soft + '" opacity="0.72"/>');
      out.push('<text x="' + (PAD + 32) + '" y="' + labelY + '" font-size="21" font-weight="700" fill="' + ink + '">' + esc(clip(s.characterName, 10)) + '의 한마디</text>');
      out.push('<text x="' + (PAD + 32) + '" y="' + lineY + '" font-size="27" font-weight="700" fill="' + INK + '">“ ' + esc(clip(s.characterLine, 32)) + ' ”</text>');
    }

    /* 푸터 */
    out.push('<line x1="' + PAD + '" y1="1342" x2="' + (W - PAD) + '" y2="1342" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + PAD + '" y="1384" font-size="25" font-weight="700" fill="' + strong + '">오늘도 한 걸음, NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="1384" font-size="20" font-weight="600" fill="' + MUTE + '" text-anchor="end">dth99280-kgh.github.io/noah-daily</text>');

    out.push('</svg>');
    return out.join('');
  }

  /* ── 1.12.0 이번 달 리포트 카드 (1080×1440) ────────────── */
  function monthStats(state) {
    var L = ND.Logic;
    var r = L.monthReport(state);
    var line = L.monthReportLine(r);
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var m = r.moods.top;
    return {
      year: r.year, month: r.month, monthLabel: r.monthLabel,
      shortMonth: r.year + '.' + ('0' + (r.month + 1)).slice(-2),
      fromLabel: r.monthLabel + ' 1일' + (r.uptoDay > 1 ? ' ~ ' + r.uptoDay + '일' : ''),
      rangeTitle: r.year + '년 ' + r.monthLabel + ' 1일' + (r.uptoDay > 1 ? ' ~ ' + r.uptoDay + '일' : '') + ' 기록',
      hasData: r.hasData,
      avgRate: r.avgRate, avgPct: Math.round(r.avgRate * 100),
      done: r.done, tasksDone: r.tasksDone, habitsDone: r.habitsDone,
      perfectDays: r.perfectDays, bestStreak: r.bestStreak, activeDays: r.activeDays,
      bestWeekday: r.bestWeekday,
      topCategory: r.topCategory,
      mood: m ? { value: m.value, label: m.label, short: m.short, emoji: m.emoji, color: m.color, count: m.count, total: r.moods.total } : null,
      lineEmoji: line.emoji, lineText: line.text,
      compareText: r.compare.text, compareShort: r.compare.short, compareHasPrev: r.compare.hasPrev,
      characterId: ch.id, species: ch.species,
      characterName: state.profile.characterName || ch.defaultName,
      level: lv.level, points: state.progress.points
    };
  }

  /* SVG <text>는 자동 줄바꿈이 없어 단어 경계에서 직접 나눕니다 (한글 단어 안에서 끊지 않음) */
  function wrapLines(text, maxLen, maxLines) {
    var words = String(text || '').split(/\s+/).filter(Boolean);
    var lines = [], cur = '';
    words.forEach(function (w) {
      if (!cur) cur = w;
      else if ((cur + ' ' + w).length <= maxLen) cur += ' ' + w;
      else { lines.push(cur); cur = w; }
    });
    if (cur) lines.push(cur);
    if (lines.length > maxLines) {
      lines = lines.slice(0, maxLines);
      lines[maxLines - 1] = clip(lines[maxLines - 1], maxLen - 1);
    }
    return lines;
  }

  /* 두 줄로 나눌 때 앞뒤 길이를 고르게 — 한 낱말만 다음 줄에 남지 않게 (SVG는 자동 줄바꿈이 없음) */
  function balancedLines(text, maxLen, maxLines) {
    var words = String(text || '').split(/\s+/).filter(Boolean);
    var full = words.join(' ');
    if (full.length <= maxLen || maxLines < 2) return [full];
    if (words.length >= 2) {
      var best = null;
      for (var i = 1; i < words.length; i++) {
        var a = words.slice(0, i).join(' '), b = words.slice(i).join(' ');
        if (a.length > maxLen || b.length > maxLen) continue;
        var score = Math.max(a.length, b.length) + Math.abs(a.length - b.length) * 0.5;
        if (!best || score < best.score) best = { score: score, lines: [a, b] };
      }
      if (best) return best.lines;
    }
    return wrapLines(text, maxLen, maxLines);
  }

  function buildMonth(state) {
    var s = monthStats(state);
    var pal = paletteOf(state);
    var l = pal.light;
    var brand = l.brand, strong = l.strong, soft = l.soft, tint = l.tint, ink = l.ink;
    var uid = 'm' + Math.random().toString(36).slice(2, 8);
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" font-family="' + esc(FONT) + '">');
    out.push('<defs>' +
      '<linearGradient id="' + uid + 'bg" x1="0" y1="0" x2="0.3" y2="1">' +
      '<stop offset="0%" stop-color="#FFFDFA"/>' +
      '<stop offset="52%" stop-color="#FFF9F3"/>' +
      '<stop offset="100%" stop-color="' + tint + '"/>' +
      '</linearGradient>' +
      '<linearGradient id="' + uid + 'hero" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF"/>' +
      '<stop offset="100%" stop-color="' + soft + '"/>' +
      '</linearGradient>' +
      '</defs>');

    /* 배경 */
    out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + uid + 'bg)"/>');
    out.push('<circle cx="985" cy="70" r="215" fill="' + soft + '" opacity="0.55"/>');
    out.push('<circle cx="60" cy="1345" r="180" fill="' + soft + '" opacity="0.5"/>');
    out.push('<circle cx="1010" cy="1230" r="86" fill="' + brand + '" opacity="0.10"/>');
    out.push('<rect x="26" y="26" width="' + (W - 52) + '" height="' + (H - 52) + '" rx="46" fill="none" stroke="' + brand + '" stroke-opacity="0.20" stroke-width="3"/>');

    /* 상단 브랜드 · 달 */
    out.push('<rect x="' + PAD + '" y="72" width="252" height="56" rx="28" fill="' + brand + '"/>');
    out.push('<text x="' + (PAD + 126) + '" y="110" font-size="27" font-weight="700" fill="' + l.onBrand + '" text-anchor="middle" letter-spacing="1.5">NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="110" font-size="26" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.shortMonth) + '</text>');

    out.push('<text x="' + PAD + '" y="228" font-size="66" font-weight="800" fill="' + INK + '" letter-spacing="-1">' + esc(s.monthLabel + ' 리포트') + '</text>');
    out.push('<text x="' + PAD + '" y="274" font-size="27" font-weight="600" fill="' + MUTE + '">' + esc(s.rangeTitle) + '</text>');

    /* 캐릭터 패널 */
    var panelY = 316, panelH = 402;
    out.push('<rect x="' + PAD + '" y="' + (panelY + 10) + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="' + ink + '" opacity="0.06"/>');
    out.push('<rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="url(#' + uid + 'hero)" stroke="' + brand + '" stroke-opacity="0.22" stroke-width="2"/>');
    out.push('<circle cx="' + (PAD + 205) + '" cy="' + (panelY + 200) + '" r="150" fill="#FFFFFF" opacity="0.75"/>');
    out.push('<circle cx="' + (PAD + 205) + '" cy="' + (panelY + 200) + '" r="150" fill="' + brand + '" opacity="0.07"/>');
    var portrait = ND.Art.portraitSvg(s.characterId, {
      expression: s.hasData && s.avgPct >= 80 ? 'celebrate' : 'happy',
      pose: 'idle',
      equipped: state.inventory.equipped,
      flat: true,
      reduced: true,
      embed: true
    });
    var pw = 300, ph = Math.round(pw * 210 / 200);
    var px = PAD + 205 - pw / 2;
    var py = panelY + 200 - ph / 2 + 6;
    out.push(portrait.replace('<svg ', '<svg x="' + Math.round(px) + '" y="' + Math.round(py) + '" width="' + pw + '" height="' + ph + '" '));

    var infoX = PAD + 400;
    out.push('<text x="' + infoX + '" y="' + (panelY + 96) + '" font-size="46" font-weight="800" fill="' + INK + '">' + esc(clip(s.characterName, 10)) + '</text>');
    out.push('<rect x="' + infoX + '" y="' + (panelY + 118) + '" width="132" height="44" rx="22" fill="' + strong + '"/>');
    out.push('<text x="' + (infoX + 66) + '" y="' + (panelY + 148) + '" font-size="25" font-weight="800" fill="#FFFFFF" text-anchor="middle">Lv.' + s.level + '</text>');
    out.push('<text x="' + (infoX + 152) + '" y="' + (panelY + 148) + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(s.species) + '</text>');

    out.push('<line x1="' + infoX + '" y1="' + (panelY + 192) + '" x2="' + (W - PAD - 36) + '" y2="' + (panelY + 192) + '" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + infoX + '" y="' + (panelY + 234) + '" font-size="23" font-weight="700" fill="' + MUTE + '">이번 달 기분</text>');
    if (s.mood) {
      out.push('<circle cx="' + (infoX + 28) + '" cy="' + (panelY + 296) + '" r="28" fill="' + s.mood.color + '" opacity="0.18"/>');
      out.push('<text x="' + (infoX + 28) + '" y="' + (panelY + 307) + '" font-size="34" text-anchor="middle">' + esc(s.mood.emoji) + '</text>');
      out.push('<text x="' + (infoX + 70) + '" y="' + (panelY + 307) + '" font-size="30" font-weight="800" fill="' + INK + '">' + esc(s.mood.label) + '</text>');
    } else {
      out.push('<circle cx="' + (infoX + 28) + '" cy="' + (panelY + 296) + '" r="24" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (infoX + 70) + '" y="' + (panelY + 307) + '" font-size="28" font-weight="700" fill="' + MUTE + '">기분 기록 없음</text>');
    }
    var streakText = s.bestStreak > 0 ? '최고 ' + s.bestStreak + '일 연속' : '연속 기록 없음';
    out.push('<rect x="' + (W - PAD - 36 - 246) + '" y="' + (panelY + 270) + '" width="246" height="52" rx="26" fill="' + soft + '"/>');
    out.push('<text x="' + (W - PAD - 36 - 123) + '" y="' + (panelY + 304) + '" font-size="24" font-weight="800" fill="' + ink + '" text-anchor="middle">' + esc(streakText) + '</text>');

    /* 수치 타일: 루틴 달성률 · 완료 · 완벽한 날 */
    var tileY = 748, tileH = 142, gap = 20;
    var tileW = Math.floor((INNER - gap * 2) / 3);
    var tiles = [
      { label: '루틴 달성률', value: String(s.avgPct), sub: '%' },
      { label: '완료', value: num(s.done), sub: '개' },
      { label: '완벽한 날', value: String(s.perfectDays), sub: '일' }
    ];
    tiles.forEach(function (tile, i) {
      var x = PAD + i * (tileW + gap);
      out.push('<rect x="' + x + '" y="' + (tileY + 8) + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="' + ink + '" opacity="0.05"/>');
      out.push('<rect x="' + x + '" y="' + tileY + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (x + 32) + '" y="' + (tileY + 52) + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(tile.label) + '</text>');
      out.push('<text x="' + (x + 32) + '" y="' + (tileY + 116) + '" font-size="52" font-weight="800" fill="' + INK + '">' + esc(tile.value) +
        '<tspan font-size="26" font-weight="700" fill="' + MUTE + '">' + (tile.sub === '%' ? '' : ' ') + esc(tile.sub) + '</tspan></text>');
    });

    /* 한 줄 총평 */
    var boxY = 918, boxH = 178;
    out.push('<rect x="' + PAD + '" y="' + boxY + '" width="' + INNER + '" height="' + boxH + '" rx="36" fill="' + soft + '" opacity="0.72"/>');
    out.push('<text x="' + (PAD + 32) + '" y="' + (boxY + 48) + '" font-size="21" font-weight="700" fill="' + ink + '">이번 달 한 줄 총평</text>');
    out.push('<text x="' + (PAD + 34) + '" y="' + (boxY + 118) + '" font-size="44">' + esc(s.lineEmoji) + '</text>');
    var lines = wrapLines(s.lineText, 22, 2);
    lines.forEach(function (ln, i) {
      out.push('<text x="' + (PAD + 100) + '" y="' + (boxY + 108 + i * 48) + '" font-size="33" font-weight="800" fill="' + INK + '">' + esc(ln) + '</text>');
    });

    /* 요약 카드: 카테고리 · 요일 · 지난달 비교 */
    var cardY = 1116, cardH = 190;
    out.push('<rect x="' + PAD + '" y="' + cardY + '" width="' + INNER + '" height="' + cardH + '" rx="30" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<line x1="' + (PAD + 30) + '" y1="' + (cardY + 64) + '" x2="' + (W - PAD - 30) + '" y2="' + (cardY + 64) + '" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<line x1="' + (PAD + 30) + '" y1="' + (cardY + 127) + '" x2="' + (W - PAD - 30) + '" y2="' + (cardY + 127) + '" stroke="' + LINE + '" stroke-width="2"/>');
    var rows = [
      { label: '가장 잘 지킨 카테고리', value: s.topCategory ? s.topCategory.icon + ' ' + s.topCategory.label + ' ' + Math.round(s.topCategory.rate * 100) + '%' : '–' },
      { label: '가장 활발한 요일', value: s.bestWeekday ? s.bestWeekday.label + '요일 · ' + s.bestWeekday.done + '개' : '–' },
      { label: '지난달 비교', value: s.compareShort || s.compareText }
    ];
    rows.forEach(function (row, i) {
      var baseY = cardY + 43 + i * 63;
      out.push('<text x="' + (PAD + 30) + '" y="' + baseY + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(row.label) + '</text>');
      out.push('<text x="' + (W - PAD - 30) + '" y="' + baseY + '" font-size="24" font-weight="800" fill="' + INK + '" text-anchor="end">' + esc(row.value) + '</text>');
    });

    /* 푸터 */
    out.push('<line x1="' + PAD + '" y1="1342" x2="' + (W - PAD) + '" y2="1342" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + PAD + '" y="1384" font-size="25" font-weight="700" fill="' + strong + '">오늘도 한 걸음, NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="1384" font-size="20" font-weight="600" fill="' + MUTE + '" text-anchor="end">dth99280-kgh.github.io/noah-daily</text>');

    out.push('</svg>');
    return out.join('');
  }

  /* ── SVG → PNG ─────────────────────────────────────── */
  function rasterize(svg, cb) {
    var img = new Image();
    var done = false;
    function finish(err, canvas) {
      if (done) return;
      done = true;
      cb(err, canvas);
    }
    img.onload = function () {
      try {
        var canvas = document.createElement('canvas');
        canvas.width = W;
        canvas.height = H;
        var ctx = canvas.getContext('2d');
        ctx.fillStyle = '#FFFBF7';
        ctx.fillRect(0, 0, W, H);
        ctx.drawImage(img, 0, 0, W, H);
        finish(null, canvas);
      } catch (e) { finish(e); }
    };
    img.onerror = function () { finish(new Error('카드 이미지를 만들지 못했어요.')); };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  }

  /* Promise 또는 콜백으로 PNG 데이터를 돌려줍니다. */
  function png(state, cb) {
    var ready = (ND.Art && ND.Art.ensureCharImages)
      ? ND.Art.ensureCharImages(state && state.inventory ? state.inventory.equipped : null,
          state && state.profile ? state.profile.characterId : null)
      : Promise.resolve(true);
    var promise = ready.then(function () {
      return new Promise(function (resolve, reject) {
        var svg;
        try { svg = build(state); } catch (e) { reject(e); return; }
        rasterize(svg, function (err, canvas) {
          if (err) { reject(err); return; }
          var info = { width: W, height: H, dataUrl: '', bytes: 0, blob: null };
          function okBlob(blob) {
            info.blob = blob;
            info.bytes = blob ? blob.size : 0;
            try { info.dataUrl = canvas.toDataURL('image/png'); } catch (e2) { info.dataUrl = ''; }
            resolve(info);
          }
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) { okBlob(blob); }, 'image/png');
          } else {
            okBlob(null);
            info.dataUrl = canvas.toDataURL('image/png');
          }
        });
      });
    });
    if (cb) {
      promise.then(function (r) { cb(null, r); }, function (e) { cb(e); });
    }
    return promise;
  }

  function fileName(state) {
    return 'noah-daily-' + ND.Logic.todayKey() + '.png';
  }

  /* 내려받기 (사용자가 버튼을 눌렀을 때만 호출) */
  function download(state) {
    return png(state).then(function (info) {
      var a = document.createElement('a');
      a.href = info.dataUrl || (info.blob ? URL.createObjectURL(info.blob) : '');
      a.download = fileName(state);
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 1200);
      return info;
    });
  }

  /* 1.12.0: 이번 달 리포트 카드 PNG (오늘의 달성 카드와 같은 캔버스 굽기 흐름) */
  function monthPng(state, cb) {
    var ready = (ND.Art && ND.Art.ensureCharImages)
      ? ND.Art.ensureCharImages(state && state.inventory ? state.inventory.equipped : null,
          state && state.profile ? state.profile.characterId : null)
      : Promise.resolve(true);
    var promise = ready.then(function () {
      return new Promise(function (resolve, reject) {
        var svg;
        try { svg = buildMonth(state); } catch (e) { reject(e); return; }
        rasterize(svg, function (err, canvas) {
          if (err) { reject(err); return; }
          var info = { width: W, height: H, dataUrl: '', bytes: 0, blob: null };
          function okBlob(blob) {
            info.blob = blob;
            info.bytes = blob ? blob.size : 0;
            try { info.dataUrl = canvas.toDataURL('image/png'); } catch (e2) { info.dataUrl = ''; }
            resolve(info);
          }
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) { okBlob(blob); }, 'image/png');
          } else {
            okBlob(null);
            info.dataUrl = canvas.toDataURL('image/png');
          }
        });
      });
    });
    if (cb) {
      promise.then(function (r) { cb(null, r); }, function (e) { cb(e); });
    }
    return promise;
  }

  function monthFileName(state) {
    var r = monthStats(state);
    return 'noah-daily-month-' + r.year + '-' + ('0' + (r.month + 1)).slice(-2) + '.png';
  }

  /* ── 1.19.0 이번 주 리포트 카드 (1080×1440) ───────────── */
  function weekStats(state) {
    var L = ND.Logic;
    var r = L.weekReport(state);
    var line = L.weekReportLine(r);
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var f = L.parseKey(r.from), t = L.parseKey(r.to);
    var bw = r.bestWeekday;
    return {
      from: r.from, to: r.to,
      shortRange: (f.getMonth() + 1) + '.' + f.getDate() + '–' + (t.getMonth() + 1) + '.' + t.getDate(),
      rangeTitle: f.getFullYear() + '년 ' + (f.getMonth() + 1) + '월 ' + f.getDate() + '일 ~ ' + (t.getMonth() + 1) + '월 ' + t.getDate() + '일 기록',
      hasData: r.hasData,
      avgRate: r.avgRate, avgPct: Math.round(r.avgRate * 100),
      done: r.totalDone, totalAll: r.totalAll,
      tasksDone: r.tasksDone, habitsDone: r.habitsDone,
      bestStreak: r.bestStreak, activeDays: r.activeDays, perfectDays: r.perfectDays,
      days: r.days.map(function (d) {
        return { key: d.key, weekday: d.weekday, label: d.label, dayNum: d.dayNum, total: d.total, done: d.done, rate: d.rate };
      }),
      bestWeekday: bw ? { weekday: bw.weekday, label: bw.weekday + '요일', done: bw.done } : null,
      topCategory: r.topCategory,
      compare: r.compare,
      lineEmoji: line.emoji, lineText: line.text, lineKey: line.key,
      characterId: ch.id, species: ch.species,
      characterName: state.profile.characterName || ch.defaultName,
      level: lv.level, points: state.progress.points
    };
  }

  function buildWeek(state) {
    var s = weekStats(state);
    var pal = paletteOf(state);
    var l = pal.light;
    var brand = l.brand, strong = l.strong, soft = l.soft, tint = l.tint, ink = l.ink;
    var uid = 'w' + Math.random().toString(36).slice(2, 8);
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" font-family="' + esc(FONT) + '">');
    out.push('<defs>' +
      '<linearGradient id="' + uid + 'bg" x1="0" y1="0" x2="0.3" y2="1">' +
      '<stop offset="0%" stop-color="#FFFDFA"/>' +
      '<stop offset="52%" stop-color="#FFF9F3"/>' +
      '<stop offset="100%" stop-color="' + tint + '"/>' +
      '</linearGradient>' +
      '<linearGradient id="' + uid + 'hero" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF"/>' +
      '<stop offset="100%" stop-color="' + soft + '"/>' +
      '</linearGradient>' +
      '</defs>');

    /* 배경 */
    out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + uid + 'bg)"/>');
    out.push('<circle cx="985" cy="70" r="215" fill="' + soft + '" opacity="0.55"/>');
    out.push('<circle cx="60" cy="1345" r="180" fill="' + soft + '" opacity="0.5"/>');
    out.push('<circle cx="1010" cy="1230" r="86" fill="' + brand + '" opacity="0.10"/>');
    out.push('<rect x="26" y="26" width="' + (W - 52) + '" height="' + (H - 52) + '" rx="46" fill="none" stroke="' + brand + '" stroke-opacity="0.20" stroke-width="3"/>');

    /* 상단 브랜드 · 날짜 범위 */
    out.push('<rect x="' + PAD + '" y="72" width="252" height="56" rx="28" fill="' + brand + '"/>');
    out.push('<text x="' + (PAD + 126) + '" y="110" font-size="27" font-weight="700" fill="' + l.onBrand + '" text-anchor="middle" letter-spacing="1.5">NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="110" font-size="26" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.shortRange) + '</text>');

    out.push('<text x="' + PAD + '" y="228" font-size="66" font-weight="800" fill="' + INK + '" letter-spacing="-1">주간 리포트</text>');
    out.push('<text x="' + PAD + '" y="274" font-size="27" font-weight="600" fill="' + MUTE + '">' + esc(s.rangeTitle) + '</text>');

    /* 캐릭터 패널 */
    var panelY = 316, panelH = 330;
    out.push('<rect x="' + PAD + '" y="' + (panelY + 10) + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="' + ink + '" opacity="0.06"/>');
    out.push('<rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="url(#' + uid + 'hero)" stroke="' + brand + '" stroke-opacity="0.22" stroke-width="2"/>');
    out.push('<circle cx="' + (PAD + 150) + '" cy="' + (panelY + 165) + '" r="128" fill="#FFFFFF" opacity="0.75"/>');
    out.push('<circle cx="' + (PAD + 150) + '" cy="' + (panelY + 165) + '" r="128" fill="' + brand + '" opacity="0.07"/>');
    var portrait = ND.Art.portraitSvg(s.characterId, {
      expression: s.hasData && s.avgPct >= 80 ? 'celebrate' : 'happy',
      pose: 'idle',
      equipped: state.inventory.equipped,
      flat: true,
      reduced: true,
      embed: true
    });
    var pw = 250, ph = Math.round(pw * 210 / 200);
    var px = PAD + 150 - pw / 2;
    var py = panelY + 165 - ph / 2 + 6;
    out.push(portrait.replace('<svg ', '<svg x="' + Math.round(px) + '" y="' + Math.round(py) + '" width="' + pw + '" height="' + ph + '" '));

    var infoX = PAD + 330;
    out.push('<text x="' + infoX + '" y="' + (panelY + 78) + '" font-size="46" font-weight="800" fill="' + INK + '">' + esc(clip(s.characterName, 10)) + '</text>');
    out.push('<rect x="' + infoX + '" y="' + (panelY + 100) + '" width="132" height="44" rx="22" fill="' + strong + '"/>');
    out.push('<text x="' + (infoX + 66) + '" y="' + (panelY + 130) + '" font-size="25" font-weight="800" fill="#FFFFFF" text-anchor="middle">Lv.' + s.level + '</text>');
    out.push('<text x="' + (infoX + 152) + '" y="' + (panelY + 130) + '" font-size="23" font-weight="700" fill="' + MUTE + '">' + esc(s.species) + '</text>');
    out.push('<line x1="' + infoX + '" y1="' + (panelY + 166) + '" x2="' + (W - PAD - 36) + '" y2="' + (panelY + 166) + '" stroke="' + LINE + '" stroke-width="2"/>');

    out.push('<text x="' + infoX + '" y="' + (panelY + 204) + '" font-size="23" font-weight="700" fill="' + MUTE + '">가장 활발한 요일</text>');
    out.push('<circle cx="' + (infoX + 26) + '" cy="' + (panelY + 252) + '" r="26" fill="' + soft + '"/>');
    out.push('<text x="' + (infoX + 26) + '" y="' + (panelY + 262) + '" font-size="28" text-anchor="middle">' + (s.bestWeekday ? '📅' : '🗓️') + '</text>');
    out.push('<text x="' + (infoX + 64) + '" y="' + (panelY + 262) + '" font-size="28" font-weight="800" fill="' + (s.bestWeekday ? INK : MUTE) + '">' + esc(s.bestWeekday ? clip(s.bestWeekday.weekday + '요일 · ' + s.bestWeekday.done + '개', 11) : '활동 기록 없음') + '</text>');
    var streakText = s.bestStreak > 0 ? '최고 ' + s.bestStreak + '일 연속' : '연속 기록 없음';
    out.push('<rect x="' + (W - PAD - 36 - 236) + '" y="' + (panelY + 226) + '" width="236" height="48" rx="24" fill="' + soft + '"/>');
    out.push('<text x="' + (W - PAD - 36 - 118) + '" y="' + (panelY + 258) + '" font-size="23" font-weight="800" fill="' + ink + '" text-anchor="middle">' + esc(streakText) + '</text>');

    /* 최근 7일 막대 */
    var chartY = 660, chartH = 244;
    out.push('<rect x="' + PAD + '" y="' + chartY + '" width="' + INNER + '" height="' + chartH + '" rx="30" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + (PAD + 28) + '" y="' + (chartY + 34) + '" font-size="21" font-weight="700" fill="' + MUTE + '">최근 7일 루틴 달성률</text>');
    out.push('<text x="' + (W - PAD - 28) + '" y="' + (chartY + 34) + '" font-size="20" font-weight="700" fill="' + MUTE + '" text-anchor="end">7일 합계 ' + num(s.done) + '/' + num(s.totalAll) + ' 완료</text>');
    var areaX = PAD + 28, areaW = INNER - 56, colW = areaW / 7;
    var trackW = 52, trackTop = chartY + 82, trackH = 104, trackBot = trackTop + trackH;
    s.days.forEach(function (d, i) {
      var cx = areaX + colW * (i + 0.5);
      var tx = cx - trackW / 2;
      var isToday = i === s.days.length - 1;
      var pctt = d.total ? Math.round(d.rate * 100) : null;
      out.push('<text x="' + cx + '" y="' + (chartY + 72) + '" font-size="21" font-weight="800" fill="' + (pctt === null ? MUTE : INK) + '" text-anchor="middle">' + (pctt === null ? '–' : pctt + '%') + '</text>');
      if (d.total) {
        out.push('<rect x="' + tx + '" y="' + trackTop + '" width="' + trackW + '" height="' + trackH + '" rx="26" fill="' + (isToday ? soft : '#F4EEE9') + '"' + (isToday ? ' stroke="' + brand + '" stroke-width="3"' : '') + '/>');
        var fh = Math.max(d.done ? 8 : 0, Math.round(d.rate * trackH));
        if (fh > 0) {
          out.push('<rect x="' + tx + '" y="' + (trackBot - fh) + '" width="' + trackW + '" height="' + fh + '" rx="26" fill="' + brand + '"/>');
        }
      } else {
        out.push('<rect x="' + tx + '" y="' + trackTop + '" width="' + trackW + '" height="' + trackH + '" rx="26" fill="none" stroke="' + LINE + '" stroke-width="2" stroke-dasharray="6 6"/>');
      }
      out.push('<text x="' + cx + '" y="' + (chartY + 214) + '" font-size="22" font-weight="800" fill="' + (isToday ? strong : MUTE) + '" text-anchor="middle">' + esc(d.weekday) + '</text>');
      out.push('<text x="' + cx + '" y="' + (chartY + 236) + '" font-size="17" font-weight="600" fill="' + MUTE + '" text-anchor="middle">' + esc(d.label) + '</text>');
    });

    /* 수치 타일: 평균 달성률 · 총 완료 · 최고 연속 */
    var tileY = 920, tileH = 124, gap = 20;
    var tileW = Math.floor((INNER - gap * 2) / 3);
    var tiles = [
      { label: '평균 달성률', value: String(s.avgPct), sub: '%' },
      { label: '총 완료', value: num(s.done), sub: '개' },
      { label: '최고 연속', value: String(s.bestStreak), sub: '일' }
    ];
    tiles.forEach(function (tile, i) {
      var x = PAD + i * (tileW + gap);
      out.push('<rect x="' + x + '" y="' + (tileY + 8) + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="' + ink + '" opacity="0.05"/>');
      out.push('<rect x="' + x + '" y="' + tileY + '" width="' + tileW + '" height="' + tileH + '" rx="34" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (x + 30) + '" y="' + (tileY + 46) + '" font-size="22" font-weight="700" fill="' + MUTE + '">' + esc(tile.label) + '</text>');
      out.push('<text x="' + (x + 30) + '" y="' + (tileY + 104) + '" font-size="48" font-weight="800" fill="' + INK + '">' + esc(tile.value) +
        '<tspan font-size="24" font-weight="700" fill="' + MUTE + '">' + (tile.sub === '%' ? '' : ' ') + esc(tile.sub) + '</tspan></text>');
    });

    /* 이번 주 한 줄 총평 */
    var boxY = 1060, boxH = 150;
    out.push('<rect x="' + PAD + '" y="' + boxY + '" width="' + INNER + '" height="' + boxH + '" rx="36" fill="' + soft + '" opacity="0.72"/>');
    out.push('<text x="' + (PAD + 32) + '" y="' + (boxY + 42) + '" font-size="21" font-weight="700" fill="' + ink + '">이번 주 한 줄 총평</text>');
    out.push('<text x="' + (PAD + 34) + '" y="' + (boxY + 112) + '" font-size="40">' + esc(s.lineEmoji) + '</text>');
    var lines = balancedLines(s.lineText, 27, 2);
    lines.forEach(function (ln, i) {
      out.push('<text x="' + (PAD + 96) + '" y="' + (boxY + 100 + i * 42) + '" font-size="29" font-weight="800" fill="' + INK + '">' + esc(ln) + '</text>');
    });

    /* 지난주 비교 한 줄 */
    var cmpY = 1226, cmpH = 76;
    out.push('<rect x="' + PAD + '" y="' + cmpY + '" width="' + INNER + '" height="' + cmpH + '" rx="28" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + (PAD + 28) + '" y="' + (cmpY + 46) + '" font-size="21" font-weight="700" fill="' + MUTE + '">지난주 비교</text>');
    out.push('<text x="' + (W - PAD - 28) + '" y="' + (cmpY + 46) + '" font-size="22" font-weight="800" fill="' + INK + '" text-anchor="end">' + esc(s.compare && s.compare.short ? s.compare.short : '지난주 기록 없음') + '</text>');

    /* 푸터 */
    out.push('<line x1="' + PAD + '" y1="1342" x2="' + (W - PAD) + '" y2="1342" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + PAD + '" y="1384" font-size="25" font-weight="700" fill="' + strong + '">오늘도 한 걸음, NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="1384" font-size="20" font-weight="600" fill="' + MUTE + '" text-anchor="end">dth99280-kgh.github.io/noah-daily</text>');

    out.push('</svg>');
    return out.join('');
  }

  function weekPng(state, cb) {
    var ready = (ND.Art && ND.Art.ensureCharImages)
      ? ND.Art.ensureCharImages(state && state.inventory ? state.inventory.equipped : null,
          state && state.profile ? state.profile.characterId : null)
      : Promise.resolve(true);
    var promise = ready.then(function () {
      return new Promise(function (resolve, reject) {
        var svg;
        try { svg = buildWeek(state); } catch (e) { reject(e); return; }
        rasterize(svg, function (err, canvas) {
          if (err) { reject(err); return; }
          var info = { width: W, height: H, dataUrl: '', bytes: 0, blob: null };
          function okBlob(blob) {
            info.blob = blob;
            info.bytes = blob ? blob.size : 0;
            try { info.dataUrl = canvas.toDataURL('image/png'); } catch (e2) { info.dataUrl = ''; }
            resolve(info);
          }
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) { okBlob(blob); }, 'image/png');
          } else {
            okBlob(null);
            info.dataUrl = canvas.toDataURL('image/png');
          }
        });
      });
    });
    if (cb) {
      promise.then(function (r) { cb(null, r); }, function (e) { cb(e); });
    }
    return promise;
  }

  function weekFileName(state) {
    return 'noah-daily-weekly-' + String(ND.Logic.todayKey()).replace(/-/g, '') + '.png';
  }

  function weekSystemShare(state) {
    return weekPng(state).then(function (info) {
      var blob = info.blob;
      if (!blob && info.dataUrl) {
        var parts = info.dataUrl.split(',');
        var bin = atob(parts[1]);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        blob = new Blob([arr], { type: 'image/png' });
      }
      if (!blob) throw new Error('공유할 이미지를 만들지 못했어요.');
      var file = new File([blob], weekFileName(state), { type: 'image/png' });
      return navigator.share({ files: [file], title: 'NOAH Daily — 이번 주 리포트' });
    });
  }

  /* ── 1.21.0 습관 리포트 카드 (1080×1440) ───────────── */
  /* 습관 하나의 상세(Logic.habitDetail)를 그대로 읽어 카드 수치로 정리합니다. state를 바꾸지 않습니다. */
  function habitStats(state, habitId) {
    var L = ND.Logic;
    var h = habitId ? L.habitById(state, habitId) : null;
    if (!h) return null;
    var d = L.habitDetail(state, h, L.todayKey());
    var cat = ND.categoryById(h.category) || { icon: '🌿', label: '기타' };
    var ch = ND.characterById(state.profile.characterId);
    var lv = ND.levelInfo(state.progress.xp);
    var f = L.parseKey(d.grid.first), t = L.parseKey(d.today);
    function md(k) { var x = L.parseKey(k); return (x.getMonth() + 1) + '월 ' + x.getDate() + '일'; }
    return {
      habitId: h.id, title: h.title,
      categoryIcon: cat.icon, categoryLabel: cat.label,
      daysLabel: d.daysLabel,
      today: d.today,
      shortDate: (f.getMonth() + 1) + '.' + f.getDate() + '–' + (t.getMonth() + 1) + '.' + t.getDate(),
      rangeLabel: md(d.grid.first) + ' ~ ' + md(d.today),
      rangeTitle: f.getFullYear() + '년 ' + (f.getMonth() + 1) + '월 ' + f.getDate() + '일 ~ ' + (t.getMonth() + 1) + '월 ' + t.getDate() + '일 기록',
      hasRecord: d.hasRecord, totalDone: d.totalDone,
      streak: d.streak, bestStreak: d.bestStreak,
      last30: d.last30, month: d.month,
      scheduledToday: d.scheduledToday, doneToday: d.doneToday, restToday: d.restToday,
      todayLabel: d.doneToday ? '오늘 완료' : (d.scheduledToday ? '오늘 미완료' : '오늘은 쉬는 날'),
      todayEmoji: d.doneToday ? '✅' : (d.scheduledToday ? '🕐' : '🌙'),
      streakLabel: d.streak > 0 ? d.streak + '일 연속' : '오늘부터 시작',
      grid: d.grid, counts: d.grid.counts,
      weekday: d.weekday, bestWeekday: d.bestWeekday,
      characterId: ch.id, species: ch.species,
      characterName: state.profile.characterName || ch.defaultName,
      level: lv.level
    };
  }

  function buildHabit(state, habitId) {
    var s = habitStats(state, habitId);
    if (!s) return '';
    var pal = paletteOf(state);
    var l = pal.light;
    var brand = l.brand, strong = l.strong, soft = l.soft, tint = l.tint, ink = l.ink;
    var uid = 'h' + Math.random().toString(36).slice(2, 8);
    var GRID_LINE = 'rgba(120, 96, 82, 0.32)';
    var TRACK = '#F1E8E2';
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" font-family="' + esc(FONT) + '">');
    out.push('<defs>' +
      '<linearGradient id="' + uid + 'bg" x1="0" y1="0" x2="0.3" y2="1">' +
      '<stop offset="0%" stop-color="#FFFDFA"/>' +
      '<stop offset="52%" stop-color="#FFF9F3"/>' +
      '<stop offset="100%" stop-color="' + tint + '"/>' +
      '</linearGradient>' +
      '<linearGradient id="' + uid + 'hero" x1="0" y1="0" x2="1" y2="1">' +
      '<stop offset="0%" stop-color="#FFFFFF"/>' +
      '<stop offset="100%" stop-color="' + soft + '"/>' +
      '</linearGradient>' +
      '</defs>');

    /* 배경 */
    out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + uid + 'bg)"/>');
    out.push('<circle cx="985" cy="70" r="215" fill="' + soft + '" opacity="0.55"/>');
    out.push('<circle cx="60" cy="1345" r="180" fill="' + soft + '" opacity="0.5"/>');
    out.push('<circle cx="1010" cy="1230" r="86" fill="' + brand + '" opacity="0.10"/>');
    out.push('<rect x="26" y="26" width="' + (W - 52) + '" height="' + (H - 52) + '" rx="46" fill="none" stroke="' + brand + '" stroke-opacity="0.20" stroke-width="3"/>');

    /* 상단 브랜드 · 날짜 */
    out.push('<rect x="' + PAD + '" y="72" width="252" height="56" rx="28" fill="' + brand + '"/>');
    out.push('<text x="' + (PAD + 126) + '" y="110" font-size="27" font-weight="700" fill="' + l.onBrand + '" text-anchor="middle" letter-spacing="1.5">NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="110" font-size="26" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.shortDate) + '</text>');

    /* 습관 이름 · 카테고리 · 반복 요일 */
    out.push('<text x="' + PAD + '" y="184" font-size="25" font-weight="800" fill="' + strong + '" letter-spacing="2">습관 리포트</text>');
    out.push('<text x="' + PAD + '" y="250" font-size="58" font-weight="800" fill="' + INK + '" letter-spacing="-1">' + esc(clip(s.title, 15)) + '</text>');
    out.push('<text x="' + PAD + '" y="294" font-size="26" font-weight="600" fill="' + MUTE + '">' + esc(s.categoryIcon + ' ' + s.categoryLabel + ' · ' + s.daysLabel) + '</text>');

    /* 캐릭터 패널 */
    var panelY = 320, panelH = 278;
    out.push('<rect x="' + PAD + '" y="' + (panelY + 10) + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="' + ink + '" opacity="0.06"/>');
    out.push('<rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="url(#' + uid + 'hero)" stroke="' + brand + '" stroke-opacity="0.22" stroke-width="2"/>');
    out.push('<circle cx="' + (PAD + 140) + '" cy="' + (panelY + 140) + '" r="110" fill="#FFFFFF" opacity="0.75"/>');
    out.push('<circle cx="' + (PAD + 140) + '" cy="' + (panelY + 140) + '" r="110" fill="' + brand + '" opacity="0.07"/>');
    var portrait = ND.Art.portraitSvg(s.characterId, {
      expression: (s.doneToday || s.streak >= 7) ? 'celebrate' : 'happy',
      pose: 'idle',
      equipped: state.inventory.equipped,
      flat: true,
      reduced: true,
      embed: true
    });
    var pw = 212, ph = Math.round(pw * 210 / 200);
    var px = PAD + 140 - pw / 2;
    var py = panelY + 140 - ph / 2 + 6;
    out.push(portrait.replace('<svg ', '<svg x="' + Math.round(px) + '" y="' + Math.round(py) + '" width="' + pw + '" height="' + ph + '" '));

    var infoX = PAD + 286;
    out.push('<text x="' + infoX + '" y="' + (panelY + 68) + '" font-size="42" font-weight="800" fill="' + INK + '">' + esc(clip(s.characterName, 10)) + '</text>');
    out.push('<rect x="' + infoX + '" y="' + (panelY + 86) + '" width="128" height="42" rx="21" fill="' + strong + '"/>');
    out.push('<text x="' + (infoX + 64) + '" y="' + (panelY + 115) + '" font-size="24" font-weight="800" fill="#FFFFFF" text-anchor="middle">Lv.' + s.level + '</text>');
    out.push('<text x="' + (infoX + 146) + '" y="' + (panelY + 115) + '" font-size="22" font-weight="700" fill="' + MUTE + '">' + esc(s.species) + '</text>');
    out.push('<line x1="' + infoX + '" y1="' + (panelY + 152) + '" x2="' + (W - PAD - 36) + '" y2="' + (panelY + 152) + '" stroke="' + LINE + '" stroke-width="2"/>');

    out.push('<text x="' + infoX + '" y="' + (panelY + 188) + '" font-size="21" font-weight="700" fill="' + MUTE + '">오늘의 상태</text>');
    out.push('<circle cx="' + (infoX + 24) + '" cy="' + (panelY + 233) + '" r="24" fill="' + (s.doneToday ? soft : '#F4EEE9') + '"/>');
    out.push('<text x="' + (infoX + 24) + '" y="' + (panelY + 243) + '" font-size="26" text-anchor="middle">' + esc(s.todayEmoji) + '</text>');
    out.push('<text x="' + (infoX + 60) + '" y="' + (panelY + 243) + '" font-size="28" font-weight="800" fill="' + (s.restToday ? MUTE : INK) + '">' + esc(s.todayLabel) + '</text>');
    out.push('<rect x="' + (W - PAD - 36 - 236) + '" y="' + (panelY + 204) + '" width="236" height="48" rx="24" fill="' + soft + '"/>');
    out.push('<text x="' + (W - PAD - 36 - 118) + '" y="' + (panelY + 236) + '" font-size="23" font-weight="800" fill="' + ink + '" text-anchor="middle">' + esc(s.streakLabel) + '</text>');

    /* 수치 타일: 현재 연속 · 최고 연속 · 최근 30일 달성률 */
    var tileY = 616, tileH = 118, gap = 20;
    var tileW = Math.floor((INNER - gap * 2) / 3);
    var tiles = [
      { label: '현재 연속', value: String(s.streak), sub: '일', extra: '' },
      { label: '최고 연속', value: String(s.bestStreak), sub: '일', extra: '' },
      { label: '최근 30일 달성률', value: s.last30.pct == null ? '–' : String(s.last30.pct), sub: s.last30.pct == null ? '' : '%', extra: s.last30.scheduled ? s.last30.done + '/' + s.last30.scheduled + '회' : '예정일 없음' }
    ];
    tiles.forEach(function (tile, i) {
      var x = PAD + i * (tileW + gap);
      out.push('<rect x="' + x + '" y="' + (tileY + 8) + '" width="' + tileW + '" height="' + tileH + '" rx="32" fill="' + ink + '" opacity="0.05"/>');
      out.push('<rect x="' + x + '" y="' + tileY + '" width="' + tileW + '" height="' + tileH + '" rx="32" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
      out.push('<text x="' + (x + 28) + '" y="' + (tileY + 42) + '" font-size="21" font-weight="700" fill="' + MUTE + '">' + esc(tile.label) + '</text>');
      out.push('<text x="' + (x + 28) + '" y="' + (tileY + 96) + '" font-size="46" font-weight="800" fill="' + INK + '">' + esc(tile.value) +
        (tile.sub ? '<tspan font-size="23" font-weight="700" fill="' + MUTE + '">' + (tile.sub === '%' ? '' : ' ') + esc(tile.sub) + '</tspan>' : '') + '</text>');
      if (tile.extra) out.push('<text x="' + (x + tileW - 26) + '" y="' + (tileY + 96) + '" font-size="19" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(tile.extra) + '</text>');
    });

    /* 12주 잔디밭 (12열×7행, 열 우선) + 범례·요약 */
    var cardY = 748, cardH = 392;
    out.push('<rect x="' + PAD + '" y="' + cardY + '" width="' + INNER + '" height="' + cardH + '" rx="32" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + (PAD + 28) + '" y="' + (cardY + 42) + '" font-size="29" font-weight="800" fill="' + INK + '">12주 잔디밭</text>');
    out.push('<text x="' + (W - PAD - 28) + '" y="' + (cardY + 40) + '" font-size="20" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.rangeLabel) + '</text>');

    var cell = 38, cgap = 5, gridX = PAD + 28 + 26, gridTop = cardY + 60;
    s.grid.rowOrder.forEach(function (w, row) {
      var cy = gridTop + row * (cell + cgap) + cell / 2 + 7;
      out.push('<text x="' + (gridX - 12) + '" y="' + cy + '" font-size="18" font-weight="800" fill="' + (w === 0 ? strong : MUTE) + '" text-anchor="end">' + ND.WEEKDAYS[w] + '</text>');
    });
    s.grid.cells.forEach(function (c) {
      var x = gridX + c.col * (cell + cgap);
      var y = gridTop + c.row * (cell + cgap);
      var rx = 8;
      if (c.state === 'done') {
        out.push('<rect x="' + x + '" y="' + y + '" width="' + cell + '" height="' + cell + '" rx="' + rx + '" fill="' + brand + '"/>');
      } else if (c.state === 'miss') {
        out.push('<rect x="' + x + '" y="' + y + '" width="' + cell + '" height="' + cell + '" rx="' + rx + '" fill="' + soft + '" stroke="' + brand + '" stroke-width="2"/>');
      } else if (c.state === 'off') {
        out.push('<rect x="' + (x + 1.5) + '" y="' + (y + 1.5) + '" width="' + (cell - 3) + '" height="' + (cell - 3) + '" rx="' + (rx - 1) + '" fill="none" stroke="' + GRID_LINE + '" stroke-width="2" stroke-dasharray="4 4"/>');
      } else {
        out.push('<rect x="' + (x + 1.5) + '" y="' + (y + 1.5) + '" width="' + (cell - 3) + '" height="' + (cell - 3) + '" rx="' + (rx - 1) + '" fill="none" stroke="' + GRID_LINE + '" stroke-width="2" stroke-dasharray="2 5" opacity="0.65"/>');
      }
      if (c.today) {
        out.push('<rect x="' + (x - 2.5) + '" y="' + (y - 2.5) + '" width="' + (cell + 5) + '" height="' + (cell + 5) + '" rx="' + (rx + 2) + '" fill="none" stroke="' + ink + '" stroke-width="3"/>');
      }
    });

    var legX = gridX + 12 * cell + 11 * cgap + 40;
    var legends = ['done', 'miss', 'off', 'future', 'today'];
    var legendLabels = { done: '완료', miss: '미완료', off: '예정 없음', future: '미래', today: '오늘' };
    legends.forEach(function (kind, i) {
      var ly = gridTop + 6 + i * 36;
      if (kind === 'done') out.push('<rect x="' + legX + '" y="' + ly + '" width="20" height="20" rx="5" fill="' + brand + '"/>');
      else if (kind === 'miss') out.push('<rect x="' + legX + '" y="' + ly + '" width="20" height="20" rx="5" fill="' + soft + '" stroke="' + brand + '" stroke-width="2"/>');
      else if (kind === 'off') out.push('<rect x="' + (legX + 1) + '" y="' + (ly + 1) + '" width="18" height="18" rx="4" fill="none" stroke="' + GRID_LINE + '" stroke-width="2" stroke-dasharray="4 4"/>');
      else if (kind === 'future') out.push('<rect x="' + (legX + 1) + '" y="' + (ly + 1) + '" width="18" height="18" rx="4" fill="none" stroke="' + GRID_LINE + '" stroke-width="2" stroke-dasharray="2 5" opacity="0.65"/>');
      else out.push('<rect x="' + (legX - 2) + '" y="' + (ly - 2) + '" width="24" height="24" rx="7" fill="' + soft + '" stroke="' + ink + '" stroke-width="3"/>');
      out.push('<text x="' + (legX + 32) + '" y="' + (ly + 17) + '" font-size="21" font-weight="700" fill="' + MUTE + '">' + legendLabels[kind] + '</text>');
    });
    var sumY = gridTop + 6 + 5 * 36 + 14;
    out.push('<text x="' + legX + '" y="' + sumY + '" font-size="23" font-weight="800" fill="' + INK + '">완료 ' + s.counts.done + '일 · 미완료 ' + s.counts.miss + '일</text>');
    out.push('<text x="' + legX + '" y="' + (sumY + 30) + '" font-size="19" font-weight="600" fill="' + MUTE + '">예정 없음 ' + s.counts.off + '일 · 미래 ' + s.counts.future + '일</text>');
    if (!s.hasRecord) {
      out.push('<text x="' + legX + '" y="' + (sumY + 64) + '" font-size="18" font-weight="700" fill="' + strong + '">아직 완료 기록이 없어요</text>');
    }

    /* 요일별 달성률 (월~일 7칸 · 목표 요일만 수치) */
    var wdY = 1158, wdH = 160;
    out.push('<rect x="' + PAD + '" y="' + wdY + '" width="' + INNER + '" height="' + wdH + '" rx="32" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + (PAD + 28) + '" y="' + (wdY + 38) + '" font-size="29" font-weight="800" fill="' + INK + '">요일별 달성률</text>');
    var wdNote = s.bestWeekday
      ? '가장 잘 지킨 요일은 ' + s.bestWeekday.label + '요일 ' + s.bestWeekday.pct + '%예요.'
      : (s.hasRecord ? '최근 12주에는 완료한 목표 요일이 없어요.' : '아직 완료한 목표 요일이 없어요.');
    out.push('<text x="' + (W - PAD - 28) + '" y="' + (wdY + 38) + '" font-size="19" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(wdNote) + '</text>');
    var areaX = PAD + 28, areaW = INNER - 56, wgap = 10;
    var wcell = (areaW - wgap * 6) / 7;
    var wtop = wdY + 50, wh = 98;
    s.weekday.forEach(function (w, i) {
      var x = areaX + i * (wcell + wgap);
      var cx = x + wcell / 2;
      var on = w.has;
      var dash = (on || w.isTarget) ? '' : ' stroke-dasharray="5 5"';
      out.push('<rect x="' + x + '" y="' + wtop + '" width="' + wcell + '" height="' + wh + '" rx="18" fill="' + (on ? soft : '#F8F3EF') + '" stroke="' + (on ? brand : GRID_LINE) + '" stroke-opacity="' + (on ? '0.55' : '0.45') + '" stroke-width="2"' + dash + '/>');
      out.push('<text x="' + cx + '" y="' + (wtop + 24) + '" font-size="20" font-weight="800" fill="' + (on ? INK : MUTE) + '" text-anchor="middle">' + w.label + '</text>');
      out.push('<text x="' + cx + '" y="' + (wtop + 56) + '" font-size="27" font-weight="800" fill="' + (on ? INK : MUTE) + '" text-anchor="middle">' + (on ? w.pct + '<tspan font-size="14" font-weight="700" fill="' + MUTE + '">%</tspan>' : '–') + '</text>');
      var sub = on ? (w.done + '/' + w.scheduled) : (w.isTarget ? '아직 없음' : '쉬는 날');
      out.push('<text x="' + cx + '" y="' + (wtop + 74) + '" font-size="15" font-weight="600" fill="' + MUTE + '" text-anchor="middle">' + esc(sub) + '</text>');
      if (on) {
        var barX = x + 12, barW = wcell - 24, barY = wtop + 82, barH = 5;
        out.push('<rect x="' + barX + '" y="' + barY + '" width="' + barW + '" height="' + barH + '" rx="2.5" fill="' + TRACK + '"/>');
        var fw = Math.max(w.done ? 5 : 0, Math.round(barW * w.pct / 100));
        if (fw > 0) out.push('<rect x="' + barX + '" y="' + barY + '" width="' + fw + '" height="' + barH + '" rx="2.5" fill="' + brand + '"/>');
      }
    });

    /* 푸터 */
    out.push('<line x1="' + PAD + '" y1="1342" x2="' + (W - PAD) + '" y2="1342" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + PAD + '" y="1384" font-size="25" font-weight="700" fill="' + strong + '">오늘도 한 걸음, NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="1384" font-size="20" font-weight="600" fill="' + MUTE + '" text-anchor="end">dth99280-kgh.github.io/noah-daily</text>');

    out.push('</svg>');
    return out.join('');
  }

  function habitPng(state, habitId, cb) {
    var ready = (ND.Art && ND.Art.ensureCharImages)
      ? ND.Art.ensureCharImages(state && state.inventory ? state.inventory.equipped : null,
          state && state.profile ? state.profile.characterId : null)
      : Promise.resolve(true);
    var promise = ready.then(function () {
      return new Promise(function (resolve, reject) {
        var svg;
        try {
          if (!habitStats(state, habitId)) { reject(new Error('습관을 찾지 못했어요.')); return; }
          svg = buildHabit(state, habitId);
        } catch (e) { reject(e); return; }
        rasterize(svg, function (err, canvas) {
          if (err) { reject(err); return; }
          var info = { width: W, height: H, dataUrl: '', bytes: 0, blob: null };
          function okBlob(blob) {
            info.blob = blob;
            info.bytes = blob ? blob.size : 0;
            try { info.dataUrl = canvas.toDataURL('image/png'); } catch (e2) { info.dataUrl = ''; }
            resolve(info);
          }
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) { okBlob(blob); }, 'image/png');
          } else {
            okBlob(null);
            info.dataUrl = canvas.toDataURL('image/png');
          }
        });
      });
    });
    if (cb) {
      promise.then(function (r) { cb(null, r); }, function (e) { cb(e); });
    }
    return promise;
  }

  function habitFileName(state) {
    return 'noah-daily-habit-' + String(ND.Logic.todayKey()).replace(/-/g, '') + '.png';
  }

  function habitSystemShare(state, habitId) {
    return habitPng(state, habitId).then(function (info) {
      var blob = info.blob;
      if (!blob && info.dataUrl) {
        var parts = info.dataUrl.split(',');
        var bin = atob(parts[1]);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        blob = new Blob([arr], { type: 'image/png' });
      }
      if (!blob) throw new Error('공유할 이미지를 만들지 못했어요.');
      var file = new File([blob], habitFileName(state), { type: 'image/png' });
      var h = ND.Logic.habitById(state, habitId);
      return navigator.share({ files: [file], title: 'NOAH Daily — 습관 리포트' + (h ? ' · ' + h.title : '') });
    });
  }

  /* 1.13.0: 내 방 자랑 카드 PNG (오늘의 달성·이번 달 카드와 같은 SVG→캔버스 흐름) */
  function roomPng(state, cb) {
    var ready = (ND.Art && ND.Art.ensureRoomImages)
      ? ND.Art.ensureRoomImages(state)
      : (ND.Art && ND.Art.ensureCharImages
          ? ND.Art.ensureCharImages(state && state.inventory ? state.inventory.equipped : null,
              state && state.profile ? state.profile.characterId : null)
          : Promise.resolve(true));
    var promise = ready.then(function () {
      return new Promise(function (resolve, reject) {
        var svg;
        try { svg = buildRoom(state); } catch (e) { reject(e); return; }
        rasterize(svg, function (err, canvas) {
          if (err) { reject(err); return; }
          var info = { width: W, height: H, dataUrl: '', bytes: 0, blob: null };
          function okBlob(blob) {
            info.blob = blob;
            info.bytes = blob ? blob.size : 0;
            try { info.dataUrl = canvas.toDataURL('image/png'); } catch (e2) { info.dataUrl = ''; }
            resolve(info);
          }
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) { okBlob(blob); }, 'image/png');
          } else {
            okBlob(null);
            info.dataUrl = canvas.toDataURL('image/png');
          }
        });
      });
    });
    if (cb) {
      promise.then(function (r) { cb(null, r); }, function (e) { cb(e); });
    }
    return promise;
  }

  function roomFileName(state) {
    return 'noah-daily-room-' + String(ND.Logic.todayKey()).replace(/-/g, '') + '.png';
  }

  /* ── 1.13.0 내 방 자랑 카드 (1080×1440) ────────────────── */
  var ROOM_FURN_SLOTS = ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB'];

  /* 방 테마 세트가 지금 방에 그대로 적용돼 있으면 그 세트(없으면 null) */
  function activeRoomSet(state) {
    var sets = ND.ROOM_SETS || [];
    for (var i = 0; i < sets.length; i++) {
      var st = ND.Logic.roomSetStatus(state, sets[i].id);
      if (st && st.active) return sets[i];
    }
    return null;
  }

  function roomStats(state) {
    var L = ND.Logic;
    var t = L.todayKey();
    var d = L.parseKey(t);
    var lv = ND.levelInfo(state.progress.xp);
    var ch = ND.characterById(state.profile.characterId);
    var room = (state.inventory && state.inventory.room) || {};
    var furnCount = 0, furnNames = [];
    ROOM_FURN_SLOTS.forEach(function (slot) {
      var iid = room[slot];
      if (!iid) return;
      var it = ND.itemById(iid);
      if (!it) return;
      furnCount++;
      furnNames.push(it.name);
    });
    var theme = activeRoomSet(state);
    var bgItem = ND.itemById(room.background || 'bg_room');
    var wpItem = ND.itemById(room.wallpaper || 'wp_cream');
    var flItem = ND.itemById(room.floor || 'fl_wood');
    var eq = (state.inventory && state.inventory.equipped) || {};
    var wearCount = 0;
    ['hat', 'glasses', 'top', 'accessory'].forEach(function (k) { if (eq[k]) wearCount++; });
    return {
      key: t,
      shortDate: d.getFullYear() + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + ('0' + d.getDate()).slice(-2),
      dateLabel: d.getFullYear() + '년 ' + (d.getMonth() + 1) + '월 ' + d.getDate() + '일 ' + ND.WEEKDAYS_FULL[L.weekdayOf(t)],
      characterId: ch.id,
      species: ch.species,
      characterName: state.profile.characterName || ch.defaultName,
      level: lv.level,
      themeId: theme ? theme.id : '',
      themeName: theme ? theme.name : '',
      hasTheme: !!theme,
      bgName: bgItem ? bgItem.name : '아늑한 방',
      wallpaperName: wpItem ? wpItem.name : '',
      floorName: flItem ? flItem.name : '',
      roomLabel: theme ? theme.name : (bgItem ? bgItem.name : '아늑한 방'),
      furnCount: furnCount,
      furnNames: furnNames,
      wearCount: wearCount
    };
  }

  /* 방 무대(ND.Art.roomSvg)를 카드 안에 그대로 옮겨 담습니다.
   * 카드 SVG는 이미지로 구워 캔버스에 그리므로 embed:true 로 배경·가구·캐릭터를 data URI로 넣습니다. */
  function buildRoom(state) {
    var s = roomStats(state);
    var pal = paletteOf(state);
    var l = pal.light;
    var brand = l.brand, strong = l.strong, soft = l.soft, tint = l.tint, ink = l.ink;
    var uid = 'rm' + Math.random().toString(36).slice(2, 8);
    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" font-family="' + esc(FONT) + '">');
    out.push('<defs>' +
      '<linearGradient id="' + uid + 'bg" x1="0" y1="0" x2="0.3" y2="1">' +
      '<stop offset="0%" stop-color="#FFFDFA"/>' +
      '<stop offset="52%" stop-color="#FFF9F3"/>' +
      '<stop offset="100%" stop-color="' + tint + '"/>' +
      '</linearGradient>' +
      '</defs>');

    /* 배경 */
    out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + uid + 'bg)"/>');
    out.push('<circle cx="985" cy="70" r="215" fill="' + soft + '" opacity="0.55"/>');
    out.push('<circle cx="60" cy="1345" r="180" fill="' + soft + '" opacity="0.5"/>');
    out.push('<circle cx="1010" cy="1230" r="86" fill="' + brand + '" opacity="0.10"/>');
    out.push('<rect x="26" y="26" width="' + (W - 52) + '" height="' + (H - 52) + '" rx="46" fill="none" stroke="' + brand + '" stroke-opacity="0.20" stroke-width="3"/>');

    /* 상단 브랜드 · 날짜 */
    out.push('<rect x="' + PAD + '" y="72" width="252" height="56" rx="28" fill="' + brand + '"/>');
    out.push('<text x="' + (PAD + 126) + '" y="110" font-size="27" font-weight="700" fill="' + l.onBrand + '" text-anchor="middle" letter-spacing="1.5">NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="110" font-size="26" font-weight="700" fill="' + MUTE + '" text-anchor="end">' + esc(s.shortDate) + '</text>');

    out.push('<text x="' + PAD + '" y="228" font-size="66" font-weight="800" fill="' + INK + '" letter-spacing="-1">내 방</text>');
    out.push('<text x="' + PAD + '" y="274" font-size="27" font-weight="600" fill="' + MUTE + '">' + esc(s.dateLabel) + '</text>');

    /* 방 무대 (320×300 비율 유지 — 936×877.5) */
    var panelY = 308;
    var panelH = Math.round(INNER * 300 / 320 * 10) / 10;
    out.push('<rect x="' + PAD + '" y="' + (panelY + 10) + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="' + ink + '" opacity="0.06"/>');
    out.push('<clipPath id="' + uid + 'roomclip"><rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44"/></clipPath>');
    var room = ND.Art.roomSvg(state, { expression: 'happy', pose: 'idle', reduced: true, embed: true });
    room = room.replace('<svg ', '<svg x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" ');
    out.push('<g clip-path="url(#' + uid + 'roomclip)">' + room + '</g>');
    out.push('<rect x="' + PAD + '" y="' + panelY + '" width="' + INNER + '" height="' + panelH + '" rx="44" fill="none" stroke="' + brand + '" stroke-opacity="0.22" stroke-width="2.5"/>');

    /* 정보 패널: 노아 이름·Lv·캐릭터 종 + 방 테마(배경) 이름 */
    var infoY = panelY + panelH + 18;     /* 1203.5 */
    var infoH = 116;
    out.push('<rect x="' + PAD + '" y="' + (infoY + 8) + '" width="' + INNER + '" height="' + infoH + '" rx="32" fill="' + ink + '" opacity="0.05"/>');
    out.push('<rect x="' + PAD + '" y="' + infoY + '" width="' + INNER + '" height="' + infoH + '" rx="32" fill="#FFFFFF" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + (PAD + 32) + '" y="' + (infoY + 52) + '" font-size="42" font-weight="800" fill="' + INK + '">' + esc(clip(s.characterName, 10)) + '</text>');
    out.push('<text x="' + (PAD + 32) + '" y="' + (infoY + 94) + '" font-size="26" font-weight="600" fill="' + MUTE + '">' +
      '<tspan font-weight="800" fill="' + strong + '">Lv.' + s.level + '</tspan> · ' + esc(s.species) + '</text>');
    var pillW = 280, pillH = 48;
    var pillX = W - PAD - 28 - pillW, pillY = infoY + Math.round((infoH - pillH) / 2);
    out.push('<rect x="' + pillX + '" y="' + pillY + '" width="' + pillW + '" height="' + pillH + '" rx="24" fill="' + soft + '"/>');
    out.push('<text x="' + (pillX + pillW / 2) + '" y="' + (pillY + 33) + '" font-size="24" font-weight="800" fill="' + ink + '" text-anchor="middle">' + esc(clip(s.roomLabel, 10)) + '</text>');

    /* 푸터 */
    out.push('<line x1="' + PAD + '" y1="1342" x2="' + (W - PAD) + '" y2="1342" stroke="' + LINE + '" stroke-width="2"/>');
    out.push('<text x="' + PAD + '" y="1384" font-size="25" font-weight="700" fill="' + strong + '">오늘도 한 걸음, NOAH Daily</text>');
    out.push('<text x="' + (W - PAD) + '" y="1384" font-size="20" font-weight="600" fill="' + MUTE + '" text-anchor="end">dth99280-kgh.github.io/noah-daily</text>');

    out.push('</svg>');
    return out.join('');
  }

  /* 기기 공유 시트가 파일 공유를 지원하는지 */
  function canSystemShare() {
    try {
      if (!navigator.share || !navigator.canShare || !window.File) return false;
      var f = new File([new Blob(['1'], { type: 'image/png' })], 'a.png', { type: 'image/png' });
      return navigator.canShare({ files: [f] });
    } catch (e) { return false; }
  }

  function systemShare(state) {
    return png(state).then(function (info) {
      var blob = info.blob;
      if (!blob && info.dataUrl) {
        var parts = info.dataUrl.split(',');
        var bin = atob(parts[1]);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        blob = new Blob([arr], { type: 'image/png' });
      }
      if (!blob) throw new Error('공유할 이미지를 만들지 못했어요.');
      var file = new File([blob], fileName(state), { type: 'image/png' });
      return navigator.share({ files: [file], title: 'NOAH Daily — 오늘의 달성' });
    });
  }

  /* 1.13.0: 내 방 자랑 카드 기기 공유 시트 */
  function roomSystemShare(state) {
    return roomPng(state).then(function (info) {
      var blob = info.blob;
      if (!blob && info.dataUrl) {
        var parts = info.dataUrl.split(',');
        var bin = atob(parts[1]);
        var arr = new Uint8Array(bin.length);
        for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
        blob = new Blob([arr], { type: 'image/png' });
      }
      if (!blob) throw new Error('공유할 이미지를 만들지 못했어요.');
      var file = new File([blob], roomFileName(state), { type: 'image/png' });
      return navigator.share({ files: [file], title: 'NOAH Daily — 내 방' });
    });
  }

  ND.ShareCard = {
    WIDTH: W,
    HEIGHT: H,
    stats: stats,
    build: build,
    png: png,
    download: download,
    fileName: fileName,
    canSystemShare: canSystemShare,
    systemShare: systemShare,
    monthStats: monthStats,
    buildMonth: buildMonth,
    monthPng: monthPng,
    monthFileName: monthFileName,
    weekStats: weekStats,
    buildWeek: buildWeek,
    weekPng: weekPng,
    weekFileName: weekFileName,
    weekSystemShare: weekSystemShare,
    habitStats: habitStats,
    buildHabit: buildHabit,
    habitPng: habitPng,
    habitFileName: habitFileName,
    habitSystemShare: habitSystemShare,
    roomStats: roomStats,
    activeRoomSet: activeRoomSet,
    buildRoom: buildRoom,
    roomPng: roomPng,
    roomFileName: roomFileName,
    roomSystemShare: roomSystemShare
  };
})();
