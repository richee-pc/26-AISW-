# 제6회 창의융합 AI·SW 캠프 — 진로 세특 관찰 기록 시스템

선생님이 **로그인 없이 링크만으로** 관찰 기록을 남기고,
**Google Sheets**에 실시간으로 취합되는 Streamlit 웹 앱입니다.
공유용 화면에는 **관찰 기록 입력만** 표시됩니다.

## 구성

| 파일 | 설명 |
|------|------|
| `app.py` | 선생님용 입력 화면 → Google Sheets 자동 저장 |
| `google_apps_script/Code.gs` | **초간단** 시트 연동용 Apps Script |
| `htmls/index.html` | (참고용) 학생 카드형 UI |
| `requirements.txt` | Python 의존성 |
| `.streamlit/secrets.toml.example` | 설정 예시 |

## 빠른 실행

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# 아래 초간단 연동 후 webhook URL만 넣고
streamlit run app.py
```

## Google Sheets 연동 — 초간단 (권장, 약 3분)

GCP·서비스 계정 없이 **본인 시트 + URL 한 줄**이면 됩니다.

1. [sheets.google.com](https://sheets.google.com)에서 **새 스프레드시트** 만들기  
2. 메뉴 **확장 프로그램 → Apps Script**  
3. 기본 코드를 지우고 `google_apps_script/Code.gs` 내용을 **전부 붙여넣기 → 저장**  
4. **배포 → 새 배포 → 웹 앱**
   - 실행 계정: **나**
   - 액세스: **모든 사용자**
   - 배포 후 나온 **웹 앱 URL** 복사  
5. `.streamlit/secrets.toml`에 한 줄:

```toml
google_sheets_webhook_url = "여기에_웹앱_URL"
```

6. `streamlit run app.py` → 저장하면 시트에 **관찰기록** 탭이 생기고 행이 쌓입니다.

> `secrets.toml`은 `.gitignore`에 포함되어 있으며 **절대 커밋하지 마세요.**

## 입력 기능

- **선생님 선택**: 주지석, 구정화, 김용득, 강효주, 이가현, 장재원, 재갈은지, 정시우, 서예준, 채영우
- **활동일**: 7/22-23(수-목), 7/24(금), 7/27(월), 7/28(화)
- **개별 학생** 기록 또는 **팀 전체** 기록
- 팀 기록 시 팀원별 **맡은 역할 / 기여한 점 / 활동 내용**

## (선택) 서비스 계정 방식

웹훅 대신 GCP 서비스 계정을 쓰려면 `README` 이전 안내와
`.streamlit/secrets.toml.example` 하단 주석을 참고하세요.

## 라이선스 / 용도

학교 캠프 행정·세특 자료 취합용 내부 도구입니다.
