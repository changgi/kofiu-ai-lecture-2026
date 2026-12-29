/*!
 * kofiu-diagnose.js — 🧭 현업 AI 도입 자가진단 (5문항 · 100점) + 결과서(.doc)
 * ---------------------------------------------------------------------------------------------
 * ① 5문항 — 업무 유형 · 데이터 민감도 · 망분리 환경 · 반복 보고서 빈도 · 팀 AI 경험.
 *    보기를 고르면 그 자리에서 100점 환산 준비도와 등급, 추천 하네스 기능 3종의 순위가 갱신된다.
 * ② 결과서 — 「우리 부서 AI 현업 도입 자가진단 결과서」를 A4 .doc(WordprocessingML · UTF-8 BOM)로
 *    이 브라우저에서 조립해 Blob 으로 내려받는다. 서버 요청 0건 · 업로드 0건 · 수집·보관 없음.
 *    응답은 이 PC의 localStorage(kofiu.diag.v1)에만 남고, 다른 탭·서버로 가지 않는다.
 * ③ 배점은 선택지마다 고정 — 같은 답이면 같은 점수가 나온다(랜덤·가중치 없음).
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var pad = function (n) { return String(n).padStart(2, "0"); };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };

  var KEY = "kofiu.diag.v1";            // { "1": "pii", ... }
  var FORM_KEY = "kofiu.diag.form.v1";  // { dept, author }
  var CODE_KEY = "kofiu.diag.code.v1";  // { code, day }
  var MAX = 100;
  var HOME = "https://kofiu.archives.ai.kr/harness/";

  /* ─────────────────────────────── 5문항 · 배점 ─────────────────────────────── */
  var QUESTIONS = [
    {
      no: 1, key: "업무 유형", icon: "🗂️",
      q: "우리 팀의 주된 업무는 무엇에 가깝나요?",
      opts: [
        { k: "doc", t: "보고서·통계·자료 정리", s: "반복 문서 작업이 많다", p: 20 },
        { k: "review", t: "심사·분석·검토", s: "근거를 모아 판단·의견서를 쓴다", p: 18 },
        { k: "plan", t: "정책·기획·교육", s: "계획·자료·교육을 만든다", p: 17 },
        { k: "field", t: "민원·안내·개인정보 처리", s: "대외 응대와 개인정보가 따라온다", p: 13 }
      ]
    },
    {
      no: 2, key: "데이터 민감도", icon: "🔐",
      q: "다루는 자료의 민감도는 어느 쪽인가요?",
      opts: [
        { k: "open", t: "공개·통계·비식별 자료 위주", s: "공보·통계·공개 보고서", p: 20 },
        { k: "secret", t: "심사·제재 등 내부 민감정보", s: "대외 반출이 제한된 자료", p: 14 },
        { k: "pii", t: "이름·계좌·주민번호 등 개인정보 포함", s: "거래·민원 원장", p: 11 },
        { k: "unknown", t: "아직 분류하지 못했다", s: "부서·과제마다 다르다", p: 6 }
      ]
    },
    {
      no: 3, key: "망분리 환경", icon: "🖥️",
      q: "업무 환경(망)은 어떻습니까?",
      opts: [
        { k: "air", t: "인터넷 PC와 업무 PC가 완전 분리", s: "업무망에서는 외부 AI를 쓸 수 없다", p: 20 },
        { k: "allow", t: "업무 PC에서 외부 AI 도구 사용 가능", s: "보안 규정 범위 안에서 쓴다", p: 17 },
        { k: "block", t: "업무망에서 외부 AI·클라우드 차단", s: "정책으로 막혀 있다", p: 15 },
        { k: "unsure", t: "부서·과마다 달라 확인이 필요", s: "정해진 기준을 모른다", p: 9 }
      ]
    },
    {
      no: 4, key: "반복 보고서", icon: "📊",
      q: "반복 보고서·자료 정리는 얼마나 자주 있나요?",
      opts: [
        { k: "daily", t: "매일·매주", s: "일일·주간 보고", p: 20 },
        { k: "monthly", t: "매월·분기", s: "정기 보고·통계", p: 16 },
        { k: "rare", t: "반기·연 1~2회", s: "비정기", p: 9 },
        { k: "none", t: "거의 없다", s: "보고서 업무가 적다", p: 4 }
      ]
    },
    {
      no: 5, key: "팀 AI 경험", icon: "👥",
      q: "팀의 생성형 AI 사용 경험은 어떤가요?",
      opts: [
        { k: "many", t: "여러 명이 이미 업무에 사용", s: "도구·프롬프트가 공유된다", p: 20 },
        { k: "few", t: "1~2명이 시험 삼아 사용", s: "개인적으로 써 봤다", p: 14 },
        { k: "none", t: "아무도 써 본 적 없다", s: "처음 시작한다", p: 8 },
        { k: "banned", t: "보안 문제로 사용이 금지돼 있다", s: "규정상 어렵다", p: 5 }
      ]
    }
  ];

  var GRADES = [
    { min: 90, key: "A", label: "선도형", tag: "선도",
      advice: "이번 주에 표본 1건을 실제 업무에 적용하고, 4주 뒤 같은 표본으로 효과를 다시 재세요." },
    { min: 75, key: "B", label: "준비형", tag: "준비",
      advice: "가장 반복이 많은 과제 1개만 골라 마스킹 → 분석 → 보고까지 한 줄로 연결하세요." },
    { min: 60, key: "C", label: "검토형", tag: "검토",
      advice: "개인정보 마스킹과 팀 교육을 먼저 끝내고, 보안 체크리스트를 결재에 붙이세요." },
    { min: 0, key: "D", label: "기반형", tag: "기반",
      advice: "데이터 등급 정리와 망 환경 확인이 먼저입니다. 확인된 표본 1건으로 작게 시작하세요." }
  ];

  var RECS = {
    masker: {
      name: "0바이트 개인정보 마스킹기", icon: "🛡️", where: "#masker", label: "마스킹기",
      first: "작년 표본 1건을 올려 이름·계좌·주민번호를 가명처리하고 비식별화 파일을 내려받습니다.",
      go: "마스킹 화면 열기 →"
    },
    str: {
      name: "무전송 분석기 · STR 의견서", icon: "🔍", where: "#analyzer", label: "STR 의견서",
      first: "표본 1건으로 R1~R13 경보를 확인하고, 경보별 근거 조문이 붙은 STR 초안을 받습니다.",
      go: "분석기 열기 →"
    },
    plan: {
      name: "현업 AI 적용 계획서", icon: "📝", where: "#plan", label: "적용 계획서",
      first: "부서·우선 과제·데이터 등급을 고르고 4주 계획서(.doc)를 받아 결재에 올립니다.",
      go: "계획서 만들기 →"
    }
  };
  var ORDER = ["masker", "str", "plan"];

  var WEEK_TASKS = {
    masker: ["표본 1건 마스킹", "작년 결재 문서 1건을 #masker로 가명처리 → 비식별화·복원 파일 확인",
      "처리 건수 · 소요 시간 · 외부 전송 0B"],
    str: ["표본 1건 분석", "같은 표본을 #analyzer에 올려 R1~R13 경보·근거 조문 확인 → STR 초안",
      "경보 수 · 유지/오탐 판단 · 초안 작성 시간"],
    plan: ["4주 계획 결재", "#plan에서 부서·과제·등급을 골라 계획서(.doc) 발급 → 결재선 상신",
      "결재 상신 · 보안 체크리스트 8항목 확인"]
  };

  /* ─────────────────────────────── 상태 ─────────────────────────────── */
  var ans = {};
  var memCode = null;

  function loadJSON(key, dflt) {
    try {
      var v = JSON.parse(localStorage.getItem(key) || "null");
      return v == null ? dflt : v;
    } catch (e) { return dflt; }
  }
  function saveJSON(key, v) {
    try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* 저장 불가 시 이번 방문만 */ }
  }
  function loadAns() {
    var o = loadJSON(KEY, {});
    ans = {};
    if (o && typeof o === "object") {
      QUESTIONS.forEach(function (q) {
        var k = o[q.no];
        if (k && q.opts.some(function (o2) { return o2.k === k; })) ans[q.no] = k;
      });
    }
  }
  function saveAns() { saveJSON(KEY, ans); }

  function optOf(no, k) {
    var q = QUESTIONS[no - 1];
    if (!q) return null;
    for (var i = 0; i < q.opts.length; i++) if (q.opts[i].k === k) return q.opts[i];
    return null;
  }
  function answeredCount() { return QUESTIONS.filter(function (q) { return !!ans[q.no]; }).length; }
  function partialScore() {
    return QUESTIONS.reduce(function (s, q) { var o = ans[q.no] ? optOf(q.no, ans[q.no]) : null; return s + (o ? o.p : 0); }, 0);
  }
  function score() { return answeredCount() === QUESTIONS.length ? partialScore() : null; }
  function gradeOf(s) {
    for (var i = 0; i < GRADES.length; i++) if (s >= GRADES[i].min) return GRADES[i];
    return GRADES[GRADES.length - 1];
  }

  function zeroBytes() {
    try {
      var z = window.KOFIU_0B;
      var s = z && z.snapshot ? z.snapshot() : null;
      return s && s.net ? Number(s.net.bytes) || 0 : 0;
    } catch (e) { return 0; }
  }

  function clockOf(d) { d = d || new Date(); return pad(d.getHours()) + ":" + pad(d.getMinutes()); }
  function stampOf(d) {
    d = d || new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) +
      "(" + "일월화수목금토".charAt(d.getDay()) + ") " + clockOf(d);
  }
  function ymdOf(d) { d = d || new Date(); return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }

  /* 발급 코드 난수 — CSPRNG(crypto.getRandomValues)로 8자리(base36 대문자, 기존 관례 그대로).
     Math.random 은 내부 상태를 되짚을 수 있어 발급 코드에 쓰지 않는다(추측·재현 가능).
     256 % 36 = 4 → 252 이상 바이트는 버려 글자별 확률을 같게 한다(나머지 편향 0). */
  var CODE_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  var codeSeq = 0;
  function codeChars(n) {
    n = n || 8;
    var out = "";
    var cs = null;
    try {
      cs = (typeof window !== "undefined" && (window.crypto || window.msCrypto)) ||
           (typeof crypto !== "undefined" ? crypto : null);
    } catch (e) { cs = null; }
    if (cs && typeof cs.getRandomValues === "function") {
      var buf = new Uint8Array(n * 2);
      while (out.length < n) {
        cs.getRandomValues(buf);
        for (var i = 0; i < buf.length && out.length < n; i++) {
          if (buf[i] < 252) out += CODE_CHARS.charAt(buf[i] % 36);
        }
      }
      return out;
    }
    /* crypto 가 없는 구형 브라우저에서만 — 발급을 막지 않도록 시간·호출 수를 섞는다(보안용 난수 아님). */
    var seed = ((Date.now() >>> 0) ^ (++codeSeq * 2654435761)) >>> 0;
    for (var j = 0; j < n; j++) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      out += CODE_CHARS.charAt((seed >>> 16) % 36);
    }
    return out;
  }

  function diagCode() {
    var today = ymdOf();
    if (memCode && memCode.day === today) return memCode.code;
    var o = loadJSON(CODE_KEY, null);
    if (o && o.code && o.day === today) { memCode = o; return o.code; }
    var code = "D" + today.slice(2) + "-" + codeChars(8);
    memCode = { code: code, day: today };
    saveJSON(CODE_KEY, memCode);
    return code;
  }

  /* ─────────────────────────────── 추천 순위 ─────────────────────────────── */
  function rankOf(a) {
    var p = { masker: 2, str: 2, plan: 2 };
    if (a[1] === "review") p.str += 3;
    if (a[1] === "doc") p.str += 1;
    if (a[1] === "field") p.masker += 2;
    if (a[1] === "plan") p.plan += 2;
    if (a[2] === "pii") p.masker += 3;
    if (a[2] === "secret") { p.str += 2; p.masker += 1; }
    if (a[2] === "open") p.masker -= 1;
    if (a[2] === "unknown") { p.masker += 1; p.plan += 1; }
    if (a[4] === "rare" || a[4] === "none") p.plan += 1;
    if (a[5] === "none" || a[5] === "banned") p.plan += 1;
    return ORDER.slice().sort(function (x, y) {
      return (p[y] - p[x]) || (ORDER.indexOf(x) - ORDER.indexOf(y));
    });
  }

  function whyOf(key, a) {
    if (key === "masker") {
      if (a[2] === "pii") return "이름·계좌·주민번호가 섞인 자료라, 외부로 보내기 전에 가명처리하는 단계가 먼저 필요합니다.";
      if (a[2] === "secret") return "심사·제재 자료는 원문 반출이 어렵습니다. 브라우저 안에서만 가명처리하면 그대로 분석할 수 있습니다.";
      if (a[2] === "unknown") return "민감도를 아직 모른다면, 먼저 지우고 시작하는 편이 안전합니다 — 원문은 이 PC에만 남습니다.";
      return "분석·공유 전에 민감 항목을 지우는 습관이 재사용의 전제입니다. 원문 전송은 0B입니다.";
    }
    if (key === "str") {
      if (a[1] === "review") return "심사·분석 업무라면 R1~R13 경보와 근거 조문을 STR 초안으로 잇는 것이 가장 빠른 효과입니다.";
      if (a[2] === "secret") return "내부 민감 자료를 다루므로, 근거 조문이 붙은 초안을 사람이 검토하는 방식이 맞습니다.";
      if (a[1] === "doc") return "보고서·통계 업무도 이상거래 표본을 정리할 때 분석기와 STR 초안이 시간을 줄입니다.";
      return "의심거래 검토가 생겼을 때 경보 확인부터 6항목 공문 초안까지 한 화면에서 이어집니다.";
    }
    if (a[4] === "rare" || a[4] === "none") return "반복 보고가 적으니, 도구보다 결재와 일정이 먼저입니다 — 4주 계획으로 범위를 정합니다.";
    if (a[5] === "none" || a[5] === "banned") return "팀 경험이 없거나 규정상 막혀 있다면, 보안 체크리스트가 붙은 계획서로 시작해야 합니다.";
    return "점수와 무관하게, 부서장 결재와 4주 일정이 있어야 도입이 남습니다.";
  }

  function shortUrl(u) { return String(u || "").replace(/^https?:\/\/[^/]+\//, ""); }

  function envLine(a) {
    if (a[3] === "air") return "망분리 환경 — 이 하네스는 브라우저 안에서 계산해 서버 전송이 0B입니다. 업무망 원본을 밖으로 내보내지 않아도 됩니다.";
    if (a[3] === "block") return "외부 AI 차단 환경 — 클라우드 대신 브라우저 로컬 도구로 같은 분석을 할 수 있습니다.";
    if (a[3] === "allow") return "외부 AI를 쓸 수 있는 환경이지만, 원본 대신 가명 데이터만 넘기는 습관이 필요합니다.";
    if (a[3] === "unsure") return "망 정책을 먼저 확인하세요 — 확인 전에는 원본 업로드 없이 브라우저 로컬 도구만 쓰는 것이 안전합니다.";
    return "망 환경을 고르면 여기에 적합 여부가 표시됩니다.";
  }

  /* ─────────────────────────────── 결과 데이터 ─────────────────────────────── */
  function collect() {
    var answers = QUESTIONS.map(function (q) {
      var o = ans[q.no] ? optOf(q.no, ans[q.no]) : null;
      return {
        no: q.no, key: q.key, icon: q.icon, q: q.q,
        pick: o ? o.k : "", pickLabel: o ? o.t : "미응답", pickSub: o ? o.s : "",
        pts: o ? o.p : 0, max: Math.max.apply(null, q.opts.map(function (x) { return x.p; }))
      };
    });
    var answered = answeredCount();
    var s = score();
    var g = s == null ? null : gradeOf(s);
    var order = rankOf(ans);
    var recs = order.map(function (k, i) {
      var r = RECS[k];
      return {
        rank: i + 1, key: k, name: r.name, icon: r.icon, where: r.where, label: r.label,
        why: whyOf(k, ans), first: r.first, url: HOME + r.where
      };
    });
    var weeks = order.map(function (k, i) {
      var w = WEEK_TASKS[k];
      return { week: (i + 1) + "주", title: w[0], task: w[1], metric: w[2] };
    });
    weeks.push({ week: "4주", title: "재측정·표준화",
      task: "같은 표본으로 위 3단계를 다시 실행하고 처리 시간·건수·외부 전송 0B를 기록, 부서 표준 1쪽으로 정리",
      metric: "재측정 수치 · 표준 문서 1쪽" });

    var lows = answers.filter(function (x) { return x.pick; })
      .slice().sort(function (x, y) { return x.pts - y.pts; }).slice(0, 2)
      .map(function (x) { return x.key + " " + x.pts + "/" + x.max; });

    var issued = new Date();
    var dept = ($("#dgDept") || {}).value || "";
    var author = ($("#dgAuthor") || {}).value || "";

    return {
      issuedAt: issued,
      dept: dept.trim(), author: author.trim(),
      answers: answers, answered: answered, total: QUESTIONS.length,
      score: s, partial: partialScore(), grade: g,
      summary: s == null
        ? "다섯 문항 중 " + answered + "문항에 응답했습니다 — 남은 문항을 고르면 점수가 확정됩니다."
        : "준비도 " + s + "점 · " + g.key + " " + g.label + " — " + g.advice,
      lows: lows,
      recs: recs, weeks: weeks,
      env: envLine(ans),
      code: diagCode(),
      zeroBytes: zeroBytes(),
      ua: (navigator.userAgent.match(/(Chrome|Firefox|Safari|Edg)\/[\d.]+/) || ["브라우저"])[0],
      view: innerWidth + "×" + innerHeight,
      host: location.host
    };
  }

  /* ─────────────────────────────── 결과서 — HTML 조판(미리보기·인쇄·한글용 .doc 공용) ─────────────────────────────── */
  function body(d, forDoc) {
    var dpt = d.dept || "미기재";
    var nm = d.author || "미기재";
    var stxt = d.score == null ? "— (미완료)" : d.score + " / 100";
    var gtxt = d.grade ? (d.grade.key + " " + d.grade.label) : "미산출";
    var head = forDoc ? "" : "<div class='stamp'>부서 자체 점검</div>";

    var arows = d.answers.map(function (a) {
      return "<tr><td class='c'>" + a.no + "</td><td>" + esc(a.icon + " " + a.key) + "</td>" +
        "<td>" + esc(a.pick ? (a.pickLabel + " — " + a.pickSub) : "미응답") + "</td>" +
        "<td class='c'>" + a.max + "점</td>" +
        "<td class='c " + (a.pick ? (a.pts >= a.max ? "ok" : "") : "") + "'>" +
        (a.pick ? a.pts + "점" : "—") + "</td></tr>";
    }).join("");

    var rrows = d.recs.map(function (r) {
      return "<tr><td class='c'>" + r.rank + "순위</td>" +
        "<td><b>" + esc(r.icon + " " + r.name) + "</b><br><span class='ev'>" + esc(r.where) + "</span></td>" +
        "<td>" + esc(r.why) + "</td>" +
        "<td>" + esc(r.first) + "<br><span class='ev'>" + esc(shortUrl(r.url)) + "</span></td></tr>";
    }).join("");

    var wrows = d.weeks.map(function (w) {
      return "<tr><td class='c'>" + esc(w.week) + "</td><td><b>" + esc(w.title) + "</b><br>" + esc(w.task) + "</td>" +
        "<td class='ev'>" + esc(w.metric) + "</td></tr>";
    }).join("");

    return head +
      "<h2 class='doc-t'>우리 부서 AI 현업 도입 자가진단 결과서</h2>" +
      "<p class='sub'>2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」 · 2026-12-21 특강 연계</p>" +
      "<table class='meta'><tbody>" +
      "<tr><th>진단번호</th><td>" + esc("KF-DG-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-4)) + "</td>" +
      "<th>진단 일시</th><td>" + esc(stampOf(d.issuedAt)) + "</td></tr>" +
      "<tr><th>부서</th><td>" + esc(dpt) + "</td><th>작성자</th><td>" + esc(nm) + "</td></tr>" +
      "<tr><th>진단 방식</th><td colspan='3'>5문항 자기기입식 · 문항별 배점 합계 100점 — 같은 답이면 같은 점수가 나옵니다. 결과는 이 브라우저에서만 계산됩니다.</td></tr>" +
      "</tbody></table>" +
      "<h2>1. 종합 준비도 — " + esc(stxt) + " · " + esc(gtxt) + " (" + d.answered + " / " + d.total + " 응답)</h2>" +
      "<div class='scorebox'><div class='big'>" + (d.score == null ? "—" : d.score) + "<small>/100</small></div>" +
      "<div class='txt'><b>" + esc(gtxt) + "</b> — " + esc(d.grade ? d.grade.advice : "남은 문항을 고르면 등급과 조언이 나옵니다.") + "</div></div>" +
      "<p class='note2'><b>보완 우선</b> — " + (d.lows.length ? esc(d.lows.join(" · ")) : "응답 전") + "</p>" +
      "<p class='note2'><b>환경 적합</b> — " + esc(d.env) + "</p>" +
      "<h2>2. 문항별 응답</h2>" +
      "<table class='grid'><thead><tr><th style='width:5%'>No</th><th style='width:19%'>진단 항목</th><th>우리 팀 응답</th>" +
      "<th style='width:10%'>배점</th><th style='width:10%'>획득</th></tr></thead><tbody>" + arows + "</tbody></table>" +
      "<p class='note'>배점은 선택지마다 고정되어 있습니다 — 점수를 올리려 답을 바꾸기보다, 낮은 항목이 무엇을 뜻하는지 보세요.</p>" +
      "<h2>3. 추천 하네스 기능과 실행 순서</h2>" +
      "<table class='grid'><thead><tr><th style='width:9%'>순위</th><th style='width:24%'>추천 기능</th>" +
      "<th style='width:33%'>왜 이 기능인가</th><th>첫 실행</th></tr></thead><tbody>" + rrows + "</tbody></table>" +
      "<h2>4. 4주 실행 계획 (제안)</h2>" +
      "<table class='grid'><thead><tr><th style='width:8%'>주차</th><th>할 일</th><th style='width:28%'>확인 지표</th></tr></thead><tbody>" + wrows + "</tbody></table>" +
      "<h2>5. 보안·환경 확인</h2>" +
      "<table class='meta'><tbody>" +
      "<tr><th>처리 위치</th><td colspan='3'>이 브라우저(클라이언트) — 파일 업로드 0건 · 서버 전송 0B. 진단·발급 과정에서 외부로 나간 데이터가 없습니다.</td></tr>" +
      "<tr><th>외부 전송</th><td>" + num(d.zeroBytes) + " B</td><th>실행 환경</th><td>" + esc(d.ua + " · " + d.view) + "</td></tr>" +
      "<tr><th>수집·보관</th><td colspan='3'>없음 — 부서명·작성자는 이 문서에만 인쇄되며 서버에 저장되지 않습니다.</td></tr>" +
      "</tbody></table>" +
      "<h2>6. 안내</h2>" +
      "<p class='note2'>· 이 결과서는 부서가 스스로 점검한 <b>참고 자료</b>입니다 — 공식 평가·인증·감사 결과가 아니며, 제출용 증빙으로 쓸 수 없습니다.<br>" +
      "· 점수는 다섯 문항의 자기기입 응답을 그대로 합산한 값입니다. 실제 업무 성과·보안 수준을 측정한 것이 아닙니다.<br>" +
      "· 같은 화면에서 다시 진단하면 그 시점의 응답으로 새로 만들어집니다(기존 파일은 바뀌지 않음).</p>" +
      "<table class='sign'><tbody><tr><th>부서 담당</th><th>부서장 확인</th></tr>" +
      "<tr><td class='sig'>" + esc(d.author || "") + "</td><td class='sig'></td></tr></tbody></table>" +
      "<p class='foot'>KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/ · 진단 코드 " + esc(d.code) +
      " · 브라우저 로컬 생성(UTF-8) · 외부 전송 " + num(d.zeroBytes) + "B</p>";
  }

  var HTML_CSS =
    "@page{size:A4;margin:18mm 16mm}" +
    "body{font-family:'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif;color:#111;line-height:1.5;margin:0}" +
    "h1{font-size:19pt;text-align:center;letter-spacing:-.02em;margin:0 0 3pt}" +
    ".sub{font-size:9pt;text-align:center;color:#374151;margin:0 0 12pt}" +
    "h2{font-size:10.5pt;margin:13pt 0 4pt;padding-top:6pt;border-top:.6pt solid #9CA3AF;break-after:avoid;page-break-after:avoid}" +
    "tr{break-inside:avoid;page-break-inside:avoid}" +
    "table{width:100%;border-collapse:collapse;font-size:8.6pt;table-layout:fixed}" +
    "th,td{border:.6pt solid #6B7280;padding:3.4pt 5pt;vertical-align:top;word-break:break-all}" +
    ".meta th{background:#F3F4F6;font-weight:700;text-align:left;width:14%}" +
    ".grid th{background:#F3F4F6;font-weight:700;text-align:center}" +
    ".c{text-align:center}.ok{color:#047857;font-weight:700}" +
    ".ev{font-size:7.4pt;color:#1F2937}" +
    ".note{font-size:7.8pt;color:#4B5563;margin:3pt 0 0}" +
    ".note2{font-size:8pt;color:#1F2937;margin:2pt 0 0;line-height:1.55}" +
    ".scorebox{display:flex;gap:8pt;align-items:center;border:.8pt solid #374151;border-radius:3pt;padding:7pt 9pt;margin:3pt 0 4pt}" +
    ".scorebox .big{font-size:24pt;font-weight:700;line-height:1;min-width:70pt}" +
    ".scorebox .big small{font-size:9pt;color:#374151;font-weight:400;margin-left:1pt}" +
    ".scorebox .txt{font-size:8.4pt;line-height:1.55}" +
    ".sign th{background:#F3F4F6;width:50%;font-size:8.4pt;font-weight:700;text-align:center}" +
    ".sign td{height:34pt;font-size:8.4pt;text-align:center;vertical-align:bottom}" +
    ".foot{border-top:1pt solid #111;margin-top:10pt;padding-top:5pt;font-size:7.6pt;color:#374151}" +
    ".stamp{position:absolute;right:14mm;top:11mm;font-size:8pt;letter-spacing:2pt;color:#B91C1C;border:.8pt solid #B91C1C;padding:2pt 7pt;transform:rotate(-8deg);background:#fff}";

  function htmlDoc(d) {
    return "\ufeff" + "<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>" +
      "<title>KoFIU 현업 AI 도입 자가진단 결과서</title>" +
      "<style>" + HTML_CSS + "</style></head><body>" + body(d, false) + "</body></html>";
  }

  /* ─────────────────────────────── 결과서 — WordprocessingML(.doc) ─────────────────────────────── */
  var W_TW = 9638;          // A4(11906) - 좌우 여백(1134×2)
  var FONT = ["맑은 고딕", "Malgun Gothic"];

  function xEsc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" }[c];
    }).replace(/\t/g, " ");
  }
  function rPr(o) {
    o = o || {};
    /* WordML rPr 순서: rFonts → b → i → color → sz (순서를 바꾸면 워드가 파일을 거부한다) */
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
    if (o.keep) pp += "<w:keepNext/><w:keepLines/>";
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
      return para(run(line, { sz: o.sz || 17, b: o.b, color: o.color, align: o.align }), { after: 0, line: 240 });
    }).join("");
    return "<w:tc>" + tc + (ps || para("", {})) + "</w:tc>";
  }
  function tbl(grid, rows) {
    var bd = ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (k) {
      return "<w:" + k + " w:val='single' w:sz='4' w:space='0' w:color='6B7280'/>";
    }).join("");
    return "<w:tbl><w:tblPr><w:tblW w:w='" + W_TW + "' w:type='dxa'/><w:jc w:val='center'/>" +
      "<w:tblBorders>" + bd + "</w:tblBorders>" +
      "<w:tblCellMar><w:top w:w='40' w:type='dxa'/><w:left w:w='70' w:type='dxa'/>" +
      "<w:bottom w:w='40' w:type='dxa'/><w:right w:w='70' w:type='dxa'/></w:tblCellMar></w:tblPr>" +
      "<w:tblGrid>" + grid.map(function (w) { return '<w:gridCol w:w="' + w + '"/>'; }).join("") + "</w:tblGrid>" +
      rows.join("") + "</w:tbl>";
  }
  function tr(cells, o) {
    o = o || {};
    return "<w:tr>" + (o.header ? "<w:trPr><w:tblHeader/></w:trPr>" : "<w:trPr><w:cantSplit/></w:trPr>") + cells.join("") + "</w:tr>";
  }

  function wmlDoc(d) {
    var dpt = d.dept || "미기재";
    var nm = d.author || "미기재";
    var stxt = d.score == null ? "— (미완료)" : d.score + " / 100";
    var gtxt = d.grade ? (d.grade.key + " " + d.grade.label) : "미산출";
    var bodyRows = [];

    bodyRows.push(para(run("우리 부서 AI 현업 도입 자가진단 결과서", { b: 1, sz: 32 }), { align: "center", after: 40, line: 260 }));
    bodyRows.push(para(run("2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」 · 2026-12-21 특강 연계", { sz: 16, color: "374151" }),
      { align: "center", after: 160 }));

    /* 기본 정보 */
    bodyRows.push(tbl([1500, 2900, 1500, 3738], [
      tr([cell("진단번호", 1500, { fill: "F3F4F6", b: 1 }), cell("KF-DG-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-4), 2900),
        cell("진단 일시", 1500, { fill: "F3F4F6", b: 1 }), cell(stampOf(d.issuedAt), 3738)]),
      tr([cell("부서", 1500, { fill: "F3F4F6", b: 1 }), cell(dpt, 2900),
        cell("작성자", 1500, { fill: "F3F4F6", b: 1 }), cell(nm, 3738)]),
      tr([cell("진단 방식", 1500, { fill: "F3F4F6", b: 1 }),
        cell("5문항 자기기입식 · 문항별 배점 합계 100점 — 같은 답이면 같은 점수가 나옵니다. 결과는 이 브라우저에서만 계산됩니다.", W_TW - 1500, { span: 3, sz: 16 })])
    ]));

    /* 1. 종합 준비도 */
    bodyRows.push(para(run("1. 종합 준비도 — " + stxt + " · " + gtxt + " (" + d.answered + " / " + d.total + " 응답)", { b: 1, sz: 20 }),
      { before: 220, after: 60, border: true, keep: true }));
    bodyRows.push(tbl([1800, W_TW - 1800], [
      tr([cell("준비도 점수", 1800, { fill: "F3F4F6", b: 1 }),
        cell((d.score == null ? "—" : String(d.score)) + " / 100 점  ·  등급 " + gtxt, W_TW - 1800, { sz: 22, b: 1 })]),
      tr([cell("진단 요약", 1800, { fill: "F3F4F6", b: 1 }),
        cell(d.grade ? d.grade.advice : "남은 문항을 고르면 등급과 조언이 나옵니다.", W_TW - 1800, { sz: 17 })]),
      tr([cell("보완 우선", 1800, { fill: "F3F4F6", b: 1 }),
        cell(d.lows.length ? d.lows.join(" · ") : "응답 전", W_TW - 1800, { sz: 17 })]),
      tr([cell("환경 적합", 1800, { fill: "F3F4F6", b: 1 }), cell(d.env, W_TW - 1800, { sz: 17 })])
    ]));

    /* 2. 문항별 응답 */
    bodyRows.push(para(run("2. 문항별 응답", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var arows = [tr([
      cell("No", 500, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("진단 항목", 1800, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("우리 팀 응답", W_TW - 3700, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("배점", 700, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("획득", 700, { fill: "F3F4F6", b: 1, align: "center", valign: "center" })
    ], { header: true })];
    d.answers.forEach(function (a) {
      arows.push(tr([
        cell(String(a.no), 500, { align: "center" }),
        cell(a.icon + " " + a.key, 1800, { b: 1 }),
        cell(a.pick ? (a.pickLabel + " — " + a.pickSub) : "미응답", W_TW - 3700),
        cell(a.max + "점", 700, { align: "center" }),
        cell(a.pick ? a.pts + "점" : "—", 700, { align: "center", b: !!a.pick, color: a.pick ? "047857" : "6B7280" })
      ]));
    });
    bodyRows.push(tbl([500, 1800, W_TW - 3700, 700, 700], arows));
    bodyRows.push(para(run("배점은 선택지마다 고정되어 있습니다 — 점수를 올리려 답을 바꾸기보다, 낮은 항목이 무엇을 뜻하는지 보세요.", { sz: 15, color: "4B5563" }), { before: 60, after: 40 }));

    /* 3. 추천 */
    bodyRows.push(para(run("3. 추천 하네스 기능과 실행 순서", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var rrows = [tr([
      cell("순위", 600, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("추천 기능", 2300, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("왜 이 기능인가", 3200, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("첫 실행", W_TW - 6100, { fill: "F3F4F6", b: 1, align: "center", valign: "center" })
    ], { header: true })];
    d.recs.forEach(function (r) {
      rrows.push(tr([
        cell(r.rank + "순위", 600, { align: "center", b: 1 }),
        cell(r.icon + " " + r.name + "\n" + r.where, 2300, { b: 1, sz: 16 }),
        cell(r.why, 3200, { sz: 16 }),
        cell(r.first + "\n" + shortUrl(r.url), W_TW - 6100, { sz: 16 })
      ]));
    });
    bodyRows.push(tbl([600, 2300, 3200, W_TW - 6100], rrows));

    /* 4. 4주 */
    bodyRows.push(para(run("4. 4주 실행 계획 (제안)", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var wrows = [tr([
      cell("주차", 800, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("할 일", W_TW - 3300, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("확인 지표", 2500, { fill: "F3F4F6", b: 1, align: "center", valign: "center" })
    ], { header: true })];
    d.weeks.forEach(function (w) {
      wrows.push(tr([
        cell(w.week, 800, { align: "center", b: 1 }),
        cell(w.title + "\n" + w.task, W_TW - 3300, { sz: 16 }),
        cell(w.metric, 2500, { sz: 16, color: "1F2937" })
      ]));
    });
    bodyRows.push(tbl([800, W_TW - 3300, 2500], wrows));

    /* 5. 보안·환경 */
    bodyRows.push(para(run("5. 보안·환경 확인", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    bodyRows.push(tbl([1500, 2400, 1500, W_TW - 5400], [
      tr([cell("처리 위치", 1500, { fill: "F3F4F6", b: 1 }),
        cell("이 브라우저(클라이언트) — 파일 업로드 0건 · 서버 전송 0B. 진단·발급 과정에서 외부로 나간 데이터가 없습니다.", W_TW - 1500, { span: 3, sz: 16 })]),
      tr([cell("외부 전송", 1500, { fill: "F3F4F6", b: 1 }), cell(num(d.zeroBytes) + " B", 2400),
        cell("실행 환경", 1500, { fill: "F3F4F6", b: 1 }), cell(d.ua + " · " + d.view, W_TW - 5400, { sz: 16 })]),
      tr([cell("수집·보관", 1500, { fill: "F3F4F6", b: 1 }),
        cell("없음 — 부서명·작성자는 이 문서에만 인쇄되며 서버에 저장되지 않습니다.", W_TW - 1500, { span: 3, sz: 16 })])
    ]));

    /* 6. 안내 */
    bodyRows.push(para(run("6. 안내", { b: 1, sz: 20 }), { before: 180, after: 50, border: true, keep: true }));
    bodyRows.push(para(run("· 이 결과서는 부서가 스스로 점검한 참고 자료입니다 — 공식 평가·인증·감사 결과가 아니며, 제출용 증빙으로 쓸 수 없습니다.", { sz: 15, color: "1F2937" }), { after: 20 }));
    bodyRows.push(para(run("· 점수는 다섯 문항의 자기기입 응답을 그대로 합산한 값입니다. 실제 업무 성과·보안 수준을 측정한 것이 아닙니다.", { sz: 15, color: "1F2937" }), { after: 20 }));
    bodyRows.push(para(run("· 같은 화면에서 다시 진단하면 그 시점의 응답으로 새로 만들어집니다(기존 파일은 바뀌지 않음).", { sz: 15, color: "1F2937" }), { after: 120 }));

    /* 서명 */
    bodyRows.push(tbl([W_TW / 2, W_TW / 2], [
      tr([cell("부서 담당", W_TW / 2, { fill: "F3F4F6", b: 1, align: "center" }),
        cell("부서장 확인", W_TW / 2, { fill: "F3F4F6", b: 1, align: "center" })], { header: true }),
      tr([cell(d.author || "", W_TW / 2, { align: "center" }),
        cell("", W_TW / 2, { align: "center" })])
    ]));
    bodyRows.push(para(run("KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/ · 진단 코드 " + d.code +
      " · 브라우저 로컬 생성(UTF-8) · 외부 전송 " + num(d.zeroBytes) + "B", { sz: 14, color: "374151" }), { before: 160, after: 0 }));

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
      "<w:sz w:val='19'/><w:szCs w:val='19'/></w:rPr></w:style>" +
      "<w:style w:type='table' w:styleId='TableNormal'><w:name w:val='Table Normal'/><w:rPr><w:sz w:val='17'/></w:rPr></w:style>" +
      "</w:styles>" +
      "<w:body>" + bodyRows.join("") +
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
  function flash(msg, warn) {
    var el = $("#dgMsg");
    if (!el) return;
    el.textContent = msg;
    el.className = "dg-msg show" + (warn ? " warn" : "");
    clearTimeout(flash.t);
    flash.t = setTimeout(function () { el.className = "dg-msg"; }, 9000);
  }
  function baseName(d) {
    var who = d.dept ? "_" + d.dept.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_현업도입_자가진단_결과서" + who + "_" + ymdOf(d.issuedAt) + "_" +
      pad(d.issuedAt.getHours()) + pad(d.issuedAt.getMinutes());
  }

  function issueWml() {
    var d = collect();
    var xml = "\ufeff" + wmlDoc(d);
    var gd = gateDoc(xml, "wml", "현업 도입 자가진단 결과서");
    xml = gd.text;
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    flash("결과서를 내려받았습니다 — 워드에서 바로 열립니다. 형식 경고가 뜨면 [예]를 누르거나, 아래 「한글용 .doc」을 받으세요. · 브라우저 로컬 생성 · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + ".doc", xml: xml, data: d, gate: gd.gate };
  }
  function issueHtmlDoc() {
    var d = collect();
    var html = htmlDoc(d);
    var gd = gateDoc(html, "html", "현업 도입 자가진단 결과서");
    html = gd.text;
    download(baseName(d) + "_한글용.doc", html, "application/msword;charset=utf-8");
    flash("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 워드에서도 그대로 열립니다. · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + "_한글용.doc", html: html, data: d, gate: gd.gate };
  }
  function printDiag() {
    var d = collect();
    var w = window.open("", "_blank");
    if (!w) { flash("팝업이 막혔습니다 — 주소창 오른쪽의 팝업 허용을 눌러 주세요.", true); return; }
    w.document.write(htmlDoc(d));  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) {} }, 300);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 인쇄 창 focus·print 실패를 의도적으로 무시(팝업 차단 등)
  }

  /* ─────────────────────────────── 화면 ─────────────────────────────── */
  function qCard(q) {
    var opts = q.opts.map(function (o) {
      return '<button type="button" class="dg-opt" data-q="' + q.no + '" data-k="' + o.k + '" aria-pressed="false">' +
        "<b>" + esc(o.t) + "</b><i>" + esc(o.s) + "</i></button>";
    }).join("");
    return '<article class="dg-q" data-q="' + q.no + '">' +
      '<p class="dg-qt"><span class="dg-no">' + q.no + "</span>" +
      "<span><b>" + esc(q.icon + " " + q.key) + "</b> " + esc(q.q) + "</span></p>" +
      '<div class="dg-opts" role="group" aria-label="' + esc(q.key) + ' 선택">' + opts + "</div></article>";
  }

  function paintOptions() {
    $$("#dgList .dg-opt").forEach(function (b) {
      var on = ans[+b.dataset.q] === b.dataset.k;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function paintRecs(d) {
    var box = $("#dgRecs");
    if (!box) return;
    box.innerHTML = d.recs.map(function (r) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      return '<a class="dg-rec" href="' + r.where + '">' +
        '<span class="dg-rk">' + r.rank + "순위</span>" +
        "<b>" + esc(r.icon + " " + r.name) + "</b>" +
        "<i>" + esc(r.why) + "</i>" +
        '<span class="dg-go">' + esc(RECS[r.key].go) + "</span></a>";
    }).join("");
  }

  function paint() {
    var d = collect();
    var sc = $("#dgScore"), gr = $("#dgGrade"), bar = $("#dgBar"), cnt = $("#dgCount"), why = $("#dgWhy");

    if (sc) sc.textContent = d.score == null ? "—" : String(d.score);
    if (gr) {
      gr.textContent = d.grade
        ? (d.grade.key + " " + d.grade.label + " · " + d.answered + "/5 응답")
        : ("5문항 중 " + d.answered + "문항 응답 — 점수 확정 전");
      gr.className = "dg-grade" + (d.grade ? " g" + d.grade.key : "");
    }
    if (bar) {
      var pct = d.score == null ? Math.round(d.partial / MAX * 100) : d.score;
      bar.style.transform = "scaleX(" + Math.max(0, Math.min(1, pct / 100)) + ")";
      bar.parentNode.className = "dg-track" + (d.grade ? " g" + d.grade.key : " partial");
    }
    if (cnt) cnt.textContent = d.answered + " / 5 응답";
    if (why) why.textContent = d.summary;

    paintOptions();
    paintRecs(d);
    var p = $("#dgPaper");
    if (p) p.innerHTML = body(d, false);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
  }

  function resetAll() {
    ans = {};
    saveAns();
    paint();
    flash("응답을 지웠습니다 — 다섯 문항을 다시 고르면 새로 계산합니다.", false);
  }

  function init() {
    var list = $("#dgList");
    if (!list) return;
    list.innerHTML = QUESTIONS.map(qCard).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    list.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest(".dg-opt") : null;
      if (!b) return;
      var no = +b.dataset.q;
      ans[no] = b.dataset.k;
      saveAns();
      paint();
    });

    var rb = $("#dgReset");
    if (rb) rb.addEventListener("click", resetAll);

    var f = loadJSON(FORM_KEY, {});
    var dept = $("#dgDept"), author = $("#dgAuthor");
    if (dept && f.dept) dept.value = f.dept;
    if (author && f.author) author.value = f.author;
    function keep() {
      saveJSON(FORM_KEY, { dept: dept ? dept.value : "", author: author ? author.value : "" });
      paint();
    }
    if (dept) dept.addEventListener("input", keep);
    if (author) author.addEventListener("input", keep);

    var bDoc = $("#dgDoc"), bHwp = $("#dgHwp"), bPrint = $("#dgPrint");
    if (bDoc) bDoc.addEventListener("click", function () { issueWml(); });
    if (bHwp) bHwp.addEventListener("click", function () { issueHtmlDoc(); });
    if (bPrint) bPrint.addEventListener("click", printDiag);

    loadAns();
    paint();
  }

  window.KOFIU_DIAG = {
    QUESTIONS: QUESTIONS,
    GRADES: GRADES,
    score: score,
    data: collect,
    html: function () { return htmlDoc(collect()); },
    wordml: function () { return "\ufeff" + wmlDoc(collect()); },
    issueWml: issueWml,
    issueHtmlDoc: issueHtmlDoc,
    reset: resetAll,
    paint: paint
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
