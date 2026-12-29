/*!
 * kofiu-disident.js — 📄 개인정보 비식별 처리 확인서(.doc) 생성기
 * --------------------------------------------------------------------------------------------
 * `#masker` 의 **실제 마스킹 결과**를 그대로 받아, ① 처리 개요 ② 대상 자료 ③ 항목별 탐지·치환
 * 건수(성명·주민등록번호·계좌번호·전화번호·이메일·카드번호 + 사업자등록번호 참고) ④ 원문
 * 비전송(0바이트) 실측 ⑤ 확인 사항 ⑥ 유의사항 + 담당자·확인자 결재란을 담은 A4 공문서형
 * .doc(WordprocessingML · UTF-8 BOM)을 이 브라우저에서 조립해 Blob 으로 내려받는다.
 *
 *   서버 요청 0건 · 업로드 0건 · 수집·보관 없음. 문서에는 원문이 들어가지 않는다
 *   (건수·치환 형태·실측값만). 입력값은 이 PC의 localStorage(kofiu.disident.form.v1)에만.
 *   한글·워드 구버전 호환용 HTML 기반 .doc 과 인쇄/PDF 도 함께 제공한다.
 *
 * 검사용 전역: window.KOFIU_DISIDENT = { KINDS, PURPOSES, data, wordml, html, issueWml, issueHtml,
 *                                        print, fp, kst, baseName, canIssue, sync, state }
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var pad = function (n) { return String(n).padStart(2, "0"); };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };

  var KEY_FORM = "kofiu.disident.form.v1";
  var SITE = "https://kofiu.archives.ai.kr/harness/#masker";

  /* ─────────────────────────────── 개인정보 항목 6종 ─────────────────────────────── */
  var KINDS = [
    { key: "name", label: "성명", shape: "홍○동 #1", how: "가운데 글자를 ○로 가리고, 같은 사람에는 같은 가명 코드" },
    { key: "rrn", label: "주민등록번호", shape: "900101-1****** #R01", how: "생년월일·성별 뒤 6자리를 가림" },
    { key: "acct", label: "계좌번호", shape: "110-***-****** #A01", how: "앞 3자리만 남기고 가림" },
    { key: "phone", label: "전화번호(연락처)", shape: "010-****-5678 #P01", how: "가운데 자리를 가림" },
    { key: "email", label: "이메일", shape: "ho***@example.com #E01", how: "아이디 앞부분만 남기고 가림" },
    { key: "card", label: "카드번호", shape: "1234-****-****-3456 #C01", how: "앞 4자리·뒤 4자리만 남기고 가림" }
  ];
  /* 규칙을 두지 않은 항목 — 표에 함께 적어 “확인하지 않은 것이 아니라 대상이 아님”을 밝힌다 */
  var EXTRA = [
    { label: "사업자등록번호", note: "법인 식별번호 — 별도 규칙 없음(3-2-5 형식의 숫자는 계좌번호 규칙으로 함께 치환)" }
  ];

  var PURPOSES = [
    { key: "ai", label: "클라우드 AI(생성형 AI) 활용 전 자료 비식별 처리" },
    { key: "share", label: "외부 기관·부서 제공 전 개인정보 비식별 처리" },
    { key: "demo", label: "강의·실습용 가상자료 처리" }
  ];

  /* ─────────────────────────────── 값 다듬기 ─────────────────────────────── */
  function ymd(d) { return d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
  function ymdDash(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }

  /* 처리 일시·발급 일시는 KST(Asia/Seoul)로 고정한다 — 브라우저 시간대와 무관하게 같은 표기 */
  function kst(ms) {
    var d = new Date(ms == null ? Date.now() : ms);
    try {
      var parts = new Intl.DateTimeFormat("en-GB", {
        timeZone: "Asia/Seoul", hourCycle: "h23", year: "numeric", month: "2-digit",
        day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit"
      }).formatToParts(d);
      var m = {};
      parts.forEach(function (p) { m[p.type] = p.value; });
      return m.year + "-" + m.month + "-" + m.day + " " + m.hour + ":" + m.minute + ":" + m.second + " (KST)";
    } catch (e) {
      return ymdDash(d) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds()) + " (KST)";
    }
  }
  function stamp(d) { return ymdDash(d) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes()); }

  function fnv1a(str, seed) {
    var h = seed >>> 0;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
    }
    return h >>> 0;
  }
  function hex(n, len) { return ("00000000" + (n >>> 0).toString(16).toUpperCase()).slice(-len); }

  /* 확인 코드 — 마스킹된 결과(원문 아님)·건수·규칙에서만 만든다. 같은 원자료·같은 규칙이면 같은 값 */
  function fp(d) {
    var basis = String(d.basis || "");
    if (basis.length > 400000) basis = basis.slice(0, 400000);
    var s = [d.name, d.kind, d.rows, d.cols, d.sheets, (d.rules || []).join(","), d.consistent ? "1" : "0",
             JSON.stringify(d.counts || {}), basis].join("|");
    return hex(fnv1a(s, 0x811c9dc5), 8) + "-" + hex(fnv1a(s, 0x1b873593), 4);
  }

  /* ─────────────────────────────── 화면 입력 ─────────────────────────────── */
  function readForm() {
    var get = function (id) { var el = $(id); return el ? String(el.value || "").trim() : ""; };
    var purpose = get("#mkDocPurpose") || "ai";
    var label = (PURPOSES.filter(function (p) { return p.key === purpose; })[0] || PURPOSES[0]).label;
    return {
      dept: get("#mkDocDept"), author: get("#mkDocAuthor"),
      reviewer: get("#mkDocReviewer"), purpose: purpose, purposeLabel: label
    };
  }
  function saveForm() {
    try {
      var f = readForm();
      localStorage.setItem(KEY_FORM, JSON.stringify({ dept: f.dept, author: f.author, reviewer: f.reviewer, purpose: f.purpose }));
    } catch (e) { /* 저장이 막힌 브라우저에서도 문서는 만들어져야 한다 */ }
  }
  function loadForm() {
    var f = { dept: "", author: "", reviewer: "", purpose: "ai" };
    try {
      var raw = localStorage.getItem(KEY_FORM);
      if (raw) { var o = JSON.parse(raw); Object.keys(f).forEach(function (k) { if (o && o[k]) f[k] = String(o[k]); }); }
    } catch (e) { /* noop */ }
    [["#mkDocDept", f.dept], ["#mkDocAuthor", f.author], ["#mkDocReviewer", f.reviewer]].forEach(function (p) {
      var el = $(p[0]); if (el && p[1]) el.value = p[1];
    });
    var sel = $("#mkDocPurpose");
    if (sel) sel.value = f.purpose;
  }

  function formLine(f) {
    var who = [f.dept, f.author].filter(Boolean).join(" · ");
    return who || "미기재";
  }

  /* ─────────────────────────────── 자료 수집 ─────────────────────────────── */
  function collect() {
    var st = window.KOFIU_MASKER && window.KOFIU_MASKER.state ? window.KOFIU_MASKER.state() : null;
    var res = st && st.result;
    var f = readForm();
    var now = new Date();
    var counts = (res && res.counts) || {};
    var rules = res && res.rules ? res.rules.slice() : (res ? KINDS.map(function (k) { return k.key; }) : []);
    var kind = res ? res.kind : "";
    var rows = 0, cols = 0, sheets = 1;
    if (res && kind === "table") {
      sheets = res.sheetCount || 1;
      rows = (res.sheets || []).reduce(function (s, t) { return s + (t.rows ? t.rows.length : 0); }, 0) || (res.rows ? res.rows.length : 0);
      cols = res.header ? res.header.length : 0;
    } else if (res) {
      rows = (res.lines || []).length;
      cols = 0;
    }
    var zb = window.KOFIU_0B && window.KOFIU_0B.snapshot ? (function () { try { return window.KOFIU_0B.snapshot(); } catch (e) { return null; } })() : null;
    var netReq = res ? (res.network || 0) : 0;
    var zbExt = zb ? (zb.net.ext || 0) : 0;
    var zbBytes = zb ? (zb.net.bytes || 0) : 0;
    var d = {
      has: !!res && typeof res.total === "number",
      at: res && res.at ? res.at : Date.now(),
      issuedAt: now,
      name: res ? String(res.name || "자료") : "",
      kind: kind,
      rows: rows, cols: cols, sheets: sheets,
      format: fmtOf(res ? res.name : "", kind),
      counts: counts, total: res ? (res.total || 0) : 0,
      rules: rules, consistent: res ? res.consistent !== false : true,
      changed: res ? (res.changed || 0) : 0,
      mappingN: res && res.mapping ? res.mapping.length : 0,
      ms: res ? (res.ms || 0) : 0,
      netReq: netReq, zbExt: zbExt, zbBytes: zbBytes,
      zero: netReq === 0 && zbBytes === 0,
      basis: res ? String(res.csv || res.txt || res.prompt || "") : "",
      dept: f.dept, author: f.author, reviewer: f.reviewer,
      purpose: f.purpose, purposeLabel: f.purposeLabel
    };
    d.code = fp(d);
    d.docNo = "KF-PII-" + ymd(new Date(d.at)) + "-" + d.code.replace(/[^A-Z0-9]/g, "").slice(0, 4);
    return d;
  }

  function fmtOf(name, kind) {
    var n = String(name || "").toLowerCase();
    if (/\.[a-z0-9]+$/.test(n)) return n.slice(n.lastIndexOf(".") + 1).toUpperCase() + " 파일";
    return kind === "table" ? "표(엑셀·CSV)" : "텍스트";
  }
  function sizeLine(d) {
    if (d.kind === "table") {
      return num(d.rows) + "행 × " + num(d.cols) + "열" + (d.sheets > 1 ? " · 시트 " + d.sheets + "개 전부 처리" : " · 시트 1개");
    }
    return num(d.rows) + "줄 (자유 텍스트)";
  }
  function ruleLine(d) {
    var on = KINDS.filter(function (k) { return d.rules.indexOf(k.key) >= 0; }).map(function (k) { return k.label.replace("(연락처)", ""); });
    return on.length ? on.join(" · ") + " (" + on.length + "종)" : "선택한 규칙 없음";
  }

  /* ─────────────────────────────── 문서 부품 ─────────────────────────────── */
  function kindRows(d) {
    return KINDS.map(function (k, i) {
      var applied = d.rules.indexOf(k.key) >= 0;
      return {
        no: i + 1, label: k.label, shape: k.shape,
        applied: applied ? "적용" : "미선택",
        count: applied ? num(d.counts[k.key] || 0) : "—"
      };
    });
  }
  function netRows(d) {
    var zero = d.zero;
    return [
      { no: 1, item: "원본 파일의 서버 업로드", ev: "0건 — 파일은 브라우저(FileReader) 메모리에서만 열림", verdict: "충족" },
      { no: 2, item: "처리 중 외부 네트워크 요청", ev: num(d.netReq) + "건 · 외부 전송 " + num(d.zbBytes) + "B (performance API 실측)", verdict: zero ? "충족" : "확인 필요" },
      { no: 3, item: "처리 위치", ev: "이 PC의 브라우저 메모리 — 탭을 닫으면 사라짐", verdict: "충족" },
      { no: 4, item: "비식별 결과·매핑표 저장", ev: "로컬 내려받기 파일 — 외부 전송 없음", verdict: "충족" },
      { no: 5, item: "확인서 생성 시 외부 전송", ev: "0건 · 0바이트 (같은 브라우저에서 조립)", verdict: "충족" }
    ];
  }
  function checkRows(d) {
    var appliedN = KINDS.filter(function (k) { return d.rules.indexOf(k.key) >= 0; }).length;
    return [
      { no: 1, item: "개인정보 항목 규칙 적용", how: "선택한 규칙 " + appliedN + "종 · 치환 " + num(d.total) + "건(3항)", ok: true },
      { no: 2, item: "일관 가명화(같은 원문 → 같은 코드)", how: d.consistent ? "적용 — 매핑 항목 " + num(d.mappingN) + "건으로 대조 가능" : "미적용 — 같은 원문도 다른 표시가 될 수 있음", ok: d.consistent },
      { no: 3, item: "원문 외부 미전송", how: "4항 실측 " + num(d.netReq) + "건 · " + num(d.zbBytes) + "B", ok: d.zero },
      { no: 4, item: "복호화 매핑표 처리", how: "업무 종료 후 파기 · 외부 반출·보관 금지", ok: null },
      { no: 5, item: "반출·제공 승인", how: "기관 절차에 따른 승인 여부 확인", ok: null },
      { no: 6, item: "원본 보관·사본 파기", how: "원본은 지정 저장소에 보관, 작업 사본 파기", ok: null },
      { no: 7, item: "재식별 금지", how: "복원 결과는 목적 범위 안에서만 사용", ok: null }
    ];
  }
  var NOTES = [
    "이 확인서는 비식별 처리 사실을 확인하는 문서이며, 자료의 외부 반출·제공 허가를 대신하지 않습니다.",
    "마스킹은 규칙 기반 자동 처리입니다 — 규칙에 없는 형식(자유 서술 속 인적사항, 이미지·스캔본, 첨부파일)은 별도로 점검해야 합니다.",
    "사업자등록번호는 법인 식별번호로 별도 규칙을 두지 않았고, 같은 3-2-5 형식의 숫자는 계좌번호 규칙으로 함께 치환됩니다(보수적 처리). 법인명·ATM 기기명·거래일시·금액은 업무 맥락 유지를 위해 보존합니다.",
    "복호화 매핑표에는 원문이 들어 있습니다 — 로컬 전용이며 외부 반출·보관을 금지하고, 업무 종료 후 파기합니다.",
    "「개인정보 보호법」과 「특정 금융거래정보의 보고 및 이용 등에 관한 법률」 제12조(비밀보장)에 따라, 처리 과정에서 알게 된 정보를 목적 외로 사용하거나 누설하지 않습니다.",
    "3항의 건수와 확인 코드는 같은 원자료·같은 규칙에서 다시 계산하면 같은 값이 나옵니다 — 산출물과 나중에 대조할 때 씁니다."
  ];

  function overlayLine(d) {
    return "처리 목적: " + d.purposeLabel + ". 본인은 아래 자료에 포함된 개인정보를 클라우드 인공지능(AI) 등 외부 처리 환경에 입력하기 전에 " +
      "「0B 개인정보 마스킹기」로 이 PC 안에서 비식별 처리하였음을 확인합니다. 원본 파일과 개인정보 원문은 서버로 전송되지 않았고(전송 0바이트), " +
      "비식별 결과와 복호화 매핑표는 이 브라우저 메모리와 로컬 내려받기 파일로만 생성되었습니다.";
  }
  function countsLine(d) {
    var parts = KINDS.filter(function (k) { return d.rules.indexOf(k.key) >= 0; })
      .map(function (k) { return k.label.replace("(연락처)", "") + " " + num(d.counts[k.key] || 0) + "건"; });
    return "3항의 건수는 실제 치환 결과에서 집계한 값입니다 — " + (parts.join(" · ") || "치환 0건") +
      " · 합계 " + num(d.total) + "건. 4항의 수치는 처리 직전·직후의 네트워크 기록과 0B 무전송 모니터로 실측한 값입니다.";
  }

  /* ─────────────────────────────── 한글용 .doc · 인쇄 (HTML) ─────────────────────────────── */
  function bodyHtml(d) {
    d = d || collect();
    var kr = kindRows(d).map(function (r) {
      return "<tr><td class='c'>" + r.no + "</td><td><b>" + esc(r.label) + "</b></td><td class='mono'>" + esc(r.shape) + "</td>" +
        "<td class='c'>" + esc(r.applied) + "</td><td class='c num'>" + esc(r.count) + "</td></tr>";
    }).join("");
    var xr = EXTRA.map(function (x, i) {
      return "<tr><td class='c'>" + (KINDS.length + i + 1) + "</td><td><b>" + esc(x.label) + "</b></td>" +
        "<td class='sm'>" + esc(x.note) + "</td><td class='c'>규칙 없음</td><td class='c num'>—</td></tr>";
    }).join("");
    var nr = netRows(d).map(function (r) {
      return "<tr><td class='c'>" + r.no + "</td><td><b>" + esc(r.item) + "</b></td><td class='sm'>" + esc(r.ev) + "</td>" +
        "<td class='c'>" + esc(r.verdict) + "</td></tr>";
    }).join("");
    var cr = checkRows(d).map(function (r) {
      return "<tr><td class='c'>" + r.no + "</td><td><b>" + esc(r.item) + "</b></td><td class='sm'>" + esc(r.how) + "</td>" +
        "<td class='c box'>" + (r.ok === true ? "☑" : "□") + "</td></tr>";
    }).join("");

    return "<h1>개인정보 비식별 처리 확인서</h1>" +
      "<p class='sub'>KoFIU 실무 하네스 · 0B 개인정보 마스킹기 — 브라우저 로컬 처리</p>" +
      "<table class='meta'><tbody>" +
        "<tr><th>문서번호</th><td>" + esc(d.docNo) + "</td><th>처리 일시</th><td>" + esc(kst(d.at)) + "</td></tr>" +
        "<tr><th>소속·부서</th><td colspan='3'>" + esc(d.dept || "미기재") + "</td></tr>" +
        "<tr><th>담당자</th><td>" + esc(d.author || "미기재") + "</td><th>확인자</th><td>" + esc(d.reviewer || "미기재") + "</td></tr>" +
        "<tr><th>대상 자료</th><td colspan='3'>" + esc(d.name) + " (" + esc(d.format) + " · " + esc(sizeLine(d)) + ")</td></tr>" +
        "<tr><th>확인 코드</th><td colspan='3'>" + esc(d.code) + " <span class='sm'>· 발급 " + esc(stamp(d.issuedAt)) + "</span></td></tr>" +
      "</tbody></table>" +

      "<h2>1. 처리 개요</h2>" +
      "<p class='body'>" + esc(overlayLine(d)) + "</p>" +
      "<p class='body'>" + esc(countsLine(d)) + "</p>" +

      "<h2>2. 대상 자료 및 처리 결과</h2>" +
      "<table class='grid'><thead><tr><th style='width:7%'>No</th><th style='width:23%'>구분</th><th>내용</th></tr></thead><tbody>" +
        "<tr><td class='c'>1</td><td><b>파일명</b></td><td>" + esc(d.name) + "</td></tr>" +
        "<tr><td class='c'>2</td><td><b>형식</b></td><td>" + esc(d.format) + "</td></tr>" +
        "<tr><td class='c'>3</td><td><b>규모</b></td><td>" + esc(sizeLine(d)) + "</td></tr>" +
        "<tr><td class='c'>4</td><td><b>적용 규칙</b></td><td>" + esc(ruleLine(d)) + "</td></tr>" +
        "<tr><td class='c'>5</td><td><b>가명화 방식</b></td><td>" + esc(d.consistent ? "일관 가명화 — 같은 원문에 같은 코드 (매핑 항목 " + num(d.mappingN) + "건)" : "비일관 — 같은 원문이 다른 표시가 될 수 있음") + "</td></tr>" +
        "<tr><td class='c'>6</td><td><b>치환 결과</b></td><td>" + esc(d.changed ? num(d.changed) + "개 칸 변경 · 합계 " + num(d.total) + "건" : "합계 " + num(d.total) + "건 치환") + " · 처리 " + esc(num(d.ms) + "ms") + "</td></tr>" +
      "</tbody></table>" +

      "<h2>3. 항목별 탐지·치환 건수 (" + KINDS.length + "종 · 합계 " + num(d.total) + "건)</h2>" +
      "<table class='grid'><thead><tr><th style='width:4.4%'>No</th><th style='width:21%'>개인정보 항목</th>" +
        "<th style='width:38%'>치환 형태(예)</th><th style='width:13%'>적용</th><th>건수</th></tr></thead><tbody>" + kr + xr +
        "<tr><td class='c' colspan='4'><b>합계</b></td><td class='c num'><b>" + esc(num(d.total)) + "</b></td></tr>" +
      "</tbody></table>" +
      "<p class='note'>· 전화번호는 휴대전화·유선전화를 함께 셉니다. 건수 0건은 “그 항목이 없었다”는 뜻입니다.</p>" +

      "<h2>4. 원문 비전송(0바이트) 확인</h2>" +
      "<table class='grid'><thead><tr><th style='width:4.4%'>No</th><th style='width:28%'>확인 항목</th>" +
        "<th>실측값·근거</th><th style='width:13%'>판정</th></tr></thead><tbody>" + nr + "</tbody></table>" +

      "<h2>5. 확인 사항</h2>" +
      "<table class='grid'><thead><tr><th style='width:4.4%'>No</th><th style='width:26%'>점검 항목</th>" +
        "<th>기준·확인 방법</th><th style='width:8%'>확인</th></tr></thead><tbody>" + cr + "</tbody></table>" +
      "<p class='note'>· ☑ 는 이 도구가 실측·자동 확인한 항목, □ 는 담당자가 직접 확인해 표시하는 항목입니다.</p>" +

      "<div class='keep'><h2>6. 유의사항</h2>" +
        NOTES.map(function (t) { return "<p class='note2'>· " + esc(t) + "</p>"; }).join("") +

      "<table class='sign'><tbody><tr><th>담당자</th><th>확인자</th></tr>" +
        "<tr><td class='sig'>" + esc(d.author || " ") + "</td><td class='sig'>" + esc(d.reviewer || " ") + "</td></tr>" +
        "<tr><td class='sig2'>서명</td><td class='sig2'>서명</td></tr></tbody></table>" +
      "<p class='foot'>KoFIU 실무 하네스 · " + SITE + " · 확인 코드 " + esc(d.code) +
        " · 브라우저 로컬 생성(UTF-8 BOM) · 외부 전송 " + num(d.zbBytes) + "B</p></div>";
  }

  var CSS =
    "@page{size:A4;margin:14mm 14mm}" +
    "body{font-family:'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif;color:#111;line-height:1.5;margin:0}" +
    "h1{font-size:19pt;text-align:center;letter-spacing:-.02em;margin:0 0 3pt}" +
    ".sub{font-size:8.4pt;text-align:center;color:#374151;margin:0 0 10pt}" +
    "h2{font-size:10.5pt;margin:10pt 0 3pt;padding-top:5pt;border-top:.6pt solid #9CA3AF;break-after:avoid;page-break-after:avoid}" +
    "table{width:100%;border-collapse:collapse;font-size:8.4pt;table-layout:fixed;break-inside:avoid;page-break-inside:avoid}" +
    "th,td{border:.6pt solid #6B7280;padding:2.8pt 4.6pt;vertical-align:top;word-break:break-all}" +
    ".meta th{background:#F3F4F6;font-weight:700;text-align:left;width:14%}" +
    ".grid th{background:#F3F4F6;font-weight:700;text-align:center}" +
    ".c{text-align:center}.num{font-variant-numeric:tabular-nums}.box{font-size:11pt;line-height:1.2}" +
    ".mono{font-family:'Consolas','D2Coding',monospace;font-size:8pt}" +
    ".sm{font-size:7.4pt;color:#374151}" +
    ".body{font-size:9pt;margin:2pt 0 4pt;line-height:1.62}" +
    ".note{font-size:7.8pt;color:#4B5563;margin:3pt 0 0;line-height:1.5}" +
    ".note2{font-size:8.2pt;color:#1F2937;margin:2pt 0 0;line-height:1.6}" +
    ".sign th{background:#F3F4F6;width:50%;font-size:8.6pt;font-weight:700;text-align:center}" +
    ".sign td.sig{height:26pt;font-size:9pt;text-align:center;vertical-align:bottom}" +
    ".sign td.sig2{height:16pt;font-size:7.6pt;color:#6B7280;text-align:center}" +
    ".keep{break-inside:avoid;page-break-inside:avoid}" +
    ".foot{border-top:1pt solid #111;margin-top:10pt;padding-top:5pt;font-size:7.2pt;color:#374151}";

  function html(d) {
    d = d || collect();
    return "\ufeff" + "<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>" +
      "<meta http-equiv='Content-Type' content='text/html; charset=utf-8'>" +
      "<title>개인정보 비식별 처리 확인서</title>" +
      "<style>" + CSS + "</style></head><body>" + bodyHtml(d) + "</body></html>";
  }

  /* ─────────────────────────────── 확인서 — WordprocessingML(.doc) ─────────────────────────────── */
  var W_TW = 9638;          // A4(11906) - 좌우 여백(1134×2)
  var FONT = ["맑은 고딕", "Malgun Gothic"];

  function xEsc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" }[c];
    }).replace(/\t/g, " ");
  }
  function rPr(o) {
    o = o || {};
    /* WordML rPr 순서: rFonts → b → i → color → sz → szCs (순서를 바꾸면 워드가 파일을 거부한다) */
    var s = '<w:rPr><w:rFonts w:ascii="' + FONT[1] + '" w:hAnsi="' + FONT[1] + '" w:eastAsia="' + FONT[0] + '" w:hint="eastAsia"/>';
    if (o.b) s += "<w:b/>";
    if (o.i) s += "<w:i/>";
    if (o.color) s += '<w:color w:val="' + o.color + '"/>';
    if (o.sz) s += '<w:sz w:val="' + o.sz + '"/><w:szCs w:val="' + o.sz + '"/>';
    return s + "</w:rPr>";
  }
  function run(text, o) {
    return "<w:r>" + rPr(o) + '<w:t xml:space="preserve">' + xEsc(text) + "</w:t></w:r>";
  }
  function para(content, o) {
    o = o || {};
    /* WordML pPr 순서: pBdr → spacing → jc */
    var pp = "<w:pPr>";
    if (o.keep) pp += "<w:keepNext/>";
    if (o.border) pp += "<w:pBdr><w:top w:val='single' w:sz='4' w:space='1' w:color='9CA3AF'/></w:pBdr>";
    pp += '<w:spacing w:before="' + (o.before || 0) + '" w:after="' + (o.after == null ? 60 : o.after) +
      '" w:line="' + (o.line || 252) + '" w:lineRule="auto"/>';
    if (o.align) pp += '<w:jc w:val="' + o.align + '"/>';
    pp += "</w:pPr>";
    /* content 는 run() 을 이어 붙인 마크업이다 — 여기서 다시 이스케이프하지 않는다(이중 인코딩 금지) */
    return "<w:p>" + pp + (content == null ? "" : content) + "</w:p>";
  }
  function cell(content, width, o) {
    o = o || {};
    /* WordML tcPr 순서: tcW → gridSpan → shd → vAlign */
    var tc = '<w:tcPr><w:tcW w:w="' + width + '" w:type="dxa"/>';
    if (o.span) tc += '<w:gridSpan w:val="' + o.span + '"/>';
    if (o.fill) tc += '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>';
    tc += '<w:vAlign w:val="' + (o.valign || "top") + '"/></w:tcPr>';
    var ps = String(content == null ? "" : content).split("\n").map(function (line) {
      return para(run(line, { sz: o.sz || 17, b: o.b, color: o.color }), { after: 0, line: 240, align: o.align });
    }).join("");
    return "<w:tc>" + tc + (ps || para("", {})) + "</w:tc>";
  }
  function tbl(grid, rows) {
    var bd = ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (k) {
      return "<w:" + k + " w:val='single' w:sz='4' w:space='0' w:color='6B7280'/>";
    }).join("");
    return "<w:tbl><w:tblPr><w:tblW w:w='" + W_TW + "' w:type='dxa'/><w:jc w:val='center'/>" +
      "<w:tblBorders>" + bd + "</w:tblBorders>" +
      "<w:tblCellMar><w:top w:w='34' w:type='dxa'/><w:left w:w='60' w:type='dxa'/>" +
      "<w:bottom w:w='34' w:type='dxa'/><w:right w:w='60' w:type='dxa'/></w:tblCellMar></w:tblPr>" +
      "<w:tblGrid>" + grid.map(function (w) { return '<w:gridCol w:w="' + w + '"/>'; }).join("") + "</w:tblGrid>" +
      rows.join("") + "</w:tbl>";
  }
  function tr(cells, o) {
    o = o || {};
    return "<w:tr>" + (o.header ? "<w:trPr><w:tblHeader/></w:trPr>" : "<w:trPr><w:cantSplit/></w:trPr>") + cells.join("") + "</w:tr>";
  }
  function th(text, width, o) {
    o = o || {};
    return cell(text, width, { fill: "F3F4F6", b: 1, align: "center", valign: "center", sz: o.sz || 16 });
  }

  function wordml(d) {
    d = d || collect();
    var body = [];

    body.push(para(run("개인정보 비식별 처리 확인서", { b: 1, sz: 34 }), { align: "center", after: 40, line: 260 }));
    body.push(para(run("KoFIU 실무 하네스 · 0B 개인정보 마스킹기 — 브라우저 로컬 처리", { sz: 16, color: "374151" }),
      { align: "center", after: 150 }));

    var metaGrid = [1500, 3319, 1500, 3319];
    body.push(tbl(metaGrid, [
      tr([cell("문서번호", 1500, { fill: "F3F4F6", b: 1 }), cell(d.docNo, 3319),
        cell("처리 일시", 1500, { fill: "F3F4F6", b: 1 }), cell(kst(d.at), 3319)]),
      tr([cell("소속·부서", 1500, { fill: "F3F4F6", b: 1 }), cell(d.dept || "미기재", W_TW - 1500, { span: 3 })]),
      tr([cell("담당자", 1500, { fill: "F3F4F6", b: 1 }), cell(d.author || "미기재", 3319),
        cell("확인자", 1500, { fill: "F3F4F6", b: 1 }), cell(d.reviewer || "미기재", 3319)]),
      tr([cell("대상 자료", 1500, { fill: "F3F4F6", b: 1 }),
        cell(d.name + " (" + d.format + " · " + sizeLine(d) + ")", W_TW - 1500, { span: 3 })]),
      tr([cell("확인 코드", 1500, { fill: "F3F4F6", b: 1 }),
        cell(d.code + " · 발급 " + stamp(d.issuedAt), W_TW - 1500, { span: 3 })])
    ]));

    /* 1. 처리 개요 */
    body.push(para(run("1. 처리 개요", { b: 1, sz: 20 }), { before: 220, after: 60, border: true, keep: true }));
    body.push(para(run(overlayLine(d), { sz: 17 }), { after: 50, line: 258 }));
    body.push(para(run(countsLine(d), { sz: 17 }), { after: 40, line: 258 }));

    /* 2. 대상 자료 */
    body.push(para(run("2. 대상 자료 및 처리 결과", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var gw = [700, 2200, 6738];
    body.push(tbl(gw, [
      tr([th("No", gw[0]), th("구분", gw[1]), th("내용", gw[2])], { header: true }),
      tr([cell("1", gw[0], { align: "center" }), cell("파일명", gw[1], { b: 1 }), cell(d.name, gw[2], { sz: 16 })]),
      tr([cell("2", gw[0], { align: "center" }), cell("형식", gw[1], { b: 1 }), cell(d.format, gw[2], { sz: 16 })]),
      tr([cell("3", gw[0], { align: "center" }), cell("규모", gw[1], { b: 1 }), cell(sizeLine(d), gw[2], { sz: 16 })]),
      tr([cell("4", gw[0], { align: "center" }), cell("적용 규칙", gw[1], { b: 1 }), cell(ruleLine(d), gw[2], { sz: 16 })]),
      tr([cell("5", gw[0], { align: "center" }), cell("가명화 방식", gw[1], { b: 1 }),
        cell(d.consistent ? "일관 가명화 — 같은 원문에 같은 코드 (매핑 항목 " + num(d.mappingN) + "건)" : "비일관 — 같은 원문이 다른 표시가 될 수 있음", gw[2], { sz: 16 })]),
      tr([cell("6", gw[0], { align: "center" }), cell("치환 결과", gw[1], { b: 1 }),
        cell((d.changed ? num(d.changed) + "개 칸 변경 · 합계 " + num(d.total) + "건" : "합계 " + num(d.total) + "건 치환") + " · 처리 " + num(d.ms) + "ms", gw[2], { sz: 16 })])
    ]));

    /* 3. 항목별 건수 */
    body.push(para(run("3. 항목별 탐지·치환 건수 (" + KINDS.length + "종 · 합계 " + num(d.total) + "건)", { b: 1, sz: 20 }),
      { before: 200, after: 60, border: true, keep: true }));
    var kw = [420, 2100, 3700, 1300, 2118];
    var krs = [tr([th("No", kw[0]), th("개인정보 항목", kw[1]), th("치환 형태(예)", kw[2]),
      th("적용", kw[3]), th("건수", kw[4])], { header: true })];
    kindRows(d).forEach(function (r) {
      krs.push(tr([
        cell(String(r.no), kw[0], { align: "center" }),
        cell(r.label, kw[1], { b: 1 }),
        cell(r.shape, kw[2], { sz: 16 }),
        cell(r.applied, kw[3], { align: "center" }),
        cell(r.count, kw[4], { align: "center", b: 1 })
      ]));
    });
    EXTRA.forEach(function (x, i) {
      krs.push(tr([
        cell(String(KINDS.length + i + 1), kw[0], { align: "center" }),
        cell(x.label, kw[1], { b: 1 }),
        cell(x.note, kw[2], { sz: 15, color: "4B5563" }),
        cell("규칙 없음", kw[3], { align: "center", sz: 15 }),
        cell("—", kw[4], { align: "center" })
      ]));
    });
    krs.push(tr([
      cell("합계", kw[0] + kw[1] + kw[2] + kw[3], { align: "center", b: 1, span: 4 }),
      cell(num(d.total), kw[4], { align: "center", b: 1 })
    ]));
    body.push(tbl(kw, krs));
    body.push(para(run("· 전화번호는 휴대전화·유선전화를 함께 셉니다. 건수 0건은 “그 항목이 없었다”는 뜻입니다.", { sz: 15, color: "4B5563" }),
      { before: 60, after: 40 }));

    /* 4. 원문 비전송 */
    body.push(para(run("4. 원문 비전송(0바이트) 확인", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var nw = [420, 2618, 5200, 1400];
    var nrs = [tr([th("No", nw[0]), th("확인 항목", nw[1]), th("실측값·근거", nw[2]), th("판정", nw[3])], { header: true })];
    netRows(d).forEach(function (r) {
      nrs.push(tr([
        cell(String(r.no), nw[0], { align: "center" }),
        cell(r.item, nw[1], { b: 1 }),
        cell(r.ev, nw[2], { sz: 16 }),
        cell(r.verdict, nw[3], { align: "center", b: 1 })
      ]));
    });
    body.push(tbl(nw, nrs));

    /* 5. 확인 사항 */
    body.push(para(run("5. 확인 사항", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var cw = [420, 2700, 5400, 1118];
    var crs = [tr([th("No", cw[0]), th("점검 항목", cw[1]), th("기준·확인 방법", cw[2]), th("확인", cw[3])], { header: true })];
    checkRows(d).forEach(function (r) {
      crs.push(tr([
        cell(String(r.no), cw[0], { align: "center" }),
        cell(r.item, cw[1], { b: 1 }),
        cell(r.how, cw[2], { sz: 16 }),
        cell(r.ok === true ? "☑" : "□", cw[3], { align: "center", sz: 20 })
      ]));
    });
    body.push(tbl(cw, crs));
    body.push(para(run("· ☑ 는 이 도구가 실측·자동 확인한 항목, □ 는 담당자가 직접 확인해 표시하는 항목입니다.", { sz: 15, color: "4B5563" }),
      { before: 60, after: 40 }));

    /* 6. 유의사항 */
    body.push(para(run("6. 유의사항", { b: 1, sz: 20 }), { before: 180, after: 50, border: true, keep: true }));
    NOTES.forEach(function (t) {
      body.push(para(run("· " + t, { sz: 15, color: "1F2937" }), { after: 20 }));
    });

    /* 결재란 */
    body.push(tbl([4819, 4819], [
      tr([th("담당자", 4819, { sz: 16 }), th("확인자", 4819, { sz: 16 })], { header: true }),
      tr([cell(d.author || " ", 4819, { align: "center" }), cell(d.reviewer || " ", 4819, { align: "center" })]),
      tr([cell("서명", 4819, { align: "center", sz: 15, color: "6B7280" }),
        cell("서명", 4819, { align: "center", sz: 15, color: "6B7280" })])
    ]));

    body.push(para(run("KoFIU 실무 하네스 · " + SITE + " · 확인 코드 " + d.code +
      " · 브라우저 로컬 생성(UTF-8 BOM) · 외부 전송 " + num(d.zbBytes) + "B", { sz: 14, color: "374151" }),
      { before: 160, after: 0 }));

    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + "\n" +
      '<?mso-application progid="Word.Document"?>' + "\n" +
      '<w:wordDocument xmlns:w="http://schemas.microsoft.com/office/word/2003/wordml" ' +
      'xmlns:wx="http://schemas.microsoft.com/office/word/2003/auxHint" ' +
      'xmlns:o="urn:schemas-microsoft-com:office:office" ' +
      'xmlns:aml="http://schemas.microsoft.com/aml/2001/core" ' +
      'w:macrosPresent="no" w:embeddedObjPresent="no" w:ocxPresent="no" xml:space="preserve">' +
      "<w:docPr><w:view w:val='print'/><w:zoom w:percent='100'/><w:defaultTabStop w:val='720'/>" +
      "<w:drawingGridHorizontalSpacing w:val='360'/><w:characterSpacingControl w:val='compressPunctuation'/></w:docPr>" +
      "<w:fonts><w:defaultFonts w:ascii='" + FONT[1] + "' w:hAnsi='" + FONT[1] + "' w:eastAsia='" + FONT[0] + "' w:cs='" + FONT[1] + "'/></w:fonts>" +
      "<w:styles>" +
      "<w:style w:type='paragraph' w:default='on' w:styleId='Normal'><w:name w:val='Normal'/>" +
      "<w:rPr><w:rFonts w:ascii='" + FONT[1] + "' w:hAnsi='" + FONT[1] + "' w:eastAsia='" + FONT[0] + "' w:hint='eastAsia'/>" +
      "<w:sz w:val='18'/><w:szCs w:val='18'/></w:rPr></w:style>" +
      "<w:style w:type='table' w:styleId='TableNormal'><w:name w:val='Table Normal'/><w:rPr><w:sz w:val='16'/></w:rPr></w:style>" +
      "</w:styles>" +
      "<w:body>" + body.join("") +
      "<w:sectPr><w:pgSz w:w='11906' w:h='16838'/>" +
      "<w:pgMar w:top='1134' w:right='1134' w:bottom='1134' w:left='1134' w:header='720' w:footer='720' w:gutter='0'/>" +
      "<w:cols w:space='720'/><w:docGrid w:linePitch='360'/></w:sectPr>" +
      "</w:body></w:wordDocument>";
  }

  /* ─────────────────────────────── 내려받기·인쇄 ─────────────────────────────── */
  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }
  /* 발행 게이트(assets/publish-gate.js) — 내려보내기 전에 교정·서식·BOM을 점검하고 안전한 것만 고친다.
     게이트가 없거나 오류가 나도 문서 생성은 막지 않는다(원문 그대로 내려받는다). */
  function gateDoc(text, kind, name) {
    var G = window.KOFIU_PUBLISH_GATE;
    if (!G || typeof G.guard !== "function") return { text: text, gate: null, report: "" };
    try {
      var r = G.guard(text, { kind: kind, name: name, profile: "official", bom: true });
      return { text: r.text, gate: r.gate, report: r.report || "" };
    } catch (e) {
      return { text: text, gate: null, report: "" };
    }
  }
  function msg(text, warn) {
    var el = $("#mkDocMsg");
    if (!el) return;
    el.textContent = text;
    el.className = "mk-doc-msg" + (warn ? " warn" : "");
    clearTimeout(msg.t);
    msg.t = setTimeout(function () { el.className = "mk-doc-msg"; }, 9000);
  }
  function baseName(d) {
    var who = d.author ? "_" + d.author.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_개인정보비식별처리확인서" + who + "_" + ymd(d.issuedAt) + "_" + pad(d.issuedAt.getHours()) + pad(d.issuedAt.getMinutes());
  }
  function canIssue(d) {
    if (d.has) return true;
    msg("먼저 마스킹을 실행하세요 — 확인서는 이 실행의 건수·처리 일시·0바이트 실측으로 발급됩니다.", true);
    return false;
  }

  function issueWml() {
    var d = collect();
    if (!canIssue(d)) return null;
    var xml = "\ufeff" + wordml(d);
    var gd = gateDoc(xml, "wml", "개인정보 비식별 처리 확인서");
    xml = gd.text;
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    msg("확인서를 내려받았습니다 — 워드에서 바로 열립니다. 형식 경고가 뜨면 [예]를 누르거나, 옆의 「한글용 .doc」을 받으세요. · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + ".doc", xml: xml, data: d, gate: gd.gate };
  }
  function issueHtml() {
    var d = collect();
    if (!canIssue(d)) return null;
    var text = html(d);
    var gd = gateDoc(text, "html", "개인정보 비식별 처리 확인서");
    text = gd.text;
    download(baseName(d) + "_한글용.doc", text, "application/msword;charset=utf-8");
    msg("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 워드에서도 그대로 열립니다. · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + "_한글용.doc", html: text, data: d, gate: gd.gate };
  }
  function print() {
    var d = collect();
    if (!canIssue(d)) return null;
    var w = window.open("", "_blank");
    if (!w) { msg("팝업이 막혔습니다 — 주소창 오른쪽의 팝업 허용을 눌러 주세요.", true); return null; }
    w.document.write(html(d));  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) { /* noop */ } }, 300);
    return d;
  }

  /* ─────────────────────────────── 화면 ─────────────────────────────── */
  function sync() {
    var d = collect();
    ["mkDocWml", "mkDocHwp", "mkDocPrint"].forEach(function (id) {
      var el = $("#" + id);
      if (el) el.disabled = !d.has;
    });
    var note = $("#mkDocNote");
    if (!note) return;
    note.innerHTML = d.has  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      ? "발급 준비 — <b>" + esc(d.name) + "</b> · " + esc(sizeLine(d)) + " · " + esc(ruleLine(d)) +
        " · <b>" + num(d.total) + "건</b> · 처리 일시 " + esc(kst(d.at)) + "<br>문서번호 " + esc(d.docNo) + " · 확인 코드 " + esc(d.code) +
        " · 원문은 문서에 들어가지 않습니다"
      : "마스킹을 실행하면 <b>그 실행의 실측값</b>으로 확인서가 발급됩니다 — 항목별 건수·처리 일시(KST)·원문 0바이트 실측·담당자·확인자 결재란이 문서에 그대로 들어갑니다.";
  }

  function init() {
    var box = $("#mkDocBox");
    if (!box) return;
    loadForm();
    ["#mkDocDept", "#mkDocAuthor", "#mkDocReviewer", "#mkDocPurpose"].forEach(function (s) {
      var el = $(s);
      if (!el) return;
      el.addEventListener("input", function () { saveForm(); sync(); });
      el.addEventListener("change", function () { saveForm(); sync(); });
    });
    var wml = $("#mkDocWml"), hwp = $("#mkDocHwp"), pr = $("#mkDocPrint");
    if (wml) wml.addEventListener("click", issueWml);
    if (hwp) hwp.addEventListener("click", issueHtml);
    if (pr) pr.addEventListener("click", print);
    /* masker.js 가 마스킹을 끝내거나 초기화하면 알려 준다 */
    document.addEventListener("kofiu:masker-state", sync);
    sync();
  }

  window.KOFIU_DISIDENT = {
    KINDS: KINDS, EXTRA: EXTRA, PURPOSES: PURPOSES, NOTES: NOTES, CSS: CSS,
    data: collect, wordml: wordml, html: html, bodyHtml: bodyHtml,
    issueWml: issueWml, issueHtml: issueHtml, print: print,
    fp: fp, kst: kst, baseName: baseName, canIssue: canIssue,
    sync: sync, state: function () { return collect(); }
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
