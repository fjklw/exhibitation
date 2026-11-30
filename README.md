# 국내 박람회 일정 — 휴대폰 앱 + 알림

- **앱**: GitHub Pages 웹앱(`docs/`). 안드로이드 Chrome에서 '홈 화면에 추가'하면 앱처럼 열립니다.
- **갱신**: GitHub Actions가 매일 09:00(KST) 무렵 전시장 6곳을 수집합니다 (`.github/workflows/update.yml`).
- **알림** (ntfy 앱):
  - ☆ 표시한 박람회 → 개막 7일 전 (D-7~당일 사이 한 번)
  - 앱 ⚙에서 고른 관심 분야에 새 박람회가 올라오면 → 묶어서 한 번

## 처음 한 번 설정

1. **저장소**: GitHub에서 빈 **Public** 저장소를 만들고 이 폴더를 push.
2. **Pages**: 저장소 Settings → Pages → Source `Deploy from a branch`, Branch `main` / `/docs` → Save.
   앱 주소: `https://<아이디>.github.io/<저장소이름>/`
3. **알림 토픽**: Settings → Secrets and variables → Actions → New repository secret
   - Name `NTFY_TOPIC`, Value = 남이 추측하기 어려운 이름 (예: `expo-` + 무작위 문자열)
4. **토큰** (앱이 ☆·관심 분야를 저장소에 저장할 때 사용):
   GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token
   - Repository access: **Only select repositories** → 이 저장소
   - Permissions → Repository → **Contents: Read and write**
   - 만료일은 원하는 만큼 (만료되면 앱 ⚙에 새 토큰을 넣으면 됨)
5. **휴대폰**
   - Play 스토어에서 **ntfy** 설치 → `+` → 3번의 토픽 이름 입력 → Subscribe
   - Chrome으로 앱 주소 열기 → 메뉴 ⋮ → **홈 화면에 추가**
   - 앱 ⚙ → 토큰 붙여넣기, 관심 분야 체크 → 저장 ("저장됨"이 뜨면 완료)
6. **첫 실행 확인**: 저장소 Actions 탭 → '박람회 일정 갱신' → Run workflow.
   로그의 전시장별 건수가 PC 실행 결과와 비슷한지 확인 (해외 IP를 막는 사이트가 있으면 0건/실패로 나옴).

## 파일

| 경로 | 내용 |
|---|---|
| `expo/` | 수집기 (`main.py`가 전체 실행) |
| `expo/export_json.py` | 앱 데이터 `docs/events.json` 생성 |
| `expo/notify.py` | 알림 판단·전송. `python -m expo.notify --dry-run` 으로 보낼 내용 미리보기 |
| `docs/` | 휴대폰 웹앱 |
| `prefs.json` | 앱에서 저장한 ☆·관심 분야 (앱이 자동으로 만들고 고침) |
| `output/last.json` | 지난 수집 목록 ('신규' 판정용) |
| `output/notified.json` | 이미 보낸 알림 기록 (중복 방지) |
| `분류키워드.txt` | 분야 분류 규칙 — 고친 뒤 push 하면 다음 갱신부터 반영 |

PC의 `run.bat`은 엑셀(`output/박람회일정.xlsx`)이 필요할 때 수동으로 쓰면 됩니다. PC에서 실행해도 알림은 보내지 않습니다 (`NTFY_TOPIC`이 없으므로).
