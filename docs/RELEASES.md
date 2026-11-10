# Pack releases

How a pack release is made here, how the team lead imports it into the platform, the gates on the way and the two
lock files. Source: sections 6.5, 8 and 9.5 of the platform's `docs/architecture_modules.md`.

## 한국어 요약

- 릴리스는 main에 병합된 플러그인에 주석 태그 `pack-vX.Y.Z`를 붙이는 것입니다(X.Y.Z = `manifest.json`의 버전).
  태그 전에 `platform.lock`의 플랫폼 태그에서 `tools/pack_check.ps1`의 모든 수준(static, port, electrical, loop,
  determinism, 열 플러그인이면 thermal)이 통과해야 합니다.
- 팀장이 플랫폼 브랜치에서 가져오기 도구로 태그를 가져오고, 해시·라이선스 검사와 게이트(G-PACK, G-ML, G-CL)를 거쳐
  병합합니다. 11/15~11/25에는 가져오지 않습니다. 플랫폼 기본 팩은 팀장이 따로 바꾸기 전까지 참조 플러그인입니다.
- `electrical_change: false`인 릴리스는 DUT 동작 검사가 기준선과 같아야 하고, `true`면 메이저 버전이며 팀장 검토와
  새 기준선이 필요합니다. 팀원 PC에서는 G-CL-TOL(판정·틱 동일, plant.csv는 팀장이 정한 허용 오차 안)을 씁니다.
- 잠금 파일은 둘입니다. 이 저장소의 `platform.lock`은 플랫폼 클론의 태그를, 플랫폼의 plugins lock은 가져온 릴리스의
  파일과 해시를 고정합니다.

## Making a release (teammate; Claude does it on "릴리스 만들어줘")

1. The change is merged into main through a pull request; the local main is up to date and clean.
2. `tools/pack_check.ps1` (from step S4) passes at the platform tag of `platform.lock` with every level the release
   needs: static, port, electrical, loop and determinism; thermal as well for a thermal plugin. Its conformance report
   (contract C31, `bms-sils/pack-conformance/1`) is written to `reports/`, which git ignores.
3. `manifest.json` is ready: `version` bumped (patch: no output change; minor: a new optional capability or option
   with today's behaviour when absent; major: a contract or electrical change, only after the team lead agreed),
   `electrical_change` set against the previous release, `files` and `parameter_files` with their SHA-256 over the LF
   bytes. `CHANGELOG.md` (created with the first plugin) has an entry for the version.
4. The release notes are prepared in `release_scratch/pack-vX.Y.Z.md` (git-ignored): English with a Korean summary,
   naming the plugin id and version, the contract version, `electrical_change`, new options with their defaults, the
   conformance summary and the platform tag checked against.
5. The annotated tag `pack-vX.Y.Z` (X.Y.Z = the plugin's `version`) is made on main with the notes as its message and
   pushed. With GitHub CLI, a GitHub release carries the same notes and the conformance report.
6. A short message to the team lead names the tag. Tags are never moved or deleted once pushed; a fix is a new version.

## Import into the platform (team lead; the lead's Claude does it on "가져와줘" in the platform)

1. Never from 11/15 to 11/25 (demo freeze); the demo runs the reference pack.
2. On a platform branch `lead/pack-<id>-vX.Y.Z`, the platform's import tool (planned for step S3) copies the files the
   manifest lists from the tag into the platform, checks every SHA-256, refuses a parameter file without a provenance
   and an accepted licence, runs the conformance kit (static, port, electrical, loop, determinism), records the
   release in the plugins lock with its licences, writes the conformance report and commits.
3. Gates: G-PACK, G-ML, G-CL (G-CL-TOL and the lead's review when `electrical_change` is true), G-PY; then a pull
   request in the platform and a merge commit.
4. The platform's default pack stays the reference plugin `m50t_rc2h` until a separate, explicit change of the
   plugins lock (decision ARCH-10). Every platform run record names the pack identity it ran with.
5. Rollback: the lead reverts the import commit; the previous release stays in the plugins lock's history.

## Gates

| gate | what runs | acceptance |
|---|---|---|
| G-PACK | the conformance kit on a candidate plugin: static (the licence check included: every parameter file has a provenance with source, citation and an accepted licence, and no dataset file is committed), port, electrical, loop, determinism, and thermal for a thermal plugin | every check of the required levels passes; the report is attached to the release and to the import pull request |
| G-CL-TOL | the closed-loop baseline runs (G-CL) on a PC other than the team lead's laptop, or for a release with `electrical_change` | identical verdicts, check ids, reason codes, trip and recovery ticks and DUT-output columns of signals.csv; plant.csv within the limits the team lead signs off (decision ARCH-14; proposals: 0.1 mV and 1 mA on another PC, 1 microvolt and 1 microampere for a thermal-off teammate plugin on the team lead's laptop) |

- The static, port and electrical levels need no closed loop and no public data: they form the pack bench of step
  S2b (platform tag `pack-bench-preview-1`). The loop and determinism levels need a platform tag with the plant port
  (`plant-port-preview-1`, or a release after the demo).
- A release with `electrical_change: false` must give identical DUT-behaviour checks on the 14-scenario suite and
  byte-identical CSVs on the team lead's laptop (or plant.csv within the signed tolerance). A release with
  `electrical_change: true` is a major version and needs the team lead's review, re-recorded evidence and a new
  baseline.
- The team lead's laptop is the canonical gate machine; bytes can differ between PCs, so the teammate's PC uses
  G-CL-TOL. Local override runs check a plugin during development; they are never release or demo evidence.

## The lock files

| lock | where | pins | written by | changes when |
|---|---|---|---|---|
| `platform.lock`, contract C30 `bms-sils/platform-lock/1` | this repository, root | the platform tag and commit the kit and the closed loop run against, and the versions of the plant-port, pack-plugin and layout contracts | the team lead's Claude first (when S1 is merged), then Claude here on the team lead's instruction, by pull request | the team lead names a new platform tag |
| the plugins lock, contract C29 `bms-sils/plugins-lock/1` (JSON at the platform root, planned for step S3) | platform | the default plugin, and every vendored release file by file: id, version, repository, tag, commit, files with SHA-256, tree SHA-256, import date and person, conformance report SHA-256, licences; the frozen reference plugin `m50t_rc2h` included | only the platform's import tool (the reference entry: the S3 extraction, then only a lead decision) | an import, or the team lead's explicit change of the default |

`README.md` explains the fields of `platform.lock`.
