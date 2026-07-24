# 제6회 창의융합 AI·SW 캠프 — 진로 세특 관찰 기록 시스템

강사·멘토가 **로그인 없이 링크만으로** 학생별 관찰 기록을 남기고,
**Google Sheets**에 실시간으로 취합하는 Streamlit 웹 앱입니다.

## 구성

| 파일 | 설명 |
|------|------|
| `app.py` | Streamlit 메인 앱 (폼 입력 → Google Sheets, HTML 화면 열기) |
| `htmls/index.html` | 학생 카드형 관찰 기록 UI (로컬 저장 + CSV 내보내기) |
| `requirements.txt` | Python 의존성 |
| `.streamlit/secrets.toml.example` | Google 인증/시트 설정 예시 |

## 빠른 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

브라우저에서 앱이 열리면:

1. **관찰 기록 입력** — Streamlit 폼으로 입력 후 Google Sheets에 저장  
2. **HTML 기록 화면** — `htmls/index.html` 을 앱 안에서 열람·사용  
3. **연동 설정 안내** — 시트 연동 상태 점검

## Google Sheets 연동 사전 설정 (요약)

1. [Google Cloud Console](https://console.cloud.google.com/)에서 프로젝트 생성  
2. **Google Sheets API**, **Google Drive API** 사용 설정  
3. **서비스 계정** 생성 → JSON 키 다운로드  
4. 취합용 스프레드시트를 만들고, 서비스 계정 이메일(`...@....iam.gserviceaccount.com`)에 **편집자**로 공유  
5. 시트 URL의 `/d/` ~ `/edit` 사이 문자열이 Sheet ID  
6. 아래 중 한 가지로 인증 정보를 배치:

**방법 A — secrets.toml (권장)**

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# secrets.toml 에 Sheet ID 와 서비스 계정 JSON 필드 입력
```

**방법 B — credentials.json**

프로젝트 루트에 다운로드한 JSON을 `credentials.json` 으로 저장하고,
`.streamlit/secrets.toml` 에는 `google_sheet_id` 만 넣어도 됩니다.

```toml
google_sheet_id = "YOUR_SHEET_ID"
worksheet_name = "관찰기록"
```

7. `streamlit run app.py` 실행 후 저장하면 `관찰기록` 탭에 행이 누적됩니다.

> `credentials.json` / `.streamlit/secrets.toml` 은 `.gitignore`에 포함되어 있으며 **절대 커밋하지 마세요.**

## 입력 항목

- 입력 교강사 정보 (이름·소속)
- 대상 학생 (학년/반/번호/이름)
- 주요 활동 내용 및 주제
- 핵심 역량 (창의성, 협업, 문제해결력, 주도성 등) + 척도
- 구체적 관찰 사실 (세특 변환용 객관적 사실 가이드 포함)

## 라이선스 / 용도

학교 캠프 행정·세특 자료 취합용 내부 도구입니다.
