/*
 * editor.js - the drag-and-drop user interface of the layout editor (module M05 LAYOUT).
 *
 * Everything about the file format lives in layout_core.js; this file only draws and edits.
 * Drag and drop uses Pointer Events (mouse, pen and touch alike) rather than the HTML5 drag-and-drop API, which
 * cannot drag SVG elements and gives no position while dragging. The HTML5 API is used for one thing only: dropping
 * a .layout.json file from the file explorer onto the page.
 */
(function () {
  'use strict';

  var C = window.LayoutCore;
  var SVGNS = 'http://www.w3.org/2000/svg';
  var VIEW_PAD = 16;          // mm of free space around the housing in "Zoom to fit"
  var UNDO_LIMIT = 200;
  // Embed mode: the app shows the editor in a frame and takes the result as messages (README, "Embed mode").
  var EMBED = /(?:^|[?&])embed=1(?:&|$)/.test(window.location.search) && window.parent !== window;

  var $ = function (id) { return document.getElementById(id); };
  var svg = $('canvas');

  var state = {
    layout: null,
    settings: { margin: C.DEFAULTS.marginMm, grid: C.DEFAULTS.gridMm },
    selected: null,           // {type: 'cell', key: 'k,j'} | {type: 'sensor', id: '...'}
    undo: [],
    redo: [],
    view: { x: 0, y: 0, w: 100, h: 100 },
    fileName: '',
    dirty: false,
    loadIssues: null,         // byte-level findings of the opened file, shown until the first edit
    drag: null,
    frame: 0
  };

  // ---------------------------------------------------------------------------------------------------------------
  // helpers

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (ch) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch];
    });
  }

  function num(id) {
    var v = parseFloat($(id).value);
    return isFinite(v) ? v : NaN;
  }

  function int(id) {
    var v = Number($(id).value);
    return Number.isInteger(v) ? v : NaN;
  }

  function cellKey(c) { return c.k + ',' + c.j; }

  function findCell(key) {
    var cells = state.layout.cells || [];
    for (var i = 0; i < cells.length; i++) if (cellKey(cells[i]) === key) return cells[i];
    return null;
  }

  function findCellById(id) {
    var cells = state.layout.cells || [];
    for (var i = 0; i < cells.length; i++) if (cells[i].id === id) return cells[i];
    return null;
  }

  function findSensor(id) {
    var s = state.layout.sensors || [];
    for (var i = 0; i < s.length; i++) if (s[i].id === id) return s[i];
    return null;
  }

  /** Body values for drawing: the file's values, or editor defaults when the body lacks them. */
  function bodyView() {
    var b = C.getBody(state.layout);
    var d = b.diameter || C.DEFAULTS.cellDiameterMm;
    var w = b.width;
    var h = b.height;
    if (w === null || h === null) {
      var maxX = 0;
      var maxY = 0;
      (state.layout.cells || []).forEach(function (c) {
        maxX = Math.max(maxX, c.x_mm + d / 2);
        maxY = Math.max(maxY, c.y_mm + d / 2);
      });
      w = w || Math.max(maxX + state.settings.margin, d);
      h = h || Math.max(maxY + state.settings.margin, d);
    }
    return { d: d, r: d / 2, s: b.spacing !== null ? b.spacing : C.DEFAULTS.spacingMm, w: w, h: h };
  }

  function groupColor(k, ns, light) {
    // golden-angle steps keep neighbouring groups apart in hue for any Ns
    var hue = (200 + (k - 1) * 137.508) % 360;
    return 'hsl(' + Math.round(hue) + ', 70%, ' + (light ? 82 : 45) + '%)';
  }

  function snap(v) {
    var g = state.settings.grid;
    return C.round2(g > 0 ? Math.round(v / g) * g : v);
  }

  function toSvgPoint(clientX, clientY) {
    var pt = svg.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    var ctm = svg.getScreenCTM();
    return ctm ? pt.matrixTransform(ctm.inverse()) : { x: 0, y: 0 };
  }

  /** Client coordinates to layout millimetres (y up, origin at the housing's lower-left corner). */
  function toMm(clientX, clientY) {
    var p = toSvgPoint(clientX, clientY);
    return { x: p.x, y: bodyView().h - p.y };
  }

  function overElement(clientX, clientY, selector) {
    var el = document.elementFromPoint(clientX, clientY);
    return el ? el.closest(selector) : null;
  }

  function uniqueId(prefix, taken) {
    var n = 1;
    while (taken[prefix + n]) n++;
    return prefix + n;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // undo and changes

  function snapshot() { return JSON.stringify(state.layout); }

  function commit(before) {
    if (before === snapshot()) return;
    state.undo.push(before);
    if (state.undo.length > UNDO_LIMIT) state.undo.shift();
    state.redo = [];
    state.dirty = true;
    state.loadIssues = null;
  }

  function change(fn) {
    var before = snapshot();
    fn();
    commit(before);
    render();
  }

  function undo() {
    if (!state.undo.length) return;
    state.redo.push(snapshot());
    state.layout = JSON.parse(state.undo.pop());
    state.dirty = true;
    keepSelectionValid();
    syncSettings();
    render();
  }

  function redo() {
    if (!state.redo.length) return;
    state.undo.push(snapshot());
    state.layout = JSON.parse(state.redo.pop());
    state.dirty = true;
    keepSelectionValid();
    syncSettings();
    render();
  }

  function keepSelectionValid() {
    var s = state.selected;
    if (!s) return;
    if (s.type === 'cell' && !findCell(s.key)) state.selected = null;
    if (s.type === 'sensor' && !findSensor(s.id)) state.selected = null;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // settings panel

  function syncSettings() {
    var L = state.layout;
    var b = bodyView();
    $('in-ns').value = L.ns;
    $('in-np').value = L.np;
    $('in-diam').value = C.round2(b.d);
    $('in-spacing').value = C.round2(b.s);
    $('in-width').value = C.round2(b.w);
    $('in-height').value = C.round2(b.h);
    $('in-margin').value = state.settings.margin;
    $('in-grid').value = state.settings.grid;
    if (!state.fileName) state.fileName = L.ns + 's' + L.np + 'p_custom.layout.json';
    $('in-name').value = state.fileName;
  }

  function readSettings() {
    var s = {
      ns: int('in-ns'), np: int('in-np'), d: num('in-diam'), sp: num('in-spacing'),
      w: num('in-width'), h: num('in-height'), margin: num('in-margin'), grid: num('in-grid')
    };
    var lim = C.LIMITS;
    if (!(s.ns >= lim.nsMin && s.ns <= lim.nsMax)) return 'Ns must be an integer from ' + lim.nsMin + ' to ' + lim.nsMax + '.';
    if (!(s.np >= lim.npMin && s.np <= lim.npMax)) return 'Np must be an integer from ' + lim.npMin + ' to ' + lim.npMax + '.';
    if (!(s.d > 0) || !(s.sp >= 0) || !(s.w > 0) || !(s.h > 0) || !(s.margin >= 0) || !(s.grid >= 0)) {
      return 'Diameter, housing size must be positive; spacing, margin and grid must not be negative.';
    }
    return s;
  }

  function applySettings() {
    var s = readSettings();
    if (typeof s === 'string') { alert(s); return; }
    var L = state.layout;
    var dropped = (L.cells || []).filter(function (c) { return c.k > s.ns || c.j > s.np; });
    if (dropped.length && !confirm(dropped.length + ' placed cell(s) lie outside the new Ns x Np and will be removed, ' +
      'with the sensors attached to them. Continue?')) return;
    state.settings.margin = s.margin;
    state.settings.grid = s.grid;
    change(function () {
      var gone = {};
      dropped.forEach(function (c) { gone[c.id] = true; });
      L.ns = s.ns;
      L.np = s.np;
      L.cells = (L.cells || []).filter(function (c) { return !(c.k > s.ns || c.j > s.np); });
      L.sensors = (L.sensors || []).filter(function (x) { return !(typeof x.at === 'string' && gone[x.at]); });
      C.setBody(L, s.d, s.sp, s.w, s.h);
    });
    if (/^\d+s\d+p_custom\.layout\.json$/.test(state.fileName)) {
      state.fileName = s.ns + 's' + s.np + 'p_custom.layout.json';
      $('in-name').value = state.fileName;
    }
    keepSelectionValid();
    render();
  }

  // ---------------------------------------------------------------------------------------------------------------
  // drawing

  /** Thermal preview of the current layout, or null when it is switched off or cannot be computed. */
  function thermalPreview() {
    var q = parseFloat($('th-q').value);
    var amb = parseFloat($('th-amb').value);
    var k = parseFloat($('th-k').value);
    if (!isFinite(q) || !isFinite(amb) || !(k > 0)) return { error: 'Enter heat, ambient and gap k.' };
    var net = C.thermalNetwork(state.layout, { kGap: k, basePlate: $('th-base').checked });
    if (net.error) return { error: net.error };
    if (!net.ids.length) return { error: 'No placed cells.' };
    var temps = C.thermalSteady(net, net.ids.map(function () { return q; }), amb);
    var byKey = {};
    var lo = Infinity, hi = -Infinity, hot = '', cold = '';
    temps.forEach(function (t, i) {
      byKey[net.keys[i]] = t;
      if (t > hi) { hi = t; hot = net.ids[i]; }
      if (t < lo) { lo = t; cold = net.ids[i]; }
    });
    return { byKey: byKey, min: lo, max: hi, hot: hot, cold: cold, n: temps.length, q: q, amb: amb };
  }

  function tempColour(t, lo, hi) {
    var u = hi - lo > 1e-9 ? (t - lo) / (hi - lo) : 0.5;
    return 'hsl(' + Math.round(220 * (1 - u)) + ', 75%, 74%)';
  }

  function sensorPositions() {
    var b = bodyView();
    var perCell = {};
    var out = {};
    (state.layout.sensors || []).forEach(function (s) {
      if (typeof s.at === 'string') {
        var c = findCellById(s.at);
        if (!c) return;
        var n = perCell[s.at] || 0;
        perCell[s.at] = n + 1;
        var ang = Math.PI / 4 + n * Math.PI / 2;
        out[s.id] = { x: c.x_mm + Math.cos(ang) * b.r * 0.6, y: c.y_mm + Math.sin(ang) * b.r * 0.6 };
      } else if (s.at && typeof s.at === 'object') {
        out[s.id] = { x: s.at.x_mm, y: s.at.y_mm };
      }
    });
    return out;
  }

  function draw() {
    var L = state.layout;
    var b = bodyView();
    var H = b.h;
    var Y = function (y) { return H - y; };
    var v = state.view;
    svg.setAttribute('viewBox', [v.x, v.y, v.w, v.h].join(' '));

    var parts = [];
    // grid every 10 mm inside the housing
    for (var gx = 10; gx < b.w; gx += 10) parts.push('<line class="gridline" x1="' + gx + '" y1="0" x2="' + gx + '" y2="' + H + '"/>');
    for (var gy = 10; gy < b.h; gy += 10) parts.push('<line class="gridline" x1="0" y1="' + Y(gy) + '" x2="' + b.w + '" y2="' + Y(gy) + '"/>');
    parts.unshift('<rect class="housing" x="0" y="0" width="' + b.w + '" height="' + H + '"/>');
    parts.push('<text class="dim" x="0" y="-2">housing ' + C.round2(b.w) + ' x ' + C.round2(b.h) +
      ' mm, cell diameter ' + C.round2(b.d) + ' mm, spacing ' + C.round2(b.s) + ' mm</text>');

    // group bus lines (cells of one series group in j order) and the series path between group centres
    var groups = {};
    (L.cells || []).forEach(function (c) { (groups[c.k] = groups[c.k] || []).push(c); });
    var centres = [];
    for (var k = 1; k <= L.ns; k++) {
      var g = (groups[k] || []).slice().sort(function (p, q) { return p.j - q.j; });
      if (!g.length) continue;
      if (g.length > 1) {
        parts.push('<polyline class="bus" points="' + g.map(function (c) { return c.x_mm + ',' + Y(c.y_mm); }).join(' ') + '"/>');
      }
      var cx = 0, cy = 0, minX = Infinity, minY = 0;
      g.forEach(function (c) {
        cx += c.x_mm; cy += c.y_mm;
        if (c.x_mm < minX) { minX = c.x_mm; minY = c.y_mm; }
      });
      centres.push({ k: k, x: cx / g.length, y: cy / g.length, minX: minX, minY: minY });
    }
    if (centres.length > 1) {
      parts.push('<polyline class="series" points="' + centres.map(function (p) { return p.x + ',' + Y(p.y); }).join(' ') + '"/>');
    }
    centres.forEach(function (p) {
      if (p.k === 1 || p.k === L.ns) {
        parts.push('<text class="terminal" text-anchor="end" x="' + (p.minX - b.r - 1) + '" y="' + (Y(p.minY) + 1.2) + '">' +
          (p.k === 1 ? '+ ' : '') + (p.k === L.ns && p.k !== 1 ? '- ' : '') + 'k=' + p.k + '</text>');
      }
    });

    // cells
    var flags = C.geometryFlags(L);
    var sel = state.selected;
    var th = $('th-colour').checked ? thermalPreview() : null;
    if (th && th.error) th = null;
    (L.cells || []).forEach(function (c) {
      var key = cellKey(c);
      var cls = 'cell';
      if (flags.bad[key]) cls += ' bad';
      else if (flags.warn[key]) cls += ' warn';
      if (sel && sel.type === 'cell' && sel.key === key) cls += ' selected';
      parts.push('<g data-kind="cell" data-key="' + key + '"><title>' + esc(c.id) + ' (k ' + c.k + ', j ' + c.j + ') at ' +
        c.x_mm + ', ' + c.y_mm + ' mm</title><circle class="' + cls + '" cx="' + c.x_mm + '" cy="' + Y(c.y_mm) + '" r="' + b.r +
        '" fill="' + (th && th.byKey[key] !== undefined ? tempColour(th.byKey[key], th.min, th.max) : groupColor(c.k, L.ns, true)) +
        '"/><text class="cell-label" x="' + c.x_mm + '" y="' + Y(c.y_mm) + '">' + c.k + '-' + c.j + '</text>' +
        (th && th.byKey[key] !== undefined ? '<text class="cell-temp" x="' + c.x_mm + '" y="' + (Y(c.y_mm) + 4.6) + '">' +
          th.byKey[key].toFixed(1) + ' C</text>' : '') + '</g>');
    });

    // sensors
    var pos = sensorPositions();
    (L.sensors || []).forEach(function (s) {
      var p = pos[s.id];
      if (!p) return;
      var cls = 'sensor-mark ' + (s.kind === 'voltage' ? 'voltage' : 'temperature');
      if (sel && sel.type === 'sensor' && sel.id === s.id) cls += ' selected';
      var size = Math.max(b.r * 0.42, 3);
      parts.push('<g data-kind="sensor" data-id="' + esc(s.id) + '"><title>' + esc(s.id) + ' (' + esc(s.kind) + ') at ' +
        esc(typeof s.at === 'string' ? 'cell ' + s.at : C.round2(p.x) + ', ' + C.round2(p.y) + ' mm') + '</title><rect class="' + cls +
        '" x="' + (p.x - size / 2) + '" y="' + (Y(p.y) - size / 2) + '" width="' + size + '" height="' + size + '" rx="0.8"/>' +
        '<text class="sensor-label" x="' + p.x + '" y="' + Y(p.y) + '">' + (s.kind === 'voltage' ? 'V' : 'T') + '</text></g>');
    });

    svg.innerHTML = parts.join('');
  }

  function drawPalette() {
    var L = state.layout;
    var list = C.unplaced(L);
    $('unplaced-count').textContent = list.length ? '(' + list.length + ')' : '(none)';
    $('tokens-cells').innerHTML = list.map(function (p) {
      return '<div class="token cell-token" data-k="' + p.k + '" data-j="' + p.j + '" style="background:' +
        groupColor(p.k, L.ns, true) + '" title="Series group ' + p.k + ', cell ' + p.j + '">' + p.k + '-' + p.j + '</div>';
    }).join('');
  }

  function drawProps() {
    var box = $('props');
    var sel = state.selected;
    if (!sel) { box.innerHTML = '<p class="hint">Click a cell or a sensor.</p>'; return; }
    if (sel.type === 'cell') {
      var c = findCell(sel.key);
      if (!c) { box.innerHTML = ''; return; }
      box.innerHTML =
        '<label>Cell id<input id="p-id" type="text" spellcheck="false" value="' + esc(c.id) + '"></label>' +
        '<label>Series group k<input id="p-k" type="number" step="1" min="1" max="' + state.layout.ns + '" value="' + c.k + '"></label>' +
        '<label>Cell j in group<input id="p-j" type="number" step="1" min="1" max="' + state.layout.np + '" value="' + c.j + '"></label>' +
        '<label>x, mm<input id="p-x" type="number" step="0.01" value="' + c.x_mm + '"></label>' +
        '<label>y, mm<input id="p-y" type="number" step="0.01" value="' + c.y_mm + '"></label>' +
        '<label>Rotation, deg<input id="p-rot" type="number" step="1" placeholder="none" value="' +
        (c.rotation_deg === undefined ? '' : c.rotation_deg) + '"></label>' +
        '<p class="hint">A k or j that another cell holds swaps the two cells\' assignments.</p>' +
        '<div class="row-buttons"><button id="p-remove" class="danger">Remove from housing</button></div>';
      ['p-id', 'p-k', 'p-j', 'p-x', 'p-y', 'p-rot'].forEach(function (id) { $(id).addEventListener('change', applyCellProps); });
      $('p-remove').addEventListener('click', removeSelected);
    } else {
      var s = findSensor(sel.id);
      if (!s) { box.innerHTML = ''; return; }
      var atCell = typeof s.at === 'string';
      var opts = '<option value="">(free position)</option>' + (state.layout.cells || []).slice().sort(function (p, q) {
        return p.k - q.k || p.j - q.j;
      }).map(function (c) {
        return '<option value="' + esc(c.id) + '"' + (atCell && s.at === c.id ? ' selected' : '') + '>' + esc(c.id) +
          ' (' + c.k + '-' + c.j + ')</option>';
      }).join('');
      box.innerHTML =
        '<label>Sensor id<input id="p-id" type="text" spellcheck="false" value="' + esc(s.id) + '"></label>' +
        '<label>Kind<select id="p-kind"><option value="temperature"' + (s.kind === 'temperature' ? ' selected' : '') +
        '>temperature</option><option value="voltage"' + (s.kind === 'voltage' ? ' selected' : '') + '>voltage</option></select></label>' +
        '<label>At cell<select id="p-at">' + opts + '</select></label>' +
        (atCell ? '' :
          '<label>x, mm<input id="p-x" type="number" step="0.01" value="' + (s.at ? s.at.x_mm : '') + '"></label>' +
          '<label>y, mm<input id="p-y" type="number" step="0.01" value="' + (s.at ? s.at.y_mm : '') + '"></label>') +
        '<div class="row-buttons"><button id="p-remove" class="danger">Delete sensor</button></div>';
      ['p-id', 'p-kind', 'p-at', 'p-x', 'p-y'].forEach(function (id) { if ($(id)) $(id).addEventListener('change', applySensorProps); });
      $('p-remove').addEventListener('click', removeSelected);
    }
  }

  function drawChecks() {
    var L = state.layout;
    var res = C.validate(L);
    var text = C.serialize(L);
    var list = [];
    if (state.loadIssues) {
      state.loadIssues.errors.concat(state.loadIssues.warnings).forEach(function (x) {
        if (x.code.indexOf('BYTES') >= 0 || x.code === 'W_NOT_CANONICAL' || x.code === 'W_ABS_PATH' || x.code === 'W_TIMESTAMP') {
          list.push({ level: x.code.charAt(0) === 'E' ? 'error' : 'warning', msg: 'Opened file: ' + x.msg, ref: null });
        }
      });
    }
    res.errors.forEach(function (x) { list.push({ level: 'error', msg: x.msg, ref: x.ref }); });
    res.warnings.forEach(function (x) { list.push({ level: 'warning', msg: x.msg, ref: x.ref }); });
    if (!list.length) list.push({ level: 'ok', msg: 'All header and geometry checks pass.', ref: null });
    $('checks').innerHTML = list.map(function (x) {
      var ref = x.ref && /^\d+,\d+$/.test(x.ref) ? ' data-ref="' + x.ref + '"' : '';
      return '<li class="' + x.level + '"' + ref + '>' + esc(x.msg) + '</li>';
    }).join('');
    $('check-summary').textContent = '(' + res.errors.length + ' errors, ' + res.warnings.length + ' warnings)';
    $('sha').textContent = C.sha256Hex(text);
    var placed = (L.cells || []).length;
    $('status').textContent = placed + ' of ' + (L.ns * L.np) + ' cells placed  |  ' + (L.sensors || []).length +
      ' sensor(s)  |  ' + res.errors.length + ' error(s), ' + res.warnings.length + ' warning(s)  |  ' +
      text.length + ' characters' + (state.dirty ? '  |  unsaved changes' : '');
    $('btn-save').disabled = res.errors.length > 0;
    $('btn-export-th').disabled = res.errors.length > 0;
    $('btn-undo').disabled = !state.undo.length;
    $('btn-redo').disabled = !state.redo.length;
  }

  function drawThermal() {
    var th = thermalPreview();
    var src = C.THERMAL.source === 'priors' ? 'prior parameters (not yet identified)' : 'identified parameters';
    if (th.error) { $('th-result').textContent = th.error; return; }
    $('th-result').textContent = 'Steady state with ' + th.q + ' W per cell at ' + th.amb + ' degC: hottest ' + th.hot + ' ' +
      th.max.toFixed(1) + ' degC, coolest ' + th.cold + ' ' + th.min.toFixed(1) + ' degC, spread ' + (th.max - th.min).toFixed(1) +
      ' K (' + th.n + ' cells, ' + src + ').';
  }

  /**
   * The SHA-256 of the thermal network file an export would write, and in embed mode (?embed=1) the message to the
   * parent window. Called after every change of the layout or of the thermal options.
   */
  function updateOutputs() {
    var res = C.validate(state.layout);
    var th = res.errors.length ? { error: 'layout errors' } : thermalNetworkFile();
    $('th-sha').textContent = th.error ? '-' : th.sha256;
    if (!EMBED) return;
    var ok = !res.errors.length;
    var layoutText = ok ? C.serialize(state.layout) : null;
    window.parent.postMessage({
      type: 'bms-sils/layout-editor',
      version: 1,
      layout_text: layoutText,
      layout_sha256: ok ? C.sha256Hex(layoutText) : null,
      thermal_text: th.error ? null : th.text,
      thermal_sha256: th.error ? null : th.sha256,
      errors: res.errors.length,
      warnings: res.warnings.length
    }, '*');
  }

  function render() {
    draw();
    drawPalette();
    drawProps();
    drawChecks();
    drawThermal();
    updateOutputs();
  }

  /** During a drag only the canvas is redrawn, once per animation frame. */
  function renderCanvasSoon() {
    if (state.frame) return;
    state.frame = requestAnimationFrame(function () { state.frame = 0; draw(); });
  }

  function fitView() {
    var b = bodyView();
    state.view = { x: -VIEW_PAD, y: -VIEW_PAD, w: b.w + 2 * VIEW_PAD, h: b.h + 2 * VIEW_PAD };
    draw();
  }

  // ---------------------------------------------------------------------------------------------------------------
  // property edits

  function applyCellProps() {
    var c = findCell(state.selected.key);
    if (!c) return;
    var L = state.layout;
    var id = $('p-id').value.trim();
    var k = Number($('p-k').value);
    var j = Number($('p-j').value);
    var x = parseFloat($('p-x').value);
    var y = parseFloat($('p-y').value);
    var rotText = $('p-rot').value.trim();
    if (!id) { alert('A cell id cannot be empty.'); render(); return; }
    if (!Number.isInteger(k) || k < 1 || k > L.ns || !Number.isInteger(j) || j < 1 || j > L.np) {
      alert('k must be 1..' + L.ns + ' and j 1..' + L.np + '.'); render(); return;
    }
    if (!isFinite(x) || !isFinite(y)) { alert('x and y must be numbers.'); render(); return; }
    if (rotText !== '' && !isFinite(parseFloat(rotText))) { alert('Rotation must be a number or empty.'); render(); return; }
    var clash = findCellById(id);
    if (clash && clash !== c) { alert('Another cell already uses the id "' + id + '".'); render(); return; }
    change(function () {
      if (id !== c.id) {
        (L.sensors || []).forEach(function (s) { if (s.at === c.id) s.at = id; });
        c.id = id;
      }
      if (k !== c.k || j !== c.j) {
        var other = findCell(k + ',' + j);
        if (other) { other.k = c.k; other.j = c.j; }
        c.k = k;
        c.j = j;
      }
      c.x_mm = C.round2(x);
      c.y_mm = C.round2(y);
      if (rotText === '') delete c.rotation_deg;
      else c.rotation_deg = C.round2(parseFloat(rotText));
    });
    state.selected = { type: 'cell', key: cellKey(c) };
    render();
  }

  function applySensorProps() {
    var s = findSensor(state.selected.id);
    if (!s) return;
    var id = $('p-id').value.trim();
    if (!id) { alert('A sensor id cannot be empty.'); render(); return; }
    var clash = findSensor(id);
    if (clash && clash !== s) { alert('Another sensor already uses the id "' + id + '".'); render(); return; }
    var at = $('p-at').value;
    var pos = sensorPositions()[s.id];
    change(function () {
      s.id = id;
      s.kind = $('p-kind').value;
      if (at) {
        s.at = at;
      } else if (typeof s.at === 'string') {
        s.at = { x_mm: C.round2(pos ? pos.x : 0), y_mm: C.round2(pos ? pos.y : 0) };
      } else {
        var x = parseFloat($('p-x') ? $('p-x').value : NaN);
        var y = parseFloat($('p-y') ? $('p-y').value : NaN);
        if (isFinite(x) && isFinite(y)) s.at = { x_mm: C.round2(x), y_mm: C.round2(y) };
      }
    });
    state.selected = { type: 'sensor', id: id };
    render();
  }

  function removeSelected() {
    var sel = state.selected;
    if (!sel) return;
    var L = state.layout;
    if (sel.type === 'cell') {
      var c = findCell(sel.key);
      if (!c) return;
      var attached = (L.sensors || []).filter(function (s) { return s.at === c.id; });
      change(function () {
        L.cells = L.cells.filter(function (x) { return x !== c; });
        // a sensor on a removed cell keeps its place as a free position
        var pos = { x_mm: c.x_mm, y_mm: c.y_mm };
        attached.forEach(function (s) { s.at = { x_mm: pos.x_mm, y_mm: pos.y_mm }; });
      });
    } else {
      change(function () {
        L.sensors = (L.sensors || []).filter(function (s) { return s.id !== sel.id; });
      });
    }
    state.selected = null;
    render();
  }

  // ---------------------------------------------------------------------------------------------------------------
  // drag and drop: palette -> canvas

  function startPaletteDrag(e, token) {
    if (e.button !== 0) return;
    e.preventDefault();
    var ghost = token.cloneNode(true);
    ghost.classList.add('ghost');
    ghost.style.left = e.clientX + 'px';
    ghost.style.top = e.clientY + 'px';
    document.body.appendChild(ghost);
    state.drag = token.dataset.sensor
      ? { type: 'new-sensor', kind: token.dataset.sensor, ghost: ghost }
      : { type: 'new-cell', k: Number(token.dataset.k), j: Number(token.dataset.j), ghost: ghost };
    window.addEventListener('pointermove', movePaletteDrag);
    window.addEventListener('pointerup', endPaletteDrag);
    window.addEventListener('pointercancel', cancelPaletteDrag);
  }

  function movePaletteDrag(e) {
    var d = state.drag;
    if (!d || !d.ghost) return;
    d.ghost.style.left = e.clientX + 'px';
    d.ghost.style.top = e.clientY + 'px';
  }

  function cancelPaletteDrag() {
    var d = state.drag;
    if (d && d.ghost) d.ghost.remove();
    state.drag = null;
    window.removeEventListener('pointermove', movePaletteDrag);
    window.removeEventListener('pointerup', endPaletteDrag);
    window.removeEventListener('pointercancel', cancelPaletteDrag);
  }

  function endPaletteDrag(e) {
    var d = state.drag;
    cancelPaletteDrag();
    if (!d || !overElement(e.clientX, e.clientY, '#canvas')) return;
    var mm = toMm(e.clientX, e.clientY);
    var L = state.layout;
    if (d.type === 'new-cell') {
      var taken = {};
      (L.cells || []).forEach(function (c) { taken[c.id] = true; });
      var id = C.cellId(d.k, d.j);
      if (taken[id]) id = uniqueId(id + '_', taken);
      var cell = { k: d.k, j: d.j, id: id, x_mm: snap(mm.x), y_mm: snap(mm.y) };
      change(function () { L.cells = (L.cells || []).concat([cell]); });
      state.selected = { type: 'cell', key: cellKey(cell) };
    } else {
      var used = {};
      (L.sensors || []).forEach(function (s) { used[s.id] = true; });
      var sid = uniqueId(d.kind === 'voltage' ? 'v' : 't', used);
      var hit = cellAt(mm);
      var sensor = { id: sid, kind: d.kind, at: hit ? hit.id : { x_mm: snap(mm.x), y_mm: snap(mm.y) } };
      change(function () { L.sensors = (L.sensors || []).concat([sensor]); });
      state.selected = { type: 'sensor', id: sid };
    }
    render();
  }

  function cellAt(mm, except) {
    var r = bodyView().r;
    var best = null;
    var bestDist = Infinity;
    (state.layout.cells || []).forEach(function (c) {
      if (c === except) return;
      var dist = Math.hypot(c.x_mm - mm.x, c.y_mm - mm.y);
      if (dist <= r && dist < bestDist) { best = c; bestDist = dist; }
    });
    return best;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // drag and drop on the canvas: move cells and sensors, pan the view

  function onCanvasDown(e) {
    if (e.button !== 0 && e.button !== 1) return;
    svg.focus();
    var target = e.target.closest('[data-kind]');
    var mm = toMm(e.clientX, e.clientY);
    if (target && e.button === 0) {
      if (target.dataset.kind === 'cell') {
        var c = findCell(target.dataset.key);
        state.selected = { type: 'cell', key: target.dataset.key };
        state.drag = { type: 'cell', cell: c, before: snapshot(), dx: mm.x - c.x_mm, dy: mm.y - c.y_mm, moved: false };
      } else {
        var s = findSensor(target.dataset.id);
        var p = sensorPositions()[s.id];
        state.selected = { type: 'sensor', id: s.id };
        state.drag = { type: 'sensor', sensor: s, before: snapshot(), dx: mm.x - p.x, dy: mm.y - p.y, moved: false };
      }
      render();
    } else {
      state.selected = null;
      var ctm = svg.getScreenCTM();
      state.drag = { type: 'pan', x: e.clientX, y: e.clientY, view: Object.assign({}, state.view), scale: ctm ? ctm.a : 1 };
      render();
    }
    svg.setPointerCapture(e.pointerId);
    e.preventDefault();
  }

  function isCanvasDrag(d) {
    return !!d && (d.type === 'cell' || d.type === 'sensor' || d.type === 'pan');
  }

  function onCanvasMove(e) {
    var d = state.drag;
    if (!isCanvasDrag(d)) return; // palette drags are handled by the window listeners
    if (d.type === 'pan') {
      state.view.x = d.view.x - (e.clientX - d.x) / d.scale;
      state.view.y = d.view.y - (e.clientY - d.y) / d.scale;
      renderCanvasSoon();
      return;
    }
    var mm = toMm(e.clientX, e.clientY);
    var x = snap(mm.x - d.dx);
    var y = snap(mm.y - d.dy);
    if (d.type === 'cell') {
      d.cell.x_mm = x;
      d.cell.y_mm = y;
    } else {
      d.sensor.at = { x_mm: x, y_mm: y };
    }
    d.moved = true;
    $('palette').classList.toggle('drop-target', !!overElement(e.clientX, e.clientY, '#palette'));
    renderCanvasSoon();
  }

  function onCanvasUp(e) {
    var d = state.drag;
    if (!isCanvasDrag(d)) return;
    state.drag = null;
    $('palette').classList.remove('drop-target');
    if (svg.hasPointerCapture(e.pointerId)) svg.releasePointerCapture(e.pointerId);
    if (!d || d.type === 'pan') return;
    var L = state.layout;
    if (overElement(e.clientX, e.clientY, '#palette')) {
      // dropped back on the palette: the cell becomes unplaced, the sensor is deleted
      state.layout = JSON.parse(d.before);
      if (d.type === 'cell') {
        state.selected = { type: 'cell', key: cellKey(d.cell) };
      }
      var before = d.before;
      removeSelected();
      // removeSelected committed against the restored layout; keep one undo step for the whole drag
      if (state.undo.length && state.undo[state.undo.length - 1] !== before) state.undo.push(before);
      return;
    }
    if (d.type === 'sensor' && d.moved) {
      var hit = cellAt({ x: d.sensor.at.x_mm, y: d.sensor.at.y_mm });
      if (hit) d.sensor.at = hit.id;
    }
    if (d.moved) commit(d.before);
    render();
  }

  function onWheel(e) {
    e.preventDefault();
    var p = toSvgPoint(e.clientX, e.clientY);
    var f = e.deltaY > 0 ? 1.15 : 1 / 1.15;
    var v = state.view;
    v.x = p.x - (p.x - v.x) * f;
    v.y = p.y - (p.y - v.y) * f;
    v.w *= f;
    v.h *= f;
    draw();
  }

  // ---------------------------------------------------------------------------------------------------------------
  // keyboard

  function onKey(e) {
    var tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
    var ctrl = e.ctrlKey || e.metaKey;
    if (ctrl && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); if (e.shiftKey) redo(); else undo(); return; }
    if (ctrl && (e.key === 'y' || e.key === 'Y')) { e.preventDefault(); redo(); return; }
    if (ctrl && (e.key === 's' || e.key === 'S')) { e.preventDefault(); save(); return; }
    var sel = state.selected;
    if (!sel) return;
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); removeSelected(); return; }
    var step = (state.settings.grid > 0 ? state.settings.grid : 0.5) * (e.shiftKey ? 10 : 1);
    var dx = { ArrowLeft: -step, ArrowRight: step }[e.key] || 0;
    var dy = { ArrowDown: -step, ArrowUp: step }[e.key] || 0;
    if (!dx && !dy) return;
    e.preventDefault();
    change(function () {
      if (sel.type === 'cell') {
        var c = findCell(sel.key);
        c.x_mm = C.round2(c.x_mm + dx);
        c.y_mm = C.round2(c.y_mm + dy);
      } else {
        var s = findSensor(sel.id);
        var p = sensorPositions()[s.id];
        s.at = { x_mm: C.round2(p.x + dx), y_mm: C.round2(p.y + dy) };
      }
    });
  }

  // ---------------------------------------------------------------------------------------------------------------
  // files

  function loadText(text, name, opts) {
    var res = C.parseText(text);
    if (!res.layout || typeof res.layout !== 'object' || Array.isArray(res.layout)) {
      alert('Cannot open ' + name + ':\n' + res.errors.map(function (x) { return x.msg; }).join('\n'));
      return;
    }
    var L = res.layout;
    var dropped = false;
    if (!Number.isInteger(L.ns) || !Number.isInteger(L.np)) {
      alert('Cannot open ' + name + ': ns and np must be integers.');
      return;
    }
    // Fields the layout/1 schema does not name are errors; the editor never writes them. Offer to drop them now
    // (they stay listed as errors, and block a save, when the user keeps them).
    var unknown = C.dropUnknownFields(C.clone(L));
    if (unknown.length && (opts && opts.dropUnknown !== undefined ? opts.dropUnknown : confirm(name + ' has ' +
      unknown.length + ' field(s) that the layout/1 schema refuses:\n  ' + unknown.slice(0, 12).join('\n  ') +
      (unknown.length > 12 ? '\n  ...' : '') + '\n\nDrop them? (Fields inside "plugin" are kept.)'))) {
      C.dropUnknownFields(L);
      res = { layout: L, errors: [], warnings: [] }; // the opened bytes no longer describe the layout
      dropped = true;
    }
    if (!Array.isArray(L.cells)) L.cells = [];
    if (!Array.isArray(L.sensors)) L.sensors = [];
    state.layout = L;
    state.fileName = name;
    state.undo = [];
    state.redo = [];
    state.selected = null;
    state.dirty = dropped;
    state.loadIssues = res;
    syncSettings();
    fitView();
    render();
  }

  function openFile(file) {
    if (!file) return;
    if (state.dirty && !confirm('Discard the unsaved changes?')) return;
    var reader = new FileReader();
    reader.onload = function () { loadText(String(reader.result), file.name); };
    reader.readAsText(file, 'utf-8');
  }

  /** The name a save gives the layout file: the "File name" field, made safe, ending in .layout.json. */
  function layoutFileName() {
    var name = ($('in-name').value || '').trim() || (state.layout.ns + 's' + state.layout.np + 'p_custom.layout.json');
    name = name.replace(/[\\/:*?"<>|]/g, '_');
    if (!/\.layout\.json$/.test(name)) name = name.replace(/\.json$/, '') + '.layout.json';
    return name;
  }

  /** Writes text to a file the user picks (or a download). Returns the name written, or null when cancelled. */
  async function writeFile(text, name, description) {
    // endings: 'transparent' keeps the LF bytes exactly as they were serialised
    var blob = new Blob([text], { type: 'application/json', endings: 'transparent' });
    try {
      if (window.showSaveFilePicker) {
        var handle = await window.showSaveFilePicker({
          suggestedName: name,
          types: [{ description: description, accept: { 'application/json': ['.json'] } }]
        });
        var w = await handle.createWritable();
        await w.write(blob);
        await w.close();
        return handle.name || name;
      }
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
      return name;
    } catch (err) {
      if (err && err.name === 'AbortError') return null;
      alert('Saving failed: ' + err);
      return null;
    }
  }

  /**
   * The thermal network file of the current layout with the options of the thermal preview (gap medium k, base
   * plate): {text, sha256, name} or {error}. Its layout.sha256 is that of the bytes a save writes.
   */
  function thermalNetworkFile() {
    var layoutText = C.serialize(state.layout);
    var layoutName = layoutFileName();
    var res = C.thermalNetworkDocument(state.layout, {
      kGap: parseFloat($('th-k').value),
      basePlate: $('th-base').checked,
      layoutFile: layoutName,
      layoutSha256: C.sha256Hex(layoutText)
    });
    if (res.error) return { error: res.error };
    var text = C.thermalNetworkText(res.doc);
    return { text: text, sha256: C.sha256Hex(text), name: C.networkFileName(layoutName) };
  }

  async function exportThermal() {
    var f = thermalNetworkFile();
    if (f.error) { alert('No thermal network file: ' + f.error); return; }
    var name = await writeFile(f.text, f.name, 'Thermal network file');
    if (name === null) return;
    $('th-sha').textContent = f.sha256;
    $('status').textContent = 'Exported ' + name + ' for layout ' + layoutFileName() + '  |  SHA-256 ' + f.sha256;
  }

  async function save() {
    var res = C.validate(state.layout);
    if (res.errors.length) {
      alert('The layout has ' + res.errors.length + ' error(s); fix them first (see Checks).');
      return;
    }
    var text = C.serialize(state.layout);
    var name = await writeFile(text, layoutFileName(), 'Layout file');
    if (name === null) return;
    state.fileName = name;
    $('in-name').value = name;
    state.dirty = false;
    state.loadIssues = null;
    render();
    $('status').textContent = 'Saved ' + name + '  |  SHA-256 ' + C.sha256Hex(text);
  }

  function newLayout() {
    if (state.dirty && !confirm('Discard the unsaved changes?')) return;
    var s = readSettings();
    if (typeof s === 'string') { alert(s); return; }
    state.settings.margin = s.margin;
    state.settings.grid = s.grid;
    state.layout = C.newLayout({ ns: s.ns, np: s.np, cellDiameterMm: s.d, spacingMm: s.sp, marginMm: s.margin });
    state.fileName = s.ns + 's' + s.np + 'p_custom.layout.json';
    state.undo = [];
    state.redo = [];
    state.selected = null;
    state.dirty = true;
    state.loadIssues = null;
    syncSettings();
    fitView();
    render();
  }

  function arrangeAll(mode) {
    var s = readSettings();
    if (typeof s === 'string') { alert(s); return; }
    state.settings.margin = s.margin;
    change(function () { C.arrange(state.layout, mode, s.d, s.sp, s.margin); });
    syncSettings();
    fitView();
  }

  // ---------------------------------------------------------------------------------------------------------------
  // wiring

  function init() {
    state.layout = C.newLayout({});
    syncSettings();

    $('btn-new').addEventListener('click', newLayout);
    $('btn-open').addEventListener('click', function () { $('file-input').click(); });
    $('file-input').addEventListener('change', function (e) { openFile(e.target.files[0]); e.target.value = ''; });
    $('btn-save').addEventListener('click', save);
    $('btn-grid').addEventListener('click', function () { arrangeAll('grid'); });
    $('btn-stagger').addEventListener('click', function () { arrangeAll('staggered'); });
    $('btn-fit').addEventListener('click', function () {
      change(function () { C.fitHousing(state.layout, state.settings.margin); });
      syncSettings();
      fitView();
    });
    $('btn-undo').addEventListener('click', undo);
    $('btn-redo').addEventListener('click', redo);
    $('btn-view').addEventListener('click', fitView);
    $('btn-apply').addEventListener('click', applySettings);
    // the layout's name is part of its thermal network file (layout.file)
    $('in-name').addEventListener('change', function () { state.fileName = $('in-name').value.trim(); updateOutputs(); });
    ['th-q', 'th-amb', 'th-colour'].forEach(function (id) {
      $(id).addEventListener('input', function () { draw(); drawThermal(); });
      $(id).addEventListener('change', function () { draw(); drawThermal(); });
    });
    // the gap medium and the base plate are options of the thermal network file as well
    ['th-k', 'th-base'].forEach(function (id) {
      $(id).addEventListener('input', function () { draw(); drawThermal(); updateOutputs(); });
      $(id).addEventListener('change', function () { draw(); drawThermal(); updateOutputs(); });
    });
    $('btn-export-th').addEventListener('click', exportThermal);
    if (EMBED) {
      window.addEventListener('message', function (e) {
        var m = e.data;
        if (e.source !== window.parent || !m || m.type !== 'bms-sils/layout-editor/load' || m.version !== 1 ||
          typeof m.layout_text !== 'string') return;
        state.dirty = false; // the parent owns the layout; no "discard changes?" question
        loadText(m.layout_text, state.fileName || 'embedded.layout.json');
      });
    }

    $('palette').addEventListener('pointerdown', function (e) {
      var token = e.target.closest('.token');
      if (token) startPaletteDrag(e, token);
    });
    $('checks').addEventListener('click', function (e) {
      var li = e.target.closest('li[data-ref]');
      if (li && findCell(li.dataset.ref)) { state.selected = { type: 'cell', key: li.dataset.ref }; render(); }
    });

    svg.addEventListener('pointerdown', onCanvasDown);
    svg.addEventListener('pointermove', onCanvasMove);
    svg.addEventListener('pointerup', onCanvasUp);
    svg.addEventListener('pointercancel', onCanvasUp);
    svg.addEventListener('wheel', onWheel, { passive: false });
    document.addEventListener('keydown', onKey);

    // a .layout.json file dragged from the file explorer (HTML5 drag-and-drop API)
    var depth = 0;
    window.addEventListener('dragenter', function (e) {
      if (e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types, 'Files') >= 0) { depth++; $('drop-hint').hidden = false; }
    });
    window.addEventListener('dragleave', function () { depth = Math.max(0, depth - 1); if (!depth) $('drop-hint').hidden = true; });
    window.addEventListener('dragover', function (e) { e.preventDefault(); });
    window.addEventListener('drop', function (e) {
      e.preventDefault();
      depth = 0;
      $('drop-hint').hidden = true;
      if (e.dataTransfer && e.dataTransfer.files.length) openFile(e.dataTransfer.files[0]);
    });
    window.addEventListener('beforeunload', function (e) {
      if (state.dirty) { e.preventDefault(); e.returnValue = ''; }
    });
    window.addEventListener('resize', draw);

    fitView();
    render();
  }

  // exposed for the browser check in tests (no effect on normal use)
  window.LayoutEditor = {
    state: state,
    loadText: loadText,
    serialize: function () { return C.serialize(state.layout); },
    thermalNetworkFile: thermalNetworkFile
  };

  init();
})();
