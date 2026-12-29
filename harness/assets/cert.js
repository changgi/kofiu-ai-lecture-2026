/*!
 * kofiu-cert.js — 🎓 특강 이수 확인서·실습 결과 요약서(.doc) · ⚡ 60초 KoFIU AI 보안·실무 핵심 퀴즈
 * ---------------------------------------------------------------------------------------------
 * ① 60초 퀴즈 — 5문항(망분리 · 0바이트 마스킹 · R1~R13 · 특금법 조문 · 결재 전 검증).
 *    보기를 누르면 그 자리에서 채점·해설. 결과는 이 브라우저의 localStorage(kofiu.quiz60.v1)에만.
 * ② 이수 확인서 — 소속(부서)·성명(선택) + 실습 미션 5종 완료 현황 + 퀴즈 자가진단 결과를
 *    A4 .doc(WordprocessingML · UTF-8 BOM)로 이 브라우저에서 조립해 Blob 으로 내려받는다.
 *    서버 요청 0건 · 업로드 0건 · 수집·보관 없음. 입력값은 이 PC의 localStorage 에만 저장된다.
 *    (한글·워드 구버전 호환용으로 HTML 기반 .doc 도 함께 제공 — 같은 데이터·같은 조판)
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var pad = function (n) { return String(n).padStart(2, "0"); };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };
  var KST = "Asia/Seoul";

  var QUIZ_KEY = "kofiu.quiz60.v1";
  var FORM_KEY = "kofiu.cert.form.v1";
  var MS_KEY = "kofiu.missions.v2";
  var CODE_KEY = "kofiu.cert.code.v1";

  /* ─────────────────────────────── ⚡ 60초 퀴즈 데이터 ─────────────────────────────── */
  var QUIZ = [
    {
      no: 1, key: "망분리", icon: "🔒",
      q: "망분리 환경 — 업무망 PC의 고객 거래 원장을 정리하려 합니다. 오늘 기준으로 맞는 절차는?",
      opts: [
        "업무망 브라우저에서 클라우드 AI에 원본을 그대로 붙여 넣는다.",
        "업무망 원본은 그대로 두고, 인터넷망에서는 개인정보를 가명·마스킹한 데이터만 AI에 쓴다.",
        "USB로 인터넷망 PC에 옮긴 뒤 원본 그대로 클라우드 AI에 올린다."
      ],
      a: 2,
      why: "망분리는 물리적 경계입니다. 업무망 자료는 <b>그대로</b> 인터넷망으로 건너갈 수 없고, 반입·반출 절차와 보안성 검토를 거칩니다. 개인정보는 넣기 전에 마스킹하고, 클라우드 AI에는 가명 데이터만 넣습니다. USB로 옮겨 그대로 올리면 경계를 넘긴 것은 같습니다.",
      links: [["#masker", "0바이트 마스킹 바로 하기"], ["../faq/#q2", "FAQ 폐쇄망·반입"]]
    },
    {
      no: 2, key: "0바이트", icon: "🛡️",
      q: "「0바이트 마스킹」에서 0바이트가 뜻하는 것은?",
      opts: [
        "마스킹한 결과 파일의 크기가 0바이트가 된다.",
        "원문을 완전히 지워서 되돌릴 수 없게 만든다.",
        "마스킹하는 동안 이 브라우저에서 서버로 나간 바이트가 0 — 파일은 내 PC 안에서만 처리된다."
      ],
      a: 3,
      why: "결과 파일은 정상 크기로 저장됩니다. 0바이트는 <b>외부 전송량</b>입니다 — 네트워크 탭에 남는 요청이 0건이고, 가명↔원문 매핑표는 이 PC에만 남습니다. 그래서 답을 받은 뒤 이 브라우저에서 <b>역복원</b>할 수 있습니다.",
      links: [["#masker", "#masker 3단계"], ["../faq/#q1", "FAQ 0바이트 증명"]]
    },
    {
      no: 3, key: "R1~R13", icon: "🔍",
      q: "분석 결과에 <b>R1b · CRITICAL · 신한·농협</b>이 떴습니다. 이 경보의 의미는?",
      opts: [
        "같은 사람이 짧은 시간에 여러 기관 ATM을 옮겨 다니며 인출한 ‘다기관 ATM 연쇄 인출’ — STR 검토 후보.",
        "두 은행 시스템의 단순 오류로, 조치할 것이 없다.",
        "이미 STR 보고가 끝난 건이라 참고용으로만 본다."
      ],
      a: 1,
      why: "R1b는 <b>다기관 ATM 연쇄 인출</b> 규칙입니다(근거 특금법 제4조). 경보는 STR 대상 <b>확정</b>이 아니라 사람이 검토할 후보이고, 규칙 코드·근거 조문·원거래가 함께 붙습니다. 최종 판단과 보고 의무는 보고책임자에게 있습니다.",
      links: [["#analyzer", "무전송 분석기"], ["#explorer", "탐지규칙 13개"]]
    },
    {
      no: 4, key: "특금법 조문", icon: "⚖️",
      q: "특정금융정보법 조문과 보고의 연결로 맞는 것은?",
      opts: [
        "제4조 = 고액현금거래보고(CTR) · 제4조의2 = 의심거래보고(STR)",
        "제4조 = 의심거래보고(STR) · 제4조의2 = 고액현금거래보고(CTR — 1천만원 이상 현금, 30일 이내)",
        "제5조의2 = 의심거래보고(STR)"
      ],
      a: 2,
      why: "제4조가 <b>STR</b>(불법재산 등이 의심되는 거래를 지체 없이 FIU 원장에게 보고), 제4조의2가 <b>CTR</b>(1천만원 이상 현금등을 30일 이내 보고)입니다. 제5조의2는 <b>고객확인(CDD)</b>입니다. 조문을 바꿔 쓰면 결재 문서에서 바로 지적됩니다.",
      links: [["#explorer", "법령 63조문 탐색기"], ["../faq/#q5", "FAQ 법령 근거"]]
    },
    {
      no: 5, key: "결재 전 검증", icon: "📄",
      q: "AI가 만든 STR 초안을 결재에 올리기 전, 반드시 해야 할 일은?",
      opts: [
        "문장을 더 세련되게 다듬어 읽기 좋게 만든다.",
        "더 큰 모델로 바꿔 초안을 다시 생성한다.",
        "경보별 규칙 코드·근거 조문·원거래를 원문과 대조하고, 유지·오탐·보류 판단을 사람이 남긴다."
      ],
      a: 3,
      why: "도구는 규칙 기반으로 <b>후보</b>를 만들 뿐입니다. 초안의 숫자·조문·거래를 원문과 대조하고, 경보마다 <b>유지·오탐·보류</b> 판단을 남겨야 결재 문서가 됩니다. 판단의 책임은 도구가 아니라 사람에게 있습니다.",
      links: [["#analyzer", "STR 초안 만들기"], ["../prompts/#p08", "P08 규칙 검증 리뷰"]]
    }
  ];

  /* ─────────────────────────────── 상태 ─────────────────────────────── */
  var qst = {};                     // { "1": {pick, ok, at} }
  var qTimer = 0;

  function loadJSON(key, dflt) {
    try { var v = JSON.parse(localStorage.getItem(key) || "null"); return v == null ? dflt : v; }
    catch (e) { return dflt; }
  }
  function saveJSON(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* 저장 불가 시 이번 방문만 */ } }

  function clockOf(d) { d = d || new Date(); return pad(d.getHours()) + ":" + pad(d.getMinutes()); }
  function stampOf(d) {
    d = d || new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " +
      pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST";
  }
  function ymdOf(d) { d = d || new Date(); return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }

  function quizAnswered() { return QUIZ.filter(function (q) { return qst[q.no]; }).length; }
  function quizCorrect() { return QUIZ.filter(function (q) { return qst[q.no] && qst[q.no].ok; }).length; }

  function quizLoad() {
    var o = loadJSON(QUIZ_KEY, {});
    QUIZ.forEach(function (q) {
      var v = o && o[q.no];
      if (v && typeof v.pick === "number") qst[q.no] = { pick: v.pick, ok: v.pick === q.a, at: v.at || 0 };
    });
  }
  function quizSave() {
    var o = {};
    QUIZ.forEach(function (q) { if (qst[q.no]) o[q.no] = { pick: qst[q.no].pick, ok: qst[q.no].ok, at: qst[q.no].at }; });
    saveJSON(QUIZ_KEY, o);
  }

  /* ─────────────────────────────── 퀴즈 화면 ─────────────────────────────── */
  function qCard(q) {
    var st = qst[q.no];
    var opts = q.opts.map(function (t, i) {
      return '<button class="q60-opt" type="button" data-i="' + (i + 1) + '">' +
        '<span class="q60-mk" aria-hidden="true">' + (i + 1) + "</span>" +
        '<span class="q60-ot">' + t + "</span></button>";
    }).join("");
    var links = (q.links || []).map(function (l) {
      return '<a href="' + l[0] + '">' + esc(l[1]) + " →</a>";
    }).join("");
    return '<article class="q60" data-q="' + q.no + '" data-a="' + q.a + '">' +
      '<div class="q60-hd"><span class="q60-no">' + pad(q.no) + "</span>" +
      '<div><span class="q60-k">' + q.icon + " " + esc(q.key) + "</span>" +
      '<p class="q60-qt">' + q.q + "</p></div></div>" +
      '<div class="q60-opts">' + opts + "</div>" +
      '<div class="q60-fb" role="status"><div class="q60-r"></div><p class="q60-why">' + q.why + "</p>" +
      '<div class="q60-ln"><span>바로 해보기</span>' + links + "</div></div></article>";
  }

  function paintQuiz() {
    var answered = quizAnswered(), correct = quizCorrect();
    var bar = $("#q60Bar"), cnt = $("#q60Count"), sc = $("#q60Score"), msg = $("#q60Msg");
    if (bar) bar.style.transform = "scaleX(" + (answered / QUIZ.length).toFixed(4) + ")";
    if (cnt) cnt.textContent = answered + " / 5 응답";
    if (sc) sc.textContent = correct + " / 5";
    if (msg) {
      var t;
      if (answered === 0) t = "다섯 문항 · 약 60초. 보기를 누르면 <b>바로 채점</b>하고 해설을 폅니다.";
      else if (answered < QUIZ.length) t = "남은 " + (QUIZ.length - answered) + "문항을 마치면 이해도 점수가 확정됩니다.";
      else if (correct === 5) t = "<b>실무 준비 완료</b> — 오늘 배운 경계를 그대로 쓰시면 됩니다. 아래 확인서에 이 결과가 자동으로 담깁니다.";
      else if (correct === 4) t = "<b>한 문항만 복습하면 됩니다</b> — 틀린 문항의 해설 링크가 그 자리로 데려갑니다.";
      else if (correct === 3) t = "<b>핵심 두 문항이 남았습니다</b> — 해설 링크를 눌러 한 번씩만 확인하세요.";
      else t = "<b>괜찮습니다</b> — 틀린 문항의 해설이 그대로 오늘의 복습입니다. 링크를 눌러 직접 해보세요.";
      msg.innerHTML = t;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
    $$("#q60List .q60").forEach(function (art) {
      var q = +art.dataset.q, st = qst[q], qq = QUIZ[q - 1];
      art.classList.toggle("done", !!st);
      art.classList.toggle("ok", !!(st && st.ok));
      art.classList.toggle("ng", !!(st && !st.ok));
      $$(".q60-opt", art).forEach(function (b) {
        var i = +b.dataset.i;
        b.disabled = !!st;
        b.classList.toggle("right", !!st && i === qq.a);
        b.classList.toggle("wrong", !!st && st.pick === i && !st.ok);
        b.classList.toggle("pick", !!st && st.pick === i);
        b.classList.toggle("dim", !!st && i !== qq.a && st.pick !== i);
      });
      var fb = $(".q60-fb", art), r = $(".q60-r", art);
      if (fb) {
        fb.classList.toggle("show", !!st);
        fb.classList.toggle("ok", !!(st && st.ok));
        fb.classList.toggle("ng", !!(st && !st.ok));
      }
      if (r && st) r.innerHTML = st.ok  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        ? '<span class="q60-ck ok">✓</span> 정답입니다'
        : '<span class="q60-ck ng">✕</span> 정답은 ' + qq.a + "번 — 해설을 읽고 링크로 한 번만 더";
    });
  }

  function answer(qNo, pick) {
    var q = QUIZ[qNo - 1];
    if (!q || qst[qNo]) return;
    qst[qNo] = { pick: pick, ok: pick === q.a, at: Date.now() };
    quizSave();
    paintQuiz();
    paintCert();
    var art = $('#q60List .q60[data-q="' + qNo + '"]');
    if (art && !qst[qNo].ok) setTimeout(function () { try { art.scrollIntoView({ behavior: "smooth", block: "nearest" }); } catch (e) {} }, 60);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
  }

  function quizReset() {
    qst = {};
    try { localStorage.removeItem(QUIZ_KEY); } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 저장소 사용 불가(사생활 모드 등) 시 조용히 건너뛰는 의도적 가드
    paintQuiz();
    paintCert();
  }

  /* ─────────────────────────────── 실습 미션 상태 읽기 ─────────────────────────────── */
  var FALLBACK_MISSIONS = [
    { id: 1, icon: "🛡️", name: "지운다", title: "민감정보 0바이트 마스킹" },
    { id: 2, icon: "🔍", name: "찾는다", title: "R1~R13로 여섯 기관 이상거래 탐지" },
    { id: 3, icon: "🏛️", name: "넓힌다", title: "다른 기관 업무로 1클릭 전환" },
    { id: 4, icon: "📄", name: "보고한다", title: "공문서 보고서(.doc) 원클릭" },
    { id: 5, icon: "🔄", name: "돌려쓴다", title: "프롬프트 결합 → 0바이트 복원" }
  ];

  function missionMeta() {
    var live = window.KOFIU_MISSIONS && window.KOFIU_MISSIONS.MISSION_LIST;
    if (live && live.length === 5) {
      return live.map(function (m) { return { id: m.id, icon: m.icon, name: m.name, title: m.title }; });
    }
    return FALLBACK_MISSIONS;
  }
  function missionRaw() {
    var o = loadJSON(MS_KEY, {});
    return (o && o.done) || {};
  }
  function missionRows() {
    var raw = missionRaw();
    return missionMeta().map(function (m) {
      var d = raw[m.id] || null;
      return {
        id: m.id, icon: m.icon, name: m.name, title: m.title,
        done: !!d, at: d ? new Date(d.at) : null, ev: d ? String(d.ev || "") : ""
      };
    });
  }
  function zeroBytes() {
    try {
      var z = window.KOFIU_0B;
      var s = z && z.snapshot ? z.snapshot() : null;
      return s && s.net ? Number(s.net.bytes) || 0 : 0;
    } catch (e) { return 0; }
  }
  function missionCode() {
    var o = loadJSON(MS_KEY, {});
    return (o && o.code) || "";
  }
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
  /* 발급 코드 — 미션 기록이 없어도 같은 코드를 쓴다(미리보기와 내려받은 문서가 어긋나지 않게).
     localStorage 를 못 쓰는 환경(사생활 보호 모드·저장소 차단)에서도 이 탭 안에서는 고정되도록 메모리 값을 함께 둔다. */
  var memCode = null;
  function certCode() {
    var today = ymdOf();
    if (memCode && memCode.day === today) return memCode.code;
    var o = loadJSON(CODE_KEY, null);
    if (o && o.code && o.day === today) { memCode = o; return o.code; }
    var code = "C" + today.slice(2) + "-" + codeChars(8);
    memCode = { code: code, day: today };
    saveJSON(CODE_KEY, memCode);
    return code;
  }

  /* ─────────────────────────────── 확인서 데이터 ─────────────────────────────── */
  function collect() {
    var rows = missionRows();
    var done = rows.filter(function (r) { return r.done; }).length;
    var qrows = QUIZ.map(function (q) {
      var st = qst[q.no];
      return { no: q.no, key: q.key, pick: st ? st.pick : 0, a: q.a, ok: !!(st && st.ok), answered: !!st };
    });
    var issued = new Date();
    var code = missionCode() || certCode();
    var dept = ($("#ctDept") || {}).value || "";
    var name = ($("#ctName") || {}).value || "";
    return {
      issuedAt: issued,
      dept: dept.trim(),
      name: name.trim(),
      missions: rows, missionDone: done, missionTotal: rows.length,
      quiz: qrows, quizAnswered: quizAnswered(), quizCorrect: quizCorrect(),
      code: code,
      zeroBytes: zeroBytes(),
      ua: (navigator.userAgent.match(/(Chrome|Firefox|Safari|Edg)\/[\d.]+/) || ["브라우저"])[0],
      view: innerWidth + "×" + innerHeight,
      host: location.host
    };
  }

  /* ─────────────────────────────── 확인서 — HTML 조판(미리보기·인쇄·한글용 .doc 공용) ─────────────────────────────── */
  function certBody(d, forDoc) {
    var dpt = d.dept || "—";
    var nm = d.name || "미기재";
    var mrows = d.missions.map(function (m) {
      return "<tr><td class='c'>" + m.id + "</td><td><b>" + esc(m.icon + " " + m.name) + "</b></td>" +
        "<td>" + esc(m.title) + "</td>" +
        "<td class='c'>" + (m.done ? "완료 " + clockOf(m.at) : "미완료") + "</td>" +
        "<td class='ev'>" + esc(m.done ? (m.ev || "실행 확인") : "—") + "</td></tr>";
    }).join("");
    var qrows = d.quiz.map(function (q) {
      var res = q.answered ? (q.ok ? "○" : "✕") : "—";
      return "<tr><td class='c'>" + q.no + "</td><td>" + esc(q.key) + "</td>" +
        "<td class='c'>" + (q.answered ? q.pick + "번" : "미응답") + "</td>" +
        "<td class='c'>" + q.a + "번</td>" +
        "<td class='c " + (q.answered ? (q.ok ? "ok" : "ng") : "") + "'>" + res + "</td></tr>";
    }).join("");
    var grade = d.quizAnswered === 5
      ? (d.quizCorrect === 5 ? "실무 준비 완료" : d.quizCorrect >= 3 ? "핵심 이해 — 1~2문항 복습 권장" : "복습 필요 — 해설 링크로 재확인")
      : (d.quizAnswered ? "진행 중 (" + d.quizAnswered + "/5 응답)" : "미응답 — 특강 전 자가진단 권장");
    var head = forDoc ? "" :
      "<div class='stamp'>연습용</div>";
    return head +
      (forDoc ? "<h1" : "<h2 class='doc-t'") + ">특강 이수 확인서 · 실습 결과 요약서" + (forDoc ? "</h1>" : "</h2>") +
      "<p class='sub'>2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」</p>" +
      "<table class='meta'><tbody>" +
      "<tr><th>발급번호</th><td>" + esc("KF-AI-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-6)) + "</td>" +
      "<th>발급 일시</th><td>" + esc(stampOf(d.issuedAt)) + "</td></tr>" +
      "<tr><th>소속(부서)</th><td>" + esc(dpt) + "</td><th>성명</th><td>" + esc(nm) + "</td></tr>" +
      "<tr><th>교육</th><td colspan='3'>2026-12-21(월) 14:00–16:00 · 온나라 PC영상회의 · 강사 송창기(국가기록원 기록관리교육센터)</td></tr>" +
      "</tbody></table>" +
      "<h2>1. 실습 미션 5종 — " + d.missionDone + " / " + d.missionTotal + " 완료</h2>" +
      "<table class='grid'><thead><tr><th style='width:5%'>No</th><th style='width:13%'>구분</th><th style='width:31%'>실습 미션</th>" +
      "<th style='width:14%'>상태</th><th>확인 근거(자동 측정값)</th></tr></thead><tbody>" + mrows + "</tbody></table>" +
      "<p class='note'>자동 채점은 이 브라우저에서 실제로 실행된 결과만 읽습니다 — 클릭만으로는 완료되지 않습니다.</p>" +
      "<h2>2. 「60초 핵심 퀴즈」 자가진단 — " + d.quizCorrect + " / 5 정답 (" + d.quizAnswered + " / 5 응답) · " + esc(grade) + "</h2>" +
      "<table class='grid'><thead><tr><th style='width:6%'>문항</th><th style='width:30%'>주제</th><th style='width:14%'>내 답</th>" +
      "<th style='width:14%'>정답</th><th>결과</th></tr></thead><tbody>" + qrows + "</tbody></table>" +
      "<h2>3. 보안·환경 확인</h2>" +
      "<table class='meta'><tbody>" +
      "<tr><th>처리 위치</th><td colspan='3'>이 브라우저(클라이언트) — 파일 업로드 0건 · 서버 전송 0B. 발급 과정에서 외부로 나간 데이터가 없습니다.</td></tr>" +
      "<tr><th>외부 전송</th><td>" + num(d.zeroBytes) + " B</td><th>실행 환경</th><td>" + esc(d.ua + " · " + d.view) + "</td></tr>" +
      "<tr><th>수집·보관</th><td colspan='3'>없음 — 소속·성명은 이 문서에만 인쇄되며 서버에 저장되지 않습니다.</td></tr>" +
      "</tbody></table>" +
      "<h2>4. 안내</h2>" +
      "<p class='note2'>· 이 확인서는 <b>2026-12-21 특강 실습 체험용</b>으로 자동 발급된 요약서이며, <b>공식 수료증이 아닙니다</b>. 제출·증빙용으로 쓸 수 없습니다.<br>" +
      "· 위 기록은 수강생의 브라우저에서 자동 채점된 결과를 그대로 옮긴 것이며, 사람의 확인·서명을 대체하지 않습니다.<br>" +
      "· 같은 화면에서 다시 발급하면 그 시점의 상태로 새로 만들어집니다(기존 파일은 바뀌지 않음).</p>" +
      "<table class='sign'><tbody><tr><th>수강생 확인(서명)</th><th>발급 확인</th></tr>" +
      "<tr><td class='sig'>" + esc(nm === "미기재" ? "" : nm) + "</td><td class='sig'>KoFIU 실무 하네스 · 자동 발급 · " + esc(d.code) + "</td></tr></tbody></table>" +
      "<p class='foot'>KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/ · 발급 코드 " + esc(d.code) +
      " · 브라우저 로컬 생성(UTF-8) · 외부 전송 " + num(d.zeroBytes) + "B</p>";
  }

  var HTML_CSS =
    "@page{size:A4;margin:18mm 16mm}" +
    "body{font-family:'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif;color:#111;line-height:1.5;margin:0}" +
    "h1{font-size:19pt;text-align:center;letter-spacing:-.02em;margin:0 0 3pt}" +
    ".sub{font-size:9pt;text-align:center;color:#374151;margin:0 0 12pt}" +
    "h2{font-size:10.5pt;margin:13pt 0 4pt;padding-top:6pt;border-top:.6pt solid #9CA3AF}" +
    "table{width:100%;border-collapse:collapse;font-size:8.6pt;table-layout:fixed}" +
    "th,td{border:.6pt solid #6B7280;padding:3.4pt 5pt;vertical-align:top;word-break:break-all}" +
    ".meta th{background:#F3F4F6;font-weight:700;text-align:left;width:14%}" +
    ".grid th{background:#F3F4F6;font-weight:700;text-align:center}" +
    ".c{text-align:center}.ok{color:#047857;font-weight:700}.ng{color:#B91C1C;font-weight:700}" +
    ".ev{font-size:8pt;color:#1F2937}" +
    ".note{font-size:7.8pt;color:#4B5563;margin:3pt 0 0}" +
    ".note2{font-size:8pt;color:#1F2937;margin:2pt 0 0;line-height:1.55}" +
    ".sign th{background:#F3F4F6;width:50%;font-size:8.4pt;font-weight:700;text-align:center}" +
    ".sign td{height:34pt;font-size:8.4pt;text-align:center;vertical-align:bottom}" +
    ".foot{border-top:1pt solid #111;margin-top:10pt;padding-top:5pt;font-size:7.6pt;color:#374151}" +
    ".stamp{position:absolute;right:14mm;top:11mm;font-size:8pt;letter-spacing:3pt;color:#B91C1C;border:.8pt solid #B91C1C;padding:2pt 7pt;transform:rotate(-8deg);background:#fff}";

  function htmlDoc(d) {
    return "\ufeff" + "<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>" +
      "<title>KoFIU 특강 이수 확인서 · 실습 결과 요약서</title>" +
      "<style>" + HTML_CSS + "</style></head><body>" + certBody(d, false) + "</body></html>";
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
    if (o.border) pp += "<w:pBdr><w:top w:val='single' w:sz='4' w:space='1' w:color='9CA3AF'/></w:pBdr>";
    pp += '<w:spacing w:before="' + (o.before || 0) + '" w:after="' + (o.after == null ? 60 : o.after) +
      '" w:line="' + (o.line || 252) + '" w:lineRule="auto"/>';
    if (o.align) pp += '<w:jc w:val="' + o.align + '"/>';
    pp += "</w:pPr>";
    /* content 는 run()/여러 run 을 이어 붙인 마크업이다 — 여기서 다시 이스케이프하지 않는다(이중 인코딩 금지) */
    var body = content == null ? "" : content;
    return "<w:p>" + pp + body + "</w:p>";
  }
  function cell(content, width, o) {
    o = o || {};
    /* WordML tcPr 순서: tcW → gridSpan → shd → vAlign */
    var tc = '<w:tcPr><w:tcW w:w="' + width + '" w:type="dxa"/>';
    if (o.span) tc += '<w:gridSpan w:val="' + o.span + '"/>';
    if (o.fill) tc += '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>';
    tc += '<w:vAlign w:val="' + (o.valign || "top") + '"/></w:tcPr>';
    var ps = String(content == null ? "" : content).split("\n").map(function (line) {
      return para(run(line, { sz: o.sz || 17, b: o.b, color: o.color, align: o.align }),
        { after: 0, line: 240 });
    }).join("");
    return "<w:tc>" + tc + (ps || para("", {})) + "</w:tc>";
  }
  function tbl(grid, rows, o) {
    o = o || {};
    var bd = ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (k) {
      return "<w:" + k + " w:val='single' w:sz='" + (o.thin ? 4 : 4) + "' w:space='0' w:color='6B7280'/>";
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
    var dpt = d.dept || "—";
    var nm = d.name || "미기재";
    var grade = d.quizAnswered === 5
      ? (d.quizCorrect === 5 ? "실무 준비 완료" : d.quizCorrect >= 3 ? "핵심 이해 — 1~2문항 복습 권장" : "복습 필요 — 해설로 재확인")
      : (d.quizAnswered ? "진행 중 (" + d.quizAnswered + "/5 응답)" : "미응답 — 특강 전 자가진단 권장");
    var body = [];

    body.push(para(run("특강 이수 확인서 · 실습 결과 요약서 (연습용)", { b: 1, sz: 32 }), { align: "center", after: 40, line: 260 }));
    body.push(para(run("2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」", { sz: 17, color: "374151" }),
      { align: "center", after: 160 }));

    /* 기본 정보 */
    body.push(tbl([1500, 2900, 1500, 3738], [
      tr([cell("발급번호", 1500, { fill: "F3F4F6", b: 1 }), cell("KF-AI-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-6), 2900),
        cell("발급 일시", 1500, { fill: "F3F4F6", b: 1 }), cell(stampOf(d.issuedAt), 3738)]),
      tr([cell("소속(부서)", 1500, { fill: "F3F4F6", b: 1 }), cell(dpt, 2900),
        cell("성명", 1500, { fill: "F3F4F6", b: 1 }), cell(nm, 3738)]),
      tr([cell("교육", 1500, { fill: "F3F4F6", b: 1 }),
        cell("2026-12-21(월) 14:00–16:00 · 온나라 PC영상회의\n강사 송창기(국가기록원 기록관리교육센터)", W_TW - 1500, { span: 3 })])
    ]));

    /* 1. 실습 */
    body.push(para(run("1. 실습 미션 5종 — " + d.missionDone + " / " + d.missionTotal + " 완료", { b: 1, sz: 20 }),
      { before: 220, after: 60, border: true }));
    var mrows = [tr([
      cell("No", 500, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("구분", 900, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("실습 미션", 2900, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("상태", 1200, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("확인 근거(자동 측정값)", W_TW - 5500, { fill: "F3F4F6", b: 1, align: "center", valign: "center" })
    ], { header: true })];
    d.missions.forEach(function (m) {
      mrows.push(tr([
        cell(String(m.id), 500, { align: "center" }),
        cell(m.icon + " " + m.name, 900, { b: 1 }),
        cell(m.title, 2900),
        cell(m.done ? "완료 " + clockOf(m.at) : "미완료", 1200, { align: "center", b: m.done, color: m.done ? "047857" : "6B7280" }),
        cell(m.done ? (m.ev || "실행 확인") : "—", W_TW - 5500, { sz: 16, color: "1F2937" })
      ]));
    });
    body.push(tbl([500, 900, 2900, 1200, W_TW - 5500], mrows));
    body.push(para(run("자동 채점은 이 브라우저에서 실제로 실행된 결과만 읽습니다 — 클릭만으로는 완료되지 않습니다.", { sz: 15, color: "4B5563" }), { before: 60, after: 40 }));

    /* 2. 퀴즈 */
    body.push(para(run("2. 「60초 핵심 퀴즈」 자가진단 — " + d.quizCorrect + " / 5 정답 (" + d.quizAnswered + " / 5 응답) · " + grade,
      { b: 1, sz: 20 }), { before: 180, after: 60, border: true }));
    var qrows = [tr([
      cell("문항", 600, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("주제", 3400, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("내 답", 1400, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("정답", 1400, { fill: "F3F4F6", b: 1, align: "center", valign: "center" }),
      cell("결과", W_TW - 6800, { fill: "F3F4F6", b: 1, align: "center", valign: "center" })
    ], { header: true })];
    d.quiz.forEach(function (q) {
      qrows.push(tr([
        cell(String(q.no), 600, { align: "center" }),
        cell(q.key, 3400),
        cell(q.answered ? q.pick + "번" : "미응답", 1400, { align: "center" }),
        cell(q.a + "번", 1400, { align: "center" }),
        cell(q.answered ? (q.ok ? "○ 정답" : "✕ 오답") : "—", W_TW - 6800,
          { align: "center", b: q.answered, color: q.answered ? (q.ok ? "047857" : "B91C1C") : "6B7280" })
      ]));
    });
    body.push(tbl([600, 3400, 1400, 1400, W_TW - 6800], qrows));

    /* 3. 보안·환경 */
    body.push(para(run("3. 보안·환경 확인", { b: 1, sz: 20 }), { before: 180, after: 60, border: true }));
    body.push(tbl([1500, 2400, 1500, W_TW - 5400], [
      tr([cell("처리 위치", 1500, { fill: "F3F4F6", b: 1 }),
        cell("이 브라우저(클라이언트) — 파일 업로드 0건 · 서버 전송 0B. 발급 과정에서 외부로 나간 데이터가 없습니다.", W_TW - 1500, { span: 3 })]),
      tr([cell("외부 전송", 1500, { fill: "F3F4F6", b: 1 }), cell(num(d.zeroBytes) + " B", 2400),
        cell("실행 환경", 1500, { fill: "F3F4F6", b: 1 }), cell(d.ua + " · " + d.view, W_TW - 5400)]),
      tr([cell("수집·보관", 1500, { fill: "F3F4F6", b: 1 }),
        cell("없음 — 소속·성명은 이 문서에만 인쇄되며 서버에 저장되지 않습니다.", W_TW - 1500, { span: 3 })])
    ]));

    /* 4. 안내 */
    body.push(para(run("4. 안내", { b: 1, sz: 20 }), { before: 180, after: 50, border: true }));
    body.push(para(run("· 이 확인서는 2026-12-21 특강 실습 체험용으로 자동 발급된 요약서이며, 공식 수료증이 아닙니다. 제출·증빙용으로 쓸 수 없습니다.", { sz: 15, color: "1F2937" }), { after: 20 }));
    body.push(para(run("· 위 기록은 수강생의 브라우저에서 자동 채점된 결과를 그대로 옮긴 것이며, 사람의 확인·서명을 대체하지 않습니다.", { sz: 15, color: "1F2937" }), { after: 20 }));
    body.push(para(run("· 같은 화면에서 다시 발급하면 그 시점의 상태로 새로 만들어집니다(기존 파일은 바뀌지 않음).", { sz: 15, color: "1F2937" }), { after: 120 }));

    /* 서명 */
    body.push(tbl([W_TW / 2, W_TW / 2], [
      tr([cell("수강생 확인(서명)", W_TW / 2, { fill: "F3F4F6", b: 1, align: "center" }),
        cell("발급 확인", W_TW / 2, { fill: "F3F4F6", b: 1, align: "center" })], { header: true }),
      tr([cell(nm === "미기재" ? "" : nm, W_TW / 2, { align: "center" }),
        cell("KoFIU 실무 하네스 · 자동 발급", W_TW / 2, { align: "center" })])
    ]));
    body.push(para(run("KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/ · 발급 코드 " + d.code +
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
  function flash(msg, warn) {
    var el = $("#ctMsg");
    if (!el) return;
    el.textContent = msg;
    el.className = "ct-msg show" + (warn ? " warn" : "");
    clearTimeout(flash.t);
    flash.t = setTimeout(function () { el.className = "ct-msg"; }, 9000);
  }
  function baseName(d) {
    var who = d.name ? "_" + d.name.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_특강_이수확인서" + who + "_" + ymdOf(d.issuedAt) + "_" + pad(d.issuedAt.getHours()) + pad(d.issuedAt.getMinutes());
  }

  function issueWml() {
    var d = collect();
    var xml = "\ufeff" + wmlDoc(d);
    var gd = gateDoc(xml, "wml", "이수 확인서");
    xml = gd.text;
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    flash("확인서를 내려받았습니다 — 워드에서 바로 열립니다. 형식 경고가 뜨면 [예]를 누르거나, 아래 「한글용 .doc」을 받으세요. · 브라우저 로컬 생성 · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + ".doc", xml: xml, data: d, gate: gd.gate };
  }
  function issueHtmlDoc() {
    var d = collect();
    var html = htmlDoc(d);
    var gd = gateDoc(html, "html", "이수 확인서");
    html = gd.text;
    download(baseName(d) + "_한글용.doc", html, "application/msword;charset=utf-8");
    flash("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 워드에서도 그대로 열립니다. · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + "_한글용.doc", html: html, data: d, gate: gd.gate };
  }
  function printCert() {
    var d = collect();
    var w = window.open("", "_blank");
    if (!w) { flash("팝업이 막혔습니다 — 주소창 오른쪽의 팝업 허용을 눌러 주세요.", true); return; }
    w.document.write(htmlDoc(d));  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) {} }, 300);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 인쇄 창 focus·print 실패를 의도적으로 무시(팝업 차단 등)
  }

  /* ─────────────────────────────── 화면 ─────────────────────────────── */
  function paintCert() {
    var d = collect();
    var st = $("#ctState");
    if (st) {
      st.innerHTML = "<span><b>실습</b> " + d.missionDone + " / " + d.missionTotal + " 완료</span>" +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        "<span><b>퀴즈</b> " + d.quizCorrect + " / 5 정답 · " + d.quizAnswered + " / 5 응답</span>" +
        "<span><b>외부 전송</b> " + num(d.zeroBytes) + " B</span>" +
        "<span><b>발급 코드</b> " + esc(d.code) + "</span>";
    }
    var p = $("#ctPaper");
    if (p) p.innerHTML = certBody(d, false);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    var note = $("#ctReady");
    if (note) {
      var miss = d.missionTotal - d.missionDone;
      var ql = 5 - d.quizAnswered;
      if (!miss && !ql) note.textContent = "다섯 미션과 다섯 문항을 모두 마쳤습니다 — 지금 발급하면 그대로 담깁니다.";
      else note.textContent = "지금도 발급됩니다 — 미완료 " + miss + "개·미응답 " + ql + "문항은 「미완료/미응답」으로 표시됩니다.";
    }
  }

  function initForm() {
    var f = loadJSON(FORM_KEY, {});
    var dept = $("#ctDept"), name = $("#ctName");
    if (dept && f.dept) dept.value = f.dept;
    if (name && f.name) name.value = f.name;
    function keep() {
      saveJSON(FORM_KEY, { dept: dept ? dept.value : "", name: name ? name.value : "" });
      paintCert();
    }
    if (dept) dept.addEventListener("input", keep);
    if (name) name.addEventListener("input", keep);
  }

  function init() {
    var list = $("#q60List");
    if (list) {
      list.innerHTML = QUIZ.map(qCard).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      list.addEventListener("click", function (e) {
        var b = e.target.closest ? e.target.closest(".q60-opt") : null;
        if (!b || b.disabled) return;
        var art = b.closest(".q60");
        answer(+art.dataset.q, +b.dataset.i);
      });
      var rb = $("#q60Reset");
      if (rb) rb.addEventListener("click", quizReset);
      quizLoad();
      paintQuiz();
    }
    initForm();
    var bDoc = $("#certDoc"), bHwp = $("#certHwp"), bPrint = $("#certPrint");
    if (bDoc) bDoc.addEventListener("click", function () { issueWml(); });
    if (bHwp) bHwp.addEventListener("click", function () { issueHtmlDoc(); });
    if (bPrint) bPrint.addEventListener("click", printCert);
    paintCert();
    qTimer = setInterval(function () { if (!document.hidden) paintCert(); }, 800);
  }

  window.KOFIU_CERT = {
    QUIZ: QUIZ,
    quizState: function () { return { answered: quizAnswered(), correct: quizCorrect(), picks: JSON.parse(JSON.stringify(qst)) }; },
    resetQuiz: quizReset,
    data: collect,
    html: function () { return htmlDoc(collect()); },
    wordml: function () { return "\ufeff" + wmlDoc(collect()); },
    issueWml: issueWml,
    issueHtmlDoc: issueHtmlDoc,
    paint: paintCert
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
