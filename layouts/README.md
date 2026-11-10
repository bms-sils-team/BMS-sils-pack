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

## What the platform does with a layout

Planned: none of this runs yet. The platform's layout contract is a draft that no code enforces, and the pack host
(M06 PHOST) comes with step S3. Until then the header rules are kept by the layout editor's own check and by review.

- From step S3, before MATLAB starts, the platform's pack host checks the header: `ns` and `np` match the job, every
  (k, j) appears once, the ids are unique, every sensor sits at an existing cell or position, and the SHA-256 matches;
  otherwise the scenario is refused as invalid.
- From step S3 it records the layout's SHA-256 in the run's result.json and run record; a UI preview follows later.
  It imports no code from this repository, and the oracle never reads a layout file.
- Without a thermal model, spacing and layout have no physical effect; the plugin says so in `facts`.

## Tests (with the first plugin)

- Header validation with the platform's validator, from the pinned platform clone.
- A round trip: the editor loads a layout and saves it again with the same header.
- One layout per tested Ns x Np in the kit's loop level.
