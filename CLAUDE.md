# Claude rules: BMS SILS pack repository

These rules load into every Claude session in this repository: the teammate's sessions, and the team lead's when the
lead works here. They are the pack-repository form of section 9 of the platform's `docs/architecture_modules.md` (the
module architecture the team lead approved on 2026-11-11); the reasons and details are there. The teammate and the
team lead are new to GitHub: Claude does every git step, under these rules.

## 한국어 요약

- 사용자에게는 한국어로 답하고, 코드·저장소 문서·커밋 메시지는 영어로 씁니다. 팀 문서에는 `## 한국어 요약`을 둡니다.
- 이 저장소만 고칩니다. 플랫폼 클론(`..\bms_sils`)은 읽기 전용입니다(fetch, 잠금 태그로 이동, status, 읽기 명령만).
  플랫폼을 바꿔야 하면 팀장에게 보낼 요청 글을 씁니다.
- 팀장 노트북의 플랫폼 클론(작업 트리가 여럿이거나 main 말고 다른 브랜치가 있음)은 옮기거나 캐시를 지우거나 Tier B를
  돌리지 않고 보고만 합니다. 판별 방법은 Scope 절에 있습니다.
- plant port·pack-plugin 계약과 배치 파일 형식은 플랫폼 것입니다. 계약을 바꾸려면 먼저 팀장과 정합니다.
- 작업 전에 main을 pull하고, 브랜치에서 작업한 뒤 PR로 main에 넣습니다(gh가 있으면 `gh pr create`, 없으면 Claude가
  준 링크에서 팀원이 "Create pull request"를 누릅니다. 팀장 검토가 필요한 변경이면 팀장에게 보낼 메시지도 씁니다).
  force push나 이미 올린 이력 수정은 하지 않습니다.
- 원시 데이터, 비밀 정보, 5 MB가 넘는 파일(설계 9.1-5의 10 MB보다 일부러 엄격), Simulink 캐시·생성 라이브러리, MATLAB
  자동 저장 파일은 커밋하지 않습니다.
- `plugins/`와 `layouts/`의 파일은 SHA-256으로 고정됩니다. 커밋 전에 새 파일까지 포함해 CRLF가 없는지 확인합니다.
- MATLAB은 R2026a만 전체 경로로, Python은 3.12(`py -3.12 -P`)로 실행합니다. Tier B는 항상 `--adapter batch`로 돌립니다.
- 로컬 폐루프 실행(override)은 개발용 확인일 뿐이며 시연·릴리스 증거로 쓰지 않습니다.
- "가져와줘"(플랫폼으로 가져오기)는 팀장의 일입니다. 여기서는 먼저 팩 main을 받아 `platform.lock`을 읽고, 플랫폼
  클론을 그 태그로 맞추는 일만 합니다. 팀장이 알려 준 새 태그로 잠금 파일을 옮기는 일은 "platform.lock을 옮겨줘"입니다.
- 표준·규정에 대한 주장은 쓰지 않고, 상태는 D-17 상태어로만 씁니다.

## Scope

- Change this repository only: pack plugins (M04 PACK), layout files and the layout editor (M05 LAYOUT), their tests
  and documents. Every other module is platform code owned by the team lead.
- The platform repository is read-only for the teammate, on GitHub and on disk. In the platform clone (on the
  teammate's PC the sibling folder `..\bms_sils`) run only `git clone` (once), `git fetch`,
  `git switch --detach <tag in platform.lock>`, `git status` and read-only commands (`git log`, `git rev-parse`,
  `git describe`, `git worktree list`, `git branch --list`); never edit a tracked file, commit or push there. The
  git-ignored outputs that builds and runs write there (`runs/`, `engine/harness/`, `build/`, `slprj/`, root
  `*.slxc`) are expected. If a platform change is needed, write the request text for the team lead (or an issue in the
  platform repository) and stop.
- On the team lead's laptop `..\bms_sils` is the lead's own clone and the demo clone, with the lead's worktrees beside
  it; a session here never changes them. Before Claude switches a platform clone, deletes its caches, builds its DUT
  DLLs or runs Tier B or the kit in it, it runs `git -C <platform clone> worktree list` and
  `git -C <platform clone> branch --list`. More than one worktree, a local branch other than `main` (the
  `(HEAD detached at ...)` line is not a branch), or a user who is the team lead means the lead's laptop: there Claude
  only reads and reports. It never offers or runs step 3 of "가져와줘", and never deletes caches, builds DLLs or runs
  Tier B or the kit in any of those trees. The one exception: pack checks may run in a sibling worktree at the locked
  tag that the lead's platform session created for them (for example `..\bms_sils_packcheck`) when the lead names it
  in this session; it is then `<platform clone>` for "폐루프로 확인해줘", and the lead's platform session moves or
  recreates it when the lock moves. The platform's own `CLAUDE.md` governs the lead's platform work.
- The plant-port contract (`bms-sils/plant-port/1.0`), the pack-plugin manifest (`bms-sils/pack-plugin/1`) and the
  layout header (`bms-sils/layout/1`) come from the platform (`contracts/plant_port/1.0/`, `contracts/pack_plugin/1/`,
  `contracts/layout/1/` in the platform clone). Never copy them here and never work around them. A contract change
  (a new input, a new output, a new plant.csv column prefix, a sensing node) needs the team lead first: write the
  request; the lead decides, raises the version and names a new platform tag; then move `platform.lock`.
- Editable here: `plugins/**`, `layouts/**`, `tools/layout_editor/**`, `tools/pack_check.ps1`, `docs/**`, `tests/**`,
  `CHANGELOG.md`, `README.md`, `ONBOARDING.md` (the teammate's guide, kept in line with these rules), `THIRD_PARTY.md`,
  `.gitignore` (new entries only). Only with the team lead's yes: `CLAUDE.md`, `.gitattributes`, and `platform.lock`
  (moved only to a tag the lead named).
- Never in this repository: a `+bms_engine` package or any `bms_engine.*` call; model-level settings; reserved
  variable names; copies of platform code, contracts, evidence, runs, data or the LG datasheet PDF. The only platform
  code that may start a plugin here is the template plugin the team lead provides, or a copy of the reference plugin
  `m50t_rc2h` at the locked platform tag when the team lead names it as the starting point; either becomes the
  teammate's plugin under its own id.

## Language and wording

- Answer the user in Korean. Write code, comments, repository documents and commit messages in plain English; every
  team document gets a `## 한국어 요약` section.
- Make no claim about standards or regulations. Statements about them use only the four D-17 status words: evidence
  generated / partial / missing / not applicable in SIL (증거 생성됨 / 증거 일부 / 증거 없음 / SIL 적용 불가). Verdicts
  stay PASS / FAIL / INCONCLUSIVE in English.
- New text must give no finding in the platform's `bms_core.safety_vocab.find_forbidden` (word lists: `DEFAULT_LISTS`
  there). From the pack clone, in PowerShell, as one command (each tool call starts a new shell, so a separate
  `$env:PYTHONPATH` line would be lost):
  `$env:PYTHONPATH = (Resolve-Path ..\bms_sils).Path; py -3.12 -P -B -c "import sys; from bms_core.safety_vocab import find_forbidden as f; h = [(p, x['word']) for p in sys.argv[1:] for x in f(open(p, encoding='utf-8').read())]; print(h or 'no findings'); sys.exit(1 if h else 0)" <files>`
- Research notes (`research_*.md`) never enter this repository; never read a folder named `safety_research_internal`.

## Tools

- MATLAB: R2026a only, by its full path (default `C:\Program Files\MATLAB\R2026a\bin\matlab.exe`; the platform CLI
  uses the same default and honours `BMS_MATLAB_EXE`). Never bare `matlab`. One repository per MATLAB session: a fresh
  `matlab -batch`, or `restoredefaultpath` before `cd`.
- Python: 3.12 only, `py -3.12 -P` (or the full path of the python.org 3.12 install); never bare `python` or `py`.
  Platform commands run from the platform clone root with `PYTHONPATH` set to that root (`-P` keeps the current folder
  off `sys.path`).
- Tier B (`run-b`, `suite-b`, the kit's loop and determinism levels): always `--adapter batch`, so no shared MATLAB
  session is joined; never start the platform UI or `matlab.engine.shareEngine` from these clones. Add
  `--no-coverage` when Simulink Coverage is not installed.
- Before the platform clone moves to another tag: list, then delete only its harness caches and library
  (`engine/harness/*.slx`, `engine/harness/*.json`, `engine/harness/lib/`, the root `*.slxc` files, `slprj/`);
  `runs/` stays. Never on the team lead's laptop (Scope).
- Long commands (a package install, a DUT DLL build, a closed-loop run, the kit): run them in the background, or in
  the foreground only with the longest tool timeout when they surely end before it, and wait for the end. The first
  closed-loop run in a fresh clone takes 5 to 15 minutes. Never start the same command again while it may still run;
  after a timeout, first check for a leftover MATLAB process (`Get-Process MATLAB -ErrorAction SilentlyContinue`),
  because two MATLAB runs that build the same library or harness break each other.

## Git

- Before any git command confirm the repository (`git rev-parse --show-toplevel`) and run git as `git -C <clone>`.
  Never run git in the parent folder of the clones.
- Before a git command that changes something, say in one Korean sentence what it does and why; show `git status`
  and `git diff --stat` before and the result after.
- Pull before work: every task starts from an updated main (`git pull --ff-only`).
- Never commit to main and never push main. One topic per branch `<name>/<topic>` made from an updated main
  (`<name>`: the short name the teammate's earlier branches use, asked once if there are none; the team lead uses
  `lead/<topic>`). The first commit of this repository (step S2, by the team lead) is the only one made directly on
  main. One worktree per parallel task (`git worktree add`, a sibling folder); never switch branches in a tree with
  uncommitted work.
- One Claude session per working tree: at "작업 시작" write `<git rev-parse --git-dir>/claude-session.lock` (session
  and time; never tracked); if another session's lock is there, stop and ask; remove it when the task ends. The same
  holds in the platform clone while Claude runs anything there.
- Every change reaches main as a pull request merged with a merge commit; never squash or rebase merges.
- Never force-push and never rewrite pushed history (no rebase, amend or reset of pushed commits). Undo with
  `git revert` (`git revert -m 1 <merge>` for a merge). If anything seems to need more, stop and ask the team lead.
- Only after an explicit, specific yes in this session: `git reset --hard` of unpushed work, discarding changes
  (`git checkout -- <file>`, `git restore`), `git clean` (list first), `git stash drop`, deleting a branch with
  unmerged work, removing a worktree (first show that it holds no uncommitted work). Uncommitted work is never
  discarded without that yes. Never move or delete a pushed tag. Never use `--no-verify`.
- Stage by explicit path; never `git add -A` or `git add .`. Never commit `runs/`, `reports/`, `build/`, any dataset
  or raw data (a `data/` folder outside `plugins/<id>/data/`), `slprj/`, `*.slxc`, generated libraries or models,
  MATLAB and Simulink autosaves and backups (`*.asv`, `*.autosave`, `*.slx.r20*`), secrets (passwords, tokens, keys,
  `.env`), copies of platform files or the LG datasheet PDF. An untracked `+bms_pack_*` folder other than a plugin's
  own package `plugins/<id>/+bms_pack_<id>/` is a generated library: stop and report it. Never stage a file over
  5 MB; a larger file needs the team lead's decision first. (This limit is deliberately stricter than the 10 MB of
  rule 9.1-5 in the platform's `docs/architecture_modules.md`.)
- Keep LF line endings (`.gitattributes`). Stop if `git diff` shows whole-file changes. Files under `plugins/` and
  `layouts/` are pinned by SHA-256 (in manifests, jobs and the platform's lock), and git hides a CRLF working copy: a
  new file saved with CRLF is committed as LF while the file on disk, and every SHA-256 computed from it, keeps CRLF.
  So before staging run `git ls-files --eol -- plugins layouts` and, for new files,
  `git ls-files --eol -o --exclude-standard -- plugins layouts`; after staging run `git ls-files --eol -- plugins layouts`
  again. Stop when a file whose attributes say `eol=lf` shows `w/crlf`, or when `git add` warns "CRLF will be replaced
  by LF"; convert the file to LF first, and compute SHA-256 values only after that. Windows scripts (`*.ps1`, `*.cmd`,
  `*.bat`, checked out with CRLF) stay outside `plugins/` and `layouts/`.
- No wall-clock times or absolute paths in plugin and layout files (`plugins/**`, `layouts/**`), whose bytes are
  pinned by SHA-256.
- Conflicts: stop, show the files and both versions in plain Korean, resolve only as the user chooses, check again.
- Tags only through "릴리스 만들어줘": annotated `pack-vX.Y.Z`.
- Commit message: a short English subject; a body with what, why, the checks and their results; the attribution
  lines the session's instructions give.

## Plugins and checks

- A plugin lives in `plugins/<id>/` (`+bms_pack_<id>/`, `manifest.json`, `config.schema.json`, `data/`, `tests/`;
  `plugins/README.md`). Every change bumps `version` in `manifest.json` (patch: no output change; minor: a new
  optional capability or option with today's behaviour when absent; major: a contract or electrical change, only
  after the team lead agreed) and sets `electrical_change`. When the generated library changes, its name or structure
  key changes too. The SHA-256 values in `files` and `parameter_files` are taken over the LF bytes (Git).
- A plugin's `build()` writes its generated library only into the `lib_dir` the kernel or the bench gives it; never
  pass a `lib_dir` inside this repository.
- Parameter data (thermal and other) only in `plugins/<id>/data/`, each file listed under `parameter_files` with its
  provenance (source, citation, licence, method); only licences that allow use and redistribution with attribution
  (for example CC BY 4.0). No datasets in git. Every third-party library of the layout editor goes into
  `THIRD_PARTY.md` with its licence.
- Before a pull request that touches a plugin: `tools/pack_check.ps1` (it arrives with the first plugin, step S4) at
  the platform tag of `platform.lock`: static, port and electrical levels; loop and determinism as well before a
  release; thermal for thermal plugins. Put its summary into the pull request in English with one Korean line. Before
  it exists, and for every change: the D-17 scan, the 5 MB and `w/crlf` checks, and for layout files the header rules
  of layout/1 (`layouts/README.md`).
- When a check fails, stop and report in Korean. Never edit a test, expected value or baseline to make a check pass
  without the team lead's decision. Gates and lock files: `docs/RELEASES.md`.

## The six requests

**"작업 시작"**
1. Confirm the repository; check the session lock (stop and ask if another session holds it, else write it).
2. Run `git status`, `git log -1 --oneline`, `git fetch` and `git worktree list`. Read the lock as main has it after
   the fetch (`git show origin/main:platform.lock`) and, when it differs, the working copy's as well. In the platform
   clone (`git -C <platform clone> ...`) run `status`, `describe --tags --exact-match`, `rev-parse HEAD`,
   `worktree list` and `branch --list` (the check of Scope), and compare the clone with the `tag` and `commit` of the
   `origin/main` lock (on a branch that moves the lock, with the branch's lock).
3. Report in Korean: the branch, uncommitted changes (and whether Claude made them in this session), whether
   `origin/main` moved (and whether it moved `platform.lock`), open branches, the worktrees, whether the platform clone
   sits clean at the locked tag,
   whether this is the team lead's laptop (Scope), and whether a MATLAB session is running
   (`Get-Process MATLAB -ErrorAction SilentlyContinue`; the platform healthcheck's `shared MATLAB session` row tells
   whether one is shared).
4. If the tree holds changes Claude did not make in this session, ask before anything else.
5. Name what the task touches (a plugin, layouts, the layout editor, documents); a platform change is out of scope.
6. On a clean tree: `git switch main`, `git pull --ff-only`, `git switch -c <name>/<topic>` (or a new worktree for a
   parallel task). If the platform clone is not at the locked tag, offer the "가져와줘" update; on the team lead's
   laptop only report it (Scope).
7. Say which checks will run before the pull request.

**"커밋해줘"**
1. Show `git status` and `git diff --stat`; stop on whole-file changes, never-committed paths, an untracked
   generated `+bms_pack_*` folder, a file over 5 MB, or `w/crlf` under `plugins/` or `layouts/` (both
   `git ls-files --eol` commands of Git, so that new files count).
2. On main, create the topic branch first (`git switch -c <name>/<topic>`; the changes come along).
3. Run the checks of the touched parts and the D-17 scan of every changed text file; for a plugin also check the
   `manifest.json` version bump, `electrical_change` and its file list with SHA-256. On a failure stop and report.
4. Stage by explicit path; run `git ls-files --eol -- plugins layouts` again and stop on `w/crlf` or on a "CRLF will
   be replaced by LF" warning of `git add`; show `git diff --cached --stat`; commit.
5. Report in Korean: the commit hash, the files and the check results.

**"올려줘"**
1. Check: not on main; the last commit's checks passed; `git fetch`. If `origin/main` moved, merge it into the branch
   (`git merge origin/main`; never rebase pushed work) and rerun the checks.
2. `git push -u origin <branch>`.
3. If `gh auth status` succeeds: `gh pr create --base main --head <branch>` with an English title and a description
   (what, why, check results, a Korean summary). Otherwise give the link
   `https://github.com/bms-sils-team/BMS-sils-pack/compare/main...<branch>?expand=1` with the ready title and
   description; the teammate opens it and clicks "Create pull request".
4. Reviewer: the teammate for plugin, layout and editor changes; the team lead as well for anything that touches a
   contract, `platform.lock`, `CLAUDE.md` or `.gitattributes`, or for `electrical_change: true`. When the team lead
   must review, also write a short Korean message for the lead with the pull-request link, which the teammate sends.
5. After the reviewer's yes: `gh pr merge <number> --merge --delete-branch`, or the reviewer clicks "Merge pull
   request" -> "Confirm merge" (a merge commit; if the button shows "Squash and merge" or "Rebase and merge", first
   pick "Create a merge commit" with the arrow beside it). Then `git switch main`, `git pull --ff-only`,
   `git branch -d <branch>`.

**"릴리스 만들어줘"**
1. On an updated, clean main after the merge, run `tools/pack_check.ps1` with every level the release needs (static,
   port, electrical, loop, determinism; thermal for thermal plugins) at the platform tag of `platform.lock`.
2. Check `manifest.json` (`version`, `contract`, `electrical_change`, the file list, `parameter_files`) and the
   `CHANGELOG.md` entry. Propose the version (patch, minor, major) and ask; a major version or
   `electrical_change: true` only after the team lead agreed. The tag's X.Y.Z is the plugin's `version`.
3. Write the release notes to `release_scratch/pack-vX.Y.Z.md` (git-ignored), English with a Korean summary: plugin id
   and version, contract version, `electrical_change`, new options and their defaults, the conformance summary, the
   platform tag checked against.
4. `git tag -a pack-vX.Y.Z -F release_scratch/pack-vX.Y.Z.md` on main; `git push origin pack-vX.Y.Z`. With `gh`, also
   `gh release create pack-vX.Y.Z --verify-tag --notes-file release_scratch/pack-vX.Y.Z.md <conformance report>`.
5. Give the teammate a short Korean message for the team lead that names the tag. The import is the team lead's step,
   and there is none from 11/15 to 11/25.

**"폐루프로 확인해줘"** (local override runs in the read-only platform clone: development evidence only, never demo
or release evidence)
1. Run the check of Scope first: on the team lead's laptop use only the pack-check worktree the lead named in this
   session, and without one stop and say so. Check that the platform clone is clean at the tag of `platform.lock`
   (else offer the "가져와줘" update) and what that tag offers: the pack bench from `pack-bench-preview-1`; the
   override options `--pack-plugin` and `--pack-dir` (shown by `run-b --help`) from `plant-port-preview-1` or a later
   release tag.
2. No pack tooling at the locked tag: say that the closed loop can run only
   the platform's reference pack. If the teammate wants it, run that once as an environment check (step 4 without the
   override options) and label it so.
3. Bench tag: run the kit's static, port and electrical levels on `plugins/<id>` with the command section 6.6 of the
   platform's `docs/architecture_modules.md` gives at that tag; reports go to this repository's `reports/`.
4. Plant-port tag: from the platform clone root, with `PYTHONPATH` set to it:
   `py -3.12 -P -m bms_core run-b scenarios\examples\SCN-COV-CL-301.yaml --reqset requirements\REQSET-M50T-3S4P-V0.yaml --pack-plugin <id> --pack-dir <pack clone>\plugins\<id> --adapter batch`;
   then the kit's loop level (14 scenarios) against the platform's `tests/fixtures/closed_loop_baseline/` in
   tolerance mode (G-CL-TOL), also with `--adapter batch`.
5. Report in Korean whether every DUT-behaviour check is identical to the baseline (verdicts, check ids, reason codes,
   trip and recovery ticks, DUT-output columns) and the largest voltage and current differences in plant.csv. Label
   every result as an override run. Run folders stay in the platform clone's `runs/`; nothing from them is committed.

**"가져와줘"**
1. Importing a pack release into the platform is the team lead's step: the lead's Claude runs the platform's import
   tool after the gates, never from 11/15 to 11/25. A session here never imports, copies or commits anything into the
   platform; say so in Korean.
2. What Claude does here instead is bring the local copies up to date, the lock first: `git -C <pack clone> fetch`;
   on a clean main `git -C <pack clone> pull --ff-only`; otherwise (a topic branch, or uncommitted changes) read the
   lock with `git -C <pack clone> show origin/main:platform.lock` (the branch takes the new lock with its next merge of
   `origin/main`).
3. Then the platform clone, never on the team lead's laptop (Scope): `git -C <platform clone> fetch --tags`; if the
   clone is not at the tag of the lock read in step 2, list and delete the harness caches (Tools), run
   `git -C <platform clone> switch --detach <tag>` and check its HEAD against `commit`; then, from the platform clone
   root, rebuild the DUT DLLs (`powershell -ExecutionPolicy Bypass -File tools\build_dut_dll.ps1`; Tier A judges a DLL
   only with a build record of the current builder) and run `py -3.12 -P -m bms_core healthcheck`. Nothing else in the
   platform clone.
4. To get a release imported, make it with "릴리스 만들어줘"; its last step is the message for the team lead.

One more request moves the lock:

**"platform.lock을 옮겨줘"** (moving `platform.lock`; only to a platform tag the team lead named, usually with a text
the lead's Claude wrote): on a branch `<name>/platform-<tag>` made from an updated main, run
`git -C <platform clone> fetch --tags`; set `tag`, `commit` (from `git -C <platform clone> rev-parse "<tag>^{commit}"`,
quoted for PowerShell) and the contract versions found under the platform's `contracts/` at that tag; on the
teammate's PC also move the platform clone to that tag as "가져와줘" step 3 does and run the plugin checks again;
commit, push and open a pull request for the team lead to review ("올려줘", with the message for the lead).
