# BMS SILS pack: virtual battery pack plugins and layout editor

This repository (public since 2026-12-14, MIT licence) holds the virtual battery pack of the BMS SILS capstone platform: the pack plugins (module
M04 PACK) and the drag-and-drop layout editor with its layout files (module M05 LAYOUT). The teammate owns it and
works here; the team lead reviews and imports releases. Everything else (the closed loop, sensing, fault injection,
the DUT, FET control, judging, evidence, the UI) lives in the platform repository
[`bms-sils-team/BMS-sils-Application`](https://github.com/bms-sils-team/BMS-sils-Application), which is read-only from
this side.

New here? Start with [`ONBOARDING.md`](ONBOARDING.md) (Korean): PC set-up, the two clones and the first run. Claude
does every git step; [`CLAUDE.md`](CLAUDE.md) holds its rules.

## 한국어 요약

- 이 저장소는 BMS SILS 플랫폼의 가상 배터리 팩 플러그인(M04 PACK)과 드래그앤드롭 배치 편집기·배치 파일(M05 LAYOUT)을
  담는 비공개 저장소입니다. 셀은 LG INR21700-M50T로 고정이고, Ns×Np(플랫폼 한계 Ns 1-16, Np 1-8)에 나중에 셀 간격,
  하우징 배치, 열 모델을 더합니다.
- 팩은 플랫폼 plant port 뒤의 플러그인입니다. 입력은 FET가 거른 전류 지령 하나, 출력은 직렬 그룹 전압(1×Ns)과 팩
  전류입니다. 센싱(AFE), 결함 주입, DUT, FET 제어, 피드백 배선은 모두 플랫폼 코드이고 여기서 바꾸지 않습니다.
- 플랫폼으로 가는 길은 하나입니다. 팀원이 `pack-vX.Y.Z` 태그로 릴리스를 만들면 팀장이 게이트를 거쳐 가져옵니다.
  플랫폼 기본 팩은 팀장이 바꾸기 전까지 참조 플러그인 `m50t_rc2h`이고, 11/15~11/25에는 가져오기를 하지 않습니다.
- 계약(plant-port/1.0, pack-plugin/1, layout/1)은 플랫폼 저장소의 `contracts/`에 있습니다(S1에서 초안 추가). 계약을
  바꾸려면 먼저 팀장에게 요청합니다.
- `platform.lock`은 팀원 PC의 읽기 전용 플랫폼 클론이 맞춰야 할 태그와 커밋입니다. 지금은 S1 병합 뒤의 태그
  `s1-contracts-2026-11-11`(커밋 `00aeb63`)을 가리킵니다.
- 로컬 폐루프 실행(override)은 개발용 확인일 뿐이며 시연·릴리스 증거가 아닙니다.
- 드래그 앤 드롭 배치 편집기가 `tools/layout_editor/`에 들어왔습니다. `index.html`을 Edge나 Chrome에서 열면 설치 없이
  동작하고, 브라우저 없이 검사하는 `check_layout.py`와 시험(`tests/layout_editor/`)이 함께 있습니다.
- M50T 열 모델 초안(S10 준비)이 들어왔습니다. M50T 공개 자료만 쓴 파라미터 파일
  (`plugins/m50t_pack/data/m50t_thermal.json`), Python 기준 모델과 측정 데이터 식별 도구
  (`plugins/m50t_pack/thermal_ref/`), 편집기의 열 미리보기, 시험(`tests/thermal/`)입니다. 설계와 한계는
  `docs/thermal_model.md`에 있습니다.

## What the pack is

- The cell is fixed: LG INR21700-M50T. Its identified model belongs to the platform (module M03 CELL); the platform's
  kernel hands the cell parameters to the plugin at run time, and the plugin never ships or edits cell tables.
- A plugin builds an Ns x Np pack in Simscape Battery behind the platform's plant port. The platform's pack host
  (module M06 PHOST, planned for step S3) holds the limits Ns 1-16 and Np 1-8, the defaults, the option and layout
  checks and the pack identity.
- Later features, each inside the pack: cell spacing, a housing and cell layout drawn in the editor, a thermal model,
  plant faults, per-cell outputs.
- Thermal scope: one-way coupling. A thermal plugin computes and reports cell temperatures; it does not change the
  electrical behaviour, because the identified cell tables are flat over temperature and validated at 25 degC only.
  The DUT's temperature input changes only when a job selects a plant temperature source (decision ARCH-15). The first
  release is layout and spacing with thermal off (decision ARCH-17).

## Status and next steps (2026-11-11)

| step | when | what it brings |
|---|---|---|
| S2, this first commit | 11/12-11/14 | rules, documents, the empty `plugins/`, `layouts/` and `tools/layout_editor/`, `platform.lock` naming the platform tag `s1-contracts-2026-11-11` |
| S2b pack bench (optional) | about 11/17 | platform tag `pack-bench-preview-1`: the bench (static, port and electrical levels) and a template plugin |
| S3 plant-port preview (optional) | before S4 | platform tag `plant-port-preview-1`: override runs in the closed loop and the kit's loop level |
| S4 first plugin | about 11/21 | `plugins/m50t_pack/` 0.1.0 (cell spacing and layout options, structural and thermally inert), `tools/pack_check.ps1`, a default 3S4P layout |
| S9 first release | after the demo (11/25) | `m50t_pack` 1.0.0 (layout and spacing, thermal off) through the team lead's import |
| S10 thermal | after decisions ARCH-15 and ARCH-16 | thermal parameter data here, the thermal side in the platform |

Until a platform tag with pack tooling exists, the closed loop runs only the platform's reference pack. Work that needs
no loop comes first: the layout editor and layout files, thermal data sources with their provenance and licence, and
reading the contracts.

The layout editor is in `tools/layout_editor/`: open `index.html` in Edge or Chrome, place cells and sensors by drag and
drop, save canonical `.layout.json` files. `check_layout.py` checks layout files without a browser, and
`tests/layout_editor/` tests both (`tools/layout_editor/README.md`). Its header follows `layouts/README.md` until the
platform's `contracts/layout/1/` at the locked tag can be read; its `plugin` body is a proposal for the first plugin.

A draft of the thermal model for step S10 is in place ahead of the plugin: `plugins/m50t_pack/data/m50t_thermal.json`
(every number from a public LG INR21700-M50T source with a CC BY 4.0 licence), the Python reference and the
identification tool in `plugins/m50t_pack/thermal_ref/`, a steady-state preview in the layout editor, and
`tests/thermal/`. The heat capacity and the resistance to ambient are priors until `identify_thermal.py` is run on the
Imperial College M50T records; design, sources and limits are in [`docs/thermal_model.md`](docs/thermal_model.md).

## How the pack reaches the platform

1. Change a plugin on a branch here, check it at the platform tag of `platform.lock` (`tools/pack_check.ps1`, from
   step S4), open a pull request and merge it into main.
2. Release: an annotated tag `pack-vX.Y.Z` with release notes ([`docs/RELEASES.md`](docs/RELEASES.md)).
3. The team lead imports the tag on a platform branch `lead/pack-<id>-vX.Y.Z` with the platform's import tool
   (planned for step S3). It copies the files the manifest lists, checks their SHA-256 and the licence of every
   parameter file, runs the conformance kit, records the release in the platform's plugins lock and writes a
   conformance report; then the gates and a pull request in the platform.
4. Nothing reaches the platform any other way: no git submodule, no local path, no copies by hand (decision ARCH-09).
5. The platform's default pack stays the frozen reference plugin `m50t_rc2h` until the team lead switches the lock
   explicitly (decision ARCH-10).
6. No import from 11/15 to 11/25 (demo freeze); the demo runs the reference pack.
7. Runs of an unreleased plugin against the local platform clone (override runs) are development evidence only, never
   demo or release evidence (decision ARCH-11).

## Layout

```
README.md              this file
ONBOARDING.md          the teammate's first-day guide (Korean)
CLAUDE.md              rules for Claude in this repository
THIRD_PARTY.md         third-party material: what may be here, licences, citations
platform.lock          the platform tag and commit this repository builds and checks against
.gitattributes         LF line endings and binary file types (read-only for teammate sessions)
.gitignore             generated outputs, caches, local data and secrets that are never committed
docs/RELEASES.md       how a release is made and imported, its gates, the lock files
docs/thermal_model.md  the M50T thermal model: equations, sources, identification, Simscape plan
plugins/               pack plugins, one folder per plugin id (plugins/README.md); today only
                       m50t_pack/data/ and m50t_pack/thermal_ref/ (thermal draft)
layouts/               layout files written by the layout editor (layouts/README.md)
tools/layout_editor/   the drag-and-drop layout editor: index.html, editor.js, layout_core.js, style.css,
                       check_layout.py (tools/layout_editor/README.md)
tests/layout_editor/   tests of the layout editor's file rules, with two editor-made fixture layouts
tests/thermal/         tests of the thermal parameters, model, identification and the editor's preview
```

Later: `tools/pack_check.ps1` and `CHANGELOG.md` with the first plugin (S4), more `tests/` and `docs/` as needed.

The platform clone sits next to this one, for example `C:\Work\BMS_SILS\bms_sils` beside
`C:\Work\BMS_SILS\bms_sils_pack`. On the teammate's PC it is read-only: Claude only fetches, switches it to the tag in
`platform.lock` and runs the closed loop there, always with `--adapter batch`. On the team lead's laptop that folder
is the lead's own clone and the demo clone: a session here only reads it (`CLAUDE.md`, Scope).

## The module boundary

The platform owns the closed loop; this repository owns what sits inside the pack box.

```
 platform (bms-sils-team/BMS-sils-Application)                            this repository
 stimulus -> ACT: FET gating, 1-tick delay -> i_cmd_a (+charge) ------> +--------------------------+
               ^ charge / discharge enables                             | pack plugin (M04 PACK)   |
               |                                                        |  In1  i_cmd_a            |
             DUT: team C code through a C Caller                        |  Out1 v_group_v (1 x Ns) |
               ^ four float32 inputs                                    |  Out2 i_pack_a           |
             FLT: sensor-fault injector                                 |  + declared outputs      |
               ^                                                        +--------------------------+
             SENSE (AFE): Vmax / Vmin, current, one temperature <-------------------+
 recorder: signals.csv, plant.csv, result.json (the kernel writes them; the plugin fills only the `plant` block)
```

- The DUT sees only what the pack outputs, the way a BMS sees an AFE: whatever a plugin computes reaches the DUT only
  through its declared outputs and the platform's sensing, and it cannot change how runs are judged.
- Plant port `bms-sils/plant-port/1.0` (MATLAB package `+bms_pack_<id>`): `manifest`, `build`, `defaults`,
  `variables`, `facts`; ports In1 `i_cmd_a`, Out1 `v_group_v`, Out2 `i_pack_a`, plus optional declared outputs
  ([`plugins/README.md`](plugins/README.md) has the summary).
- A plugin never calls `bms_engine.*`, never adds blocks outside the subsystem it is given, never sets model-level
  settings, never uses reserved variable names, never reads the platform's plant files and never writes result.json
  keys outside its `plant` block. The kernel writes the cell facts (`cell_*`) that the validity gate reads.
- Planned guards (none runs yet: the plant-port contract is a draft that no code enforces): from step S3 the kernel
  checks the port layout and contract version and the blocks outside the pack after every build; the conformance kit
  (its first levels as the pack bench of step S2b, the full kit from S3) checks signs, units, determinism, untouched
  model settings and data licences; and at the import a release without an electrical change must leave DUT
  behaviour unchanged in the closed-loop gate. Until then these rules are kept by review and the checks of
  [`CLAUDE.md`](CLAUDE.md).
- Who decides what: the teammate decides plugin internals, the layout body format, the layout editor and thermal
  parameter data with its provenance. The team lead decides the contracts and their versions, the kernel and its
  ports, the reference plugin, every import and the platform's default pack.
- A contract change (a new input such as ambient temperature, a new output, a new plant.csv column prefix, a sensing
  node) starts as a written request to the team lead: an issue in the platform repository or a text Claude writes.
  The lead decides, raises the contract version and names a new platform tag; then `platform.lock` moves.

## platform.lock

`platform.lock` is JSON in the format of contract C30, `bms-sils/platform-lock/1` (section 3.4 of the platform's
`docs/architecture_modules.md`). The platform's `contracts/README.md` lists C30 as planned, with its folder
`contracts/platform_lock/1/` still to be written: until that folder exists, this section is the working
specification; once it exists, the platform's contract wins.

| field | meaning |
|---|---|
| `schema` | `bms-sils/platform-lock/1` |
| `repo` | the platform repository |
| `tag` | the platform tag the platform clone must be on |
| `commit` | the full commit hash that tag points to |
| `contracts` | the versions of the plant-port, pack-plugin and layout contracts this repository builds against; they equal what the platform's `contracts/` holds at that tag |

- It pins the platform clone that the conformance kit and the closed loop run against on the teammate's PC
  (`git -C ..\bms_sils switch --detach <tag>`, then the clone's HEAD must equal `commit`).
- Today it names `s1-contracts-2026-11-11`, commit `00aeb6357ed07deff239d19730b89271cff6a391`: the platform's main
  after step S1 (the contracts, the module fences and the architecture document), merged on 2026-11-11.
- It moves only when the team lead names a new platform tag: `pack-bench-preview-1` (S2b), `plant-port-preview-1`
  (S3), later release tags. Each move is a pull request the team lead reviews ("platform.lock을 옮겨줘" in
  `CLAUDE.md`); when the tag changes, Claude deletes the platform clone's harness caches on the teammate's PC before
  switching it.

## Platform documents this repository follows

Read them in the platform clone at the tag of `platform.lock`; the links show the platform's main branch on GitHub,
which can be newer than the locked tag. Paths marked S1 came with step S1 and are in the locked tag.

| document | platform path | what it gives this repository |
|---|---|---|
| module architecture, approved 2026-11-11 | [`docs/architecture_modules.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/docs/architecture_modules.md) (S1) | M04 PACK, M05 LAYOUT, M06 PHOST (section 2.3), the contracts (3.4), extension points and thermal scope (5), repositories and release flow (6), the steps (7), gates (8), rules for Claude (9) |
| Claude rules of the platform | [`CLAUDE.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/CLAUDE.md) (S1) | the team lead's side of the six requests |
| plant port, draft | [`contracts/plant_port/1.0/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/plant_port/1.0) (S1) | the functions, ports and rules a plugin implements |
| pack-plugin manifest, draft | [`contracts/pack_plugin/1/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/pack_plugin/1) (S1) | `manifest.json` of every plugin |
| layout header, draft | [`contracts/layout/1/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/layout/1) (S1) | the header of every layout file |
| job, plant.csv, signals.csv | [`contracts/job/1/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/job/1), [`contracts/plant_csv/1/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/plant_csv/1), [`contracts/signals_csv/1/`](https://github.com/bms-sils-team/BMS-sils-Application/tree/main/contracts/signals_csv/1) (S1) | what the kernel hands in and records |
| module map | [`contracts/modules.yaml`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/contracts/modules.yaml) (S1) | owners and allowed dependencies of every module |
| data sources and licences | [`docs/data_sources.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/docs/data_sources.md), [`docs/data_manifest.yaml`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/docs/data_manifest.yaml), [`docs/references.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/docs/references.md) | public datasets with licence and citation ([`THIRD_PARTY.md`](THIRD_PARTY.md)) |
| the M50T cell | [`docs/identification_m50t.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/docs/identification_m50t.md), [`references/M50T_SPEC_REFERENCE.md`](https://github.com/bms-sils-team/BMS-sils-Application/blob/main/references/M50T_SPEC_REFERENCE.md) | the identified cell model and the datasheet values |

## License

The code and documents of this repository are under the MIT License ([`LICENSE`](LICENSE)), copyright 2026 the
BMS SILS team. Material of others keeps its own terms; what may be here, its licence and its citation:
[`THIRD_PARTY.md`](THIRD_PARTY.md).
