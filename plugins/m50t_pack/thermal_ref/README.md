# plugins/m50t_pack/thermal_ref/

Python reference of the M50T pack thermal model and of the thermal network file it writes for the platform's heat
model. Design, sources and limits: [`docs/thermal_model.md`](../../../docs/thermal_model.md).

## 한국어 요약

- `make_thermal_params.py`: M50T 공개 자료(출처·라이선스 포함)로 `../data/m50t_thermal.json`을 만듭니다.
- `thermal_model.py`: 셀당 열 노드 하나의 회로망(정상 상태, 과도 응답)과 열 회로망 파일(`<이름>.thermal.json`)의
  내용. 플랫폼 Simscape 열 모델이 쓸 숫자의 출처이자 시험의 기준입니다.
- `identify_thermal.py`: Imperial M50T 측정 CSV로 열용량 C와 주변 열저항 R_amb를 식별하고, 검증용 기록으로
  제안된 오차 한계 안에 드는지 확인합니다. `--write`를 붙이면 파라미터 파일과 편집기 상수가 함께 갱신됩니다.
- 필요한 것: Python 3.12, numpy, scipy(플랫폼 `requirements.txt`에 있음). 측정 데이터는 저장소에 넣지 않습니다.

## Commands (from the pack clone root, PowerShell)

```
py -3.12 -P plugins/m50t_pack/thermal_ref/make_thermal_params.py
py -3.12 -P plugins/m50t_pack/thermal_ref/identify_thermal.py --fit "<CSV>" --holdout "<CSV>" [--holdout "<CSV>"] [--write]
py -3.12 -P -m unittest discover -s tests/thermal -v
```

`make_thermal_params.py` keeps an existing `identified` block. `identify_thermal.py --write` replaces it and updates the
`THERMAL` constants of `tools/layout_editor/layout_core.js`; the identified values become active only when the hold-out
acceptance is met. Fill in the fit and hold-out table of `docs/thermal_model.md` before the first run.

## Rules

- Every number in the parameter file names a source about the LG INR21700-M50T with an accepted licence
  (`THIRD_PARTY.md`). No M50 data.
- Measurement files stay outside the repository; only their file name and SHA-256 are recorded.
- The platform imports nothing from this folder before the plugin's manifest lists it.
