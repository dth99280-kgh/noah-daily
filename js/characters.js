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

  /* ── 착용 아이템 (1.11.0 치비 셀 애니 스프라이트 · 5종 공용 39종) ─────────
   * 모자 12·안경 7·상의 10·액세서리 10 = 39종을 tools/make_wearable_art_chibi.py 로 구운
   * 800×800 RGBA WebP(매끄러운 벡터 렌더 + 부드러운 갈색 외곽선 #93655E)로 그립니다.
   * 1.11.0: 5종 캐릭터가 눈 반간격 25·눈높이 98.6·머리 폭 110·몸통 144~188 로 같은 비율로
   * 정규화되어 있어, 적용 아이템을 치비 앵커(머리·눈·몸)로 구운 공용 1벌(assets/wearables/<art>.webp)이
   * 5종 모두 같은 자리에 얹힙니다. anchorTransform 이 스프라이트에 이미 반영되어 있으므로
   * WEAR_PERCHAR(구운 앵커 사용 표시)가 참인 캐릭터는 런타임 transform 을 걸지 않습니다.
   * 뒤 레이어(날개·백팩·후광)는 캐릭터 몸 뒤(acc-back), 나머지는 앞(acc-front)에 그립니다. */
  var ACC_BACK_ARTS = { wings: 1, backpack: 1, halo: 1 };
  var WEAR_PERCHAR = { rabbit: 1, cat: 1, dog: 1, bear: 1, fox: 1 };
  var WEAR_PERCHAR_Y = 0;

  function wearImage(it, cls, cid, embed) {
    var src = wearArtSrc(it.art, cid, embed);
    var pk = !!(cid && WEAR_PERCHAR[cid]);
    return '<image class="wear-art' + (cls ? ' ' + cls : '') + '" x="0" y="' + (pk ? WEAR_PERCHAR_Y : 0) +
      '" width="200" height="200" preserveAspectRatio="none" ' +
      'style="pointer-events:none" href="' + esc(src) + '"/>';
  }

  function topMarkup(ch, itemId, embed) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    return '<g class="outfit">' + wearImage(it, 'wear-art--top', ch.id, embed) + '</g>';
  }

  function accessoryMarkup(ch, itemId, layer, embed) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    if ((layer === 'back') !== !!ACC_BACK_ARTS[it.art]) return '';
    return '<g class="acc acc--' + layer + '">' + wearImage(it, 'wear-art--accessory', ch.id, embed) + '</g>';
  }

  function hatMarkup(ch, itemId, embed) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    return '<g class="hat">' + wearImage(it, 'wear-art--hat', ch.id, embed) + '</g>';
  }

  function glassesMarkup(ch, itemId, embed) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    return '<g class="glasses">' + wearImage(it, 'wear-art--glasses', ch.id, embed) + '</g>';
  }

  /* ── 파스텔 일러스트 에셋 (1.5.0) ─────────────────────
   * 200×200 로컬 좌표계에 맞춰 정규화된 512px WebP. 좌표계는 기존 도형 캐릭터와
   * 같으므로(발끝 y=188, 머리 꼭대기 y≈36, 몸 중심 x=100) 의상·소품 SVG를
   * 캐릭터별 앵커로 변환해 그대로 얹습니다.
   *   eyes : [눈 중심 x, 눈 y, 눈 반간격]   (도형 캐릭터 기준 100, 92, 18)
   *   head : [머리 중심 x, 머리 꼭대기 y, 머리 폭]  (도형 기준 100, 39, 104)
   *   body : [몸 중심 x, 어깨 y, 몸 폭]     (도형 기준 100, 118, 84, 발끝 188)
   */
  /* 1.11.0 치비 셀 애니 일러스트(800×800, tools/make_character_art_chibi.py) — 200×200 로컬 좌표계.
   * 5종 모두 눈 반간격 25·발끝 y=188·머리 폭 110 으로 정규화되어 앵커가 같습니다.
   *   eyes : [눈 중심 x, 눈 y, 눈 반간격]   (1.11.0 기준 100, 98.6, 25)
   *   head : [머리 중심 x, 머리 꼭대기 y, 머리 폭]  (100, 46, 110)
   *   body : [몸 중심 x, 어깨 y, 몸 폭]     (100, 144, 76, 발끝 188)
   *   lid  : 눈꺼풀(잠·위로 표정)이 눈을 덮을 때 쓰는 얼굴 살색 — 일러스트에서 실측
   * (기준 시안: downloads/art/noah-daily-char2-chibi.png) */
  var CHAR_ART = {
    rabbit: { eyes: [100, 97.6, 25.0], head: [100, 46, 110], body: [100, 144, 76], lid: '#FEF7E8' },
    cat: { eyes: [100, 98.7, 25.0], head: [100, 46, 110], body: [100, 144, 76], lid: '#FFF8E8' },
    dog: { eyes: [100, 98.4, 25.0], head: [100, 46, 110], body: [100, 144, 76], lid: '#FEF8EA' },
    bear: { eyes: [100, 98.7, 25.0], head: [100, 46, 110], body: [100, 144, 76], lid: '#ECBC8B' },
    fox: { eyes: [100, 98.5, 25.0], head: [100, 46, 110], body: [100, 144, 76], lid: '#FABC8D' }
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

  /* 옛 표준 프레임(눈 100/92 반간격 18 · 머리 100/39 폭 104 · 몸 100/118 폭 84, 아래 186)의
   * 착용 아이템을 치비 앵커(art)의 같은 부위로 옮기는 transform.
   * 1.11.0 착용 스프라이트는 이 변환을 구울 때 이미 반영했으므로(WEAR_PERCHAR) 런타임에서는 쓰지 않지만,
   * 기준값을 새 치비 비율에 맞게 갱신해 둡니다. */
  function anchorTransform(kind, art) {
    if (kind === 'glasses') {
      var e = art.eyes;
      var sg = e[2] / 18;
      return 'translate(' + (e[0] - 100 * sg).toFixed(2) + ' ' + (e[1] - 92 * sg).toFixed(2) + ') scale(' + sg.toFixed(3) + ')';
    }
    if (kind === 'head') {
      var h = art.head;
      var sh = h[2] / 104;
      return 'translate(' + (h[0] - 100 * sh).toFixed(2) + ' ' + (h[1] - 39 * sh).toFixed(2) + ') scale(' + sh.toFixed(3) + ')';
    }
    var b = art.body;
    var sx = b[2] / 84;
    var sy = (188 - b[1]) / 68;
    return 'translate(' + (b[0] - 100 * sx).toFixed(2) + ' ' + (b[1] - 118 * sy).toFixed(2) + ') scale(' + sx.toFixed(3) + ' ' + sy.toFixed(3) + ')';
  }

  function artImage(ch, embed) {
    var src = charArtSrc(ch.id, embed);
    /* 1.11.0: 매끄러운 셀 애니 일러스트라 픽셀 고정 렌더링 없이 기본 보간으로 그립니다 */
    return '<image class="char-art" x="0" y="0" width="200" height="200" preserveAspectRatio="none" ' +
      'href="' + esc(src) + '"/>';
  }

  /* 눈 위에 얹는 눈꺼풀 (잠·위로 표정) — 눈 좌표는 CHAR_ART.eyes 기준.
   * 1.11.0: 치비 눈(가로 24×세로 23 로컬)을 덮도록 반지름을 키우고, 얼굴 살색(art.lid)으로 덮습니다. */
  function eyelidMarkup(ch, expression, art) {
    if (expression !== 'sleep' && expression !== 'comfort') return '';
    var e = art.eyes;
    var k = e[2] / 25;
    var r = 12.6 * k;
    var y = e[1];
    var fur = art.lid || ch.colors.fur;
    var line = ch.colors.line;
    var s = '<g class="eyelids">';
    [e[0] - e[2], e[0] + e[2]].forEach(function (x) {
      s += '<ellipse cx="' + x.toFixed(2) + '" cy="' + y.toFixed(2) + '" rx="' + r.toFixed(2) +
        '" ry="' + (r * 0.95).toFixed(2) + '" fill="' + fur + '"/>';
      if (expression === 'sleep') {
        s += '<path d="M' + (x - r * 0.56).toFixed(2) + ' ' + (y + r * 0.02).toFixed(2) +
          ' Q' + x.toFixed(2) + ' ' + (y + r * 0.42).toFixed(2) + ' ' + (x + r * 0.56).toFixed(2) + ' ' + (y + r * 0.02).toFixed(2) +
          '" fill="none" stroke="' + line + '" stroke-width="' + (2.2 * k).toFixed(2) + '" stroke-linecap="round" opacity="0.8"/>';
      } else {
        s += '<path d="M' + (x - r * 0.54).toFixed(2) + ' ' + (y + r * 0.22).toFixed(2) +
          ' Q' + x.toFixed(2) + ' ' + (y - r * 0.2).toFixed(2) + ' ' + (x + r * 0.54).toFixed(2) + ' ' + (y + r * 0.22).toFixed(2) +
          '" fill="none" stroke="' + line + '" stroke-width="' + (2.2 * k).toFixed(2) + '" stroke-linecap="round" opacity="0.8"/>';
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
    /* 1.9.1: perchar 스프라이트에는 anchorTransform 이 이미 구워져 있어 런타임 transform 을 걸지 않는다 */
    var pk = !!WEAR_PERCHAR[ch.id];
    var tf = function (kind) { return pk ? '' : ' transform="' + anchorTransform(kind, art) + '"'; };
    s += '<g class="acc-back"' + tf(backAnchor) + '>' + accessoryMarkup(ch, equipped.accessory, 'back', opts.embed) + '</g>';
    s += '<g class="char-body-group">';
    s += artImage(ch, opts.embed);
    s += '<g class="outfit"' + tf('body') + '>' + topMarkup(ch, equipped.top, opts.embed) + '</g>';
    s += '<g class="acc-front"' + tf('body') + '>' + accessoryMarkup(ch, equipped.accessory, 'front', opts.embed) + '</g>';

    s += '<g class="head-group">';
    s += eyelidMarkup(ch, expression, art);
    s += '<g class="face"' + tf('glasses') + '>' + glassesMarkup(ch, equipped.glasses, opts.embed) + '</g>';
    s += '<g class="headwear"' + tf('head') + '>' + hatMarkup(ch, equipped.hat, opts.embed) + '</g>';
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

  /* ── 방: 쿼터뷰(아이소메트릭) 코지 픽셀 도트 방 (1.7.0) ─────────── */
  var W = 320, H = 300;
  var INK = '#7A5540';        /* 코지 레트로 잉크 — 픽셀 캐릭터 외곽선과 같은 계열 */
  var INK_SOFT = '#A17F63';
  var PIXEL_INK = '#4A2A1D';
  var ROOM_DOT = 1.25;        /* 방 배경·가구 스프라이트 1도트 = 1.25 room unit (캐릭터 도트와 같은 격자) */
  var CHAR_SCALE = 0.46;      /* 방 속 캐릭터 크기 — 캐릭터 도트(2.714×0.46≈1.25)가 배경 도트와 일치 */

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

  /* 방·미리보기 공통 defs: 파스텔 그라데이션 + 빛 번짐 + 접촉 그림자 (1.11.0: 도트 디더 제거) */
  function pastelDefs(u) {
    return '<defs>' + pgrads(u) +
      '<radialGradient id="' + u + 'glow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#FFF3D0" stop-opacity="0.55"/>' +
      '<stop offset="100%" stop-color="#FFF3D0" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'shadow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#6B4B38" stop-opacity="0.26"/>' +
      '<stop offset="62%" stop-color="#6B4B38" stop-opacity="0.11"/>' +
      '<stop offset="100%" stop-color="#6B4B38" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'fshadow" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#7A5640" stop-opacity="0.34"/>' +
      '<stop offset="55%" stop-color="#7A5640" stop-opacity="0.15"/>' +
      '<stop offset="100%" stop-color="#7A5640" stop-opacity="0"/></radialGradient>' +
      '<radialGradient id="' + u + 'sheen" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.62"/>' +
      '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>' +
      /* 1.11.0: 1.6.0 의 14×14 도트 디더 패턴(paper)은 픽셀 그림 전용이라 제거했습니다 */
      '</defs>';
  }

  function gurl(u, k) { return u ? 'url(#' + u + k + ')' : PGRAD[k][0]; }

  var BACKGROUNDS = {
    room: { wallTop: '#FAEDE0', wallBottom: '#F1D8C2', floor: '#E4C6A8', accent: '#F4C9B4' },
    blossom: { wallTop: '#FDEDF1', wallBottom: '#F9D9E1', floor: '#E7D2C2', accent: '#F3B6C4' },
    night: { wallTop: '#3B3A5E', wallBottom: '#2C2B49', floor: '#3F3A50', accent: '#6E6B9E' },
    /* 1.8.0: 계절 배경 6종도 실제 쿼터뷰 픽셀 방 이미지가 생겨 벽·바닥 톤을 배경 이미지에 맞춤 */
    forest: { wallTop: '#EAF1E0', wallBottom: '#D5E3C8', floor: '#C9D6B4', accent: '#9CBC9C' },
    beach: { wallTop: '#FCE4D0', wallBottom: '#F6C8AE', floor: '#EFD4B4', accent: '#F5A26F' },
    xmas: { wallTop: '#F8E8E4', wallBottom: '#F0D3CC', floor: '#E7CFC2', accent: '#C8485C' },
    sea: { wallTop: '#DDF1EE', wallBottom: '#BFE1DC', floor: '#EFD9BA', accent: '#3C9EB0' },
    autumn: { wallTop: '#FBE9CE', wallBottom: '#F4D4AB', floor: '#E2C9A8', accent: '#D08A4E' },
    cafe: { wallTop: '#F5E6D2', wallBottom: '#EBD3B4', floor: '#C79A6C', accent: '#A97C5B' }
  };

  /* 쿼터뷰 방 9종의 기하(320×300 room unit) — 배경을 1도트=1.25 unit(256×240 도트)로 정리할 때 측정 */
  var ROOM_GEOM = {
    bg_room: {
      xmin: 4.4, xmax: 319.0, cx: 161.7, yTop: 12.3, yCornerTop: 90.9, yBack: 131.0, yCornerBottom: 209.5, yFront: 288.1,
      rug: { x: 159.9, y: 220.2, rx: 47.2, ry: 27.8 }, feetY: 233.2, fdx: 0, fdy: 0,
      floorPoly: [[161.7, 131.0], [319.0, 209.5], [161.7, 288.1], [131.0, 272.5], [81.2, 267.5], [70.0, 262.5], [60.0, 257.5],
        [51.2, 252.5], [43.8, 247.5], [43.8, 242.5], [48.8, 237.5], [51.2, 232.5], [4.4, 209.5]]
    },
    bg_blossom: {
      xmin: 20.8, xmax: 299.7, cx: 160.2, yTop: 12.8, yCornerTop: 82.5, yBack: 148.6, yCornerBottom: 218.4, yFront: 288.2,
      rug: { x: 160.1, y: 212.1, rx: 54.5, ry: 30.9 }, feetY: 225.5, fdx: 0, fdy: -6,
      floorPoly: [[160.2, 148.6], [299.7, 218.4], [160.2, 288.2], [20.8, 218.4]]
    },
    bg_night: {
      xmin: 16.3, xmax: 304.8, cx: 160.5, yTop: 12.3, yCornerTop: 90.9, yBack: 131.0, yCornerBottom: 209.5, yFront: 288.1,
      rug: { x: 159.9, y: 214.7, rx: 54.8, ry: 31.3 }, feetY: 228.0, fdx: 0, fdy: -4,
      floorPoly: [[160.5, 131.0], [304.8, 209.5], [160.5, 288.1], [16.3, 209.5]]
    }
  };
  /* 1.8.0: 계절 배경 6종(숲·바닷가 일몰·크리스마스·여름 바다·가을 단풍·카페)은 v1.7.0 기본 방을 편집해
   * 구도·마름모·단차 돌출부·창문·러그가 기본 방과 같으므로 bg_room 기하를 그대로 공유합니다. */
  var SEASON_ROOM_KEYS = ['bg_forest', 'bg_beach', 'bg_xmas', 'bg_sea', 'bg_autumn', 'bg_cafe'];
  for (var _sk = 0; _sk < SEASON_ROOM_KEYS.length; _sk++) ROOM_GEOM[SEASON_ROOM_KEYS[_sk]] = ROOM_GEOM.bg_room;

  /* 1.8.0: 벽지 컷아웃용 창문 모양(방 unit, 왼벽) — 창틀·커튼을 덮는 다각형. 벽지 패턴이 창문 위에 겹치지 않게 뚫습니다.
   * 계절 배경 6종은 기본 방의 창문과 같은 위치·크기입니다. */
  var ROOM_WINDOW = {
    bg_room: [[38, 93], [98, 63], [98, 143], [82, 143], [80, 129], [52, 143], [52, 160], [38, 160]],
    bg_blossom: [[31, 92.5], [135, 41], [135, 157], [121, 163], [119, 136], [53, 169], [53, 200], [31, 200]],
    bg_night: [[40, 94], [128, 50], [128, 142], [118, 146], [116, 127], [58, 156], [56, 185], [40, 190]]
  };
  for (var _wk = 0; _wk < SEASON_ROOM_KEYS.length; _wk++) ROOM_WINDOW[SEASON_ROOM_KEYS[_wk]] = ROOM_WINDOW.bg_room;

  /* 가구 6슬롯 스프라이트 판 (도트 격자: at=[x,y] 도트, size=[w,h] 도트) */
  var FURN_SPRITE = {
    bed: { at: [16, 124], size: [60, 78] },
    desk: { at: [176, 116], size: [48, 68] },
    chair: { at: [160, 144], size: [40, 56] },
    light: { at: [103, 8], size: [58, 62] },
    decorA: { at: [165, 48], size: [48, 50] },
    decorB: { at: [22, 164], size: [58, 50] }
  };
  /* 가구 터치 히트 박스(room unit, 배경별 fdx/fdy 도트 오프셋 적용) — 서로·캐릭터와 겹치지 않음 */
  var HIT_BOX = {
    light: [132, 12, 68, 72], decorA: [208, 60, 60, 62], bed: [36, 148, 76, 64],
    desk: [224, 146, 58, 56], chair: [202, 204, 44, 44], decorB: [44, 214, 54, 50]
  };
  /* 1.7.0 공용 캐릭터 히트 박스(방 unit) — 1.8.0에서는 캐릭터별 실루엣 히트 박스의 바깥 여유 범위로 남깁니다 */
  var CHAR_HIT = [126, 158, 70, 80];
  /* 1.8.0: 캐릭터별 쓰다듬기 히트 박스 — 800×800 픽셀 아트(알파 실루엣)의 실제 범위를 200 로컬 좌표로 옮긴 [x0, y0, x1, y1].
   * 실루엣 경계 + 여유(좌우 2.5 · 위 4.5 · 아래 1.5 로컬 단위)라 5종이 서로 다른 폭을 가집니다. */
  var CHAR_HITS = {
    rabbit: [43.8, 13.5, 156.5, 189.5],
    cat: [35.5, 31.5, 164.8, 189.5],
    dog: [27.5, 33.8, 172.8, 189.5],
    bear: [39.5, 36.2, 160.8, 189.5],
    fox: [38.0, 30.2, 176.8, 189.5]
  };

  /* 캐릭터 로컬 히트 박스 → 방 unit 사각형 [x, y, w, h] (러그 중심·발끝 기준 배치와 같은 변환) */
  function charHitRect(characterId, G) {
    var b = CHAR_HITS[characterId] || CHAR_HITS.rabbit;
    var sc = CHAR_SCALE;
    var tx = G.rug.x - 100 * sc;
    var ty = G.feetY - 188 * sc;
    return [tx + b[0] * sc, ty + b[1] * sc, (b[2] - b[0]) * sc, (b[3] - b[1]) * sc];
  }

  function roomArtSrc(id, embed) {
    var inline = ND.ROOM_IMAGES && ND.ROOM_IMAGES[id];
    if (inline && (embed || ND.ROOM_EMBED_ONLY)) return inline;
    return 'assets/rooms/' + id + '.webp';
  }

  function furnArtSrc(art, embed) {
    var inline = ND.FURN_IMAGES && ND.FURN_IMAGES[art];
    if (inline && (embed || ND.FURN_EMBED_ONLY)) return inline;
    return 'assets/furniture/' + art + '.webp';
  }

  /* 1.11.0: 착용 아이템 스프라이트 주소 — 5종 공용 39종(assets/wearables/<art>.webp).
   * 단일 파일(dist)·공유 카드는 data URI(ND.WEAR_IMAGES 키 '<art>'). */
  function wearArtSrc(art, cid, embed) {
    var inline = ND.WEAR_IMAGES && ND.WEAR_IMAGES[art];
    if (inline && (embed || ND.WEAR_EMBED_ONLY)) return inline;
    return 'assets/wearables/' + art + '.webp';
  }

  /* 배경 art → 쿼터뷰 방 배경 이미지 키 (1.8.0: 계절 배경 6종도 각자의 쿼터뷰 픽셀 방 이미지) */
  var BG_ART_KEYS = {
    room: 'bg_room', blossom: 'bg_blossom', night: 'bg_night',
    forest: 'bg_forest', beach: 'bg_beach', xmas: 'bg_xmas', sea: 'bg_sea', autumn: 'bg_autumn', cafe: 'bg_cafe'
  };

  function bgOf(state) {
    var id = state.inventory.room.background || 'bg_room';
    var it = ND.itemById(id);
    var art = (it && it.art) || 'room';
    var key = BG_ART_KEYS[art] || 'bg_room';
    return {
      id: id, art: art, artId: key, def: BACKGROUNDS[art] || BACKGROUNDS.room,
      geom: ROOM_GEOM[key], win: ROOM_WINDOW[key] || null
    };
  }

  function polyD(pts) {
    var out = 'M' + pts[0][0].toFixed(2) + ' ' + pts[0][1].toFixed(2);
    for (var i = 1; i < pts.length; i++) out += ' L' + pts[i][0].toFixed(2) + ' ' + pts[i][1].toFixed(2);
    return out + ' Z';
  }

  function ptsStr(pts) {
    var out = [];
    for (var i = 0; i < pts.length; i++) out.push(pts[i][0].toFixed(1) + ',' + pts[i][1].toFixed(1));
    return out.join(' ');
  }

  /* 벽·바닥 다각형 (안쪽 면은 몰딩 두께만큼 살짝 안으로) */
  function roomPolys(G) {
    return {
      wallL: [[G.xmin, G.yCornerTop], [G.cx, G.yTop], [G.cx, G.yBack], [G.xmin, G.yCornerBottom]],
      wallR: [[G.cx, G.yTop], [G.xmax, G.yCornerTop], [G.xmax, G.yCornerBottom], [G.cx, G.yBack]],
      faceL: [[G.xmin + 5, G.yCornerTop + 10], [G.cx, G.yTop + 10], [G.cx, G.yBack - 3], [G.xmin + 5, G.yCornerBottom - 3]],
      faceR: [[G.cx, G.yTop + 10], [G.xmax - 5, G.yCornerTop + 10], [G.xmax - 5, G.yCornerBottom - 3], [G.cx, G.yBack - 3]],
      floor: G.floorPoly
    };
  }

  /* 벽지: 쿼터뷰 벽면(왼벽·오른벽)에 맞춘 픽셀 도트 패턴/틴트 */
  function wallpaperLayer(state, uidp, G, opts) {
    opts = opts || {};
    var id = state.inventory.room.wallpaper || 'wp_cream';
    var it = ND.itemById(id);
    var art = it ? it.art : 'cream';
    var tint = (it && it.tint) || '#F4D7C4';
    var u = uidp || '';
    var preview = !!opts.preview;
    var s = '';
    var attr = '';
    var wainsPolyL = '', wainsPolyR = '', railL = '', railR = '', areaRect = '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="none"/>';
    if (preview) {
      wainsPolyL = '<rect x="0" y="58" width="120" height="32" fill="url(#' + u + 'wains)" opacity="0.65"/>';
      railL = '<rect x="0" y="56" width="120" height="2.5" fill="url(#' + u + 'woodPale)" opacity="0.8"/>';
      areaRect = '<rect x="0" y="0" width="120" height="56" fill="none"/>';
    } else if (G) {
      var polys = roomPolys(G);
      var bh = 26;
      var fL = polys.faceL, fR = polys.faceR;
      var wl = [[fL[3][0], fL[3][1] - bh], [fL[2][0], fL[2][1] - bh], fL[2], fL[3]];
      var wr = [[fR[3][0], fR[3][1] - bh], [fR[2][0], fR[2][1] - bh], fR[2], fR[3]];
      wainsPolyL = '<polygon points="' + ptsStr(wl) + '" fill="url(#' + u + 'wains)" opacity="0.55"/>';
      wainsPolyR = '<polygon points="' + ptsStr(wr) + '" fill="url(#' + u + 'wains)" opacity="0.48"/>';
      railL = '<path d="M' + fL[3][0].toFixed(1) + ' ' + (fL[3][1] - bh).toFixed(1) + ' L' + fL[2][0].toFixed(1) + ' ' + (fL[2][1] - bh).toFixed(1) + '" fill="none" stroke="url(#' + u + 'woodPale)" stroke-width="2" opacity="0.75"/>';
      railR = '<path d="M' + fR[3][0].toFixed(1) + ' ' + (fR[3][1] - bh).toFixed(1) + ' L' + fR[2][0].toFixed(1) + ' ' + (fR[2][1] - bh).toFixed(1) + '" fill="none" stroke="url(#' + u + 'woodPale)" stroke-width="2" opacity="0.65"/>';
      /* 1.8.0: 벽지 패턴이 창문 위에 겹치지 않도록 창문 모양(opts.win)을 evenodd 구멍으로 뚫은 클립 */
      var win = opts.win;
      var clipD = polyD(fL) + ' ' + polyD(fR) + (win ? ' ' + polyD(win) : '');
      s += '<clipPath id="' + u + 'wpclip"><path class="wpclip-path" d="' + clipD + '" clip-rule="evenodd"/></clipPath>';
      attr = ' clip-path="url(#' + u + 'wpclip)"';
    }
    s += '<linearGradient id="' + u + 'wains" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#FFF9F0" stop-opacity="0.95"/><stop offset="100%" stop-color="#F4E1CB" stop-opacity="0.8"/></linearGradient>';
    s += '<g' + attr + '>';
    /* 웨인스코팅(벽 하단 패널) — 모든 벽지 위에 은은한 패널 밴드 */
    s += wainsPolyL + wainsPolyR + railL + railR;
    if (art === 'dots') {
      var pid = u + 'dots';
      s += '<pattern id="' + pid + '" width="10" height="10" patternUnits="userSpaceOnUse">' +
        '<rect x="2.5" y="2.5" width="2.5" height="2.5" fill="' + tint + '" opacity="0.72"/>' +
        '<rect x="7.5" y="7.5" width="1.25" height="1.25" fill="' + tint + '" opacity="0.55"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + pid + ')" opacity="0.8"/>';
    } else if (art === 'stripe') {
      var psid = u + 'stripe';
      s += '<pattern id="' + psid + '" width="12.5" height="12.5" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">' +
        '<rect x="0" y="0" width="5" height="12.5" fill="' + tint + '" opacity="0.5"/>' +
        '<rect x="7.5" y="0" width="1.25" height="12.5" fill="' + tint + '" opacity="0.35"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + psid + ')" opacity="0.85"/>';
    } else if (art === 'stars') {
      var stid = u + 'starPat';
      s += '<pattern id="' + stid + '" width="25" height="25" patternUnits="userSpaceOnUse">' +
        '<path d="M2.5 0h1.25v2.5h2.5v1.25h-2.5v2.5h-1.25v-2.5h-2.5v-1.25h2.5z" fill="#FFF3D0" opacity="0.95"/>' +
        '<rect x="15" y="13.75" width="2.5" height="1.25" fill="#FFF3D0" opacity="0.8"/>' +
        '<rect x="15.6" y="12.5" width="1.25" height="3.75" fill="#FFF3D0" opacity="0.8"/>' +
        '<rect x="7.5" y="18.75" width="1.25" height="1.25" fill="#FFF3D0" opacity="0.6"/>' +
        '</pattern>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="#3C3B60" opacity="0.52"/>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + stid + ')"/>';
    } else if (art === 'forest') {
      var fpid = u + 'forestPat';
      s += '<pattern id="' + fpid + '" width="42" height="60" patternUnits="userSpaceOnUse">' +
        '<rect x="8" y="18" width="5" height="42" fill="' + shade(tint, -28) + '" opacity="0.55"/>' +
        '<path d="M10.5 6 L2.5 26 H18.5 Z" fill="' + shade(tint, -6) + '" opacity="0.6"/>' +
        '<path d="M10.5 0 L4 16 H17 Z" fill="' + shade(tint, 10) + '" opacity="0.6"/>' +
        '<rect x="30" y="34" width="3.75" height="26" fill="' + shade(tint, -28) + '" opacity="0.45"/>' +
        '<path d="M31.8 24 L26 40 H37.5 Z" fill="' + shade(tint, 4) + '" opacity="0.5"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + fpid + ')" opacity="0.7"/>';
    } else if (art === 'petal') {
      var ppid = u + 'petalPat';
      s += '<linearGradient id="' + u + 'petalBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFF5F8" stop-opacity="0.55"/><stop offset="100%" stop-color="#FDE7EE" stop-opacity="0.55"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'petalBg)"/>' +
        '<pattern id="' + ppid + '" width="22" height="20" patternUnits="userSpaceOnUse">' +
        '<rect x="3.75" y="5" width="3.75" height="2.5" fill="' + tint + '" opacity="0.75"/>' +
        '<rect x="5" y="3.75" width="1.25" height="1.25" fill="' + shade(tint, 14) + '" opacity="0.8"/>' +
        '<rect x="15" y="13.75" width="2.5" height="1.25" fill="' + tint + '" opacity="0.55"/>' +
        '<rect x="16.25" y="12.5" width="1.25" height="3.75" fill="' + tint + '" opacity="0.55"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + ppid + ')"/>';
    } else if (art === 'wave') {
      var wpid = u + 'wavePat';
      s += '<linearGradient id="' + u + 'waveBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F0FAFC" stop-opacity="0.6"/><stop offset="100%" stop-color="#DDF1F6" stop-opacity="0.6"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'waveBg)"/>' +
        '<pattern id="' + wpid + '" width="20" height="13" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="8.75" width="5" height="1.25" fill="' + tint + '" opacity="0.65"/><rect x="5" y="7.5" width="5" height="1.25" fill="' + tint + '" opacity="0.65"/>' +
        '<rect x="10" y="6.25" width="5" height="1.25" fill="' + tint + '" opacity="0.65"/><rect x="15" y="7.5" width="5" height="1.25" fill="' + tint + '" opacity="0.65"/>' +
        '<rect x="5" y="2.5" width="5" height="1.25" fill="' + shade(tint, 22) + '" opacity="0.5"/><rect x="10" y="1.25" width="5" height="1.25" fill="' + shade(tint, 22) + '" opacity="0.5"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + wpid + ')"/>';
    } else if (art === 'maple') {
      var mpid = u + 'maplePat';
      s += '<linearGradient id="' + u + 'mapleBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FEF5E8" stop-opacity="0.55"/><stop offset="100%" stop-color="#FAE6CE" stop-opacity="0.55"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'mapleBg)"/>' +
        '<pattern id="' + mpid + '" width="26" height="23" patternUnits="userSpaceOnUse">' +
        '<path d="M6.25 2.5h1.25v2.5h2.5v1.25h2.5v1.25h-2.5v1.25h1.25v1.25h-2.5v1.25h-1.25v-1.25h-2.5v-1.25h1.25v-1.25h-2.5v-1.25h2.5z" fill="' + tint + '" opacity="0.65"/>' +
        '<rect x="17.5" y="15" width="2.5" height="1.25" fill="' + shade(tint, -16) + '" opacity="0.5"/><rect x="18.75" y="13.75" width="1.25" height="3.75" fill="' + shade(tint, -16) + '" opacity="0.5"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + mpid + ')"/>';
    } else if (art === 'snow') {
      var spid = u + 'snowPat';
      s += '<linearGradient id="' + u + 'snowBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F7FBFF" stop-opacity="0.6"/><stop offset="100%" stop-color="#E7F2FA" stop-opacity="0.6"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'snowBg)"/>' +
        '<pattern id="' + spid + '" width="28" height="26" patternUnits="userSpaceOnUse">' +
        '<path d="M8.75 2.5h1.25v2.5h2.5v1.25h-2.5v2.5h-1.25v-2.5h-2.5v-1.25h2.5zM5 5.625h8.75v1.25H5z" fill="' + tint + '" opacity="0.85"/>' +
        '<rect x="19" y="15" width="2.5" height="1.25" fill="' + tint + '" opacity="0.7"/><rect x="19.6" y="14.4" width="1.25" height="2.5" fill="' + tint + '" opacity="0.7"/>' +
        '<rect x="6" y="19" width="1.25" height="1.25" fill="' + tint + '" opacity="0.6"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + spid + ')"/>';
    } else if (art === 'cafe') {
      var cpid = u + 'cafePat';
      s += '<linearGradient id="' + u + 'cafeBg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF3E9" stop-opacity="0.55"/><stop offset="100%" stop-color="#F3E3CE" stop-opacity="0.55"/></linearGradient>' +
        '<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + u + 'cafeBg)"/>' +
        '<pattern id="' + cpid + '" width="23" height="12.5" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="11.25" height="5" fill="' + tint + '" opacity="0.34"/>' +
        '<rect x="11.25" y="6.25" width="11.25" height="5" fill="' + tint + '" opacity="0.34"/>' +
        '<rect x="0" y="5.625" width="23" height="1" fill="' + shade(tint, -18) + '" opacity="0.3"/>' +
        '</pattern><rect x="0" y="0" width="' + W + '" height="' + H + '" fill="url(#' + cpid + ')"/>';
    }
    return s + '</g>';
  }

  /* 바닥재: 쿼터뷰 바닥 마름모 안쪽에 픽셀 도트 패턴/틴트 */
  function floorLayer(state, uidp, G, opts) {
    opts = opts || {};
    var id = state.inventory.room.floor || 'fl_wood';
    var it = ND.itemById(id);
    var art = it ? it.art : 'wood';
    var tint = (it && it.tint) || '';
    var u = uidp || '';
    var preview = !!opts.preview;
    var s = '';
    var attr = '';
    if (!preview && G) {
      s += '<clipPath id="' + u + 'flclip"><polygon points="' + ptsStr(G.floorPoly) + '"/></clipPath>';
      attr = ' clip-path="url(#' + u + 'flclip)"';
    }
    s += '<g' + attr + '>';
    var full = 'x="0" y="0" width="' + W + '" height="' + H + '"';
    if (art === 'tile') {
      var pid = u + 'tile';
      s += '<linearGradient id="' + u + 'tileG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FAF4EC"/><stop offset="100%" stop-color="#EADBCB"/></linearGradient>' +
        '<pattern id="' + pid + '" width="20" height="13" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="10" height="6.25" fill="#EFE3D6" opacity="0.9"/>' +
        '<rect x="10" y="6.25" width="10" height="6.25" fill="#EFE3D6" opacity="0.9"/>' +
        '</pattern>' +
        '<rect ' + full + ' fill="url(#' + u + 'tileG)" opacity="0.86"/>' +
        '<rect ' + full + ' fill="url(#' + pid + ')" opacity="0.9"/>' +
        '<g fill="none" stroke="' + INK_SOFT + '" stroke-width="1" opacity="0.3">' +
        '<path d="M0 200 H320"/><path d="M0 226 H320"/><path d="M0 252 H320"/><path d="M0 278 H320"/></g>';
    } else if (art === 'grass') {
      var gc = tint || '#B9D8A6';
      s += '<linearGradient id="' + u + 'grassG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(gc, 14) + '" stop-opacity="0.92"/><stop offset="100%" stop-color="' + shade(gc, -16) + '" stop-opacity="0.92"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'grassG)"/>' +
        '<g fill="' + shade(gc, -34) + '" opacity="0.75">';
      for (var gx = 10; gx < W; gx += 13) {
        var gy = 150 + ((gx * 7) % 120);
        s += '<rect x="' + gx + '" y="' + gy + '" width="1.25" height="3.75"/><rect x="' + (gx + 2.5) + '" y="' + (gy + 2.5) + '" width="1.25" height="2.5"/>';
      }
      s += '</g><g fill="#FFFFFF" opacity="0.85"><rect x="42" y="214" width="2.5" height="2.5"/><rect x="96" y="240" width="2.5" height="2.5"/><rect x="140" y="222" width="2.5" height="2.5"/><rect x="188" y="250" width="2.5" height="2.5"/></g>';
    } else if (art === 'sand') {
      var sc = tint || '#EFD9B4';
      s += '<linearGradient id="' + u + 'sandG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(sc, 10) + '" stop-opacity="0.9"/><stop offset="100%" stop-color="' + shade(sc, -14) + '" stop-opacity="0.9"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'sandG)"/>' +
        '<g fill="' + shade(sc, -26) + '" opacity="0.7"><rect x="40" y="212" width="3.75" height="1.25"/><rect x="90" y="232" width="2.5" height="1.25"/><rect x="146" y="218" width="3.75" height="1.25"/><rect x="206" y="244" width="2.5" height="1.25"/><rect x="250" y="222" width="3.75" height="1.25"/></g>';
    } else if (art === 'marble') {
      var mc = tint || '#DCD6EE';
      s += '<linearGradient id="' + u + 'marbleG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(mc, 14) + '" stop-opacity="0.9"/><stop offset="100%" stop-color="' + shade(mc, -18) + '" stop-opacity="0.9"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'marbleG)"/>' +
        '<g fill="#FFFFFF" opacity="0.8"><rect x="66" y="212" width="2.5" height="2.5"/><rect x="67.2" y="210.8" width="1.25" height="5"/><rect x="244" y="236" width="2.5" height="2.5"/><rect x="245.2" y="234.8" width="1.25" height="5"/></g>' +
        '<path d="M8 224 L70 206 L150 222 L240 204 L314 224" fill="none" stroke="#FFFFFF" stroke-width="1.25" opacity="0.45"/>';
    } else if (art === 'snow') {
      var nc = tint || '#F4F9FD';
      s += '<linearGradient id="' + u + 'snowFloor" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.94"/><stop offset="100%" stop-color="' + shade(nc, -14) + '" stop-opacity="0.94"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'snowFloor)"/>' +
        '<g fill="#C9DFEF" opacity="0.7"><rect x="44" y="218" width="7.5" height="2.5"/><rect x="150" y="244" width="8.75" height="2.5"/><rect x="232" y="224" width="7.5" height="2.5"/></g>';
    } else if (art === 'cafe') {
      var cc = tint || '#D8BFA4';
      s += '<linearGradient id="' + u + 'cafeFloorG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF3E8" stop-opacity="0.9"/><stop offset="100%" stop-color="' + shade(cc, -8) + '" stop-opacity="0.9"/></linearGradient>' +
        '<pattern id="' + u + 'cafefloor" width="18" height="12" patternUnits="userSpaceOnUse">' +
        '<rect x="0" y="0" width="9" height="6" fill="' + cc + '" opacity="0.75"/>' +
        '<rect x="9" y="6" width="9" height="6" fill="' + cc + '" opacity="0.75"/>' +
        '</pattern>' +
        '<rect ' + full + ' fill="url(#' + u + 'cafeFloorG)"/>' +
        '<rect ' + full + ' fill="url(#' + u + 'cafefloor)"/>';
    } else if (art === 'autumn') {
      var ac = tint || '#D5B98F';
      s += '<linearGradient id="' + u + 'autumnFloorG" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + shade(ac, 14) + '" stop-opacity="0.9"/><stop offset="100%" stop-color="' + shade(ac, -16) + '" stop-opacity="0.9"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'autumnFloorG)"/>' +
        '<g opacity="0.85">' +
        '<rect x="44" y="214" width="3.75" height="2.5" fill="#D08A52"/><rect x="92" y="236" width="3.75" height="2.5" fill="#E0AC6C"/><rect x="146" y="218" width="3.75" height="2.5" fill="#D08A52"/>' +
        '<rect x="204" y="242" width="3.75" height="2.5" fill="#E0AC6C"/><rect x="258" y="220" width="3.75" height="2.5" fill="#D08A52"/><rect x="70" y="252" width="3.75" height="2.5" fill="#E0AC6C"/></g>';
    } else {
      /* 기본 원목 바닥 — 배경의 아이소 원목 위에 옅은 나무 톤만 겹침 */
      s += '<linearGradient id="' + u + 'woodFloor" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#F4DEC2"/><stop offset="55%" stop-color="#E9D0B0"/><stop offset="100%" stop-color="#DBBB97"/></linearGradient>' +
        '<rect ' + full + ' fill="url(#' + u + 'woodFloor)" opacity="0.16"/>' +
        '<rect x="120" y="196" width="82" height="52" fill="#FFFFFF" opacity="0.07"/>';
    }
    return s + '</g>';
  }

  /* 몰딩·걸레받이 픽셀 강조 — 방의 원목 그라데이션(wood 계열) 사용 */
  function moldingAccents(u, polys, G) {
    var s = '<g pointer-events="none" fill="none" stroke-linecap="butt" stroke-linejoin="miter">';
    /* 벽-바닥 경계 걸레받이 */
    s += '<path d="M' + G.xmin + ' ' + G.yCornerBottom + ' L' + G.cx + ' ' + G.yBack + ' L' + G.xmax + ' ' + G.yCornerBottom + '" stroke="url(#' + u + 'woodDeep)" stroke-width="3.2" opacity="0.9"/>';
    s += '<path d="M' + G.xmin + ' ' + (G.yCornerBottom - 2.4) + ' L' + G.cx + ' ' + (G.yBack - 2.4) + ' L' + G.xmax + ' ' + (G.yCornerBottom - 2.4) + '" stroke="url(#' + u + 'wood)" stroke-width="1.1" opacity="0.8"/>';
    /* 천장(벽 위쪽) 몰딩 강조 */
    s += '<path d="M' + G.xmin + ' ' + G.yCornerTop + ' L' + G.cx + ' ' + G.yTop + ' L' + G.xmax + ' ' + G.yCornerTop + '" stroke="url(#' + u + 'woodDark)" stroke-width="2.6" opacity="0.85"/>';
    s += '<path d="M' + G.xmin + ' ' + (G.yCornerTop + 3) + ' L' + G.cx + ' ' + (G.yTop + 3) + ' L' + G.xmax + ' ' + (G.yCornerTop + 3) + '" stroke="url(#' + u + 'woodPale)" stroke-width="1.2" opacity="0.7"/>';
    /* 모서리 세로 기둥 */
    s += '<path d="M' + G.cx + ' ' + G.yTop + ' V' + G.yBack + '" stroke="url(#' + u + 'woodDark)" stroke-width="2.2" opacity="0.55"/>';
    s += '<path d="M' + (G.cx - 1.6) + ' ' + (G.yTop + 6) + ' V' + (G.yBack - 2) + '" stroke="url(#' + u + 'wood)" stroke-width="1" opacity="0.6"/>';
    /* 바닥 앞쪽 단면(두께) 하이라이트 */
    s += '<path d="M' + G.cx + ' ' + G.yFront + ' L' + G.xmax + ' ' + G.yCornerBottom + '" stroke="url(#' + u + 'woodDeep)" stroke-width="1.6" opacity="0.5"/>';
    s += '<path d="M' + G.cx + ' ' + G.yFront + ' L' + G.xmin + ' ' + G.yCornerBottom + '" stroke="url(#' + u + 'wood)" stroke-width="1.4" opacity="0.5"/>';
    s += '</g>';
    return s;
  }

  /* ── 가구 (1.7.0 픽셀 도트 스프라이트 — tools/make_furniture_art_pixel.py로 구운 40종) ── */
  function furnitureMarkup(slot, itemId, uids, G, embed) {
    if (!itemId) return '';
    var it = ND.itemById(itemId);
    if (!it) return '';
    var u = uids || '';
    var sp = FURN_SPRITE[slot];
    if (!sp) return '';
    var fx = G ? G.fdx : 0, fy = G ? G.fdy : 0;
    var x = (sp.at[0] + fx) * ROOM_DOT;
    var y = (sp.at[1] + fy) * ROOM_DOT;
    var w = sp.size[0] * ROOM_DOT;
    var h = sp.size[1] * ROOM_DOT;
    var fshadow = u ? 'fill="url(#' + u + 'fshadow)"' : 'fill="#7A5640" opacity="0.24"';
    var s = '<g class="furn fd-' + slot + '" stroke="' + INK + '" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round">' +
      '<ellipse cx="' + (x + w * 0.5).toFixed(1) + '" cy="' + (y + h - 8).toFixed(1) + '" rx="' + (w * 0.34).toFixed(1) + '" ry="5.5" ' + fshadow + ' stroke="none"/>' +
      '<image class="furn-art" x="' + x.toFixed(2) + '" y="' + y.toFixed(2) + '" width="' + w.toFixed(2) + '" height="' + h.toFixed(2) + '" preserveAspectRatio="none" style="pointer-events:none" href="' + esc(furnArtSrc(it.art, embed)) + '"/>' +
      '</g>';
    return s;
  }

  /* ── 방 전체 장면 ──────────────────────────────────── */
  function roomSvg(state, opts) {
    opts = opts || {};
    var u = uid('nd') + '_';
    var bg = bgOf(state);
    var G = bg.geom;
    var room = state.inventory.room;
    var ch = ND.characterById(state.profile.characterId);
    var pose = opts.pose || 'idle';
    var expression = opts.expression || 'open';
    var def = bg.def;
    var isNight = bg.art === 'night';
    var polys = roomPolys(G);
    var s = '<svg class="room-svg' + (isNight ? ' room-night' : '') + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="캐릭터의 방">';

    s += pastelDefs(u);
    /* 테마 벽·바닥 톤 그라데이션 (벽지·틴트 레이어와 테마 미리보기 판별에 사용) */
    s += '<linearGradient id="' + u + 'wall" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.wallTop + '"/>' +
      '<stop offset="100%" stop-color="' + def.wallBottom + '"/></linearGradient>' +
      '<linearGradient id="' + u + 'floorTone" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + def.floor + '"/>' +
      '<stop offset="100%" stop-color="' + shade(def.floor, -12) + '"/></linearGradient>' +
      '<radialGradient id="' + u + 'wash" cx="50%" cy="50%" r="50%">' +
      '<stop offset="0%" stop-color="' + def.accent + '" stop-opacity="' + (isNight ? '0.34' : '0.24') + '"/>' +
      '<stop offset="60%" stop-color="' + def.accent + '" stop-opacity="0.08"/>' +
      '<stop offset="100%" stop-color="' + def.accent + '" stop-opacity="0"/></radialGradient>';

    /* 1) 쿼터뷰 방 배경 (1.11.0: 매끄러운 치비 셀 애니 일러스트 9종 — 픽셀 고정 렌더링 없음)
     * opts.embed(1.13.0): 내 방 자랑 카드처럼 SVG를 이미지로 구워 캔버스에 그릴 때는 data URI로 넣습니다. */
    var embed = !!opts.embed;
    s += '<image class="room-bg" x="0" y="0" width="' + W + '" height="' + H + '" preserveAspectRatio="none" style="pointer-events:none" href="' + esc(roomArtSrc(bg.artId, embed)) + '"/>';
    /* 테마 벽·바닥 색을 은은하게 덧입혀 배경별 톤 통일 */
    s += '<g pointer-events="none">' +
      '<polygon points="' + ptsStr(polys.faceL) + '" fill="url(#' + u + 'wall)" opacity="' + (isNight ? '0.16' : '0.10') + '"/>' +
      '<polygon points="' + ptsStr(polys.faceR) + '" fill="url(#' + u + 'wall)" opacity="' + (isNight ? '0.10' : '0.06') + '"/>' +
      '<polygon points="' + ptsStr(polys.floor) + '" fill="url(#' + u + 'floorTone)" opacity="0.08"/>' +
      '<ellipse cx="' + G.cx + '" cy="' + (G.rug.y - 10) + '" rx="120" ry="76" fill="url(#' + u + 'wash)" opacity="0.5"/>' +
      '</g>';
    /* 2) 벽지 / 바닥재 틴트·패턴 (쿼터뷰 벽·바닥 다각형에 클립 + 창문 모양 구멍) */
    s += wallpaperLayer(state, u, G, { win: bg.win });
    s += floorLayer(state, u, G);
    /* 3) 몰딩·걸레받이 도트 강조 */
    s += moldingAccents(u, polys, G);
    /* 4) (1.11.0) 도트 디더 질감 제거 — 매끄러운 셀 애니 방 일러스트 */
    /* 5) 창가·조명 아래 따뜻한 빛 번짐 */
    s += '<ellipse cx="' + (G.cx - 34) + '" cy="' + (G.yBack - 34) + '" rx="96" ry="70" fill="url(#' + u + 'glow)" opacity="' + (isNight ? '0.10' : '0.34') + '" pointer-events="none"/>';

    /* 6) 가구 6슬롯 — 터치 시 반응용 그룹 + 겹치지 않는 히트 박스 */
    function furniHit(slot) {
      var itemId = room[slot];
      var inner = furnitureMarkup(slot, itemId, u, G, embed);
      if (!opts.interactive || !itemId) return inner;
      var item = ND.itemById(itemId);
      var slotInfo = null;
      for (var si = 0; si < ND.ROOM_SLOTS.length; si++) if (ND.ROOM_SLOTS[si].id === slot) slotInfo = ND.ROOM_SLOTS[si];
      var label = item ? item.name : (slotInfo ? slotInfo.label : slot);
      var b = HIT_BOX[slot];
      var bx = b[0] + G.fdx * ROOM_DOT, by = b[1] + G.fdy * ROOM_DOT;
      var area = '<rect class="furni-hit__area" x="' + bx.toFixed(2) + '" y="' + by.toFixed(2) + '" width="' + b[2] + '" height="' + b[3] + '" fill="none" pointer-events="all"/>';
      return '<g class="furni-hit" data-act="furniture-tap" data-slot="' + slot + '" role="button" tabindex="0" aria-label="' + esc(label) + ' 만져보기">' + area + inner + '</g>';
    }
    s += furniHit('light');
    s += furniHit('decorA');
    s += furniHit('bed');
    s += furniHit('desk');
    s += furniHit('chair');
    s += furniHit('decorB');

    /* 7) 캐릭터 — 중앙 둥근 러그 위, 배경 도트와 같은 격자(CHAR_SCALE) */
    var scale = CHAR_SCALE;
    var feetY = G.feetY;
    var ccx = G.rug.x;
    var tx = ccx - 100 * scale;
    var ty = feetY - 188 * scale;
    s += '<ellipse cx="' + ccx + '" cy="' + (feetY - 1.5) + '" rx="' + (50 * scale).toFixed(1) + '" ry="' + (12 * scale).toFixed(1) + '" fill="url(#' + u + 'shadow)" pointer-events="none"/>';
    var charGroup = '<g class="char-wrap" transform="translate(' + tx.toFixed(2) + ',' + ty.toFixed(2) + ') scale(' + scale + ')">' +
      figure(ch, {
        expression: expression,
        pose: pose,
        equipped: state.inventory.equipped,
        reduced: opts.reduced,
        embed: embed
      }) +
      '</g>';
    if (opts.interactive) {
      /* 1.8.0: 캐릭터별 실루엣 히트 박스(CHAR_HITS) — 러그·발끝 기준 배치와 같은 변환으로 방 unit 사각형 계산.
       * 가구 6슬롯 히트 박스와 겹치지 않습니다. */
      var cb = charHitRect(ch.id, G);
      charGroup = '<g class="char-hit" data-act="char-pat" data-char="' + esc(ch.id) + '" role="button" tabindex="0" aria-label="' + esc(state.profile.characterName || ch.defaultName) + ' 쓰다듬기">' +
        '<rect class="char-hit__area" x="' + cb[0].toFixed(2) + '" y="' + cb[1].toFixed(2) + '" width="' + cb[2].toFixed(2) + '" height="' + cb[3].toFixed(2) + '" fill="none" pointer-events="all"/>' +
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
    /* 1.9.0: 픽셀 모자(산타 모자 등)가 200 로컬 프레임 위로 살짝 솟아도 잘리지 않게 위쪽에 4단위 여유 */
    var s = '<svg class="portrait-svg" viewBox="0 -4 200 210" role="img" aria-label="' + esc(ch.species) + ' 캐릭터">';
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
      s = '<svg viewBox="30 -8 140 182" role="img" aria-label="' + esc(item.name) + '">' +
        figure(ch, { expression: 'open', equipped: eq }) + '</svg>';
    } else if (item.cat === 'top' || item.cat === 'accessory') {
      var eq2 = {};
      eq2[item.slot] = item.id;
      s = '<svg viewBox="30 10 140 186" role="img" aria-label="' + esc(item.name) + '">' + figure(ch, { expression: 'open', equipped: eq2 }) + '</svg>';
    } else if (item.cat === 'furniture') {
      var slot = item.slot;
      var sp = FURN_SPRITE[slot] || { at: [0, 0], size: [56, 56] };
      var bx0 = sp.at[0] * ROOM_DOT, by0 = sp.at[1] * ROOM_DOT;
      var bw0 = sp.size[0] * ROOM_DOT, bh0 = sp.size[1] * ROOM_DOT;
      var pb = { bed: ['#FFF4EC', '#F7E0D2'], desk: ['#F2F8FE', '#DCEAF7'], chair: ['#FFF5ED', '#F7E1D3'], light: ['#FFFAEC', '#FBEBC9'], decorA: ['#F5FAF1', '#E0EDDB'], decorB: ['#FFF6EF', '#F8E3D5'] }[slot] || ['#FFF6EC', '#F8E3D3'];
      s = '<svg viewBox="' + [bx0.toFixed(1), by0.toFixed(1), bw0.toFixed(1), bh0.toFixed(1)].join(' ') + '" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'pvbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + pb[0] + '"/><stop offset="100%" stop-color="' + pb[1] + '"/></linearGradient>' +
        '<rect x="' + bx0.toFixed(1) + '" y="' + by0.toFixed(1) + '" width="' + bw0.toFixed(1) + '" height="' + bh0.toFixed(1) + '" rx="14" fill="url(#' + u + 'pvbg)"/>' +
        '<ellipse cx="' + (bx0 + bw0 * 0.5).toFixed(1) + '" cy="' + (by0 + bh0 * 0.74).toFixed(1) + '" rx="' + (bw0 * 0.42).toFixed(1) + '" ry="' + (bh0 * 0.2).toFixed(1) + '" fill="url(#' + u + 'sheen)" opacity="0.45"/>' +
        furnitureMarkup(slot, item.id, u, null) + '</svg>';
    } else if (item.cat === 'wallpaper') {
      var fake = { inventory: { room: { wallpaper: item.id, floor: 'fl_wood', background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 0 120 90" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'wpbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FFF8F0"/><stop offset="100%" stop-color="#F7E4D2"/></linearGradient>' +
        '<rect x="0" y="0" width="120" height="90" fill="url(#' + u + 'wpbg)"/>' + wallpaperLayer(fake, u, null, { preview: true }) + '</svg>';
    } else if (item.cat === 'floor') {
      var fake2 = { inventory: { room: { wallpaper: 'wp_cream', floor: item.id, background: 'bg_room' } }, profile: { characterId: ch.id } };
      s = '<svg viewBox="0 130 320 110" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'flbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="#FBF0E3"/><stop offset="100%" stop-color="#F3E1CE"/></linearGradient>' +
        '<rect x="0" y="0" width="320" height="300" fill="url(#' + u + 'flbg)"/>' + floorLayer(fake2, u, null, { preview: true }) + '</svg>';
    } else if (item.cat === 'background') {
      var fake3 = { inventory: { room: { wallpaper: 'wp_cream', floor: 'fl_wood', background: item.id } }, profile: { characterId: ch.id } };
      var bgd = bgOf(fake3);
      s = '<svg viewBox="0 0 320 300" role="img" aria-label="' + esc(item.name) + '">' +
        pastelDefs(u) +
        '<linearGradient id="' + u + 'bgbg" x1="0" y1="0" x2="0" y2="1">' +
        '<stop offset="0%" stop-color="' + bgd.def.wallTop + '"/><stop offset="100%" stop-color="' + bgd.def.wallBottom + '"/></linearGradient>' +
        '<rect x="0" y="0" width="320" height="300" fill="url(#' + u + 'bgbg)"/>' +
        '<image class="room-bg" x="0" y="0" width="320" height="300" preserveAspectRatio="none" href="' + esc(roomArtSrc(bgd.artId)) + '"/>' +
        wallpaperLayer(fake3, u, null, { preview: true }) + '</svg>';
    } else if (item.cat === 'theme') {
      var pal = ND.PALETTES[item.themeId];
      s = '<svg viewBox="0 0 80 80" role="img" aria-label="' + esc(item.name) + '">' +
        '<circle cx="40" cy="40" r="34" fill="' + pal.light.soft + '"/>' +
        '<circle cx="40" cy="40" r="20" fill="' + pal.light.brand + '"/>' +
        '<circle cx="34" cy="34" r="6" fill="#FFFFFF" opacity="0.65"/></svg>';
    }
    return s;
  }

  /* ── 방 미리보기 (방 테마 세트 · 1.10.0 내 방 프리셋 공용) ──
   * room: 방 슬롯(배경·벽지·바닥·가구 6칸) 값. 지정하지 않은 슬롯은 비웁니다.
   * cid/equipped: 미리보기 속 캐릭터(기본 토끼·빈 코디 — 방 테마 세트 카드와 동일). */
  function roomPreviewFrom(room, cid, equipped) {
    var r = room || {};
    var fake = {
      profile: { characterId: cid || 'rabbit' },
      inventory: {
        room: {
          background: r.background || 'bg_room',
          wallpaper: r.wallpaper || 'wp_cream',
          floor: r.floor || 'fl_wood',
          light: r.light || null,
          decorA: r.decorA || null,
          bed: r.bed || null,
          desk: r.desk || null,
          chair: r.chair || null,
          decorB: r.decorB || null
        },
        equipped: equipped || {}
      }
    };
    return roomSvg(fake, { expression: 'happy' });
  }

  function roomSetPreview(set) {
    if (!set || !set.items) return '';
    return roomPreviewFrom(set.items, 'rabbit');
  }

  /* 1.10.0: 내 방 프리셋 썸네일 — 저장된 방 9슬롯 전체 + 현재 캐릭터·코디 */
  function roomPresetPreview(preset, cid, equipped) {
    if (!preset || !preset.room) return '';
    return roomPreviewFrom(preset.room, cid || 'rabbit', equipped);
  }

  /* 공유 카드는 SVG를 이미지로 구워 캔버스에 그리기 때문에, 그 안에서는
   * 상대 경로 이미지를 읽지 못합니다. 미리 data URI로 받아 둡니다.
   * 1.9.0: 장착 중인 착용 아이템(모자·안경·상의·액세서리) 스프라이트도 함께 받아 둡니다. */
  var imgPromise = Promise.resolve(true);
  function fetchDataUri(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error('art ' + url);
      return r.blob();
    }).then(function (blob) {
      return new Promise(function (resolve) {
        var fr = new FileReader();
        fr.onload = function () {
          /* 서버가 .webp를 application/octet-stream 으로 보내도 SVG <image>가 읽도록 타입을 image/webp 로 고정 */
          resolve(String(fr.result).replace(/^data:[^;]*;/, 'data:image/webp;'));
        };
        fr.onerror = function () { resolve(null); };
        fr.readAsDataURL(blob);
      });
    }).catch(function () { return null; });
  }
  function ensureCharImages(equipped, cid) {
    var tasks = [];
    for (var i = 0; i < ND.CHARACTERS.length; i++) {
      (function (id) {
        if (ND.CHAR_IMAGES && ND.CHAR_IMAGES[id]) return;
        tasks.push(fetchDataUri('assets/characters/' + id + '.webp').then(function (d) {
          if (d) { ND.CHAR_IMAGES = ND.CHAR_IMAGES || {}; ND.CHAR_IMAGES[id] = d; }
        }));
      })(ND.CHARACTERS[i].id);
    }
    var arts = [];
    if (equipped) {
      ['hat', 'glasses', 'top', 'accessory'].forEach(function (slot) {
        var iid = equipped[slot];
        if (!iid) return;
        var it = ND.itemById(iid);
        if (it && it.art && arts.indexOf(it.art) < 0) arts.push(it.art);
      });
    }
    for (var k = 0; k < arts.length; k++) {
      (function (art) {
        if (ND.WEAR_IMAGES && ND.WEAR_IMAGES[art]) return;
        tasks.push(fetchDataUri('assets/wearables/' + art + '.webp').then(function (d) {
          if (d) { ND.WEAR_IMAGES = ND.WEAR_IMAGES || {}; ND.WEAR_IMAGES[art] = d; }
        }));
      })(arts[k]);
    }
    if (tasks.length) {
      imgPromise = imgPromise.then(function () { return Promise.all(tasks); }).then(function () { return true; });
    }
    return imgPromise;
  }

  /* 1.13.0: 내 방 자랑 카드용 — 현재 방 배경·가구 6칸 + 캐릭터·착용 아이템을 data URI로 받아 둡니다.
   * (SVG를 이미지로 구워 캔버스에 그리는 공유 카드에서는 상대 경로 이미지를 읽지 못함) */
  var ROOM_FURN_SLOTS = ['light', 'decorA', 'bed', 'desk', 'chair', 'decorB'];
  function ensureRoomImages(state) {
    var eq = state && state.inventory ? state.inventory.equipped : null;
    var cid = state && state.profile ? state.profile.characterId : null;
    var base = ensureCharImages(eq, cid);
    var room = (state && state.inventory && state.inventory.room) || {};
    var tasks = [];
    var bgItem = ND.itemById(room.background || 'bg_room');
    var bgKey = BG_ART_KEYS[(bgItem && bgItem.art) || 'room'] || 'bg_room';
    if (!(ND.ROOM_IMAGES && ND.ROOM_IMAGES[bgKey])) {
      tasks.push(fetchDataUri('assets/rooms/' + bgKey + '.webp').then(function (d) {
        if (d) { ND.ROOM_IMAGES = ND.ROOM_IMAGES || {}; ND.ROOM_IMAGES[bgKey] = d; }
      }));
    }
    ROOM_FURN_SLOTS.forEach(function (slot) {
      var iid = room[slot];
      if (!iid) return;
      var it = ND.itemById(iid);
      if (!it || !it.art) return;
      if (ND.FURN_IMAGES && ND.FURN_IMAGES[it.art]) return;
      tasks.push(fetchDataUri('assets/furniture/' + it.art + '.webp').then(function (d) {
        if (d) { ND.FURN_IMAGES = ND.FURN_IMAGES || {}; ND.FURN_IMAGES[it.art] = d; }
      }));
    });
    if (tasks.length) {
      imgPromise = imgPromise.then(function () { return Promise.all(tasks); }).then(function () { return true; });
    }
    return base.then(function () { return imgPromise; });
  }

  /* ── 화면용 헬퍼 ───────────────────────────────────── */
  ND.Art = {
    figure: figure,
    roomSvg: roomSvg,
    roomSetPreview: roomSetPreview,
    roomPresetPreview: roomPresetPreview,
    portraitSvg: portraitSvg,
    itemPreview: itemPreview,
    charArtSrc: charArtSrc,
    ensureCharImages: ensureCharImages,
    ensureRoomImages: ensureRoomImages,
    charArt: CHAR_ART,
    roomArtSrc: roomArtSrc,
    furnArtSrc: furnArtSrc,
    wearArtSrc: wearArtSrc,
    wearPerChar: WEAR_PERCHAR,
    wearPerCharY: WEAR_PERCHAR_Y,
    charHitRect: charHitRect,
    roomLayout: { geom: ROOM_GEOM, hit: HIT_BOX, sprite: FURN_SPRITE, charHit: CHAR_HIT, charHits: CHAR_HITS, window: ROOM_WINDOW, charScale: CHAR_SCALE, dot: ROOM_DOT },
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
