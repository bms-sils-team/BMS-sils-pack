/*
 * layout_core.js - pure functions of the layout editor (module M05 LAYOUT).
 *
 * No DOM access here: the browser editor (editor.js) and the tests (Node) both load this file.
 * It knows the header of a layout file (bms-sils/layout/1, as layouts/README.md describes it), the body this
 * editor writes into `plugin`, the canonical byte form of a saved file and SHA-256.
 *
 * The platform's contract contracts/layout/1/ at the tag of platform.lock is authoritative. When it and this file
 * disagree, the contract wins and this file is changed.
 *
 * Coordinates: millimetres, top view of the housing. Origin at the lower-left inner corner of the housing, x to the
 * right, y up. (x_mm, y_mm) of a cell is the centre of its axis.
 */
(function (root) {
  'use strict';

  var SCHEMA = 'bms-sils/layout/1';
  var UNITS = 'mm';
  var LIMITS = { nsMin: 1, nsMax: 16, npMin: 1, npMax: 8 };
  var SENSOR_KINDS = ['temperature', 'voltage'];

  // Editor defaults. The diameter is the datasheet maximum of the LG INR21700-M50T (<= 21.44 mm, tentative,
  // product specification Rev.0 page 5); using the maximum keeps spacing checks on the cautious side.
  var DEFAULTS = {
    ns: 3,
    np: 4,
    cellDiameterMm: 21.44,
    spacingMm: 2.0,
    marginMm: 5.0,
    gridMm: 0.5,
    arrangement: 'grid'
  };

  // Canonical key order of the known objects; unknown keys follow in their original order.
  var TOP_KEYS = ['schema', 'ns', 'np', 'units', 'cells', 'sensors', 'plugin'];
  var CELL_KEYS = ['k', 'j', 'id', 'x_mm', 'y_mm', 'rotation_deg'];
  var SENSOR_KEYS = ['id', 'kind', 'at'];
  var POS_KEYS = ['x_mm', 'y_mm'];
  var BODY_KEYS = ['cell_diameter_mm', 'spacing_mm', 'housing'];
  var HOUSING_KEYS = ['shape', 'width_mm', 'height_mm'];

  var EPS = 1e-9;
  // Positions are rounded to 0.01 mm, so a gap may come out up to 0.01 mm below the spacing it was laid out with.
  var GAP_TOL = 0.01;

  // ---------------------------------------------------------------------------------------------------------------
  // small helpers

  function isInt(v) {
    return typeof v === 'number' && isFinite(v) && Math.floor(v) === v;
  }

  function isNum(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function isObj(v) {
    return v !== null && typeof v === 'object' && !Array.isArray(v);
  }

  function round2(v) {
    var r = Math.round(v * 100) / 100;
    return r === 0 ? 0 : r; // never -0
  }

  function cellId(k, j) {
    return 'c' + k + '_' + j;
  }

  function clone(v) {
    return JSON.parse(JSON.stringify(v));
  }

  function ordered(obj, keys) {
    var out = {};
    var i;
    for (i = 0; i < keys.length; i++) {
      if (Object.prototype.hasOwnProperty.call(obj, keys[i])) out[keys[i]] = obj[keys[i]];
    }
    var own = Object.keys(obj);
    for (i = 0; i < own.length; i++) {
      if (keys.indexOf(own[i]) < 0) out[own[i]] = obj[own[i]];
    }
    return out;
  }

  function cmpCells(a, b) {
    var ka = isInt(a.k) ? a.k : Infinity;
    var kb = isInt(b.k) ? b.k : Infinity;
    if (ka !== kb) return ka - kb;
    var ja = isInt(a.j) ? a.j : Infinity;
    var jb = isInt(b.j) ? b.j : Infinity;
    return ja - jb;
  }

  function cmpIds(a, b) {
    var x = String(a.id);
    var y = String(b.id);
    return x < y ? -1 : (x > y ? 1 : 0);
  }

  // ---------------------------------------------------------------------------------------------------------------
  // body written by this editor into `plugin` (private to the pack; the platform never reads it)

  function getBody(layout) {
    var p = isObj(layout.plugin) ? layout.plugin : {};
    var h = isObj(p.housing) ? p.housing : {};
    return {
      diameter: isNum(p.cell_diameter_mm) && p.cell_diameter_mm > 0 ? p.cell_diameter_mm : null,
      spacing: isNum(p.spacing_mm) && p.spacing_mm >= 0 ? p.spacing_mm : null,
      width: isNum(h.width_mm) && h.width_mm > 0 ? h.width_mm : null,
      height: isNum(h.height_mm) && h.height_mm > 0 ? h.height_mm : null,
      shape: typeof h.shape === 'string' ? h.shape : null
    };
  }

  function setBody(layout, diameter, spacing, width, height) {
    var p = isObj(layout.plugin) ? layout.plugin : {};
    var h = isObj(p.housing) ? p.housing : {};
    h.shape = 'rectangle';
    h.width_mm = round2(width);
    h.height_mm = round2(height);
    p.cell_diameter_mm = round2(diameter);
    p.spacing_mm = round2(spacing);
    p.housing = h;
    layout.plugin = p;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // creating and arranging

  /**
   * Positions of all Ns x Np cells for an arrangement.
   *  grid:      series group k on row k, cell j in column j
   *  staggered: like grid, every second row shifted by half a pitch and the rows moved closer (hexagonal packing);
   *             the gap between neighbouring cans stays equal to the spacing
   * Returns {cells: [{k, j, x_mm, y_mm}], width_mm, height_mm} with the housing fitted around the cells plus margin.
   */
  function arrangePositions(ns, np, diameter, spacing, margin, mode) {
    var pitch = diameter + spacing;
    var r = diameter / 2;
    var rowPitch = mode === 'staggered' ? pitch * Math.sqrt(3) / 2 : pitch;
    var cells = [];
    var maxX = 0;
    for (var k = 1; k <= ns; k++) {
      var shift = (mode === 'staggered' && k % 2 === 0) ? pitch / 2 : 0;
      for (var j = 1; j <= np; j++) {
        var x = margin + r + shift + (j - 1) * pitch;
        // group 1 at the top of the drawing: y counts down from the top row
        var y = margin + r + (ns - k) * rowPitch;
        cells.push({ k: k, j: j, x_mm: round2(x), y_mm: round2(y) });
        if (x + r > maxX) maxX = x + r;
      }
    }
    var width = maxX + margin;
    var height = margin * 2 + diameter + (ns - 1) * rowPitch;
    return { cells: cells, width_mm: round2(width), height_mm: round2(height) };
  }

  /** A new layout with every cell placed by an arrangement and the housing fitted around it. */
  function newLayout(opts) {
    var o = Object.assign({}, DEFAULTS, opts || {});
    var layout = {
      schema: SCHEMA,
      ns: o.ns,
      np: o.np,
      units: UNITS,
      cells: [],
      sensors: [],
      plugin: {}
    };
    arrange(layout, o.arrangement, o.cellDiameterMm, o.spacingMm, o.marginMm);
    return layout;
  }

  /**
   * Places every (k, j) of the layout by an arrangement (keeping each cell's id, rotation and extra fields) and fits
   * the housing. Cells outside 1..ns x 1..np are dropped.
   */
  function arrange(layout, mode, diameter, spacing, margin) {
    var body = getBody(layout);
    var d = isNum(diameter) ? diameter : (body.diameter || DEFAULTS.cellDiameterMm);
    var s = isNum(spacing) ? spacing : (body.spacing !== null ? body.spacing : DEFAULTS.spacingMm);
    var m = isNum(margin) ? margin : DEFAULTS.marginMm;
    var pos = arrangePositions(layout.ns, layout.np, d, s, m, mode);
    var byKey = {};
    (layout.cells || []).forEach(function (c) { byKey[c.k + ',' + c.j] = c; });
    layout.cells = pos.cells.map(function (p) {
      var old = byKey[p.k + ',' + p.j];
      var c = old ? old : { k: p.k, j: p.j, id: cellId(p.k, p.j) };
      c.x_mm = p.x_mm;
      c.y_mm = p.y_mm;
      return c;
    });
    setBody(layout, d, s, pos.width_mm, pos.height_mm);
    return layout;
  }

  /** Smallest housing (with margin) that holds every placed cell; keeps the origin. */
  function fitHousing(layout, margin) {
    var b = getBody(layout);
    var d = b.diameter || DEFAULTS.cellDiameterMm;
    var m = isNum(margin) ? margin : DEFAULTS.marginMm;
    var r = d / 2;
    var maxX = 0;
    var maxY = 0;
    (layout.cells || []).forEach(function (c) {
      if (c.x_mm + r > maxX) maxX = c.x_mm + r;
      if (c.y_mm + r > maxY) maxY = c.y_mm + r;
    });
    setBody(layout, d, b.spacing !== null ? b.spacing : DEFAULTS.spacingMm,
      Math.max(maxX + m, d + 2 * m), Math.max(maxY + m, d + 2 * m));
    return layout;
  }

  /** (k, j) pairs of 1..ns x 1..np that no cell of the layout holds, in order. */
  function unplaced(layout) {
    var have = {};
    (layout.cells || []).forEach(function (c) { have[c.k + ',' + c.j] = true; });
    var out = [];
    for (var k = 1; k <= layout.ns; k++) {
      for (var j = 1; j <= layout.np; j++) {
        if (!have[k + ',' + j]) out.push({ k: k, j: j });
      }
    }
    return out;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // validation

  function issue(list, code, msg, ref) {
    list.push({ code: code, msg: msg, ref: ref === undefined ? null : ref });
  }

  /**
   * Checks a parsed layout. Errors block a save; warnings do not.
   * Header rules (layouts/README.md): schema, ns and np within the platform limits, units mm, every (k, j) exactly
   * once, unique cell ids, numeric positions, sensors with unique ids, a known kind and an `at` that names an
   * existing cell or a position, a `plugin` object.
   * Editor rules on the body it writes: no two cans overlap and every can lies inside the housing (errors); a gap
   * smaller than spacing_mm, or a sensor position outside the housing (warnings).
   */
  function validate(layout) {
    var errors = [];
    var warnings = [];
    if (!isObj(layout)) {
      issue(errors, 'E_JSON', 'The file is not a JSON object.');
      return { errors: errors, warnings: warnings };
    }
    if (layout.schema !== SCHEMA) issue(errors, 'E_SCHEMA', 'schema must be "' + SCHEMA + '".');
    var nsOk = isInt(layout.ns) && layout.ns >= LIMITS.nsMin && layout.ns <= LIMITS.nsMax;
    var npOk = isInt(layout.np) && layout.np >= LIMITS.npMin && layout.np <= LIMITS.npMax;
    if (!nsOk) issue(errors, 'E_NS', 'ns must be an integer from ' + LIMITS.nsMin + ' to ' + LIMITS.nsMax + '.');
    if (!npOk) issue(errors, 'E_NP', 'np must be an integer from ' + LIMITS.npMin + ' to ' + LIMITS.npMax + '.');
    if (layout.units !== UNITS) issue(errors, 'E_UNITS', 'units must be "' + UNITS + '".');
    if (!isObj(layout.plugin)) issue(errors, 'E_PLUGIN', 'plugin must be an object (the body the pack plugin reads).');
    Object.keys(layout).forEach(function (key) {
      if (TOP_KEYS.indexOf(key) < 0) {
        issue(errors, 'E_TOPLEVEL_KEY', 'Unknown top-level field "' + key + '": the layout/1 schema refuses it; ' +
          'what the plugin needs goes into plugin.');
      }
    });

    var cellIds = {};
    var goodCells = [];
    if (!Array.isArray(layout.cells)) {
      issue(errors, 'E_CELLS_TYPE', 'cells must be a list.');
    } else {
      var seen = {};
      layout.cells.forEach(function (c, idx) {
        var where = 'cells[' + idx + ']';
        if (!isObj(c)) { issue(errors, 'E_CELL_FIELD', where + ' is not an object.', where); return; }
        var ok = true;
        Object.keys(c).forEach(function (key) {
          if (CELL_KEYS.indexOf(key) < 0) {
            issue(errors, 'E_CELL_KEY', where + ': unknown field "' + key + '"; the layout/1 schema refuses it.', where);
          }
        });
        if (!isInt(c.k) || !isInt(c.j)) { issue(errors, 'E_CELL_FIELD', where + ': k and j must be integers.', where); ok = false; }
        if (typeof c.id !== 'string' || c.id === '') { issue(errors, 'E_CELL_FIELD', where + ': id must be a non-empty string.', where); ok = false; }
        if (!isNum(c.x_mm) || !isNum(c.y_mm)) { issue(errors, 'E_CELL_FIELD', where + ': x_mm and y_mm must be numbers.', where); ok = false; }
        if (c.rotation_deg !== undefined && !isNum(c.rotation_deg)) {
          issue(errors, 'E_CELL_FIELD', where + ': rotation_deg must be a number when present.', where); ok = false;
        }
        if (isInt(c.k) && isInt(c.j)) {
          if (nsOk && npOk && (c.k < 1 || c.k > layout.ns || c.j < 1 || c.j > layout.np)) {
            issue(errors, 'E_CELL_RANGE', where + ': (k, j) = (' + c.k + ', ' + c.j + ') lies outside 1..ns x 1..np.', where);
            ok = false;
          }
          var key = c.k + ',' + c.j;
          if (seen[key]) { issue(errors, 'E_CELL_DUP', '(k, j) = (' + c.k + ', ' + c.j + ') appears more than once.', where); ok = false; }
          seen[key] = true;
        }
        if (typeof c.id === 'string' && c.id !== '') {
          if (cellIds[c.id]) issue(errors, 'E_CELL_ID_DUP', 'Cell id "' + c.id + '" is used more than once.', where);
          cellIds[c.id] = true;
        }
        if (ok) goodCells.push(c);
      });
      if (nsOk && npOk) {
        unplaced(layout).forEach(function (p) {
          issue(errors, 'E_CELL_MISSING', 'Cell (k, j) = (' + p.k + ', ' + p.j + ') is not placed.', p.k + ',' + p.j);
        });
      }
    }

    var body = getBody(layout);
    if (!Array.isArray(layout.sensors)) {
      issue(errors, 'E_SENSORS_TYPE', 'sensors must be a list (it may be empty).');
    } else {
      var sensorIds = {};
      layout.sensors.forEach(function (s, idx) {
        var where = 'sensors[' + idx + ']';
        if (!isObj(s)) { issue(errors, 'E_SENSOR_FIELD', where + ' is not an object.', where); return; }
        Object.keys(s).forEach(function (key) {
          if (SENSOR_KEYS.indexOf(key) < 0) {
            issue(errors, 'E_SENSOR_KEY', where + ': unknown field "' + key + '"; the layout/1 schema refuses it.', where);
          }
        });
        if (isObj(s.at)) {
          Object.keys(s.at).forEach(function (key) {
            if (POS_KEYS.indexOf(key) < 0) {
              issue(errors, 'E_SENSOR_KEY', where + ': unknown field "' + key + '" in the position; the layout/1 ' +
                'schema refuses it.', where);
            }
          });
        }
        if (typeof s.id !== 'string' || s.id === '') {
          issue(errors, 'E_SENSOR_FIELD', where + ': id must be a non-empty string.', where);
        } else {
          if (sensorIds[s.id]) issue(errors, 'E_SENSOR_ID_DUP', 'Sensor id "' + s.id + '" is used more than once.', where);
          sensorIds[s.id] = true;
          if (cellIds[s.id]) issue(warnings, 'W_ID_SHARED', 'Sensor id "' + s.id + '" equals a cell id.', where);
        }
        if (SENSOR_KINDS.indexOf(s.kind) < 0) {
          issue(errors, 'E_SENSOR_KIND', where + ': kind must be "temperature" or "voltage".', where);
        }
        if (typeof s.at === 'string') {
          if (!cellIds[s.at]) issue(errors, 'E_SENSOR_AT', where + ': at = "' + s.at + '" names no cell.', where);
        } else if (isObj(s.at)) {
          if (!isNum(s.at.x_mm) || !isNum(s.at.y_mm)) {
            issue(errors, 'E_SENSOR_AT', where + ': a position needs numeric x_mm and y_mm.', where);
          } else if (body.width !== null && body.height !== null &&
            (s.at.x_mm < -EPS || s.at.y_mm < -EPS || s.at.x_mm > body.width + EPS || s.at.y_mm > body.height + EPS)) {
            issue(warnings, 'W_SENSOR_OUTSIDE', where + ': the position lies outside the housing.', where);
          }
        } else {
          issue(errors, 'E_SENSOR_AT', where + ': at must be a cell id or {x_mm, y_mm}.', where);
        }
      });
    }

    // geometry of the body this editor writes
    if (body.diameter === null || body.width === null || body.height === null || body.spacing === null) {
      issue(warnings, 'W_BODY', 'plugin has no cell_diameter_mm, spacing_mm or housing size; geometry is not checked.');
    } else {
      var r = body.diameter / 2;
      goodCells.forEach(function (c) {
        if (c.x_mm - r < -EPS || c.y_mm - r < -EPS || c.x_mm + r > body.width + EPS || c.y_mm + r > body.height + EPS) {
          issue(errors, 'E_OUTSIDE', 'Cell "' + c.id + '" (k ' + c.k + ', j ' + c.j + ') does not lie fully inside the housing.', c.k + ',' + c.j);
        }
      });
      for (var a = 0; a < goodCells.length; a++) {
        for (var b = a + 1; b < goodCells.length; b++) {
          var p = goodCells[a];
          var q = goodCells[b];
          var dist = Math.sqrt((p.x_mm - q.x_mm) * (p.x_mm - q.x_mm) + (p.y_mm - q.y_mm) * (p.y_mm - q.y_mm));
          var gap = dist - body.diameter;
          if (gap < -EPS) {
            issue(errors, 'E_OVERLAP', 'Cells "' + p.id + '" and "' + q.id + '" overlap (gap ' + round2(gap) + ' mm).', p.k + ',' + p.j);
          } else if (gap < body.spacing - GAP_TOL) {
            issue(warnings, 'W_GAP', 'Gap between "' + p.id + '" and "' + q.id + '" is ' + round2(gap) +
              ' mm, below spacing_mm ' + body.spacing + ' mm.', p.k + ',' + p.j);
          }
        }
      }
    }
    return { errors: errors, warnings: warnings };
  }

  /**
   * Removes every field the layout/1 schema does not name: at the top level, in a cell, in a sensor and in a sensor
   * position. Fields inside `plugin` stay. Returns the dropped fields as strings ("cells[2].note"); the layout is
   * changed in place.
   */
  function dropUnknownFields(layout) {
    var dropped = [];
    if (!isObj(layout)) return dropped;
    function strip(obj, keys, where) {
      Object.keys(obj).forEach(function (key) {
        if (keys.indexOf(key) < 0) {
          dropped.push(where + key);
          delete obj[key];
        }
      });
    }
    strip(layout, TOP_KEYS, '');
    if (Array.isArray(layout.cells)) {
      layout.cells.forEach(function (c, i) { if (isObj(c)) strip(c, CELL_KEYS, 'cells[' + i + '].'); });
    }
    if (Array.isArray(layout.sensors)) {
      layout.sensors.forEach(function (s, i) {
        if (!isObj(s)) return;
        strip(s, SENSOR_KEYS, 'sensors[' + i + '].');
        if (isObj(s.at)) strip(s.at, POS_KEYS, 'sensors[' + i + '].at.');
      });
    }
    return dropped;
  }

  /**
   * Per-cell geometry flags for drawing: bad = overlaps another can or leaves the housing, warn = a gap below the
   * spacing. Keys are "k,j". Same rules as validate().
   */
  function geometryFlags(layout) {
    var bad = {};
    var warn = {};
    var body = getBody(layout);
    if (body.diameter === null || body.width === null || body.height === null || body.spacing === null) {
      return { bad: bad, warn: warn };
    }
    var cells = (layout.cells || []).filter(function (c) {
      return isObj(c) && isNum(c.x_mm) && isNum(c.y_mm);
    });
    var r = body.diameter / 2;
    cells.forEach(function (c) {
      if (c.x_mm - r < -EPS || c.y_mm - r < -EPS || c.x_mm + r > body.width + EPS || c.y_mm + r > body.height + EPS) {
        bad[c.k + ',' + c.j] = true;
      }
    });
    for (var a = 0; a < cells.length; a++) {
      for (var b = a + 1; b < cells.length; b++) {
        var p = cells[a];
        var q = cells[b];
        var gap = Math.sqrt((p.x_mm - q.x_mm) * (p.x_mm - q.x_mm) + (p.y_mm - q.y_mm) * (p.y_mm - q.y_mm)) - body.diameter;
        if (gap < -EPS) {
          bad[p.k + ',' + p.j] = true;
          bad[q.k + ',' + q.j] = true;
        } else if (gap < body.spacing - GAP_TOL) {
          warn[p.k + ',' + p.j] = true;
          warn[q.k + ',' + q.j] = true;
        }
      }
    }
    return { bad: bad, warn: warn };
  }

  // ---------------------------------------------------------------------------------------------------------------
  // canonical bytes

  /**
   * Canonical text of a layout: JSON with two-space indent, known keys in a fixed order (unknown keys after them in
   * their original order), cells sorted by (k, j), sensors by id, LF line endings and one final newline.
   * The Python checker (check_layout.py) produces the same bytes; tests compare the two.
   */
  function canonicalObject(layout) {
    var top = ordered(layout, TOP_KEYS);
    if (Array.isArray(top.cells)) {
      top.cells = top.cells.slice().sort(cmpCells).map(function (c) {
        return isObj(c) ? ordered(c, CELL_KEYS) : c;
      });
    }
    if (Array.isArray(top.sensors)) {
      top.sensors = top.sensors.slice().sort(cmpIds).map(function (s) {
        if (!isObj(s)) return s;
        var o = ordered(s, SENSOR_KEYS);
        if (isObj(o.at)) o.at = ordered(o.at, POS_KEYS);
        return o;
      });
    }
    if (isObj(top.plugin)) {
      top.plugin = ordered(top.plugin, BODY_KEYS);
      if (isObj(top.plugin.housing)) top.plugin.housing = ordered(top.plugin.housing, HOUSING_KEYS);
    }
    return top;
  }

  function serialize(layout) {
    return JSON.stringify(canonicalObject(layout), null, 2) + '\n';
  }

  /**
   * Parses the text of a layout file and checks its bytes as well as its content.
   * Returns {layout, errors, warnings}; layout is null when the text is no JSON.
   */
  function parseText(text) {
    var errors = [];
    var warnings = [];
    if (text.charCodeAt(0) === 0xFEFF) {
      issue(errors, 'E_BYTES_BOM', 'The file starts with a byte-order mark; save it as UTF-8 without BOM.');
      text = text.slice(1);
    }
    if (text.indexOf('\r') >= 0) {
      issue(errors, 'E_BYTES_CR', 'The file contains CR characters; layout files use LF line endings only.');
    }
    var layout = null;
    try {
      layout = JSON.parse(text);
    } catch (e) {
      issue(errors, 'E_JSON', 'Not valid JSON: ' + e.message);
      return { layout: null, errors: errors, warnings: warnings };
    }
    var v = validate(layout);
    errors = errors.concat(v.errors);
    warnings = warnings.concat(v.warnings);
    if (isObj(layout) && serialize(layout) !== text) {
      issue(warnings, 'W_NOT_CANONICAL', 'The bytes are not in canonical form: saving it in the editor changes its SHA-256.');
    }
    if (/[A-Za-z]:\\|\/home\/|\/Users\/|\\\\/.test(text)) {
      issue(warnings, 'W_ABS_PATH', 'The file seems to contain an absolute path; layout files must not.');
    }
    if (/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(text)) {
      issue(warnings, 'W_TIMESTAMP', 'The file seems to contain a time stamp; layout files must not.');
    }
    return { layout: layout, errors: errors, warnings: warnings };
  }

  // ---------------------------------------------------------------------------------------------------------------
  // SHA-256 of the UTF-8 bytes of a string (plain implementation: works on file:// pages and in Node)

  var K256 = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  ];

  function utf8Bytes(str) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(str);
    var out = [];
    for (var i = 0; i < str.length; i++) {
      var c = str.codePointAt(i);
      if (c > 0xffff) i++;
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
      else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
      else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    }
    return Uint8Array.from(out);
  }

  function sha256Hex(str) {
    var msg = utf8Bytes(str);
    var len = msg.length;
    var total = ((len + 9 + 63) >> 6) << 6;
    var buf = new Uint8Array(total);
    buf.set(msg);
    buf[len] = 0x80;
    var bitLen = len * 8;
    var dv = new DataView(buf.buffer);
    dv.setUint32(total - 8, Math.floor(bitLen / 0x100000000));
    dv.setUint32(total - 4, bitLen >>> 0);
    var h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
    var w = new Array(64);
    for (var off = 0; off < total; off += 64) {
      var t;
      for (t = 0; t < 16; t++) w[t] = dv.getUint32(off + t * 4);
      for (t = 16; t < 64; t++) {
        var x = w[t - 15];
        var y = w[t - 2];
        var s0 = ((x >>> 7) | (x << 25)) ^ ((x >>> 18) | (x << 14)) ^ (x >>> 3);
        var s1 = ((y >>> 17) | (y << 15)) ^ ((y >>> 19) | (y << 13)) ^ (y >>> 10);
        w[t] = (w[t - 16] + s0 + w[t - 7] + s1) | 0;
      }
      var a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], hh = h[7];
      for (t = 0; t < 64; t++) {
        var S1 = ((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7));
        var ch = (e & f) ^ (~e & g);
        var t1 = (hh + S1 + ch + K256[t] + w[t]) | 0;
        var S0 = ((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10));
        var maj = (a & b) ^ (a & c) ^ (b & c);
        var t2 = (S0 + maj) | 0;
        hh = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
      }
      h[0] = (h[0] + a) | 0; h[1] = (h[1] + b) | 0; h[2] = (h[2] + c) | 0; h[3] = (h[3] + d) | 0;
      h[4] = (h[4] + e) | 0; h[5] = (h[5] + f) | 0; h[6] = (h[6] + g) | 0; h[7] = (h[7] + hh) | 0;
    }
    return h.map(function (v) { return ('00000000' + (v >>> 0).toString(16)).slice(-8); }).join('');
  }

  // ---------------------------------------------------------------------------------------------------------------
  // thermal preview: the steady state of the network of plugins/m50t_pack/thermal_ref/thermal_model.py
  //
  // An estimate for comparing layouts, not a validated prediction: the cell parameters are those of
  // plugins/m50t_pack/data/m50t_thermal.json (the tests check that the numbers below equal that file), and the effect
  // of spacing rests on two stated assumptions (conduction through the gap medium, and neighbours hiding part of a
  // cell's side from the air). No public M50T pack measurement checks either.

  var THERMAL = {
    source: 'priors',              // 'identified' only after identify_thermal.py --write met the hold-out acceptance
    paramsSha256: '2745c11cbec03b4c7074147eff38b7e1dc9d34a89dfd0fa85a4b98c873e8cdad', // of m50t_thermal.json
    heatCapacityJK: 67.1472,       // C = m c_p, J/K
    rAmbientKW: 6.07072,           // single free cell to ambient, K/W
    lengthM: 0.0708,               // cell height, m
    diameterM: 0.02144,            // used when the layout body has no cell_diameter_mm
    gapKWmK: 0.026,                // gap medium (still air), W/(m K)
    cccBaseWK: 0.139               // base cooling path of the M50T (Marzook et al. 2022), W/K
  };

  function pairConductance(w, d, len, k) {
    var x = (4 * w * w - 2 * d * d) / (2 * d * d);
    return k * 2 * Math.PI * len / Math.log(x + Math.sqrt(x * x - 1)); // acosh
  }

  function hiddenAngle(w, d) {
    var gap = w - d;
    var weight = Math.max(0, 1 - gap / d);
    return 2 * Math.asin(Math.min(1, d / (2 * w))) * weight;
  }

  /**
   * Network of the placed cells. opts: {kGap, basePlate, rAmb, heatCap} override THERMAL.
   * Returns {ids, keys, gAmb[], gBase, pairs[[i, j, g]], exposure[]} or {error} when two cans touch.
   */
  function thermalNetwork(layout, opts) {
    var o = opts || {};
    var rAmb = isNum(o.rAmb) ? o.rAmb : THERMAL.rAmbientKW;
    var kGap = isNum(o.kGap) ? o.kGap : THERMAL.gapKWmK;
    var len = THERMAL.lengthM;
    var body = getBody(layout);
    var d = body.diameter ? body.diameter / 1000 : THERMAL.diameterM;
    var side = Math.PI * d * len;
    var ends = 2 * Math.PI * (d / 2) * (d / 2);
    var aSide = side / (side + ends);
    var aEnd = ends / (side + ends);
    var cells = (layout.cells || []).filter(function (c) {
      return isObj(c) && isInt(c.k) && isInt(c.j) && isNum(c.x_mm) && isNum(c.y_mm);
    }).slice().sort(cmpCells);
    var n = cells.length;
    var hidden = new Array(n).fill(0);
    var pairs = [];
    for (var a = 0; a < n; a++) {
      for (var b = a + 1; b < n; b++) {
        var w = Math.sqrt(Math.pow(cells[a].x_mm - cells[b].x_mm, 2) + Math.pow(cells[a].y_mm - cells[b].y_mm, 2)) / 1000;
        var gap = w - d;
        if (gap <= 0) return { error: 'Cells "' + cells[a].id + '" and "' + cells[b].id + '" touch or overlap.' };
        if (gap < d) {
          pairs.push([a, b, pairConductance(w, d, len, kGap)]);
          var h = hiddenAngle(w, d);
          hidden[a] += h;
          hidden[b] += h;
        }
      }
    }
    var exposure = hidden.map(function (h) { return Math.min(1, Math.max(0, 1 - h / (2 * Math.PI))); });
    return {
      ids: cells.map(function (c) { return c.id; }),
      keys: cells.map(function (c) { return c.k + ',' + c.j; }),
      gAmb: exposure.map(function (f) { return (aSide * f + aEnd) / rAmb; }),
      gBase: o.basePlate ? THERMAL.cccBaseWK : 0,
      pairs: pairs,
      exposure: exposure.map(function (f) { return aSide * f + aEnd; })
    };
  }

  /** Steady-state temperatures, degC, for heat q[i] W per cell (Gaussian elimination with partial pivoting). */
  function thermalSteady(net, q, tAmb, tPlate) {
    var n = net.ids.length;
    var plate = isNum(tPlate) ? tPlate : tAmb;
    var m = [];
    for (var i = 0; i < n; i++) {
      var row = new Array(n + 1).fill(0);
      row[i] = net.gAmb[i] + net.gBase;
      row[n] = q[i] + net.gAmb[i] * tAmb + net.gBase * plate;
      m.push(row);
    }
    net.pairs.forEach(function (p) {
      m[p[0]][p[0]] += p[2];
      m[p[1]][p[1]] += p[2];
      m[p[0]][p[1]] -= p[2];
      m[p[1]][p[0]] -= p[2];
    });
    for (var col = 0; col < n; col++) {
      var piv = col;
      for (var r = col + 1; r < n; r++) if (Math.abs(m[r][col]) > Math.abs(m[piv][col])) piv = r;
      var tmp = m[col]; m[col] = m[piv]; m[piv] = tmp;
      for (var r2 = col + 1; r2 < n; r2++) {
        var f = m[r2][col] / m[col][col];
        if (f === 0) continue;
        for (var c2 = col; c2 <= n; c2++) m[r2][c2] -= f * m[col][c2];
      }
    }
    var t = new Array(n).fill(0);
    for (var r3 = n - 1; r3 >= 0; r3--) {
      var s = m[r3][n];
      for (var c3 = r3 + 1; c3 < n; c3++) s -= m[r3][c3] * t[c3];
      t[r3] = s / m[r3][r3];
    }
    return t;
  }

  // ---------------------------------------------------------------------------------------------------------------
  // thermal network file (<name>.thermal.json, schema bms-sils/thermal-network/draft): the same bytes as
  // network_document() and network_document_bytes() of thermal_model.py and tools/layout_editor/export_thermal_network.py

  var NETWORK_SCHEMA = 'bms-sils/thermal-network/draft';
  var NETWORK_PARAMS_FILE = 'm50t_thermal.json';
  var NETWORK_ASSUMPTIONS = 'Estimate for comparing layouts: one lumped node per cell; neighbours within one ' +
    'diameter hide part of a cell\'s side from the air and conduct heat through the gap medium (two-cylinder shape ' +
    'factor); both effects of spacing are assumptions that no measured pack has checked.';

  /** Nine significant digits, as Python float(f"{x:.9g}") + 0.0 (never -0). */
  function round9(x) {
    return Number(x.toPrecision(9)) + 0;
  }

  /** <name>.layout.json -> <name>.thermal.json */
  function networkFileName(layoutName) {
    if (/\.layout\.json$/.test(layoutName)) return layoutName.replace(/\.layout\.json$/, '.thermal.json');
    return layoutName.replace(/\.json$/, '') + '.thermal.json';
  }

  /**
   * The thermal network file of a layout without errors.
   * opts: {kGap, basePlate, layoutFile (name without folder), layoutSha256 (of the layout file's bytes)}.
   * Returns {doc} or {error}.
   */
  function thermalNetworkDocument(layout, opts) {
    var o = opts || {};
    var v = validate(layout);
    if (v.errors.length) return { error: 'The layout has ' + v.errors.length + ' error(s).' };
    var kGap = isNum(o.kGap) ? o.kGap : THERMAL.gapKWmK;
    if (!(kGap > 0)) return { error: 'The gap medium k must be positive.' };
    var net = thermalNetwork(layout, { kGap: kGap, basePlate: !!o.basePlate });
    if (net.error) return { error: 'The thermal network refuses the layout: ' + net.error };
    var ns = layout.ns;
    var np = layout.np;
    var cells = layout.cells.slice().sort(cmpCells);
    function rows(values) {
      var out = [];
      for (var k = 0; k < ns; k++) out.push(values.slice(k * np, (k + 1) * np).map(round9));
      return out;
    }
    var paths = net.pairs.map(function (p) {
      var a = cells[p[0]];
      var b = cells[p[1]];
      return [a.k, a.j, b.k, b.j, round9(1 / p[2])];
    }).sort(function (x, y) {
      for (var i = 0; i < 4; i++) if (x[i] !== y[i]) return x[i] - y[i];
      return 0;
    });
    var ref = thermalSteady(net, net.ids.map(function () { return 1; }), 25, 25);
    var byId = {};
    cells.forEach(function (c) { byId[c.id] = [c.k, c.j]; });
    var sensors = layout.sensors.slice().sort(cmpIds).map(function (s) {
      return { id: s.id, kind: s.kind, cell: typeof s.at === 'string' && byId[s.at] ? byId[s.at] : null };
    });
    var body = getBody(layout);
    var doc = {
      schema: NETWORK_SCHEMA,
      ns: ns,
      np: np,
      layout: { file: o.layoutFile, sha256: o.layoutSha256 },
      parameters: { file: NETWORK_PARAMS_FILE, sha256: THERMAL.paramsSha256, active: THERMAL.source },
      options: {
        cell_diameter_mm: round9(body.diameter !== null ? body.diameter : THERMAL.diameterM * 1000),
        cell_height_mm: round9(THERMAL.lengthM * 1000),
        gap_medium_k_w_per_m_k: round9(kGap),
        base_plate: net.gBase > 0
      },
      thermal_mass_j_per_k: round9(THERMAL.heatCapacityJK),
      r_ambient_k_per_w: rows(net.gAmb.map(function (g) { return 1 / g; })),
      paths: paths,
      r_plate_k_per_w: net.gBase > 0 ? round9(1 / net.gBase) : null,
      sensors: sensors,
      reference: { heat_w_per_cell: 1, ambient_c: 25, plate_c: 25, temp_cell_c: rows(ref) },
      assumptions: NETWORK_ASSUMPTIONS
    };
    return { doc: doc };
  }

  /** Canonical text of a thermal network file (JSON.stringify with two-space indent, LF, one final newline). */
  function thermalNetworkText(doc) {
    var bad = null;
    var text = JSON.stringify(doc, function (key, value) {
      // Python prints these magnitudes in exponent form differently; the file never holds them
      if (typeof value === 'number' && (!isFinite(value) || (value !== 0 && (Math.abs(value) < 1e-4 || Math.abs(value) >= 1e16)))) {
        bad = value;
      }
      return value;
    }, 2) + '\n';
    if (bad !== null) throw new Error(bad + ' would print differently in Python and JavaScript');
    return text;
  }

  var api = {
    SCHEMA: SCHEMA,
    UNITS: UNITS,
    LIMITS: LIMITS,
    SENSOR_KINDS: SENSOR_KINDS,
    DEFAULTS: DEFAULTS,
    round2: round2,
    cellId: cellId,
    clone: clone,
    getBody: getBody,
    setBody: setBody,
    arrangePositions: arrangePositions,
    newLayout: newLayout,
    arrange: arrange,
    fitHousing: fitHousing,
    unplaced: unplaced,
    validate: validate,
    dropUnknownFields: dropUnknownFields,
    geometryFlags: geometryFlags,
    canonicalObject: canonicalObject,
    serialize: serialize,
    parseText: parseText,
    sha256Hex: sha256Hex,
    THERMAL: THERMAL,
    thermalNetwork: thermalNetwork,
    thermalSteady: thermalSteady,
    round9: round9,
    networkFileName: networkFileName,
    thermalNetworkDocument: thermalNetworkDocument,
    thermalNetworkText: thermalNetworkText
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.LayoutCore = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
