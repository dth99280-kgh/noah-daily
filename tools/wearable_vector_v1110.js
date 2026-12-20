/* NOAH Daily — v1.11.0 착용 아이템 벡터 원본 스냅샷 (치비 셀 애니 스프라이트 굽기용)
 * js/characters.js(v1.8.0, 커밋 b3ba6fc)의 착용 아이템 드로잉을 기준으로,
 * v1.11.0 치비 캐릭터의 머리·얼굴·몸 비율(눈 중심 100,98.6 · 눈 반간격 25 · 머리 폭 110 · 몸통 144~188)에 맞춰
 * anchorTransform(머리·눈·몸)을 새 기준으로 다시 썼습니다.
 *  · glasses: 눈 반간격 25/18 배율(상한 없음)
 *  · head: 머리 폭 110/104 배율
 *  · body: 몸 폭 76/84, 어깨 144~발끝 188 을 옛 118~186 구간에 대응
 * tools/make_wearable_art_chibi.py 가 이 파일을 브라우저에 띄워 800×800 매끄러운 스프라이트를 굽습니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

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
          '<path d="M62 132 Q66 118 100 118 Q134 118 138 132" fill="none" stroke="' + shade(t, -32) + '" stroke-width="4.4"/>' +
          '<g stroke="' + shade(t, -32) + '" stroke-width="3.2" opacity="0.7">' +
          '<path d="M74 126 L74 172"/><path d="M88 122 L88 178"/><path d="M100 120 L100 180"/><path d="M112 122 L112 178"/><path d="M126 126 L126 172"/></g>';
        break;
      case 'hoodie':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 174 Q100 188 58 174 Z" fill="' + t + '"/>' +
          '<path d="M82 118 Q100 140 118 118 Q100 130 82 118 Z" fill="' + dark + '" opacity="0.8"/>' +
          '<path d="M100 138 L100 178" stroke="' + dark + '" stroke-width="3.4" opacity="0.6"/>' +
          '<g stroke="#F6F1E7" stroke-width="3.4"><path d="M92 124 L90 143"/><path d="M108 124 L110 143"/></g>' +
          '<circle cx="90" cy="146" r="3.4" fill="#F6F1E7"/><circle cx="110" cy="146" r="3.4" fill="#F6F1E7"/>';
        break;
      case 'overall':
        s += '<path d="M66 128 Q72 120 100 120 Q128 120 134 128 L135 176 Q100 188 65 176 Z" fill="#F6F1E7"/>' +
          '<path d="M70 148 Q100 140 130 148 L132 178 Q100 190 68 178 Z" fill="' + t + '"/>' +
          '<path d="M74 148 L74 126" stroke="' + t + '" stroke-width="7" stroke-linecap="round"/>' +
          '<path d="M126 148 L126 126" stroke="' + t + '" stroke-width="7" stroke-linecap="round"/>' +
          '<circle cx="76" cy="136" r="3.8" fill="#E6C77E"/><circle cx="124" cy="136" r="3.8" fill="#E6C77E"/>' +
          '<rect x="89" y="152" width="22" height="14" rx="3" fill="' + shade(t, -22) + '"/>';
        break;
      case 'hanbok':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 176 Q100 188 58 176 Z" fill="#FFF6EC"/>' +
          '<path d="M62 132 Q68 120 100 120 L100 178 Q74 186 60 174 Z" fill="' + t + '"/>' +
          '<path d="M138 132 Q132 120 100 120 L100 178 Q126 186 140 174 Z" fill="' + shade(t, 12) + '"/>' +
          '<path d="M100 120 L100 178" stroke="' + dark + '" stroke-width="3.4" opacity="0.7"/>' +
          '<path d="M90 130 Q100 141 110 130" fill="none" stroke="#E3C27A" stroke-width="4.6"/>' +
          '<circle cx="100" cy="137" r="4.2" fill="#E3C27A"/>';
        break;
      case 'space':
        s += '<path d="M58 128 Q64 114 100 114 Q136 114 142 128 L143 178 Q100 190 57 178 Z" fill="' + t + '"/>' +
          '<rect x="82" y="132" width="36" height="24" rx="6" fill="#B9C6D9"/>' +
          '<circle cx="100" cy="144" r="6" fill="#8FA9C9"/>' +
          '<path d="M64 124 Q100 114 136 124" fill="none" stroke="#B9C6D9" stroke-width="7"/>' +
          '<circle cx="126" cy="168" r="3.8" fill="#E8927C"/><circle cx="134" cy="159" r="3" fill="#F7D774"/>';
        break;
      case 'santacoat':
        s += '<path d="M60 130 Q66 116 100 116 Q134 116 140 130 L142 176 Q100 190 58 176 Z" fill="' + t + '"/>' +
          '<path d="M60 130 Q66 116 100 116 Q134 116 140 130" fill="none" stroke="#FFF7EE" stroke-width="7" stroke-linecap="round"/>' +
          '<rect x="92" y="118" width="16" height="64" fill="#FFF7EE" opacity="0.95"/>' +
          '<rect x="60" y="154" width="80" height="11" fill="#4F4A45"/>' +
          '<rect x="92" y="152" width="16" height="15" rx="2" fill="#F2C75C"/>' +
          '<g fill="#FFF7EE"><circle cx="68" cy="134" r="3.2"/><circle cx="132" cy="134" r="3.2"/></g>' +
          '<circle cx="100" cy="134" r="4" fill="#F2C75C"/>';
        break;
      case 'padding':
        s += '<path d="M60 128 Q66 112 100 112 Q134 112 140 128 L142 178 Q100 192 58 178 Z" fill="' + t + '"/>' +
          '<g stroke="' + dark + '" stroke-width="3.6" opacity="0.65">' +
          '<path d="M64 138 Q100 132 136 138"/><path d="M62 151 Q100 145 138 151"/><path d="M61 164 Q100 158 139 164"/></g>' +
          '<path d="M100 116 V186" stroke="' + dark + '" stroke-width="3.6" opacity="0.75"/>' +
          '<rect x="94" y="118" width="12" height="9" rx="2" fill="#F2C75C"/>' +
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
          '<path d="M78 140 Q76 126 82 120 M122 140 Q124 126 118 120" fill="none" stroke="' + dark + '" stroke-width="5" stroke-linecap="round"/>' +
          '<rect x="86" y="154" width="28" height="16" rx="3" fill="' + shade(t, -24) + '"/>' +
          '<path d="M100 120 V134" stroke="' + dark + '" stroke-width="3.2" opacity="0.7"/>';
        break;
      case 'cardigan':
        s += '<path d="M62 130 Q68 116 100 116 Q132 116 138 130 L140 176 Q100 188 60 176 Z" fill="#F8F3EA"/>' +
          '<path d="M62 130 Q68 116 90 116 L86 184 Q70 182 60 176 Z" fill="' + t + '"/>' +
          '<path d="M138 130 Q132 116 110 116 L114 184 Q130 182 140 176 Z" fill="' + t + '"/>' +
          '<path d="M90 116 L86 184 M110 116 L114 184" stroke="' + dark + '" stroke-width="3.4" opacity="0.7"/>' +
          '<g fill="' + dark + '"><circle cx="100" cy="140" r="3.8"/><circle cx="100" cy="153" r="3.8"/><circle cx="100" cy="166" r="3.8"/></g>';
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
    /* 1.11.0 치비 비율: 머리(폭 110)가 몸보다 넓어 뒤 레이어(날개·백팩)가 몸 뒤에 묻히므로
     * 몸 양옆/왼쪽으로 빠져나오도록 좌표를 다시 잡았습니다 (옛 표준 프레임 기준, anchorTransform 이 몸에 맞춤). */
    if (it.art === 'wings' && layer === 'back') {
      var wing = 'M89 121 Q64 108 40 114 Q24 116 16 127 Q22 133 31 130 Q20 140 18 146 Q26 152 38 149 Q30 160 29 167 Q46 170 58 162 Q74 158 87 152 Z';
      s += '<g class="acc-wings" opacity="0.97">' +
        '<path d="' + wing + '" fill="' + t + '" stroke="#FFFFFF" stroke-width="2.4" stroke-linejoin="round" stroke-opacity="0.5"/>' +
        '<g transform="translate(200 0) scale(-1 1)"><path d="' + wing + '" fill="' + t + '" stroke="#FFFFFF" stroke-width="2.4" stroke-linejoin="round" stroke-opacity="0.5"/></g>' +
        '<g fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" opacity="0.65">' +
        '<path d="M80 127 Q60 119 42 120"/><path d="M82 136 Q64 133 44 136"/>' +
        '<path d="M120 127 Q140 119 158 120"/><path d="M118 136 Q136 133 156 136"/></g>' +
        '</g>';
    }
    if (it.art === 'backpack' && layer === 'back') {
      s += '<rect x="24" y="122" width="38" height="56" rx="15" fill="' + t + '"/>' +
        '<path d="M24 138 Q24 122 42 122 Q59 122 59 138 L59 143 Q42 138 24 143 Z" fill="' + shade(t, 14) + '"/>' +
        '<path d="M25 141 Q42 136 59 141" fill="none" stroke="' + shade(t, -26) + '" stroke-width="2.6" stroke-linecap="round" opacity="0.6"/>' +
        '<rect x="32" y="153" width="26" height="17" rx="5" fill="#FFFFFF" opacity="0.45"/>' +
        '<circle cx="43" cy="144" r="3.2" fill="' + shade(t, -26) + '" opacity="0.85"/>';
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
        '<path d="M-4 0 L-19 -9 L-19 9 Z" fill="' + t + '"/>' +
        '<path d="M4 0 L19 -9 L19 9 Z" fill="' + t + '"/>' +
        '<circle cx="0" cy="0" r="5.6" fill="' + shade(t, -20) + '"/>' +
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
      s += '<path d="M80 124 Q100 138 120 124" fill="none" stroke="#C9A886" stroke-width="3.2"/>' +
        '<path d="M100 140 q-13 -2 -13 -12 q13 1 13 12 q0 -11 13 -12 q0 10 -13 12 Z" fill="' + t + '"/>' +
        '<path d="M100 140 v-11" stroke="#B97F63" stroke-width="3"/>';
    }
    if (it.art === 'starbrooch') {
      s += '<path d="' + starPath(112, 136, 9, 3.8) + '" fill="' + t + '" stroke="#E5B94E" stroke-width="1.2"/>' +
        '<circle cx="112" cy="136" r="2" fill="#FFF6D8"/>';
    }
    if (it.art === 'leafpin') {
      s += '<path d="' + starPath(88, 136, 13, 5.6, 5) + '" fill="' + t + '" transform="rotate(18 88 136)"/>' +
        '<path d="M88 147 q2 4 0 8" stroke="#8A5A3A" stroke-width="3.2" stroke-linecap="round" fill="none"/>';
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
      s += '<circle cx="82" cy="92" r="15" fill="#FFFFFF" fill-opacity="0.28" stroke="' + t + '" stroke-width="4.4"/>' +
        '<circle cx="118" cy="92" r="15" fill="#FFFFFF" fill-opacity="0.28" stroke="' + t + '" stroke-width="4.4"/>' +
        '<path d="M97 92 L103 92" stroke="' + t + '" stroke-width="4.4"/>';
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
      s += '<circle cx="82" cy="92" r="15" fill="#FFFFFF" fill-opacity="0.28" stroke="' + t + '" stroke-width="4.4"/>' +
        '<circle cx="118" cy="92" r="15" fill="#FFFFFF" fill-opacity="0.28" stroke="' + t + '" stroke-width="4.4"/>' +
        '<path d="M97 92 L103 92" stroke="' + t + '" stroke-width="4.4"/>' +
        '<g stroke="' + t + '" stroke-width="1.6" stroke-linecap="round" opacity="0.9">' +
        '<path d="M82 86 v12 M76.5 89 l11 6 M87.5 89 l-11 6"/>' +
        '<path d="M118 86 v12 M112.5 89 l11 6 M123.5 89 l-11 6"/></g>';
    } else if (it.art === 'ocean') {
      s += '<rect x="62" y="78" width="36" height="26" rx="11" fill="' + t + '" fill-opacity="0.42" stroke="' + t + '" stroke-width="4.4"/>' +
        '<rect x="102" y="78" width="36" height="26" rx="11" fill="' + t + '" fill-opacity="0.42" stroke="' + t + '" stroke-width="4.4"/>' +
        '<path d="M98 91 H102" stroke="' + t + '" stroke-width="4.4"/>' +
        '<path d="M62 91 H48 M138 91 H152" stroke="' + t + '" stroke-width="4.4"/>' +
        '<path d="M72 91 q5 -5 11 0 M112 91 q5 -5 11 0" fill="none" stroke="#FFFFFF" stroke-width="3" opacity="0.8"/>' +
        '<rect x="88" y="64" width="24" height="9" rx="4" fill="' + t + '"/>';
    } else if (it.art === 'shooting') {
      s += '<path d="' + starPath(82, 93, 17, 8) + '" fill="' + t + '"/>' +
        '<path d="' + starPath(118, 93, 17, 8) + '" fill="' + t + '"/>' +
        '<path d="M96 92 L104 92" stroke="' + t + '" stroke-width="4.2"/>' +
        '<g stroke="#FFF6D8" stroke-width="3.2" stroke-linecap="round" opacity="0.95">' +
        '<path d="M66 72 l-8 -8"/><path d="M62 82 l-9 -4"/></g>' +
        '<circle cx="64" cy="72" r="4.4" fill="#FFF6D8"/>';
    }
    s += '</g>';
    return s;
  }
  /* ── 캐릭터 앵커 (v1.8.0 js/characters.js CHAR_ART·anchorTransform 그대로) ── */
  var CHAR_ART = {
    rabbit: { eyes: [100, 98.6, 25.0], head: [100, 46, 110], body: [100, 144, 76] },
    cat: { eyes: [100, 98.6, 25.0], head: [100, 46, 110], body: [100, 144, 76] },
    dog: { eyes: [100, 98.6, 25.0], head: [100, 46, 110], body: [100, 144, 76] },
    bear: { eyes: [100, 98.6, 25.0], head: [100, 46, 110], body: [100, 144, 76] },
    fox: { eyes: [100, 98.6, 25.0], head: [100, 46, 110], body: [100, 144, 76] }
  };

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

  /* 아이템이 얹히는 레이어와 앵커 종류 */
  function slotInfo(slot, item) {
    if (slot === 'hat') return { anchor: 'head', layer: 'front' };
    if (slot === 'glasses') return { anchor: 'glasses', layer: 'front' };
    if (slot === 'top') return { anchor: 'body', layer: 'front' };
    /* accessory: 뒤 레이어(날개·백팩·후광)와 앞 레이어 */
    var back = item && (item.art === 'wings' || item.art === 'backpack' || item.art === 'halo');
    if (back) return { anchor: (item.art === 'halo') ? 'head' : 'body', layer: 'back' };
    return { anchor: 'body', layer: 'front' };
  }

  function markup(slot, itemId, layer) {
    var it = ND.itemById(itemId);
    if (!it) return '';
    if (slot === 'top') return topMarkup({ id: 'x' }, itemId);
    if (slot === 'hat') return hatMarkup({ id: 'x' }, itemId);
    if (slot === 'glasses') return glassesMarkup({ id: 'x' }, itemId);
    return accessoryMarkup({ id: 'x' }, itemId, layer);
  }

  ND.WearVector = {
    CHAR_ART: CHAR_ART,
    anchorTransform: anchorTransform,
    slotInfo: slotInfo,
    markup: markup
  };
})();
