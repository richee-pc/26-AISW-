/**
 * 캠프 세특 관찰 기록 → Google Sheets 수신기 (초간단 연동)
 *
 * 저장 시 학생별(학년→반→번호→이름)로 자동 정렬됩니다.
 * 같은 학생 안에서는 활동일 → 기록시각 순입니다.
 *
 * ※ 코드를 수정한 뒤에는 반드시 "배포 → 새 배포"(또는 기존 배포 관리에서 수정)를 다시 해 주세요.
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

// 열 번호 (1부터 시작)
var COL = {
  TIME: 1,
  DATE: 2,
  GRADE: 6,
  CLASS: 7,
  NUM: 8,
  NAME: 9,
};

function _sheetInfo_(ss, sheet) {
  return {
    spreadsheetName: ss.getName(),
    spreadsheetUrl: ss.getUrl(),
    sheetName: sheet.getName(),
    sheetUrl: ss.getUrl() + "#gid=" + sheet.getSheetId(),
  };
}

/** 학년 → 반 → 번호 → 이름 → 활동일 → 기록시각 순으로 정렬 */
function _sortByStudent_(sheet) {
  var lastRow = sheet.getLastRow();
  var lastCol = Math.max(sheet.getLastColumn(), HEADERS.length);
  if (lastRow <= 1) return;

  sheet.getRange(2, 1, lastRow, lastCol).sort([
    { column: COL.GRADE, ascending: true },
    { column: COL.CLASS, ascending: true },
    { column: COL.NUM, ascending: true },
    { column: COL.NAME, ascending: true },
    { column: COL.DATE, ascending: true },
    { column: COL.TIME, ascending: true },
  ]);
}

/** 필터가 없으면 켜 두어 학생 이름으로 걸러보기 쉽게 */
function _ensureFilter_(sheet) {
  var lastRow = sheet.getLastRow();
  var lastCol = Math.max(sheet.getLastColumn(), HEADERS.length);
  if (lastRow < 1) return;

  var existing = sheet.getFilter();
  if (existing) {
    existing.remove();
  }
  sheet.getRange(1, 1, lastRow, lastCol).createFilter();
}

function _ensureHeader_(sheet, headers) {
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(headers);
    var headerRange = sheet.getRange(1, 1, 1, headers.length);
    headerRange.setBackground("#0F766E");
    headerRange.setFontColor("#FFFFFF");
    headerRange.setFontWeight("bold");
    headerRange.setHorizontalAlignment("center");
    sheet.setFrozenRows(1);
  }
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

    _ensureHeader_(sheet, headers);

    for (var i = 0; i < rows.length; i++) {
      sheet.appendRow(rows[i]);
    }

    // 학생별로 모이도록 전체 재정렬
    _sortByStudent_(sheet);
    _ensureFilter_(sheet);

    var info = _sheetInfo_(ss, sheet);
    return ContentService.createTextOutput(
      JSON.stringify({
        ok: true,
        count: rows.length,
        sortedBy: "학생(학년-반-번호-이름)",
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
 * 브라우저에서 웹훅 URL을 열면 시트 주소를 보여 줍니다.
 * 이미 쌓인 데이터도 학생별로 한 번 정렬합니다.
 */
function doGet() {
  try {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getSheetByName(SHEET_NAME);
    if (!sheet) {
      sheet = ss.insertSheet(SHEET_NAME);
      _ensureHeader_(sheet, HEADERS);
    }

    _sortByStudent_(sheet);
    _ensureFilter_(sheet);

    var info = _sheetInfo_(ss, sheet);
    var text =
      "캠프 관찰기록 수신 준비됨 ✅ (학생별 정렬 적용)\n\n" +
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
