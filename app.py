"""
제6회 창의융합 AI·SW 캠프 — 진로 세특 관찰 기록 (선생님용)

기능 요약
---------
1. 로그인 없이 링크로 접속해 관찰 기록만 입력 (다른 관리 탭 없음)
2. 캠프 활동일(날짜) 선택 후 기록
3. 지정된 선생님 명단에서 본인 선택
4. 개별 학생 또는 팀 전체로 기록 가능
   - 팀 기록 시: 팀원별 맡은 역할 / 기여한 점 / 활동 내용 입력
5. '저장' 시 Google Sheets에 행 단위로 실시간 누적 저장
   - 초간단: Apps Script 웹훅 URL 한 줄 (권장)
   - 고급: GCP 서비스 계정 + gspread

실행 방법
---------
    pip install -r requirements.txt
    streamlit run app.py

연동은 README.md / google_apps_script/Code.gs 를 참고하세요.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import streamlit as st

# ---------------------------------------------------------------------------
# 페이지 기본 설정 (선생님 공유용 · 입력 화면만)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="캠프 세특 관찰 기록",
    page_icon="☁️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# 상수
# ---------------------------------------------------------------------------
# 캠프 활동일 (5일 일정 → 4개 날짜 탭)
CAMP_DATES = [
    "7/22-23(수-목)",
    "7/24(금)",
    "7/27(월)",
    "7/28(화)",
]

# Google Apps Script 웹 앱 URL (본인 시트 연동)
# secrets.toml 에 google_sheets_webhook_url 이 있으면 그쪽이 우선합니다.
DEFAULT_SHEETS_WEBHOOK_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbw9RL2nIXc3JmAqeLGvb8Ta9-lEzwRqxPc8-pQTSep0KlI_Z1i7WaT1WhUY9-UOz2s/exec"
)

# Google Sheets 헤더 (첫 행). 시트에 없으면 자동 추가 + 서식 적용
SHEET_HEADERS = [
    "기록시각",
    "활동일",
    "기록유형",
    "교강사",
    "팀명",
    "학년",
    "반",
    "번호",
    "이름",
    "맡은역할",
    "기여한점",
    "활동내용",
    "활동주제",
    "핵심역량",
    "주제이해도",
    "문제해결",
    "협업태도",
    "관찰사실",
    "진로관련성",
    "기타의견",
]

COMPETENCY_OPTIONS = [
    "창의성",
    "협업 능력",
    "문제해결력",
    "주도성",
    "의사소통",
    "기술 이해",
]

# 입력 가능한 선생님 명단 (공유 링크용)
TEACHERS = [
    "주지석",
    "구정화",
    "김용득",
    "강효주",
    "이가현",
    "장재원",
    "재갈은지",
    "정시우",
    "서예준",
    "채영우",
]

# 캠프 참여 학생 명단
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
# Google Sheets 연동
# ---------------------------------------------------------------------------
def _get_webhook_url() -> str | None:
    """Apps Script 웹 앱 URL. secrets → 기본값 순으로 사용합니다."""
    try:
        url = st.secrets.get("google_sheets_webhook_url") or st.secrets.get(
            "GOOGLE_SHEETS_WEBHOOK_URL"
        )
        if url and str(url).strip():
            return str(url).strip()
    except Exception:
        pass

    if DEFAULT_SHEETS_WEBHOOK_URL.strip():
        return DEFAULT_SHEETS_WEBHOOK_URL.strip()
    return None


def _load_service_account_info() -> dict[str, Any] | None:
    """(고급) 서비스 계정 JSON을 secrets 또는 로컬 파일에서 불러옵니다."""
    try:
        if "gcp_service_account" in st.secrets:
            return dict(st.secrets["gcp_service_account"])
    except Exception:
        pass

    from pathlib import Path

    base = Path(__file__).resolve().parent
    for candidate in (base / "credentials.json", base / "service_account.json"):
        if candidate.exists():
            try:
                with candidate.open("r", encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, json.JSONDecodeError) as exc:
                st.warning(f"인증 파일 읽기 실패 ({candidate.name}): {exc}")
    return None


def _get_spreadsheet_config() -> tuple[str | None, str]:
    """(고급) 시트 ID와 워크시트 이름."""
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
    """(고급) gspread 클라이언트를 캐시해 재사용합니다."""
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
        raise RuntimeError(f"Google 인증 실패: {exc}") from exc


def _beautify_header(worksheet) -> None:
    """헤더 행을 보기 좋게 서식 지정 (고정·굵게·배경색)."""
    try:
        spreadsheet = worksheet.spreadsheet
        sheet_id = worksheet.id

        requests = [
            {
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": sheet_id,
                        "gridProperties": {"frozenRowCount": 1},
                    },
                    "fields": "gridProperties.frozenRowCount",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 0,
                        "endRowIndex": 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": len(SHEET_HEADERS),
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.06, "green": 0.46, "blue": 0.43},
                            "horizontalAlignment": "CENTER",
                            "textFormat": {
                                "foregroundColor": {"red": 1, "green": 1, "blue": 1},
                                "bold": True,
                                "fontSize": 10,
                            },
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment)",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 17,
                        "endIndex": 18,
                    },
                    "properties": {"pixelSize": 280},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 10,
                        "endIndex": 12,
                    },
                    "properties": {"pixelSize": 200},
                    "fields": "pixelSize",
                }
            },
        ]
        spreadsheet.batch_update({"requests": requests})
    except Exception:
        pass


def ensure_header_row(worksheet) -> None:
    """첫 행이 비어 있거나 헤더가 다르면 헤더를 맞춥니다."""
    try:
        existing = worksheet.row_values(1)
    except Exception:
        existing = []

    if not existing:
        worksheet.append_row(SHEET_HEADERS, value_input_option="USER_ENTERED")
        _beautify_header(worksheet)
    elif existing[: len(SHEET_HEADERS)] != SHEET_HEADERS:
        worksheet.update("A1", [SHEET_HEADERS], value_input_option="USER_ENTERED")
        _beautify_header(worksheet)


def _post_apps_script(url: str, payload: dict[str, Any]) -> Any:
    """
    Google Apps Script 웹 앱 호출.

    주의: /exec 에 POST 하면 doPost가 실행된 뒤 302로 결과 URL을 안내합니다.
    그 Location에 다시 POST 하면 405가 나므로, 결과는 GET으로 받아야 합니다.
    """
    import requests

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "text/plain;charset=utf-8"}

    session = requests.Session()
    # 1) 데이터 전송 (리다이렉트 자동 추적 끄기)
    resp = session.post(url, data=body, headers=headers, timeout=45, allow_redirects=False)

    # 2) 302/303 등 → 결과 본문은 GET으로 수신
    for _ in range(8):
        if resp.status_code not in (301, 302, 303, 307, 308):
            break
        next_url = resp.headers.get("Location")
        if not next_url:
            break
        resp = session.get(next_url, timeout=45, allow_redirects=False)

    # 남아 있는 리다이렉트가 있으면 마지막으로 한 번 따라감
    if resp.status_code in (301, 302, 303, 307, 308):
        next_url = resp.headers.get("Location")
        if next_url:
            resp = session.get(next_url, timeout=45, allow_redirects=True)

    return resp


def append_via_webhook(rows: list[list[Any]]) -> tuple[bool, str, str | None]:
    """Apps Script 웹 앱 URL로 행을 전송합니다. (초간단 방식)

    Returns:
        (성공여부, 메시지, 시트URL 또는 None)
    """
    url = _get_webhook_url()
    if not url:
        return False, "웹훅 URL이 없습니다.", None

    payload = {"headers": SHEET_HEADERS, "rows": rows}
    try:
        resp = _post_apps_script(url, payload)
        text = (resp.text or "").strip()

        # HTML이 오면 배포/권한 문제일 가능성이 큼
        if text.lstrip().lower().startswith("<!doctype") or text.lstrip().lower().startswith(
            "<html"
        ):
            return (
                False,
                "Google이 HTML 오류 페이지를 반환했습니다. "
                "Apps Script에서 '배포 → 새 배포 → 웹 앱'으로 다시 배포하고, "
                "액세스 권한을 '모든 사용자'로 설정한 뒤 URL이 /exec 로 끝나는지 확인해 주세요. "
                f"(HTTP {resp.status_code})",
                None,
            )

        if resp.status_code >= 400:
            return False, f"웹훅 응답 오류 ({resp.status_code}): {text[:200]}", None

        try:
            data = resp.json()
            if data.get("ok") is False:
                return False, f"시트 저장 실패: {data.get('error', data)}", None
            count = data.get("count", len(rows))
            sheet_url = data.get("sheetUrl") or data.get("spreadsheetUrl")
            sheet_name = data.get("spreadsheetName") or ""
            tab = data.get("sheetName") or "관찰기록"
            if sheet_url:
                msg = (
                    f"Google Sheets에 {count}건 저장·학생별 정렬됨 "
                    f"({sheet_name} / {tab} 탭)"
                )
            else:
                msg = (
                    f"Google Sheets에 {count}건이 저장되었습니다. "
                    f"(시트 하단의 '{tab}' 탭 · 학생별 정렬)"
                )
            return True, msg, sheet_url
        except Exception:
            if '"ok"' in text or "ok" in text.lower() or resp.status_code in (200, 201):
                return (
                    True,
                    f"Google Sheets에 {len(rows)}건이 저장되었습니다. "
                    "(시트 하단 '관찰기록' 탭을 확인해 주세요)",
                    None,
                )
            return (
                False,
                "웹훅 응답을 해석하지 못했습니다. Apps Script 배포 권한"
                "(모든 사용자)과 URL을 다시 확인해 주세요. "
                f"응답 일부: {text[:120]}",
                None,
            )
    except Exception as exc:
        return False, f"웹훅 전송 오류: {exc}", None


def append_via_service_account(rows: list[list[Any]]) -> tuple[bool, str, str | None]:
    """서비스 계정(gspread)으로 행을 추가합니다. (고급 방식)"""
    sheet_id, worksheet_name = _get_spreadsheet_config()

    if not sheet_id:
        return False, "google_sheet_id 가 없습니다.", None

    try:
        client = get_gspread_client()
    except RuntimeError as exc:
        return False, str(exc), None

    if client is None:
        return False, "서비스 계정 인증 정보가 없습니다.", None

    try:
        spreadsheet = client.open_by_key(sheet_id)
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except Exception:
            worksheet = spreadsheet.add_worksheet(
                title=worksheet_name,
                rows=2000,
                cols=len(SHEET_HEADERS),
            )

        ensure_header_row(worksheet)
        worksheet.append_rows(rows, value_input_option="USER_ENTERED")
        sheet_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit#gid={worksheet.id}"
        return (
            True,
            f"'{worksheet_name}' 시트에 {len(rows)}건이 저장되었습니다.",
            sheet_url,
        )
    except Exception as exc:
        return False, f"시트 저장 중 오류: {exc}", None


def append_records_to_sheet(rows: list[list[Any]]) -> tuple[bool, str, str | None]:
    """
    Google Sheets에 행을 추가합니다.
    우선순위: ① Apps Script 웹훅(초간단) → ② 서비스 계정(고급)
    """
    if _get_webhook_url():
        return append_via_webhook(rows)

    sheet_id, _ = _get_spreadsheet_config()
    if sheet_id and _load_service_account_info():
        return append_via_service_account(rows)

    return (
        False,
        "Google Sheets 연동이 아직 없습니다. "
        "가장 쉬운 방법: 본인 시트에 Apps Script(google_apps_script/Code.gs)를 "
        "붙여 배포한 뒤, .streamlit/secrets.toml 에 "
        'google_sheets_webhook_url = "웹앱URL" 한 줄만 넣으세요.',
        None,
    )

# ---------------------------------------------------------------------------
# UI 헬퍼
# ---------------------------------------------------------------------------
def student_label(s: dict[str, Any]) -> str:
    return f"{s['grade']}학년 {s['class']}반 {s['num']:02d}번 {s['name']}"


def student_key(s: dict[str, Any]) -> str:
    """위젯 key용 고유 문자열."""
    return f"{s['grade']}_{s['class']}_{s['num']}_{s['name']}"


def apply_custom_css() -> None:
    """여름 하늘색·흰색 톤의 가독성 중심 UI."""
    st.markdown(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700&display=swap" rel="stylesheet">
        <link href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css" rel="stylesheet">
        <style>
        :root {
            --sky-50: #F5FBFF;
            --sky-100: #E7F4FC;
            --sky-200: #CDE7F8;
            --sky-300: #9FCFEF;
            --sky-500: #3B9DD9;
            --sky-600: #2B86C0;
            --sky-800: #1A4F73;
            --ink: #1A3A52;
            --muted: #5B7388;
            --white: #FFFFFF;
            --line: rgba(59, 157, 217, 0.22);
            --shadow: 0 10px 30px rgba(59, 157, 217, 0.10);
            --radius: 18px;
            --font-ui: "Pretendard", "Noto Sans KR", sans-serif;
            --font-display: "Outfit", "Pretendard", sans-serif;
        }

        /* 사이드바·메뉴 숨김 */
        [data-testid="stSidebar"],
        [data-testid="stSidebarCollapsedControl"] { display: none !important; }
        #MainMenu, footer, header { visibility: hidden; }

        html, body, [class*="css"] {
            font-family: var(--font-ui) !important;
            color: var(--ink);
        }

        .stApp {
            background:
                radial-gradient(1200px 500px at 10% -10%, #FFFFFF 0%, transparent 55%),
                radial-gradient(900px 420px at 100% 0%, #D7EEFB 0%, transparent 50%),
                linear-gradient(180deg, #F7FCFF 0%, #EAF5FC 48%, #F5FBFF 100%);
        }

        .block-container {
            max-width: 760px !important;
            padding-top: 1.6rem !important;
            padding-bottom: 3rem !important;
        }

        /* 브랜드 헤더 */
        .hero-banner {
            background: linear-gradient(135deg, rgba(255,255,255,0.92) 0%, rgba(231,244,252,0.95) 100%);
            border: 1px solid var(--line);
            border-radius: 24px;
            padding: 1.35rem 1.4rem 1.2rem;
            margin-bottom: 1.15rem;
            box-shadow: var(--shadow);
            position: relative;
            overflow: hidden;
        }
        .hero-banner::before {
            content: "";
            position: absolute;
            inset: auto -20% -60% auto;
            width: 220px;
            height: 220px;
            background: radial-gradient(circle, rgba(159,207,239,0.55) 0%, transparent 70%);
            pointer-events: none;
        }
        .brand-kicker {
            font-family: var(--font-display);
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            color: var(--sky-600);
            margin: 0 0 0.35rem;
        }
        .main-title {
            font-family: var(--font-display);
            font-size: clamp(1.55rem, 3vw, 1.9rem);
            font-weight: 700;
            color: var(--sky-800);
            margin: 0 0 0.35rem;
            letter-spacing: -0.02em;
            line-height: 1.25;
        }
        .sub-caption {
            color: var(--muted);
            font-size: 0.92rem;
            margin: 0;
            line-height: 1.55;
        }

        .section-label {
            display: inline-block;
            margin: 0.85rem 0 0.45rem;
            padding: 0.28rem 0.75rem;
            border-radius: 10px;
            background: var(--white);
            border: 1px solid var(--line);
            color: var(--sky-800);
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        .hint-text {
            color: var(--muted);
            font-size: 0.84rem;
            margin: 0.35rem 0 0.7rem;
        }

        .guide-box {
            background: linear-gradient(135deg, #F5FBFF 0%, #FFFFFF 100%);
            border: 1px solid var(--line);
            border-left: 4px solid var(--sky-500);
            padding: 0.9rem 1rem;
            border-radius: 12px;
            font-size: 0.86rem;
            color: var(--ink);
            margin-bottom: 0.85rem;
            line-height: 1.55;
        }

        .member-name {
            margin: 0.35rem 0 0.45rem;
            color: var(--sky-800);
            font-weight: 700;
            font-size: 0.95rem;
        }

        .sheet-link a {
            color: var(--sky-600) !important;
            font-weight: 600;
            text-decoration: none;
        }
        .sheet-link a:hover { color: var(--sky-800) !important; text-decoration: underline; }

        /* 폼 카드 */
        div[data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid var(--line);
            border-radius: var(--radius);
            padding: 1.15rem 1.2rem 0.55rem;
            box-shadow: var(--shadow);
            backdrop-filter: blur(8px);
        }

        div[data-testid="stForm"] h3 {
            color: var(--sky-800) !important;
            font-family: var(--font-display) !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            margin-top: 0.35rem !important;
        }

        /* 입력 위젯 */
        .stTextInput input, .stTextArea textarea, .stSelectbox [data-baseweb="select"] > div {
            border-radius: 12px !important;
            border-color: var(--sky-200) !important;
            background: var(--white) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--sky-500) !important;
            box-shadow: 0 0 0 3px rgba(59, 157, 217, 0.18) !important;
        }

        label, .stSelectbox label, .stTextInput label, .stTextArea label,
        .stMultiSelect label, .stRadio label {
            color: var(--ink) !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
        }

        /* 라디오(활동일/기록유형) */
        div[role="radiogroup"] {
            gap: 0.45rem !important;
            flex-wrap: wrap !important;
        }
        div[role="radiogroup"] label {
            background: var(--white) !important;
            border: 1px solid var(--line) !important;
            border-radius: 12px !important;
            padding: 0.45rem 0.8rem !important;
            transition: background 0.15s ease, border-color 0.15s ease;
        }
        div[role="radiogroup"] label:hover {
            border-color: var(--sky-300) !important;
            background: var(--sky-50) !important;
        }

        /* 버튼 */
        .stFormSubmitButton button,
        button[kind="primary"] {
            background: linear-gradient(135deg, #4AADE0 0%, #2B86C0 100%) !important;
            color: white !important;
            border: none !important;
            border-radius: 14px !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
            box-shadow: 0 8px 18px rgba(43, 134, 192, 0.28) !important;
            min-height: 2.85rem;
        }
        .stFormSubmitButton button:hover,
        button[kind="primary"]:hover {
            filter: brightness(1.04);
            box-shadow: 0 10px 22px rgba(43, 134, 192, 0.34) !important;
        }

        /* 알림 */
        div[data-testid="stAlert"] {
            border-radius: 14px !important;
            border: 1px solid var(--line) !important;
        }

        hr {
            border: none !important;
            border-top: 1px dashed var(--sky-200) !important;
            margin: 0.7rem 0 1rem !important;
        }

        /* 모바일 */
        @media (max-width: 640px) {
            .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
            .hero-banner { padding: 1.1rem 1rem; border-radius: 18px; }
            .main-title { font-size: 1.45rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def build_row(
    *,
    now: str,
    activity_date: str,
    record_type: str,
    teacher: str,
    team_name: str,
    student: dict[str, Any] | None,
    role: str = "",
    contribution: str = "",
    member_activity: str = "",
    activity_topic: str = "",
    competencies: list[str] | None = None,
    understanding: Any = "",
    problem_solving: str = "",
    attitude: str = "",
    observation: str = "",
    career: str = "",
    etc: str = "",
) -> list[Any]:
    """시트에 넣을 1행을 만듭니다."""
    if student:
        grade, klass, num, name = (
            student["grade"],
            student["class"],
            student["num"],
            student["name"],
        )
    else:
        grade = klass = num = ""
        name = "(팀 공통)"

    return [
        now,
        activity_date,
        record_type,
        teacher,
        team_name,
        grade,
        klass,
        num,
        name,
        role,
        contribution,
        member_activity,
        activity_topic,
        " | ".join(competencies or []),
        understanding if understanding else "",
        problem_solving,
        attitude,
        observation,
        career,
        etc,
    ]


def _clear_member_widget_keys(students: list[dict[str, Any]]) -> None:
    """팀원별 역할/기여 입력(key 있는 위젯)을 session_state에서 지웁니다."""
    for s in students:
        base = student_key(s)
        for prefix in ("role_", "contrib_", "act_"):
            key = f"{prefix}{base}"
            if key in st.session_state:
                del st.session_state[key]


def _show_last_save_banner() -> None:
    """저장 성공 후 rerun 했을 때, 성공 메시지를 한 번 보여 줍니다."""
    banner = st.session_state.pop("last_save_banner", None)
    if not banner:
        return
    st.success(banner.get("success", "저장 완료!"))
    if banner.get("caption"):
        st.caption(banner["caption"])
    sheet_url = banner.get("sheet_url")
    if sheet_url:
        st.markdown(
            f'<p class="sheet-link"><strong>저장된 시트 열기</strong> · '
            f'<a href="{sheet_url}" target="_blank" rel="noopener">{sheet_url}</a></p>',
            unsafe_allow_html=True,
        )
    preview_rows = banner.get("preview_rows") or []
    if preview_rows:
        with st.expander("저장된 내용 미리보기", expanded=False):
            for row in preview_rows:
                st.json(dict(zip(SHEET_HEADERS, row)))
    st.balloons()


def render_observation_form() -> None:
    """선생님용 관찰 기록 입력 (유일한 화면)."""
    st.markdown(
        """
        <div class="hero-banner">
            <p class="brand-kicker">제6회 창의융합 AI·SW 캠프</p>
            <h1 class="main-title">진로 세특 관찰 기록</h1>
            <p class="sub-caption">날짜별 활동 기록 · 저장 시 Google Sheets에 자동 취합됩니다</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 직전 저장 성공 안내 (폼 초기화 후에도 메시지 유지)
    _show_last_save_banner()

    # ---- 활동일 (날짜 탭) ----
    st.markdown('<div class="section-label">활동일</div>', unsafe_allow_html=True)
    activity_date = st.radio(
        "활동일",
        options=CAMP_DATES,
        horizontal=True,
        label_visibility="collapsed",
        help="해당 날짜에 관찰한 활동을 기록해 주세요.",
    )

    # ---- 기록 유형 / 대상 선택 (폼 밖: 선택에 따라 입력칸이 바뀜) ----
    st.markdown('<div class="section-label">기록 유형</div>', unsafe_allow_html=True)
    record_mode = st.radio(
        "기록 유형",
        options=["개별 학생", "팀 전체"],
        horizontal=True,
        label_visibility="collapsed",
        help="학생을 잘 모를 때는 '팀 전체'로 남기고, 팀원별 역할·기여를 적어 주세요.",
    )

    selected_students: list[dict[str, Any]] = []
    single_student: dict[str, Any] | None = None
    labels = [student_label(s) for s in STUDENTS]

    st.markdown('<div class="section-label">대상</div>', unsafe_allow_html=True)
    if record_mode == "개별 학생":
        choice = st.selectbox("대상 학생 *", options=labels)
        single_student = next(s for s in STUDENTS if student_label(s) == choice)
    else:
        chosen = st.multiselect(
            "팀원 선택 * (여러 명)",
            options=labels,
            help="함께 활동한 학생을 모두 선택하세요.",
        )
        selected_students = [s for s in STUDENTS if student_label(s) in chosen]
        if not selected_students:
            st.info("팀원을 한 명 이상 선택하면, 아래에서 역할·기여를 작성할 수 있습니다.")

    st.markdown(
        '<p class="hint-text">필수 항목(*)이 비어 있어도 작성 중인 내용은 지워지지 않습니다.</p>',
        unsafe_allow_html=True,
    )

    # clear_on_submit=False: 유효성 검사 실패 시 입력 유지
    # 저장 성공 시에만 form nonce를 올려 폼을 비웁니다.
    form_nonce = st.session_state.get("obs_form_nonce", 0)
    with st.form(f"observation_form_{form_nonce}", clear_on_submit=False):
        st.subheader("1. 선생님")
        teacher = st.selectbox(
            "성함 *",
            options=["(선택)"] + TEACHERS,
            index=0,
            help="본인 성함을 선택해 주세요.",
        )

        st.subheader("2. 활동 주제")
        activity_topic = st.text_input(
            "주요 활동 내용 및 주제 *",
            placeholder="예: AI 이미지 분류 프로젝트, 팀별 챗봇 프로토타입 제작",
        )

        st.subheader("3. 핵심 역량")
        competencies = st.multiselect(
            "두드러진 역량 (복수 선택)",
            options=COMPETENCY_OPTIONS,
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
            problem_solving = st.selectbox("문제 해결 역량", ["-", "상", "중", "하"])
        with c3:
            attitude = st.selectbox("협업 및 태도", ["-", "상", "중", "하"])

        team_name = ""
        team_overview = ""
        member_inputs: dict[str, dict[str, str]] = {}

        if record_mode == "팀 전체":
            st.subheader("4. 팀 정보")
            team_name = st.text_input(
                "팀명 (또는 조 번호)",
                placeholder="예: 1조 / 알파팀",
            )
            team_overview = st.text_area(
                "팀 전체 관찰·활동 요약 *",
                height=100,
                placeholder="팀 전체가 무엇을 했고, 어떤 분위기·성과였는지 적어 주세요.",
            )

            st.subheader("5. 팀원별 역할 · 기여 · 활동")
            st.markdown(
                """
                <div class="guide-box">
                학생을 자세히 몰라도 괜찮습니다.
                <strong>맡은 역할 / 기여한 점 / 활동 내용</strong>만 기억나는 대로 적어 주세요.
                (비워 둔 학생은 팀 공통 요약만 시트에 남깁니다.)
                </div>
                """,
                unsafe_allow_html=True,
            )

            if not selected_students:
                st.caption("↑ 위에서 팀원을 먼저 선택해 주세요.")
            else:
                for s in selected_students:
                    key = student_key(s)
                    st.markdown(
                        f'<p class="member-name">{student_label(s)}</p>',
                        unsafe_allow_html=True,
                    )
                    r1, r2 = st.columns(2)
                    with r1:
                        role = st.text_input(
                            "맡은 역할",
                            key=f"role_{key}",
                            placeholder="예: 발표, 코딩, 자료조사",
                        )
                    with r2:
                        contribution = st.text_input(
                            "기여한 점",
                            key=f"contrib_{key}",
                            placeholder="예: UI 설계 주도, 오류 수정",
                        )
                    member_activity = st.text_area(
                        "활동 내용",
                        key=f"act_{key}",
                        height=70,
                        placeholder="이 학생이 팀에서 실제로 한 일",
                    )
                    member_inputs[key] = {
                        "role": role,
                        "contribution": contribution,
                        "member_activity": member_activity,
                        "label": student_label(s),
                    }
                    st.divider()

            career = st.text_area(
                "진로 관련성 및 특이사항 (팀/공통)",
                height=70,
                placeholder="진로 연결·특이 사항이 있으면 적어 주세요.",
            )
            etc = st.text_area("기타 의견", height=60)
            observation = team_overview  # 팀 공통 관찰로 사용
        else:
            st.subheader("4. 구체적 관찰 사실")
            st.markdown(
                """
                <div class="guide-box">
                <strong>세특 작성 가이드:</strong>
                주관적 평가(“잘함”)보다 <em>객관적 사실</em>을 적어 주세요.<br>
                예) “데이터 전처리 오류를 스스로 찾아 팀원에게 설명한 뒤 수정안을 제안함”.
                </div>
                """,
                unsafe_allow_html=True,
            )
            observation = st.text_area(
                "관찰 사실 *",
                height=120,
                placeholder="학생이 보인 행동·발언·결과물을 구체적으로 기록해 주세요.",
            )
            # 개별 모드에서도 역할·기여를 선택적으로 적을 수 있음
            st.subheader("5. 역할 · 기여 (선택)")
            role = st.text_input("맡은 역할", placeholder="예: 팀 리더, 발표")
            contribution = st.text_input("기여한 점", placeholder="예: 모델 학습 담당")
            member_activity = st.text_area(
                "활동 내용",
                height=70,
                placeholder="이 학생이 수행한 구체적 활동",
            )
            career = st.text_area("진로 관련성 및 특이사항", height=70)
            etc = st.text_area("기타 의견", height=60)

            if single_student:
                member_inputs[student_key(single_student)] = {
                    "role": role,
                    "contribution": contribution,
                    "member_activity": member_activity,
                    "label": student_label(single_student),
                }

        submitted = st.form_submit_button(
            "저장하기 (Google Sheets)",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    keep_hint = " 작성하신 내용은 그대로 유지됩니다. 필수 항목만 보완한 뒤 다시 저장해 주세요."

    # ---- 유효성 검사 (실패해도 폼 내용 유지) ----
    if not activity_date:
        st.error("활동일(날짜)을 선택해 주세요." + keep_hint)
        return
    if teacher == "(선택)":
        st.error("선생님 성함을 선택해 주세요." + keep_hint)
        return
    if not activity_topic.strip():
        st.error("주요 활동 내용 및 주제를 입력해 주세요." + keep_hint)
        return

    if record_mode == "개별 학생":
        if single_student is None:
            st.error("대상 학생을 선택해 주세요." + keep_hint)
            return
        if len(observation.strip()) < 5:
            st.error("관찰 사실은 5자 이상 작성해 주세요." + keep_hint)
            return
    else:
        if not selected_students:
            st.error("팀원을 한 명 이상 선택해 주세요." + keep_hint)
            return
        if len(observation.strip()) < 5:
            st.error("팀 전체 관찰·활동 요약을 5자 이상 작성해 주세요." + keep_hint)
            return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rows: list[list[Any]] = []

    if record_mode == "개별 학생" and single_student is not None:
        info = member_inputs.get(student_key(single_student), {})
        rows.append(
            build_row(
                now=now,
                activity_date=activity_date,
                record_type="개별",
                teacher=teacher,
                team_name="",
                student=single_student,
                role=info.get("role", "").strip(),
                contribution=info.get("contribution", "").strip(),
                member_activity=info.get("member_activity", "").strip(),
                activity_topic=activity_topic.strip(),
                competencies=competencies,
                understanding=understanding,
                problem_solving=problem_solving,
                attitude=attitude,
                observation=observation.strip(),
                career=career.strip(),
                etc=etc.strip(),
            )
        )
    else:
        # 팀: 팀원마다 1행 (공통 요약 + 개인 역할/기여)
        for s in selected_students:
            info = member_inputs.get(student_key(s), {})
            rows.append(
                build_row(
                    now=now,
                    activity_date=activity_date,
                    record_type="팀",
                    teacher=teacher,
                    team_name=team_name.strip(),
                    student=s,
                    role=info.get("role", "").strip(),
                    contribution=info.get("contribution", "").strip(),
                    member_activity=info.get("member_activity", "").strip(),
                    activity_topic=activity_topic.strip(),
                    competencies=competencies,
                    understanding=understanding,
                    problem_solving=problem_solving,
                    attitude=attitude,
                    observation=observation.strip(),
                    career=career.strip(),
                    etc=etc.strip(),
                )
            )

    with st.spinner("Google Sheets에 저장하는 중..."):
        ok, message, sheet_url = append_records_to_sheet(rows)

    if ok:
        if record_mode == "개별 학생" and single_student:
            success_msg = (
                f"저장 완료! [{activity_date}] {teacher} 선생님 · "
                f"{single_student['name']} 학생 기록이 Google Sheets에 담겼습니다."
            )
            students_to_clear = [single_student]
        else:
            names = ", ".join(s["name"] for s in selected_students)
            success_msg = (
                f"저장 완료! [{activity_date}] {teacher} 선생님 · 팀 기록 {len(rows)}건 "
                f"({names})이 Google Sheets에 담겼습니다."
            )
            students_to_clear = list(selected_students)

        # 성공 메시지는 rerun 후에도 보이도록 저장하고, 폼만 비웁니다.
        st.session_state["last_save_banner"] = {
            "success": success_msg,
            "caption": message,
            "sheet_url": sheet_url,
            "preview_rows": rows,
        }
        _clear_member_widget_keys(students_to_clear)
        st.session_state["obs_form_nonce"] = st.session_state.get("obs_form_nonce", 0) + 1
        st.rerun()

    st.error(message)
    st.info(
        "시트에 저장되지 않았습니다. 작성 내용은 화면에 그대로 남아 있습니다. "
        "아래 백업을 복사해 두셨다가 연동 복구 후 다시 저장해 주세요."
    )
    with st.expander("입력 내용 백업 (복사)", expanded=True):
        for row in rows:
            st.json(dict(zip(SHEET_HEADERS, row)))


def main() -> None:
    apply_custom_css()
    render_observation_form()


if __name__ == "__main__":
    main()
