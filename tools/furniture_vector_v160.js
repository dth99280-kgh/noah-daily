/* NOAH Daily — v1.6.0 가구 벡터 원본 스냅샷 (v1.7.0 픽셀 스프라이트 굽기용)
 * js/characters.js(v1.6.0, 커밋 55ce01e)에서 가구 드로잉 함수만 그대로 추출했습니다.
 * tools/make_furniture_art_pixel.py 가 이 파일을 브라우저에 띄워 스프라이트를 굽습니다.
 */
(function () {
  'use strict';
  var ND = window.ND = window.ND || {};
  var INK = '#7A5540';
  function starPath(cx, cy, outer, inner, points) {
    points = points || 5;
    var d = '';
    for (var i = 0; i < points * 2; i++) {
      var r = i % 2 === 0 ? outer : inner;
      var a = -Math.PI / 2 + i * Math.PI / points;
      var x = cx + Math.cos(a) * r;
      var y = cy + Math.sin(a) * r;
      d += (i === 0 ? 'M' : 'L') + x.toFixed(2) + ' ' + y.toFixed(2);
    }
    return d + 'Z';
  }

  function shade(hex, amt) {
    if (!hex || hex[0] !== '#') return hex;
    var h = hex.slice(1);
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    var r = Math.min(255, Math.max(0, (n >> 16) + amt));
    var g = Math.min(255, Math.max(0, ((n >> 8) & 255) + amt));
    var b = Math.min(255, Math.max(0, (n & 255) + amt));
    return '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1);
  }

  /* 파스텔 그라데이션 팔레트 [위, 아래] — v1.5.0 캐릭터 일러스트와 같은 계열 */
  var PGRAD = {
    wood: ['#F1DABC', '#D3AB82'],
    woodDeep: ['#DCB890', '#B98D64'],
    woodDark: ['#BF9770', '#9A734F'],
    woodPale: ['#FBF0DE', '#EAD1B0'],
    cream: ['#FFFDF8', '#F4E6D4'],
    snow: ['#FFFFFF', '#E2EEF8'],
    blush: ['#FFECEE', '#F6C6CA'],
    rose: ['#F9CDD4', '#E99BA8'],
    red: ['#E88592', '#C8485C'],
    pink: ['#FDDEE5', '#EFA9BB'],
    mint: ['#E6F4E8', '#BBDBBF'],
    leaf: ['#C4DFB4', '#8DBA8A'],
    pine: ['#8FBB90', '#5B8864'],
    sky: ['#EAF4FD', '#BAD5EE'],
    blue: ['#B0D1EC', '#7FAED6'],
    blueDeep: ['#7FA9CC', '#5987AF'],
    sea: ['#9FD6E1', '#5FAFC2'],
    lav: ['#F1EDFC', '#CEC5EC'],
    purple: ['#8A84B9', '#5C5786'],
    gold: ['#FFF1B4', '#F4C65C'],
    goldLight: ['#FFFBE6', '#FBE6AA'],
    amber: ['#F9DC98', '#E0A445'],
    clay: ['#EDBCA4', '#D08A6E'],
    brown: ['#D0AA84', '#A67D56'],
    gray: ['#E8E2DB', '#C4B9AE'],
    charcoal: ['#6F655C', '#4F4A45'],
    dusk: ['#5D5982', '#3D3A5F']
  };

  function pgrads(u) {
    var s = '';
    var keys = Object.keys(PGRAD);
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i], pair = PGRAD[k];
      s += '<linearGradient id="' + u + k + '" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + pair[0] + '"/>' +
        '<stop offset="100%" stop-color="' + pair[1] + '"/></linearGradient>';
    }
    return s;
  }

  /* 방·미리보기 공통 defs: 파스텔 그라데이션 + 빛 번짐 + 접촉 그림자 + 종이 질감 */
  function pastelDefs(u) {
    return '<defs>' + pgrads(u) +
      '<radialGradient id="' + u + 'glow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#FFF3D0" stop-opacity="0.55"/>' +
      '<stop offset="100%" stop-color="#FFF3D0" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'shadow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#6B4B38" stop-opacity="0.22"/>' +
      '<stop offset="62%" stop-color="#6B4B38" stop-opacity="0.10"/>' +
      '<stop offset="100%" stop-color="#6B4B38" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'fshadow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#7A5640" stop-opacity="0.30"/>' +
      '<stop offset="55%" stop-color="#7A5640" stop-opacity="0.14"/>' +
      '<stop offset="100%" stop-color="#7A5640" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'sheen" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.62"/>' +
      '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>' +
      /* 1.6.0: 수채화 종이 알갱이 → 2단위 사각 도트 디더 (16비트 질감) */
      '<pattern id="' + u + 'paper" width="14" height="14" patternUnits="userSpaceOnUse">' +
      '<rect x="2" y="2" width="2" height="2" fill="#7A5540" opacity="0.055"/>' +
      '<rect x="10" y="6" width="2" height="2" fill="#7A5540" opacity="0.045"/>' +
      '<rect x="6" y="10" width="2" height="2" fill="#FFFFFF" opacity="0.35"/>' +
      '<rect x="12" y="12" width="2" height="2" fill="#7A5540" opacity="0.035"/>' +
      '</pattern>' +
      '</defs>';
  }

  function gurl(u, k) { return u ? 'url(#' + u + k + ')' : PGRAD[k][0]; }

  /* ── 가구 (1.5.1 파스텔 그라데이션 + 따뜻한 외곽선 + 접촉 그림자) ── */
  function furnitureMarkup(slot, itemId, uids) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var u = uids || '';
    var g = function (k) { return gurl(u, k); };
    var glow = u ? 'fill="url(#' + u + 'glow)"' : 'fill="#FFF3D0" opacity="0.35"';
    var s = '<g class="furn fd-' + slot + '" stroke="' + INK + '" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round">';
    switch (it.art) {
      /* 침대 (좌측 하단) */
      case 'bedBasic':
        s += '<ellipse cx="60" cy="259" rx="55" ry="8" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="8" y="198" width="13" height="46" rx="6" fill="' + g('wood') + '"/>' +
          '<rect x="15" y="236" width="92" height="23" rx="8" fill="' + g('woodDeep') + '"/>' +
          '<rect x="20" y="214" width="86" height="26" rx="9" fill="' + g('cream') + '"/>' +
          '<rect x="23" y="206" width="29" height="16" rx="7" fill="' + g('blush') + '"/>' +
          '<path d="M56 210 H100 Q104 210 104 218 V240 H56 Z" fill="' + g('rose') + '"/>' +
          '<path d="M56 210 H100 Q104 210 104 216 H56 Z" fill="' + g('blush') + '"/>' +
          '<path d="M56 233 Q80 236 104 231" fill="none" stroke="#C97F86" stroke-width="1.8" opacity="0.6"/>' +
          '<ellipse cx="36" cy="211" rx="9" ry="3" fill="#FFFFFF" opacity="0.55" stroke="none"/>' +
          '<path d="M64 220 q9 -6 18 0" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.55"/>';
        break;
      case 'bedCloud':
        s += '<ellipse cx="60" cy="260" rx="55" ry="8" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="10" y="236" width="98" height="24" rx="10" fill="' + g('lav') + '"/>' +
          '<path d="M14 226 Q14 204 42 206 Q56 190 78 202 Q104 198 104 222 L104 232 H14 Z" fill="' + g('snow') + '"/>' +
          '<path d="M22 232 Q22 214 44 216 Q58 200 78 212 Q100 208 100 230 Z" fill="' + g('lav') + '"/>' +
          '<circle cx="30" cy="212" r="5" fill="#F8F5FF" stroke="none"/>' +
          '<circle cx="88" cy="210" r="4" fill="#F8F5FF" stroke="none"/>' +
          '<ellipse cx="58" cy="198" rx="12" ry="3.4" fill="#FFFFFF" opacity="0.65" stroke="none"/>';
        break;
      case 'bedStar':
        s += '<ellipse cx="60" cy="260" rx="55" ry="8" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="10" y="234" width="98" height="26" rx="9" fill="' + g('dusk') + '"/>' +
          '<rect x="10" y="212" width="96" height="26" rx="10" fill="' + g('purple') + '"/>' +
          '<rect x="16" y="204" width="28" height="18" rx="8" fill="' + g('lav') + '"/>' +
          '<g fill="' + g('gold') + '" stroke="#B08E4E" stroke-width="0.9">' +
          '<path d="' + starPath(66, 220, 5, 2) + '"/><path d="' + starPath(88, 214, 4, 1.6) + '"/>' +
          '<path d="' + starPath(76, 230, 3.4, 1.4) + '"/><path d="' + starPath(98, 226, 3.4, 1.4) + '"/></g>';
        break;
      /* 책상 (우측) */
      case 'deskBasic':
        s += '<ellipse cx="274" cy="255" rx="44" ry="7" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="238" y="216" width="72" height="10" rx="5" fill="' + g('woodDeep') + '"/>' +
          '<path d="M244 220 H304" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.5"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="' + g('wood') + '"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="' + g('wood') + '"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="' + g('woodDark') + '"/>' +
          '<rect x="256" y="238" width="18" height="3" rx="1.5" fill="' + g('woodPale') + '" stroke="none"/>' +
          '<rect x="256" y="244" width="18" height="3" rx="1.5" fill="' + g('woodPale') + '" stroke="none"/>' +
          '<rect x="284" y="204" width="9" height="12" rx="2" fill="' + g('blue') + '"/>' +
          '<rect x="283" y="200" width="11" height="5" rx="2" fill="' + g('rose') + '"/>';
        break;
      case 'deskSky':
        s += '<ellipse cx="274" cy="255" rx="44" ry="7" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="238" y="216" width="72" height="10" rx="5" fill="' + g('blue') + '"/>' +
          '<path d="M244 220 H304" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.5"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="' + g('blueDeep') + '"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="' + g('blueDeep') + '"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="' + g('sky') + '"/>' +
          '<rect x="256" y="238" width="18" height="15" rx="2" fill="' + g('snow') + '"/>' +
          '<circle cx="286" cy="207" r="7.5" fill="' + g('gold') + '" stroke="#E3B05C" stroke-width="1.1"/>';
        break;
      case 'deskBlossom':
        s += '<ellipse cx="274" cy="255" rx="44" ry="7" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="238" y="216" width="72" height="10" rx="5" fill="' + g('rose') + '"/>' +
          '<path d="M244 220 H304" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.5"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="' + g('clay') + '"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="' + g('clay') + '"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="' + g('pink') + '"/>' +
          '<path d="M284 212 V219" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
          '<circle cx="284" cy="205" r="6.5" fill="' + g('pink') + '" stroke="#C97F90" stroke-width="1"/>' +
          '<circle cx="293" cy="199" r="4.4" fill="' + g('blush') + '" stroke="#C97F90" stroke-width="1"/>' +
          '<circle cx="277" cy="198" r="4" fill="' + g('rose') + '" stroke="#C97F90" stroke-width="1"/>';
        break;
      /* 의자 */
      case 'chairBasic':
        s += '<ellipse cx="264" cy="262" rx="27" ry="6" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="246" y="240" width="36" height="9" rx="4" fill="' + g('woodPale') + '"/>' +
          '<rect x="246" y="216" width="7" height="26" rx="3" fill="' + g('woodDeep') + '"/>' +
          '<rect x="250" y="249" width="5" height="10" rx="2" fill="' + g('woodDeep') + '"/>' +
          '<rect x="272" y="249" width="5" height="10" rx="2" fill="' + g('woodDeep') + '"/>' +
          '<rect x="248" y="214" width="32" height="6" rx="3" fill="' + g('cream') + '"/>';
        break;
      case 'chairRibbon':
        s += '<ellipse cx="264" cy="262" rx="27" ry="6" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="246" y="240" width="36" height="10" rx="4" fill="' + g('rose') + '"/>' +
          '<rect x="246" y="214" width="7" height="28" rx="3" fill="' + g('clay') + '"/>' +
          '<rect x="250" y="249" width="5" height="10" rx="2" fill="' + g('clay') + '"/>' +
          '<rect x="272" y="249" width="5" height="10" rx="2" fill="' + g('clay') + '"/>' +
          '<path d="M253 214 q-8 -8 -2 -12 q8 4 2 12 Z" fill="' + g('red') + '"/>' +
          '<path d="M253 214 q8 -8 2 -12 q-8 4 -2 12 Z" fill="' + g('red') + '"/>';
        break;
      case 'chairMoon':
        s += '<ellipse cx="264" cy="261" rx="27" ry="6" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<path d="M242 248 Q242 210 274 210 Q288 210 292 222 Q278 216 268 226 Q256 240 260 254 Q248 256 242 248 Z" fill="' + g('gold') + '"/>' +
          '<path d="M246 252 L246 264" fill="none" stroke="#C9AE55" stroke-width="3.2"/>' +
          '<path d="M288 234 L294 264" fill="none" stroke="#C9AE55" stroke-width="3.2"/>';
        break;
      /* 조명 */
      case 'lightBasic':
        s += '<path d="M160 0 V24" fill="none" stroke="' + INK + '" stroke-width="2.4"/>' +
          '<path d="M147 24 H173 L179 42 H141 Z" fill="' + g('goldLight') + '"/>' +
          '<path d="M141 42 H179" fill="none" stroke="#D5AE74" stroke-width="2"/>' +
          '<ellipse cx="160" cy="43" rx="19" ry="4" fill="#FFF6DC" stroke="none"/>' +
          '<path d="M151 28 q4 -3 8 -2" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.7"/>' +
          '<circle class="lamp-bulb" cx="160" cy="50" r="6.5" fill="#FFF3C9" stroke="#E8C57A" stroke-width="1.2"/>' +
          '<circle class="lamp-glow" cx="160" cy="54" r="34" ' + glow + ' stroke="none"/>';
        break;
      case 'lightStar':
        s += '<path d="M160 0 V18" fill="none" stroke="' + INK + '" stroke-width="2.4"/>' +
          '<path d="' + starPath(160, 34, 18, 8) + '" fill="' + g('gold') + '" stroke="#C99D4A" stroke-width="1.4"/>' +
          '<circle class="lamp-bulb" cx="160" cy="34" r="5" fill="#FFF6DC" stroke="#E3B25C" stroke-width="1"/>' +
          '<circle class="lamp-glow" cx="160" cy="36" r="36" ' + glow + ' stroke="none"/>';
        break;
      case 'lightMoon':
        s += '<path d="M160 0 V18" fill="none" stroke="' + INK + '" stroke-width="2.4"/>' +
          '<path d="M172 24 Q156 20 154 34 Q152 48 168 50 Q158 42 160 32 Q162 24 172 24 Z" fill="' + g('goldLight') + '" stroke="#D8BC6A" stroke-width="1.3"/>' +
          '<circle class="lamp-glow" cx="164" cy="38" r="34" ' + glow + ' stroke="none"/>';
        break;
      /* 벽 장식 */
      case 'decorPlant':
        s += '<ellipse cx="56" cy="96" rx="20" ry="5" fill="' + g('fshadow') + '" opacity="0.5" stroke="none"/>' +
          '<path d="M40 84 H72" fill="none" stroke="#9A734F" stroke-width="3.2"/>' +
          '<path d="M48 84 q-3 -12 8 -16 q8 8 2 16 Z" fill="' + g('leaf') + '"/>' +
          '<path d="M52 84 q10 -10 16 -2" fill="none" stroke="#6E9E6B" stroke-width="3"/>' +
          '<path d="M44 84 h22 l-3 10 h-16 Z" fill="' + g('clay') + '"/>' +
          '<path d="M50 90 h10" fill="none" stroke="#FFFFFF" stroke-width="1.2" opacity="0.5"/>';
        break;
      case 'decorFrame':
        s += '<rect x="34" y="56" width="44" height="36" rx="6" fill="' + g('cream') + '" stroke="' + INK + '" stroke-width="3"/>' +
          '<rect x="39" y="61" width="34" height="26" rx="3" fill="' + g('sky') + '" stroke="none"/>' +
          '<path d="M42 84 Q52 66 62 84" fill="none" stroke="#E8927C" stroke-width="3"/>' +
          '<path d="M50 84 Q58 70 70 84" fill="none" stroke="#8FC7A4" stroke-width="3"/>' +
          '<circle cx="68" cy="66" r="4" fill="' + g('gold') + '" stroke="#D5A64C" stroke-width="0.9"/>';
        break;
      case 'decorClock':
        s += '<circle cx="56" cy="74" r="19" fill="' + g('woodDeep') + '"/>' +
          '<circle cx="56" cy="74" r="15.5" fill="' + g('cream') + '"/>' +
          '<path d="M56 74 V64" fill="none" stroke="' + INK + '" stroke-width="2.2"/>' +
          '<path d="M56 74 L64 78" fill="none" stroke="' + INK + '" stroke-width="2.2"/>' +
          '<circle cx="56" cy="74" r="2" fill="' + INK + '" stroke="none"/>';
        break;
      /* 바닥 소품 */
      case 'decorBear':
        s += '<ellipse cx="45" cy="267" rx="21" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<g transform="translate(34 252) scale(0.92)" stroke="' + INK + '" stroke-width="1.5">' +
          '<circle cx="0" cy="-30" r="7" fill="' + g('brown') + '"/><circle cx="20" cy="-30" r="7" fill="' + g('brown') + '"/>' +
          '<circle cx="10" cy="-18" r="14" fill="' + g('wood') + '"/>' +
          '<ellipse cx="10" cy="2" rx="12" ry="12" fill="' + g('wood') + '"/>' +
          '<ellipse cx="10" cy="-13" rx="6" ry="5" fill="' + g('woodPale') + '" stroke="none"/>' +
          '<circle cx="5" cy="-20" r="1.8" fill="#5E4230" stroke="none"/><circle cx="15" cy="-20" r="1.8" fill="#5E4230" stroke="none"/>' +
          '<ellipse cx="10" cy="-15" rx="3" ry="2.4" fill="#6B4B38" stroke="none"/>' +
          '</g>';
        break;
      case 'decorRainbow':
        s += '<ellipse cx="34" cy="259" rx="27" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<g transform="translate(34 256) scale(0.95)">' +
          '<g fill="none" stroke-width="5" stroke-linecap="round">' +
          '<path d="M-22 0 A22 22 0 0 1 22 0" stroke="#E89297"/>' +
          '<path d="M-15 -1 A15 15 0 0 1 15 -1" stroke="#F2C75C"/>' +
          '<path d="M-8 -2 A8 8 0 0 1 8 -2" stroke="#8FC7A4"/></g>' +
          '<ellipse cx="-24" cy="2" rx="6" ry="4.4" fill="' + g('snow') + '" stroke="' + INK + '" stroke-width="1.2"/>' +
          '<ellipse cx="24" cy="2" rx="6" ry="4.4" fill="' + g('snow') + '" stroke="' + INK + '" stroke-width="1.2"/>' +
          '</g>';
        break;
      case 'decorCactus':
        s += '<ellipse cx="38" cy="265" rx="18" ry="4.4" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<g transform="translate(38 256) scale(0.95)">' +
          '<path d="M-9 0 h18 l-3 -26 q-6 -4 -12 0 Z" fill="' + g('leaf') + '"/>' +
          '<path d="M-9 -12 q-8 0 -8 -8" fill="none" stroke="#7BAF77" stroke-width="5" stroke-linecap="round"/>' +
          '<path d="M9 -16 q8 0 8 -8" fill="none" stroke="#7BAF77" stroke-width="5" stroke-linecap="round"/>' +
          '<path d="M-11 0 h22 l-4 8 h-14 Z" fill="' + g('clay') + '"/>' +
          '<circle cx="-3" cy="-16" r="1.5" fill="#4F6B4F" stroke="none"/><circle cx="4" cy="-16" r="1.5" fill="#4F6B4F" stroke="none"/>' +
          '<path d="M-1 -19 q1 2 0 4 M3 -19 q1 2 0 4" fill="none" stroke="#4F6B4F" stroke-width="1"/>' +
          '</g>';
        break;
      /* ── 1.1.0 새 가구 ───────────────────────────── */
      case 'bedXmas':
        s += '<ellipse cx="60" cy="260" rx="55" ry="8" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="8" y="196" width="10" height="14" rx="4" fill="' + g('woodDeep') + '"/>' +
          '<rect x="6" y="204" width="14" height="44" rx="6" fill="' + g('woodDark') + '"/>' +
          '<rect x="16" y="236" width="92" height="22" rx="7" fill="' + g('woodDark') + '"/>' +
          '<rect x="20" y="216" width="84" height="24" rx="8" fill="' + g('cream') + '"/>' +
          '<rect x="24" y="208" width="28" height="15" rx="7" fill="' + g('snow') + '"/>' +
          '<path d="M54 219 Q58 214 64 216 H100 Q104 216 104 221 V238 H54 Z" fill="' + g('red') + '"/>' +
          '<path d="M54 219 Q58 214 64 216 H100 Q104 216 104 221 H54 Z" fill="' + g('snow') + '"/>' +
          '<g fill="#FFFFFF" opacity="0.85" stroke="none">' +
          '<path d="M72 226 v6M69 228 l6 4M75 228 l-6 4"/>' +
          '<path d="M92 226 v6M89 228 l6 4M95 228 l-6 4"/></g>' +
          '<circle cx="98" cy="214" r="3.4" fill="#7BA07E" stroke="#4F7A59" stroke-width="0.9"/>' +
          '<circle cx="94" cy="217" r="2.6" fill="#5E8A62" stroke="#4F7A59" stroke-width="0.9"/>';
        break;
      case 'bedOcean':
        s += '<ellipse cx="60" cy="260" rx="55" ry="8" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="8" y="204" width="11" height="44" rx="5" fill="' + g('blueDeep') + '"/>' +
          '<rect x="16" y="236" width="92" height="22" rx="7" fill="' + g('blueDeep') + '"/>' +
          '<rect x="20" y="216" width="84" height="24" rx="8" fill="' + g('snow') + '"/>' +
          '<rect x="24" y="206" width="28" height="16" rx="7" fill="' + g('snow') + '"/>' +
          '<path d="M56 210 H100 Q104 210 104 216 V240 H56 Z" fill="' + g('sea') + '"/>' +
          '<path d="M56 216 q12 -5 24 0 t24 0 V240 H56 Z" fill="#8FD0DE" opacity="0.85"/>' +
          '<path d="M60 230 q10 -4 20 0 t20 0" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.75"/>' +
          '<path d="M96 214 q4 -6 8 0 q-4 3 -8 0 Z" fill="#FFF1E4" stroke="none"/>';
        break;
      case 'deskCafe':
        s += '<ellipse cx="274" cy="255" rx="44" ry="7" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="238" y="216" width="72" height="10" rx="5" fill="' + g('woodDeep') + '"/>' +
          '<path d="M244 220 H304" fill="none" stroke="#FFFFFF" stroke-width="1.6" opacity="0.45"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="' + g('woodDark') + '"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="' + g('woodDark') + '"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="' + g('brown') + '"/>' +
          '<rect x="256" y="238" width="18" height="3" rx="1.5" fill="' + g('woodPale') + '" stroke="none"/>' +
          '<rect x="256" y="244" width="18" height="3" rx="1.5" fill="' + g('woodPale') + '" stroke="none"/>' +
          '<rect x="286" y="202" width="14" height="14" rx="4" fill="' + g('cream') + '"/>' +
          '<path d="M300 205 q6 0 6 5 q0 5 -6 5" fill="none" stroke="' + INK + '" stroke-width="2.2"/>' +
          '<path d="M288 205 h10" fill="none" stroke="#A97C5B" stroke-width="1.6" opacity="0.6"/>' +
          '<path d="M266 210 q-3 -8 3 -11 q6 3 3 11 Z" fill="' + g('leaf') + '"/>' +
          '<rect x="262" y="209" width="14" height="8" rx="2" fill="' + g('clay') + '"/>';
        break;
      case 'deskXmas':
        s += '<ellipse cx="274" cy="255" rx="44" ry="7" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="238" y="216" width="72" height="10" rx="5" fill="' + g('woodDark') + '"/>' +
          '<path d="M244 220 H304" fill="none" stroke="#FFFFFF" stroke-width="1.5" opacity="0.4"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="#8A6550"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="#8A6550"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="' + g('brown') + '"/>' +
          '<path d="M292 216 l-2 -8 h4 Z" fill="' + g('gold') + '"/>' +
          '<path d="M282 216 L292 216 L290 198 L284 198 Z" fill="' + g('pine') + '"/>' +
          '<circle cx="287" cy="204" r="1.7" fill="' + g('red') + '" stroke="none"/>' +
          '<circle cx="290" cy="210" r="1.7" fill="' + g('gold') + '" stroke="none"/>' +
          '<rect x="298" y="208" width="10" height="9" rx="2" fill="' + g('red') + '"/>' +
          '<path d="M303 208 v9 M298 212.5 h10" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.85"/>';
        break;
      case 'chairCafe':
        s += '<ellipse cx="264" cy="262" rx="28" ry="6" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="244" y="240" width="40" height="12" rx="6" fill="' + g('clay') + '"/>' +
          '<rect x="246" y="214" width="8" height="28" rx="3" fill="' + g('woodDark') + '"/>' +
          '<rect x="250" y="252" width="5" height="10" rx="2" fill="' + g('woodDark') + '"/>' +
          '<rect x="274" y="252" width="5" height="10" rx="2" fill="' + g('woodDark') + '"/>' +
          '<rect x="248" y="210" width="36" height="10" rx="5" fill="' + g('rose') + '"/>' +
          '<rect x="252" y="236" width="28" height="8" rx="4" fill="' + g('blush') + '"/>';
        break;
      case 'chairMaple':
        s += '<ellipse cx="264" cy="262" rx="28" ry="6" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="244" y="240" width="40" height="12" rx="6" fill="' + g('amber') + '"/>' +
          '<rect x="246" y="214" width="8" height="28" rx="3" fill="' + g('woodDark') + '"/>' +
          '<rect x="250" y="252" width="5" height="10" rx="2" fill="' + g('woodDark') + '"/>' +
          '<rect x="274" y="252" width="5" height="10" rx="2" fill="' + g('woodDark') + '"/>' +
          '<rect x="248" y="210" width="36" height="10" rx="5" fill="' + g('clay') + '"/>' +
          '<path d="' + starPath(266, 214, 6, 2.6, 5) + '" fill="' + g('red') + '" stroke="#A63C4E" stroke-width="0.9"/>';
        break;
      case 'lightString':
        s += '<path d="M132 12 Q160 34 188 12" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
          '<g fill="' + g('gold') + '" stroke="#C99A52" stroke-width="0.9"><circle cx="140" cy="24" r="4"/><circle cx="160" cy="30" r="4"/><circle cx="180" cy="24" r="4"/></g>' +
          '<g fill="' + g('rose') + '" stroke="#C97F90" stroke-width="0.9"><circle cx="150" cy="28" r="3.4"/><circle cx="170" cy="28" r="3.4"/></g>' +
          '<circle class="lamp-glow" cx="160" cy="32" r="30" ' + glow + ' stroke="none"/>';
        break;
      case 'lightCandle':
        s += '<rect x="152" y="50" width="16" height="6" rx="3" fill="' + g('woodPale') + '"/>' +
          '<rect x="156" y="52" width="8" height="12" rx="2" fill="' + g('clay') + '"/>' +
          '<rect x="155" y="34" width="10" height="18" rx="3" fill="' + g('cream') + '"/>' +
          '<path d="M160 34 q-4 -7 0 -12 q4 5 0 12 Z" fill="' + g('amber') + '" stroke="#D89A3A" stroke-width="1"/>' +
          '<circle cx="160" cy="28" r="2.4" fill="#FFF6DC" stroke="none"/>' +
          '<circle class="lamp-glow" cx="160" cy="30" r="28" ' + glow + ' stroke="none"/>';
        break;
      case 'lightXmas':
        s += '<path d="M160 0 V14" fill="none" stroke="' + INK + '" stroke-width="2.4"/>' +
          '<path d="M146 40 h28 l-4 -26 h-20 Z" fill="' + g('red') + '"/>' +
          '<path d="M146 40 h28" fill="none" stroke="#6F9B6B" stroke-width="3"/>' +
          '<path d="' + starPath(160, 50, 9, 4) + '" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="1"/>' +
          '<g fill="#FFFFFF" stroke="none"><circle cx="154" cy="28" r="1.8"/><circle cx="166" cy="32" r="1.8"/><circle cx="160" cy="22" r="1.6"/></g>' +
          '<circle class="lamp-glow" cx="160" cy="48" r="30" ' + glow + ' stroke="none"/>';
        break;
      case 'decorPetal':
        s += '<path d="M30 76 q22 -10 48 -6" fill="none" stroke="#9C765E" stroke-width="3"/>' +
          '<g fill="' + g('pink') + '" stroke="#C97F90" stroke-width="0.9">' +
          '<circle cx="40" cy="72" r="5.4"/><circle cx="52" cy="66" r="6.4"/><circle cx="66" cy="70" r="5.4"/><circle cx="58" cy="80" r="4.8"/><circle cx="76" cy="78" r="4.4"/></g>' +
          '<g fill="#FFF0F5" stroke="none"><circle cx="52" cy="66" r="2.4"/><circle cx="66" cy="70" r="2"/><circle cx="40" cy="72" r="1.8"/></g>';
        break;
      case 'decorShell':
        s += '<rect x="32" y="52" width="50" height="42" rx="6" fill="' + g('cream') + '" stroke="#B7CFDF" stroke-width="3"/>' +
          '<rect x="37" y="57" width="40" height="32" rx="3" fill="' + g('sky') + '" stroke="none"/>' +
          '<path d="M38 88 q12 -10 24 0 t16 -2" fill="none" stroke="#7FC0D2" stroke-width="3"/>' +
          '<path d="M57 82 q-10 -6 -10 -16 q10 2 14 10 q4 -8 14 -10 q0 10 -10 16 Z" fill="' + g('clay') + '"/>' +
          '<circle cx="57" cy="62" r="2" fill="#E0A88F" stroke="none"/>';
        break;
      case 'decorMaple':
        s += '<rect x="32" y="52" width="50" height="42" rx="6" fill="' + g('cream') + '" stroke="#C9A886" stroke-width="3"/>' +
          '<rect x="37" y="57" width="40" height="32" rx="3" fill="#FDF3E4" stroke="none"/>' +
          '<path d="' + starPath(57, 71, 13, 5.6, 5) + '" fill="' + g('amber') + '" stroke="#B06E3C" stroke-width="1"/>' +
          '<path d="M57 84 v6" fill="none" stroke="#A96B3C" stroke-width="2.4"/>';
        break;
      case 'decorWreath':
        s += '<circle cx="57" cy="74" r="17" fill="none" stroke="#6F9B6B" stroke-width="9"/>' +
          '<circle cx="57" cy="74" r="17" fill="none" stroke="' + INK + '" stroke-width="1.2" opacity="0.7"/>' +
          '<circle cx="57" cy="74" r="17" fill="none" stroke="#548055" stroke-width="3" opacity="0.4"/>' +
          '<g fill="' + g('red') + '" stroke="#A63C4E" stroke-width="0.9"><circle cx="50" cy="90" r="3.6"/><circle cx="64" cy="90" r="3.2"/></g>' +
          '<path d="M48 92 L44 100 L52 98 Z" fill="' + g('red') + '"/><path d="M66 92 L70 100 L62 98 Z" fill="' + g('red') + '"/>' +
          '<g fill="#F7D774" stroke="none"><circle cx="44" cy="62" r="2"/><circle cx="70" cy="64" r="2"/><circle cx="57" cy="56" r="2"/></g>';
        break;
      case 'decorMobile':
        s += '<path d="M44 40 H84 M64 40 V56" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
          '<path d="M44 40 V62 M84 40 V54 M64 56 V84" fill="none" stroke="#C9A886" stroke-width="1.4"/>' +
          '<path d="' + starPath(44, 68, 8, 3.4) + '" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="0.9"/>' +
          '<path d="' + starPath(84, 60, 6.4, 2.8) + '" fill="' + g('lav') + '" stroke="#9C90C4" stroke-width="0.9"/>' +
          '<path d="' + starPath(64, 92, 9, 4) + '" fill="' + g('purple') + '" stroke="#4C4674" stroke-width="0.9"/>' +
          '<circle cx="64" cy="40" r="3" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="0.9"/>';
        break;
      case 'decorMenu':
        s += '<rect x="32" y="52" width="50" height="46" rx="4" fill="' + g('charcoal') + '"/>' +
          '<rect x="36" y="56" width="42" height="38" rx="2" fill="#6B6259"/>' +
          '<g fill="none" stroke="#F6EFE4" stroke-width="2" opacity="0.85">' +
          '<path d="M42 64 h30"/><path d="M42 72 h22"/><path d="M42 80 h26"/><path d="M42 88 h16"/></g>' +
          '<circle cx="70" cy="88" r="3.4" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="0.9"/>';
        break;
      case 'decorTree':
        s += '<ellipse cx="49" cy="289" rx="27" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="44" y="274" width="10" height="16" rx="3" fill="' + g('woodDark') + '"/>' +
          '<path d="M49 236 L28 274 H70 Z" fill="' + g('pine') + '"/>' +
          '<path d="M49 244 L24 282 H74 Z" fill="#4F7A59"/>' +
          '<path d="' + starPath(49, 232, 8, 3.4) + '" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="0.9"/>' +
          '<g fill="' + g('red') + '" stroke="#A63C4E" stroke-width="0.8"><circle cx="40" cy="264" r="2.8"/><circle cx="58" cy="270" r="2.6"/><circle cx="62" cy="256" r="2.4"/></g>' +
          '<g fill="#F7D774" stroke="none"><circle cx="34" cy="276" r="2"/><circle cx="52" cy="258" r="2"/></g>' +
          '<g fill="#FFFFFF" stroke="none" opacity="0.9"><circle cx="44" cy="278" r="1.6"/><circle cx="64" cy="264" r="1.4"/></g>';
        break;
      case 'decorGift':
        s += '<ellipse cx="50" cy="290" rx="25" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="30" y="262" width="40" height="28" rx="5" fill="' + g('red') + '"/>' +
          '<rect x="27" y="256" width="46" height="10" rx="4" fill="' + g('rose') + '"/>' +
          '<rect x="46" y="256" width="8" height="34" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="1"/>' +
          '<path d="M44 254 q-10 -8 -2 -10 q8 0 8 10 Z" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="1"/>' +
          '<path d="M56 254 q10 -8 2 -10 q-8 0 -8 10 Z" fill="' + g('gold') + '" stroke="#C99A4A" stroke-width="1"/>';
        break;
      case 'decorSnowman':
        s += '<ellipse cx="52" cy="289" rx="22" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<ellipse cx="52" cy="282" rx="18" ry="12" fill="' + g('snow') + '" stroke="#9DBACD" stroke-width="1.6"/>' +
          '<circle cx="52" cy="262" r="13" fill="' + g('snow') + '" stroke="#9DBACD" stroke-width="1.5"/>' +
          '<circle cx="52" cy="246" r="10" fill="' + g('snow') + '" stroke="#9DBACD" stroke-width="1.4"/>' +
          '<ellipse cx="45" cy="240" rx="2" ry="1.4" fill="#C9DCEA" stroke="none"/><ellipse cx="59" cy="240" rx="2" ry="1.4" fill="#C9DCEA" stroke="none"/>' +
          '<path d="M42 240 h20 l-2 -7 h-16 Z" fill="' + g('charcoal') + '"/>' +
          '<path d="M43 244 q9 4 18 0" fill="none" stroke="#C8485C" stroke-width="3.2"/>' +
          '<path d="M58 248 l7 2 -7 3 Z" fill="' + g('amber') + '"/>' +
          '<g fill="#4F4A45" stroke="none"><circle cx="49" cy="244" r="1.5"/><circle cx="55" cy="244" r="1.5"/></g>' +
          '<path d="M36 258 l12 -4" fill="none" stroke="#9A6E5C" stroke-width="2"/><path d="M68 262 l-12 -4" fill="none" stroke="#9A6E5C" stroke-width="2"/>';
        break;
      case 'decorSurf':
        s += '<ellipse cx="49" cy="289" rx="20" ry="4.4" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<path d="M48 290 q-16 -30 0 -64 q16 34 0 64 Z" fill="' + g('cream') + '" stroke="#C9A886" stroke-width="1.6"/>' +
          '<path d="M48 284 q-12 -28 0 -54" fill="none" stroke="#3C9EB0" stroke-width="6" opacity="0.85"/>' +
          '<path d="M48 246 q-9 18 0 38" fill="none" stroke="#E8927C" stroke-width="3.4" opacity="0.85"/>' +
          '<path d="M48 232 v50" fill="none" stroke="#8FA9C9" stroke-width="1.8" opacity="0.7"/>' +
          '<path d="M60 274 l9 16" fill="none" stroke="#8FA9C9" stroke-width="2.6"/>';
        break;
      case 'decorCoffee':
        s += '<ellipse cx="50" cy="289" rx="26" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<rect x="26" y="244" width="46" height="44" rx="6" fill="' + g('woodDark') + '"/>' +
          '<rect x="30" y="248" width="38" height="14" rx="3" fill="' + g('wood') + '"/>' +
          '<rect x="32" y="266" width="34" height="8" rx="3" fill="#6B5142"/>' +
          '<circle cx="42" cy="256" r="2.4" fill="#4F4A45" stroke="none"/><circle cx="56" cy="256" r="2.4" fill="#4F4A45" stroke="none"/>' +
          '<rect x="38" y="276" width="18" height="12" rx="3" fill="' + g('cream') + '"/>' +
          '<path d="M56 279 q5 0 5 4 q0 4 -5 4" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
          '<path d="M66 250 q4 8 0 14" fill="none" stroke="#D9C3A6" stroke-width="2"/>';
        break;
      case 'decorLamp':
        s += '<ellipse cx="52" cy="290" rx="23" ry="5" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<ellipse cx="52" cy="290" rx="14" ry="4" fill="' + g('woodDark') + '"/>' +
          '<path d="M52 290 V262 q0 -12 12 -14" fill="none" stroke="' + INK + '" stroke-width="3"/>' +
          '<path d="M56 244 h20 l6 14 h-32 Z" fill="' + g('gold') + '"/>' +
          '<ellipse cx="66" cy="258" rx="16" ry="3" fill="#FFF6DC" stroke="none"/>' +
          '<circle cx="66" cy="256" r="3" fill="#FFF3C9" stroke="#E3B25C" stroke-width="0.9"/>' +
          '<circle cx="66" cy="262" r="16" fill="' + g('glow') + '" stroke="none"/>';
        break;
      case 'decorCherry':
        s += '<ellipse cx="50" cy="290" rx="19" ry="4.4" fill="' + g('fshadow') + '" stroke="none"/>' +
          '<path d="M36 290 h30 l-4 -16 h-22 Z" fill="' + g('clay') + '"/>' +
          '<path d="M50 274 V254" fill="none" stroke="#9A6E5C" stroke-width="3"/>' +
          '<g fill="' + g('pink') + '" stroke="#C97F90" stroke-width="0.9">' +
          '<circle cx="42" cy="252" r="5.4"/><circle cx="52" cy="246" r="6.4"/><circle cx="62" cy="252" r="5.4"/><circle cx="47" cy="260" r="4.4"/></g>' +
          '<g fill="#FFF0F5" stroke="none"><circle cx="52" cy="246" r="2.2"/><circle cx="62" cy="252" r="1.8"/></g>';
        break;
      default:
        s += '';
    }
    s += '</g>';
    return s;
  }


  ND.FurniVector = { markup: furnitureMarkup, defs: pastelDefs };
})();
