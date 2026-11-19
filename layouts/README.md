# layouts/

Layout files of the virtual pack (module M05 LAYOUT): where every cell and sensor sits in the housing. The layout
editor (`tools/layout_editor/`) writes them; a pack plugin reads them through its `layout` option. Empty in the first
commit; a default 3S4P layout comes with the first plugin (step S4). The platform's contract at the tag of
`platform.lock` is authoritative: `contracts/layout/1/` (draft from step S1).

## 한국어 요약

- 배치 파일은 `layouts/*.layout.json`이고 배치 편집기가 만듭니다. 머리말은 플랫폼의 layout/1 형식을 따르고, 본문
  (`plugin`)은 팩 플러그인만 읽습니다.
- 플랫폼은 S3부터 머리말(ns, np, 모든 셀 (k, j)가 정확히 한 번, 센서)과 파일 SHA-256만 검사·기록합니다(계획). 지금은
  계약 초안만 있으므로 머리말 규칙은 배치 편집기의 검사와 검토로 지킵니다. 판정(오라클)은 배치 파일을 읽지 않습니다.
- 파일 바이트가 곧 식별자(SHA-256)이므로 줄바꿈(LF)이나 서식을 함부로 바꾸지 않습니다. 첫 기본 배치(3S4P)는 S4에서
  들어옵니다.
- 배치 편집기(`tools/layout_editor/index.html`)가 생겼습니다. 셀과 센서를 드래그 앤 드롭으로 놓고, 항상 같은 정규
  형식의 바이트로 저장합니다. 좌표는 하우징 안쪽 왼쪽 아래가 원점, x 오른쪽, y 위쪽, mm, 셀 중심입니다.
- 편집기가 `plugin`에 쓰는 본문(`cell_diameter_mm`, `spacing_mm`, `housing`)은 첫 플러그인을 위한 제안이며, 플러그인을
  만들 때 확정합니다. 브라우저 없이 검사하려면 `tools/layout_editor/check_layout.py`를 씁니다.

## File format (`bms-sils/layout/1`)

A JSON file `layouts/<name>.layout.json` (for example `3s4p_default.layout.json`) with this header:

| field | meaning |
|---|---|
| `schema` | `bms-sils/layout/1` |
| `ns`, `np` | series groups and cells per group; they must equal the job's `pack.ns` and `pack.np` |
| `units` | `mm` |
| `cells` | `[{k, j, id, x_mm, y_mm, rotation_deg?}]`, every (k, j) with 1 <= k <= ns and 1 <= j <= np exactly once; k = series group (= `v_group_k`), j = the column of the `initial_soc` and deviation rows; cell ids unique |
| `sensors` | `[{id, kind, at}]` with `kind` `temperature` or `voltage`, `at` a cell id or a position `{x_mm, y_mm}`; sensor ids unique |
| `plugin` | the body: housing, spacing and anything else the plugin needs; private to the pack, the platform never reads it |

- Identity: the SHA-256 of the file bytes. A job names a layout as `pack.options.layout` = `{file, sha256}`, and the
  layout enters the plugin's structural SHA-256 (a new layout gives a new library name and a new harness).
- Keep the bytes stable: LF line endings (`.gitattributes`), no wall-clock times, no absolute paths. Any edit, even a
  re-indent, is a new layout with a new SHA-256.

## Coordinates and the body the layout editor writes

The editor (`tools/layout_editor/`, see its `README.md`) uses these conventions until the platform's contract or the
first plugin says otherwise:

- Millimetres, top view of the housing; origin at the lower-left inner corner of the housing, x to the right, y up;
  `x_mm`, `y_mm` of a cell is the centre of its axis; positions rounded to 0.01 mm.
- The `plugin` body it writes (a proposal for `m50t_pack`, fixed when that plugin is written):

| field | meaning |
|---|---|
| `cell_diameter_mm` | can diameter used for the geometry checks; default 21.44 mm, the datasheet maximum of the M50T |
| `spacing_mm` | the intended gap between neighbouring cans, edge to edge |
| `housing` | `shape` (`rectangle`), `width_mm`, `height_mm`: the inner size of the housing |

- Fields it does not know, in `plugin`, in a cell or in a sensor, are kept as they are.
- Canonical bytes: two-space indent, LF, one final newline, fixed key order, cells sorted by (k, j), sensors by id. A
  canonical file opened and saved again keeps its SHA-256. `check_layout.py` reports a file that is not canonical.

## What the platform does with a layout

Planned: none of this runs yet. The platform's layout contract is a draft that no code enforces, and the pack host
(M06 PHOST) comes with step S3. Until then the header rules are kept by the layout editor's own check and by review.

- From step S3, before MATLAB starts, the platform's pack host checks the header: `ns` and `np` match the job, every
  (k, j) appears once, the ids are unique, every sensor sits at an existing cell or position, and the SHA-256 matches;
  otherwise the scenario is refused as invalid.
- From step S3 it records the layout's SHA-256 in the run's result.json and run record; a UI preview follows later.
  It imports no code from this repository, and the oracle never reads a layout file.
- Without a thermal model, spacing and layout have no physical effect; the plugin says so in `facts`.

## Tests

Now (`tests/layout_editor/`, `py -3.12 -P -m unittest discover -s tests/layout_editor -v`):

- The editor's own header and geometry checks, in the browser code and in `check_layout.py`, with a cross-check of the
  two when Node.js is installed.
- A round trip: a canonical layout loaded and saved again gives the same bytes.

With the first plugin:

- Header validation with the platform's validator, from the pinned platform clone.
- One layout per tested Ns x Np in the kit's loop level.
