# 팀원 PC 준비와 첫 실행 안내 (가상 배터리 팩 담당)

Onboarding guide, in Korean, for the teammate who builds the virtual battery pack plugin and the layout editor. The
rules Claude follows in this repository are in [CLAUDE.md](CLAUDE.md); the repository overview is in
[README.md](README.md).

## 한국어 요약

- 아무것도 설치되지 않은 Windows 11 PC를 처음 준비하는 순서입니다. 위에서부터 차례대로 따라 하면 됩니다.
- 설치할 것: Git for Windows, Claude Code, (선택) GitHub CLI, MATLAB R2026a와 필수 제품 3개(Simulink, Simscape,
  Simscape Battery), 커버리지용 1개(Simulink Coverage), Visual Studio 2022 Build Tools(C 컴파일러), Python 3.12.
- 설치 확인 명령 말고는 git 명령을 직접 치지 않습니다. Claude에게 "작업 시작", "커밋해줘", "올려줘" 같은 정해진 말로
  요청하면 Claude가 이 저장소의 규칙(`CLAUDE.md`)대로 처리합니다.
- 내 저장소는 팩 저장소(`bms-sils-team/BMS-sils-pack`, 쓰기 권한) 하나입니다. 플랫폼 저장소
  (`bms-sils-team/BMS-sils-Application`, 읽기 권한)는 내 PC에서 폐루프를 돌릴 때 읽기만 합니다.
- 막히면 화면의 오류를 그대로 Claude에게 보여 주세요. 그래도 풀리지 않으면 팀장에게 보냅니다.

## 시작 전 체크리스트

준비물: Windows 11(64비트), 설치할 때 관리자 확인 창(UAC)에서 "예"를 누를 수 있는 계정, 빈 디스크 약 50 GB,
메모리 16 GB 권장(8 GB면 폐루프가 느립니다), 인터넷, 팀장이 초대한 GitHub 계정, MATLAB 라이선스가 있는 MathWorks
계정, Claude Code를 쓸 수 있는 Claude 계정(3절).

- [ ] 1. GitHub 초대 수락 (5분): 두 저장소 페이지가 열린다
- [ ] 2. Git for Windows 설치와 GitHub 로그인 (15분): `git --version`, `git ls-remote`가 된다
- [ ] 3. Claude Code 설치와 로그인 (10분): `claude --version`이 된다
- [ ] 4. (선택) GitHub CLI 설치와 로그인 (5분): `gh auth status`가 로그인 상태를 보여 준다
- [ ] 5. MATLAB R2026a와 제품, C 컴파일러 (1~3시간, 대부분 내려받는 시간): `ver`, `mex -setup C`
- [ ] 6. Python 3.12 (5분): `py -3.12 --version`
- [ ] 7. PowerShell 실행 정책 메모 읽기 (2분)
- [ ] 8. Claude와 첫 세션 (20~40분): healthcheck `ready`, Tier A 174개 중 PASS 167 / FAIL 0 / INCONCLUSIVE 7,
  폐루프 예제 1개
- [ ] 9~11. 매일 쓰는 말, 규칙, 문제 해결을 한 번 읽기

터미널 여는 법: 시작 버튼을 누르고 "터미널"을 입력해 실행합니다. 프롬프트가 `PS C:\Users\...>`처럼 `PS`로 시작하면
PowerShell입니다. 이 문서의 명령은 따로 적지 않으면 PowerShell 터미널에 한 줄씩 붙여 넣고 Enter를 누릅니다. "MATLAB
명령 창에서"라고 적은 명령만 MATLAB 안의 명령 창(Command Window)에 입력합니다. 무엇을 설치한 직후에는 열려 있던
터미널을 모두 닫고 새로 엽니다. 새로 설치한 프로그램의 경로를 읽게 하려는 것입니다. Claude Code가 열려 있었다면
그것도 `/exit`로 끝내고 새 터미널에서 다시 엽니다(Claude Code도 시작할 때의 경로만 압니다).

## 1. GitHub 초대 수락

팀장이 초대한 GitHub 계정으로 https://github.com 에 로그인한 상태에서 합니다.

| 저장소 | 내 권한 | 쓰는 곳 |
|---|---|---|
| 팩 저장소 `bms-sils-team/BMS-sils-pack` | 쓰기(Write) | 팩 플러그인, 배치 편집기, 배치(레이아웃) 파일(`layouts/*.layout.json`)을 만들고 고칩니다 |
| 플랫폼 저장소 `bms-sils-team/BMS-sils-Application` | 읽기(Read) | 내 PC에서 폐루프를 돌릴 때 받아서 읽기만 합니다 |

1. 팩 저장소: GitHub가 보낸 초대 메일의 "View invitation"을 누르거나
   https://github.com/bms-sils-team/BMS-sils-pack/invitations 를 열고 "Accept invitation"을 누릅니다. 초대는 보낸
   지 7일이 지나면 사라집니다. 그때는 팀장에게 다시 보내 달라고 합니다.
2. 플랫폼 저장소: 예전에 이 저장소의 초대를 수락했다면 새 초대 없이 이미 읽기 권한이 있습니다. 2026-11-11에
   저장소가 조직 `bms-sils-team`으로 옮겨지면서 권한이 읽기로 바뀌었습니다. 초대 메일이 왔다면 같은 방법으로
   수락합니다. 예전 주소로 들어가도 새 주소로 넘어갑니다.
3. 확인: 아래 두 페이지가 모두 열리면 됩니다. 팩 저장소에는 `README.md`, `CLAUDE.md`, 이 문서가 보입니다. 두
   저장소 모두 Settings 탭이 보이지 않는 것은 정상입니다(관리자에게만 보입니다).
   - https://github.com/bms-sils-team/BMS-sils-pack
   - https://github.com/bms-sils-team/BMS-sils-Application
4. GitHub가 2단계 확인(2FA)을 켜라고 하면 화면 안내대로 켭니다.

## 2. Git for Windows 설치와 GitHub 로그인

1. https://git-scm.com/downloads/win 에서 "Click here to download"(64비트 Git for Windows Setup)를 받습니다.
2. 설치 프로그램을 실행하고, 모든 화면을 기본값 그대로 두고 Next를 누르다가 마지막에 Install을 누릅니다. 기본
   설치에 Git Credential Manager가 들어 있어서, 처음 GitHub에 접속할 때 브라우저 로그인 창을 띄우고 그 뒤로는
   로그인을 기억합니다.
3. 새 터미널을 열고 확인합니다. `git version 2.xx.x.windows.x`처럼 나오면 됩니다.

   ```powershell
   git --version
   ```

4. 커밋에 적힐 이름과 이메일을 한 번 정합니다. `<`와 `>`까지 지우고 그 자리에 내 값을 넣어 실행합니다(예:
   `git config --global user.name "Hong Gildong"`). 이름은 커밋에 보일 이름이고, 영문을 권합니다.

   ```powershell
   git config --global user.name "<커밋에 보일 이름(영문 권장)>"
   git config --global user.email "<GitHub noreply 주소>"
   ```

   noreply 주소는 https://github.com/settings/emails 의 "Keep my email addresses private" 설명에 나오는
   `숫자+아이디@users.noreply.github.com` 형식의 주소입니다. 이 주소를 쓰면 실제 이메일이 커밋 기록에 남지 않고,
   "Block command line pushes that expose my email"을 켠 계정에서 push가 거절되는 일도 없습니다.
5. GitHub 로그인을 확인합니다. 1절의 초대를 수락한 뒤에 합니다.

   ```powershell
   git ls-remote https://github.com/bms-sils-team/BMS-sils-pack.git
   ```

   처음에는 "Connect to GitHub" 창이 뜹니다. "Sign in with your browser"를 누르고, 브라우저에서 초대받은 계정으로
   로그인한 뒤 Git Credential Manager의 접근을 허용(Authorize)합니다. `refs/heads/main`으로 끝나는 줄이 나오면
   성공입니다. 로그인 정보는 Windows 자격 증명 관리자에 저장되어 다음부터는 묻지 않습니다.

## 3. Claude Code 설치와 로그인

공식 안내: https://code.claude.com/docs/en/setup (2026-11-11에 확인한 내용으로 썼습니다. 화면이나 명령이 이 문서와
다르면 공식 문서를 따릅니다.)

1. Git for Windows를 먼저 설치합니다(2절). Git이 있으면 Claude Code는 Git Bash와 PowerShell로 명령을 실행하고,
   없으면 PowerShell만 씁니다.
2. PowerShell에서 아래 명령을 실행합니다. 관리자 권한은 필요 없습니다. 내려받는 동안 진행 표시가 없으니 다음
   프롬프트가 나올 때까지 기다립니다.

   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```

   설치 프로그램은 `claude`가 있는 폴더(`C:\Users\<이름>\.local\bin`)를 경로(PATH)에 등록하지 않습니다. 설치가
   끝날 때 `Setup notes:` 아래에 `Native installation exists but C:\Users\<이름>\.local\bin is not in your PATH`가
   보이면(새 PC에서는 보통 보입니다) 아래 두 줄을 한 번만 실행하고, 터미널을 모두 닫았다가 다시 엽니다. 공식 문서
   (https://code.claude.com/docs/en/troubleshoot-install 의 "Verify your PATH")에 나온 방법이고, 관리자 권한은 필요
   없습니다.

   ```powershell
   $currentPath = [Environment]::GetEnvironmentVariable('PATH', 'User')
   [Environment]::SetEnvironmentVariable('PATH', "$currentPath;$env:USERPROFILE\.local\bin", 'User')
   ```

3. 새 터미널을 열고 확인합니다. `2.1.xxx (Claude Code)`처럼 버전이 나오면 됩니다. 그래도 `claude`를 찾을 수 없다고
   나오면 11절을 봅니다. `claude doctor`는 설치 상태를 자세히 보여 줍니다.

   ```powershell
   claude --version
   ```

4. 작업 폴더를 만들고 그 안에서 Claude Code를 처음 실행해 로그인합니다.

   ```powershell
   New-Item -ItemType Directory -Force -Path C:\Work\BMS_SILS
   cd C:\Work\BMS_SILS
   claude
   ```

   처음 실행하면 화면 테마 같은 몇 가지를 고른 뒤 로그인 방법을 묻습니다. 브라우저가 열리면 Claude 계정으로
   로그인하고 허용합니다. 이 폴더를 믿는지(trust) 물으면 Yes를 고릅니다. Claude Code는 유료 Claude 구독(Pro, Max,
   Team, Enterprise 등)이나 Claude Console 계정이 있어야 쓸 수 있고, 무료 플랜으로는 쓸 수 없습니다. 어떤 계정을
   쓸지는 팀장과 정합니다. 로그인이 끝나면 `/exit`를 입력해 나옵니다.
5. 알아 둘 것:
   - Claude는 명령을 실행하거나 파일을 바꾸기 전에 허락을 묻습니다. 내용을 읽고 Yes나 No를 고릅니다. 무엇을
     하려는 것인지 모르겠으면 No를 고르고 Claude에게 물어봅니다.
   - Esc는 Claude가 하던 일을 멈춥니다. `/exit`는 Claude Code를 끝냅니다. `claude -c`는 같은 폴더의 지난 대화를
     이어서 엽니다.
   - 허락 묻기를 끄는 옵션(예: `--dangerously-skip-permissions`)은 쓰지 않습니다.
   - WinGet으로도 설치할 수 있지만(`winget install Anthropic.ClaudeCode`) 그 방법은 자동 업데이트가 되지 않으므로
     위 명령을 씁니다.

## 4. (선택) GitHub CLI `gh`

설치하면 Claude가 pull request(PR)를 만들고, 검토가 끝난 뒤 병합까지 대신 합니다. 설치하지 않으면 Claude가 링크를
주고, 내가 GitHub 웹에서 "Create pull request"와 "Merge pull request" 버튼을 누릅니다. 설치를 권합니다.

1. 현재 사용자에게만 설치합니다(관리자 권한 필요 없음). winget을 처음 쓰면 원본 약관에 동의하는지 물을 수
   있습니다. 그때는 `Y`를 입력합니다.

   ```powershell
   winget install --id GitHub.cli -e --scope user
   ```

2. 새 터미널을 열고 로그인합니다.

   ```powershell
   gh --version
   gh auth login --hostname github.com --git-protocol https --web
   ```

   - "Authenticate Git with your GitHub credentials?"에는 Enter(Yes)를 누릅니다.
   - 화면에 나온 8자리 코드(예: `ABCD-1234`)를 보고 Enter를 누르면 브라우저가 열립니다. 코드를 넣고, 초대받은
     계정으로 허용(Authorize)합니다.
   - 터미널에 `Logged in as <아이디>`가 나오면 끝입니다.
3. 확인: `gh auth status`를 실행해 `Logged in to github.com account <아이디>`가 나오면 됩니다.
4. gh를 설치할 때 Claude Code가 열려 있었다면 `/exit`로 끝내고 새 터미널에서 다시 엽니다. 그래야 Claude가 gh를
   찾습니다.

## 5. MATLAB R2026a와 C 컴파일러

### 5-1. MATLAB R2026a와 필요한 제품

플랫폼 코드(`engine/+bms_engine/build_pack_library.m`, `build_harness.m`, `run_job.m`, `env_info.m`)와 플랫폼
README를 보고 정리한 목록입니다.

| 제품 | 필요 여부 | 쓰는 곳 |
|---|---|---|
| MATLAB | 필수 | 전부 |
| Simulink | 필수 | 폐루프 하네스 모델(C Caller, MATLAB Function 블록)과 시뮬레이션 |
| Simscape | 필수 | 전류원, 전압·전류 센서, 솔버 설정 블록(`fl_lib`, `nesl_utility`) |
| Simscape Battery | 필수 | M50T 셀과 병렬 조립 라이브러리(`batteryCell`, `batteryParallelAssembly`, `buildBattery`), 나중의 열 모델 |
| Simulink Coverage | 커버리지에만 필요 | 폐루프 실행은 기본으로 DUT C 코드의 커버리지를 기록합니다. 없으면 폐루프 명령에 `--no-coverage`를 붙입니다(Claude가 붙입니다) |
| Simscape Electrical, Simulink Test, MATLAB Coder, Embedded Coder | 필요 없음 | 플랫폼은 코드 생성을 하지 않습니다. 실행 기록에 설치 여부만 적습니다 |

1. https://www.mathworks.com/downloads/ 에서 MathWorks 계정으로 로그인하고 R2026a Windows 설치 프로그램을 받습니다.
   라이선스는 학교 라이선스 안내나 팀장 안내를 따릅니다.
2. 제품 선택 화면에서 위 표의 "필수" 4개(MATLAB, Simulink, Simscape, Simscape Battery)와 Simulink Coverage를
   고르고, 그 밖의 제품은 모두 체크를 해제합니다. 라이선스에 따라 미리 체크된 제품이 많으면 내려받는 양과 디스크
   사용량이 크게 늘어납니다. 설치 프로그램이 의존 제품을 자동으로 다시 고르면 그대로 둡니다.
3. 설치 폴더는 기본값 `C:\Program Files\MATLAB\R2026a`를 그대로 씁니다. 플랫폼 명령과 healthcheck가 이 경로를
   찾습니다.
4. 설치가 끝나면 시작 메뉴에서 MATLAB R2026a를 한 번 실행해 로그인(활성화)을 끝냅니다.
5. MATLAB 명령 창에서 확인합니다.

   ```matlab
   ver
   version
   ```

   `ver` 목록에 MATLAB, Simulink, Simscape, Simscape Battery, Simulink Coverage가 Version 26.1로 보이고, `version`이
   `26.1.0.xxxxxxx (R2026a)`로 시작하면 됩니다(뒤에 `Update N`이 붙을 수 있습니다). 업데이트는 팀장 노트북과 같은
   R2026a 업데이트(2026-11 기준 Update 5)를 씁니다. 설치 뒤 `version`의 Update 번호가 5가 아니면 팀장에게 알리고,
   업데이트를 설치하거나 바꾸기 전에는 팀장에게 묻습니다. 업데이트가 다르면 팀장 노트북의 폐루프 기준선과 비교할 때
   차이가 커질 수 있습니다.
6. PC에 다른 MATLAB 버전도 있으면 `matlab`만 입력했을 때 다른 버전이 열릴 수 있습니다. 이 프로젝트는 R2026a만
   쓰므로 항상 전체 경로로 부릅니다. PowerShell에서 확인합니다. 20~60초 뒤 `26.1.0.xxxxxxx (R2026a) ...`가 나오면
   됩니다. Claude도 MATLAB을 항상 이 전체 경로로 실행합니다.

   ```powershell
   & "C:\Program Files\MATLAB\R2026a\bin\matlab.exe" -batch "disp(version)"
   ```

### 5-2. C 컴파일러: Visual Studio 2022 Build Tools

플랫폼은 DUT(BMS 보호 로직) C 코드를 Tier A용 DLL로 빌드하고, 폐루프에서는 Simulink가 같은 C 코드를 컴파일합니다.
둘 다 Microsoft Visual C++ 2022를 씁니다. MathWorks 지원 컴파일러 목록(2026-11 확인)에 Visual C++ 2022는 있고
2026은 없으므로, Visual Studio 2026이 이미 있어도 2022 Build Tools를 설치합니다.

1. Microsoft 공식 설치 프로그램 https://aka.ms/vs/17/release/vs_buildtools.exe 를 받아 실행합니다.
2. Visual Studio Installer의 "워크로드" 탭에서 "C++를 사용한 데스크톱 개발"(Desktop development with C++)을
   체크하고, 오른쪽 구성 요소는 기본값 그대로 두고 "설치"를 누릅니다. 약 7 GB이고 15~40분 걸립니다. 재부팅하라고
   하면 재부팅합니다.
3. MATLAB을 다시 열고 명령 창에서 확인합니다.
   `MEX configured to use 'Microsoft Visual C++ 2022 (C)' for C language compilation.`이 나오면 됩니다.

   ```matlab
   mex -setup C
   ```

   다른 컴파일러(예: MinGW64)가 선택되었다고 나오면, 출력 아래쪽의 `Microsoft Visual C++ 2022 (C)` 줄에 적힌
   `mex -setup:...` 명령을 그대로 복사해 MATLAB 명령 창에서 실행하고, 위 확인을 다시 합니다. "No supported compiler"
   오류와 함께 MATLAB이 MinGW 설치를 권해도 MinGW는 설치하지 않습니다. 팀장 PC와 플랫폼은 Microsoft Visual C++
   2022를 쓰고, 다른 컴파일러로 빌드하면 폐루프 결과를 팀장 PC와 비교하기 어려워집니다.

## 6. Python 3.12

플랫폼 코드와 MATLAB 엔진 연결은 python.org의 Python 3.12(64비트)를 씁니다. Microsoft Store의 Python은 MATLAB
엔진이 지원하지 않으므로 쓰지 않습니다.

1. https://www.python.org/downloads/release/python-31210/ 의 Files 표에서 "Windows installer (64-bit)"를 받습니다.
   3.12.10(2025-04-08)이 Windows 설치 프로그램이 있는 마지막 3.12 버전입니다.
2. 첫 화면에서 "Use admin privileges when installing py.exe"는 체크된 그대로 두고, "Add python.exe to PATH"는
   체크하지 않은 채 "Install Now"를 누릅니다. 이 프로젝트는 `python` 대신 py 실행기(`py -3.12`)로 버전을 골라
   부릅니다.
3. 새 터미널에서 확인합니다. `Python 3.12.10`이 나오고 목록에 `-V:3.12`가 있으면 됩니다.

   ```powershell
   py -3.12 --version
   py --list
   ```

4. 플랫폼에 필요한 패키지는 8절의 첫 세션에서 Claude가 플랫폼 클론의 `requirements.txt`로 설치합니다(플랫폼
   폴더에서 `py -3.12 -m pip install --user -r requirements.txt`). "... which is not on PATH" 경고는 무시해도
   됩니다.

## 7. PowerShell 실행 정책

Windows 11의 기본 설정은 PowerShell 스크립트 파일(`.ps1`) 실행을 막습니다. 그래서 `.\tools\build_dut_dll.ps1`처럼
바로 실행하면 "이 시스템에서 스크립트를 실행할 수 없으므로 ... 파일을 로드할 수 없습니다"(영어로는 "running
scripts is disabled on this system") 오류가 납니다.

저장소의 스크립트는 그때마다 아래처럼 실행합니다. `-ExecutionPolicy Bypass`는 그 한 번의 실행에만 적용되고 PC
설정은 바뀌지 않습니다. 각 저장소 폴더 안에서 실행합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_dut_dll.ps1   # 플랫폼 폴더: 예제 DUT DLL 빌드
powershell -ExecutionPolicy Bypass -File .\tools\pack_check.ps1      # 팩 폴더: 팩 검사(첫 플러그인 단계에서 생깁니다)
```

- `Set-ExecutionPolicy`로 PC 설정을 바꾸지 않습니다. Claude도 같은 방식으로 실행합니다.
- 플랫폼의 웹 화면(UI) 스크립트는 이 두 클론에서 실행하지 않습니다(`CLAUDE.md` 규칙). 폐루프는 Claude가 명령줄에서
  `--adapter batch`로 돌립니다.
- 3절의 Claude Code 설치 명령(`irm ... | iex`)은 파일을 실행하는 것이 아니라서 이 설정과 상관없습니다.

## 8. Claude와 첫 세션

2~7절을 마친 뒤에 합니다. C 컴파일러(5-2)는 꼭 먼저 설치합니다(예제 DLL 빌드에 필요합니다). MATLAB 설치가 오래
걸리면 MATLAB 없이 먼저 해도 됩니다(8-4).

예전에 플랫폼 저장소를 내 PC에 받아 둔 적이 있으면(조직으로 옮기기 전, 쓰기 권한이 있던 때의 클론) 첫 프롬프트
맨 끝에 `예전 클론: <폴더 경로>` 한 줄을 덧붙여 보냅니다. 그 클론은 옛 주소를 쓰고, 올리지 않은 변경이 있을 수
있습니다. Claude는 그 폴더를 지우거나 고치지 않고 상태만 보여 줍니다(할 일 2). 그 내용을 팀장에게 보내고, 어떻게
할지는 팀장과 정합니다.

### 8-1. 시작

```powershell
cd C:\Work\BMS_SILS
claude
```

### 8-2. 첫 프롬프트

아래 상자의 내용을 그대로 복사해 Claude 입력 칸에 붙여 넣고 Enter를 누릅니다.

```text
나는 BMS SILS 팀에서 가상 배터리 팩 모듈을 맡은 팀원이고,
GitHub와 Claude Code는 처음이야. git 작업은 전부 네가 해 줘.
답은 한국어로 하고, 명령을 실행하기 전에 무엇을 왜 하는지
한 문장으로 먼저 말해 줘. 지금 폴더는 C:\Work\BMS_SILS 야.

지켜 줄 것
- 내가 쓰는 저장소는 팩 저장소뿐이야. 플랫폼 클론에서는 처음 git clone 한 번과
  git fetch, git switch --detach <태그>, git status, 읽기 명령(git log,
  git rev-parse, git describe, git worktree list, git branch --list)만 하고,
  추적 파일을 고치거나 커밋하거나 push하지 마.
- 클론 안에서 하는 git 명령은 항상 git -C <클론 폴더> 형식으로 실행해 줘.
- Python은 py -3.12 -P 로, 플랫폼 클론 루트(C:\Work\BMS_SILS\bms_sils)에서
  PYTHONPATH를 그 루트로 두고 실행해 줘.
- MATLAB은 C:\Program Files\MATLAB\R2026a\bin\matlab.exe 전체 경로로만 쓰고,
  폐루프 명령에는 항상 --adapter batch를 붙여 줘.
- 오래 걸리는 명령(패키지 설치, DLL 빌드, 폐루프 실행)은 백그라운드로 실행하거나
  시간 제한을 10분으로 두고 끝날 때까지 기다려 줘. 첫 폐루프는 5~15분 걸릴 수 있어.
  끝나기 전에 같은 명령을 다시 실행하지 말고, 시간 초과가 나면 다시 돌리기 전에
  MATLAB 프로세스가 남아 있는지 먼저 확인해 줘.
- 어떤 단계가 실패하면 파일을 고쳐서 넘어가지 말고,
  멈춰서 원인과 해결 방법을 알려 줘. 아래 할 일에 "예상 결과"로 적은 것은
  실패가 아니야.

할 일
1. 도구 확인: git --version, git config --global user.name 과 user.email,
   py -3.12 --version, gh --version(없어도 됨),
   MATLAB R2026a와 Visual Studio 2022 Build Tools(C++)가 설치되어 있는지.
   MATLAB이 있으면 & "C:\Program Files\MATLAB\R2026a\bin\matlab.exe" -batch "ver" 로
   MATLAB, Simulink, Simscape, Simscape Battery, Simulink Coverage가 있는지와
   Update 번호를 보여 주고, Simulink Coverage가 없으면 10번에 --no-coverage를 붙여 줘.
2. 클론:
   https://github.com/bms-sils-team/BMS-sils-pack.git 을 C:\Work\BMS_SILS\bms_sils_pack 으로,
   https://github.com/bms-sils-team/BMS-sils-Application.git 을 C:\Work\BMS_SILS\bms_sils 로.
   두 폴더 중 하나라도 이미 있으면 지우거나 덮어쓰지 말고 멈춰서 그 폴더의
   remote 주소, 브랜치, 바뀐 파일, 올리지 않은 커밋을 보여 줘.
   맨 끝에 예전 클론 폴더를 적었으면 그 폴더는 건드리지 말고
   같은 내용만 보여 준 뒤 계속해 줘.
3. 팩 저장소의 CLAUDE.md와 README.md를 읽고 이 세션에서도 그 규칙을 지켜 줘.
4. 권한 확인: gh가 있으면 gh api로 두 저장소의 permissions를 보여 줘
   (팩은 push true, 플랫폼은 push false가 맞아). gh가 없으면 팩 클론에서
   git push --dry-run 으로 쓰기 권한만 확인해 줘(실제로 올리지는 마).
5. 플랫폼 클론을 팩 저장소 platform.lock에 적힌 태그로 맞춰 줘
   (git fetch --tags 다음 git switch --detach <태그>, HEAD가 commit과 같은지 확인).
6. 플랫폼 루트에서 패키지 설치:
   py -3.12 -m pip install --user -r requirements.txt
7. 플랫폼 루트에서 예제 DUT DLL 빌드:
   powershell -ExecutionPolicy Bypass -File tools/build_dut_dll.ps1
8. healthcheck:
   py -3.12 -P -m bms_core healthcheck
   예상 결과: 마지막 줄 healthcheck: ready. [--] 줄은 정상이야.
   MATLAB이 아직 없으면 MATLAB R2026a 줄만 [!!]인 NOT ready가 예상 결과이니
   9번으로 넘어가 줘.
9. Tier A 스위트 (한 줄 명령):
   py -3.12 -P -m bms_core suite scenarios/generated/REQSET-M50T-3S4P-V0 --reqset requirements/REQSET-M50T-3S4P-V0.yaml --dut-params dut/dut_params_v2.json
   예상 결과: 시나리오 174개, total 줄 PASS 167 / FAIL 0 / INCONCL 7, exit code 0.
   INCONCLUSIVE 7개(REQ_UNDEFINED, NOT_REACHED_BY_DESIGN)는 설계된 결과야.
10. MATLAB R2026a가 있으면 폐루프 예제 하나 (한 줄 명령, Simulink Coverage가 없으면 --no-coverage 추가):
    py -3.12 -P -m bms_core run-b scenarios/examples/SCN-COV-CL-301.yaml --reqset requirements/REQSET-M50T-3S4P-V0.yaml --adapter batch
    예상 결과: 판정 INCONCLUSIVE, batch: ok, exit code 0.
    CHK-OUTCOME-BOUND와 CHK-PLANT-VALIDITY 두 줄만 INCONCLUSIVE(PLANT_UNVALIDATED)이고
    나머지는 PASS(CHK-RECOVERY-COND의 NOT_REACHED_BY_DESIGN 포함)가 정상이야.
    CHK-ENGINE 줄이 보이거나 batch: ok가 아니면 실패야.
11. 끝으로 한국어 표로 정리해 줘: 단계, 결과, 걸린 시간, 남은 문제와 해결 방법.
    "남은 문제"에는 예상 결과와 다른 것만 적어 줘.
```

Claude는 단계마다 허락을 묻습니다. 위 목록에 있는 일이면 Yes를 고릅니다. 목록에 없는 일(파일 삭제, 강제 push,
플랫폼 파일 수정 등)을 하려고 하면 No를 고르고 왜 필요한지 물어봅니다.

### 8-3. 성공하면 보이는 것과 걸리는 시간

| 단계 | 성공하면 보이는 것 | 시간 |
|---|---|---|
| 도구 확인 | 각 도구의 버전과 이름·이메일 | 1분 |
| 클론 | `C:\Work\BMS_SILS\bms_sils_pack`, `C:\Work\BMS_SILS\bms_sils` 두 폴더 | 1~5분 |
| 권한 확인 | 팩 `push: true`, 플랫폼 `push: false`(gh가 없으면 팩의 `git push --dry-run` 성공) | 1분 |
| 플랫폼 태그 | 플랫폼 클론이 `platform.lock`의 태그에 있음(`HEAD detached at s1-contracts-2026-11-11`). 팀장이 새 태그를 알리면 "가져와줘"로 옮깁니다 | 1분 |
| 패키지 설치 | `Successfully installed ...` 또는 `Requirement already satisfied` | 2~5분 |
| DLL 빌드 | 오류 없이 끝남(exit code 0), 플랫폼 클론에 `build\dut`, `build\dut_v2`, `build\dut_v1_as_v2` 폴더 | 1~2분 |
| healthcheck | 마지막 줄 `healthcheck: ready`. `[--]` 줄(공유 MATLAB 세션 없음, 하네스 캐시 없음, 실행 기록 없음 등)은 정상이고 `[!!]` 줄만 고치면 됩니다. MATLAB이 아직 없으면 `MATLAB R2026a` 줄만 `[!!]`인 `NOT ready`가 나옵니다(8-4) | 1분 |
| Tier A 스위트 | 시나리오 174개, `total` 줄이 PASS 167, FAIL 0, INCONCL 7, exit code 0. INCONCLUSIVE 7개는 설계된 결과입니다 | 1분 |
| 폐루프 예제 301 | 첫 줄이 `RUN-<날짜>-<번호>  SCN-COV-CL-301  INCONCLUSIVE   (batch: ok, ...)`, `CHK-TRIP-LATENCY`와 `CHK-PHYS-CUTOFF` 등은 PASS, `CHK-OUTCOME-BOUND`와 `CHK-PLANT-VALIDITY` 두 줄만 INCONCLUSIVE `PLANT_UNVALIDATED`, exit code 0 | 처음 5~15분, 다음부터 1~3분 |
| 전체 | | 20~40분 |

폐루프 예제 301이 INCONCLUSIVE인 이유: 이 예제는 셀 파라미터 단계 S3를 고정해서 쓰는데, S3에는 측정 데이터로
확인한 유효 범위가 없습니다. 그래서 플랜트 결과값의 한계 검사만 판정을 보류(PLANT_UNVALIDATED)하고, DUT 동작
검사(49틱째 과충전 트립, FET 차단, 실제 전류 차단)는 PASS입니다. 설계된 결과입니다. `CHK-ENGINE` 줄이 보이거나
`batch: ok`가 아니면 실패이므로 Claude에게 원인을 물어봅니다.

첫 폐루프 실행이 오래 걸리는 이유: 셀 병렬 조립 라이브러리와 하네스 모델을 처음 만들고 DUT C 코드를 컴파일하기
때문입니다. 만든 것은 플랫폼 클론의 `engine/harness/`(git이 무시하는 폴더)에 남아 다음 실행부터 빨라집니다.

첫 세션이 끝나면 Claude가 만든 마지막 표를 그대로 복사해 팀장에게 보냅니다. 팀장이 S2 점검(팀원 PC 준비 확인)을
끝내는 데 씁니다.

### 8-4. MATLAB이 아직 없을 때

할 일 1~9만 먼저 해도 됩니다. 이때 healthcheck는 MATLAB 줄 때문에 `NOT ready`가 나옵니다. 첫 프롬프트에 예상
결과로 적어 두었으므로 Claude는 멈추지 않고 9로 넘어갑니다. MATLAB을 설치하고 5-2의 `mex -setup C`까지 확인한 뒤,
팩 폴더에서 Claude를 열고(8-5) "플랫폼 클론에서 healthcheck와 폐루프 예제 SCN-COV-CL-301을 --adapter batch로 한 번
돌려 줘. 예상 결과는 ONBOARDING.md 8-2의 할 일 8과 10에 있어"라고 말하면 됩니다.

### 8-5. 다음부터

`/exit`로 첫 세션을 끝냅니다. 다음부터는 항상 팩 폴더에서 Claude를 엽니다. 그래야 팩 저장소의 `CLAUDE.md` 규칙이
자동으로 적용됩니다.

```powershell
cd C:\Work\BMS_SILS\bms_sils_pack
claude
```

## 9. 매일 Claude와 일하는 법

팩 저장소의 `CLAUDE.md`에 정해 둔 여섯 가지 말이 있습니다. 이 말을 하면 Claude가 정해진 순서대로 처리하고, 무언가를
바꾸는 명령은 실행 전에 무엇을 왜 하는지 한국어로 먼저 말합니다. 자세한 순서는 `CLAUDE.md`에 있습니다.

| 이렇게 말하기 | Claude가 하는 일 | 내가 할 일 |
|---|---|---|
| "작업 시작" | 지금 폴더가 팩 저장소인지 확인하고, 같은 폴더에서 다른 Claude 창이 일하고 있지 않은지 봅니다(세션 잠금). `git status`와 `git fetch`로 브랜치, 바뀐 파일, GitHub의 main이 움직였는지(`platform.lock`이 바뀌었는지 포함), 플랫폼 클론이 `platform.lock`의 태그에 있는지, MATLAB이 켜져 있는지 한국어로 알려 줍니다. 깨끗하면 최신 main에서 `<이름>/<주제>` 브랜치를 만들고, PR 전에 돌릴 검사를 말합니다 | 오늘 할 일을 한 문장으로 말하기. 처음 한 번 브랜치 이름에 쓸 짧은 이름을 물으면 영어로 답하기(예: Hong Gildong이면 영문 이니셜 `hgd`) |
| "커밋해줘" | 바뀐 파일 목록을 보여 줍니다. 올리면 안 되는 파일, 5 MB가 넘는 파일, 줄바꿈 변환으로 파일 전체가 바뀐 경우, `plugins/`나 `layouts/`에 CRLF 줄바꿈으로 저장된 파일(새 파일 포함)이 있으면 멈춥니다. main이면 브랜치를 먼저 만들고, 정해진 검사를 돌린 뒤 파일을 하나씩 지정해 커밋합니다(메시지는 영어). 커밋 번호, 파일, 검사 결과를 한국어로 알려 줍니다 | 목록이 내가 바꾼 것과 맞는지 보기 |
| "올려줘" | 브랜치를 GitHub에 올리고(push) PR을 만듭니다. gh가 없으면 PR 링크(제목·설명 포함)를 줍니다. 팀장 검토가 필요한 변경이면 팀장에게 보낼 짧은 메시지도 씁니다. 검토한 사람이 좋다고 하면 병합 커밋으로 병합하고(squash나 rebase는 쓰지 않음) 내 PC의 main을 최신으로 맞춥니다 | 내용을 보고 "병합해도 돼"라고 말하기. gh가 없으면 링크를 열어 "Create pull request"를 누르고, 병합은 "Merge pull request"와 "Confirm merge" 버튼(버튼이 "Squash and merge"나 "Rebase and merge"로 보이면 옆 화살표에서 "Create a merge commit"을 고른 뒤 누르기). 계약, `platform.lock`, `CLAUDE.md`, `.gitattributes`를 건드리거나 `electrical_change`가 true인 변경은 팀장 검토도 받고, 그때만 메시지를 팀장에게 보내기 |
| "릴리스 만들어줘" | 병합된 최신 main에서 팩 검사의 모든 단계를 돌리고, `manifest.json`의 버전과 `electrical_change`, `CHANGELOG.md`를 확인합니다. 버전(patch, minor, major)을 제안하고 물은 뒤 주석 태그 `pack-vX.Y.Z`를 만들어 올리고, 릴리스 노트(영어와 한국어 요약)와 팀장에게 보낼 짧은 메시지를 씁니다. major 버전이나 `electrical_change: true`는 팀장이 동의한 뒤에만 만듭니다 | 버전에 답하기, 메시지를 팀장에게 보내기 |
| "가져와줘" | 플랫폼으로 릴리스를 가져가는 일은 팀장이 하므로, 여기서는 내 PC의 사본만 최신으로 맞춥니다: 먼저 팩 저장소의 main을 최신으로 받아 `platform.lock`을 읽고, 플랫폼 클론을 그 태그로 옮깁니다(태그 받기, 이전 태그에서 만든 하네스 캐시를 목록으로 보여 준 뒤 지우기, `git switch --detach <태그>`). 그다음 예제 DUT DLL을 다시 빌드하고 healthcheck를 돌립니다. 실행 결과(`runs/`)는 남깁니다 | 팀장이 `platform.lock` PR을 병합했다고 알려 줬을 때, 또는 "작업 시작"이 권할 때 말하기 |
| "폐루프로 확인해줘" | 먼저 플랫폼 클론이 `platform.lock`의 태그에 있는지와 그 태그에 팩 시험 도구가 있는지 봅니다. 도구가 없으면 폐루프는 플랫폼의 기준 팩으로만 돈다고 알려 주고, 원하면 환경 확인용으로 한 번 돌립니다. 벤치 태그에서는 키트의 static, port, electrical 단계를 돌립니다. 플랜트 포트가 있는 태그에서는 SCN-COV-CL-301을 내 팩으로(override, `--adapter batch`) 돌린 뒤 키트의 loop 단계(시나리오 14개)를 기준선과 허용 오차로 비교합니다. DUT 동작 검사가 같은지와 가장 큰 전압·전류 차이를 한국어로 알려 주고, 결과에 override 실행이라고 표시합니다 | 결과 보기. override 결과는 개발 확인용입니다 |

그 밖에 자주 쓰는 말:

- "팀장이 새 플랫폼 태그 <태그>를 알려 줬어. platform.lock을 옮겨줘": 팀장이 보낸 글이 있으면 같이 붙여 넣습니다.
  Claude가 브랜치에서 `platform.lock`을 그 태그로 바꾸고, 플랫폼 클론도 그 태그로 옮겨 검사를 다시 돌린 뒤, 팀장
  검토용 PR과 팀장에게 보낼 메시지를 만듭니다.
- "팀장에게 보낼 요청 글 써줘": 계약이나 플랫폼을 바꿔야 할 때. Claude가 영어 본문과 한국어 요약으로 씁니다.
- "이 오류가 무슨 뜻이야?": 언제든지. 오류 화면을 그대로 붙여 넣어도 됩니다.

언제 무엇을 하나:

- 지금(플랫폼에 팩 시험 도구가 들어오기 전): 폐루프는 플랫폼의 기준 팩으로만 돌아갑니다(8절의 301 실행). 이
  동안에는 루프가 필요 없는 일을 합니다: 드래그 앤 드롭 배치 편집기(`tools/layout_editor/`)와 배치 파일
  (`layouts/`), 열 모델에 쓸 데이터의 출처와 라이선스 조사, 팩 저장소의 `README.md`, `plugins/README.md`,
  `layouts/README.md` 읽기. 플랫폼의 계약 문서(`contracts/`)와 설계 문서(`docs/architecture_modules.md`의 6절과
  9절)는 `platform.lock`에 S1 태그가 채워지고 플랫폼 클론을 그 태그로 옮긴 뒤에 생기므로, 그때 읽습니다.
- 팀장이 벤치 태그(계획 이름 `pack-bench-preview-1`)를 알려 주면: 템플릿 플러그인을 바탕으로 팩 코드를 만들고,
  벤치에서 static, port, electrical 단계로 확인합니다. 공개 데이터와 DUT가 없어도 됩니다.
- 플랜트 포트 미리보기 태그(계획 이름 `plant-port-preview-1`)가 나오면: 내 팩으로 폐루프(override)를 돌리고 loop
  단계까지 확인합니다.
- 2026-11-15~11-25는 시연 동결 기간입니다. 플랫폼은 시연용 기준 팩만 쓰고 팩 릴리스를 가져가지 않습니다. 팩 저장소
  작업은 계속해도 됩니다. 플랫폼이 팩 릴리스를 처음 가져가는 것은 시연 뒤입니다.
- 첫 릴리스는 배치와 셀 간격까지, 열 모델은 끈 상태를 권합니다. 열 모델은 그 뒤 팀장의 결정(온도의 의미, 온도
  결과 요구사항)을 거쳐 넣습니다.

### 9-1. 배치 편집기 쓰기

1. 파일 탐색기에서 `C:\Work\BMS_SILS\bms_sils_pack\tools\layout_editor\index.html`을 Edge나 Chrome으로 엽니다
   (더블클릭). 설치할 것은 없고 인터넷도 필요 없습니다.
2. 왼쪽에서 Ns, Np, 셀 간격, 하우징 크기를 정하고 "New"를 누르면 격자 배치가 만들어집니다. 셀을 끌어서 옮기고,
   팔레트로 끌어 놓으면 빠지며, 팔레트의 셀을 다시 하우징으로 끌어 놓습니다. T·V 센서는 셀 위에 놓으면 그 셀에
   붙습니다.
3. 오른쪽 "Checks"에 오류가 없으면 "Save..."로 팩 클론의 `layouts\` 폴더에 `<이름>.layout.json`으로 저장합니다.
4. Claude에게 "커밋해줘"라고 하면 줄바꿈 검사와 `check_layout.py` 검사를 한 뒤 커밋합니다. 배치 파일의 바이트가 곧
   식별자(SHA-256)이므로 저장한 파일을 메모장 같은 편집기로 고치지 않습니다.

자세한 사용법은 `tools/layout_editor/README.md`에 있습니다.

### 9-2. 열 모델 초안 (S10 준비)

1. 배치 편집기 오른쪽 "Thermal preview (estimate)"에 셀당 발열(W)과 주변 온도를 넣고 "Colour cells by
   temperature"를 켜면 셀마다 추정 온도가 색으로 나옵니다. 배치끼리 비교하는 용도이며 검증된 예측이 아닙니다.
2. 파라미터는 `plugins\m50t_pack\data\m50t_thermal.json`에 있고, 모든 값이 M50T 공개 자료(출처·라이선스 포함)에서
   왔습니다. 이 파일은 손으로 고치지 않고 `make_thermal_params.py`나 `identify_thermal.py`로만 다시 만듭니다.
3. 측정 데이터로 열용량과 주변 열저항을 식별하려면 Imperial M50T 데이터(Zenodo 7235858, 10637534)를 저장소 **밖**에
   받고, `docs\thermal_model.md`의 학습/검증 기록 표를 먼저 채운 뒤 Claude에게 "열 파라미터 식별해줘"라고 합니다.
   명령은 `py -3.12 -P plugins/m50t_pack/thermal_ref/identify_thermal.py --fit "<CSV>" --holdout "<CSV>" --write`입니다.
4. 시험: `py -3.12 -P -m unittest discover -s tests/thermal -v` (numpy, scipy 필요).

## 10. 꼭 지킬 규칙

1. 내 저장소는 팩 저장소 하나입니다. 플랫폼 클론은 읽기 전용입니다. Claude는 거기서 git으로는 태그 받기·옮기기·상태
   보기만 하고, 빌드와 실행 결과는 git이 무시하는 폴더(`build/`, `runs/`, `engine/harness/`)에만 생깁니다. 플랫폼을
   바꿔야 하면 Claude가 팀장에게 보낼 요청 글을 써 줍니다.
2. main에 바로 커밋하거나 push하지 않습니다. 항상 브랜치, PR, 병합 커밋 순서입니다.
3. force push는 하지 않습니다. 이미 올린 기록을 고치지 않고(rebase, amend, reset 금지), 올린 태그를 옮기거나 지우지
   않습니다. 되돌릴 때는 되돌리는 커밋(revert)을 새로 만듭니다.
4. 원시 데이터와 큰 파일은 올리지 않습니다. 공개 데이터셋과 그 사본, 실행 결과(`runs/`, `reports/`), 생성된
   라이브러리와 캐시(`slprj/`, `*.slxc`), MATLAB 자동 저장 파일, 비밀번호와 토큰, LG 셀 사양서 PDF, 플랫폼 코드의
   사본이 여기에 듭니다. 5 MB가 넘는 파일은 팀장이 먼저 정합니다(GitHub는 100 MB가 넘는 파일을 받지 않습니다).
5. 계약을 바꿔야 하면 먼저 팀장에게 묻습니다. 계약은 플랫폼과 팩 사이의 약속입니다: 플랜트 포트(입력은 전류 명령,
   출력은 직렬 그룹 전압과 팩 전류), 플러그인 `manifest.json` 형식, 배치 파일 머리말, 새 입력이나 출력, 새 열 이름.
   팀장이 정하고 새 플랫폼 태그를 알려 주면 "platform.lock을 옮겨줘"라고 말합니다(9절). Claude가 브랜치에서
   `platform.lock`을 그 태그로 바꾸고 플랫폼 클론도 옮긴 뒤 팀장 검토용 PR을 만듭니다. 팀장의 Claude가 바꾼
   `platform.lock`이 병합되었을 때는 "가져와줘"로 플랫폼 클론을 옮깁니다.
6. 데이터 파일(예: 열 파라미터)은 출처와 라이선스를 `manifest.json`에 적은 것만 씁니다. 라이선스는 사용과 재배포를
   허락해야 합니다(예: CC BY 4.0). 배치 편집기에 쓰는 외부 라이브러리는 라이선스와 함께 `THIRD_PARTY.md`에 적습니다.
7. 아직 릴리스하지 않은 내 팩으로 돌린 결과(override 실행)는 개발 확인용입니다. 시연이나 릴리스 결과로 쓰지
   않습니다.
8. 한 폴더에서는 Claude 창을 하나만 엽니다.
9. 저장소의 문서와 커밋 메시지는 영어로 쓰고, 팀 문서에는 `## 한국어 요약`을 둡니다(Claude가 씁니다). 표준이나
   규정에 대한 주장은 쓰지 않습니다.
10. 모르는 질문이나 위험해 보이는 명령(삭제, 되돌리기, 덮어쓰기)에는 No를 고르고 먼저 물어봅니다.

## 11. 문제 해결

| 증상 | 원인 | 해결 |
|---|---|---|
| `git`, `gh`, `py`가 "... 이름으로 인식되지 않습니다"(not recognized) | 설치 전에 열어 둔 터미널(과 그 안에서 시작한 Claude Code)은 새 프로그램의 경로를 모릅니다 | 터미널을 모두 닫고 새로 엽니다. Claude Code 안에서 생긴 일이면 `/exit`로 끝내고 새 터미널에서 다시 엽니다. 그래도 안 되면 로그아웃했다가 다시 로그인합니다 |
| `claude`가 "... 이름으로 인식되지 않습니다"(not recognized) | Claude Code 설치 프로그램은 `claude`가 있는 폴더(`%USERPROFILE%\.local\bin`)를 PATH에 추가하지 않습니다 | 3절 2단계의 두 줄을 한 번 실행하고 터미널을 모두 닫았다가 다시 엽니다. 그래도 안 되면 `[Environment]::GetEnvironmentVariable('PATH', 'User')`의 출력에 `.local\bin`이 있는지 보고, 공식 문서(https://code.claude.com/docs/en/troubleshoot-install)의 "Verify your PATH"를 따릅니다 |
| 클론이나 push에서 `Repository not found`, `403`, `Permission denied` | 초대를 수락하지 않았거나, 다른 GitHub 계정으로 로그인했거나, 읽기 전용인 플랫폼에 push하려 했습니다(플랫폼은 거절이 정상) | 1절을 확인합니다. gh를 설치했다면 GitHub 로그인은 gh가 맡습니다(4절에서 Yes를 고른 경우): `gh auth status`로 계정을 보고, 다른 계정이면 `gh auth logout` 뒤 `gh auth login --hostname github.com --git-protocol https --web`을 다시 실행합니다. gh가 없으면 제어판의 자격 증명 관리자, Windows 자격 증명에서 `git:https://github.com` 항목을 지우고 다시 합니다 |
| `.ps1` 스크립트 실행이 막힘 | Windows 기본 실행 정책 | 7절의 `powershell -ExecutionPolicy Bypass -File ...` |
| 한글이 깨져 보임(`�`, `ÇÑ±Û` 같은 글자) 또는 `'cp949' codec can't ...` 오류 | 한국어 Windows의 콘솔은 코드 페이지 949(cp949)를 쓰고, 저장소 파일과 Claude 화면은 UTF-8을 씁니다. MATLAB과 컴파일러의 한글 메시지가 섞이면 깨져 보일 수 있습니다 | 깨져 보이기만 하면 결과에는 영향이 없습니다. 오류로 멈추면 메시지 전체를 Claude에게 보여 줍니다. `chcp`나 Windows 설정의 "Beta: 세계 언어 지원을 위해 Unicode UTF-8 사용"은 바꾸지 않습니다(플랫폼은 949에서 시험했습니다) |
| 다른 MATLAB 버전이 열림(`version`에 R2026a가 없음) 또는 `MATLAB R2026a not found` | PATH에 다른 MATLAB이 먼저 있거나, R2026a를 다른 폴더에 설치했습니다 | 항상 `C:\Program Files\MATLAB\R2026a\bin\matlab.exe` 전체 경로로 부릅니다. 다른 폴더에 설치했다면 기본 폴더로 다시 설치하는 것이 가장 간단합니다(healthcheck는 기본 경로를 봅니다). 임시로는 `setx BMS_MATLAB_EXE "<R2026a의 matlab.exe 전체 경로>"`를 실행하고 새 터미널을 엽니다 |
| MATLAB 라이선스 오류(`License checkout failed`, `License Manager Error`, 제품이 라이선스에 없다는 메시지) | 라이선스에 Simscape Battery나 Simulink Coverage가 없거나 활성화가 끝나지 않았습니다 | MATLAB에서 `ver`로 제품을 확인하고, 도움말의 라이선싱 메뉴에서 소프트웨어 활성화(Help > Licensing > Activate Software)를 다시 합니다. 학교 라이선스라면 학교의 MATLAB 안내를 따릅니다. Simulink Coverage만 없으면 폐루프 명령에 `--no-coverage`를 붙입니다 |
| `mex -setup C`가 "No supported compiler was found", 또는 healthcheck `[!!] MSVC x64 ... not found` | C++ 워크로드 없이 Build Tools를 설치했거나, 설치한 뒤 MATLAB을 다시 열지 않았습니다 | 5-2를 다시 확인하고 MATLAB을 다시 엽니다. MATLAB이 권하는 MinGW는 설치하지 않습니다 |
| `mex -setup C`가 MinGW64 같은 다른 컴파일러를 쓴다고 나옴 | 다른 C 컴파일러가 먼저 선택되어 있습니다 | 5-2의 3단계대로 출력의 `Microsoft Visual C++ 2022 (C)` 줄에 적힌 `mex -setup:...` 명령을 MATLAB 명령 창에서 실행합니다 |
| healthcheck `[!!] DUT DLL ... missing` | 예제 DLL을 아직 빌드하지 않았습니다 | 플랫폼 폴더에서 `powershell -ExecutionPolicy Bypass -File .\tools\build_dut_dll.ps1`(8-2의 할 일 7) |
| "Windows 보안 경고" 창에서 python.exe(또는 MATLAB)의 네트워크 접근을 물음 | 프로그램이 통신 포트를 열려고 합니다 | "개인 네트워크"만 체크하고 "공용 네트워크"는 체크를 풀고 "액세스 허용"을 누릅니다. 이 작업에는 다른 PC에서 이 PC로 들어오는 연결이 필요 없습니다 |
| 폐루프가 오래 걸리거나 멈춘 것 같음 | 첫 실행은 라이브러리·하네스 생성과 C 컴파일 때문에 5~15분 걸립니다. Claude Code가 끝나기를 기다리며 실행하는 명령은 기본 2분, 최대 10분이 지나면 끊기므로, 긴 명령은 백그라운드로 돌립니다(첫 프롬프트에 적어 두었습니다) | 기다립니다. 한 번에 20분(시간 제한 1200초)이 넘으면 플랫폼이 실행을 끝내고 기록을 남깁니다. Claude가 시간 초과로 명령이 끊겼다고 하면, 같은 명령을 다시 돌리기 전에 MATLAB 프로세스가 남아 있는지 먼저 확인하게 합니다(같은 하네스를 두 MATLAB이 동시에 만들면 서로 망가뜨립니다). 작업 관리자에서 MATLAB을 직접 끄지 말고 Claude에게 말합니다 |
| `python`을 입력하니 Microsoft Store가 열림 | Windows의 앱 실행 별칭입니다 | 무시하고 항상 `py -3.12`를 씁니다. Store의 Python은 설치하지 않습니다 |
| Claude Code가 Git Bash를 찾지 못한다고 함 | Git을 기본 폴더가 아닌 곳에 설치했습니다 | 공식 문서(https://code.claude.com/docs/en/setup)의 Windows 설정 부분을 따라 `CLAUDE_CODE_GIT_BASH_PATH`를 정합니다 |

## 부록: 용어

- 저장소(repository): 프로젝트 파일과 변경 기록을 담는 곳입니다. GitHub에 원본이 있고, 내 PC에는 사본(클론)이
  있습니다.
- 브랜치(branch): main을 건드리지 않고 작업하는 갈래입니다. 이 저장소에서는 `<이름>/<주제>` 형식을 씁니다.
- 커밋(commit): 변경을 기록한 한 단위입니다. push는 내 커밋을 GitHub에 올리는 일입니다.
- PR(pull request): 내 브랜치를 main에 합쳐 달라는 요청입니다. 검토한 뒤 병합(merge)합니다. 이 팀은 병합 커밋만
  씁니다.
- 태그(tag): 특정 커밋에 붙인 이름표입니다. 플랫폼 버전(`platform.lock`에 적힘)과 팩 릴리스(`pack-vX.Y.Z`)에
  씁니다.
- 폐루프(closed loop): 팩 출력, 센싱, C 코드 DUT, FET 제어, 다시 팩으로 이어지는 시뮬레이션입니다. 팩 플러그인은
  이 루프에서 팩 부분만 맡고, 나머지는 플랫폼 코드라서 팩을 바꿔도 그대로입니다.
- DUT: 시험 대상인 BMS 보호 로직 C 코드입니다. 플랫폼이 예제 DUT를 DLL로 빌드합니다.
- Tier A: MATLAB 없이 DUT DLL만으로 틱 단위로 돌리는 시험입니다(8절의 할 일 9).
- Tier B: MATLAB/Simulink로 돌리는 폐루프 실행입니다(8절의 할 일 10). 이 저장소에서는 항상 `--adapter batch`로
  돌립니다.
- healthcheck: 실행 전에 DUT DLL, C 컴파일러, 요구사항 세트, MATLAB 등을 점검하는 플랫폼 명령입니다. `[!!]` 줄은
  고쳐야 하고 `[--]` 줄은 참고용입니다.
- override 실행: 아직 릴리스하지 않은 내 팩 폴더를 플랫폼이 쓰도록 지정한 실행입니다. 개발 확인용입니다.
- 키트(팩 검사): 팩 플러그인을 단계별(static, port, electrical, loop, determinism)로 검사하는 도구입니다. 팩
  저장소에서는 `tools/pack_check.ps1`로 부릅니다.
