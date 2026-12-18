/* NOAH Daily — characters.js
 * 5종 캐릭터 인라인 SVG 일러스트, 표정/동작, 장착 의상, 2D 방(배경·벽지·바닥·가구) 렌더링.
 * 모든 이미지는 외부 파일 없이 SVG 문자열로 그립니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};
  var seq = 0;
  function uid(p) { seq++; return p + seq; }

  function esc(s) {
    return String(s === null || s === undefined ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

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

  /* ── 표정 ───────────────────────────────────────────── */
  function eyesMarkup(expression, c) {
    var line = c.line;
    var lx = 82, rx = 118, ey = 92;
    var open = '<g class="eyes-open">' +
      '<ellipse cx="' + lx + '" cy="' + ey + '" rx="7.4" ry="8.8" fill="' + line + '"/>' +
      '<ellipse cx="' + rx + '" cy="' + ey + '" rx="7.4" ry="8.8" fill="' + line + '"/>' +
      '<circle cx="' + (lx + 2.4) + '" cy="' + (ey - 3.2) + '" r="2.7" fill="#FFFFFF" opacity="0.92"/>' +
      '<circle cx="' + (rx + 2.4) + '" cy="' + (ey - 3.2) + '" r="2.7" fill="#FFFFFF" opacity="0.92"/>' +
      '<circle cx="' + (lx - 2.6) + '" cy="' + (ey + 3.6) + '" r="1.3" fill="#FFFFFF" opacity="0.5"/>' +
      '<circle cx="' + (rx - 2.6) + '" cy="' + (ey + 3.6) + '" r="1.3" fill="#FFFFFF" opacity="0.5"/>' +
      '</g>';
    var happy = '<g class="eyes-happy">' +
      '<path d="M' + (lx - 9) + ' ' + (ey + 2) + ' Q' + lx + ' ' + (ey - 11) + ' ' + (lx + 9) + ' ' + (ey + 2) + '" fill="none" stroke="' + line + '" stroke-width="4" stroke-linecap="round"/>' +
      '<path d="M' + (rx - 9) + ' ' + (ey + 2) + ' Q' + rx + ' ' + (ey - 11) + ' ' + (rx + 9) + ' ' + (ey + 2) + '" fill="none" stroke="' + line + '" stroke-width="4" stroke-linecap="round"/>' +
      '</g>';
    var closed = '<g class="eyes-sleep">' +
      '<path d="M' + (lx - 8) + ' ' + ey + ' Q' + lx + ' ' + (ey + 5) + ' ' + (lx + 8) + ' ' + ey + '" fill="none" stroke="' + line + '" stroke-width="3.4" stroke-linecap="round"/>' +
      '<path d="M' + (rx - 8) + ' ' + ey + ' Q' + rx + ' ' + (ey + 5) + ' ' + (rx + 8) + ' ' + ey + '" fill="none" stroke="' + line + '" stroke-width="3.4" stroke-linecap="round"/>' +
      '</g>';
    var soft = '<g class="eyes-soft">' +
      '<path d="M' + (lx - 8) + ' ' + (ey + 3) + ' Q' + lx + ' ' + (ey - 6) + ' ' + (lx + 8) + ' ' + (ey + 3) + '" fill="none" stroke="' + line + '" stroke-width="3.6" stroke-linecap="round"/>' +
      '<path d="M' + (rx - 8) + ' ' + (ey + 3) + ' Q' + rx + ' ' + (ey - 6) + ' ' + (rx + 8) + ' ' + (ey + 3) + '" fill="none" stroke="' + line + '" stroke-width="3.6" stroke-linecap="round"/>' +
      '</g>';
    var droop = '<g class="eyes-droop">' +
      '<ellipse cx="' + lx + '" cy="' + (ey + 2) + '" rx="6.6" ry="6" fill="' + line + '"/>' +
      '<ellipse cx="' + rx + '" cy="' + (ey + 2) + '" rx="6.6" ry="6" fill="' + line + '"/>' +
      '<path d="M' + (lx - 10) + ' ' + (ey - 6) + ' Q' + lx + ' ' + (ey - 11) + ' ' + (lx + 10) + ' ' + (ey - 5) + '" fill="none" stroke="' + line + '" stroke-width="3.2" stroke-linecap="round"/>' +
      '<path d="M' + (rx - 10) + ' ' + (ey - 5) + ' Q' + rx + ' ' + (ey - 11) + ' ' + (rx + 10) + ' ' + (ey - 6) + '" fill="none" stroke="' + line + '" stroke-width="3.2" stroke-linecap="round"/>' +
      '</g>';
    var sparkle = '<g class="eyes-sparkle">' +
      '<path d="' + starPath(lx, ey, 11, 4.6) + '" fill="' + line + '"/>' +
      '<path d="' + starPath(rx, ey, 11, 4.6) + '" fill="' + line + '"/>' +
      '<circle cx="' + (lx + 1) + '" cy="' + (ey - 1) + '" r="1.8" fill="#FFFFFF"/>' +
      '<circle cx="' + (rx + 1) + '" cy="' + (ey - 1) + '" r="1.8" fill="#FFFFFF"/>' +
      '</g>';

    switch (expression) {
      case 'happy': return happy;
      case 'celebrate': return happy + '<g class="tear-star">' + '<path d="' + starPath(lx - 13, ey - 14, 6, 2.4) + '" fill="#F7D774"/>' + '<path d="' + starPath(rx + 13, ey - 15, 6, 2.4) + '" fill="#F7D774"/>' + '</g>';
      case 'sleep': return closed;
      case 'calm': return soft;
      case 'comfort': return droop;
      case 'levelup': return sparkle;
      case 'joy': return happy;
      default: return open;
    }
  }

  function mouthMarkup(expression, ch, c) {
    var line = c.line;
    var m = '<g class="mouth">';
    if (expression === 'happy' || expression === 'celebrate' || expression === 'joy') {
      m += '<path d="M92 110 Q100 122 108 110 Q100 116 92 110 Z" fill="#C4707B"/>';
      m += '<path d="M95 116.5 Q100 121 105 116.5 Q100 118.5 95 116.5 Z" fill="#F2A0A8"/>';
    } else if (expression === 'sleep') {
      m += '<ellipse cx="100" cy="112" rx="4.6" ry="4" fill="#C4707B" opacity="0.75"/>';
    } else if (expression === 'comfort') {
      m += '<path d="M92 114 Q100 109 108 114" fill="none" stroke="' + line + '" stroke-width="3" stroke-linecap="round"/>';
    } else if (expression === 'calm') {
      m += '<path d="M94 111 Q100 115 106 111" fill="none" stroke="' + line + '" stroke-width="3" stroke-linecap="round"/>';
    } else if (expression === 'levelup') {
      m += '<path d="M92 110 Q100 121 108 110 Q100 115 92 110 Z" fill="#C4707B"/>';
    } else {
      if (ch.id === 'cat') {
        m += '<path d="M93 110 Q96.5 115 100 110 Q103.5 115 107 110" fill="none" stroke="' + line + '" stroke-width="2.8" stroke-linecap="round"/>';
      } else {
        m += '<path d="M94 110 Q100 116 106 110" fill="none" stroke="' + line + '" stroke-width="2.8" stroke-linecap="round"/>';
      }
    }
    m += '</g>';
    return m;
  }

  function noseMarkup(ch, c) {
    if (ch.id === 'rabbit') {
      return '<path d="M96 102 Q100 99 104 102 Q100 105.5 96 102 Z" fill="' + c.nose + '"/>';
    }
    if (ch.id === 'cat') {
      return '<path d="M96.5 101 Q100 98.5 103.5 101 Q100 104.5 96.5 101 Z" fill="' + c.nose + '"/>' +
        '<path d="M100 103.5 L100 106" stroke="' + c.line + '" stroke-width="2" stroke-linecap="round"/>';
    }
    if (ch.id === 'dog') {
      return '<ellipse cx="100" cy="101" rx="6" ry="4.6" fill="' + c.nose + '"/>' +
        '<path d="M100 105.6 L100 108" stroke="' + c.line + '" stroke-width="2" stroke-linecap="round"/>';
    }
    if (ch.id === 'bear') {
      return '<ellipse cx="100" cy="101" rx="6.4" ry="4.8" fill="' + c.nose + '"/>' +
        '<path d="M100 105.8 L100 108.5" stroke="' + c.line + '" stroke-width="2" stroke-linecap="round"/>';
    }
    return '<path d="M96 101.5 Q100 98 104 101.5 Q100 105 96 101.5 Z" fill="' + c.nose + '"/>';
  }

  /* ── 캐릭터 본체 (200x200 로컬 좌표, 발끝 y≈188) ───────────────── */
  function bodyShape(ch) {
    var c = ch.colors;
    var ol = shade(c.furShade, -6);
    var stroke = ' stroke="' + ol + '" stroke-opacity="0.55" stroke-width="1.6"';
    var s = '<g class="torso">';
    if (ch.id === 'bear') {
      s += '<ellipse cx="100" cy="148" rx="46" ry="40" fill="' + c.fur + '"' + stroke + '/>' +
        '<ellipse cx="100" cy="160" rx="27" ry="22" fill="' + c.belly + '" opacity="0.85"/>';
    } else if (ch.id === 'fox') {
      s += '<ellipse cx="100" cy="148" rx="40" ry="38" fill="' + c.fur + '"' + stroke + '/>' +
        '<path d="M84 128 Q100 142 116 128 Q124 150 118 172 Q100 182 82 172 Q76 150 84 128 Z" fill="' + c.belly + '" opacity="0.95"/>';
    } else if (ch.id === 'dog') {
      s += '<ellipse cx="100" cy="148" rx="42" ry="37" fill="' + c.fur + '"' + stroke + '/>' +
        '<ellipse cx="100" cy="160" rx="25" ry="20" fill="' + c.belly + '" opacity="0.9"/>';
    } else if (ch.id === 'cat') {
      s += '<ellipse cx="100" cy="148" rx="40" ry="37" fill="' + c.fur + '"' + stroke + '/>' +
        '<ellipse cx="100" cy="160" rx="24" ry="20" fill="' + c.belly + '" opacity="0.9"/>';
    } else {
      s += '<ellipse cx="100" cy="148" rx="41" ry="37" fill="' + c.fur + '"' + stroke + '/>' +
        '<ellipse cx="100" cy="160" rx="24" ry="20" fill="' + c.belly + '" opacity="0.9"/>';
    }
    s += '</g>';
    return s;
  }

  function earsBack(ch) {
    var c = ch.colors;
    if (ch.id === 'rabbit') {
      return '<g class="ears">' +
        '<g transform="rotate(-8 84 60)">' +
        '<ellipse cx="83" cy="28" rx="12.5" ry="40" fill="' + c.fur + '" stroke="' + shade(c.furShade, -6) + '" stroke-opacity="0.5" stroke-width="1.4"/>' +
        '<ellipse cx="83" cy="30" rx="6.4" ry="30" fill="' + c.earInner + '" opacity="0.9"/>' +
        '</g>' +
        '<g transform="rotate(10 118 60)">' +
        '<ellipse cx="118" cy="26" rx="12.5" ry="40" fill="' + c.fur + '" stroke="' + shade(c.furShade, -6) + '" stroke-opacity="0.5" stroke-width="1.4"/>' +
        '<ellipse cx="118" cy="28" rx="6.4" ry="30" fill="' + c.earInner + '" opacity="0.9"/>' +
        '</g>' +
        '</g>';
    }
    if (ch.id === 'cat') {
      return '<g class="ears">' +
        '<path d="M62 62 L58 26 L92 46 Z" fill="' + c.fur + '"/>' +
        '<path d="M138 62 L142 26 L108 46 Z" fill="' + c.fur + '"/>' +
        '<path d="M67 56 L65 37 L84 47 Z" fill="' + c.earInner + '"/>' +
        '<path d="M133 56 L135 37 L116 47 Z" fill="' + c.earInner + '"/>' +
        '</g>';
    }
    if (ch.id === 'dog') {
      return '<g class="ears">' +
        '<path d="M62 62 Q40 60 34 92 Q28 126 48 130 Q60 126 60 104 Z" fill="' + shade(c.furShade, -10) + '" opacity="0.55"/>' +
        '<path d="M138 62 Q160 60 166 92 Q172 126 152 130 Q140 126 140 104 Z" fill="' + shade(c.furShade, -10) + '" opacity="0.55"/>' +
        '</g>';
    }
    if (ch.id === 'bear') {
      return '<g class="ears">' +
        '<circle cx="64" cy="50" r="19" fill="' + c.fur + '"/>' +
        '<circle cx="136" cy="50" r="19" fill="' + c.fur + '"/>' +
        '<circle cx="64" cy="50" r="10" fill="' + c.earInner + '" opacity="0.85"/>' +
        '<circle cx="136" cy="50" r="10" fill="' + c.earInner + '" opacity="0.85"/>' +
        '</g>';
    }
    /* fox */
    return '<g class="ears">' +
      '<path d="M64 66 L50 20 L96 46 Z" fill="' + c.fur + '"/>' +
      '<path d="M136 66 L150 20 L104 46 Z" fill="' + c.fur + '"/>' +
      '<path d="M54 26 Q60 40 68 48 Q70 30 60 22 Z" fill="' + c.tip + '"/>' +
      '<path d="M146 26 Q140 40 132 48 Q130 30 140 22 Z" fill="' + c.tip + '"/>' +
      '<path d="M68 54 L61 34 L86 46 Z" fill="' + c.earInner + '"/>' +
      '<path d="M132 54 L139 34 L114 46 Z" fill="' + c.earInner + '"/>' +
      '</g>';
  }

  function earsFront(ch) {
    if (ch.id !== 'dog') return '';
    var c = ch.colors;
    var ol = shade(c.furShade, -22);
    var ear = shade(c.furShade, -12);
    return '<g class="ears-front">' +
      '<path d="M74 50 Q40 54 30 92 Q22 134 46 140 Q68 134 68 104 Z" fill="' + ear + '" stroke="' + ol + '" stroke-opacity="0.3" stroke-width="1.4"/>' +
      '<path d="M126 50 Q160 54 170 92 Q178 134 154 140 Q132 134 132 104 Z" fill="' + ear + '" stroke="' + ol + '" stroke-opacity="0.3" stroke-width="1.4"/>' +
      '<path d="M52 74 Q38 90 40 114 Q42 128 54 130" fill="none" stroke="' + ol + '" stroke-width="2.2" opacity="0.25"/>' +
      '<path d="M148 74 Q162 90 160 114 Q158 128 146 130" fill="none" stroke="' + ol + '" stroke-width="2.2" opacity="0.25"/>' +
      '</g>';
  }

  function headShape(ch) {
    var c = ch.colors;
    var stroke = ' stroke="' + shade(c.furShade, -6) + '" stroke-opacity="0.5" stroke-width="1.6"';
    var head = '<ellipse cx="100" cy="86" rx="52" ry="47" fill="' + c.fur + '"' + stroke + '/>';
    if (ch.id === 'dog') {
      head += '<ellipse cx="100" cy="104" rx="27" ry="21" fill="' + c.muzzle + '"/>' +
        '<ellipse cx="74" cy="90" rx="12" ry="9" fill="' + c.furShade + '" opacity="0.35"/>';
    }
    if (ch.id === 'bear') {
      head += '<ellipse cx="100" cy="103" rx="25" ry="19" fill="' + c.muzzle + '" opacity="0.9"/>';
    }
    if (ch.id === 'fox') {
      head += '<ellipse cx="100" cy="104" rx="25" ry="18" fill="' + c.muzzle + '"/>' +
        '<ellipse cx="100" cy="92" rx="9" ry="6" fill="' + c.muzzle + '" opacity="0.55"/>';
    }
    if (ch.id === 'cat') {
      head += '<path d="M70 74 Q80 66 90 72" fill="none" stroke="' + c.furShade + '" stroke-width="4" stroke-linecap="round" opacity="0.5"/>';
    }
    return head;
  }

  function faceMarkup(ch, expression) {
    var c = ch.colors;
    var s = '<g class="face">';
    s += eyesMarkup(expression, c);
    s += '<ellipse cx="63" cy="104" rx="10" ry="6" fill="' + c.cheek + '" opacity="0.55"/>';
    s += '<ellipse cx="137" cy="104" rx="10" ry="6" fill="' + c.cheek + '" opacity="0.55"/>';
    s += noseMarkup(ch, c);
    s += mouthMarkup(expression, ch, c);
    if (ch.id === 'cat') {
      s += '<g opacity="0.45" stroke="' + c.line + '" stroke-width="1.6" stroke-linecap="round">' +
        '<path d="M58 98 L40 94"/><path d="M58 104 L40 105"/>' +
        '<path d="M142 98 L160 94"/><path d="M142 104 L160 105"/>' +
        '</g>';
    }
    if (expression === 'comfort') {
      s += '<path d="M136 72 Q142 78 138 84" fill="none" stroke="#8FB8D8" stroke-width="3.4" stroke-linecap="round" opacity="0.9"/>';
    }
    s += '</g>';
    return s;
  }

  function tailMarkup(ch) {
    var c = ch.colors;
    if (ch.id === 'rabbit') {
      return '<circle cx="152" cy="170" r="12" fill="' + c.belly + '"/><circle cx="152" cy="170" r="12" fill="' + c.furShade + '" opacity="0.22"/>';
    }
    if (ch.id === 'cat') {
      return '<g class="tail">' +
        '<path d="M132 166 Q170 170 176 144 Q180 122 166 118" fill="none" stroke="' + shade(c.fur, -22) + '" stroke-width="13" stroke-linecap="round"/>' +
        '<path d="M132 166 Q170 170 176 144 Q180 122 166 118" fill="none" stroke="' + c.fur + '" stroke-width="9.5" stroke-linecap="round"/>' +
        '</g>';
    }
    if (ch.id === 'dog') {
      return '<g class="tail"><path d="M136 152 Q164 148 162 124 Q160 112 150 116" fill="none" stroke="' + shade(c.furShade, -20) + '" stroke-width="14" stroke-linecap="round"/>' +
        '<path d="M136 152 Q164 148 162 124 Q160 112 150 116" fill="none" stroke="' + c.furShade + '" stroke-width="10" stroke-linecap="round"/></g>';
    }
    if (ch.id === 'bear') {
      return '<circle cx="56" cy="134" r="7" fill="' + c.furShade + '"/>';
    }
    return '<path d="M130 150 Q168 176 190 152 Q206 132 190 112 Q182 102 176 110 Q186 132 172 144 Q154 152 136 138 Z" fill="' + c.fur + '"/>' +
      '<path d="M189 116 Q200 130 190 146 Q180 148 184 134 Q186 122 189 116 Z" fill="' + c.belly + '"/>';
  }

  /* ── 의상 ───────────────────────────────────────────── */
  function topMarkup(ch, itemId) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var t = it.tint || '#F0DCC4';
    var dark = shade(t, -18);
    var s = '<g class="outfit">';
    switch (it.art) {
      case 'knit':
        s += '<path d="M62 132 Q66 118 100 118 Q134 118 138 132 L141 172 Q100 186 59 172 Z" fill="' + t + '"/>' +
          '<path d="M62 132 Q66 118 100 118 Q134 118 138 132" fill="none" stroke="' + dark + '" stroke-width="3"/>' +
          '<g stroke="' + dark + '" stroke-width="1.4" opacity="0.45">' +
          '<path d="M74 126 L74 172"/><path d="M88 122 L88 178"/><path d="M100 120 L100 180"/><path d="M112 122 L112 178"/><path d="M126 126 L126 172"/></g>';
        break;
      case 'hoodie':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 174 Q100 188 58 174 Z" fill="' + t + '"/>' +
          '<path d="M82 118 Q100 138 118 118 Q100 130 82 118 Z" fill="' + dark + '" opacity="0.55"/>' +
          '<path d="M100 138 L100 176" stroke="' + dark + '" stroke-width="2" opacity="0.4"/>' +
          '<g stroke="#F6F1E7" stroke-width="2"><path d="M92 124 L90 142"/><path d="M108 124 L110 142"/></g>' +
          '<circle cx="90" cy="144" r="2" fill="#F6F1E7"/><circle cx="110" cy="144" r="2" fill="#F6F1E7"/>';
        break;
      case 'overall':
        s += '<path d="M66 128 Q72 120 100 120 Q128 120 134 128 L135 176 Q100 188 65 176 Z" fill="#F6F1E7"/>' +
          '<path d="M70 148 Q100 140 130 148 L132 178 Q100 190 68 178 Z" fill="' + t + '"/>' +
          '<path d="M74 148 L74 126" stroke="' + t + '" stroke-width="7" stroke-linecap="round"/>' +
          '<path d="M126 148 L126 126" stroke="' + t + '" stroke-width="7" stroke-linecap="round"/>' +
          '<circle cx="76" cy="136" r="2.6" fill="#E6C77E"/><circle cx="124" cy="136" r="2.6" fill="#E6C77E"/>' +
          '<rect x="92" y="154" width="16" height="12" rx="3" fill="' + shade(t, -10) + '"/>';
        break;
      case 'hanbok':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 176 Q100 188 58 176 Z" fill="#FFF6EC"/>' +
          '<path d="M62 132 Q68 120 100 120 L100 178 Q74 186 60 174 Z" fill="' + t + '"/>' +
          '<path d="M138 132 Q132 120 100 120 L100 178 Q126 186 140 174 Z" fill="' + shade(t, 12) + '"/>' +
          '<path d="M100 120 L100 178" stroke="' + dark + '" stroke-width="2" opacity="0.5"/>' +
          '<path d="M92 132 Q100 140 108 132" fill="none" stroke="#E3C27A" stroke-width="3"/>';
        break;
      case 'space':
        s += '<path d="M58 128 Q64 114 100 114 Q136 114 142 128 L143 178 Q100 190 57 178 Z" fill="' + t + '"/>' +
          '<rect x="84" y="132" width="32" height="22" rx="6" fill="#B9C6D9" opacity="0.8"/>' +
          '<circle cx="100" cy="143" r="5" fill="#8FA9C9"/>' +
          '<path d="M66 124 Q100 116 134 124" fill="none" stroke="#B9C6D9" stroke-width="6"/>' +
          '<circle cx="126" cy="168" r="3" fill="#E8927C"/><circle cx="134" cy="160" r="2.2" fill="#F7D774"/>';
        break;
      case 'santacoat':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 176 Q100 190 58 176 Z" fill="' + t + '"/>' +
          '<path d="M60 130 Q66 116 100 116 Q134 116 140 130" fill="none" stroke="#FFF7EE" stroke-width="7" stroke-linecap="round"/>' +
          '<rect x="92" y="118" width="16" height="64" fill="#FFF7EE" opacity="0.95"/>' +
          '<rect x="60" y="156" width="80" height="9" fill="#4F4A45"/>' +
          '<rect x="93" y="154" width="14" height="13" rx="2" fill="#F2C75C"/>' +
          '<g fill="#FFF7EE"><circle cx="68" cy="134" r="2.4"/><circle cx="132" cy="134" r="2.4"/></g>' +
          '<circle cx="100" cy="134" r="3" fill="#F2C75C"/>';
        break;
      case 'padding':
        s += '<path d="M60 128 Q66 112 100 112 Q134 112 140 128 L142 178 Q100 192 58 178 Z" fill="' + t + '"/>' +
          '<g stroke="' + dark + '" stroke-width="2" opacity="0.45">' +
          '<path d="M64 138 Q100 132 136 138"/><path d="M62 150 Q100 144 138 150"/><path d="M61 162 Q100 156 139 162"/></g>' +
          '<path d="M100 116 V186" stroke="' + dark + '" stroke-width="2.4" opacity="0.55"/>' +
          '<rect x="96" y="120" width="8" height="6" rx="2" fill="#F2C75C"/>' +
          '<path d="M62 126 Q100 118 138 126" fill="none" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round" opacity="0.55"/>';
        break;
      case 'swim':
        s += '<path d="M70 130 Q78 118 100 118 Q122 118 130 130 L134 170 Q100 184 66 170 Z" fill="' + t + '"/>' +
          '<g fill="#FFF7EE" opacity="0.85">' +
          '<rect x="69" y="140" width="64" height="6"/><rect x="68" y="154" width="66" height="6"/><rect x="67" y="168" width="66" height="5"/></g>' +
          '<path d="M78 122 L74 134 M122 122 L126 134" stroke="' + t + '" stroke-width="6" stroke-linecap="round"/>' +
          '<path d="M100 126 v-8" stroke="' + t + '" stroke-width="4" stroke-linecap="round"/>' +
          '<circle cx="100" cy="126" r="3" fill="#FFF7EE"/>';
        break;
      case 'apron':
        s += '<path d="M64 128 Q72 118 100 118 Q128 118 136 128 L137 176 Q100 188 63 176 Z" fill="#FFF7EE"/>' +
          '<path d="M74 140 Q100 134 126 140 L128 178 Q100 188 72 178 Z" fill="' + t + '"/>' +
          '<path d="M78 140 Q76 126 82 120 M122 140 Q124 126 118 120" fill="none" stroke="' + dark + '" stroke-width="4" stroke-linecap="round"/>' +
          '<rect x="88" y="156" width="24" height="14" rx="3" fill="' + shade(t, -10) + '"/>' +
          '<path d="M100 120 V136" stroke="' + dark + '" stroke-width="1.6" opacity="0.4"/>';
        break;
      case 'cardigan':
        s += '<path d="M62 130 Q68 116 100 116 Q132 116 138 130 L140 176 Q100 188 60 176 Z" fill="#F8F3EA"/>' +
          '<path d="M62 130 Q68 116 90 116 L86 184 Q70 182 60 176 Z" fill="' + t + '"/>' +
          '<path d="M138 130 Q132 116 110 116 L114 184 Q130 182 140 176 Z" fill="' + t + '"/>' +
          '<path d="M90 116 L86 184 M110 116 L114 184" stroke="' + dark + '" stroke-width="2" opacity="0.5"/>' +
          '<g fill="' + dark + '><circle cx="98" cy="140" r="2.4"/><circle cx="102" cy="152" r="2.4"/><circle cx="98" cy="164" r="2.4"/></g>';
      default:
        s += '<path d="M62 132 Q66 118 100 118 Q134 118 138 132 L141 172 Q100 186 59 172 Z" fill="' + t + '"/>';
    }
    s += '</g>';
    return s;
  }

  function accessoryMarkup(ch, itemId, layer) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var t = it.tint || '#E8A59A';
    var s = '';
    if (it.art === 'wings' && layer === 'back') {
      s += '<g class="acc-wings" opacity="0.95">' +
        '<path d="M86 140 Q56 112 44 138 Q40 158 66 160 Q82 158 88 148 Z" fill="' + t + '" opacity="0.9"/>' +
        '<path d="M114 140 Q144 112 156 138 Q160 158 134 160 Q118 158 112 148 Z" fill="' + t + '" opacity="0.9"/>' +
        '</g>';
    }
    if (it.art === 'backpack' && layer === 'back') {
      s += '<rect x="132" y="132" width="24" height="30" rx="9" fill="' + t + '"/>' +
        '<rect x="136" y="142" width="16" height="10" rx="4" fill="#FFFFFF" opacity="0.5"/>';
    }
    if (it.art === 'halo' && layer === 'back') {
      s += '<ellipse cx="100" cy="26" rx="26" ry="7" fill="none" stroke="' + shade(t, -38) + '" stroke-width="5"/>' +
        '<ellipse cx="100" cy="26" rx="26" ry="7" fill="none" stroke="' + t + '" stroke-width="2.4"/>' +
        '<ellipse cx="100" cy="26" rx="34" ry="11" fill="' + t + '" opacity="0.28"/>';
    }
    if (layer !== 'front') return s;
    if (it.art === 'scarf') {
      s += '<path d="M72 120 Q100 134 128 120 Q132 128 128 134 Q100 146 72 134 Q68 128 72 120 Z" fill="' + t + '"/>' +
        '<path d="M120 132 Q130 146 124 160 L112 156 Q118 144 112 134 Z" fill="' + shade(t, -12) + '"/>';
    }
    if (it.art === 'bowtie') {
      s += '<g transform="translate(100 118)">' +
        '<path d="M-3 0 L-16 -7 L-16 7 Z" fill="' + t + '"/>' +
        '<path d="M3 0 L16 -7 L16 7 Z" fill="' + t + '"/>' +
        '<circle cx="0" cy="0" r="4.4" fill="' + shade(t, -14) + '"/>' +
        '</g>';
    }
    if (it.art === 'wand') {
      s += '<g transform="rotate(-14 140 148)">' +
        '<rect x="138" y="140" width="4.4" height="34" rx="2.2" fill="#C9B6A2"/>' +
        '<path d="' + starPath(140, 134, 11, 4.6) + '" fill="#F7D774" stroke="#E5B94E" stroke-width="1.2"/>' +
        '</g>';
    }
    if (it.art === 'bell') {
      s += '<path d="M80 124 Q100 140 120 124" fill="none" stroke="' + shade(t, -18) + '" stroke-width="2.4"/>' +
        '<path d="M100 134 q-7 0 -7 7 q0 5 7 8 q7 -3 7 -8 q0 -7 -7 -7 Z" fill="' + t + '"/>' +
        '<circle cx="100" cy="150" r="2.6" fill="' + shade(t, -24) + '"/>' +
        '<path d="M94 141 h12" stroke="#FFFFFF" stroke-width="1.6" opacity="0.6"/>';
    }
    if (it.art === 'shell') {
      s += '<path d="M82 124 Q100 136 118 124" fill="none" stroke="#C9A886" stroke-width="2" stroke-dasharray="2.5 3"/>' +
        '<path d="M100 136 q-11 -2 -11 -10 q11 1 11 10 q0 -9 11 -10 q0 8 -11 10 Z" fill="' + t + '"/>' +
        '<path d="M100 136 v-9" stroke="#D9A48A" stroke-width="1.4" opacity="0.7"/>';
    }
    if (it.art === 'starbrooch') {
      s += '<path d="' + starPath(112, 136, 9, 3.8) + '" fill="' + t + '" stroke="#E5B94E" stroke-width="1.2"/>' +
        '<circle cx="112" cy="136" r="2" fill="#FFF6D8"/>';
    }
    if (it.art === 'leafpin') {
      s += '<path d="' + starPath(88, 138, 10, 4.2, 5) + '" fill="' + t + '" transform="rotate(18 88 138)"/>' +
        '<path d="M88 146 q2 4 0 7" stroke="#8A5A3A" stroke-width="2" stroke-linecap="round" fill="none"/>';
    }
    return s;
  }

  function hatMarkup(ch, itemId) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var t = it.tint || '#F08C9B';
    var dark = shade(t, -18);
    var s = '<g class="hat">';
    switch (it.art) {
      case 'ribbon':
        s += '<g transform="translate(120 42) rotate(-10)">' +
          '<path d="M0 0 Q-16 -10 -18 2 Q-16 12 0 6 Z" fill="' + t + '"/>' +
          '<path d="M0 0 Q16 -10 18 2 Q16 12 0 6 Z" fill="' + t + '"/>' +
          '<circle cx="0" cy="2" r="4.4" fill="' + dark + '"/>' +
          '</g>';
        break;
      case 'straw':
        s += '<ellipse cx="100" cy="52" rx="62" ry="13" fill="' + t + '"/>' +
          '<ellipse cx="100" cy="50" rx="62" ry="13" fill="' + shade(t, 8) + '"/>' +
          '<path d="M68 50 Q70 22 100 22 Q130 22 132 50 Z" fill="' + t + '"/>' +
          '<path d="M68 44 Q100 52 132 44" fill="none" stroke="' + dark + '" stroke-width="4"/>' +
          '<circle cx="132" cy="44" r="4" fill="' + dark + '"/>';
        break;
      case 'beanie':
        s += '<path d="M56 66 Q56 24 100 24 Q144 24 144 66 Z" fill="' + t + '"/>' +
          '<rect x="54" y="60" width="92" height="14" rx="7" fill="' + shade(t, -12) + '"/>' +
          '<circle cx="100" cy="20" r="9" fill="' + shade(t, 12) + '"/>';
        break;
      case 'catband':
        s += '<path d="M58 62 Q100 30 142 62" fill="none" stroke="' + t + '" stroke-width="9" stroke-linecap="round"/>' +
          '<path d="M66 56 L64 30 L90 46 Z" fill="' + t + '"/>' +
          '<path d="M134 56 L136 30 L110 46 Z" fill="' + t + '"/>';
        break;
      case 'crown':
        s += '<path d="M70 54 L70 30 L84 42 L100 24 L116 42 L130 30 L130 54 Z" fill="' + t + '" stroke="' + dark + '" stroke-width="2"/>' +
          '<circle cx="100" cy="44" r="4" fill="#E8927C"/><circle cx="82" cy="44" r="3" fill="#8FB8D8"/><circle cx="118" cy="44" r="3" fill="#8FB8D8"/>';
        break;
      case 'starcrown':
        s += '<path d="M68 56 Q100 34 132 56" fill="none" stroke="' + t + '" stroke-width="6"/>' +
          '<path d="' + starPath(100, 33, 11, 5) + '" fill="' + t + '"/>' +
          '<path d="' + starPath(78, 44, 7.5, 3.4) + '" fill="' + t + '"/>' +
          '<path d="' + starPath(122, 44, 7.5, 3.4) + '" fill="' + t + '"/>' +
          '<path d="' + starPath(100, 33, 5, 2.2) + '" fill="#FFF6D8"/>';
        break;
      case 'santa':
        s += '<path d="M66 58 Q72 18 100 14 Q128 18 134 58 Z" fill="' + t + '"/>' +
          '<path d="M64 56 q36 -8 72 0 v8 q-36 -6 -72 0 Z" fill="#FFF7EE"/>' +
          '<circle cx="100" cy="14" r="8" fill="#FFF7EE"/>' +
          '<path d="M66 58 Q72 24 100 18" fill="none" stroke="' + shade(t, -16) + '" stroke-width="2" opacity="0.4"/>';
        break;
      case 'reindeer':
        s += '<g stroke="#8B5A3C" stroke-width="4.4" stroke-linecap="round" fill="none">' +
          '<path d="M74 42 L66 22 M66 22 L56 14 M66 22 L60 30 M74 42 L82 26"/>' +
          '<path d="M126 42 L134 22 M134 22 L144 14 M134 22 L140 30 M126 42 L118 26"/></g>' +
          '<path d="M62 52 Q100 34 138 52" fill="none" stroke="#A97C5B" stroke-width="7" stroke-linecap="round"/>' +
          '<g fill="#C8485C"><circle cx="60" cy="22" r="2.6"/><circle cx="140" cy="22" r="2.6"/></g>';
        break;
      case 'earmuff':
        s += '<path d="M58 62 Q100 18 142 62" fill="none" stroke="' + t + '" stroke-width="8" stroke-linecap="round"/>' +
          '<ellipse cx="56" cy="84" rx="13" ry="16" fill="' + t + '"/>' +
          '<ellipse cx="144" cy="84" rx="13" ry="16" fill="' + t + '"/>' +
          '<ellipse cx="56" cy="84" rx="7" ry="9" fill="#FFFFFF" opacity="0.4"/>' +
          '<ellipse cx="144" cy="84" rx="7" ry="9" fill="#FFFFFF" opacity="0.4"/>';
        break;
      case 'flowercrown':
        s += '<path d="M62 56 Q100 32 138 56" fill="none" stroke="#7BA07E" stroke-width="4"/>' +
          '<g fill="' + t + '">' +
          '<circle cx="72" cy="48" r="7"/><circle cx="88" cy="38" r="8"/><circle cx="106" cy="37" r="7.4"/><circle cx="124" cy="46" r="8"/><circle cx="136" cy="56" r="6"/></g>' +
          '<g fill="#FFF3F6"><circle cx="88" cy="38" r="2.8"/><circle cx="106" cy="37" r="2.6"/><circle cx="124" cy="46" r="2.8"/><circle cx="72" cy="48" r="2.4"/></g>';
        break;
      case 'beret':
        s += '<path d="M64 50 Q66 22 102 22 Q136 22 138 50 Q100 40 64 50 Z" fill="' + t + '"/>' +
          '<path d="M64 48 q36 -8 74 2" fill="none" stroke="' + dark + '" stroke-width="3"/>' +
          '<path d="M100 22 q-4 -8 4 -10" fill="none" stroke="' + dark + '" stroke-width="3" stroke-linecap="round"/>' +
          '<circle cx="86" cy="38" r="3" fill="#FFFFFF" opacity="0.35"/>';
        break;
      case 'nightcap':
        s += '<path d="M62 58 Q64 22 100 20 Q132 22 132 46 Q146 48 142 66 Q132 56 122 66" fill="' + t + '"/>' +
          '<path d="M60 54 q38 -8 76 0 v8 q-38 -6 -76 0 Z" fill="#FFF7EE"/>' +
          '<circle cx="140" cy="68" r="6.4" fill="#FFF7EE"/>' +
          '<g fill="#F7D774"><path d="' + starPath(84, 40, 4.6, 2) + '"/><path d="' + starPath(104, 34, 4, 1.8) + '"/><path d="' + starPath(118, 46, 3.6, 1.6) + '"/></g>';
        break;
      default:
        s += '<ellipse cx="100" cy="42" rx="34" ry="12" fill="' + t + '"/>';
    }
    s += '</g>';
    return s;
  }

  function glassesMarkup(ch, itemId) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var t = it.tint || '#8A6B57';
    var s = '<g class="glasses">';
    if (it.art === 'round') {
      s += '<circle cx="82" cy="92" r="15" fill="#FFFFFF" opacity="0.04" stroke="' + t + '" stroke-width="3.2"/>' +
        '<circle cx="118" cy="92" r="15" fill="#FFFFFF" opacity="0.04" stroke="' + t + '" stroke-width="3.2"/>' +
        '<path d="M97 92 L103 92" stroke="' + t + '" stroke-width="3.4"/>';
    } else if (it.art === 'sun') {
      s += '<rect x="66" y="80" width="30" height="22" rx="9" fill="' + t + '" opacity="0.9"/>' +
        '<rect x="104" y="80" width="30" height="22" rx="9" fill="' + t + '" opacity="0.9"/>' +
        '<path d="M96 88 L104 88" stroke="' + t + '" stroke-width="3.4"/>' +
        '<path d="M70 84 L78 84" stroke="#FFFFFF" stroke-width="2" opacity="0.4"/>';
    } else if (it.art === 'heart') {
      s += '<g fill="' + t + '" opacity="0.92">' +
        '<path d="M82 84 Q74 76 68 82 Q63 88 82 100 Q101 88 96 82 Q90 76 82 84 Z"/>' +
        '<path d="M118 84 Q110 76 104 82 Q99 88 118 100 Q137 88 132 82 Q126 76 118 84 Z"/>' +
        '</g>';
    } else if (it.art === 'star') {
      s += '<path d="' + starPath(82, 92, 16, 7) + '" fill="' + t + '" opacity="0.85"/>' +
        '<path d="' + starPath(118, 92, 16, 7) + '" fill="' + t + '" opacity="0.85"/>' +
        '<path d="M96 92 L104 92" stroke="' + t + '" stroke-width="3"/>';
    } else if (it.art === 'snow') {
      s += '<circle cx="82" cy="92" r="15" fill="#FFFFFF" opacity="0.06" stroke="' + t + '" stroke-width="3"/>' +
        '<circle cx="118" cy="92" r="15" fill="#FFFFFF" opacity="0.06" stroke="' + t + '" stroke-width="3"/>' +
        '<path d="M97 92 L103 92" stroke="' + t + '" stroke-width="3"/>' +
        '<g stroke="' + t + '" stroke-width="1.6" stroke-linecap="round" opacity="0.9">' +
        '<path d="M82 86 v12 M76.5 89 l11 6 M87.5 89 l-11 6"/>' +
        '<path d="M118 86 v12 M112.5 89 l11 6 M123.5 89 l-11 6"/></g>';
    } else if (it.art === 'ocean') {
      s += '<rect x="60" y="78" width="80" height="28" rx="14" fill="' + t + '" opacity="0.35" stroke="' + t + '" stroke-width="3"/>' +
        '<path d="M82 88 q10 -8 20 0 q10 8 20 0" fill="none" stroke="#FFFFFF" stroke-width="2.6" opacity="0.75"/>' +
        '<path d="M60 88 H48 M140 88 H152" stroke="' + t + '" stroke-width="3.4"/>' +
        '<rect x="70" y="66" width="12" height="8" rx="3" fill="' + t + '" opacity="0.6"/>';
    } else if (it.art === 'shooting') {
      s += '<path d="' + starPath(82, 92, 14, 6) + '" fill="' + t + '" opacity="0.55"/>' +
        '<path d="' + starPath(118, 92, 14, 6) + '" fill="' + t + '" opacity="0.55"/>' +
        '<path d="M96 92 L104 92" stroke="' + t + '" stroke-width="2.6"/>' +
        '<g stroke="#FFF6D8" stroke-width="2.2" stroke-linecap="round" opacity="0.9">' +
        '<path d="M70 78 l-6 -6"/><path d="M66 86 l-7 -3"/></g>' +
        '<path d="' + starPath(76, 82, 3.4, 1.5) + '" fill="#FFF6D8"/>';
    }
    s += '</g>';
    return s;
  }

  /* ── 파스텔 일러스트 에셋 (1.5.0) ─────────────────────
   * 200×200 로컬 좌표계에 맞춰 정규화된 512px WebP. 좌표계는 기존 도형 캐릭터와
   * 같으므로(발끝 y=188, 머리 꼭대기 y≈36, 몸 중심 x=100) 의상·소품 SVG를
   * 캐릭터별 앵커로 변환해 그대로 얹습니다.
   *   eyes : [눈 중심 x, 눈 y, 눈 반간격]   (도형 캐릭터 기준 100, 92, 18)
   *   head : [머리 중심 x, 머리 꼭대기 y, 머리 폭]  (도형 기준 100, 39, 104)
   *   body : [몸 중심 x, 어깨 y, 몸 폭]     (도형 기준 100, 118, 84, 발끝 188)
   */
  var CHAR_ART = {
    rabbit: { eyes: [101.1, 113.6, 16.5], head: [101.1, 36, 74], body: [101, 130, 70] },
    cat: { eyes: [98.8, 86.1, 19.3], head: [98.8, 36, 102], body: [100, 130, 76] },
    dog: { eyes: [101.8, 80.6, 21.3], head: [101.8, 36, 104], body: [100, 130, 78] },
    bear: { eyes: [101.2, 84.8, 22.0], head: [101.2, 36, 112], body: [101, 130, 80] },
    fox: { eyes: [101.3, 91.6, 17.9], head: [101.3, 36, 100], body: [101, 132, 76] }
  };

  /* 이미지 주소: 화면은 상대 경로(캐시 재사용), 단일 파일(dist)·공유 카드는 data URI */
  function charArtSrc(id, embed) {
    var inline = ND.CHAR_IMAGES && ND.CHAR_IMAGES[id];
    if (inline && (embed || ND.CHAR_EMBED_ONLY)) return inline;
    return 'assets/characters/' + id + '.webp';
  }

  function artOf(ch) {
    return CHAR_ART[ch.id] || CHAR_ART.rabbit;
  }

  /* 도형 캐릭터 좌표 → 일러스트의 같은 부위로 옮기는 transform */
  function anchorTransform(kind, art) {
    if (kind === 'glasses') {
      var e = art.eyes;
      var sg = Math.min(e[2] / 18, 1);
      return 'translate(' + (e[0] - 100 * sg).toFixed(2) + ' ' + (e[1] - 92 * sg).toFixed(2) + ') scale(' + sg.toFixed(3) + ')';
    }
    if (kind === 'head') {
      var h = art.head;
      var sh = h[2] / 104;
      return 'translate(' + (h[0] - 100 * sh).toFixed(2) + ' ' + (h[1] - 39 * sh).toFixed(2) + ') scale(' + sh.toFixed(3) + ')';
    }
    var b = art.body;
    var sx = (b[2] / 84) * 0.92;
    var sy = (178 - b[1]) / 70;
    return 'translate(' + (b[0] - 100 * sx).toFixed(2) + ' ' + (b[1] - 118 * sy).toFixed(2) + ') scale(' + sx.toFixed(3) + ' ' + sy.toFixed(3) + ')';
  }

  function artImage(ch, embed) {
    var src = charArtSrc(ch.id, embed);
    /* style 속성으로도 픽셀 유지 — 공유 카드처럼 SVG를 직렬화해 그릴 때도 도트가 뭉개지지 않게 */
    return '<image class="char-art" x="0" y="0" width="200" height="200" preserveAspectRatio="none" ' +
      'style="image-rendering:pixelated" href="' + esc(src) + '"/>';
  }

  /* 눈 위에 얹는 눈꺼풀 (잠·위로 표정) — 눈 좌표는 CHAR_ART.eyes 기준 */
  function eyelidMarkup(ch, expression, art) {
    if (expression !== 'sleep' && expression !== 'comfort') return '';
    var e = art.eyes;
    var k = Math.min(e[2] / 18, 1);
    var r = 6.4 * k;
    var y = e[1];
    var fur = ch.colors.fur;
    var line = ch.colors.line;
    var s = '<g class="eyelids">';
    [e[0] - e[2], e[0] + e[2]].forEach(function (x) {
      s += '<ellipse cx="' + x.toFixed(2) + '" cy="' + y.toFixed(2) + '" rx="' + r.toFixed(2) +
        '" ry="' + (r * 0.95).toFixed(2) + '" fill="' + fur + '"/>';
      if (expression === 'sleep') {
        s += '<path d="M' + (x - r * 0.62).toFixed(2) + ' ' + (y + r * 0.1).toFixed(2) +
          ' Q' + x.toFixed(2) + ' ' + (y + r * 0.5).toFixed(2) + ' ' + (x + r * 0.62).toFixed(2) + ' ' + (y + r * 0.1).toFixed(2) +
          '" fill="none" stroke="' + line + '" stroke-width="' + (1.5 * k).toFixed(2) + '" stroke-linecap="round" opacity="0.85"/>';
      } else {
        s += '<path d="M' + (x - r * 0.6).toFixed(2) + ' ' + (y + r * 0.26).toFixed(2) +
          ' Q' + x.toFixed(2) + ' ' + (y - r * 0.16).toFixed(2) + ' ' + (x + r * 0.6).toFixed(2) + ' ' + (y + r * 0.26).toFixed(2) +
          '" fill="none" stroke="' + line + '" stroke-width="' + (1.5 * k).toFixed(2) + '" stroke-linecap="round" opacity="0.85"/>';
      }
    });
    s += '</g>';
    return s;
  }

  /* 표정은 그림 위에 얹는 작은 표정 모티프로 표현합니다 (얼굴은 일러스트 그대로) */
  function expressionMotif(ch, expression, art) {
    var e = art.eyes, h = art.head;
    var topY = h[1];
    var rightX = h[0] + h[2] * 0.42;
    var leftX = h[0] - h[2] * 0.42;
    var s = '';
    /* 바깥 g가 위치를 잡고, 안쪽 g가 CSS 애니메이션(transform)을 맡습니다.
     * (SVG에서 CSS transform은 transform 속성을 덮어쓰기 때문에 분리해야 합니다) */
    function heart(x, y, size, cls) {
      var k = size / 10;
      return '<g transform="translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') scale(' + k.toFixed(2) + ')">' +
        '<g class="' + cls + '">' +
        '<path d="M0 6 C-8 -2 -14 -2 -14 -7 C-14 -12 -8 -13 -4 -9 L0 -5 L4 -9 C8 -13 14 -12 14 -7 C14 -2 8 -2 0 6 Z" fill="#F08C9B" opacity="0.92"/>' +
        '</g></g>';
    }
    if (expression === 'happy' || expression === 'joy' || expression === 'celebrate') {
      s += heart(rightX + 8, topY - 8, 9, 'expr-heart expr-heart--1');
      if (expression !== 'happy') s += heart(leftX - 10, topY - 16, 7, 'expr-heart expr-heart--2');
    } else if (expression === 'comfort') {
      s += '<g class="expr-drop" transform="translate(' + (e[0] + e[2] + 6).toFixed(1) + ' ' + (e[1] - 4).toFixed(1) + ')">' +
        '<path d="M0 0 C4 6 7 10 7 13 A7 7 0 0 1 -7 13 C-7 10 -4 6 0 0 Z" fill="#9CC2DC" opacity="0.85"/>' +
        '<path d="M-2 11 a3 3 0 0 0 2 3" fill="none" stroke="#EAF5FB" stroke-width="1.6" stroke-linecap="round"/></g>';
      s += heart(leftX - 6, topY + 2, 7, 'expr-heart expr-heart--2');
    } else if (expression === 'sleep') {
      s += '<g class="expr-moon" fill="#F7D774" opacity="0.9">' +
        '<path d="M' + (h[0] + h[2] * 0.62).toFixed(1) + ' ' + (topY - 14).toFixed(1) + ' a9 9 0 1 0 8 12 a7 7 0 1 1 -8 -12 Z"/></g>';
    }
    return s;
  }

  /* ── 캐릭터 조립 ────────────────────────────────────── */
  var EXPR_BY_STATE = {
    idle: 'open', greet: 'happy', done: 'happy', celebrate: 'joy',
    comfort: 'comfort', rest: 'sleep', levelup: 'levelup', calm: 'calm'
  };

  function figure(ch, opts) {
    opts = opts || {};
    var expression = opts.expression || 'open';
    var pose = opts.pose || 'idle';
    var equipped = opts.equipped || {};
    var reduced = !!opts.reduced;
    var art = artOf(ch);

    var cls = 'nd-char pose-' + pose + (reduced ? ' is-static' : '');
    var s = '<g class="' + cls + '">';

    s += '<g class="char-breathe">';
    var accItem = equipped.accessory ? ND.itemById(equipped.accessory) : null;
    var backAnchor = (accItem && accItem.art === 'halo') ? 'head' : 'body';
    s += '<g class="acc-back" transform="' + anchorTransform(backAnchor, art) + '">' + accessoryMarkup(ch, equipped.accessory, 'back') + '</g>';
    s += '<g class="char-body-group">';
    s += artImage(ch, opts.embed);
    s += '<g class="outfit" transform="' + anchorTransform('body', art) + '">' + topMarkup(ch, equipped.top) + '</g>';
    s += '<g class="acc-front" transform="' + anchorTransform('body', art) + '">' + accessoryMarkup(ch, equipped.accessory, 'front') + '</g>';

    s += '<g class="head-group">';
    s += eyelidMarkup(ch, expression, art);
    s += '<g class="face" transform="' + anchorTransform('glasses', art) + '">' + glassesMarkup(ch, equipped.glasses) + '</g>';
    s += '<g class="headwear" transform="' + anchorTransform('head', art) + '">' + hatMarkup(ch, equipped.hat) + '</g>';
    if (opts.motif !== false) s += expressionMotif(ch, expression, art);
    s += '</g>';

    s += '</g></g>';

    if (pose === 'celebrate' || pose === 'levelup') {
      s += '<g class="sparkles" fill="#F7D774">' +
        '<g class="sp sp1"><path d="' + starPath(34, 62, 9, 3.8) + '"/></g>' +
        '<g class="sp sp2"><path d="' + starPath(168, 70, 11, 4.6) + '"/></g>' +
        '<g class="sp sp3"><path d="' + starPath(44, 128, 7, 3) + '"/></g>' +
        '<g class="sp sp4"><path d="' + starPath(160, 130, 8, 3.4) + '"/></g>' +
        '</g>';
    }
    if (pose === 'celebrate') {
      s += '<g class="confetti">' +
        '<rect class="cf cf1" x="46" y="40" width="6" height="10" rx="2" fill="#E8927C"/>' +
        '<rect class="cf cf2" x="150" y="34" width="6" height="10" rx="2" fill="#8FC7A4"/>' +
        '<rect class="cf cf3" x="120" y="20" width="6" height="10" rx="2" fill="#F7D774"/>' +
        '<circle class="cf cf4" cx="70" cy="24" r="3.4" fill="#9A8CD8"/>' +
        '<circle class="cf cf5" cx="168" cy="106" r="3.4" fill="#6BA3DA"/>' +
        '</g>';
    }
    if (pose === 'levelup') {
      s += '<g class="level-rings" fill="none" stroke="#F7D774">' +
        '<circle class="ring r1" cx="100" cy="110" r="60" stroke-width="3"/>' +
        '<circle class="ring r2" cx="100" cy="110" r="80" stroke-width="2"/>' +
        '</g>';
    }
    if (pose === 'rest') {
      s += '<g class="zzz" fill="#8FA6BE" font-family="inherit" font-weight="700">' +
        '<text class="z z1" x="146" y="60" font-size="16">z</text>' +
        '<text class="z z2" x="158" y="44" font-size="12">z</text>' +
        '</g>';
    }
    s += '</g>';
    return s;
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

  /* ── 방 배경/벽지/바닥 (1.6.0 코지 레트로 톤) ─────────── */
  var W = 320, H = 300, FLOOR_Y = 196;
  var INK = '#7A5540';        /* 코지 레트로 잉크 — 픽셀 캐릭터 외곽선과 같은 계열 */
  var INK_SOFT = '#A17F63';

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

  var BACKGROUNDS = {
    room: { wallTop: '#FAEDE0', wallBottom: '#F1D8C2', floor: '#E4C6A8', accent: '#F4C9B4' },
    blossom: { wallTop: '#FDEDF1', wallBottom: '#F9D9E1', floor: '#E7D2C2', accent: '#F3B6C4' },
    night: { wallTop: '#3B3A5E', wallBottom: '#2C2B49', floor: '#3F3A50', accent: '#6E6B9E' },
    forest: { wallTop: '#E9F1E2', wallBottom: '#D6E5CB', floor: '#C9D6B4', accent: '#9CBC9C' },
    beach: { wallTop: '#FDE6CD', wallBottom: '#F9CDB0', floor: '#F0DCBE', accent: '#F5B98F' },
    xmas: { wallTop: '#F8E6E7', wallBottom: '#F0D2D4', floor: '#E7CFC2', accent: '#C8485C' },
    sea: { wallTop: '#FDF2DE', wallBottom: '#FBE3C9', floor: '#F0DCBE', accent: '#3C9EB0' },
    autumn: { wallTop: '#FCEEDB', wallBottom: '#F6DEC4', floor: '#E2C9A8', accent: '#D08A4E' },
    cafe: { wallTop: '#F8EFE3', wallBottom: '#F0E1CE', floor: '#DCC4A8', accent: '#A97C5B' }
  };

  function bgOf(state) {
    var id = state.inventory.room.background || 'bg_room';
    var it = ND.itemById(id);
    return { id: id, art: it ? it.art : 'room', def: BACKGROUNDS[(it && it.art) || 'room'] || BACKGROUNDS.room };
  }

  function wallpaperLayer(state, uidp) {
    var id = state.inventory.room.wallpaper || 'wp_cream';
    var it = ND.itemById(id);
    var art = it ? it.art : 'cream';
    var tint = (it && it.tint) || '#F4D7C4';
    var s = '';
    if (art === 'dots') {
      var pid = uidp + 'dots';
      s += '<pattern id="' + pid + '" width="26" height="26" patternUnits="userSpaceOnUse">' +
        '<circle cx="7" cy="7" r="3" fill="' + tint + '" opacity="0.7"/>' +
        '<circle cx="20" cy="20" r="2.4" fill="' + tint + '" opacity="0.45"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + pid + ')"/>';
    } else if (art === 'stripe') {
      var psid = uidp + 'stripe';
      s += '<pattern id="' + psid + '" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(18)">' +
        '<rect x="0" y="0" width="11" height="22" fill="' + tint + '" opacity="0.5"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + psid + ')"/>';
    } else if (art === 'stars') {
      s += '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="#3C3B60" opacity="0.55"/>';
      var pts = [[30, 40], [76, 26], [120, 54], [168, 30], [214, 62], [262, 34], [292, 70], [52, 96], [140, 104], [240, 108], [96, 74], [282, 118]];
      for (var i = 0; i < pts.length; i++) {
        s += '<path d="' + starPath(pts[i][0], pts[i][1], 4 + (i % 3), 1.8) + '" fill="#FFF3D0" opacity="' + (0.55 + (i % 4) * 0.1).toFixed(2) + '"/>';
      }
    } else if (art === 'forest') {
      s += '<g opacity="0.5">';
      for (var x = 10; x < W; x += 42) {
        s += '<rect x="' + x + '" y="0" width="9" height="' + FLOOR_Y + '" fill="' + tint + '" opacity="0.55"/>' +
          '<path d="M' + (x + 4) + ' 40 q-20 -26 0 -44 q20 18 0 44 Z" fill="' + shade(tint, -14) + '" opacity="0.5"/>';
      }
      s += '</g>';
    } else if (art === 'petal') {
      var ppid = uidp + 'petal';
      s += '<linearGradient id="' + uidp + 'petalBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFF5F8"/><stop offset="100%" stop-color="#FDE7EE"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + uidp + 'petalBg)"/>' +
        '<pattern id="' + ppid + '" width="44" height="40" patternUnits="userSpaceOnUse">' +
        '<ellipse cx="12" cy="12" rx="5" ry="3.2" fill="' + tint + '" opacity="0.7" transform="rotate(-24 12 12)"/>' +
        '<ellipse cx="32" cy="28" rx="4" ry="2.6" fill="' + tint + '" opacity="0.5" transform="rotate(28 32 28)"/>' +
        '<circle cx="30" cy="8" r="1.6" fill="' + shade(tint, -18) + '" opacity="0.35"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + ppid + ')"/>';
    } else if (art === 'wave') {
      var wpid = uidp + 'wave';
      s += '<linearGradient id="' + uidp + 'waveBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F0FAFC"/><stop offset="100%" stop-color="#DDF1F6"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + uidp + 'waveBg)"/>' +
        '<pattern id="' + wpid + '" width="48" height="26" patternUnits="userSpaceOnUse">' +
        '<path d="M0 16 q12 -9 24 0 t24 0" fill="none" stroke="' + tint + '" stroke-width="2.6" opacity="0.6" stroke-linecap="round"/>' +
        '<path d="M0 6 q12 -7 24 0 t24 0" fill="none" stroke="' + shade(tint, 18) + '" stroke-width="1.8" opacity="0.45" stroke-linecap="round"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + wpid + ')"/>';
    } else if (art === 'maple') {
      var mpid = uidp + 'maple';
      s += '<linearGradient id="' + uidp + 'mapleBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FEF5E8"/><stop offset="100%" stop-color="#FAE6CE"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + uidp + 'mapleBg)"/>' +
        '<pattern id="' + mpid + '" width="52" height="46" patternUnits="userSpaceOnUse">' +
        '<path d="' + starPath(14, 14, 7, 3, 5) + '" fill="' + tint + '" opacity="0.6"/>' +
        '<path d="' + starPath(38, 32, 5.4, 2.4, 5) + '" fill="' + shade(tint, -16) + '" opacity="0.4"/>' +
        '<path d="M32 6 q4 3 2 7" fill="none" stroke="' + shade(tint, -10) + '" stroke-width="1.4" opacity="0.35"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + mpid + ')"/>';
    } else if (art === 'snow') {
      var spid = uidp + 'snow';
      s += '<linearGradient id="' + uidp + 'snowBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F7FBFF"/><stop offset="100%" stop-color="#E7F2FA"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + uidp + 'snowBg)"/>' +
        '<pattern id="' + spid + '" width="56" height="52" patternUnits="userSpaceOnUse">' +
        '<g stroke="' + tint + '" stroke-width="1.8" stroke-linecap="round" opacity="0.75">' +
        '<path d="M16 14v12M10.5 17l11 6M21.5 17l-11 6"/>' +
        '<path d="M42 34v8M38.5 36l7 4M45.5 36l-7 4"/></g>' +
        '<circle cx="34" cy="12" r="1.8" fill="' + tint + '" opacity="0.6"/>' +
        '<circle cx="8" cy="36" r="1.5" fill="' + tint + '" opacity="0.5"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + spid + ')"/>';
    } else if (art === 'cafe') {
      var cpid = uidp + 'cafe';
      s += '<linearGradient id="' + uidp + 'cafeBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF3E9"/><stop offset="100%" stop-color="#F3E3CE"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + uidp + 'cafeBg)"/>' +
        '<pattern id="' + cpid + '" width="46" height="22" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="46" height="10" fill="' + tint + '" opacity="0.22"/>' +
        '<rect x="0" y="11" width="46" height="10" fill="#FFFFFF" opacity="0.35"/>' +
        '<path d="M0 10.5H46" stroke="' + shade(tint, -10) + '" stroke-width="1" opacity="0.35"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + cpid + ')"/>';
    }
    return s;
  }

  function floorLayer(state, uidp) {
    var id = state.inventory.room.floor || 'fl_wood';
    var it = ND.itemById(id);
    var art = it ? it.art : 'wood';
    var tint = (it && it.tint) || '';
    var u = uidp || '';
    var fh = H - FLOOR_Y;
    var s = '';
    if (art === 'tile') {
      var pid = u + 'tile';
      s += '<linearGradient id="' + u + 'tileG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FAF4EC"/><stop offset="100%" stop-color="#EADBCB"/></linearGradient>' +
        '<pattern id="' + pid + '" width="40" height="26" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="20" height="13" fill="#EFE3D6" opacity="0.85"/>' +
        '<rect x="20" y="13" width="20" height="13" fill="#EFE3D6" opacity="0.85"/>' +
        '</pattern>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'tileG)"/>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + pid + ')"/>' +
        '<g fill="none" stroke="' + INK_SOFT + '" stroke-width="0.9" opacity="0.32">' +
        '<path d="M0 210 H320"/><path d="M0 223 H320"/><path d="M0 236 H320"/><path d="M0 249 H320"/><path d="M0 262 H320"/></g>';
    } else if (art === 'grass') {
      var gc = tint || '#B9D8A6';
      s += '<linearGradient id="' + u + 'grassG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(gc, 18) + '"/>' +
        '<stop offset="100%" stop-color="' + shade(gc, -14) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'grassG)"/>';
      s += '<g fill="none" stroke-linecap="round" opacity="0.8">';
      for (var x = 8; x < W; x += 17) {
        var gy = FLOOR_Y + 8 + (x % 5) * 3;
        s += '<path d="M' + x + ' ' + gy + ' q3 -9 6 0" stroke="' + shade(gc, -34) + '" stroke-width="2"/>' +
          '<path d="M' + (x + 4) + ' ' + (gy + 16) + ' q2 -7 5 0" stroke="' + shade(gc, -22) + '" stroke-width="1.6" opacity="0.7"/>';
      }
      s += '</g>';
      s += '<g stroke="none"><circle cx="46" cy="234" r="2.2" fill="#FFFFFF" opacity="0.85"/><circle cx="204" cy="252" r="2" fill="#FCE4EC" opacity="0.9"/><circle cx="140" cy="276" r="2.2" fill="#FFFFFF" opacity="0.8"/></g>';
    } else if (art === 'sand') {
      var sc = tint || '#EFD9B4';
      s += '<linearGradient id="' + u + 'sandG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(sc, 12) + '"/>' +
        '<stop offset="100%" stop-color="' + shade(sc, -10) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'sandG)"/>' +
        '<path d="M0 222 Q70 214 140 224 T320 220" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.4"/>' +
        '<path d="M0 260 Q90 252 170 262 T320 258" fill="none" stroke="' + shade(sc, -18) + '" stroke-width="2" opacity="0.35"/>' +
        '<g fill="' + shade(sc, -24) + '" opacity="0.75"><circle cx="40" cy="230" r="2"/><circle cx="96" cy="248" r="1.6"/><circle cx="150" cy="234" r="2"/><circle cx="220" cy="256" r="1.8"/><circle cx="280" cy="238" r="2"/></g>';
    } else if (art === 'marble') {
      var mc = tint || '#DCD6EE';
      s += '<linearGradient id="' + u + 'marbleG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(mc, 16) + '"/>' +
        '<stop offset="100%" stop-color="' + shade(mc, -16) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'marbleG)"/>' +
        '<g fill="none" stroke="#FFFFFF" stroke-width="2.2" opacity="0.65" stroke-linecap="round">' +
        '<path d="M0 232 Q80 216 160 240 T320 228"/><path d="M0 262 Q90 246 180 268 T320 256"/></g>' +
        '<g fill="#FFFFFF" stroke="none"><path d="' + starPath(70, 226, 3, 1.4) + '" opacity="0.8"/><path d="' + starPath(244, 250, 2.6, 1.2) + '" opacity="0.7"/></g>';
    } else if (art === 'snow') {
      var nc = tint || '#F4F9FD';
      s += '<linearGradient id="' + u + 'snowFloor" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFFFFF"/>' +
        '<stop offset="100%" stop-color="' + shade(nc, -12) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'snowFloor)"/>' +
        '<ellipse cx="80" cy="244" rx="52" ry="8" fill="#DCEAF5" opacity="0.55"/>' +
        '<ellipse cx="236" cy="268" rx="58" ry="9" fill="#DCEAF5" opacity="0.5"/>' +
        '<g fill="#FFFFFF" opacity="0.95" stroke="none">' +
        '<circle cx="44" cy="232" r="2.6"/><circle cx="120" cy="258" r="2.2"/><circle cx="196" cy="236" r="2.8"/><circle cx="282" cy="256" r="2.4"/></g>' +
        '<g fill="#C9DFEF" opacity="0.65" stroke="none">' +
        '<circle cx="66" cy="270" r="1.8"/><circle cx="160" cy="284" r="2"/><circle cx="244" cy="240" r="1.7"/></g>';
    } else if (art === 'cafe') {
      var cc = tint || '#D8BFA4';
      s += '<linearGradient id="' + u + 'cafeFloorG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF3E8"/><stop offset="100%" stop-color="' + shade(cc, -6) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'cafeFloorG)"/>' +
        '<pattern id="' + u + 'cafefloor" width="36" height="24" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="18" height="12" fill="' + cc + '" opacity="0.65"/>' +
        '<rect x="18" y="12" width="18" height="12" fill="' + cc + '" opacity="0.65"/>' +
        '</pattern>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'cafefloor)"/>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="#FFFFFF" opacity="0.08"/>';
    } else if (art === 'autumn') {
      var ac = tint || '#D5B98F';
      s += '<linearGradient id="' + u + 'autumnFloorG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(ac, 16) + '"/>' +
        '<stop offset="100%" stop-color="' + shade(ac, -14) + '"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'autumnFloorG)"/>' +
        '<path d="M0 226 Q80 218 160 228 T320 224" fill="none" stroke="#FFFFFF" stroke-width="2" opacity="0.28"/>';
      var leaves = [[44, 226, 0], [96, 252, 34], [148, 230, -18], [206, 256, 52], [262, 228, 12], [296, 262, -34], [70, 276, 20], [176, 282, -8]];
      for (var li = 0; li < leaves.length; li++) {
        var lf = leaves[li];
        s += '<path d="' + starPath(lf[0], lf[1], 5.4, 2.4, 5) + '" fill="' + (li % 2 ? '#D08A52' : '#E0AC6C') + '" stroke="#B06E3C" stroke-width="0.7" opacity="0.75" transform="rotate(' + lf[2] + ' ' + lf[0] + ' ' + lf[1] + ')"/>';
      }
    } else {
      /* 기본 원목 바닥 — 판자마다 옅은 수채화 톤 차이 + 손그림 결 */
      s += '<linearGradient id="' + u + 'woodFloor" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F4DEC2"/>' +
        '<stop offset="55%" stop-color="#E9D0B0"/>' +
        '<stop offset="100%" stop-color="#DBBB97"/></linearGradient>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + fh + '" fill="url(#' + u + 'woodFloor)"/>';
      var rowsY = [FLOOR_Y, FLOOR_Y + 21, FLOOR_Y + 42, FLOOR_Y + 63, H];
      for (var r = 0; r < rowsY.length - 1; r++) {
        if (r % 2 === 0) {
          s += '<rect x="0" y="' + rowsY[r] + '" width="' + W + '" height="' + (rowsY[r + 1] - rowsY[r]) + '" fill="#FFFFFF" opacity="0.10"/>';
        }
      }
      s += '<g fill="none" stroke="#C5A07A" stroke-width="1.5" stroke-linecap="round" opacity="0.55">';
      for (var y = FLOOR_Y + 21; y < H; y += 21) {
        s += '<path d="M0 ' + y + ' Q80 ' + (y - 1.6) + ' 160 ' + y + ' T320 ' + (y + 0.8) + '"/>';
      }
      s += '</g>';
      s += '<g fill="none" stroke="#C5A07A" stroke-width="1.2" opacity="0.4">' +
        '<path d="M58 ' + (FLOOR_Y + 21) + ' V' + (FLOOR_Y + 42) + '"/><path d="M228 ' + (FLOOR_Y + 21) + ' V' + (FLOOR_Y + 42) + '"/>' +
        '<path d="M122 ' + (FLOOR_Y + 42) + ' V' + (FLOOR_Y + 63) + '"/><path d="M286 ' + (FLOOR_Y + 42) + ' V' + (FLOOR_Y + 63) + '"/>' +
        '<path d="M72 ' + (FLOOR_Y + 63) + ' V' + H + '"/><path d="M196 ' + (FLOOR_Y + 63) + ' V' + H + '"/></g>';
      /* 조명·창가 반사광 — 바닥 중앙이 은은하게 밝음 */
      s += '<ellipse cx="160" cy="242" rx="118" ry="34" fill="#FFFFFF" opacity="0.16" pointer-events="none"/>';
    }
    return s;
  }

  function backgroundElements(bg, uidp) {
    var u = uidp || '';
    var s = '';
    if (bg.art === 'blossom') {
      /* 벚꽃 가지 (왼쪽 위) */
      s += '<g fill="none" stroke="#9C765E" stroke-width="3" stroke-linecap="round">' +
        '<path d="M-4 36 Q34 28 64 46 Q88 60 116 54"/>' +
        '<path d="M34 32 Q46 18 66 16"/>' +
        '<path d="M78 50 Q88 36 104 34"/></g>' +
        '<g fill="#F9C3CF" stroke="#C97F90" stroke-width="0.9">' +
        '<circle cx="20" cy="28" r="6"/><circle cx="58" cy="18" r="5.4"/><circle cx="66" cy="16" r="4.4"/>' +
        '<circle cx="96" cy="34" r="5.6"/><circle cx="114" cy="54" r="5"/><circle cx="84" cy="50" r="4.6"/></g>' +
        '<g fill="#FFF0F4"><circle cx="18" cy="26" r="2"/><circle cx="56" cy="16" r="1.8"/><circle cx="94" cy="32" r="1.8"/><circle cx="112" cy="52" r="1.6"/></g>' +
        '<g class="petals" fill="#F7C0CE" opacity="0.92">';
      var pts = [[36, 76], [84, 92], [140, 48], [196, 70], [250, 42], [292, 76], [56, 130], [176, 112], [268, 132], [110, 150]];
      for (var i = 0; i < pts.length; i++) {
        s += '<ellipse cx="' + pts[i][0] + '" cy="' + pts[i][1] + '" rx="4.6" ry="3" transform="rotate(' + (i * 37) + ' ' + pts[i][0] + ' ' + pts[i][1] + ')"/>';
      }
      s += '</g>';
      /* 부드러운 분홍 언덕 */
      s += '<linearGradient id="' + u + 'blossomHill" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FCE6EC" stop-opacity="0.85"/>' +
        '<stop offset="100%" stop-color="#F3CDD7" stop-opacity="0.85"/></linearGradient>' +
        '<path d="M0 150 Q40 120 84 148 Q120 172 160 146 Q206 116 248 148 Q286 172 320 150 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'blossomHill)"/>' +
        '<g fill="none" stroke="#A9CDA0" stroke-width="2" stroke-linecap="round" opacity="0.8">' +
        '<path d="M28 190 q2 -8 5 -10"/><path d="M34 190 q0 -7 -2 -11"/>' +
        '<path d="M274 188 q2 -8 5 -10"/><path d="M280 188 q0 -7 -2 -11"/></g>';
    } else if (bg.art === 'night') {
      s += '<radialGradient id="' + u + 'moonGlow" cx="50%" cy="50%" r="50%">' +
        '<stop offset="0%" stop-color="#FFF2C4" stop-opacity="0.55"/>' +
        '<stop offset="100%" stop-color="#FFF2C4" stop-opacity="0"/></radialGradient>' +
        '<circle cx="256" cy="52" r="58" fill="url(#' + u + 'moonGlow)" pointer-events="none"/>' +
        '<path d="M264 30 A23 23 0 1 0 264 74 A18 18 0 1 1 264 30 Z" fill="url(#' + u + 'goldLight)"/>' +
        '<g fill="#FFF6D8" stroke="none">';
      for (var j = 0; j < 18; j++) {
        var sx = (j * 53) % 310 + 6, sy = (j * 37) % 142 + 8;
        s += '<circle cx="' + sx + '" cy="' + sy + '" r="' + (1 + (j % 3) * 0.6) + '" opacity="' + (0.55 + (j % 4) * 0.12).toFixed(2) + '"/>';
      }
      s += '</g>' +
        '<linearGradient id="' + u + 'nightHill" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#4C4A72"/><stop offset="100%" stop-color="#33314F"/></linearGradient>' +
        '<path d="M0 166 Q56 138 112 162 Q170 186 226 158 Q272 136 320 160 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'nightHill)" opacity="0.9"/>';
    } else if (bg.art === 'forest') {
      s += '<linearGradient id="' + u + 'pineG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#B9D6AC"/><stop offset="100%" stop-color="#8FB58A"/></linearGradient>' +
        '<g stroke="' + INK + '" stroke-width="1.2" stroke-linejoin="round">' +
        '<path d="M20 150 L50 58 L80 150 Z" fill="url(#' + u + 'pineG)"/>' +
        '<path d="M250 150 L282 64 L314 150 Z" fill="url(#' + u + 'pineG)"/>' +
        '<path d="M100 150 L120 94 L140 150 Z" fill="#A9CB9C"/></g>' +
        '<linearGradient id="' + u + 'forestGround" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#E0EDD2"/><stop offset="100%" stop-color="#C9DDBB"/></linearGradient>' +
        '<path d="M0 150 Q80 142 160 148 T320 146 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'forestGround)"/>' +
        '<g fill="none" stroke="#94B98C" stroke-width="2" stroke-linecap="round" opacity="0.8">' +
        '<path d="M44 190 q2 -9 6 -12"/><path d="M50 190 q0 -8 -2 -12"/>' +
        '<path d="M278 188 q2 -9 6 -12"/><path d="M284 188 q0 -8 -2 -12"/></g>';
    } else if (bg.art === 'beach') {
      s += '<radialGradient id="' + u + 'sunGlow" cx="50%" cy="50%" r="50%">' +
        '<stop offset="0%" stop-color="#FFE4B4" stop-opacity="0.75"/>' +
        '<stop offset="100%" stop-color="#FFE4B4" stop-opacity="0"/></radialGradient>' +
        '<circle cx="248" cy="88" r="54" fill="url(#' + u + 'sunGlow)" pointer-events="none"/>' +
        '<circle cx="248" cy="88" r="28" fill="url(#' + u + 'gold)" stroke="#E3A85C" stroke-width="1.2"/>' +
        '<linearGradient id="' + u + 'seaBand" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#A9D8E4"/><stop offset="100%" stop-color="#7FC0D2"/></linearGradient>' +
        '<path d="M0 150 Q60 138 120 150 T240 148 T320 152 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'seaBand)" opacity="0.9"/>' +
        '<path d="M0 162 Q50 156 100 162 T200 160 T320 164" fill="none" stroke="#FFFFFF" stroke-width="2.2" opacity="0.75" stroke-linecap="round"/>' +
        '<g fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity="0.75">' +
        '<path d="M38 138 q8 -5 16 0"/><path d="M96 130 q8 -5 16 0"/><path d="M180 140 q8 -5 16 0"/></g>';
    } else if (bg.art === 'xmas') {
      /* 창밖 눈풍경 */
      s += '<linearGradient id="' + u + 'xmasGlass" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#D7E9F7"/><stop offset="100%" stop-color="#F2F8FD"/></linearGradient>' +
        '<rect x="178" y="26" width="124" height="96" rx="10" fill="url(#' + u + 'xmasGlass)"/>' +
        '<path d="M178 104 Q210 92 240 104 T302 100 V122 H178 Z" fill="#FFFFFF" opacity="0.92"/>' +
        '<g fill="#FFFFFF"><circle cx="198" cy="48" r="2"/><circle cx="220" cy="60" r="1.6"/><circle cx="268" cy="46" r="2.2"/><circle cx="286" cy="64" r="1.7"/><circle cx="254" cy="88" r="1.6"/></g>' +
        '<g stroke="#B7CFDF" stroke-width="1.2" opacity="0.8"><path d="M208 86 v6M205 89 h6M205 92 l6-6M211 89 l-6-6"/></g>' +
        '<rect x="178" y="26" width="124" height="96" rx="10" fill="none" stroke="' + INK + '" stroke-width="4.6"/>' +
        '<rect x="182" y="30" width="116" height="88" rx="7" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.5"/>' +
        '<path d="M240 27 V121 M179 74 H301" fill="none" stroke="' + INK + '" stroke-width="3" opacity="0.8"/>' +
        /* 가랜드 전구 */
        '<path d="M0 18 Q80 54 160 18 T320 18" fill="none" stroke="#7BA07E" stroke-width="2.4" opacity="0.9"/>' +
        '<g fill="url(#' + u + 'gold)" stroke="#C99A52" stroke-width="0.9"><circle cx="40" cy="37" r="3.6"/><circle cx="88" cy="44" r="3.2"/><circle cx="128" cy="38" r="3.4"/><circle cx="196" cy="38" r="3.2"/><circle cx="240" cy="44" r="3.4"/><circle cx="286" cy="38" r="3.2"/></g>' +
        '<g fill="url(#' + u + 'red)" stroke="#A63C4E" stroke-width="0.9"><circle cx="64" cy="43" r="3.4"/><circle cx="112" cy="42" r="3.2"/><circle cx="172" cy="40" r="3.4"/><circle cx="218" cy="41" r="3"/><circle cx="264" cy="42" r="3.2"/></g>';
    } else if (bg.art === 'sea') {
      s += '<radialGradient id="' + u + 'seaSun" cx="50%" cy="50%" r="50%">' +
        '<stop offset="0%" stop-color="#FFE3AE" stop-opacity="0.8"/>' +
        '<stop offset="100%" stop-color="#FFE3AE" stop-opacity="0"/></radialGradient>' +
        '<circle cx="252" cy="72" r="52" fill="url(#' + u + 'seaSun)" pointer-events="none"/>' +
        '<circle cx="252" cy="72" r="24" fill="url(#' + u + 'gold)" stroke="#E3B25C" stroke-width="1.2"/>' +
        '<linearGradient id="' + u + 'seaDeep" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#8FD0DE"/><stop offset="100%" stop-color="#5FAFC2"/></linearGradient>' +
        '<path d="M0 138 Q40 130 80 138 T160 136 T240 140 T320 134 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'seaDeep)" opacity="0.88"/>' +
        '<path d="M0 152 Q50 146 100 152 T200 150 T320 154 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="#5FAFC2" opacity="0.5"/>' +
        '<path d="M0 146 Q50 140 100 146 T200 144 T320 148" fill="none" stroke="#FFFFFF" stroke-width="1.8" opacity="0.7" stroke-linecap="round"/>' +
        '<g fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" opacity="0.8">' +
        '<path d="M24 128 q8 -5 16 0"/><path d="M96 120 q8 -5 16 0"/><path d="M170 130 q8 -5 16 0"/></g>' +
        '<g fill="#FFFFFF" opacity="0.85"><circle cx="60" cy="46" r="3.4"/><circle cx="88" cy="52" r="2.6"/><circle cx="104" cy="44" r="2"/></g>';
    } else if (bg.art === 'autumn') {
      s += '<linearGradient id="' + u + 'mapleTree" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F0BE7C"/><stop offset="100%" stop-color="#D98D50"/></linearGradient>' +
        '<g stroke="' + INK + '" stroke-width="1.2" stroke-linejoin="round">' +
        '<rect x="134" y="104" width="7" height="' + (FLOOR_Y - 104) + '" fill="#A97F5A"/>' +
        '<circle cx="137" cy="92" r="24" fill="url(#' + u + 'mapleTree)"/><circle cx="120" cy="104" r="17" fill="#D3874C"/><circle cx="156" cy="104" r="16" fill="#E8B26A"/>' +
        '<rect x="262" y="110" width="6" height="' + (FLOOR_Y - 110) + '" fill="#A97F5A"/>' +
        '<circle cx="264" cy="100" r="21" fill="url(#' + u + 'mapleTree)"/><circle cx="282" cy="112" r="15" fill="#E2A75F"/></g>' +
        '<g fill="#D08A4E" opacity="0.75" stroke="#B06E3C" stroke-width="0.8"><path d="' + starPath(84, 56, 6, 2.6, 5) + '"/><path d="' + starPath(196, 40, 5, 2.2, 5) + '"/><path d="' + starPath(170, 78, 4.4, 2, 5) + '"/><path d="' + starPath(246, 148, 4.8, 2.1, 5) + '"/></g>' +
        '<linearGradient id="' + u + 'autumnHill" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F4DCC0"/><stop offset="100%" stop-color="#E4C49A"/></linearGradient>' +
        '<path d="M0 150 Q60 142 120 150 T240 148 T320 152 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'autumnHill)"/>';
    } else if (bg.art === 'cafe') {
      /* 창문 (오른쪽) */
      s += '<linearGradient id="' + u + 'cafeGlass" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#DCEBF5"/><stop offset="100%" stop-color="#F4FAFE"/></linearGradient>' +
        '<rect x="182" y="36" width="120" height="80" rx="8" fill="url(#' + u + 'cafeGlass)"/>' +
        '<path d="M182 104 Q210 94 242 104 T302 100 V116 H182 Z" fill="#FFFFFF" opacity="0.6"/>' +
        '<path d="M190 112 h14 l-2 6 h-10 Z" fill="#FFF7EE"/><path d="M206 112 h12 l-2 6 h-8 Z" fill="#FFF7EE"/>' +
        '<rect x="182" y="36" width="120" height="80" rx="8" fill="none" stroke="' + INK + '" stroke-width="4.4"/>' +
        '<rect x="186" y="40" width="112" height="72" rx="5" fill="none" stroke="#FFFFFF" stroke-width="1.3" opacity="0.45"/>' +
        '<path d="M242 37 V115 M183 78 H301" fill="none" stroke="' + INK + '" stroke-width="2.8" opacity="0.8"/>' +
        /* 펜던트 조명 */
        '<g><path d="M104 0 V6" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
        '<path d="M92 6 H116 L124 24 H84 Z" fill="url(#' + u + 'clay)"/>' +
        '<circle cx="104" cy="28" r="4" fill="#FFF3C9"/><circle cx="104" cy="28" r="14" fill="url(#' + u + 'glow)"/>' +
        '<path d="M150 0 V16" fill="none" stroke="' + INK + '" stroke-width="2"/>' +
        '<path d="M138 16 H162 L170 34 H130 Z" fill="url(#' + u + 'clay)"/>' +
        '<circle cx="150" cy="38" r="4" fill="#FFF3C9"/><circle cx="150" cy="38" r="14" fill="url(#' + u + 'glow)"/>' +
        '</g>' +
        '<linearGradient id="' + u + 'cafeBand" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F7ECDC" stop-opacity="0.8"/><stop offset="100%" stop-color="#EBD9C2" stop-opacity="0.8"/></linearGradient>' +
        '<path d="M0 150 Q60 142 120 150 T240 148 T320 152 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="url(#' + u + 'cafeBand)"/>';
    } else {
      /* 기본 방 — 크림 웨인스코팅(벽 하단 패널) */
      s += '<linearGradient id="' + u + 'wains" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFF9F0" stop-opacity="0.85"/>' +
        '<stop offset="100%" stop-color="#F4E1CB" stop-opacity="0.7"/></linearGradient>' +
        '<rect x="0" y="136" width="' + W + '" height="' + (FLOOR_Y - 136) + '" fill="url(#' + u + 'wains)"/>' +
        '<g stroke="#CFAE8E" stroke-width="1" opacity="0.5" fill="none">' +
        '<path d="M22 142 V190"/><path d="M78 142 V190"/><path d="M134 142 V190"/><path d="M186 142 V190"/><path d="M242 142 V190"/><path d="M298 142 V190"/></g>' +
        '<rect x="0" y="130" width="' + W + '" height="8" fill="url(#' + u + 'woodPale)" stroke="' + INK + '" stroke-width="1.3"/>' +
        '<path d="M0 138 H' + W + '" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.55"/>';
    }
    return s;
  }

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

  /* ── 방 전체 장면 ──────────────────────────────────── */
  function roomSvg(state, opts) {
    opts = opts || {};
    var u = uid('nd') + '_';
    var bg = bgOf(state);
    var room = state.inventory.room;
    var ch = ND.characterById(state.profile.characterId);
    var pose = opts.pose || 'idle';
    var expression = opts.expression || 'open';
    var def = bg.def;
    var isNight = bg.art === 'night';
    var s = '<svg class="room-svg' + (isNight ? ' room-night' : '') + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="캐릭터의 방">';

    s += pastelDefs(u);
    s += '<linearGradient id="' + u + 'wall" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.wallTop + '"/>' +
      '<stop offset="100%" stop-color="' + def.wallBottom + '"/></linearGradient>' +
      '<linearGradient id="' + u + 'floor" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.floor + '"/>' +
      '<stop offset="100%" stop-color="' + shade(def.floor, -12) + '"/></linearGradient>' +
      '<radialGradient id="' + u + 'wash" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="' + def.accent + '" stop-opacity="' + (isNight ? '0.34' : '0.30') + '"/>' +
      '<stop offset="60%" stop-color="' + def.accent + '" stop-opacity="0.10"/>' +
      '<stop offset="100%" stop-color="' + def.accent + '" stop-opacity="0"/></radialGradient>' +
      '<linearGradient id="' + u + 'base" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + shade(def.floor, 26) + '"/>' +
      '<stop offset="100%" stop-color="' + shade(def.floor, -4) + '"/></linearGradient>';

    s += '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'wall)"/>';
    /* 수채화 물감 번짐 — 벽 곳곳에 은은한 색 번짐 */
    s += '<g pointer-events="none">' +
      '<ellipse cx="52" cy="72" rx="112" ry="92" fill="url(#' + u + 'wash)" opacity="0.8"/>' +
      '<ellipse cx="272" cy="132" rx="104" ry="84" fill="url(#' + u + 'wash)" opacity="0.55"/>' +
      '<ellipse cx="160" cy="190" rx="180" ry="66" fill="url(#' + u + 'wash)" opacity="0.4"/>' +
      '</g>';
    s += wallpaperLayer(state, u);
    s += backgroundElements(bg, u);
    /* 바닥 */
    s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="url(#' + u + 'floor)"/>';
    s += floorLayer(state, u);
    /* 벽-바닥 경계 몰딩 + 얇은 그림자 */
    s += '<rect x="0" y="' + (FLOOR_Y - 6) + '" width="' + W + '" height="9" rx="2" fill="url(#' + u + 'base)" stroke="' + INK + '" stroke-width="1.3"/>' +
      '<path d="M0 ' + (FLOOR_Y - 4) + ' H' + W + '" fill="none" stroke="#FFFFFF" stroke-width="1.4" opacity="0.45"/>' +
      '<rect x="0" y="' + (FLOOR_Y + 3) + '" width="' + W + '" height="5" fill="#5A3E2C" opacity="0.12" pointer-events="none"/>';

    /* 가구: interactive면 탭 반응용 그룹으로 감쌈 */
    var HIT_BOX = {
      bed: [4, 192, 116, 70], desk: [228, 188, 88, 30], chair: [240, 216, 48, 48],
      light: [128, 2, 64, 32], decorA: [18, 42, 72, 56], decorB: [4, 226, 84, 68]
    };
    function furniHit(slot) {
      var itemId = room[slot];
      var inner = furnitureMarkup(slot, itemId, u);
      if (!opts.interactive || !itemId) return inner;
      var item = ND.itemById(itemId);
      var slotInfo = null;
      for (var si = 0; si < ND.ROOM_SLOTS.length; si++) if (ND.ROOM_SLOTS[si].id === slot) slotInfo = ND.ROOM_SLOTS[si];
      var label = item ? item.name : (slotInfo ? slotInfo.label : slot);
      var box = HIT_BOX[slot];
      var area = box ? '<rect class="furni-hit__area" x="' + box[0] + '" y="' + box[1] + '" width="' + box[2] + '" height="' + box[3] + '" fill="none" pointer-events="all"/>' : '';
      return '<g class="furni-hit" data-act="furniture-tap" data-slot="' + slot + '" role="button" tabindex="0" aria-label="' + esc(label) + ' 만져보기">' + area + inner + '</g>';
    }
    s += furniHit('light');
    s += furniHit('decorA');
    s += furniHit('bed');
    s += furniHit('desk');
    s += furniHit('chair');
    s += furniHit('decorB');

    /* 수채화 종이 질감 — 방·가구 전체에 은은한 종이 결 (터치 방해 없음) */
    s += '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'paper)" pointer-events="none"/>';
    /* 조명 아래 따뜻한 빛 번짐 + 바닥 반사 */
    s += '<ellipse cx="160" cy="52" rx="132" ry="104" fill="url(#' + u + 'glow)" opacity="' + (isNight ? '0.28' : '0.65') + '" pointer-events="none"/>' +
      '<ellipse cx="160" cy="262" rx="96" ry="26" fill="#FFFFFF" opacity="' + (isNight ? '0.03' : '0.10') + '" pointer-events="none"/>';

    /* 캐릭터 */
    var scale = opts.scale || 0.88;
    var feetY = 266;
    var tx = 160 - 100 * scale;
    var ty = feetY - 188 * scale;
    s += '<ellipse cx="160" cy="' + (feetY - 1) + '" rx="' + (52 * scale) + '" ry="' + (13 * scale) + '" fill="url(#' + u + 'shadow)"/>';
    var charGroup = '<g class="char-wrap" transform="translate(' + tx.toFixed(2) + ',' + ty.toFixed(2) + ') scale(' + scale + ')">' +
      figure(ch, {
        expression: expression,
        pose: pose,
        equipped: state.inventory.equipped,
        reduced: opts.reduced
      }) +
      '</g>';
    if (opts.interactive) {
      /* 1.6.0: 그림(image)은 pointer-events:none 이라 그룹만으로는 터치가 잡히지 않는다.
       * 캐릭터 몸통을 덮는 투명 히트 영역을 둠 — 가구 히트(침대·책상 y≥188)와 겹치지 않게 발끝 위까지만. */
      charGroup = '<g class="char-hit" data-act="char-pat" role="button" tabindex="0" aria-label="' + esc(state.profile.characterName || ch.defaultName) + ' 쓰다듬기">' +
        '<rect class="char-hit__area" x="62" y="36" width="106" height="154" fill="none" pointer-events="all"/>' +
        charGroup + '</g>';
    }
    s += charGroup;

    s += '</svg>';
    return s;
  }

  /* ── 인물 단독 (선택 카드, 아바타) ──────────────────── */
  function portraitSvg(characterId, opts) {
    opts = opts || {};
    var ch = ND.characterById(characterId);
    var u = uid('pt') + '_';
    var bgFrom = opts.bgFrom || '#FFF6EC';
    var bgTo = opts.bgTo || '#FDE7DB';
    var s = '<svg class="portrait-svg" viewBox="0 0 200 210" role="img" aria-label="' + esc(ch.species) + ' 캐릭터">';
    if (!opts.flat) {
      s += '<defs><linearGradient id="' + u + 'bg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + bgFrom + '"/><stop offset="100%" stop-color="' + bgTo + '"/>' +
        '</linearGradient></defs>';
      s += '<rect x="0" y="0" width="200" height="210" fill="url(#' + u + 'bg)"/>';
      s += '<defs><radialGradient id="' + u + 'shd" cx="50%" cy="50%" r="50%">' +
        '<stop offset="0%" stop-color="#6B4B38" stop-opacity="0.14"/>' +
        '<stop offset="62%" stop-color="#6B4B38" stop-opacity="0.06"/>' +
        '<stop offset="100%" stop-color="#6B4B38" stop-opacity="0"/>' +
        '</radialGradient></defs>';
      s += '<ellipse cx="100" cy="187" rx="52" ry="13" fill="url(#' + u + 'shd)"/>';
    } else {
      s += '<ellipse cx="100" cy="187" rx="48" ry="11" fill="#6B4B38" opacity="0.09"/>';
    }
    s += figure(ch, {
      expression: opts.expression || 'open',
      pose: opts.pose || 'idle',
      equipped: opts.equipped || {},
      reduced: opts.reduced,
      embed: opts.embed,
      motif: opts.motif
    });
    s += '</svg>';
    return s;
  }

  /* ── 상점 미리보기 ─────────────────────────────────── */
  function itemPreview(item, state) {
    if (!item) return '';
    var u = uid('pv') + '_';
    var ch = state ? ND.characterById(state.profile.characterId) : ND.CHARACTERS[0];
    var s = '';
    if (item.cat === 'hat' || item.cat === 'glasses') {
      var eq = {};
      eq[item.slot] = item.id;
      s = '<svg viewBox="32 4 136 168" role="img" aria-label="' + esc(item.name) + '">' +
        figure(ch, { expression: 'open', equipped: eq }) + '</svg>';
    } else if (item.cat === 'top' || item.cat === 'accessory') {
      var eq2 = {};
      eq2[item.slot] = item.id;
      s = '<svg viewBox="30 10 140 186" role="img" aria-label="' + esc(item.name) + '">' + figure(ch, { expression: 'open', equipped: eq2 }) + '</svg>';
    } else if (item.cat === 'furniture') {
      var slot = item.slot;
      var box = { bed: [0, 190, 120, 80], desk: [230, 190, 90, 80], chair: [235, 195, 70, 80], light: [130, 0, 60, 70], decorA: [20, 40, 70, 70], decorB: [6, 228, 80, 66] };
      var b = box[slot] || [0, 0, 320, 300];
      var pb = { bed: ['#FFF4EC', '#F7E0D2'], desk: ['#F2F8FE', '#DCEAF7'], chair: ['#FFF5ED', '#F7E1D3'], light: ['#FFFAEC', '#FBEBC9'], decorA: ['#F5FAF1', '#E0EDDB'], decorB: ['#FFF6EF', '#F8E3D5'] }[slot] || ['#FFF6EC', '#F8E3D3'];
      s = '<svg viewBox="' + b.join(' ') + '" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'pvbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + pb[0] + '"/><stop offset="100%" stop-color="' + pb[1] + '"/></linearGradient>' +
        '<rect x="' + b[0] + '" y="' + b[1] + '" width="' + b[2] + '" height="' + b[3] + '" rx="14" fill="url(#' + u + 'pvbg)"/>' +
        '<ellipse cx="' + (b[0] + b[2] * 0.5) + '" cy="' + (b[1] + b[3] * 0.74) + '" rx="' + (b[2] * 0.42) + '" ry="' + (b[3] * 0.2) + '" fill="url(#' + u + 'sheen)" opacity="0.45"/>' +
        furnitureMarkup(slot, item.id, u) + '</svg>';
    } else if (item.cat === 'wallpaper') {
      var fake = { inventory: { room: { wallpaper: item.id, floor: 'fl_wood', background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 0 120 90" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'wpbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFF8F0"/><stop offset="100%" stop-color="#F7E4D2"/></linearGradient>' +
        '<rect x="0" y="0" width="120" height="90" fill="url(#' + u + 'wpbg)"/>' + wallpaperLayer(fake, u) + '</svg>';
    } else if (item.cat === 'floor') {
      var fake2 = { inventory: { room: { wallpaper: 'wp_cream', floor: item.id, background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 130 320 110" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'flbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF0E3"/><stop offset="100%" stop-color="#F3E1CE"/></linearGradient>' +
        '<rect x="0" y="0" width="320" height="300" fill="url(#' + u + 'flbg)"/>' + floorLayer(fake2, u) + '</svg>';
    } else if (item.cat === 'background') {
      var fake3 = { inventory: { room: { wallpaper: 'wp_cream', floor: 'fl_wood', background: item.id } }, profile: { characterId: ch.id } };
      var bgd = bgOf(fake3);
      s = '<svg viewBox="0 0 320 196" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'bgbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + bgd.def.wallTop + '"/><stop offset="100%" stop-color="' + bgd.def.wallBottom + '"/></linearGradient>' +
        '<rect x="0" y="0" width="320" height="196" fill="url(#' + u + 'bgbg)"/>' +
        wallpaperLayer(fake3, u) + backgroundElements(bgd, u) + '</svg>';
    } else if (item.cat === 'theme') {
      var pal = ND.PALETTES[item.themeId];
      s = '<svg viewBox="0 0 80 80" role="img" aria-label="' + esc(item.name) + '">' +
        '<circle cx="40" cy="40" r="34" fill="' + pal.light.soft + '"/>' +
        '<circle cx="40" cy="40" r="20" fill="' + pal.light.brand + '"/>' +
        '<circle cx="34" cy="34" r="6" fill="#FFFFFF" opacity="0.65"/></svg>';
    }
    return s;
  }

  /* ── 방 테마 세트 미리보기 ──────────────────────────── */
  function roomSetPreview(set) {
    if (!set || !set.items) return '';
    var fake = {
      profile: { characterId: 'rabbit' },
      inventory: {
        room: {
          background: set.items.background || 'bg_room',
          wallpaper: set.items.wallpaper || 'wp_cream',
          floor: set.items.floor || 'fl_wood',
          light: null,
          decorA: set.items.decorA || null,
          bed: null,
          desk: null,
          chair: null,
          decorB: null
        },
        equipped: {}
      }
    };
    return roomSvg(fake, { scale: 0.52, expression: 'happy' });
  }

  /* 공유 카드는 SVG를 이미지로 구워 캔버스에 그리기 때문에, 그 안에서는
   * 상대 경로 이미지를 읽지 못합니다. 미리 data URI로 받아 둡니다. */
  var imgPromise = null;
  function ensureCharImages() {
    if (imgPromise) return imgPromise;
    var list = []
    for (var i = 0; i < ND.CHARACTERS.length; i++) list.push(ND.CHARACTERS[i].id);
    var jobs = [];
    for (var j = 0; j < list.length; j++) {
      (function (id) {
        if (ND.CHAR_IMAGES && ND.CHAR_IMAGES[id]) return;
        jobs.push(fetch('assets/characters/' + id + '.webp').then(function (r) {
          if (!r.ok) throw new Error('char art ' + id);
          return r.blob();
        }).then(function (blob) {
          return new Promise(function (resolve) {
            var fr = new FileReader();
            fr.onload = function () {
              ND.CHAR_IMAGES = ND.CHAR_IMAGES || {};
              ND.CHAR_IMAGES[id] = String(fr.result);
              resolve(true);
            };
            fr.onerror = function () { resolve(false); };
            fr.readAsDataURL(blob);
          });
        }).catch(function () { return false; }));
      })(list[j]);
    }
    imgPromise = Promise.all(jobs).then(function () { return true; });
    return imgPromise;
  }

  /* ── 화면용 헬퍼 ───────────────────────────────────── */
  ND.Art = {
    figure: figure,
    roomSvg: roomSvg,
    roomSetPreview: roomSetPreview,
    portraitSvg: portraitSvg,
    itemPreview: itemPreview,
    charArtSrc: charArtSrc,
    ensureCharImages: ensureCharImages,
    charArt: CHAR_ART,
    shade: shade,
    starPath: starPath,
    escape: esc,
    expressionFromMood: function (mood) {
      if (!mood) return 'idle';
      if (mood <= 2) return 'comfort';
      if (mood === 3) return 'calm';
      return 'happy';
    }
  };
})();
