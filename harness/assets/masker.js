// nextsast:ignore-file ULTRA-PII-KR-001, ULTRA-PII-KR-004, ULTRA-PII-KR-005 — 데모·테스트용 가상 개인정보 샘플(홍길동·880304-2345678 등)만 담은 데이터 파일
/* masker.js — 0바이트 개인정보 마스킹·비식별화 (브라우저 로컬 전용)
 * 서버 전송 없음: FileReader + SheetJS 메모리 처리. 탭을 닫으면 사라집니다.
 * Python CLI(scripts/mask_pii.py)와 같은 규칙·같은 가명 코드를 씁니다.
 */
(function () {
  "use strict";

  var TYPE_LABELS = { name: "성명", acct: "계좌번호", rrn: "주민등록번호", phone: "전화번호", email: "이메일", card: "카드번호" };
  var TYPE_ORDER = ["name", "acct", "rrn", "phone", "email", "card"];
  var CODE_BASE = { name: "", acct: "A", rrn: "R", phone: "P", email: "E", card: "C" };

  var NAME_COLS = ["성명", "이름", "고객명", "예금주", "상대성명", "상대방", "수취인", "송금인", "실명", "예금주명", "name", "customername", "accountholder", "holder", "counterparty", "counterpartyname", "beneficiary", "remitter"];
  var ACCT_COLS = ["계좌", "계좌번호", "상대계좌", "상대계좌번호", "입금계좌", "출금계좌", "계좌넘버", "acct", "account", "accountno", "accountnumber", "acctno"];
  var RRN_COLS = ["주민등록번호", "주민번호", "외국인등록번호", "rrn", "ssn", "residentno", "residentnumber"];
  var PHONE_COLS = ["전화", "전화번호", "휴대폰", "휴대전화", "연락처", "핸드폰", "휴대전화번호", "mobile", "phone", "tel", "telephone", "contact"];
  var EMAIL_COLS = ["이메일", "메일", "전자우편", "이메일주소", "email", "mail", "emailaddress"];
  var CARD_COLS = ["카드", "카드번호", "card", "cardno", "cardnumber"];
  var TEXT_COLS = ["적요", "메모", "비고", "내용", "기재", "특이사항", "거래내용", "remark", "memo", "note", "description", "detail", "purpose"];

  var HEADER_HINTS = {};
  [NAME_COLS, ACCT_COLS, RRN_COLS, PHONE_COLS, EMAIL_COLS, CARD_COLS, TEXT_COLS].forEach(function (arr) {
    arr.forEach(function (h) { HEADER_HINTS[h] = 1; });
  });
  ["거래일시", "거래일자", "거래일", "날짜", "시간", "구분", "입금", "출금", "입금액", "출금액", "금액", "잔액", "거래금액", "원화금액", "거래유형", "거래채널", "은행", "기관"].forEach(function (h) { HEADER_HINTS[h] = 1; });

  var ORG_TOKENS = ["(주)", "㈜", "주식회사", "(유)", "유한회사", "(사)", "사단법인", "재단법인", "(재)"];
  var ORG_WORDS = ["은행", "거래소", "증권", "보험", "카드", "캐피탈", "저축", "신협", "농협", "수협", "핀테크", "테크", "시스템", "소프트", "정보통신", "전자", "물산", "상사", "무역", "건설", "공사", "재단", "협회", "조합", "병원", "의원", "약국", "마트", "편의점", "주유소", "카페", "커피", "식당", "호텔", "리조트", "아파트", "부동산", "학원", "학교", "대학", "연구원", "센터", "본부", "지점", "법인", "그룹", "홀딩스", "컴퍼니", "가상자산", "본인계좌", "본인", "atm", "현금", "자동화기기", "창구"];
  var NONPERSON = {};
  ORG_WORDS.concat(["입금", "출금", "송금", "이체", "충전", "매입", "매도", "급여", "상여", "사업소득", "타행", "타행이체", "고객", "대표", "담당", "팀장", "과장", "부장", "사장", "주무관", "선생", "교수", "박사", "기타", "미상", "없음", "합계", "총계", "소계",
    // 호칭 뒤 조사('김가상님께')·직함·친족·신앙 호칭은 이름이 아니다
    "대리", "사원", "주임", "계장", "실장", "원장", "소장", "청장", "처장", "국장", "차장",
    "팀원", "이사", "회장", "총장", "교장", "선배", "후배", "동료", "친구", "형제", "자매",
    "목사", "전도사", "집사", "권사", "장로", "신부", "스님", "성도", "교인",
    "부모", "가족", "이웃", "조상", "어르신", "스승", "제자", "독자", "청중", "시청자", "관객",
    "환자", "보호자", "담당자", "관계자", "참석자", "신청인",
    "아저", "아가", "도련", "사모", "주인",
    "어머니", "아버지", "엄마", "아빠", "아들", "딸", "누나", "언니", "형", "오빠", "동생"]).forEach(function (w) { NONPERSON[w] = 1; });
  // 신앙 호칭 — '하나님'·'예수님께서'는 마스킹하지 않는다. 이름이 '하나'인 사람은 성명 칸에서 그대로 가린다.
  var HONORIFIC_WORDS = { "하나": 1, "예수": 1, "성령": 1, "부처": 1 };
  var ORG_WORDS_EN = ["inc", "corp", "ltd", "llc", "co.", "company", "bank", "exchange", "capital", "insurance", "holdings", "group", "systems", "tech"];

  /* 구분자 변형 — 하이픈 앞뒤 공백·en/em dash·전각 하이픈·zero-width space.
   * Python(scripts/mask_pii.py)과 같은 규칙 — 두 엔진은 한 글자도 다르지 않아야 한다. */
  var DASH_CHARS = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d";
  var ZW_CHARS = "\u200b\u200c\u200d\u2060\ufeff";
  var SEP_INNER = "\\-" + DASH_CHARS + ".\\u00b7";
  var BND_INNER = "\\-" + DASH_CHARS;   // 경계 검사 — 점·가운데점은 문장부호로 본다
  var GAP = "[\\s" + ZW_CHARS + "]";
  var ZD = "[" + ZW_CHARS + "]?";
  var DIG = "0-9\uff10-\uff19";            // 숫자 — 전각(１１０)도 같은 숫자로 본다(Python 과 동일)
  var LB = "(?<![" + DIG + BND_INNER + "])";
  var LA = "(?![" + DIG + BND_INNER + "])";
  var ANYSEP = "(?:" + GAP + "*[" + SEP_INNER + "]" + GAP + "*|" + GAP + "+)?";
  var DSEP = GAP + "*[" + SEP_INNER + "]" + GAP + "*";
  var SSEP = GAP + "+";

  function digits(n) { return "[" + DIG + "](?:" + ZD + "[" + DIG + "]){" + (n - 1) + "}"; }
  function digitsRange(lo, hi) { return "[" + DIG + "](?:" + ZD + "[" + DIG + "]){" + (lo - 1) + "," + (hi - 1) + "}"; }

  function digitsOnly(s) {
    return String(s).replace(new RegExp("[^" + DIG + "]", "g"), "").replace(/[\uff10-\uff19]/g, function (c) {
      return String.fromCharCode(c.charCodeAt(0) - 0xFEE0);
    });
  }
  function isDigitCh(ch) { return !!ch && (ch >= "0" && ch <= "9" || ch >= "\uff10" && ch <= "\uff19"); }

  var RRN_RE = new RegExp(LB + "(" + digits(6) + ")" + ANYSEP + "([1-8])(" + digits(6) + ")" + LA, "g");
  var CARD_RE = new RegExp(LB + "(" + digits(4) + ")" + ANYSEP + "(" + digits(4) + ")" + ANYSEP + "(" + digits(4) + ")" + ANYSEP + "(" + digits(4) + ")" + LA, "g");
  var PHONE_RE = new RegExp(LB + "(0[" + DIG + "]{1,2})" + ANYSEP + "(" + digitsRange(3, 4) + ")" + ANYSEP + "(" + digits(4) + ")" + LA, "g");
  var EMAIL_RE = /[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}/g;
  var ACCT_RE = new RegExp(LB + "(" + digitsRange(2, 6) + ")" + DSEP + "(" + digitsRange(1, 6) + ")" + DSEP + "(" + digitsRange(2, 8) + ")" + LA, "g");
  var ACCT1_RE = new RegExp(LB + "(" + digitsRange(2, 6) + ")" + DSEP + "(" + digitsRange(3, 10) + ")" + LA, "g");
  // 공백 구분 계좌(110 245 889901) — 계좌 열·'계좌' 표지어 뒤에서만(금액·날짜 오인 방지)
  var SPACE_ACCT_RE = new RegExp(LB + "(" + digitsRange(2, 6) + ")" + SSEP + "(" + digitsRange(2, 6) + ")" + SSEP + "(" + digitsRange(4, 8) + ")" + LA, "g");
  var ACCT_CUE_RE = /계좌|입금계좌|출금계좌|상대계좌|계좌번호|예금계좌|송금계좌|수취계좌/;
  var HANDLE_RE = /(?<![가-힣A-Za-z])(토스|카카오페이|네이버페이|페이코|머니그램)\s+([A-Za-z0-9._\-]{2,20})/g;
  var LABELED_NAME_RE = /(성명|이름|고객명|예금주|수취인|송금인|실명|대표자)\s*[:：]?\s*[\[【(（]?\s*([가-힣]{2,4})(?=\s|$|[,.)\]】)（(\[]|님|씨)/g;
  // '김가상님께'·'박정연씨에게' — 님/씨 뒤에 조사가 붙어도 성명으로 잡는다
  var SUFFIX_NAME_RE = /(?<![가-힣])([가-힣]{2,4})\s*(?:씨|님)(?:께서|께|에게|한테|이랑|으로|부터|까지|처럼|보다|이|가|은|는|을|를|의|도|만|와|과|로|랑)?(?![가-힣])/g;
  // 성명 칸 '김가상(대표)' — 이름만 가리고 괄호 직함은 남긴다
  var NAME_TITLE_RE = /^([가-힣]{2,4})\s*(\([^()]{0,12}\))\s*$/;
  var NAME_WRAP_RE = /^[\(\[（]\s*([가-힣]{2,4})\s*[\)\]）]\s*$/;
  // 계좌 칸·계좌 옆 괄호 속 예금주 — '110-245-889901(김가상)'·'(박정연 대표)'
  var PAREN_NAME_RE = /[(\(（]\s*([가-힣]{2,4})(?:\s+(?:대표|사장|부장|과장|팀장|차장|대리|이사|실장|원장|소장|주무관|님|씨))?\s*[)\)）]/g;
  var DATE_LIKE_RE = /^\d{4}[-.]\d{1,2}[-.]\d{1,2}$/;

  function normHeader(h) {
    var t = String(h == null ? "" : h).trim().toLowerCase();
    t = t.replace(/\(.*?\)|\[.*?\]/g, "");
    return t.replace(/[\s_\-·.]/g, "");
  }

  function colKind(header) {
    var n = normHeader(header);
    if (!n) return "other";
    var sets = [["rrn", RRN_COLS], ["email", EMAIL_COLS], ["card", CARD_COLS], ["phone", PHONE_COLS], ["acct", ACCT_COLS], ["name", NAME_COLS], ["text", TEXT_COLS]];
    for (var i = 0; i < sets.length; i++) if (sets[i][1].indexOf(n) >= 0) return sets[i][0];
    if (n.indexOf("주민") >= 0) return "rrn";
    if (n.indexOf("이메일") >= 0 || n.indexOf("메일주소") >= 0) return "email";
    if (n.indexOf("전화") >= 0 || n.indexOf("휴대") >= 0 || n.indexOf("연락처") >= 0 || n.indexOf("핸드폰") >= 0) return "phone";
    if (n.indexOf("계좌") >= 0) return "acct";
    if (n.indexOf("카드") >= 0) return "card";
    if (n.indexOf("성명") >= 0 || n.indexOf("이름") >= 0 || n.indexOf("예금주") >= 0 || n.indexOf("고객명") >= 0 || n.indexOf("수취인") >= 0 || n.indexOf("송금인") >= 0) return "name";
    if (n.indexOf("적요") >= 0 || n.indexOf("메모") >= 0 || n.indexOf("비고") >= 0 || n.indexOf("내용") >= 0 || n.indexOf("기재") >= 0) return "text";
    return "other";
  }

  function shapeName(v) {
    var t = String(v).replace(/\s+/g, "");
    if (!t) return v;
    if (/^[가-힣]+$/.test(t)) {
      if (t.length <= 2) return t[0] + "○";
      return t[0] + new Array(t.length - 1).join("○") + t[t.length - 1];
    }
    return String(v).split(/\s+/).filter(Boolean).map(function (p) {
      return p.length > 1 ? p[0] + new Array(p.length).join("*") : p;
    }).join(" ");
  }

  function shapeAcct(s) {
    var out = "", seen = 0;
    for (var i = 0; i < s.length; i++) {
      var ch = s[i];
      if (isDigitCh(ch)) { seen++; out += seen <= 3 ? ch : "*"; } else out += ch;
    }
    return out;
  }

  function shapePhone(m, p1, p2, p3) {
    return p1 + "-" + new Array(p2.length + 1).join("*") + "-" + p3;
  }

  function shapeEmail(s) {
    var at = s.lastIndexOf("@");
    var local = s.slice(0, at), domain = s.slice(at + 1);
    var keep = local.length >= 3 ? local.slice(0, 2) : local.slice(0, 1);
    return keep + "***@" + domain;
  }

  function isOrg(v) {
    var t = String(v == null ? "" : v).trim();
    if (!t) return true;
    var low = t.toLowerCase();
    for (var i = 0; i < ORG_WORDS_EN.length; i++) if (low.indexOf(ORG_WORDS_EN[i]) >= 0) return true;
    for (var j = 0; j < ORG_TOKENS.length; j++) if (t.indexOf(ORG_TOKENS[j]) >= 0) return true;
    for (var k = 0; k < ORG_WORDS.length; k++) if (t.indexOf(ORG_WORDS[k]) >= 0) return true;
    return false;
  }

  function personLike(v) {
    var t = String(v == null ? "" : v).replace(/\s+/g, "");
    if (t.length < 2 || t.length > 4) {
      var raw = String(v == null ? "" : v).trim();
      return /^[A-Za-z][A-Za-z .'\-]{2,39}$/.test(raw) && (raw.match(/[A-Za-z]+/g) || []).length >= 2;
    }
    if (!/^[가-힣]+$/.test(t)) return false;
    if (isOrg(t)) return false;
    return !NONPERSON[t];
  }

  function squashSeps(s) {
    var t = String(s);
    for (var i = 0; i < ZW_CHARS.length; i++) t = t.split(ZW_CHARS[i]).join("");
    for (var j = 0; j < DASH_CHARS.length; j++) t = t.split(DASH_CHARS[j]).join("-");
    return t.trim().replace(/\s*-\s*/g, "-").replace(/\s*\.\s*/g, ".").replace(/\s*\/\s*/g, "/");
  }

  function looksLikeDate(s) {
    var t = squashSeps(s);
    var m = new RegExp("^([" + DIG + "]{4})[-./]([" + DIG + "]{1,2})[-./]([" + DIG + "]{1,2})$").exec(t);
    if (!m) m = new RegExp("^([" + DIG + "]{4})\\s+([" + DIG + "]{1,2})\\s+([" + DIG + "]{1,2})$").exec(t);
    if (m) {
      var y = +digitsOnly(m[1]), mo = +digitsOnly(m[2]), d = +digitsOnly(m[3]);
      return y >= 1900 && y <= 2100 && mo >= 1 && mo <= 12 && d >= 1 && d <= 31;
    }
    return false;
  }

  function toText(v) {
    if (v == null) return "";
    if (v instanceof Date) {
      var p = function (n) { return String(n).padStart(2, "0"); };
      var date = v.getFullYear() + "-" + p(v.getMonth() + 1) + "-" + p(v.getDate());
      if (v.getHours() === 0 && v.getMinutes() === 0 && v.getSeconds() === 0) return date;
      return date + " " + p(v.getHours()) + ":" + p(v.getMinutes()) + ":" + p(v.getSeconds());
    }
    if (typeof v === "number") return Number.isInteger(v) ? String(v) : String(v);
    return String(v);
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ── 마스커 ─────────────────────────────────────────────────────────── */
  function Masker(opts) {
    opts = opts || {};
    var rules = opts.rules || TYPE_ORDER;
    this.rules = TYPE_ORDER.filter(function (t) { return rules.indexOf(t) >= 0; });
    this.consistent = opts.consistent !== false;
    this.codes = {};        // typ|canon → code
    this.counts = {};       // typ|canon → n
    this.display = {};
    this.originals = {};
    this.firstPos = {};
    this.hits = {};         // typ → n
    this.gazetteer = {};
    this._nameRx = null;
    this.codesByType = {};
  }

  Masker.prototype.has = function (t) { return this.rules.indexOf(t) >= 0; };

  Masker.prototype.learn = function (value) {
    if (!this.has("name")) return;
    var v = String(value == null ? "" : value).trim();
    if (!v) return;
    var m = NAME_TITLE_RE.exec(v) || NAME_WRAP_RE.exec(v);
    if (m) v = m[1];            // '김가상(대표)' → 김가상 만 학습
    if (!personLike(v)) return;
    var key = v.replace(/\s+/g, "");
    if (!(key in this.gazetteer)) { this.gazetteer[key] = 1; this._nameRx = null; }
  };

  Masker.prototype._canon = function (typ, original) {
    if (typ === "acct" || typ === "phone" || typ === "card" || typ === "rrn") return digitsOnly(original);
    if (typ === "email") return original.toLowerCase();
    return original.replace(/\s+/g, "");
  };

  Masker.prototype._code = function (typ, canon) {
    if (!this.consistent) return "";
    var key = typ + "|" + canon;
    if (!(key in this.codes)) {
      this.codesByType[typ] = (this.codesByType[typ] || 0) + 1;
      var n = this.codesByType[typ], base = CODE_BASE[typ];
      this.codes[key] = base ? ("#" + base + String(n).padStart(2, "0")) : ("#" + n);
    }
    return this.codes[key];
  };

  Masker.prototype._emit = function (typ, original, shaped, where) {
    var canon = this._canon(typ, original);
    var key = typ + "|" + canon;
    var code = this._code(typ, canon);
    var shown = code ? shaped + " " + code : shaped;
    this.counts[key] = (this.counts[key] || 0) + 1;
    this.hits[typ] = (this.hits[typ] || 0) + 1;
    if (!(key in this.firstPos)) this.firstPos[key] = where || "";
    this.display[key] = shown;
    this.originals[key] = original;
    return shown;
  };

  Masker.prototype._apply = function (text, typ, where, singleAcct) {
    var self = this;
    if (typ === "rrn") {
      return text.replace(RRN_RE, function (m, g1, g2) {
        if (looksLikeDate(m)) return m;
        return self._emit("rrn", m, g1 + "-" + g2 + "******", where);
      });
    }
    if (typ === "card") {
      return text.replace(CARD_RE, function (m, g1, g2, g3, g4) {
        return self._emit("card", m, g1 + "-****-****-" + g4, where);
      });
    }
    if (typ === "phone") {
      return text.replace(PHONE_RE, function (m, g1, g2, g3) {
        if (looksLikeDate(m)) return m;
        return self._emit("phone", m, shapePhone(m, g1, g2, g3), where);
      });
    }
    if (typ === "email") {
      return text.replace(EMAIL_RE, function (m) {
        return self._emit("email", m, shapeEmail(m), where);
      });
    }
    if (typ === "acct") {
      var out = text.replace(ACCT_RE, function (m) {
        if (looksLikeDate(m)) return m;
        return self._emit("acct", m, shapeAcct(m), where);
      });
      if (singleAcct) {
        out = out.replace(ACCT1_RE, function (m) {
          if (looksLikeDate(m) || digitsOnly(m).length < 7) return m;
          return self._emit("acct", m, shapeAcct(m), where);
        });
        // 공백 구분 계좌 — 계좌 열에서만(금액·날짜 오인 방지)
        out = out.replace(SPACE_ACCT_RE, function (m, g1, g2, g3, offset, whole) {
          if (looksLikeDate(m) || digitsOnly(m).length < 9) return m;
          var tail2 = whole.slice(offset + m.length, offset + m.length + 2);
          if (/^\s*(?:원|₩|￦)$/.test(tail2)) return m;
          return self._emit("acct", m, shapeAcct(m), where);
        });
      }
      return out;
    }
    return text;
  };

  Masker.prototype.maskText = function (value, where, priority) {
    var s = String(value == null ? "" : value);
    if (!s.trim()) return s;
    var self = this;
    if (this.has("name")) {
      s = s.replace(LABELED_NAME_RE, function (m, label, cand) {
        if (!personLike(cand)) return m;
        var tail = m.slice(label.length, m.lastIndexOf(cand));
        return label + tail + self._emit("name", cand, shapeName(cand), where);
      });
      s = s.replace(SUFFIX_NAME_RE, function (m, cand) {
        if (!personLike(cand) || HONORIFIC_WORDS[cand]) return m;
        var tail = m.slice(m.lastIndexOf(cand) + cand.length);
        return self._emit("name", cand, shapeName(cand), where) + tail;
      });
    }
    var order = ["email", "rrn", "card", "phone", "acct"];
    if (priority && order.indexOf(priority) >= 0) {
      order.splice(order.indexOf(priority), 1);
      order.unshift(priority);
    }
    var hitsBefore = this._hits();
    order.forEach(function (typ) {
      if (self.has(typ)) s = self._apply(s, typ, where, priority === "acct");
    });
    var cellHadPii = this._hits() > hitsBefore;
    // 계좌 표지어 뒤의 공백 구분 계좌('계좌 110 245 889901')
    if (this.has("acct") && ACCT_CUE_RE.test(s)) {
      var beforeCue = this._hits();
      s = this._apply(s, "acct", where, true);
      cellHadPii = cellHadPii || this._hits() > beforeCue;
    }
    // 계좌·카드·주민·연락처가 잡힌 뒤 괄호 속 예금주 이름('(김가상)')도 가린다
    if (this.has("name") && cellHadPii) {
      s = s.replace(PAREN_NAME_RE, function (m, cand) {
        if (!personLike(cand) || HONORIFIC_WORDS[cand]) return m;
        var start = m.indexOf(cand);
        var tail = m.slice(start + cand.length);
        return m.slice(0, start) + self._emit("name", cand, shapeName(cand), where) + tail;
      });
    }
    if (this.has("acct")) {
      s = s.replace(HANDLE_RE, function (m, svc, id) {
        return self._emit("acct", m, svc + " " + id[0] + "***", where);
      });
    }
    if (this.has("name")) {
      var rx = this._nameRegex();
      if (rx) {
        s = s.replace(rx, function (m) {
          return self._emit("name", m, shapeName(m), where);
        });
      }
    }
    return s;
  };

  Masker.prototype._hits = function () {
    var n = 0;
    for (var k in this.hits) n += this.hits[k];
    return n;
  };

  Masker.prototype._nameRegex = function () {
    if (!this._nameRx && Object.keys(this.gazetteer).length) {
      var names = Object.keys(this.gazetteer).sort(function (a, b) { return b.length - a.length; });
      var escRe = function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); };
      this._nameRx = new RegExp(names.map(escRe).join("|"), "g");
    }
    return this._nameRx;
  };

  Masker.prototype.maskCell = function (value, kind, where) {
    var s = toText(value);
    if (!s) return s;
    var self = this;
    if (kind === "name" && this.has("name")) {
      if (personLike(s)) return this._emit("name", s.trim(), shapeName(s), where);
      // '김가상(대표)' — 이름만 가리고 괄호 직함은 남긴다
      var mt = NAME_TITLE_RE.exec(s) || NAME_WRAP_RE.exec(s);
      if (mt && personLike(mt[1])) {
        var cs = mt[1];
        return s.slice(0, mt.index + mt[0].indexOf(cs)) + this._emit("name", cs, shapeName(cs), where) +
          s.slice(mt.index + mt[0].indexOf(cs) + cs.length);
      }
      return this.maskText(s, where);
    }
    if (kind === "acct") {
      var hitsBefore = this._hits();
      if (this.has("acct")) s = this._apply(s, "acct", where, true);
      ["card", "rrn", "phone", "email"].forEach(function (t) { if (self.has(t)) s = self._apply(s, t, where, false); });
      if (this.has("acct")) {
        s = s.replace(HANDLE_RE, function (m, svc, id) {
          return self._emit("acct", m, svc + " " + id[0] + "***", where);
        });
      }
      if (this.has("name")) {
        if (this._hits() > hitsBefore) {
          // 계좌 옆 괄호 속 예금주 — '110-245-889901 (김가상)'
          s = s.replace(PAREN_NAME_RE, function (m, cand) {
            if (!personLike(cand) || HONORIFIC_WORDS[cand]) return m;
            var start = m.indexOf(cand);
            return m.slice(0, start) + self._emit("name", cand, shapeName(cand), where) + m.slice(start + cand.length);
          });
        }
        var rx = this._nameRegex();
        if (rx) s = s.replace(rx, function (m) { return self._emit("name", m, shapeName(m), where); });
      }
      return s;
    }
    return this.maskText(s, where, kind);
  };

  Masker.prototype.mapping = function () {
    var self = this;
    var rows = [];
    Object.keys(this.codes).forEach(function (key) {
      var typ = key.split("|")[0];
      rows.push({ typ: typ, code: self.codes[key], shown: self.display[key] || "", original: self.originals[key] || "", n: self.counts[key] || 0, where: self.firstPos[key] || "" });
    });
    rows.sort(function (a, b) {
      var d = TYPE_ORDER.indexOf(a.typ) - TYPE_ORDER.indexOf(b.typ);
      if (d) return d;
      return parseInt(a.code.replace(/\D/g, ""), 10) - parseInt(b.code.replace(/\D/g, ""), 10);
    });
    return rows;
  };

  /* ── 표 단위 처리 ───────────────────────────────────────────────────── */
  function findHeaderRow(rows) {
    var best = 0, bestN = -1;
    for (var i = 0; i < Math.min(15, rows.length); i++) {
      var vals = {}, n = 0;
      rows[i].forEach(function (c) {
        var h = normHeader(c);
        if (h && HEADER_HINTS[h] && !vals[h]) { vals[h] = 1; n++; }
      });
      if (n > bestN) { bestN = n; best = i; }
    }
    return bestN >= 2 ? best : 0;
  }

  function dedupeHeaders(header) {
    var seen = {}, out = [];
    header.forEach(function (h, j) {
      var name = String(h == null ? "" : h).trim() || ("열" + (j + 1));
      if (seen[name]) { seen[name]++; name = name + "_" + seen[name]; }
      else seen[name] = 1;
      out.push(name);
    });
    return out;
  }

  /* table = {header: [...], rows: [[...]]} → 마스킹 결과 */
  function maskSheets(sheets, opts) {
    opts = opts || {};
    var rules = opts.rules && opts.rules.length ? opts.rules : TYPE_ORDER;
    var mk = new Masker({ rules: rules, consistent: opts.consistent !== false });
    var prepared = sheets.map(function (s) {
      var header = s.header.slice();
      var rows = s.rows.map(function (r) { return r.map(toText); });
      return { name: s.name, header: header, rows: rows, kinds: header.map(colKind) };
    });
    // 성명 사전 학습은 모든 시트를 넘어서 — 시트가 달라도 같은 사람은 같은 코드
    if (mk.has("name")) {
      prepared.forEach(function (s) {
        s.rows.forEach(function (r) {
          s.kinds.forEach(function (k, j) { if (k === "name") mk.learn(r[j]); });
        });
      });
    }
    var out = prepared.map(function (s) {
      var masked = s.rows.map(function (r, i) {
        return s.header.map(function (h, j) {
          return mk.maskCell(r[j], s.kinds[j], "행 " + (i + 2) + "·" + h);
        });
      });
      return { name: s.name, header: s.header, rows: masked, sourceRows: s.rows, kinds: s.kinds };
    });
    return { sheets: out, counts: mk.hits,
             total: Object.keys(mk.hits).reduce(function (sum, k) { return sum + mk.hits[k]; }, 0),
             mapping: mk.mapping(), masker: mk };
  }

  function maskTable(table, opts) {
    var res = maskSheets([{ name: table.name || "Sheet1", header: table.header, rows: table.rows }], opts);
    var s = res.sheets[0];
    return { header: s.header, rows: s.rows, sourceRows: s.sourceRows, kinds: s.kinds,
             counts: res.counts, total: res.total, mapping: res.mapping, masker: res.masker };
  }

  function maskLines(text, opts) {
    opts = opts || {};
    var mk = new Masker({ rules: opts.rules, consistent: opts.consistent !== false });
    var lines = String(text == null ? "" : text).split(/\r?\n/);
    // 분석기가 넘긴 실제 상대방 이름 — 표지어 없이 나오는 이름까지 정확히 잡는다
    (opts.names || []).forEach(function (n) {
      var v = String(n == null ? "" : n).trim();
      if (v && personLike(v)) mk.learn(v);
    });
    // 표지어에서 성명 학습 → 본문 전체에 적용
    lines.forEach(function (ln) {
      var m, rx = new RegExp(LABELED_NAME_RE.source, "g");
      while ((m = rx.exec(ln)) !== null) { if (personLike(m[2])) mk.learn(m[2]); }
    });
    var out = lines.map(function (ln, i) { return mk.maskText(ln, "줄 " + (i + 1)); });
    return { lines: out, counts: mk.hits, total: Object.keys(mk.hits).reduce(function (s, k) { return s + mk.hits[k]; }, 0),
             mapping: mk.mapping(), masker: mk };
  }

  /* ── 내보내기 문자열 ────────────────────────────────────────────────── */
  function csvEscape(v) {
    var s = String(v == null ? "" : v);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function toCSV(header, rows) {
    var lines = [header.map(csvEscape).join(",")];
    rows.forEach(function (r) {
      var cells = [];
      for (var j = 0; j < header.length; j++) cells.push(csvEscape(r[j] == null ? "" : r[j]));
      lines.push(cells.join(","));
    });
    return lines.join("\r\n") + "\r\n";
  }

  var PROMPT_BODY = [
    "당신은 금융거래 분석 전문가입니다. 첨부한 표는 개인정보를 비식별화한 거래내역입니다.",
    "원문 개인정보가 없으므로 없는 값을 추측하지 말고, 아래 표에 있는 값만 근거로 답하세요.",
    "",
    "요청",
    "1) 자금 흐름을 시간순으로 요약하고, 분할·경유·종착 구간을 구분해 주세요.",
    "2) 같은 가명(예: 홍○동 #1, 110-***-****** #A01)은 같은 사람·계좌입니다. 이를 연결해 추적하세요.",
    "3) 이상 징후 후보를 근거(행·시각·금액)와 함께 3~5개 제시하고, 확실한 사실과 추정을 구분하세요.",
    "4) 추가로 확인할 자료가 있으면 목록으로 제안하세요.",
    "",
    "표기 규칙",
    "- ○와 *는 마스킹된 글자입니다. 원래 값을 추측해 채우지 마세요.",
    "- #1·#A01 같은 코드는 동일 원문을 가리키는 가명입니다.",
    "- 자료에 없는 값은 \"자료에 없음\"이라고 쓰세요."
  ].join("\n");

  function buildPrompt(name, header, rows, counts, maxRows) {
    maxRows = maxRows || 200;
    var summary = TYPE_ORDER.filter(function (t) { return counts[t]; })
      .map(function (t) { return TYPE_LABELS[t] + " " + counts[t] + "건"; }).join(" · ") || "없음";
    var lines = [];
    lines.push("# " + name + " — 클라우드 AI용 비식별 자료");
    lines.push("");
    lines.push("> ⚠️ 이 문서에는 원문 개인정보가 없습니다. 복호화 매핑표는 로컬에만 두고 절대 함께 올리지 마세요.");
    lines.push("");
    lines.push("## 그대로 복사해 붙여넣을 프롬프트");
    lines.push("");
    lines.push("```text");
    lines.push(PROMPT_BODY);
    lines.push("```");
    lines.push("");
    lines.push("## 자료 요약");
    lines.push("- 원본: `" + name + "`");
    lines.push("- 행 " + rows.length + " · 열 " + header.length);
    lines.push("- 마스킹: " + summary);
    lines.push("- 가명 표기: 같은 값을 가진 칸은 같은 가명입니다(예: 홍○동 #1 = 같은 사람, #A01 = 같은 계좌).");
    lines.push("");
    lines.push("## 표 (마스킹본)");
    if (rows.length > maxRows) lines.push("*전체 " + rows.length + "행 중 앞 " + maxRows + "행만 실었습니다.*");
    lines.push("");
    lines.push("| # | " + header.join(" | ") + " |");
    lines.push("|---|" + header.map(function () { return "---"; }).join("|") + "|");
    rows.slice(0, maxRows).forEach(function (r, i) {
      var cells = header.map(function (_, j) { return String(r[j] == null ? "" : r[j]).replace(/\|/g, "\\|").replace(/\n/g, " "); });
      lines.push("| " + (i + 1) + " | " + cells.join(" | ") + " |");
    });
    lines.push("");
    lines.push("---");
    lines.push("*이 표는 브라우저 안에서 생성했습니다. 서버 전송 0바이트 — 원본 파일은 이 PC를 떠나지 않았습니다.*");
    return lines.join("\n");
  }

  /* ── 실무 프롬프트 12종 직결 — 마스킹 자료를 그 틀의 <자료> 칸에 그대로 붙인다 ── */
  function tableMarkdown(header, rows, maxRows) {
    maxRows = maxRows || 200;
    var out = ["| # | " + header.join(" | ") + " |",
               "|---|" + header.map(function () { return "---"; }).join("|") + "|"];
    rows.slice(0, maxRows).forEach(function (r, i) {
      var cells = header.map(function (_, j) {
        return String(r[j] == null ? "" : r[j]).replace(/\|/g, "\\|").replace(/\n/g, " ");
      });
      out.push("| " + (i + 1) + " | " + cells.join(" | ") + " |");
    });
    return out.join("\n");
  }

  function maskedDataBlock() {
    var r = state.result;
    if (!r) return "";
    if (r.kind === "table") {
      var md = tableMarkdown(r.header, r.rows, 200);
      if (r.rows.length > 200) {
        md = "*전체 " + r.rows.length + "행 중 앞 200행만 실었습니다. 전체는 내려받은 비식별화 파일에 있습니다.*\n\n" + md;
      }
      if (r.sheetCount > 1) {
        md += "\n\n*시트 " + r.sheetCount + "개 중 첫 시트만 실었습니다 — 전체 시트는 비식별화 XLSX에 있습니다.*";
      }
      return md;
    }
    return "```text\n" + r.lines.join("\n") + "\n```";
  }

  function tplPrompt(id) {
    var PD = window.KOFIU_PROMPTS;
    if (!PD || !PD.byId || !PD.build) return null;
    var t = PD.byId(id);
    if (!t) return null;
    return PD.build(id, PD.defaults(t), maskedDataBlock(), t.format);
  }

  /* ── 마스킹 결과 → /prompts/ 슬롯 ③ 자동 입력(로컬 저장소만 · 네트워크 0건) ── */
  var PREFILL_KEY = "kofiu.masker.prefill.v1";
  function srcName() {
    var i = state.input;
    if (!i) return "브라우저 마스킹";
    return i.name || i.fileName || (i.sheetName ? i.sheetName + ".xlsx" : "브라우저 마스킹");
  }
  function savePrefill(id) {
    var PD = window.KOFIU_PROMPTS;
    var t = (PD && PD.byId) ? PD.byId(id) : null;
    var r = state.result || {};
    var payload = {
      v: 1, id: id, at: Date.now(), title: t ? t.title : id,
      slot: maskedDataBlock(),
      rows: r.kind === "table" ? (r.rows || []).length : (r.lines || []).length,
      counts: r.counts || {}, total: r.total || 0, src: srcName(),
    };
    var json = JSON.stringify(payload);
    try { localStorage.setItem(PREFILL_KEY, json); return "local"; } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 저장소 사용 불가(사생활 모드 등) 시 조용히 건너뛰는 의도적 가드
    try { sessionStorage.setItem(PREFILL_KEY, json); return "session"; } catch (e2) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 저장소 사용 불가(사생활 모드 등) 시 조용히 건너뛰는 의도적 가드
    return "";
  }
  /* 이 페이지 기준 prompts/ 위치 — 라이브(/harness/)는 ../prompts/, 스탠드얼론(/portal/)은 prompts/.
   * 화면의 ‘12종 전체 보기’ 링크를 그대로 기준으로 삼아, 사본 배포에서도 링크가 어긋나지 않게 한다. */
  function promptsUrl(id) {
    var a = document.querySelector('#mkTplBox a.all[href]');
    var base = a ? a.getAttribute("href") : "../prompts/";
    base = base.split("#")[0].replace(/\/?$/, "/");
    return base + "#" + encodeURIComponent(id);
  }

  function syncJump() {
    var box = q("mkJump"), btn = q("mkToPrompts");
    if (!box) return;
    var show = !!(state.result && state.tplId);
    box.hidden = !show;
    if (show && btn) {
      var PD = window.KOFIU_PROMPTS;
      var t = PD && PD.byId ? PD.byId(state.tplId) : null;
      btn.innerHTML = "‘" + esc(t ? t.title : "이 틀") + "’ 프롬프트 빌더에서 열기 <b>자료 자동 입력</b>";  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
  }

  function applyTemplate(id) {
    state.tplId = id || "";
    if (!state.result) return;
    var txt = state.tplId ? tplPrompt(state.tplId) : null;
    q("mkPrompt").textContent = txt || state.result.prompt;
    var chips = document.querySelectorAll("#mkTplChips button");
    Array.prototype.forEach.call(chips, function (b) {
      b.classList.toggle("on", (b.getAttribute("data-tpl") || "") === state.tplId);
    });
    syncJump();
    var note = q("mkTplNote");
    if (note) {
      var PD = window.KOFIU_PROMPTS;
      var t = (state.tplId && PD && PD.byId) ? PD.byId(state.tplId) : null;
      note.textContent = t
        ? "‘" + t.title + "’ 틀에 마스킹 자료를 붙였습니다 — 아래 《프롬프트 복사》가 이 완성본을 복사합니다. 변수는 실무 프롬프트 빌더에서 바꿉니다."
        : "기본 프롬프트입니다 — 위에서 업무 틀을 고르면 그 프롬프트로 다시 조립됩니다.";
    }
  }

  function buildMappingCSV(mapping) {
    var head = ["유형", "가명코드", "마스킹표시", "원문", "건수", "첫위치"];
    var lines = ['"⚠️ 복호화 매핑표 — 로컬 전용. 클라우드 AI·메일·메신저로 반출 금지."', head.map(csvEscape).join(",")];
    mapping.forEach(function (r) {
      lines.push([TYPE_LABELS[r.typ], r.code, r.shown, r.original, r.n, r.where].map(csvEscape).join(","));
    });
    return "\ufeff" + lines.join("\r\n") + "\r\n";
  }

  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 400);
  }

  function downloadBinary(name, data, mime) {
    var blob = new Blob([data], { type: mime || "application/octet-stream" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 400);
  }

  /* 시트 목록 → .xlsx 바이너리 (SheetJS, 전부 브라우저 메모리) */
  function workbookBytes(sheets) {
    var wb = XLSX.utils.book_new();
    var used = {};
    sheets.forEach(function (s, i) {
      var aoa = [s.header].concat(s.rows);
      var ws = XLSX.utils.aoa_to_sheet(aoa);
      // 셀 서식 · 머리글 굵게 · 고정행 · 열 너비 (실무에서 바로 쓰게)
      var range = XLSX.utils.decode_range(ws["!ref"] || "A1");
      for (var C = range.s.c; C <= range.e.c; C++) {
        var cell = ws[XLSX.utils.encode_cell({ r: 0, c: C })];
        if (!cell) continue;
        cell.s = { font: { bold: true }, fill: { fgColor: { rgb: "EFF6FF" } } };
      }
      ws["!freeze"] = { xSplit: 0, ySplit: 1 };
      ws["!cols"] = s.header.map(function (h, j) {
        var w = String(h == null ? "" : h).length * 2;
        s.rows.slice(0, 300).forEach(function (r) {
          var v = r[j] == null ? "" : String(r[j]);
          var n = 0; for (var k = 0; k < v.length; k++) n += v.charCodeAt(k) > 127 ? 2 : 1;
          w = Math.max(w, n);
        });
        return { wch: Math.min(40, Math.max(9, w + 2)) };
      });
      var base = String(s.name || ("Sheet" + (i + 1))).replace(/[\[\]:*?\/\\]/g, "_").slice(0, 31) || "Sheet";
      var name = base, n = 1;
      while (used[name]) { n++; name = base.slice(0, 28) + "_" + n; }
      used[name] = 1;
      XLSX.utils.book_append_sheet(wb, ws, name);
    });
    return XLSX.write(wb, { bookType: "xlsx", type: "array" });
  }

  /* ── 가상 민감정보 샘플 (실제 개인정보 0건 · 시연용) ────────────────── */
  var SAMPLE = {
    name: "가상_민감정보_샘플.csv",
    header: ["거래일시", "상대성명", "상대계좌", "주민등록번호", "연락처", "이메일", "카드번호", "적요", "금액"],
    rows: [
      ["2026-11-03 09:12", "홍길동", "110-552-778811", "900101-1234567", "010-1234-5678", "hong.gildong@example.com", "1234-5678-9012-3456", "급여 이체", "4200000"],  // nextsast:ignore ULTRA-PII-KR-001,ULTRA-PII-KR-004,ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
      ["2026-11-03 09:40", "김가상", "110-245-889901", "880304-2345678", "010-9876-5432", "kim.gasang@example.com", "5678-1234-5678-9012", "ATM 분할 인출", "900000"],  // nextsast:ignore ULTRA-PII-KR-001, ULTRA-PII-KR-004, ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
      ["2026-11-03 09:43", "김가상", "110-245-889901", "880304-2345678", "010-9876-5432", "kim.gasang@example.com", "5678-1234-5678-9012", "ATM 분할 인출", "900000"],  // nextsast:ignore ULTRA-PII-KR-001, ULTRA-PII-KR-004, ULTRA-PII-KR-005 — 테스트·데모용 가상 데이터(홍길동·880304-2345678 등 명백한 샘플) — 실데이터 아님
      ["2026-11-03 10:02", "박정연", "1002-333-444555", "950712-4567890", "031-889-1234", "park.jy@example.com", "", "가상계좌 입금", "4800000"],
      ["2026-11-03 11:20", "(주)한빛물산", "302-11-556677", "", "02-3475-8899", "billing@hanbit.example.com", "", "사업소득 입금", "12000000"],
      ["2026-11-03 12:15", "김민수", "302-884-110022", "910203-1234567", "010-2233-4455", "minsu.kim@example.com", "4321-8765-4321-8765", "이체", "3000000"],
      ["2026-11-03 13:44", "응우옌", "999-127-334455", "", "010-5566-7788", "nguyen@example.com", "", "해외송금", "4000000"],
      ["2026-11-03 14:02", "최민서", "1002-333-444556", "010101-3456789", "010-3344-5566", "choi.ms@example.com", "", "간편송금 토스 haneul", "1850000"],
      ["2026-11-03 15:30", "정하람", "110-000-111222", "920915-2678901", "02-123-4567", "haram.j@example.com", "", "카드대금 자동이체", "842000"],
      ["2026-11-03 16:05", "본인", "110-245-889901", "", "010-9876-5432", "", "", "오픈뱅킹 충전", "9000000"]
    ]
  };

  /* ── 3단계: AI 답변 로컬 복호화(역복원) ─────────────────────────────────
   * 클라우드 AI가 돌려준 보고서의 가명 코드(`홍○동 #1`, `#1`, `#A01`)를
   * 매핑표(로컬 전용)로 원문으로 되돌립니다. 서버 전송 0바이트.
   * Python CLI(scripts/mask_pii.py --unmask)와 같은 규칙:
   *   · 표시+코드와 코드만 모두 복원
   *   · 긴 토큰 우선 + 경계 검사 — `#1` 이 `#10`·`#100` 을 건드리지 않음
   *   · 코드가 빠진 표시는 옵션(shapes)일 때, 원문이 하나로 확정될 때만
   */
  var CODE_TOKEN_RE = /#[A-Za-z]?\d{1,3}/g;

  function escRe(t) { return String(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  function unmaskKey(s) { return String(s).replace(/\s+/g, "").toLowerCase(); }

  function buildUnmasker(mapping, opts) {
    opts = opts || {};
    var tokens = [], lookup = {}, shapeToOrig = {}, ambiguous = [], codeSet = {};
    (mapping || []).forEach(function (row) {
      var code = String(row.code || "").trim();
      var shown = String(row.shown || "").trim();
      var original = String(row.original == null ? "" : row.original);
      if (!original || (!code && !shown)) return;
      var shape = shown;
      if (code && shape.toLowerCase().slice(-code.length) === code.toLowerCase()) {
        shape = shape.slice(0, shape.length - code.length).trim();
      }
      var entry = { original: original, type: row.typ || "", code: code };
      if (code) {
        codeSet[code.toLowerCase()] = 1;
        if (shape) {
          tokens.push(escRe(shape) + "\\s*" + escRe(code));
          lookup[unmaskKey(shape + code)] = entry;
        }
        tokens.push(escRe(code));
        lookup[unmaskKey(code)] = entry;
      }
      if (shape) (shapeToOrig[shape] = shapeToOrig[shape] || {})[original] = 1;
    });
    if (opts.shapes) {
      Object.keys(shapeToOrig).forEach(function (shape) {
        var originals = Object.keys(shapeToOrig[shape]);
        if (originals.length !== 1) { ambiguous.push(shape); return; }
        tokens.push(escRe(shape) + "(?!\\s*#)");
        lookup[unmaskKey(shape)] = { original: originals[0], type: "", code: "" };
      });
    }
    var rx = null;
    if (tokens.length) {
      tokens.sort(function (a, b) { return b.length - a.length; });
      rx = new RegExp("(?<![A-Za-z0-9_#])(?:" + tokens.join("|") + ")(?![0-9A-Za-z])", "gi");
    }
    return { rx: rx, lookup: lookup, codes: codeSet, ambiguous: ambiguous };
  }

  function unmaskText(text, unmasker) {
    text = String(text == null ? "" : text);
    var found = text.match(CODE_TOKEN_RE) || [];
    var n = 0, counts = {}, used = {};
    var out = unmasker.rx ? text.replace(unmasker.rx, function (m) {
      var e = unmasker.lookup[unmaskKey(m)];
      if (!e) return m;
      n++;
      var label = TYPE_LABELS[e.type] || e.type || "표시";
      counts[label] = (counts[label] || 0) + 1;
      if (e.code) used[e.code.toLowerCase()] = 1;
      return e.original;
    }) : text;
    var unmatched = [];
    found.forEach(function (c) {
      if (!unmasker.codes[c.toLowerCase()] && unmatched.indexOf(c) < 0) unmatched.push(c);
    });
    var unused = Object.keys(unmasker.codes).filter(function (c) { return !used[c]; }).length;
    return {
      text: out, restored: n, counts: counts, unmatched: unmatched, unused: unused,
      traces: (out.match(/○|\*{3,}/g) || []).length, ambiguous: unmasker.ambiguous.length
    };
  }

  /* 매핑표 CSV(브라우저 내려받기·CLI 산출물) 한 줄씩 읽기 */
  function parseCSV(text) {
    var rows = [], row = [], cell = "", quote = false;
    text = String(text || "").replace(/^\ufeff/, "");
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (quote) {
        if (ch === '"') {
          if (text[i + 1] === '"') { cell += '"'; i++; } else quote = false;
        } else cell += ch;
      } else if (ch === '"') quote = true;
      else if (ch === ",") { row.push(cell); cell = ""; }
      else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
      else if (ch !== "\r") cell += ch;
    }
    if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
    return rows.filter(function (r) { return r.some(function (c) { return String(c).trim() !== ""; }); });
  }

  function mappingFromRows(rawRows) {
    var list = rawRows;
    if (rawRows && !Array.isArray(rawRows) && Array.isArray(rawRows.rows)) list = rawRows.rows;
    if (!Array.isArray(list)) return [];
    return list.map(function (r) {
      return {
        typ: r.typ || r["유형"] || r.type || "",
        code: r.code || r["가명코드"] || "",
        shown: r.shown || r["마스킹표시"] || "",
        original: r.original || r["원문"] || ""
      };
    }).filter(function (r) { return r.original && (r.code || r.shown); });
  }

  function parseMappingFile(name, text) {
    if (/\.json$/i.test(name)) {
      var data = JSON.parse(text);
      return mappingFromRows(data);
    }
    var rows = parseCSV(text);
    var hi = -1;
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].map(function (c) { return String(c).trim(); }).indexOf("가명코드") >= 0) { hi = i; break; }
    }
    if (hi < 0) return [];
    var head = rows[hi].map(function (c) { return String(c).trim(); });
    var out = [];
    rows.slice(hi + 1).forEach(function (cells) {
      var rec = {};
      head.forEach(function (h, j) { rec[h] = cells[j] == null ? "" : cells[j]; });
      var m = mappingFromRows([rec])[0];
      if (m) out.push(m);
    });
    return out;
  }

  /* ── 화면 ───────────────────────────────────────────────────────────── */
  var state = { input: null, result: null, kind: null, umMapping: [], umText: "", tplId: "" };

  function q(id) { return document.getElementById(id); }

  function selectedRules() {
    return Array.prototype.slice.call(document.querySelectorAll("#mkRules input:checked")).map(function (el) { return el.value; });
  }

  function setStatus(msg, tone) {
    var el = q("mkStatus");
    if (!el) return;
    el.textContent = msg;
    el.className = "mk-status" + (tone ? " " + tone : "");
  }

  function loadTableFromRows(rows, name) {
    rows = rows.filter(function (r) { return r && r.some(function (c) { return String(c == null ? "" : c).trim() !== ""; }); });
    if (!rows.length) throw new Error("빈 표입니다.");
    var hdr = findHeaderRow(rows);
    var header = dedupeHeaders(rows[hdr]);
    var body = rows.slice(hdr + 1).map(function (r) {
      var out = header.map(function (_, j) { return toText(r[j]); });
      return out;
    });
    if (!body.length) throw new Error("머리글만 있고 데이터 행이 없습니다.");
    return { name: name, header: header, rows: body };
  }

  function readFile(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onerror = function () { reject(new Error("파일을 읽지 못했습니다.")); };
      if (/\.txt$/i.test(file.name)) {
        reader.onload = function () {
          var text = String(reader.result || "");
          resolve({ kind: "text", name: file.name, text: text, size: file.size });
        };
        reader.readAsText(file, "utf-8");
        return;
      }
      reader.onload = function () {
        try {
          var data = new Uint8Array(reader.result);
          var wb = XLSX.read(data, { type: "array", cellDates: true });
          var sheets = [];
          wb.SheetNames.forEach(function (sn) {
            var aoa = XLSX.utils.sheet_to_json(wb.Sheets[sn], { header: 1, raw: true, defval: "" });
            try {
              var t = loadTableFromRows(aoa, sn);
              t.sheetName = sn;
              sheets.push(t);
            } catch (e) { /* 머리글 없는 빈 시트·안내 시트는 건너뛰다 */ }
          });
          if (!sheets.length) throw new Error("읽을 수 있는 표가 없습니다(머리글 + 데이터 행 필요).");
          resolve({ kind: "table", name: file.name, table: sheets[0], sheets: sheets,
                    size: file.size });
        } catch (err) { reject(err); }
      };
      reader.readAsArrayBuffer(file);
    });
  }

  function acceptInput(input) {
    state.input = input;
    state.result = null;
    var meta = q("mkFileMeta");
    if (input.kind === "table") {
      var sheets = input.sheets || [input.table];
      var rows = sheets.reduce(function (s, t) { return s + t.rows.length; }, 0);
      meta.innerHTML = "<b>" + esc(input.name) + "</b> <span>" + rows + "행 × " +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        input.table.header.length + "열 · " + (input.size ? (input.size / 1024).toFixed(0) + "KB" : "") +
        (sheets.length > 1 ? " · 시트 " + sheets.length + "개(전부 마스킹)" : "") +
        " · 이 브라우저 안에서만</span>";
    } else {
      meta.innerHTML = "<b>" + esc(input.name) + "</b> <span>" + input.text.split(/\r?\n/).length + "줄 · 자유 텍스트</span>";  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
    meta.classList.add("on");
    q("mkRun").disabled = false;
    renderEmpty();
    setStatus("파일을 읽었습니다. 서버로 보내지 않았습니다 — 아래 ‘마스킹 실행’을 누르세요.", "ok");
  }

  function renderEmpty() {
    q("mkKpis").innerHTML = '<div class="mk-kpi ghost"><b>—</b><span>마스킹 건수</span></div>';
    q("mkPreview").innerHTML = '<div class="mk-empty">파일을 넣고 <b>마스킹 실행</b>을 누르면 원문 → 마스킹 비교가 여기에 나옵니다.</div>';
    q("mkPrompt").textContent = "마스킹을 실행하면 클라우드 AI에 붙여넣을 안전한 프롬프트가 만들어집니다.";
    state.tplId = "";
    Array.prototype.forEach.call(document.querySelectorAll("#mkTplChips button"), function (b) {
      b.classList.toggle("on", (b.getAttribute("data-tpl") || "") === "");
    });
    if (q("mkTplNote")) q("mkTplNote").textContent = "마스킹을 실행한 뒤 업무 틀을 고르면, 마스킹된 자료가 그 프롬프트의 자료 칸에 그대로 붙습니다.";
    syncJump();
    announce();
    ["mkDlCsv", "mkDlMap", "mkCopy", "mkDlXlsx", "mkToAnalyzer"].forEach(function (id) { var el = q(id); if (el) el.disabled = true; });
  }

  /* 결과가 바뀌면 화면의 다른 모듈(개인정보 비식별 처리 확인서 등)에 알린다 */
  function announce() {
    try { document.dispatchEvent(new CustomEvent("kofiu:masker-state")); } catch (e) { /* noop */ }
  }

  function runMasking() {
    if (!state.input) return;
    var rules = selectedRules();
    if (!rules.length) { setStatus("마스킹 규칙을 하나 이상 고르세요.", "warn"); return; }
    var consistent = q("mkConsistent").checked;
    var before = performance.getEntriesByType("resource").length;
    var t0 = performance.now();
    try {
      if (state.input.kind === "table") {
        var sheetsIn = state.input.sheets || [state.input.table];
        var res = maskSheets(sheetsIn, { rules: rules, consistent: consistent });
        var first = res.sheets[0];
        var changed = 0;
        res.sheets.forEach(function (s) { changed += diffCells(s.header, s.sourceRows, s.rows); });
        state.result = { kind: "table", name: state.input.name, sheets: res.sheets,
                         sheetCount: res.sheets.length,
                         header: first.header, rows: first.rows, sourceRows: first.sourceRows,
                         counts: res.counts, total: res.total, mapping: res.mapping, changed: changed };
        var note = res.sheets.length > 1
          ? "\n\n> 이 파일은 시트 " + res.sheets.length + "개입니다 — 위 표는 첫 시트(`" + first.name +
            "`)만 실었습니다. 전체 시트는 《비식별화 XLSX 내려받기》에 모두 들어 있습니다."
          : "";
        state.result.prompt = buildPrompt(state.input.name.replace(/\.[^.]+$/, ""), first.header, first.rows,
                                           res.counts, 200) + note;
        state.result.csv = "\ufeff" + toCSV(first.header, first.rows);
      } else {
        var r2 = maskLines(state.input.text, { rules: rules, consistent: consistent, names: state.input.names });
        var changed = [];
        state.input.text.split(/\r?\n/).forEach(function (ln, i) { if (r2.lines[i] !== ln) changed.push({ r: i, before: ln, after: r2.lines[i] }); });
        state.result = { kind: "text", name: state.input.name, lines: r2.lines, counts: r2.counts,
                         total: r2.total, mapping: r2.mapping, changed: changed.length };
        state.result.prompt = "# " + state.input.name + " — 클라우드 AI용 비식별 자료\n\n```text\n" + PROMPT_BODY + "\n```\n\n## 마스킹 본문\n\n```text\n" + r2.lines.join("\n") + "\n```\n";
        state.result.txt = r2.lines.join("\n");
      }
      var after = performance.getEntriesByType("resource").length;
      var ms = Math.round(performance.now() - t0);
      state.result.ms = ms;
      state.result.network = Math.max(0, after - before);
      /* 확인서(#mkDocBox)가 이 실행의 규칙·일시를 그대로 받도록 남긴다 */
      state.result.rules = rules;
      state.result.consistent = consistent;
      state.result.at = Date.now();
      renderResult();
      setStatus("마스킹 완료 · " + state.result.total + "건 · " + ms + "ms · 실행 중 네트워크 요청 " +
        state.result.network + "건 · 서버 전송 0바이트", "ok");
      // 「🛡️ 0B 무전송 실증 모니터」 — 이번 마스킹의 실측값
      if (window.KOFIU_0B && window.KOFIU_0B.recordMasker) {
        var rowsN = state.result.kind === "table"
          ? (state.input.sheets || [state.input.table]).reduce(function (s, t) { return s + t.rows.length; }, 0)
          : String(state.input.text || "").split(/\r?\n/).length;
        window.KOFIU_0B.recordMasker({
          caseKey: state.input.name + "#" + rowsN,
          files: [{ name: state.input.name, agency: "", rows: rowsN }],
          rows: rowsN, ms: ms, masked: state.result.total,
        });
      }
    } catch (err) {
      setStatus("처리에 실패했습니다: " + err.message, "warn");
    }
  }

  function diffCells(header, before, after) {
    var n = 0;
    before.forEach(function (r, i) {
      r.forEach(function (v, j) { if (String(v) !== String(after[i][j])) n++; });
    });
    return n;
  }

  function renderResult() {
    var res = state.result;
    // KPI
    var parts = ['<div class="mk-kpi total"><b>' + res.total + "</b><span>총 마스킹</span></div>"];
    TYPE_ORDER.forEach(function (t) {
      var shortLabel = t === "rrn" ? "주민번호" : TYPE_LABELS[t];
      parts.push('<div class="mk-kpi' + (res.counts[t] ? "" : " zero") + '"><b>' + (res.counts[t] || 0) + "</b><span>" + shortLabel + "</span></div>");
    });
    q("mkKpis").innerHTML = parts.join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음

    // 미리보기
    if (res.kind === "table") {
      var head = res.header.slice(0, 9);
      var rows = res.rows.slice(0, 8);
      var src = res.sourceRows.slice(0, 8);
      var h = ['<div class="mk-scroll"><table class="mk-table"><thead><tr><th>#</th>'];
      head.forEach(function (c) { h.push("<th>" + esc(c) + "</th>"); });
      h.push("</tr></thead><tbody>");
      src.forEach(function (r, i) {
        h.push('<tr><td class="n">' + (i + 1) + "</td>");
        head.forEach(function (_, j) {
          var b = String(r[j] == null ? "" : r[j]), a = String(rows[i][j] == null ? "" : rows[i][j]);
          if (a !== b) {
            var cut = a.lastIndexOf(" #");
            var shape = cut > 0 ? a.slice(0, cut) : a;
            var code = cut > 0 ? a.slice(cut + 1) : "";
            h.push('<td class="chg"><b><span>' + esc(shape) + "</span>" +
              (code ? ' <span class="c">' + esc(code) + "</span>" : "") + "</b><s>" + esc(b) + "</s></td>");
          } else {
            h.push("<td>" + (b ? esc(b) : '<i class="dim">—</i>') + "</td>");
          }
        });
        h.push("</tr>");
      });
      h.push("</tbody></table></div>");
      h.push('<div class="mk-tnote">' + res.rows.length + "행 중 " + rows.length + "행 · " +
        res.header.length + "열 중 " + head.length + "열 표시 · <b>굵은 글씨</b>=마스킹 후, <s>취소선</s>=원문(이 PC 안에서만)" +
        (res.sheetCount > 1 ? " · 시트 " + res.sheetCount + "개 전부 마스킹(미리보기–첫 시트)" : "") + "</div>");
      q("mkPreview").innerHTML = h.join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      q("mkDlCsv").disabled = false;
      q("mkDlCsv").textContent = "마스킹된 CSV 내려받기 (" + res.rows.length + "행)";
      if (q("mkDlXlsx")) {
        q("mkDlXlsx").disabled = false;
        q("mkDlXlsx").textContent = "비식별화 XLSX 내려받기 (" + res.rows.length + "행" +
          (res.sheetCount > 1 ? " · 시트 " + res.sheetCount + "개" : "") + ")";
      }
      if (q("mkToAnalyzer")) q("mkToAnalyzer").disabled = false;
    } else {
      var lines = [];
      res.lines.slice(0, 30).forEach(function (ln, i) {
        var orig = state.input.text.split(/\r?\n/)[i] || "";
        lines.push('<div class="mk-line"><span class="n">' + (i + 1) + "</span><div>" + esc(ln) +
          (ln !== orig ? '<s>' + esc(orig) + "</s>" : "") + "</div></div>");
      });
      q("mkPreview").innerHTML = '<div class="mk-lines">' + lines.join("") + "</div>";  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      q("mkDlCsv").disabled = false;
      q("mkDlCsv").textContent = "마스킹된 텍스트 내려받기 (.txt)";
      if (q("mkDlXlsx")) { q("mkDlXlsx").disabled = true; q("mkDlXlsx").textContent = "비식별화 XLSX 내려받기"; }
      if (q("mkToAnalyzer")) q("mkToAnalyzer").disabled = true;
    }
    applyTemplate(state.tplId);
    q("mkCopy").disabled = false;
    q("mkDlMap").disabled = false;
    setUnmaskMapping(res.mapping, res.kind === "table" ? res.name : "자유 텍스트");
    q("mkDlCsv").onclick = function () {
      if (res.kind === "table") download(res.name.replace(/\.[^.]+$/, "") + "_masked.csv", res.csv, "text/csv;charset=utf-8");
      else download(res.name.replace(/\.[^.]+$/, "") + "_masked.txt", res.txt);
    };
    if (q("mkDlXlsx")) {
      q("mkDlXlsx").onclick = function () {
        if (res.kind !== "table") return;
        var before = performance.getEntriesByType("resource").length;
        var bytes = workbookBytes(res.sheets || [{ name: "Sheet1", header: res.header, rows: res.rows }]);
        var net = Math.max(0, performance.getEntriesByType("resource").length - before);
        downloadBinary(res.name.replace(/\.[^.]+$/, "") + "_비식별화.xlsx", bytes,
          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");
        setStatus("비식별화 XLSX를 내려받았습니다 (시트 " + (res.sheets ? res.sheets.length : 1) + "개) · 실행 중 네트워크 요청 " + net + "건 · 서버 전송 0바이트", "ok");
      };
    }
    if (q("mkToAnalyzer")) {
      q("mkToAnalyzer").onclick = function () { sendToAnalyzer(res); };
    }
    q("mkDlMap").onclick = function () {
      download("매핑표_LOCAL_ONLY.csv", buildMappingCSV(res.mapping), "text/csv;charset=utf-8");
    };
    q("mkCopy").onclick = function () {
      var txt = (q("mkPrompt") && q("mkPrompt").textContent) || res.prompt;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(function () { setStatus("AI용 안전 프롬프트를 복사했습니다. 클라우드 AI에 붙여넣으세요.", "ok"); },
          function () { fallbackCopy(txt); });
      } else fallbackCopy(txt);
    };
    announce();
  }

  /* ── 무전송 직결: #masker → #analyzer ─────────────────────────────── */
  function transferChoice() {
    var el = document.querySelector('#mkToAnalyzerBox input[name="mkToWhich"]:checked');
    return el ? el.value : "masked";
  }

  function sendToAnalyzer(res) {
    var api = window.KOFIU_ANALYZER;
    if (!api || !api.analyzeAoa) {
      setStatus("분석기 모듈을 찾지 못했습니다 — /harness/#analyzer 에서 다시 시도하세요.", "warn");
      return;
    }
    var which = transferChoice();
    var sheets = res.sheets || [{ name: "Sheet1", header: res.header, rows: res.rows, sourceRows: res.sourceRows }];
    var base = res.name.replace(/\.[^.]+$/, "");
    var payload = sheets.map(function (s, i) {
      var body = which === "raw" ? (s.sourceRows || res.sourceRows) : s.rows;
      return {
        name: sheets.length > 1 ? base + "·" + s.name : res.name,
        rows: [s.header].concat(body)
      };
    });
    var before = performance.getEntriesByType("resource").length;
    var t0 = performance.now();
    var out = api.analyzeAoa(payload, { source: "masker", which: which });
    var net = Math.max(0, performance.getEntriesByType("resource").length - before);
    var ms = Math.round(performance.now() - t0);
    setStatus("분석기로 넘겼습니다 · " + out.tx + "건 · 경보 " + out.alerts + "건 · " + ms +
      "ms · 실행 중 네트워크 요청 " + net + "건 · 서버 전송 0바이트", "ok");
    var sec = document.getElementById("analyzer");
    if (sec) {
      if (location.hash !== "#analyzer") {
        try { history.replaceState(null, "", "#analyzer"); } catch (e) { /* 무시 */ }
      }
      sec.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  /* ── 1초 시연: 내장 표본 표를 그대로 받아 마스킹까지 실행 ────────────────
   * demo-panel.js 가 [샘플 불러오기] 한 번으로 분석과 마스킹을 함께 돌린다.
   * 파일 선택·드래그 없이 header+rows 를 메모리에서 읽으므로 네트워크 요청은 0건이다. */
  function loadTableForMasking(header, rows, name) {
    if (!header || !rows || !rows.length) return null;
    var label = name || "시연샘플.csv";
    var t = loadTableFromRows([header].concat(rows), label);
    acceptInput({ kind: "table", name: label, table: t, size: 0 });
    runMasking();
    if (!state.result) return null;
    setStatus("내장 표본 " + rows.length + "행을 0바이트로 마스킹했습니다 · " + state.result.total +
      "건 · " + (state.result.ms || 0) + "ms · 서버 전송 0바이트 — 분석기와 같은 표본입니다.", "ok");
    return { total: state.result.total, ms: state.result.ms || 0, rows: rows.length,
             counts: state.result.counts };
  }

  /* ── 무전송 직결: #analyzer(STR 초안) → #masker ────────────────────── */
  function loadTextForMasking(text, name, names) {
    if (!text || !String(text).trim()) return false;
    var label = name || "STR초안.md";
    q("mkPaste").value = text;
    acceptInput({ kind: "text", name: label, text: text, names: names || [] });
    runMasking();
    if (state.result) {
      setStatus(state.result.total
        ? "분석기 STR 초안을 0바이트로 마스킹했습니다 · " + state.result.total + "건 · " +
          (state.result.ms || 0) + "ms · 서버 전송 0바이트 — 이 초안을 그대로 클라우드 AI에 보내도 됩니다."
        : "이 초안에는 원문 개인정보(성명·계좌 등)가 없습니다 — 그대로 클라우드 AI에 보내도 됩니다.", "ok");
    }
    var sec = document.getElementById("masker");
    if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
    return true;
  }

  function fallbackCopy(txt) {
    var ta = document.createElement("textarea");
    ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); setStatus("AI용 안전 프롬프트를 복사했습니다.", "ok"); }
    catch (e) { setStatus("복사가 차단되었습니다. 프롬프트 미리보기를 직접 선택해 복사하세요.", "warn"); }
    ta.remove();
  }

  /* ── 3단계: AI 답변 복호화(역복원) 화면 ─────────────────────────────── */
  function setUmStatus(msg, tone) {
    var el = q("mkUmStatus");
    if (!el) return;
    el.textContent = msg;
    el.className = "mk-status" + (tone ? " " + tone : "");
  }

  function setUnmaskMapping(mapping, note) {
    state.umMapping = mapping || [];
    var el = q("mkUmMap");
    if (!el) return;
    if (!state.umMapping.length) {
      el.innerHTML = "1·2단계를 실행하면 이 브라우저의 매핑표가 여기에 잡힙니다. 이미 받아 둔 <code>매핑표_LOCAL_ONLY.csv</code>·<code>.json</code>을 올려도 됩니다.";
      el.classList.remove("on");
      return;
    }
    var byType = {};
    state.umMapping.forEach(function (r) { byType[r.typ] = (byType[r.typ] || 0) + 1; });
    var parts = TYPE_ORDER.filter(function (t) { return byType[t]; })
      .map(function (t) { return TYPE_LABELS[t] + " " + byType[t]; });
    Object.keys(byType).forEach(function (t) {
      if (TYPE_LABELS[t]) return;
      parts.push((t || "표시") + " " + byType[t]);
    });
    el.innerHTML = "<b>" + state.umMapping.length + "건</b> · " + parts.join(" · ") +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      "<span>이 브라우저 메모리에만 · 서버 전송 0바이트" + (note ? " · " + esc(note) : "") + "</span>";
    el.classList.add("on");
  }

  function exampleAnswer(mapping) {
    var by = function (typ) { return (mapping || []).filter(function (r) { return r.typ === typ; }); };
    var names = by("name"), accts = by("acct"), emails = by("email"), phones = by("phone");
    var n1 = names[0] || null;
    var n2 = names[1] || names[0] || null;
    var a1 = accts[0] || null;
    var e1 = emails[0] || null;
    var p1 = phones[0] || null;
    var lines = [
      "# 자금 흐름 분석 보고서 — 클라우드 AI 답변(예시)",
      "",
      "> 마스킹된 표를 클라우드 AI에 넣으면 대개 이런 글이 돌아옵니다. 원문은 하나도 없습니다.",
      "",
      "## 1. 요약",
    ];
    if (n1 && a1) {
      lines.push("- **" + n1.shown + "**의 계좌 **" + a1.shown + "**에서 09:40~09:43 사이 900,000원이 두 번 인출되었습니다. 같은 시간대 분할 인출 후보입니다.");
    } else if (n1) {
      lines.push("- **" + n1.shown + "**의 거래가 반복되었습니다.");
    }
    if (n2) lines.push("- 같은 날 " + n2.shown + " 계좌로 4,800,000원이 입금되었습니다.");
    if (e1) lines.push("- 연락처로 " + e1.shown + " 이 표에 있습니다.");
    if (p1) lines.push("- " + p1.shown + " 로 확인 연락을 권합니다.");
    lines.push("", "## 2. 표에서 본 흐름", "", "| 시각 | 가명 | 금액 | 판단 |", "|---|---|---|---|");
    if (n1) lines.push("| 09:40 | " + n1.shown + " | 900,000 | 분할 인출 후보 |");
    if (n2) lines.push("| 14:02 | " + n2.shown + " | 1,850,000 | 간편송금 경유 |");
    lines.push("", "## 3. 확인이 필요한 것");
    if (n1 && a1) lines.push("- " + n1.code + " 와 " + a1.code + " 는 같은 흐름으로 묶입니다.");
    lines.push("- #99 코드는 표에 없어 확인하지 못했습니다.");
    return lines.join("\n");
  }

  function renderUnmaskResult(res, ms, net) {
    var parts = ['<div class="mk-kpi total"><b>' + res.restored + "</b><span>복원 건수</span></div>"];
    parts.push('<div class="mk-kpi' + (res.unmatched.length ? "" : " zero") + '"><b>' + res.unmatched.length + "</b><span>미매칭 코드</span></div>");
    parts.push('<div class="mk-kpi' + (res.traces ? "" : " zero") + '"><b>' + res.traces + "</b><span>남은 흔적</span></div>");
    parts.push('<div class="mk-kpi ghost"><b>' + state.umMapping.length + "</b><span>매핑표 항목</span></div>");
    q("mkUmKpis").innerHTML = parts.join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    q("mkUmOut").textContent = res.text;
    q("mkUmCopy").disabled = !res.text;
    q("mkUmDownload").disabled = !res.text;
    var by = Object.keys(res.counts).filter(function (k) { return res.counts[k]; })
      .map(function (k) { return (TYPE_LABELS[k] || k) + " " + res.counts[k]; }).join(" · ");
    var msg = "복원 " + res.restored + "건" + (by ? " (" + by + ")" : "") + " · " + ms + "ms · 실행 중 네트워크 요청 " +
      net + "건 · 서버 전송 0바이트";
    if (res.unmatched.length) msg += " · 미매칭 코드 " + res.unmatched.slice(0, 4).join(" ");
    setUmStatus(msg, res.restored ? "ok" : "warn");
  }

  function runUnmask() {
    if (!state.umMapping.length) {
      setUmStatus("먼저 1·2단계로 매핑표를 만들거나, 받아 둔 매핑표 CSV·JSON을 올려 주세요.", "warn");
      return;
    }
    var text = q("mkUmPaste").value;
    if (!text.trim()) {
      setUmStatus("복원할 AI 답변을 붙여넣으세요. ‘예시 AI 답변 불러오기’로 1클릭 시연도 됩니다.", "warn");
      return;
    }
    var before = performance.getEntriesByType("resource").length;
    var t0 = performance.now();
    try {
      var un = buildUnmasker(state.umMapping, { shapes: q("mkUmShapes").checked });
      var res = unmaskText(text, un);
      var net = Math.max(0, performance.getEntriesByType("resource").length - before);
      state.umText = res.text;
      renderUnmaskResult(res, Math.round(performance.now() - t0), net);
    } catch (err) {
      setUmStatus("복원에 실패했습니다: " + err.message, "warn");
    }
  }

  function loadExampleAnswer() {
    if (!state.umMapping.length) {
      if (!state.input) {
        var t = loadTableFromRows([SAMPLE.header].concat(SAMPLE.rows), SAMPLE.name);
        acceptInput({ kind: "table", name: SAMPLE.name, table: t, size: 0 });
        runMasking();
      } else if (!state.result) {
        runMasking();
      }
    }
    if (!state.umMapping.length) {
      setUmStatus("매핑표를 만들지 못했습니다. 마스킹 규칙을 확인한 뒤 ‘마스킹 실행’을 눌러 주세요.", "warn");
      return;
    }
    q("mkUmPaste").value = exampleAnswer(state.umMapping);
    setUmStatus("예시 AI 답변을 채웠습니다. ‘0바이트로 원문 복원’을 누르면 원문으로 되돌립니다.", "ok");
  }

  function loadMappingFile(f) {
    var reader = new FileReader();
    reader.onerror = function () { setUmStatus("매핑표를 읽지 못했습니다.", "warn"); };
    reader.onload = function () {
      try {
        var rows = parseMappingFile(f.name, String(reader.result || ""));
        if (!rows.length) { setUmStatus("매핑표 형식이 아닙니다(‘가명코드’ 열 또는 rows 배열 필요).", "warn"); return; }
        setUnmaskMapping(rows, "올린 파일: " + f.name);
        setUmStatus("매핑표 " + rows.length + "건을 이 브라우저 메모리에 올렸습니다 — 서버로 보내지 않았습니다.", "ok");
      } catch (err) { setUmStatus("매핑표 해석 실패: " + err.message, "warn"); }
    };
    reader.readAsText(f, "utf-8");
  }

  function init() {
    var drop = q("mkDrop"), file = q("mkFile");
    if (!drop) return;
    drop.addEventListener("click", function (e) { if (e.target.tagName !== "BUTTON") file.click(); });
    drop.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); file.click(); } });
    ["dragenter", "dragover"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("over"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("over"); });
    });
    drop.addEventListener("drop", function (e) {
      var f = e.dataTransfer.files && e.dataTransfer.files[0];
      if (f) handleFile(f);
    });
    file.addEventListener("change", function () { if (file.files[0]) handleFile(file.files[0]); });
    q("mkPick").addEventListener("click", function (e) { e.stopPropagation(); file.click(); });
    q("mkSample").addEventListener("click", function (e) {
      e.stopPropagation();
      var t = loadTableFromRows([SAMPLE.header].concat(SAMPLE.rows), SAMPLE.name);
      acceptInput({ kind: "table", name: SAMPLE.name, table: t, size: 0 });
      setStatus("가상 민감정보 샘플을 불러왔습니다 — 실제 개인정보 0건. ‘마스킹 실행’을 누르세요.", "ok");
    });
    q("mkRun").addEventListener("click", runMasking);
    q("mkReset").addEventListener("click", function () {
      state.input = null; state.result = null;
      q("mkFileMeta").classList.remove("on"); q("mkFileMeta").innerHTML = "";
      q("mkRun").disabled = true; q("mkPaste").value = ""; file.value = "";
      renderEmpty(); setStatus("초기화했습니다. 파일은 이미 메모리에서 사라졌습니다.", "");
      setUnmaskMapping([]); state.umText = "";
      if (q("mkUmPaste")) q("mkUmPaste").value = "";
      if (q("mkUmOut")) q("mkUmOut").textContent = "AI 답변을 넣고 ‘0바이트로 원문 복원’을 누르면 원문으로 되돌린 보고서가 여기에 나옵니다.";
      if (q("mkUmKpis")) q("mkUmKpis").innerHTML = '<div class="mk-kpi ghost"><b>—</b><span>복원 건수</span></div>';
      if (q("mkUmCopy")) q("mkUmCopy").disabled = true;
      if (q("mkUmDownload")) q("mkUmDownload").disabled = true;
    });
    q("mkPasteRun").addEventListener("click", function () {
      var text = q("mkPaste").value;
      if (!text.trim()) { setStatus("붙여넣은 내용이 없습니다.", "warn"); return; }
      acceptInput({ kind: "text", name: "붙여넣은_텍스트.txt", text: text });
    });
    q("mkConsistent").addEventListener("change", function () {
      if (state.input) setStatus("설정이 바뀌었습니다. ‘마스킹 실행’을 다시 누르세요.", "");
    });
    if (q("mkUmRun")) {
      q("mkUmRun").addEventListener("click", runUnmask);
      q("mkUmExample").addEventListener("click", loadExampleAnswer);
      q("mkUmPickMap").addEventListener("click", function () { q("mkUmMapFile").click(); });
      q("mkUmMapFile").addEventListener("change", function (e) {
        var f = e.target.files && e.target.files[0];
        if (f) loadMappingFile(f);
        e.target.value = "";
      });
      q("mkUmCopy").addEventListener("click", function () {
        if (!state.umText) return;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(state.umText).then(function () {
            setUmStatus("복원된 보고서를 복사했습니다. 이 PC 밖으로 내보내지 마세요.", "ok");
          }, function () { fallbackCopy(state.umText); setUmStatus("복원된 보고서를 복사했습니다.", "ok"); });
        } else { fallbackCopy(state.umText); setUmStatus("복원된 보고서를 복사했습니다.", "ok"); }
      });
      q("mkUmDownload").addEventListener("click", function () {
        if (state.umText) download("AI답변_복원.md", state.umText, "text/markdown;charset=utf-8");
      });
    }
    /* 실무 프롬프트 틀 — 이 페이지 안에서 바로 조립·복사 */
    (function buildTplChips() {
      var box = q("mkTplChips");
      if (!box) return;
      var PD = window.KOFIU_PROMPTS;
      if (!PD || !PD.maskerPick || !PD.maskerPick.length) {
        if (q("mkTplBox")) q("mkTplBox").style.display = "none";
        return;
      }
      var html = '<button type="button" data-tpl="">기본 (자금흐름)</button>';
      PD.maskerPick.forEach(function (p) {
        html += '<button type="button" data-tpl="' + p.id + '">' + p.label + "</button>";
      });
      box.innerHTML = html;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      box.addEventListener("click", function (e) {
        var b = e.target && e.target.closest ? e.target.closest("button[data-tpl]") : null;
        if (!b) return;
        if (!state.result) {
          setStatus("먼저 마스킹을 실행하세요 — 그 다음 틀을 고르면 완성 프롬프트가 만들어집니다.", "warn");
          return;
        }
        applyTemplate(b.getAttribute("data-tpl"));
      });
    })();
    var toPrompts = q("mkToPrompts");
    if (toPrompts) toPrompts.addEventListener("click", function () {
      if (!state.result || !state.tplId) return;
      var where = savePrefill(state.tplId);
      if (!where) {
        setStatus("자료가 커서 브라우저 저장소에 넣지 못했습니다 — 위 완성 프롬프트를 그대로 복사해 쓰세요.", "warn");
        return;
      }
      setStatus("프롬프트 빌더로 넘깁니다 — 슬롯 ③에 마스킹 자료가 자동으로 들어갑니다(네트워크 0건).", "ok");
      location.href = promptsUrl(state.tplId);
    });
    document.querySelectorAll("#mkRules input").forEach(function (el) {
      el.addEventListener("change", function () {
        el.closest("label").classList.toggle("on", el.checked);
        if (state.input) setStatus("규칙이 바뀌었습니다. ‘마스킹 실행’을 다시 누르세요.", "");
      });
    });
    renderEmpty();
  }

  function handleFile(f) {
    if (f.size > 30 * 1024 * 1024) { setStatus("30MB 이하 파일을 권장합니다(브라우저 메모리).", "warn"); return; }
    setStatus("파일을 읽는 중… (서버로 보내지 않습니다)", "");
    readFile(f).then(acceptInput).catch(function (err) { setStatus("읽기 실패: " + err.message, "warn"); });
  }

  window.KOFIU_MASKER = {
    Masker: Masker, maskTable: maskTable, maskSheets: maskSheets, maskLines: maskLines, SAMPLE: SAMPLE,
    TYPE_LABELS: TYPE_LABELS, TYPE_ORDER: TYPE_ORDER, buildPrompt: buildPrompt,
    toCSV: toCSV, buildMappingCSV: buildMappingCSV, colKind: colKind, shapeName: shapeName,
    shapeAcct: shapeAcct, shapeEmail: shapeEmail, personLike: personLike,
    buildUnmasker: buildUnmasker, unmaskText: unmaskText, parseMappingFile: parseMappingFile,
    exampleAnswer: exampleAnswer, workbookBytes: workbookBytes,
    loadTextForMasking: loadTextForMasking, loadTableForMasking: loadTableForMasking,
    sendToAnalyzer: sendToAnalyzer,
    state: function () { return state; }
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
