# Third-party material

What third-party material this repository may contain or reference, under which licence, and how it is cited.
Nothing third-party is vendored here yet (first commit, 2026-11-11). Every addition updates this file in the same
pull request.

## 한국어 요약

- 지금 이 저장소에는 제3자 자료가 없습니다. 무언가를 더하면 같은 PR에서 이 파일을 고칩니다.
- M50T 데이터시트(PDF)는 어느 저장소에도 두지 않습니다(플랫폼은 2026-12-14 공개 전에 지움). 인용만 하고, 플랫폼이 쓰는 값과
  쪽은 플랫폼의 `references/M50T_SPEC_REFERENCE.md`에 있습니다.
- 셀 파라미터(plant 파일)는 플랫폼 셀 모델(M03 CELL)의 것이고, `platform.lock`에 고정한 플랫폼 커밋의 커널이 실행 때
  플러그인에 넘깁니다. 복사하거나 고치지 않습니다.
- 공개 데이터셋의 라이선스와 인용은 플랫폼의 `docs/data_sources.md`, `docs/data_manifest.yaml`에 있습니다. 원시
  데이터는 git에 넣지 않고, 데이터에서 만든 파라미터 파일만 출처·인용·라이선스·방법과 함께 `plugins/<id>/data/`에
  둡니다.
- CC BY 4.0처럼 출처 표시를 조건으로 사용과 재배포를 허용하는 라이선스만 바로 씁니다. 다른 라이선스는 팀장이 먼저
  정합니다.
- 배치 편집기가 쓰는 외부 라이브러리는 모두 아래 표에 버전·라이선스와 함께 적습니다.

## What may be here, and what stays in the platform

Platform paths below are in the platform repository `bms-sils-team/BMS-sils-Application`, at the tag of
`platform.lock`.

| material | where it lives | rule |
|---|---|---|
| LG INR21700-M50T product specification (datasheet PDF) | cited only; the values the platform takes and their pages are in the platform's `references/M50T_SPEC_REFERENCE.md` | the PDF is in no repository (the platform removed it on 2026-12-14, before it went public); never copied here |
| identified M50T cell parameters (the plant files) | platform: `engine/plant/` (`m50t_s1.json` .. `m50t_s7.json`, `shipped_stage.json`, `m50t_spread.json`), identified by module M03 CELL from public CC BY 4.0 data (`docs/identification_m50t.md`) | a plugin receives them only as the cell struct the platform's kernel hands in: on the teammate's PC from the platform commit in `platform.lock`, after an import from the platform's own commit; never copied, edited or shipped here; thermal data is never added to them |
| public measurement datasets | outside every repository, in a local data folder; recorded with licence and citation in the platform's `docs/data_sources.md` and `docs/data_manifest.yaml`, with full references in `docs/references.md` | never in git, not even in part |
| parameter files derived from public data (for example thermal parameters) | `plugins/<id>/data/` | each file listed under `parameter_files` in the plugin's `manifest.json` with its SHA-256 and provenance (source, citation, licence, method), and in the table "Derived data files" below |
| third-party libraries of the layout editor | `tools/layout_editor/` (installed from a package registry, or vendored) | each listed in the table "Layout editor libraries" below; the platform imports no editor code |
| the template plugin (step S2b, optional), or a copy of the reference plugin `m50t_rc2h` when the team lead names it as the starting point | `plugins/<id>/` | the platform's own pack code (adapted to the plant port by the team lead, or copied at the locked platform tag): team code, not third-party material |
| MATLAB, Simulink, Simscape, Simscape Battery | installed on each PC under the team's licences | nothing of them is vendored; libraries and models generated with them are not committed |

## Licence rules for data

- Accepted without asking: licences that allow use and redistribution with attribution, such as CC BY 4.0
  (https://creativecommons.org/licenses/by/4.0/), the licence of every dataset the platform's identification uses.
- Any other licence (for example a non-commercial or share-alike one) needs the team lead's decision before the data
  is used. Planned with the platform's import tool (step S3): the import refuses a parameter file without a provenance
  and an accepted licence. Until then the rule is kept by review and the checks of `CLAUDE.md`.
- Attribution, as the platform's `docs/data_sources.md` asks: cite the dataset DOI, its authors and the linked paper,
  name the licence with its link, and say that the results are derived from the data, in every document that uses
  results derived from it.
- Thermal model (decision ARCH-17, draft for step S10): Marzook M.W. et al. (2022). Cell Cooling Coefficient Data
  for Base Cooled LG M50T & Samsung 30Q. Zenodo. https://doi.org/10.5281/zenodo.6421061. Licence CC BY 4.0. The
  platform lists it as optional thermal data; its CCC_base is now used (table below, `docs/thermal_model.md`).
- Only sources about the LG INR21700-M50T are used for cell values. Sources about the LG M50 (for example O'Regan et
  al. 2022, Chen et al. 2020) are not used.

## Derived data files

| plugin file | dataset (DOI) | licence | citation | method |
|---|---|---|---|---|
| `plugins/m50t_pack/data/m50t_thermal.json` (draft; listed in `manifest.json` from step S4) | Marzook et al. 2022, https://doi.org/10.5281/zenodo.6421061; Li et al. 2024, https://doi.org/10.1016/j.jpowsour.2024.234701; Piombo et al. 2024, https://doi.org/10.17632/zh58byr53c.2; LG M50T specification Rev.0 (numbers only) | CC BY 4.0 (all three datasets and articles) | the `sources` block of the file; `docs/thermal_model.md` | `make_thermal_params.py`: published values copied (CCC_base 0.139 W/K, k radial 1.17 and axial 37.91 W/(m K), mass 69.25 g, diameter and height); priors computed from them (c_p as the mass-weighted mean of the layer values, R_amb = 1/(h A) with h = 30 W/(m² K), R_core = 1/(4 pi k_r L)) |
| the `identified` block of the same file (empty until the first run) | Kirkaldy et al., LG M50T ageing data, https://doi.org/10.5281/zenodo.7235858 and https://doi.org/10.5281/zenodo.10637534 | CC BY 4.0 | Kirkaldy N., Samieian M.A., Offer G.J., Marinescu M., Patel Y. | `identify_thermal.py`: least squares of the one-node model on the measured surface temperature; heat I (V - U) from the records; every record named with its SHA-256; the data itself is not stored here |

## Layout editor libraries

The editor (`tools/layout_editor/`) is written in plain HTML, CSS and JavaScript and uses only what the browser
provides (SVG, Pointer Events, File API, File System Access API where available); its SHA-256 is a plain JavaScript
implementation written for this repository. `check_layout.py` uses only the Python standard library.

| library | version | licence | source | how it is used |
|---|---|---|---|---|
| none | | | | |

Values the editor uses: the default cell diameter 21.44 mm is the maximum diameter in the LG INR21700-M50T product
specification Rev.0 (2018-07-16), page 5, which is cited, not stored (the platform's `references/M50T_SPEC_REFERENCE.md`);
only the number is used here.
