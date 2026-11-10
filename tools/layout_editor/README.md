# tools/layout_editor/

The drag-and-drop housing and cell-layout editor (module M05 LAYOUT). No code yet; the teammate chooses the
technology. The editor writes the layout files in `layouts/`, whose header follows the platform's layout contract
`bms-sils/layout/1` (`layouts/README.md`).

## 한국어 요약

- 하우징과 셀 배치를 드래그앤드롭으로 그려 `layouts/*.layout.json`을 만드는 편집기가 들어올 자리입니다. 아직 코드는
  없고, 기술 선택은 팀원이 합니다.
- 저장할 때 머리말 규칙(ns, np, 모든 셀 (k, j)가 정확히 한 번, 센서)을 검사합니다.
- 플랫폼은 편집기 코드를 가져가지 않습니다. 외부 라이브러리는 모두 `THIRD_PARTY.md`에 라이선스와 함께 적고, 의존성
  폴더나 빌드 결과물은 커밋하지 않습니다.

## What the editor will do

- Draw the housing outline and place cells (x, y in mm, optional rotation) by drag and drop, with a given spacing
  between cells.
- Assign every cell to its series group k and column j, so that each (k, j) of the Ns x Np pack appears exactly once,
  and place the sensors (temperature or voltage).
- Save `layouts/<name>.layout.json`: the layout/1 header plus the `plugin` body the pack plugin reads (housing,
  spacing, anything else it needs). Check the header rules before saving, and write stable bytes (LF, no time stamps,
  no absolute paths), because the file's SHA-256 is its identity.
- Load an existing layout and save it again without changing its header (round trip).

## Rules

- The platform imports no code from this folder; it reads only layout files (their header and SHA-256).
- Every third-party library goes into `THIRD_PARTY.md` (name, version, licence, source) in the same pull request.
- Dependency folders and build outputs (`node_modules/`, `.venv/`, `dist/`, `build/`) are git-ignored and never
  committed.
- Tests: the header check against the platform's layout validator (from the pinned platform clone) and the round trip.
