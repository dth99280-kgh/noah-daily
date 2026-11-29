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
      s += '<circle cx="82" cy="92" r="15" fill="#FFFFFF" opacity="0.10" stroke="' + t + '" stroke-width="3.4"/>' +
        '<circle cx="118" cy="92" r="15" fill="#FFFFFF" opacity="0.10" stroke="' + t + '" stroke-width="3.4"/>' +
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
    }
    s += '</g>';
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
    var c = ch.colors;
    var reduced = !!opts.reduced;

    var cls = 'nd-char pose-' + pose + (reduced ? ' is-static' : '');
    var s = '<g class="' + cls + '">';

    s += '<g class="char-breathe">';
    s += accessoryMarkup(ch, equipped.accessory, 'back');
    s += '<g class="char-body-group">';
    s += '<g class="tail-wrap">' + tailMarkup(ch) + '</g>';
    s += '<ellipse class="char-foot" cx="84" cy="184" rx="14" ry="8" fill="' + c.furShade + '"/>';
    s += '<ellipse class="char-foot" cx="118" cy="184" rx="14" ry="8" fill="' + c.furShade + '"/>';
    s += bodyShape(ch);
    s += topMarkup(ch, equipped.top);

    s += '<g class="arms">';
    s += '<g transform="rotate(-8 64 142)"><g class="arm arm-left" transform-origin="64 142">' +
      '<ellipse cx="54" cy="150" rx="11.5" ry="21" fill="' + c.fur + '" stroke="' + shade(c.furShade, -6) + '" stroke-opacity="0.5" stroke-width="1.4"/>' +
      '</g></g>';
    s += '<g transform="rotate(8 136 142)"><g class="arm arm-right" transform-origin="136 142">' +
      '<ellipse cx="146" cy="150" rx="11.5" ry="21" fill="' + c.fur + '" stroke="' + shade(c.furShade, -6) + '" stroke-opacity="0.5" stroke-width="1.4"/>' +
      '</g></g>';
    s += '</g>';

    s += accessoryMarkup(ch, equipped.accessory, 'front');

    s += '<g class="head-group">';
    s += '<g class="head-tilt">';
    s += earsBack(ch);
    s += headShape(ch);
    s += earsFront(ch);
    s += faceMarkup(ch, expression);
    s += glassesMarkup(ch, equipped.glasses);
    s += hatMarkup(ch, equipped.hat);
    s += '</g></g>';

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

  /* ── 방 배경/벽지/바닥 ───────────────────────────────── */
  var W = 320, H = 300, FLOOR_Y = 196;

  var BACKGROUNDS = {
    room: { wallTop: '#FBEDE2', wallBottom: '#F6DFCE', floor: '#EBD3BC', accent: '#F4C9B4' },
    blossom: { wallTop: '#FDEBEF', wallBottom: '#F9D9E1', floor: '#E7D2C2', accent: '#F3B6C4' },
    night: { wallTop: '#3B3A5E', wallBottom: '#2C2B49', floor: '#3F3A50', accent: '#6E6B9E' },
    forest: { wallTop: '#E9F1E2', wallBottom: '#D6E5CB', floor: '#C9D6B4', accent: '#9CBC9C' },
    beach: { wallTop: '#FDE6CD', wallBottom: '#F9CDB0', floor: '#F0DCBE', accent: '#F5B98F' }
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
        '<circle cx="7" cy="7" r="3" fill="' + tint + '" opacity="0.75"/>' +
        '<circle cx="20" cy="20" r="2.4" fill="' + tint + '" opacity="0.5"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + FLOOR_Y + '" fill="url(#' + pid + ')"/>';
    } else if (art === 'stripe') {
      var psid = uidp + 'stripe';
      s += '<pattern id="' + psid + '" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(18)">' +
        '<rect x="0" y="0" width="11" height="22" fill="' + tint + '" opacity="0.55"/>' +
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
    }
    return s;
  }

  function floorLayer(state, uidp) {
    var id = state.inventory.room.floor || 'fl_wood';
    var it = ND.itemById(id);
    var art = it ? it.art : 'wood';
    var tint = (it && it.tint) || '';
    var s = '';
    if (art === 'tile') {
      var pid = uidp + 'tile';
      s += '<pattern id="' + pid + '" width="40" height="26" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="20" height="13" fill="#EFE3D6" opacity="0.9"/>' +
        '<rect x="20" y="13" width="20" height="13" fill="#EFE3D6" opacity="0.9"/>' +
        '</pattern>' +
        '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="url(#' + pid + ')"/>';
    } else if (art === 'grass') {
      s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="' + (tint || '#B9D8A6') + '"/>';
      for (var x = 8; x < W; x += 17) {
        s += '<path d="M' + x + ' ' + (FLOOR_Y + 8 + (x % 5) * 3) + ' q3 -9 6 0" fill="none" stroke="#8FB883" stroke-width="2" opacity="0.7"/>';
      }
    } else if (art === 'sand') {
      s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="' + (tint || '#EFD9B4') + '"/>';
      s += '<g fill="#E0C79A" opacity="0.8">' +
        '<circle cx="40" cy="228" r="2"/><circle cx="96" cy="248" r="1.6"/><circle cx="150" cy="232" r="2"/><circle cx="220" cy="256" r="1.8"/><circle cx="280" cy="236" r="2"/></g>';
    } else if (art === 'marble') {
      s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="' + (tint || '#DCD6EE') + '"/>';
      s += '<g stroke="#FFFFFF" stroke-width="2" opacity="0.6" fill="none">' +
        '<path d="M0 232 Q80 216 160 240 T320 228"/><path d="M0 262 Q90 246 180 268 T320 256"/></g>';
    } else {
      s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="#E7CDB2"/>';
      for (var y = FLOOR_Y + 10; y < H; y += 18) {
        s += '<path d="M0 ' + y + ' H' + W + '" stroke="#D8B997" stroke-width="1.6" opacity="0.55"/>';
      }
      s += '<g stroke="#D8B997" stroke-width="1.4" opacity="0.4">' +
        '<path d="M60 ' + FLOOR_Y + ' V' + H + '"/><path d="M150 ' + FLOOR_Y + ' V' + H + '"/><path d="M245 ' + FLOOR_Y + ' V' + H + '"/></g>';
    }
    return s;
  }

  function backgroundElements(bg, uidp) {
    var s = '';
    if (bg.art === 'blossom') {
      s += '<g class="petals" fill="#F7C0CE" opacity="0.9">';
      var pts = [[36, 46], [84, 70], [140, 34], [196, 58], [250, 30], [292, 62], [56, 120], [176, 100], [268, 122], [110, 140]];
      for (var i = 0; i < pts.length; i++) {
        s += '<ellipse cx="' + pts[i][0] + '" cy="' + pts[i][1] + '" rx="4.6" ry="3" transform="rotate(' + (i * 37) + ' ' + pts[i][0] + ' ' + pts[i][1] + ')"/>';
      }
      s += '</g>';
      s += '<path d="M0 150 Q40 120 84 148 Q120 172 160 146 Q206 116 248 148 Q286 172 320 150 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="#F3D9C6" opacity="0.55"/>';
    } else if (bg.art === 'night') {
      s += '<circle cx="256" cy="52" r="23" fill="#F7E7B8"/>' +
        '<circle cx="263" cy="46" r="20" fill="#3B3A5E"/>' +
        '<circle cx="248" cy="58" r="3" fill="#EEDFAE" opacity="0.7"/>' +
        '<circle cx="252" cy="44" r="2" fill="#EEDFAE" opacity="0.6"/>';
      for (var j = 0; j < 18; j++) {
        var x = (j * 53) % 310 + 6, y = (j * 37) % 150 + 8;
        s += '<circle cx="' + x + '" cy="' + y + '" r="' + (1 + (j % 3) * 0.6) + '" fill="#FFF6D8" opacity="0.8"/>';
      }
    } else if (bg.art === 'forest') {
      s += '<g opacity="0.75">' +
        '<path d="M20 150 L50 60 L80 150 Z" fill="#A9C79B"/>' +
        '<path d="M250 150 L282 66 L314 150 Z" fill="#A9C79B"/>' +
        '<path d="M100 150 L120 96 L140 150 Z" fill="#BCD5AE"/></g>';
      s += '<rect x="0" y="150" width="320" height="' + (FLOOR_Y - 150) + '" fill="#D9E7C9" opacity="0.7"/>';
    } else if (bg.art === 'beach') {
      s += '<circle cx="248" cy="88" r="30" fill="#FFD9A8" opacity="0.9"/>';
      s += '<path d="M0 150 Q60 138 120 150 T240 148 T320 152 L320 ' + FLOOR_Y + ' L0 ' + FLOOR_Y + ' Z" fill="#9ED0DE" opacity="0.55"/>';
    } else {
      s += '<g opacity="0.45">' +
        '<path d="M0 ' + (FLOOR_Y - 74) + ' Q120 ' + (FLOOR_Y - 96) + ' 320 ' + (FLOOR_Y - 70) + '" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-dasharray="8 10"/>' +
        '</g>';
    }
    return s;
  }

  /* ── 가구 ───────────────────────────────────────────── */
  function furnitureMarkup(slot, itemId, uids) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var glow = uids ? 'fill="url(#' + uids + 'glow)"' : 'fill="#FFF3D0" opacity="0.35"';
    var s = '<g class="furn fd-' + slot + '">';
    switch (it.art) {
      /* 침대 (좌측 하단) */
      case 'bedBasic':
        s += '<rect x="8" y="200" width="12" height="44" rx="5" fill="#C9A17C"/>' +
          '<rect x="16" y="238" width="90" height="22" rx="7" fill="#C9A17C"/>' +
          '<rect x="20" y="216" width="84" height="24" rx="8" fill="#FFF7EE"/>' +
          '<rect x="24" y="208" width="26" height="14" rx="6" fill="#FFE8EA"/>' +
          '<path d="M56 212 H100 Q104 212 104 218 V240 H56 Z" fill="#EFB9AC"/>' +
          '<path d="M56 212 H100 Q104 212 104 218 V228 H56 Z" fill="#F6CDBF"/>' +
          '<path d="M56 234 H104" stroke="#E3A99B" stroke-width="2" opacity="0.65"/>';
        break;
      case 'bedCloud':
        s += '<rect x="10" y="236" width="98" height="24" rx="10" fill="#DCD6EE"/>' +
          '<path d="M14 226 Q14 204 42 206 Q56 190 78 202 Q104 198 104 222 L104 232 H14 Z" fill="#FBFAFF"/>' +
          '<path d="M22 232 Q22 214 44 216 Q58 200 78 212 Q100 208 100 230 Z" fill="#ECE9FA"/>' +
          '<circle cx="30" cy="212" r="5" fill="#E4E0F6"/><circle cx="88" cy="210" r="4" fill="#E4E0F6"/>';
        break;
      case 'bedStar':
        s += '<rect x="10" y="234" width="98" height="26" rx="9" fill="#5C5786"/>' +
          '<rect x="10" y="212" width="96" height="26" rx="10" fill="#7672A6"/>' +
          '<rect x="16" y="204" width="28" height="18" rx="8" fill="#EDE9FA"/>' +
          '<g fill="#F7D774">' +
          '<path d="' + starPath(66, 220, 5, 2) + '"/><path d="' + starPath(88, 214, 4, 1.6) + '"/>' +
          '<path d="' + starPath(76, 230, 3.4, 1.4) + '"/><path d="' + starPath(98, 226, 3.4, 1.4) + '"/></g>';
        break;
      /* 책상 (우측) */
      case 'deskBasic':
        s += '<rect x="238" y="216" width="72" height="9" rx="4" fill="#D3AE86"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="#C09B74"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="#C09B74"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="#C8A47C"/>' +
          '<rect x="256" y="238" width="18" height="3" rx="1.5" fill="#E4C8A6"/>' +
          '<rect x="256" y="244" width="18" height="3" rx="1.5" fill="#E4C8A6"/>' +
          '<rect x="284" y="204" width="8" height="12" rx="2" fill="#8FB8D8"/>' +
          '<rect x="283" y="200" width="10" height="5" rx="2" fill="#E8927C"/>';
        break;
      case 'deskSky':
        s += '<rect x="238" y="216" width="72" height="9" rx="4" fill="#9CC3E4"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="#7FAED6"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="#7FAED6"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="#B6D4EC"/>' +
          '<rect x="256" y="238" width="18" height="15" rx="2" fill="#EAF4FC"/>' +
          '<circle cx="286" cy="208" r="7" fill="#FFF3D0"/>';
        break;
      case 'deskBlossom':
        s += '<rect x="238" y="216" width="72" height="9" rx="4" fill="#E2B5AE"/>' +
          '<rect x="242" y="225" width="8" height="28" rx="3" fill="#CE9E97"/>' +
          '<rect x="298" y="225" width="8" height="28" rx="3" fill="#CE9E97"/>' +
          '<rect x="252" y="232" width="26" height="20" rx="4" fill="#F0C9C3"/>' +
          '<g fill="#F6A9B8"><circle cx="284" cy="206" r="6"/><circle cx="292" cy="200" r="4"/><circle cx="278" cy="199" r="3.6"/></g>' +
          '<path d="M284 212 V220" stroke="#9E7B62" stroke-width="2"/>';
        break;
      /* 의자 */
      case 'chairBasic':
        s += '<rect x="246" y="240" width="36" height="9" rx="4" fill="#E0C3A6"/>' +
          '<rect x="246" y="216" width="7" height="26" rx="3" fill="#CFAF8F"/>' +
          '<rect x="250" y="249" width="5" height="10" rx="2" fill="#CFAF8F"/>' +
          '<rect x="272" y="249" width="5" height="10" rx="2" fill="#CFAF8F"/>' +
          '<rect x="248" y="214" width="32" height="6" rx="3" fill="#F3DCC2"/>';
        break;
      case 'chairRibbon':
        s += '<rect x="246" y="240" width="36" height="9" rx="4" fill="#F0C9C3"/>' +
          '<rect x="246" y="214" width="7" height="28" rx="3" fill="#DFAFAB"/>' +
          '<rect x="250" y="249" width="5" height="10" rx="2" fill="#DFAFAB"/>' +
          '<rect x="272" y="249" width="5" height="10" rx="2" fill="#DFAFAB"/>' +
          '<path d="M253 214 q-8 -8 -2 -12 q8 4 2 12 Z" fill="#E2728E"/>' +
          '<path d="M253 214 q8 -8 2 -12 q-8 4 -2 12 Z" fill="#E2728E"/>';
        break;
      case 'chairMoon':
        s += '<path d="M242 248 Q242 210 274 210 Q288 210 292 222 Q278 216 268 226 Q256 240 260 254 Q248 256 242 248 Z" fill="#E9D27A"/>' +
          '<path d="M246 252 L246 264" stroke="#C9AE55" stroke-width="3"/>' +
          '<path d="M288 234 L294 264" stroke="#C9AE55" stroke-width="3"/>';
        break;
      /* 조명 */
      case 'lightBasic':
        s += '<path d="M160 0 V24" stroke="#B79C86" stroke-width="2.4"/>' +
          '<path d="M147 24 H173 L179 42 H141 Z" fill="#F6D9A8"/>' +
          '<path d="M141 42 H179" stroke="#E5C08A" stroke-width="2"/>' +
          '<ellipse cx="160" cy="43" rx="19" ry="4" fill="#FFF6DC"/>' +
          '<circle class="lamp-bulb" cx="160" cy="50" r="6.5" fill="#FFF3C9"/>' +
          '<circle class="lamp-glow" cx="160" cy="54" r="34" ' + glow + '/>';
        break;
      case 'lightStar':
        s += '<path d="M160 0 V18" stroke="#B79C86" stroke-width="2.4"/>' +
          '<path d="' + starPath(160, 34, 18, 8) + '" fill="#F7D774" stroke="#E5B94E" stroke-width="1.6"/>' +
          '<circle class="lamp-bulb" cx="160" cy="34" r="5" fill="#FFF6DC"/>' +
          '<circle class="lamp-glow" cx="160" cy="36" r="36" ' + glow + '/>';
        break;
      case 'lightMoon':
        s += '<path d="M160 0 V18" stroke="#B79C86" stroke-width="2.4"/>' +
          '<path d="M172 24 Q156 20 154 34 Q152 48 168 50 Q158 42 160 32 Q162 24 172 24 Z" fill="#F4E3A8" stroke="#DFC878" stroke-width="1.4"/>' +
          '<circle class="lamp-glow" cx="164" cy="38" r="34" ' + glow + '/>';
        break;
      /* 벽 장식 */
      case 'decorPlant':
        s += '<path d="M40 84 H72" stroke="#C6A98D" stroke-width="3"/>' +
          '<path d="M48 84 q-3 -12 8 -16 q8 8 2 16 Z" fill="#8FBE8C"/>' +
          '<path d="M52 84 q10 -10 16 -2" fill="none" stroke="#7BAF77" stroke-width="3"/>' +
          '<path d="M44 84 h22 l-3 10 h-16 Z" fill="#E0A88F"/>';
        break;
      case 'decorFrame':
        s += '<rect x="34" y="56" width="44" height="36" rx="6" fill="#FFF7EE" stroke="#D9BE9F" stroke-width="3"/>' +
          '<path d="M42 84 Q52 66 62 84" fill="none" stroke="#E8927C" stroke-width="3"/>' +
          '<path d="M50 84 Q58 70 70 84" fill="none" stroke="#8FC7A4" stroke-width="3"/>' +
          '<circle cx="68" cy="66" r="4" fill="#F7D774"/>';
        break;
      case 'decorClock':
        s += '<circle cx="56" cy="74" r="18" fill="#FFF7EE" stroke="#D9BE9F" stroke-width="3"/>' +
          '<path d="M56 74 V64" stroke="#8A6B57" stroke-width="2.2" stroke-linecap="round"/>' +
          '<path d="M56 74 L64 78" stroke="#8A6B57" stroke-width="2.2" stroke-linecap="round"/>' +
          '<circle cx="56" cy="74" r="2" fill="#8A6B57"/>';
        break;
      /* 바닥 소품 */
      case 'decorBear':
        s += '<g transform="translate(34 252) scale(0.92)">' +
          '<circle cx="0" cy="-30" r="7" fill="#C9A17C"/><circle cx="20" cy="-30" r="7" fill="#C9A17C"/>' +
          '<circle cx="10" cy="-18" r="14" fill="#DEBB98"/>' +
          '<ellipse cx="10" cy="2" rx="12" ry="12" fill="#DEBB98"/>' +
          '<circle cx="5" cy="-20" r="1.8" fill="#5E4230"/><circle cx="15" cy="-20" r="1.8" fill="#5E4230"/>' +
          '<ellipse cx="10" cy="-15" rx="3" ry="2.4" fill="#6B4B38"/>' +
          '</g>';
        break;
      case 'decorRainbow':
        s += '<g transform="translate(34 256) scale(0.95)">' +
          '<g fill="none" stroke-width="5" stroke-linecap="round">' +
          '<path d="M-22 0 A22 22 0 0 1 22 0" stroke="#F2A0A8"/>' +
          '<path d="M-15 -1 A15 15 0 0 1 15 -1" stroke="#F7D774"/>' +
          '<path d="M-8 -2 A8 8 0 0 1 8 -2" stroke="#8FC7A4"/>' +
          '</g>' +
          '<circle cx="-24" cy="2" r="4" fill="#FFFFFF" opacity="0.9"/><circle cx="24" cy="2" r="4" fill="#FFFFFF" opacity="0.9"/>' +
          '</g>';
        break;
      case 'decorCactus':
        s += '<g transform="translate(38 256) scale(0.95)">' +
          '<path d="M-9 0 h18 l-3 -26 q-6 -4 -12 0 Z" fill="#8FBE8C"/>' +
          '<path d="M-9 -12 q-8 0 -8 -8" fill="none" stroke="#8FBE8C" stroke-width="5" stroke-linecap="round"/>' +
          '<path d="M9 -16 q8 0 8 -8" fill="none" stroke="#8FBE8C" stroke-width="5" stroke-linecap="round"/>' +
          '<path d="M-11 0 h22 l-4 8 h-14 Z" fill="#D9A48A"/>' +
          '<circle cx="-3" cy="-16" r="1.4" fill="#4F6B4F"/><circle cx="4" cy="-16" r="1.4" fill="#4F6B4F"/>' +
          '</g>';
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

    s += '<defs>' +
      '<linearGradient id="' + u + 'wall" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.wallTop + '"/>' +
      '<stop offset="100%" stop-color="' + def.wallBottom + '"/>' +
      '</linearGradient>' +
      '<linearGradient id="' + u + 'floor" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.floor + '"/>' +
      '<stop offset="100%" stop-color="' + shade(def.floor, -12) + '"/>' +
      '</linearGradient>' +
      '<radialGradient id="' + u + 'glow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#FFF3D0" stop-opacity="0.55"/>' +
      '<stop offset="100%" stop-color="#FFF3D0" stop-opacity="0"/>' +
      '</radialGradient>' +
      '</defs>';

    s += '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'wall)"/>';
    s += wallpaperLayer(state, u);
    s += backgroundElements(bg, u);
    s += '<rect x="0" y="' + FLOOR_Y + '" width="' + W + '" height="' + (H - FLOOR_Y) + '" fill="url(#' + u + 'floor)"/>';
    s += floorLayer(state, u);
    s += '<rect x="0" y="' + (FLOOR_Y - 4) + '" width="' + W + '" height="6" fill="' + shade(def.floor, 8) + '" opacity="0.9"/>';

    s += furnitureMarkup('light', room.light, u);
    s += furnitureMarkup('decorA', room.decorA, u);
    s += furnitureMarkup('bed', room.bed, u);
    s += furnitureMarkup('desk', room.desk, u);
    s += furnitureMarkup('chair', room.chair, u);
    s += furnitureMarkup('decorB', room.decorB, u);

    /* 캐릭터 */
    var scale = opts.scale || 0.88;
    var feetY = 266;
    var tx = 160 - 100 * scale;
    var ty = feetY - 188 * scale;
    s += '<ellipse cx="160" cy="' + (feetY - 2) + '" rx="' + (46 * scale) + '" ry="9" fill="#6B4B38" opacity="0.14"/>';
    s += '<g class="char-wrap" transform="translate(' + tx.toFixed(2) + ',' + ty.toFixed(2) + ') scale(' + scale + ')">';
    s += figure(ch, {
      expression: expression,
      pose: pose,
      equipped: state.inventory.equipped,
      reduced: opts.reduced
    });
    s += '</g>';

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
    }
    s += '<ellipse cx="100" cy="188" rx="46" ry="9" fill="#6B4B38" opacity="0.12"/>';
    s += figure(ch, {
      expression: opts.expression || 'open',
      pose: opts.pose || 'idle',
      equipped: opts.equipped || {},
      reduced: opts.reduced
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
      var map = { bed: 'bed', desk: 'desk', chair: 'chair', light: 'light', decorA: 'decorA', decorB: 'decorB' };
      var slot = item.slot;
      var box = { bed: [0, 190, 120, 80], desk: [230, 190, 90, 80], chair: [235, 195, 70, 80], light: [130, 0, 60, 70], decorA: [20, 40, 70, 70], decorB: [6, 228, 80, 66] };
      var b = box[slot] || [0, 0, 320, 300];
      s = '<svg viewBox="' + b.join(' ') + '" role="img" aria-label="' + esc(item.name) + '">' +
        furnitureMarkup(slot, item.id) + '</svg>';
    } else if (item.cat === 'wallpaper') {
      var fake = { inventory: { room: { wallpaper: item.id, floor: 'fl_wood', background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 0 120 90" role="img" aria-label="' + esc(item.name) + '">' +
        '<rect x="0" y="0" width="120" height="90" fill="#F7E7D8"/>' + wallpaperLayer(fake, u) + '</svg>';
    } else if (item.cat === 'floor') {
      var fake2 = { inventory: { room: { wallpaper: 'wp_cream', floor: item.id, background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 130 320 110" role="img" aria-label="' + esc(item.name) + '">' +
        '<rect x="0" y="0" width="320" height="300" fill="#E7CDB2"/>' + floorLayer(fake2, u) + '</svg>';
    } else if (item.cat === 'background') {
      var fake3 = { inventory: { room: { wallpaper: 'wp_cream', floor: 'fl_wood', background: item.id } }, profile: { characterId: ch.id } };
      var bgd = bgOf(fake3);
      s = '<svg viewBox="0 0 320 196" role="img" aria-label="' + esc(item.name) + '">' +
        '<rect x="0" y="0" width="320" height="196" fill="' + bgd.def.wallTop + '"/>' +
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

  /* ── 화면용 헬퍼 ───────────────────────────────────── */
  ND.Art = {
    figure: figure,
    roomSvg: roomSvg,
    portraitSvg: portraitSvg,
    itemPreview: itemPreview,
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
