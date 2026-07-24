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
 * 5) 앱에 웹훅 URL이 이미 들어 있거나, secrets.toml 에 넣습니다.
 * 6) 저장하면 이 스프레드시트의 "관찰기록" 탭에 행이 쌓입니다.
 *
 * ※ 코드를 수정한 뒤에는 반드시 "배포 → 새 배포"(또는 기존 배포 수정)를 다시 해 주세요.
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

function _sheetInfo_(ss, sheet) {
  return {
    spreadsheetName: ss.getName(),
    spreadsheetUrl: ss.getUrl(),
    sheetName: sheet.getName(),
    sheetUrl: ss.getUrl() + "#gid=" + sheet.getSheetId(),
  };
}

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

    var info = _sheetInfo_(ss, sheet);
    return ContentService.createTextOutput(
      JSON.stringify({
        ok: true,
        count: rows.length,
        spreadsheetName: info.spreadsheetName,
        spreadsheetUrl: info.spreadsheetUrl,
        sheetName: info.sheetName,
        sheetUrl: info.sheetUrl,
      })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: String(err) })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

/**
 * 브라우저에서 웹훅 URL을 열면, 데이터가 쌓이는 시트 주소를 보여 줍니다.
 */
function doGet() {
  try {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(SHEET_NAME);
    if (!sheet) {
      sheet = ss.insertSheet(SHEET_NAME);
      sheet.appendRow(HEADERS);
    }
    var info = _sheetInfo_(ss, sheet);
    var text =
      "캠프 관찰기록 수신 준비됨 ✅\n\n" +
      "스프레드시트: " +
      info.spreadsheetName +
      "\n" +
      "탭 이름: " +
      info.sheetName +
      "\n" +
      "바로가기: " +
      info.sheetUrl;
    return ContentService.createTextOutput(text);
  } catch (err) {
    return ContentService.createTextOutput("오류: " + String(err));
  }
}
