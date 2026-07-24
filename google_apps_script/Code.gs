/**
 * 캠프 세특 관찰 기록 → Google Sheets 수신기 (초간단 연동)
 *
 * 사용 방법 (3분)
 * 1) 본인 Google 계정으로 새 스프레드시트를 만듭니다.
 * 2) 메뉴: 확장 프로그램 → Apps Script
 * 3) 기본 코드를 모두 지우고, 이 파일 내용을 붙여넣은 뒤 저장(💾)합니다.
 * 4) 배포 → 새 배포 → 유형: 웹 앱
 *    - 실행 계정: 나
 *    - 액세스 권한: 모든 사용자
 *    → 배포 후 나오는 웹 앱 URL을 복사합니다.
 * 5) 프로젝트의 .streamlit/secrets.toml 에 한 줄만 넣습니다.
 *
 *    google_sheets_webhook_url = "여기에_웹앱_URL"
 *
 * 6) streamlit run app.py 실행 후 저장하면 "관찰기록" 탭에 행이 쌓입니다.
 */

var SHEET_NAME = "관찰기록";

var HEADERS = [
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
];

function doPost(e) {
  try {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(SHEET_NAME);
    if (!sheet) {
      sheet = ss.insertSheet(SHEET_NAME);
    }

    var body = JSON.parse(e.postData.contents);
    var headers = body.headers && body.headers.length ? body.headers : HEADERS;
    var rows = body.rows || [];

    // 첫 저장이면 헤더 + 간단한 서식
    if (sheet.getLastRow() === 0) {
      sheet.appendRow(headers);
      var headerRange = sheet.getRange(1, 1, 1, headers.length);
      headerRange.setBackground("#0F766E");
      headerRange.setFontColor("#FFFFFF");
      headerRange.setFontWeight("bold");
      headerRange.setHorizontalAlignment("center");
      sheet.setFrozenRows(1);
    }

    for (var i = 0; i < rows.length; i++) {
      sheet.appendRow(rows[i]);
    }

    return ContentService.createTextOutput(
      JSON.stringify({ ok: true, count: rows.length })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: String(err) })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

/** 브라우저에서 URL을 열었을 때 동작 확인용 */
function doGet() {
  return ContentService.createTextOutput(
    "캠프 관찰기록 수신 준비됨 ✅ 이 URL을 secrets.toml 의 google_sheets_webhook_url 에 넣어 주세요."
  );
}
