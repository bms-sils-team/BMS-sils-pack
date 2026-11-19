# tools/layout_editor/

The drag-and-drop housing and cell-layout editor (module M05 LAYOUT). It draws the housing, lets you place the Ns x Np
cells and the sensors by drag and drop, checks the layout as you edit and saves `layouts/<name>.layout.json`, whose
header follows the platform's layout contract `bms-sils/layout/1` (`layouts/README.md`).

It is plain HTML, CSS and JavaScript: no installation, no build step, no third-party library, no network access.
Open `index.html` in Edge or Chrome and it runs from the file.

## 한국어 요약

- **드래그 앤 드롭으로 하는 일:** 왼쪽 팔레트의 셀(`k-j`)을 하우징으로 끌어다 놓으면 배치되고, 배치된 셀을 끌면 위치가
  바뀌며, 팔레트로 다시 끌어 놓으면 배치에서 빠집니다. 온도(T)·전압(V) 센서도 같은 방식이고, 셀 위에 놓으면 그 셀에
  붙습니다(`at` = 셀 id). 빈 곳에 놓으면 좌표 위치가 됩니다. 탐색기에서 `.layout.json` 파일을 창으로 끌어다 놓으면
  그 파일이 열립니다.
- **여는 법:** 팩 클론의 `tools\layout_editor\index.html`을 Edge나 Chrome에서 엽니다(더블클릭). 설치할 것은 없습니다.
- **저장:** "Save..."가 머리말 규칙과 기하 검사를 통과한 배치만 저장합니다. 저장되는 바이트는 항상 같은 정규 형식(LF,
  들여쓰기 2칸, 정해진 키 순서, 셀은 (k, j) 순, 센서는 id 순)이고, 화면 오른쪽에 그 바이트의 SHA-256이 미리
  나옵니다. Edge와 Chrome은 저장 위치를 고르는 창이 뜨므로 `layouts\` 폴더를 고르면 됩니다.
- **검사:** 모든 (k, j)가 정확히 한 번, ns·np 범위(1-16, 1-8), id 중복, 센서 위치(오류), 셀끼리 겹침과 하우징 밖
  (오류), 간격이 `spacing_mm`보다 좁음(경고). 오류가 있으면 저장 버튼이 꺼집니다.
- **브라우저 없이 검사:** `py -3.12 -P tools/layout_editor/check_layout.py layouts/*.layout.json`. 편집기와 같은
  규칙으로 검사하고 파일마다 SHA-256을 출력합니다. 시험은
  `py -3.12 -P -m unittest discover -s tests/layout_editor -v`입니다.
- **좌표:** 하우징 안쪽 왼쪽 아래가 원점, x는 오른쪽, y는 위쪽, 단위 mm, 셀 좌표는 셀 중심입니다.
- **아직 정해지지 않은 것:** 플랫폼의 `contracts/layout/1/`이 기준입니다. 이 편집기는 `layouts/README.md`의 머리말
  설명대로 만들었으므로, 플랫폼 클론을 잠금 태그로 맞춘 뒤 계약과 다르면 편집기를 고칩니다. `plugin` 본문(셀 지름,
  간격, 하우징)은 첫 플러그인 `m50t_pack`이 읽을 형식의 제안이며, 플러그인을 만들 때 팀원이 확정합니다.
- **열 미리보기(추정):** 오른쪽 "Thermal preview" 칸에 셀당 발열(W), 주변 온도, 간극 매질 열전도도, 바닥 냉각판
  여부를 넣으면 셀마다 정상 상태 온도를 계산해 색으로 보여 줍니다. 셀을 끌거나 간격을 바꾸면 바로 바뀝니다. 값은
  `plugins/m50t_pack/data/m50t_thermal.json`(M50T 공개 자료)과 같고, 간격의 영향은 검증되지 않은 가정이므로 배치끼리
  비교하는 용도입니다. 자세한 내용은 `docs/thermal_model.md`.
- **열 회로망 파일:** "Export thermal network..." 버튼이나
  `py -3.12 -P tools/layout_editor/export_thermal_network.py <배치 파일>`이 `<이름>.thermal.json`을 씁니다. 셀별 냉각
  저항, 셀 쌍별 전도 저항, 1 W 기준 정상 온도가 들어 있고, 플랫폼의 Simscape 열 모델이 이 숫자를 쓰게 됩니다. 명령과
  편집기는 같은 바이트를 씁니다.
- **모르는 필드:** 맨 위, 셀, 센서, 센서 위치에 플랫폼 스키마가 모르는 필드가 있으면 오류입니다(`plugin` 안은 자유).
  그런 파일을 열면 그 필드를 지울지 묻습니다.
- **앱 안에 넣기:** `index.html?embed=1`로 프레임 안에서 열면 결과를 부모 창에 메시지로 보냅니다("Embed mode").

## Open the editor

1. In the pack clone, open `tools\layout_editor\index.html` in Microsoft Edge or Google Chrome (double-click it, or
   drag it onto a browser window). Firefox works too, but saves through the download folder.
2. The editor starts with a 3S4P grid layout of LG INR21700-M50T cells (diameter 21.44 mm, the datasheet maximum;
   spacing 2 mm). Set Ns, Np, the diameter, the spacing and the housing size on the left, then "New" (a fresh grid)
   or "Apply pack settings" (keep the current placement).
3. To edit an existing layout: "Open..." or drop the `.layout.json` file from the file explorer onto the page.

## What you can drag

| drag | from | onto | result |
|---|---|---|---|
| a cell token `k-j` | the palette ("Unplaced cells") | the canvas | the cell is placed there (snapped to the grid), with the id `c<k>_<j>` |
| a placed cell | the canvas | another place on the canvas | the cell moves |
| a placed cell | the canvas | the palette | the cell is removed from the layout and its token returns to the palette; its sensors keep their place as free positions |
| a sensor token T or V | the palette | a cell | a temperature or voltage sensor attached to that cell (`"at": "<cell id>"`) |
| a sensor token T or V | the palette | free space | a sensor at that position (`"at": {"x_mm": ..., "y_mm": ...}`) |
| a placed sensor | the canvas | a cell or free space | the sensor moves to that cell or position |
| a placed sensor | the canvas | the palette | the sensor is deleted |
| the empty canvas | anywhere | anywhere | the view pans |
| a `.layout.json` file | the file explorer | anywhere on the page | the file opens |

Other controls:

| control | does |
|---|---|
| mouse wheel | zoom around the pointer; "Zoom to fit" shows the whole housing |
| click | select a cell or a sensor; its fields appear under "Selection" and can be typed in (id, k, j, x, y, rotation; sensor id, kind, attached cell or position) |
| arrow keys | move the selection by one snap step (Shift: ten steps) |
| Delete or Backspace | remove the selected cell from the layout, or delete the selected sensor |
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo |
| Ctrl+S | save |
| "Arrange: grid" | series group k on row k (group 1 at the top), cell j in column j, at the set spacing; the housing is fitted around them with the margin |
| "Arrange: staggered" | the same with every second row shifted by half a pitch (hexagonal packing); the gap between neighbouring cans stays the spacing |
| "Fit housing" | resize the housing to the placed cells plus the margin |
| typing a k or j that another cell holds | swaps the (k, j) of the two cells |

The colour of a cell follows its series group k. Thin lines join the cells of one group in j order; the dashed line
runs through the group centres from group 1 (`+ k=1`, the + terminal) to group Ns. A red outline marks a cell that
overlaps another or leaves the housing, an amber one a gap below the spacing. Margin and snap grid are editor settings
and are not saved.

## What a saved file looks like

Header (`bms-sils/layout/1`, `layouts/README.md`) and the body this editor writes into `plugin` (shortened):

```json
{
  "schema": "bms-sils/layout/1",
  "ns": 3,
  "np": 4,
  "units": "mm",
  "cells": [
    {
      "k": 1,
      "j": 1,
      "id": "c1_1",
      "x_mm": 15.72,
      "y_mm": 62.6
    }
  ],
  "sensors": [
    {
      "id": "t1",
      "kind": "temperature",
      "at": "c2_2"
    }
  ],
  "plugin": {
    "cell_diameter_mm": 21.44,
    "spacing_mm": 2,
    "housing": {
      "shape": "rectangle",
      "width_mm": 101.76,
      "height_mm": 78.32
    }
  }
}
```

- Coordinates in mm, top view: origin at the lower-left inner corner of the housing, x to the right, y up. A cell's
  `x_mm`, `y_mm` is the centre of its axis. Positions are rounded to 0.01 mm.
- `plugin` body (a proposal for the first plugin `m50t_pack`, decided when the plugin is written): `cell_diameter_mm`
  (default 21.44 mm, the datasheet maximum of the M50T, product specification Rev.0 page 5, which the platform keeps),
  `spacing_mm` (the gap between neighbouring cans, edge to edge) and `housing` (`shape` `rectangle`, `width_mm`,
  `height_mm`, inner size). The editor keeps every other field of `plugin` that it does not know, so a body field
  added later survives a round trip through the editor. Outside `plugin` the layout/1 schema of the platform refuses
  every field it does not name (at the top level, in a cell, in a sensor and in a sensor position), so these are
  errors: opening a file with such fields lists them and offers to drop them, and a save never writes them.
- `rotation_deg` is written only when a cell has one (it is optional in the header).
- Sensor ids are `t1`, `t2`, ... and `v1`, `v2`, ... by default; cell ids `c<k>_<j>`. Both can be renamed under
  "Selection"; renaming a cell updates the sensors attached to it.

## Checks

The editor runs these after every change (panel "Checks") and `check_layout.py` runs the same ones. Errors block a
save; warnings do not.

| code | level | meaning |
|---|---|---|
| E_SCHEMA, E_UNITS | error | `schema` is not `bms-sils/layout/1`, `units` is not `mm` |
| E_NS, E_NP | error | `ns` not an integer 1-16, `np` not an integer 1-8 (the platform's limits) |
| E_CELL_MISSING, E_CELL_DUP, E_CELL_RANGE | error | a (k, j) of 1..ns x 1..np is not placed, appears twice, or lies outside the range |
| E_CELL_FIELD, E_CELL_ID_DUP | error | a cell field of the wrong type, or a cell id used twice |
| E_SENSOR_KIND, E_SENSOR_AT, E_SENSOR_ID_DUP, E_SENSOR_FIELD | error | a sensor kind other than `temperature` / `voltage`, an `at` that names no cell or has no numeric position, a sensor id used twice |
| E_PLUGIN, E_CELLS_TYPE, E_SENSORS_TYPE | error | `plugin` is not an object, `cells` or `sensors` is not a list |
| E_TOPLEVEL_KEY, E_CELL_KEY, E_SENSOR_KEY | error | a field the layout/1 schema does not name: at the top level (other than `schema, ns, np, units, cells, sensors, plugin`), in a cell (other than `k, j, id, x_mm, y_mm, rotation_deg`), in a sensor (other than `id, kind, at`) or in a sensor position (other than `x_mm, y_mm`); fields inside `plugin` are free |
| E_OVERLAP, E_OUTSIDE | error | two cans overlap, or a can does not lie fully inside the housing |
| E_BYTES_CR, E_BYTES_BOM, E_JSON | error (opened file) | CR characters, a byte-order mark, or no valid JSON |
| W_GAP | warning | the gap between two cans is below `spacing_mm` (0.01 mm tolerance for rounding) |
| W_SENSOR_OUTSIDE, W_ID_SHARED | warning | a sensor position outside the housing; a sensor id equal to a cell id |
| W_BODY | warning | `plugin` lacks the diameter, spacing or housing size, so the geometry is not checked |
| W_NOT_CANONICAL, W_ABS_PATH, W_TIMESTAMP | warning (opened file) | the bytes are not in the editor's canonical form (a save will change the SHA-256), or the text seems to hold an absolute path or a time stamp |

## Byte rules and identity

A layout's identity is the SHA-256 of its bytes (`layouts/README.md`). The editor therefore always writes the same
bytes for the same layout: UTF-8 without BOM, JSON with two-space indent, LF line endings and one final newline, the
header keys in the order `schema, ns, np, units, cells, sensors, plugin`, cell keys `k, j, id, x_mm, y_mm,
rotation_deg`, cells sorted by (k, j), sensors by id, unknown keys after the known ones in their original order, no
time stamps and no paths. Opening a canonical file and saving it again gives the same bytes and the same SHA-256
(round trip). The panel "File" shows the SHA-256 of the bytes a save would write.

Saving: Edge and Chrome open a save dialog (File System Access API); choose the pack clone's `layouts\` folder. Other
browsers save to the download folder; move the file into `layouts\`. Before committing a layout, Claude runs the CRLF
checks of `CLAUDE.md` ("Git") and `check_layout.py`.

## Check files without a browser

```powershell
py -3.12 -P tools/layout_editor/check_layout.py layouts/*.layout.json
py -3.12 -P tools/layout_editor/check_layout.py --strict --json layouts/3s4p_default.layout.json
```

It prints the SHA-256 and size of each file, then its errors and warnings. Exit code 0 = no errors (with `--strict`:
no warnings either), 1 = errors (or warnings with `--strict`), 2 = a file is missing. Standard library only.

## Thermal preview (estimate)

The section "Thermal preview (estimate)" on the right solves the steady temperature of every placed cell for one heat
per cell (W), an ambient temperature, the conductivity of the gap medium (still air 0.026 W/(m K); enter the value of
a filler or potting compound if the pack has one) and an optional base cooling plate (CCC_base 0.139 W/K of the M50T).
"Colour cells by temperature" draws each cell from blue (cool) to red (hot) with its temperature. Drag a cell or change
the spacing and the result follows at once.

The model, its M50T sources and its limits are in [`docs/thermal_model.md`](../../docs/thermal_model.md). The numbers
are those of `plugins/m50t_pack/data/m50t_thermal.json`, held in `THERMAL` in `layout_core.js`;
`identify_thermal.py --write` updates both, and `tests/thermal/` checks that they agree and that the editor gives the
same temperatures as the Python model. The preview is an estimate for comparing layouts: the effect of spacing rests
on two stated assumptions that no public M50T pack measurement checks yet. Nothing of it is saved in the layout file.

## Thermal network file (`<name>.thermal.json`)

The platform's Simscape heat model (since 2026-11-16) takes numbers; this repository's model is where they come from.
The thermal network file carries them: one file per layout, `layouts/<name>.thermal.json` next to
`layouts/<name>.layout.json`, schema `bms-sils/thermal-network/draft` (`thermal_network.schema.json` in this folder;
a draft until the platform holds it as a contract). It holds the numbers of the network that
`thermal_model.network_from_layout` builds: the heat capacity of one cell, the resistance of every cell to ambient
(`r_ambient_k_per_w`, Ns rows of Np values), one row `[k1, j1, k2, j2, r_k_per_w]` per pair of joined cells
(`paths`, sorted, any two groups alike), the resistance of every cell to a base plate or `null`, the sensors with the
cell they sit on, the steady state for 1 W in every cell at 25 degC as `reference`, the SHA-256 of the layout file
and of `m50t_thermal.json`, and the options used. Nothing that belongs to a run (heat, ambient, start temperature):
the platform's scenario gives those. Every number has nine significant digits; the bytes are canonical (UTF-8
without BOM, LF, two-space indent, one final newline), and the file's identity is their SHA-256.

From the command line:

```powershell
py -3.12 -P tools/layout_editor/export_thermal_network.py layouts/3s4p_default.layout.json
py -3.12 -P tools/layout_editor/export_thermal_network.py <layout.json> [--gap-k 0.026] [--base-plate] [--which auto|prior|identified] [--out <file>]
```

It checks the layout with the rules of `check_layout.py` first, writes `<name>.thermal.json` next to the layout (or
to `--out`) and prints the SHA-256. Exit code 0 = written; 1 = the layout has errors or the network refuses it (two
cans touch; the message names both cells), no file; 2 = a file cannot be read, or `--which identified` without an
identified block.

In the editor: "Export thermal network..." under the thermal preview writes the same bytes for the layout's file name
(the "File name" field), the gap medium k and the base plate of the preview, and the panel shows their SHA-256. The
button is off while the layout has errors. Heat per cell and ambient of the preview do not enter the file.

`tests/layout_editor/fixtures/3s4p_grid.thermal.json` and `4s3p_staggered.thermal.json` are what the command writes
for the two fixture layouts; the platform takes these bytes as its test vectors.

The numbers are an estimate for comparing layouts (`docs/thermal_model.md`); no measured pack checked them.

## Embed mode (`index.html?embed=1`)

So that the app can show the editor in a frame and take the result without a file dialog. Only when the page is opened
with `?embed=1` inside a frame:

- After every change of the layout (and of the gap medium k or base plate of the preview) the editor posts to its parent
  window `{type: "bms-sils/layout-editor", version: 1, layout_text, layout_sha256, thermal_text, thermal_sha256,
  errors, warnings}`, with the canonical text of the layout file and of its thermal network file (the bytes a save and
  an export write). While the layout has errors, both texts and both SHA-256 are `null` and `errors` is the count.
  When the layout has no errors but the network refuses it (touching cans), `thermal_text` and `thermal_sha256` are
  `null`.
- It takes `{type: "bms-sils/layout-editor/load", version: 1, layout_text}` from its parent and opens that layout.
  `layout.file` of the thermal network file is the editor's "File name" field.
- Nothing else changes: no network access, no storage.

## Tests

```powershell
py -3.12 -P -m unittest discover -s tests/layout_editor -v
```

`tests/layout_editor/` holds two layouts made by the editor's code (`fixtures/3s4p_grid.layout.json`,
`fixtures/4s3p_staggered.layout.json`) and checks that they pass and are canonical (round trip), that every rule above
reports its code, the byte rules, the command-line exit codes, and, when Node.js is installed, that the browser code
(`layout_core.js`) and `check_layout.py` give the same bytes, the same codes and the same SHA-256. Node.js is not part
of the team PC set-up; without it those cross-checks are skipped. Every layout the checker accepts is validated against
the platform's `contracts/layout/1/layout.schema.json` in the platform clone at the locked tag (`..\bms_sils`, or the
folder in `BMS_PLATFORM_CLONE`; skipped with a message without the clone or without the Python package `jsonschema`).
`test_thermal_network.py` checks the thermal network files: the schema, the rules it cannot state, the numbers, the
command, the reference and, with Node.js, the same bytes from `layout_core.js`.

## How it is built

| file | holds |
|---|---|
| `index.html` | the page: tool bar, pack settings, palette, canvas, selection, checks, file panel |
| `style.css` | the look; no external fonts |
| `layout_core.js` | everything about the file without the page: defaults, arrangements, the checks, the canonical bytes, SHA-256. The browser and the tests (Node) load the same file |
| `editor.js` | drawing (SVG in millimetres) and editing: drag and drop, selection, undo, open and save |
| `check_layout.py` | the same checks and canonical bytes in Python, for the command line and the tests |
| `export_thermal_network.py` | the thermal network file of a layout from the command line (`thermal_model.network_document`) |
| `thermal_network.schema.json` | the schema `bms-sils/thermal-network/draft` of the thermal network file |

Drag and drop is built on Pointer Events (`pointerdown`, `pointermove`, `pointerup` with pointer capture), which work
the same for mouse, pen and touch and report the position on every move, so the cell follows the pointer and snaps to
the grid. The browser's own HTML5 drag-and-drop API is used only to drop a file from the file explorer onto the page:
it cannot drag SVG elements and gives no usable position while dragging. A screen position becomes millimetres
through the SVG's screen transformation (`getScreenCTM().inverse()`) and the y flip of the housing.

To change a rule, change `layout_core.js` and `check_layout.py` together and run the tests; the cross-check fails
when the two disagree.

## Limits and open points

- The header follows the description in `layouts/README.md`. The platform's `contracts/layout/1/` at the tag of
  `platform.lock` is authoritative; read it in the platform clone and change the editor where they differ.
- The `plugin` body is a proposal until the first plugin reads it. Rectangular housings only; `rotation_deg` is stored
  but not drawn (a cylinder looks the same from the top).
- The thermal preview and the thermal network file are an unvalidated estimate (see above). The platform does not read
  the thermal network file yet; until its reader exists, the files are checked by the tests here and by the preview.
- No multiple selection, no copy and paste; undo keeps the last 200 steps.

## Rules

- The platform imports no code from this folder; it reads only layout files (their header and SHA-256).
- Every third-party library goes into `THIRD_PARTY.md` (name, version, licence, source) in the same pull request. The
  editor uses none today.
- Dependency folders and build outputs (`node_modules/`, `.venv/`, `dist/`, `build/`) are git-ignored and never
  committed.
