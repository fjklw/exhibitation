# 국내 박람회 일정 — 휴대폰 앱 + 알림

- **안드로이드 앱** (`android/`, 여러 사람용): 설치하면 바로 사용. ☆·관심 분야는 각자 폰에 저장되고 알림도 폰이 직접 띄움 (토큰·ntfy 불필요) → 아래 [안드로이드 앱](#안드로이드-앱)
- **웹앱**: GitHub Pages 웹앱(`docs/`). 안드로이드 Chrome에서 '홈 화면에 추가'하면 앱처럼 열립니다.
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

## 안드로이드 앱

`android/` — Kotlin + Jetpack Compose. 서버는 지금 그대로(Actions 수집 → `docs/events.json`)이고, 앱은 공개 저장소의
`docs/events.json` 하나만 읽습니다. 사용자 정보는 어디로도 보내지 않습니다.

| 기능 | 내용 |
|---|---|
| 화면 | 캘린더 · 목록 · 분야별 · ★ 관심 · 검색/전시장·분야 필터 · 당겨서 새로고침 · 오프라인(마지막 받은 일정) |
| ☆ D-7 알림 | 개막 7~0일 전 사이 한 번 |
| 관심 분야 신규 알림 | ⚙에서 고른 분야에 **이 폰이 처음 보는** 박람회가 생기면 묶어서 한 번 (설치 직후 목록은 제외) |
| 확인 주기 | 매일 09:30 무렵 (WorkManager, 안드로이드가 시각을 조정할 수 있음). ⚙ '지금 확인'으로 즉시 |
| 업데이트 | 앱이 GitHub Release 최신 버전을 확인해 '새 버전 받기' 띠를 보여 줌 |

### 동료에게 설치 안내
1. 저장소 **Releases** 페이지에서 `expo-schedule-vX.Y.Z.apk` 다운로드
2. "출처를 알 수 없는 앱 설치" 허용 (다운로드한 브라우저/파일 앱에 대해)
3. Play 프로텍트 경고가 뜨면 "세부정보 → 무시하고 설치"
4. 앱을 열고 ☆을 누르면 알림 권한을 물음 → 허용
5. 알림이 늦게 오면: 설정 → 애플리케이션 → 박람회 일정 → 배터리 → **제한 없음**

### 배포 (새 버전 내기)
처음 한 번:
1. 서명키 만들기: `powershell -ExecutionPolicy Bypass -File android\tools\make-keystore.ps1`
   → 저장소 Settings → Secrets and variables → Actions 에 `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`
   - **.jks 파일과 비밀번호는 반드시 따로 백업** (잃으면 기존 설치본을 업데이트할 수 없음)

매번:
```
git tag v0.1.0
git push origin v0.1.0
```
→ Actions '안드로이드 앱'이 테스트 후 서명된 APK·AAB를 Releases에 올림. 버전 번호는 태그에서 자동 (`v1.2.3` → versionCode 10203), 매번 올려야 함.

`android/` 를 고쳐 main에 push하면 테스트·lint·debug APK 빌드만 함 (Actions 실행 결과의 Artifacts에서 debug APK 받기 가능. debug 앱은 이름 끝에 `.debug`가 붙어 정식 앱과 따로 설치됨).

### 개발 환경
- **Android Studio** 설치 → `android/` 폴더 열기 (JDK·SDK 포함). 필요 SDK: Platform 37.2 (Studio가 안내)
- 명령줄: `cd android` → `gradlew.bat testDebugUnitTest assembleDebug`
- 폴더 경로에 한글이 있어 `gradle.properties`에 `android.overridePathCheck=true` 를 넣어 둠
- 알림 판단 로직: `android/app/src/main/java/io/github/fjklw/expo/logic/NotificationPlanner.kt` (= `expo/notify.py`의 앱 버전), 단위 테스트는 `app/src/test/`
- debug 빌드의 ⚙에는 "[디버그] 관심 분야 3건을 신규로 보고 확인" 버튼이 있어 신규 알림을 바로 시험할 수 있음
- `events.json` 형식은 **필드 추가만** (구버전 앱 호환). 지우거나 뜻을 바꿀 땐 `schema` 번호를 올리고 앱도 같이 고칠 것

### 나중에 Play 스토어
- 개발자 계정 $25(1회) + 신원 인증
- 신규 개인 계정은 **테스터 12명 이상 × 14일 비공개 테스트** 후 프로덕션 신청 가능 (동료를 테스터로)
- 개인정보처리방침 URL 필요 (수집 없음 → `docs/privacy.html` 한 장이면 됨), 데이터 보안 양식 "수집·공유 없음"
- 업로드: Releases의 `.aab`. 지금 서명키를 Play '업로드 키'로 그대로 사용
- applicationId `io.github.fjklw.expo` 는 바꾸지 말 것
- Google의 사이드로드 앱 개발자 인증 의무화가 국가별로 단계 시행 중 — 한국 적용 시점 확인 필요 (적용되면 APK 배포에도 개발자 등록 필요)
