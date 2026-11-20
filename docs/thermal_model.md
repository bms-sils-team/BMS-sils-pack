# Thermal model of the M50T pack (draft)

The thermal side of the pack plugin `m50t_pack`: one lumped node per LG INR21700-M50T cell, conduction between
neighbouring cells through the gap medium, cooling to the surroundings, and an optional base cooling plate. Every cell
number comes from a public source about the **M50T itself** (not the M50), with its licence, in
`plugins/m50t_pack/data/m50t_thermal.json`. Today the model is a Python reference (`plugins/m50t_pack/thermal_ref/`),
a preview in the layout editor and the thermal network file (`layouts/<name>.thermal.json`) whose numbers the
platform's Simscape heat model is to take (section "Thermal network file").

## 한국어 요약

- **무엇:** 셀마다 열 노드 하나(열용량 C)를 두고, 주변 공기로의 냉각(R_amb), 이웃 셀 사이 간극 매질을 통한 전도,
  선택적인 바닥 냉각판(CCC_base)을 더한 열 회로망입니다. 셀 간격과 배치가 이웃 사이 전도와 공기에 드러난 옆면 비율을
  바꾸므로, 배치 편집기에서 셀을 끌면 온도 분포가 달라집니다.
- **데이터는 M50T만:** 치수·최대 질량은 LG M50T 사양서 Rev.0, 질량 69.25 g은 Piombo 2024(CC BY 4.0), 젤리롤
  열전도도(반경 1.17, 축 37.91 W/(m·K))와 층별 물성은 Li 2024 J. Power Sources 611(CC BY 4.0), 바닥 냉각 계수
  0.139 W/K는 Marzook 2022(Zenodo 6421061, CC BY 4.0), 식별용 측정 데이터는 Kirkaldy(Zenodo 7235858, 10637534,
  CC BY 4.0)입니다. M50 자료(O'Regan 2022, Chen 2020 등)는 쓰지 않습니다. M50T 엔트로피 계수는 공개 값이 없어
  비워 두었습니다(가역 발열 미포함).
- **지금 값은 사전값(prior):** C = 67.1 J/K, R_amb = 6.07 K/W는 위 자료에서 계산한 시작값입니다. 실제 값은
  `identify_thermal.py`를 Imperial M50T 측정 CSV에 돌려서 정합니다. 학습용과 검증용(hold-out) 기록을 **결과를 보기
  전에** 정하고(아래 표), 검증용 기록에서 표면 온도 RMSE ≤ 1 K, 최대 오차 ≤ 2 K 안에 들 때만 식별값이 쓰입니다.
- **실행:** `py -3.12 -P plugins/m50t_pack/thermal_ref/identify_thermal.py --fit <학습 CSV> --holdout <검증 CSV> --write`.
  `--write`는 `m50t_thermal.json`과 편집기 상수(`layout_core.js`의 THERMAL)를 함께 갱신합니다. 시험:
  `py -3.12 -P -m unittest discover -s tests/thermal -v`.
- **한계:** 셀 간격의 영향(간극 전도, 가려진 옆면)은 명시한 가정이며, 이를 검증할 공개 M50T 팩 측정은 없습니다. 비교용
  추정이지 검증된 예측이 아닙니다. 셀 내부(코어) 온도는 표면 온도에 Q·R_core(0.96 K/W)를 더한 준정상 추정입니다.
  플랫폼 결합은 단방향(전기 → 열)입니다.
- **플랫폼과의 연결(2026-11-20 변경):** 플랫폼에는 2026-11-16부터 자체 Simscape 열 모델이 있습니다. 그래서 플러그인 안에
  열 회로를 Simscape로 만드는 S10 계획은 지금 하지 않고, 이 모델이 계산한 숫자를 열 회로망 파일
  (`layouts/<이름>.thermal.json`)로 내보내 플랫폼 모델이 쓰게 합니다. 셀 쌍마다 저항을 넣는 Simscape 부품과 그
  MATLAB 시험은 별도 PR로 올립니다.

## Model

For every placed cell i (temperatures in °C, conductances in W/K):

```
C dT_i/dt = Q_i - G_amb,i (T_i - T_amb) - G_base (T_i - T_plate) - sum_j G_ij (T_i - T_j)
```

| term | meaning | value |
|---|---|---|
| `C` | heat capacity of one cell | `m c_p`; prior 67.1472 J/K, then identified |
| `Q_i` | heat of cell i, W | from the electrical side (I² R and polarisation losses), one way: temperature does not feed back (coupling decision) |
| `G_amb,i` | cooling to the surroundings | `(1/R_amb) (a_side f_i + a_end)`; `a_side`, `a_end` the side and end shares of the cell area; `f_i` the exposed share of the side |
| `f_i` | exposed share of the side | `1 - sum hidden_ij / (2 pi)`, `hidden = 2 asin(D / (2 w)) max(0, 1 - gap / D)`; `w` centre distance, `gap = w - D` |
| `G_ij` | conduction through the gap medium | two parallel cylinders: `k 2 pi L / acosh((4 w² - 2 D²) / (2 D²))` for pairs with `gap < D` |
| `G_base` | base cooling plate (optional) | `CCC_base` = 0.139 W/K of the M50T (Marzook 2022) |
| `R_amb` | free cell to ambient | prior 6.07072 K/W = 1/(h A), h = 30 W/(m² K); then identified |

The core temperature is estimated after the fact, quasi-steady: `T_core = T_surface + Q R_core_surface` with
`R_core_surface = 1 / (4 pi k_radial L)` = 0.96 K/W (solid cylinder, uniform heat; `thermal_model.core_temperature`).
At 1 W the core runs about 1 K above the surface. It is not a node of the network. Touching or overlapping cells (`gap <= 0`) are refused; the layout
editor already blocks them.

Steady state solves `K T = Q + G_amb T_amb + G_base T_plate` with the symmetric conductance matrix `K`. The transient
uses the eigen-decomposition of `C⁻¹ K`, exact for heat that is constant over each step. Both are in
`thermal_model.py`; the editor's `thermalSteady()` solves the same steady state in JavaScript (the tests check that both
agree to 1e-9 K).

### Why spacing matters, and what is assumed

With the same heat in every cell and no neighbours, every cell sits at `T_amb + Q R_amb` whatever the spacing. Spacing
acts through two mechanisms, and both are assumptions, stated here so they can be checked later:

1. **Hidden side.** A neighbour closer than one diameter hides part of a cell's side from the moving air. The weight
   falls linearly from 1 for touching cans to 0 at a gap of one diameter. This shape is a modelling choice, not a fit.
2. **Gap conduction.** Neighbours exchange heat through the gap medium (still air, k = 0.026 W/(m K), not cell data).
   A filler or potting compound needs its own `k`; the editor lets you enter it.

No public measurement of an M50T pack tests either assumption. Results are an estimate for comparing layouts, not a
validated prediction. Example (3S4P grid, 1 W per cell, 25 °C, prior parameters): the hottest cell reaches 41.2 °C at a
0.5 mm gap and 31.1 °C at a 25 mm gap. Treat the spread between layouts as the useful output, not the absolute
temperature.

## Parameters and sources

`plugins/m50t_pack/data/m50t_thermal.json` is written by `make_thermal_params.py`, which holds every number with its
source. The file is deterministic (same bytes on every run, LF, no paths, no time stamps); the tests rebuild it and
compare.

| value | number | source (all about the LG INR21700-M50T) | licence |
|---|---|---|---|
| diameter, height | ≤ 21.44 mm, ≤ 70.80 mm | LG Chem product specification INR21700 M50T Rev.0 (2018-07-16), page 5; kept in the platform repository's `references/` | manufacturer document, numbers only |
| mass | 69.25 g (spec maximum 70.0 g) | Piombo G. et al. (2024), Data in Brief, Table 1; data https://doi.org/10.17632/zh58byr53c.2 | CC BY 4.0 |
| jelly-roll conductivity | radial 1.17, axial 37.91 W/(m K) | Li S. et al. (2024), J. Power Sources 611, 234701, https://doi.org/10.1016/j.jpowsour.2024.234701 | CC BY 4.0 |
| layer properties (for the c_p prior) | Table 1 of Li 2024 | same | CC BY 4.0 |
| convection for the R_amb prior | h = 30 W/(m² K) | Li 2024, their simulation setting (not a measurement) | CC BY 4.0 |
| base cooling coefficient | CCC_base = 0.139 W/K | Marzook M.W. et al. (2022), J. Energy Storage 54, 105217; data https://doi.org/10.5281/zenodo.6421061 | CC BY 4.0 |
| identification records | surface temperature, voltage, current | Kirkaldy N. et al., LG M50T ageing data, https://doi.org/10.5281/zenodo.7235858 and https://doi.org/10.5281/zenodo.10637534 | CC BY 4.0 |
| entropic coefficient | none | no public M50T value; reversible heat is left out | |
| gap medium | k = 0.026 W/(m K) | property of still air near 300 K, not cell data | |

Not used, because they describe the LG M50 (not the M50T) or an unnamed cell: O'Regan et al. 2022 (Electrochimica
Acta), Chen et al. 2020, and similar M50 parameter sets.

Derived priors (method in the file):

- `c_p` = 969.6 J/(kg K): mass-weighted mean of the jelly-roll layers of Li 2024 Table 1 (electrolyte, can and tabs
  left out), so `C` = 0.06925 kg × 969.6 = 67.15 J/K.
- `R_amb` = 6.07 K/W = 1 / (30 × A), A = side plus both ends.
- `R_core_surface` = 0.96 K/W from the radial conductivity.

## Identification

`identify_thermal.py` fits `C` and `R_amb` of the one-node model to the measured surface temperature of Imperial M50T
records:

1. Reads the CSV columns by name: `Time (s)`, `Voltage (V)`, `Current (mA)` (discharge negative),
   `Temperature (degC)`. The data stays outside every repository; pass the file paths.
2. Heat from the measurement, not from a model: `Q = I (V - U)`, with `U` the open-circuit voltage taken from the end
   of each of the record's own rests (rest ≥ 600 s, |I| < 20 mA), interpolated over the charge passed. GITT and pulse
   records suit this; a record without rests needs `--ocv-table`, `--capacity-ah`, `--soc0`.
3. Ambient: the temperature at the end of the long rests, unless `--ambient` is given.
4. Resamples to a uniform 2 s step (energy-preserving) and fits `log C` and `log R_amb` by least squares from three
   starting points (scipy `least_squares`).
5. Scores every record: surface RMSE, maximum error, temperature rise. Records with less than about 2 K of rise say
   little; prefer pulse tests at higher current.
6. Acceptance (proposal, `acceptance` in the parameter file): on every hold-out record, RMSE ≤ 1 K and maximum error
   ≤ 2 K. A hold-out record identical to a fit record (same SHA-256) is refused (exit code 2).
7. `--write` stores the result in the `identified` block (values, method, every record with its file name, SHA-256 and
   scores, `acceptance_met`) and writes the active values into the editor's `THERMAL` constants. The `identified`
   values replace the priors (in `thermal_model.cell_thermal(..., "auto")` and in the editor) **only when
   `acceptance_met` is true**; otherwise the priors stay active and the failed result stays on record.

Exit codes: 0 accepted, 1 not accepted (or no hold-out given), 2 a hold-out record is also a fit record.

On synthetic records with known `C` = 72 J/K and `R_amb` = 9 K/W the tool recovers both within 3 % and passes the
hold-out (`tests/thermal/`).

### Fit and hold-out choice (fill in before the first run)

Choose the records before looking at any result, write them here in the same pull request as the first `--write`, and
do not change the choice after seeing the scores. A sensible split: fit on one cell's GITT record, hold out other
cells and a different test type (for example hybrid pulses), so the check covers both cell-to-cell spread and a
different load.

| role | dataset, file | cell | test | why |
|---|---|---|---|---|
| fit | | | | |
| hold-out | | | | |
| hold-out | | | | |

Note: the identified `R_amb` describes the test chamber around the cell, not a pack. Inside a housing or with forced
air it changes; a pack measurement (or a stated assumption) is needed to transfer it.

## Use in the layout editor

The editor's section "Thermal preview (estimate)" solves the steady state of the placed cells for one heat per cell,
an ambient temperature, the gap medium's conductivity and an optional base plate, and colours the cells by
temperature. It reads `THERMAL` in `tools/layout_editor/layout_core.js`, whose numbers the tests compare with the
parameter file. Layout files do not store any thermal result; the preview changes no saved byte.

## Thermal network file: the numbers the platform takes

Since 2026-11-16 the platform has a Simscape heat model of its own (after the locked tag `s1-contracts-2026-11-11`):
every cell is one thermal mass heated by its own electrical losses, with a resistance to an ambient node and
resistances to neighbouring cells; temperature does not act back on the electrical model. Today it derives its numbers
from a scenario's `topology` and `cell_spacing_mm`, which cannot express a free placement, a resistance per pair, a
path between groups that are not neighbours (the staggered fixture has six between groups 1-3 and 2-4) or a base
plate. So the numbers come from this repository's model, and the platform's model runs with them:

- `layouts/<name>.thermal.json` (schema `bms-sils/thermal-network/draft`, `tools/layout_editor/thermal_network.schema.json`)
  holds, for one layout, `C`, `1/G_amb,i` of every cell, one `[k1, j1, k2, j2, 1/G_ij]` per joined pair, `1/G_base`
  or `null`, the sensors, and the steady state for 1 W per cell at 25 °C (ambient and plate) as `reference`. It names
  the layout file and `m50t_thermal.json` by SHA-256 and the options used. Nothing of a run is in it.
- `thermal_model.network_document()` builds it, `network_document_bytes()` gives its canonical bytes;
  `tools/layout_editor/export_thermal_network.py` writes it from the command line and the editor's "Export thermal
  network..." writes the same bytes (`tools/layout_editor/README.md`).
- The Simscape component that joins the cells of the platform's group blocks with the file's paths, and its MATLAB
  check against `reference`, follow in a separate pull request; the platform's harness stays the platform's work.

The format is a draft until the platform holds it as a contract, and the platform does not read the file yet.

The two models differ a lot for the same layout, and neither was compared with a measured pack: 3S4P grid, 2 mm gap,
1 W per cell, 25 °C gives 34.1 to 38.7 °C here and 41.0 to 60.2 °C with the platform's own exposure model (same
h = 30 W/(m² K)). With the file, the closed loop and the editor's preview show the same numbers.

## Plan for the Simscape plugin (S4, S10)

Changed on 2026-11-20: the platform's heat model (above) takes the numbers of the thermal network file, so the
thermal subsystem inside the plugin that this section planned for S10 (one `Thermal Mass` per cell, ambient and
pair resistors, a plate resistor, the heat from a `Controlled Heat Flow Rate Source`) is **not written now**. This
repository's Python model stays the source of the numbers and the reference that tests compare against.

1. S4 (`m50t_pack` 0.1.0): layout and spacing options only, `capabilities.thermal` false, thermally inert.
2. The thermal network file (above) carries the layout's thermal numbers to the platform.
3. `parameter_files` in `manifest.json` lists `data/m50t_thermal.json` with its SHA-256 and provenance when the plugin
   exists; the sources above are in `THIRD_PARTY.md` and go into the release notes.
4. What was checked stays stated: single-cell surface temperature against the hold-out records once identified, and
   nothing about spacing until a pack measurement exists.

## Files

```
plugins/m50t_pack/data/m50t_thermal.json            parameters with sources (generated)
plugins/m50t_pack/thermal_ref/make_thermal_params.py writes the parameter file
plugins/m50t_pack/thermal_ref/thermal_model.py      network, steady state, transient, thermal network file
plugins/m50t_pack/thermal_ref/identify_thermal.py   identification of C and R_amb from Imperial M50T records
tools/layout_editor/layout_core.js                  THERMAL, thermalNetwork(), thermalSteady(), thermalNetworkDocument()
tools/layout_editor/export_thermal_network.py       writes <name>.thermal.json from a layout
tools/layout_editor/thermal_network.schema.json     schema bms-sils/thermal-network/draft
tests/thermal/test_thermal.py                       tests of the model, the parameter file and the preview
tests/layout_editor/test_thermal_network.py         tests of the thermal network file and the command
```
