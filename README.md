# 제6회 창의융합 AI·SW 캠프 — 진로 세특 관찰 기록 시스템

선생님이 **로그인 없이 링크만으로** 관찰 기록을 남기고,
**Google Sheets**에 실시간으로 취합되는 Streamlit 웹 앱입니다.
공유용 화면에는 **관찰 기록 입력만** 표시됩니다.

## 구성

| 파일 | 설명 |
|------|------|
| `app.py` | 선생님용 입력 화면 → Google Sheets 자동 저장 |
| `htmls/index.html` | (참고용) 학생 카드형 UI |
| `requirements.txt` | Python 의존성 |
| `.streamlit/secrets.toml.example` | Google 인증/시트 설정 예시 |

## 빠른 실행

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Sheet ID + 서비스 계정 JSON 설정 후
streamlit run app.py
```

## 입력 기능

- **선생님 선택**: 주지석, 구정화, 김용득, 강효주, 이가현, 장재원, 재갈은지, 정시우, 서예준, 채영우
- **활동일**: 7/22-23(수-목), 7/24(금), 7/27(월), 7/28(화)
- **개별 학생** 기록 또는 **팀 전체** 기록
- 팀 기록 시 팀원별 **맡은 역할 / 기여한 점 / 활동 내용**
- 핵심 역량·관찰 사실 → 저장 시 Google Sheets `관찰기록` 탭에 행 누적 (헤더 서식 포함)

## Google Sheets 연동 (운영자)

1. [Google Cloud Console](https://console.cloud.google.com/)에서 프로젝트 생성  
2. **Google Sheets API**, **Google Drive API** 사용 설정  
3. **서비스 계정** 생성 → JSON 키 다운로드  
4. **본인 Google 계정의 스프레드시트**를 만들고, 서비스 계정 이메일에 **편집자**로 공유  
5. 시트 URL의 `/d/` ~ `/edit` 사이 문자열이 Sheet ID  
6. `.streamlit/secrets.toml` 또는 `credentials.json`에 인증 정보 배치  

```toml
google_sheet_id = "YOUR_SHEET_ID"
worksheet_name = "관찰기록"
```

> `credentials.json` / `.streamlit/secrets.toml` 은 `.gitignore`에 포함되어 있으며 **절대 커밋하지 마세요.**

## 라이선스 / 용도

학교 캠프 행정·세특 자료 취합용 내부 도구입니다.
