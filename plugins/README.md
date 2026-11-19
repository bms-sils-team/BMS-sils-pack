# plugins/

One folder per pack plugin (module M04 PACK). The first plugin, `m50t_pack` 0.1.0, comes with step S4 (from the template plugin of step S2b or a copy of the platform's reference plugin `m50t_rc2h`). This
page summarises the plant port and the manifest; the platform's contracts at the tag of `platform.lock` are
authoritative: `contracts/plant_port/1.0/` and `contracts/pack_plugin/1/` (drafts from step S1).

Ahead of it, `m50t_pack/` holds only the thermal draft for step S10: `data/m50t_thermal.json` (parameters with
sources) and `thermal_ref/` (Python reference and identification; [`docs/thermal_model.md`](../docs/thermal_model.md)).
They are not part of any manifest yet and reach the platform only through a release once the plugin lists them.

## 한국어 요약

- 플러그인마다 폴더 하나(`plugins/<id>/`)를 둡니다. 첫 플러그인 `m50t_pack` 0.1.0은 S4에서 들어옵니다. 지금
  `m50t_pack/`에는 S10 열 모델 초안(`data/m50t_thermal.json`, `thermal_ref/`)만 있습니다.
- 플러그인은 MATLAB 패키지 `+bms_pack_<id>`로 plant port 1.0 함수 다섯 개(`manifest`, `build`, `defaults`,
  `variables`, `facts`)를 구현합니다. 입력은 전류 지령 `i_cmd_a`, 출력은 그룹 전압 `v_group_v`(1×Ns)와 팩 전류
  `i_pack_a`입니다.
- 받은 서브시스템 아래에만 블록을 만들고, 모델 설정·예약 변수·`bms_engine` 함수·플랫폼 plant 파일은 쓰지 않습니다. 셀
  파라미터는 커널이 넘긴 구조체에서만 가져옵니다.
- 바꿀 때마다 `manifest.json`의 버전을 올리고 `electrical_change`를 적습니다. 정확한 규칙은 플랫폼 계약 문서가
  기준입니다.

## Folder of one plugin

```
plugins/<id>/
  +bms_pack_<id>/        MATLAB package: manifest.m, build.m, defaults.m, variables.m, facts.m (plant port 1.0)
  manifest.json          pack-plugin manifest (bms-sils/pack-plugin/1)
  config.schema.json     JSON Schema of the plugin's options (pack.options of a job)
  data/                  parameter files with provenance and licence (for example thermal data, later)
  tests/                 the plugin's own tests
```

## Plant port 1.0 (`bms-sils/plant-port/1.0`)

| function | does |
|---|---|
| `m = manifest()` | returns the content of `manifest.json` |
| `b = build(sys, ns, np, cfg, cell0, lib_dir, structural_sha256)` | adds blocks only below `sys`, the subsystem the kernel gives; returns `library`, `blocks` (every block it created) and `ports`; uses `structural_sha256` (computed once by the platform) in its library name and records it in the library sidecar |
| `d = defaults(ns, np)` | name/value pairs for the model-workspace defaults of every variable it uses |
| `v = variables(cfg, init, cell, ns, np, tgrid)` | name/value pairs the kernel sets per run; every name lies in the manifest namespace |
| `f = facts(cfg, cell, init)` | the plugin's part of the `plant` block of result.json: applied features, ignored inputs, warnings, `thermal_validity`; never `cell_*` or any other top-level key |

| port | signal | unit and sign |
|---|---|---|
| In1 | `i_cmd_a` | A, double scalar, +charge = into the pack's + terminal, held at the tick rate |
| Out1 | `v_group_v` | V, 1 x Ns double; element k = terminal voltage of series group k, group 1 at the + terminal, at the AFE sense points |
| Out2 | `i_pack_a` | A, double, +charge = into group 1 |
| Out3, optional | `temp_cell_c` | degC, 1 x Ns*Np, index (k-1)*Np + j |
| Out4, optional | `soc_cell` | 1 x Ns*Np |
| Out5, optional | `i_cell_a` | A, 1 x Ns*Np |
| In2, optional | `t_ambient_c` | degC, scalar, tick rate |

Rules a plugin keeps:
- The pack current equals the command (ideal current imposition); no algebraic loop; deterministic (two runs give
  identical bytes).
- Blocks only below `sys`; variables only in the manifest namespace, never the kernel's (`temp_ts`, `i_request_ts`,
  `use_plant`, `syn_*`, `inj_*`, `dut_*`, `log_*`, `ts_s`, `stop_time_s`; the full list is the platform's
  `contracts/plant_port/1.0/reserved_names.yaml`); no model-level settings (solver, `MaxStep`, `ZeroCrossControl`,
  custom code and coverage settings belong to the kernel; a plugin may only declare needs); no `set_param` at run time.
- Package and library names unique per plugin and per generated structure; when the generated library changes, its
  name or structure key changes too.
- Cell parameters only from the struct the kernel hands in; never a `bms_engine.*` call, the platform's plant files,
  `bms_core`, or the DUT, injector, sensing or actuator blocks and variables.
- An input the plugin cannot honour gives a flag and a warning in `facts`, never silence.
- From the plant-port tag on, a contract or plugin mismatch is reported as the check CHK-PACK (reason codes
  PACK_CONTRACT and CONTRACT_VERSION; `run-b` exits with 2), not as an ordinary engine error, and the kit fails on it.

## Manifest (`bms-sils/pack-plugin/1`)

Fields: `schema`, `id`, `version`, `contract` (the plant-port version), `package`, `library_prefix`, `var_namespace`,
`cell` ("LG INR21700-M50T", fixed), `electrical_change`, `capabilities` (`thermal`, `layout`, `ambient_input`,
`initial_temperature`, `per_cell_outputs`, `plant_faults`), `options` (per option: `type`, `unit`, `min`, `max`,
`values`, `default`, `structural`, `label`, `help`), `outputs`, `sensing_node`, `parameter_files` (`path`, `sha256`,
`provenance` with `source`, `citation`, `licence`, `method`), `thermal_validity`, `tested_sizes` (`ns`, `np`,
`sim_s_per_s`), `files` (`path`, `sha256`), `source`.

- `version` is semantic: patch = no output change; minor = a new optional capability or option, today's behaviour when
  absent; major = a contract or electrical change (only after the team lead agreed). Every change bumps it and sets
  `electrical_change` against the previous release.
- Options marked `structural` (cell spacing, the layout file, the thermal model) enter the structural SHA-256, so a
  new structure gets a new library name and a new harness.
- A plugin that adds resistance between the cells and the sense points declares `sensing_node`; such a release is
  `electrical_change: true` (decision ARCH-20).
- The platform's limits are Ns 1-16 and Np 1-8; `tested_sizes` says which sizes the plugin was run at and how fast
  (large packs are slow: 16S8P took 395 s for 4 s simulated with today's pack).
- Thermal data files (contract `bms-sils/thermal-params/1`, later) live in `data/` and are never added to the
  platform's plant files. Without a thermal model, spacing and layout have no physical effect, and the plugin says so
  in `facts`.
