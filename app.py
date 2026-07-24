"""
제6회 창의융합 AI·SW 캠프 — 진로 세특 관찰 기록 Streamlit 앱

기능 요약
---------
1. 로그인 없이 링크로 접속해 학생별 관찰 기록을 입력
2. '저장' 시 Google Sheets에 행 단위로 실시간 누적 저장 (gspread)
3. 기존 htmls/index.html 화면을 Streamlit에서 바로 열어볼 수 있음

실행 방법
---------
    pip install -r requirements.txt
    streamlit run app.py

인증 설정은 README.md 또는 .streamlit/secrets.toml.example 을 참고하세요.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

# ---------------------------------------------------------------------------
# 페이지 기본 설정 (모바일·PC 반응형)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="캠프 세특 관찰 기록",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# 상수 / 학생 명단 (htmls/index.html 과 동일)
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
HTML_PATH = BASE_DIR / "htmls" / "index.html"

# Google Sheets 헤더 (첫 행). 시트에 없으면 자동으로 추가합니다.
SHEET_HEADERS = [
    "기록시각",
    "교강사",
    "학년",
    "반",
    "번호",
    "이름",
    "활동주제",
    "핵심역량",
    "주제이해도",
    "문제해결",
    "협업태도",
    "관찰사실",
    "진로관련성",
    "기타의견",
]

# 핵심 역량 체크박스 항목
COMPETENCY_OPTIONS = [
    "창의성",
    "협업 능력",
    "문제해결력",
    "주도성",
    "의사소통",
    "기술 이해",
]

# 캠프 참여 학생 명단 (학년, 반, 번호, 이름)
STUDENTS: list[dict[str, Any]] = [
    {"grade": 2, "class": 7, "num": 7, "name": "김민재"},
    {"grade": 2, "class": 7, "num": 10, "name": "문지우"},
    {"grade": 2, "class": 7, "num": 12, "name": "박찬준"},
    {"grade": 2, "class": 3, "num": 2, "name": "강은찬"},
    {"grade": 2, "class": 3, "num": 19, "name": "한송우"},
    {"grade": 2, "class": 5, "num": 14, "name": "전지훈"},
    {"grade": 2, "class": 5, "num": 16, "name": "정진우"},
    {"grade": 2, "class": 6, "num": 16, "name": "신제용"},
    {"grade": 2, "class": 1, "num": 2, "name": "김명환"},
    {"grade": 2, "class": 1, "num": 6, "name": "노휘준"},
    {"grade": 2, "class": 1, "num": 10, "name": "방가헌"},
    {"grade": 2, "class": 1, "num": 15, "name": "임규완"},
    {"grade": 2, "class": 8, "num": 4, "name": "김은호"},
    {"grade": 2, "class": 8, "num": 11, "name": "박은찬"},
    {"grade": 2, "class": 9, "num": 12, "name": "신승민"},
    {"grade": 2, "class": 9, "num": 21, "name": "하선호"},
]


# ---------------------------------------------------------------------------
# Google Sheets 연동 유틸
# ---------------------------------------------------------------------------
def _load_service_account_info() -> dict[str, Any] | None:
    """
    서비스 계정 JSON을 다음 우선순위로 불러옵니다.
    1) st.secrets["gcp_service_account"]  (Streamlit Cloud / secrets.toml)
    2) credentials.json 파일 (로컬 개발용)
    """
    # 1) Streamlit secrets
    try:
        if "gcp_service_account" in st.secrets:
            # secrets.toml 의 [gcp_service_account] 섹션 → dict 변환
            return dict(st.secrets["gcp_service_account"])
    except Exception:
        # secrets 미설정 시 조용히 다음 방법으로 진행
        pass

    # 2) 로컬 credentials.json
    for candidate in (
        BASE_DIR / "credentials.json",
        BASE_DIR / "service_account.json",
    ):
        if candidate.exists():
            try:
                with candidate.open("r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                st.warning(f"인증 파일 읽기 실패 ({candidate.name}): {exc}")

    return None


def _get_spreadsheet_config() -> tuple[str | None, str]:
    """시트 URL/ID 와 워크시트 이름을 secrets 또는 기본값에서 가져옵니다."""
    sheet_id = None
    worksheet_name = "관찰기록"

    try:
        sheet_id = st.secrets.get("google_sheet_id") or st.secrets.get("GOOGLE_SHEET_ID")
        worksheet_name = st.secrets.get("worksheet_name", worksheet_name)
    except Exception:
        pass

    return sheet_id, worksheet_name


@st.cache_resource(show_spinner=False)
def get_gspread_client():
    """
    gspread 클라이언트를 한 번만 생성해 캐시합니다.
    google-auth 의 Service Account Credentials 를 사용합니다.
    (구형 oauth2client.ServiceAccountCredentials 와 동일한 역할)
    """
    import gspread
    from google.oauth2.service_account import Credentials

    info = _load_service_account_info()
    if info is None:
        return None

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]

    try:
        credentials = Credentials.from_service_account_info(info, scopes=scopes)
        return gspread.authorize(credentials)
    except Exception as exc:
        # 캐시되지 않도록 예외를 올려 호출측에서 처리
        raise RuntimeError(f"Google 인증 실패: {exc}") from exc


def ensure_header_row(worksheet) -> None:
    """워크시트 첫 행이 비어 있으면 헤더를 기록합니다."""
    try:
        existing = worksheet.row_values(1)
    except Exception:
        existing = []

    if not existing:
        worksheet.append_row(SHEET_HEADERS, value_input_option="USER_ENTERED")


def append_record_to_sheet(row: list[Any]) -> tuple[bool, str]:
    """
    Google Sheets 에 관찰 기록 1행을 추가합니다.
    성공 시 (True, 메시지), 실패 시 (False, 오류메시지) 반환.
    """
    sheet_id, worksheet_name = _get_spreadsheet_config()

    if not sheet_id:
        return (
            False,
            "Google Sheet ID 가 설정되지 않았습니다. "
            ".streamlit/secrets.toml 에 google_sheet_id 를 넣어 주세요.",
        )

    try:
        client = get_gspread_client()
    except RuntimeError as exc:
        return False, str(exc)

    if client is None:
        return (
            False,
            "서비스 계정 인증 정보가 없습니다. "
            "credentials.json 또는 secrets.toml 의 [gcp_service_account] 를 확인하세요.",
        )

    try:
        spreadsheet = client.open_by_key(sheet_id)
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except Exception:
            # 지정 워크시트가 없으면 생성
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name, rows=1000, cols=len(SHEET_HEADERS)
            )

        ensure_header_row(worksheet)
        worksheet.append_row(row, value_input_option="USER_ENTERED")
        return True, f"'{worksheet_name}' 시트에 기록이 저장되었습니다."
    except Exception as exc:
        # 네트워크 오류, 권한 부족, 잘못된 시트 ID 등
        return False, f"시트 저장 중 오류: {exc}"


# ---------------------------------------------------------------------------
# UI 헬퍼
# ---------------------------------------------------------------------------
def student_label(s: dict[str, Any]) -> str:
    """선택 박스에 표시할 학생 라벨."""
    return f"{s['grade']}학년 {s['class']}반 {s['num']:02d}번 {s['name']}"


def apply_custom_css() -> None:
    """현장 입력에 맞춘 간단·가독성 CSS."""
    st.markdown(
        """
        <style>
        .main-title {
            font-size: 1.6rem;
            font-weight: 700;
            color: #0F766E;
            margin-bottom: 0.25rem;
        }
        .sub-caption {
            color: #64748B;
            font-size: 0.95rem;
            margin-bottom: 1.2rem;
        }
        .guide-box {
            background: linear-gradient(135deg, #F0FDFA 0%, #F8FAFC 100%);
            border-left: 4px solid #0F766E;
            padding: 0.85rem 1rem;
            border-radius: 0.5rem;
            font-size: 0.88rem;
            color: #334155;
            margin-bottom: 0.75rem;
        }
        div[data-testid="stForm"] {
            background: #FDFCF9;
            border: 1px solid #E2E8F0;
            border-radius: 1rem;
            padding: 1rem 1.25rem 0.5rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_observation_form() -> None:
    """관찰 기록 입력 폼 (Google Sheets 저장)."""
    st.markdown(
        '<div class="main-title">진로 세특 관찰 기록 입력</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="sub-caption">'
        "제6회 창의융합 AI·SW 캠프 · 로그인 없이 바로 입력 · 저장 시 Google Sheets에 실시간 취합"
        "</p>",
        unsafe_allow_html=True,
    )

    # 반 필터로 선택 속도 향상
    classes = sorted({s["class"] for s in STUDENTS})
    filter_col, _ = st.columns([1, 2])
    with filter_col:
        selected_class = st.selectbox(
            "반 필터",
            options=["전체"] + [f"{c}반" for c in classes],
            index=0,
        )

    if selected_class == "전체":
        filtered = STUDENTS
    else:
        class_num = int(selected_class.replace("반", ""))
        filtered = [s for s in STUDENTS if s["class"] == class_num]

    with st.form("observation_form", clear_on_submit=True):
        st.subheader("1. 입력 교강사 정보")
        instructor = st.text_input(
            "이름 또는 소속 *",
            placeholder="예: 김멘토 / OO대학교 / 외부강사 이OO",
            help="기록을 남기는 강사·멘토의 이름 또는 소속을 적어 주세요.",
        )

        st.subheader("2. 대상 학생")
        student_labels = [student_label(s) for s in filtered]
        student_choice = st.selectbox(
            "학년 / 반 / 번호 / 이름 *",
            options=student_labels,
            help="관찰 대상 학생을 선택하세요.",
        )

        st.subheader("3. 주요 활동 내용 및 주제")
        activity = st.text_input(
            "활동·과제·프로젝트 *",
            placeholder="예: AI 이미지 분류 프로젝트, 팀별 챗봇 프로토타입 제작",
        )

        st.subheader("4. 핵심 역량 평가")
        competencies = st.multiselect(
            "두드러진 역량 (복수 선택)",
            options=COMPETENCY_OPTIONS,
            default=[],
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            understanding = st.selectbox(
                "주제 이해도",
                options=[0, 5, 4, 3, 2, 1],
                format_func=lambda v: {
                    0: "평가 전",
                    5: "5점 (매우 높음)",
                    4: "4점 (높음)",
                    3: "3점 (보통)",
                    2: "2점 (부족)",
                    1: "1점 (매우 부족)",
                }[v],
            )
        with c2:
            problem_solving = st.selectbox(
                "문제 해결 역량",
                options=["-", "상", "중", "하"],
            )
        with c3:
            attitude = st.selectbox(
                "협업 및 태도",
                options=["-", "상", "중", "하"],
            )

        st.subheader("5. 구체적 관찰 사실 및 우수 행동 특성")
        st.markdown(
            """
            <div class="guide-box">
            <strong>세특 작성 가이드:</strong>
            주관적 평가(“잘함”, “우수함”)보다 <em>객관적 사실</em>을 적어 주세요.<br>
            예) “데이터 전처리 오류를 스스로 찾아 팀원에게 설명한 뒤 수정안을 제안함”,
            “프롬프트 설계를 3회 반복하며 분류 정확도를 개선함”.<br>
            <strong>누가 · 무엇을 · 어떻게 · 어떤 결과</strong>로 이어졌는지 한두 문장으로
            기록하면 세특 문구로 바로 변환하기 좋습니다.
            </div>
            """,
            unsafe_allow_html=True,
        )
        observation = st.text_area(
            "관찰 사실 *",
            height=120,
            placeholder="학생이 실제로 보인 행동·발언·결과물을 구체적으로 기록해 주세요.",
        )
        career = st.text_area(
            "진로 관련성 및 특이사항",
            height=80,
            placeholder="진로와 캠프 내용을 어떻게 연결했는지, 어떤 성취를 보였는지",
        )
        etc = st.text_area("기타 의견", height=60, placeholder="기타 특이 관찰 사항")

        submitted = st.form_submit_button(
            "저장 (Google Sheets)",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    # ---- 유효성 검사 ----
    if not instructor.strip():
        st.error("교강사 정보(이름 또는 소속)를 입력해 주세요.")
        return
    if not activity.strip():
        st.error("주요 활동 내용 및 주제를 입력해 주세요.")
        return
    if len(observation.strip()) < 5:
        st.error("관찰 사실은 5자 이상 구체적으로 작성해 주세요.")
        return

    # 선택 학생 찾기
    selected = next(
        (s for s in filtered if student_label(s) == student_choice),
        None,
    )
    if selected is None:
        st.error("선택한 학생 정보를 찾을 수 없습니다. 다시 선택해 주세요.")
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = [
        now,
        instructor.strip(),
        selected["grade"],
        selected["class"],
        selected["num"],
        selected["name"],
        activity.strip(),
        " | ".join(competencies) if competencies else "",
        understanding if understanding else "",
        problem_solving,
        attitude,
        observation.strip(),
        career.strip(),
        etc.strip(),
    ]

    with st.spinner("Google Sheets에 저장하는 중..."):
        ok, message = append_record_to_sheet(row)

    if ok:
        st.success(f"저장 완료! {selected['name']} 학생 기록이 취합되었습니다. ({message})")
        st.balloons()
        # 화면에서도 방금 저장한 내용 확인
        with st.expander("저장된 내용 미리보기", expanded=False):
            preview = dict(zip(SHEET_HEADERS, row))
            st.json(preview)
    else:
        st.error(message)
        st.info(
            "네트워크·인증 문제로 시트에 저장되지 않았습니다. "
            "입력 내용을 복사해 두시거나, 아래 HTML 화면에서 CSV로 백업해 주세요."
        )
        with st.expander("입력 내용 백업 (복사)", expanded=True):
            st.json(dict(zip(SHEET_HEADERS, row)))


def render_html_viewer() -> None:
    """htmls/index.html 을 Streamlit 안에서 엽니다."""
    st.markdown(
        '<div class="main-title">HTML 관찰 기록 화면</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="sub-caption">'
        "기존 <code>htmls/index.html</code> UI입니다. "
        "브라우저 로컬에 임시 저장되며 CSV로 내보낼 수 있습니다. "
        "Google Sheets 실시간 취합은 왼쪽/위 탭의 「관찰 기록 입력」을 사용해 주세요."
        "</p>",
        unsafe_allow_html=True,
    )

    if not HTML_PATH.exists():
        st.error(f"HTML 파일을 찾을 수 없습니다: {HTML_PATH}")
        return

    try:
        html_content = HTML_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        st.error(f"HTML 파일을 읽는 중 오류: {exc}")
        return

    # iframe 높이: 모바일에서도 스크롤 가능하도록 충분히 확보
    components.html(html_content, height=900, scrolling=True)

    st.download_button(
        label="index.html 다운로드",
        data=html_content,
        file_name="index.html",
        mime="text/html",
    )


def render_setup_help() -> None:
    """구글 시트 연동 사전 설정 안내."""
    st.markdown("### Google Sheets 연동 사전 설정 (요약)")
    st.markdown(
        """
1. **Google Cloud Console** ([console.cloud.google.com](https://console.cloud.google.com/)) 에서 프로젝트 생성  
2. **API 및 서비스 → 라이브러리** 에서 **Google Sheets API**, **Google Drive API** 사용 설정  
3. **사용자 인증 정보 → 서비스 계정** 생성 후 JSON 키 다운로드  
4. 취합용 **Google 스프레드시트**를 만들고, 서비스 계정 이메일(`...@....iam.gserviceaccount.com`)에 **편집자** 권한으로 공유  
5. 스프레드시트 URL의 `/d/` 와 `/edit` 사이 문자열이 **Sheet ID** 입니다.  
6. 프로젝트 루트에 `credentials.json` 으로 JSON 키를 두거나, `.streamlit/secrets.toml` 에 아래처럼 설정:

```toml
google_sheet_id = "여기에_시트_ID"
worksheet_name = "관찰기록"

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n"
client_email = "...@....iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
```

7. `streamlit run app.py` 실행 후 「관찰 기록 입력」에서 저장하면 시트에 행이 추가됩니다.
        """
    )

    sheet_id, ws_name = _get_spreadsheet_config()
    creds = _load_service_account_info()
    st.write("**현재 환경 점검**")
    st.write(
        {
            "서비스 계정 JSON": "감지됨" if creds else "없음",
            "google_sheet_id": sheet_id or "미설정",
            "worksheet_name": ws_name,
            "htmls/index.html": "있음" if HTML_PATH.exists() else "없음",
        }
    )


# ---------------------------------------------------------------------------
# 메인
# ---------------------------------------------------------------------------
def main() -> None:
    apply_custom_css()

    with st.sidebar:
        st.markdown("### 캠프 관찰 기록")
        st.caption("제6회 창의융합 AI·SW 캠프")
        page = st.radio(
            "메뉴",
            options=["관찰 기록 입력", "HTML 기록 화면", "연동 설정 안내"],
            index=0,
        )
        st.divider()
        st.caption("로그인 없이 링크로 접속 · 모바일/PC 지원")

    if page == "관찰 기록 입력":
        render_observation_form()
    elif page == "HTML 기록 화면":
        render_html_viewer()
    else:
        render_setup_help()


if __name__ == "__main__":
    main()
