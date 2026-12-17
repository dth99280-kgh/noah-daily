/* NOAH Daily — sound.js
 * Web Audio API로 만드는 부드러운 효과음. 설정에서 끌 수 있습니다.
 */
(function () {
  'use strict';

  var ND = window.ND = window.ND || {};

  var ctx = null;
  var enabled = true;
  var failed = false;

  function ensure() {
    if (failed) return null;
    try {
      if (!ctx) {
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) { failed = true; return null; }
        ctx = new AC();
      }
      if (ctx.state === 'suspended' && ctx.resume) ctx.resume();
      return ctx;
    } catch (e) {
      failed = true;
      return null;
    }
  }

  function tone(freq, startAt, dur, opts) {
    var c = ensure();
    if (!c) return;
    opts = opts || {};
    var osc = c.createOscillator();
    var gain = c.createGain();
    var filter = c.createBiquadFilter();
    filter.type = 'lowpass';
    filter.frequency.value = opts.cutoff || 4200;
    osc.type = opts.type || 'sine';
    osc.frequency.setValueAtTime(freq, c.currentTime + startAt);
    if (opts.slide) {
      osc.frequency.exponentialRampToValueAtTime(Math.max(60, opts.slide), c.currentTime + startAt + dur);
    }
    var peak = opts.gain === undefined ? 0.09 : opts.gain;
    var t0 = c.currentTime + startAt;
    gain.gain.setValueAtTime(0.0001, t0);
    gain.gain.exponentialRampToValueAtTime(peak, t0 + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(filter);
    filter.connect(gain);
    gain.connect(c.destination);
    osc.start(t0);
    osc.stop(t0 + dur + 0.05);
  }

  var Sound = {
    unlock: function () { ensure(); },
    setEnabled: function (v) { enabled = !!v; },
    get enabled() { return enabled; },

    play: function (name) {
      if (!enabled) return;
      switch (name) {
        case 'tap':
          tone(720, 0, 0.08, { type: 'sine', gain: 0.045 });
          break;
        case 'open':
          tone(520, 0, 0.12, { type: 'sine', gain: 0.05 });
          tone(680, 0.05, 0.16, { type: 'sine', gain: 0.04 });
          break;
        case 'complete':
          tone(659.25, 0, 0.18, { type: 'sine', gain: 0.075 });
          tone(880, 0.08, 0.26, { type: 'sine', gain: 0.065 });
          tone(1174.66, 0.16, 0.3, { type: 'sine', gain: 0.04 });
          break;
        case 'habit':
          tone(587.33, 0, 0.16, { type: 'sine', gain: 0.06 });
          tone(783.99, 0.07, 0.24, { type: 'sine', gain: 0.05 });
          break;
        case 'buy':
          tone(880, 0, 0.1, { type: 'triangle', gain: 0.06 });
          tone(1108.73, 0.06, 0.12, { type: 'triangle', gain: 0.055 });
          tone(1318.51, 0.13, 0.2, { type: 'sine', gain: 0.045 });
          break;
        case 'focus':
          tone(440, 0, 0.14, { type: 'sine', gain: 0.05 });
          tone(587.33, 0.09, 0.2, { type: 'sine', gain: 0.045 });
          break;
        case 'focusend':
          tone(523.25, 0, 0.22, { type: 'sine', gain: 0.07 });
          tone(659.25, 0.14, 0.26, { type: 'sine', gain: 0.065 });
          tone(783.99, 0.3, 0.32, { type: 'sine', gain: 0.055 });
          tone(1046.5, 0.48, 0.5, { type: 'sine', gain: 0.045 });
          break;
        case 'breakend':
          tone(880, 0, 0.18, { type: 'triangle', gain: 0.055 });
          tone(659.25, 0.16, 0.3, { type: 'triangle', gain: 0.05 });
          break;
        case 'levelup':
          tone(523.25, 0, 0.2, { type: 'sine', gain: 0.06 });
          tone(659.25, 0.1, 0.2, { type: 'sine', gain: 0.06 });
          tone(783.99, 0.2, 0.26, { type: 'sine', gain: 0.06 });
          tone(1046.5, 0.32, 0.4, { type: 'sine', gain: 0.05 });
          break;
        case 'error':
          tone(320, 0, 0.14, { type: 'sine', gain: 0.05, slide: 220 });
          break;
        case 'delete':
          tone(420, 0, 0.12, { type: 'sine', gain: 0.045, slide: 300 });
          break;
        default:
          tone(600, 0, 0.08, { gain: 0.04 });
      }
    }
  };

  ND.Sound = Sound;
})();
