/*!
 * kofiu-plan.js — 📝 현업 AI 적용 계획서(.doc) 생성기
 * ---------------------------------------------------------------------------------------------
 * 부서·담당업무와 우선 적용 과제(실무 프롬프트 12종 · 무전송 분석기 · 0바이트 마스킹 · STR 검토 흐름)를
 * 고르면, ① 적용 목표 ② 우선 적용 과제 ③ 보안 준수 체크리스트(망분리·원문 외부 미전송·개인정보 마스킹)
 * ④ 4주 실행 계획 ⑤ 성과 측정 ⑥ 유의사항 이 담긴 A4 공문서형 .doc(WordprocessingML · UTF-8 BOM)을
 * 이 브라우저에서 조립해 Blob 으로 내려받는다.
 *
 *   서버 요청 0건 · 업로드 0건 · 수집·보관 없음. 입력값은 이 PC의 localStorage(kofiu.plan.form.v1)에만.
 *   한글·워드 구버전 호환용 HTML 기반 .doc 도 함께 제공한다(같은 데이터·같은 조판).
 *
 * 검사용 전역: window.KOFIU_PLAN = { DEPTS, FLOWS, PMETA, choose, data, wordml, html, issueWml, ... }
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var pad = function (n) { return String(n).padStart(2, "0"); };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };

  var KEY_FORM = "kofiu.plan.form.v1";
  var KEY_CODE = "kofiu.plan.code.v1";
  var MAX_PROMPTS = 4;

  /* 특강일 — 계획의 4주는 특강 다음 주 월요일부터 시작한다 */
  var EXAM = new Date(2026, 11, 21, 14, 0, 0);

  /* ─────────────────────────────── 부서·담당업무 5종 ─────────────────────────────── */
  var DEPTS = {
    review: {
      label: "심사분석", sub: "이상거래·STR·자금추적",
      goal: "원본 거래 원장은 이 PC를 떠나지 않게 두고, 우리 부서 거래 엑셀에서 R1~R13 경보 후보를 먼저 뽑은 뒤 사람이 볼 건만 남깁니다. 경보마다 유지·오탐·보류 판단을 기록하고, 통과한 건은 시행령 제7조 ①~⑥ 골격의 심사요지서 초안으로 정리해 보고책임자 검토로 넘깁니다.",
      focus: "경보 후보를 좁히고, 판단 근거를 남기고, 초안 작성 시간을 줄이는 것",
      metric: ["1건당 1차 점검 소요 시간", "경보별 판단(유지·오탐·보류) 기록 누락 0건", "심사요지서 초안 → 결재 소요"],
      rec: { flows: ["analyzer", "strflow"], prompts: ["p01", "p02"] }
    },
    policy: {
      label: "기획·조정", sub: "정책·공문·제도",
      goal: "정책·공문·회의 자료를 결정·기한·담당으로 정리하는 데 AI를 쓰고, 조문·통계를 인용할 때는 원문과 시행일을 함께 확인합니다. 초안은 개조식으로 빠르게 만들되, 보고서에 들어가는 숫자와 출처는 사람이 다시 대조합니다.",
      focus: "회의·공문의 후속 조치를 빠뜨리지 않고, 인용의 출처를 고정하는 것",
      metric: ["공문 1건 요약 소요 시간", "결정·기한·담당 3열 누락 0건", "인용 출처·시행일 표기율 100%"],
      rec: { flows: ["masker"], prompts: ["p06", "p04", "p05"] }
    },
    legal: {
      label: "법무·규제", sub: "조문·제재·유권해석",
      goal: "법률·시행령·감독규정 조문을 나란히 놓고 쟁점 조문을 1차 사료로 확인한 뒤, 제재공시와 유권해석을 사유·조치·시사점으로 요약합니다. 조문 번호와 시행일을 함께 적고, 해석이 갈리는 부분은 단정하지 않고 검토 의견으로 남깁니다.",
      focus: "요약이 아니라 원문 조문으로 근거를 고정하고, 사례를 인용 가능한 형태로 남기는 것",
      metric: ["쟁점 조문 비교 1건 소요 시간", "조문 번호·시행일 표기 누락 0건", "제재 사례 요약 4칸(기관·사유·조치·시사점) 충족"],
      rec: { flows: ["masker"], prompts: ["p04", "p05", "p03"] }
    },
    it: {
      label: "정보화·데이터", sub: "시스템·통계·보안",
      goal: "부서·기관마다 다른 엑셀 양식을 표준 7필드로 맞추는 일을 먼저 자동화하고, 규칙 검증 결과와 수치 검산을 표로 남깁니다. 도구는 브라우저에서만 돌려 원본 반출 없이 같은 결과를 다시 만들 수 있게 합니다.",
      focus: "양식 차이를 코드가 아니라 매핑으로 흡수하고, 검산을 결재 전 습관으로 만드는 것",
      metric: ["양식 매핑 1건 소요 시간", "합계·건수·비율 검산 불일치 0건", "재현 절차 문서 1쪽 확보"],
      rec: { flows: ["analyzer"], prompts: ["p07", "p08", "p09"] }
    },
    admin: {
      label: "일반행정", sub: "공문·회의·민원",
      goal: "공문·회의록을 결정·조치·질문 세 줄로 정리하고, 민원·명단 자료는 성명·연락처를 지운 뒤에만 AI에 넣습니다. 안내문·보도자료 초안은 사람이 검토한 뒤 시행하고, 숫자는 다시 세어 확인합니다.",
      focus: "개인정보를 지우는 습관을 먼저 들이고, 반복 문서 작성 시간을 줄이는 것",
      metric: ["회의록 1건 정리 소요 시간", "개인정보 마스킹 누락 0건", "초안 → 시행 전 사람 검토 1회 이상"],
      rec: { flows: ["masker"], prompts: ["p06", "p09", "p12"] }
    }
  };
  var DEPT_ORDER = ["review", "policy", "legal", "it", "admin"];

  /* ─────────────────────────────── 실행 흐름 3종 ─────────────────────────────── */
  var FLOWS = {
    analyzer: {
      icon: "🔍", label: "무전송 분석기", sub: "R1~R13 1차 점검",
      name: "무전송 분석기로 우리 부서 거래 엑셀 1차 점검",
      tool: "harness/#analyzer · 샘플 6종(52건·23경보) · 열 매핑",
      io: "우리 부서 .xlsx/.csv → 경보 목록·위험도·규칙별 근거(파일 업로드 0건)",
      effect: "원본을 올리지 않고 검토 후보를 좁혀, 볼 건에 시간을 씁니다."
    },
    masker: {
      icon: "🛡️", label: "0바이트 마스킹", sub: "지우고 · 넣고 · 되돌린다",
      name: "0바이트 마스킹 3단계 — 지우고, 넣고, 되돌린다",
      tool: "harness/#masker · 가명 코드 · 매핑표 로컬 보관",
      io: "성명·계좌·연락처가 든 표·문서 → 가명본 + 매핑표(로컬) → AI 답변 역복원",
      effect: "개인정보를 넣지 않고도 문장·요약·검토 의견을 받습니다."
    },
    strflow: {
      icon: "📑", label: "STR 검토 흐름", sub: "경보 → 판단 → 심사요지서",
      name: "STR 검토 흐름 — 경보에서 심사요지서까지",
      tool: "harness/#analyzer(STR 초안) · 프롬프트 P01 · 시행령 제7조 ①~⑥",
      io: "경보 목록·원거래 → 경보별 유지·오탐·보류 기록 → 심사요지서 초안",
      effect: "판단 근거가 남는 결재 문서로 이어집니다(경보는 확정이 아닙니다)."
    }
  };
  var FLOW_ORDER = ["analyzer", "masker", "strflow"];

  /* ─────────────────────────────── 실무 프롬프트 12종 ─────────────────────────────── */
  var PMETA = {
    p01: { short: "STR 심사요지서 초안", cat: "심사분석",
      io: "경보·원거래 요약 → 시행령 제7조 ①~⑥ 심사요지서 초안",
      effect: "결재 문서의 뼈대를 먼저 세워 작성 시간을 줄입니다." },
    p02: { short: "자금흐름 요약", cat: "심사분석",
      io: "거래 내역 → 분할·경유·종착 시계열 요약",
      effect: "금액 나열이 아니라 흐름으로 설명합니다." },
    p03: { short: "타 기관 거래 비교", cat: "심사분석",
      io: "기관별 거래 표 → 같은 기준 비교표",
      effect: "기관 간 시차·한도 차이를 한눈에 봅니다." },
    p04: { short: "법령 조문 비교", cat: "법령·공문",
      io: "쟁점 키워드 → 법률·시행령·감독규정 조문 비교",
      effect: "요약이 아닌 원문 조문으로 근거를 고정합니다." },
    p05: { short: "제재공시 요약", cat: "법령·공문",
      io: "제재공시·보도자료 → 기관·사유·조치·시사점 4칸",
      effect: "사례를 보고서에 그대로 인용할 수 있게 정리합니다." },
    p06: { short: "공문·회의록 요약", cat: "법령·공문",
      io: "공문·회의록 → 결정·조치(무엇·언제까지·누가)·질문 3개",
      effect: "회의 후속 조치가 사람 기억에만 남지 않게 합니다." },
    p07: { short: "열 매핑 점검", cat: "엑셀·규칙",
      io: "타 부서·타 기관 양식 → 표준 7필드 매핑표",
      effect: "파일마다 열 이름이 달라도 같은 규칙으로 분석합니다." },
    p08: { short: "규칙 검증 리뷰", cat: "엑셀·규칙",
      io: "R1~R13 경보 목록 → 경보별 유지·오탐·보류 판단표",
      effect: "자동 판정을 사람의 검토 기록으로 바꿉니다." },
    p09: { short: "수치 검산", cat: "엑셀·규칙",
      io: "보고서 수치 → 합계·건수·비율 재계산 검산표",
      effect: "단위·기간·반올림 불일치를 결재 전에 잡습니다." },
    p10: { short: "고문서 탈초·국역", cat: "기록물",
      io: "고문서 판독문 → 원문·독음·국역 3단",
      effect: "원문을 지우지 않고 읽을 수 있게 만듭니다." },
    p11: { short: "기록물 기술 초안", cat: "기록물",
      io: "기록물 묶음 → 제목·생산자·연도 기술 초안",
      effect: "기술 규칙을 매번 새로 고민하지 않습니다." },
    p12: { short: "비식별화 감수", cat: "기록물",
      io: "비식별화 결과 → 잔여 식별요소 점검표",
      effect: "마스킹 누락을 반출 전에 확인합니다." }
  };
  var P_ORDER = ["p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11", "p12"];

  /* ─────────────────────────────── 데이터 등급 3단 ─────────────────────────────── */
  var GRADES = {
    A: { tag: "A · 원본·개인정보", sub: "이 PC에서만",
      rule: "클라우드 AI로 전송하지 않습니다. 이 PC(브라우저 도구·로컬 LLM)에서만 처리하고, 마스킹한 뒤에도 원본 파일은 반출하지 않으며 매핑표는 로컬에 둡니다. 결과 반출은 승인 절차를 거칩니다." },
    B: { tag: "B · 사내 비공개", sub: "마스킹본만",
      rule: "마스킹과 부서 승인을 거친 뒤 집계·요약만 클라우드 AI에 넣습니다. 원문 표와 개별 식별값은 올리지 않습니다." },
    C: { tag: "C · 공개·법령·서식", sub: "출처·시행일 표기",
      rule: "제한 없이 활용할 수 있으나, 인용할 때는 출처와 시행일(확인일)을 함께 적습니다." }
  };
  var GRADE_ORDER = ["A", "B", "C"];

  /* ─────────────────────────────── 상태 ─────────────────────────────── */
  var st = null;
  var memCode = null;

  function loadJSON(key, dflt) {
    try { var v = JSON.parse(localStorage.getItem(key) || "null"); return v == null ? dflt : v; }
    catch (e) { return dflt; }
  }
  function saveJSON(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* 이번 방문만 */ } }

  function stampOf(d) {
    d = d || new Date();
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " +
      pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST";
  }
  function ymdOf(d) { d = d || new Date(); return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
  function mdOf(d) { return pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function dayName(d) { return "일월화수목금토".charAt(d.getDay()); }
  function fullDate(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "(" + dayName(d) + ")"; }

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

  function planCode() {
    var today = ymdOf();
    if (memCode && memCode.day === today) return memCode.code;
    var o = loadJSON(KEY_CODE, null);
    if (o && o.code && o.day === today) { memCode = o; return o.code; }
    var code = "P" + today.slice(2) + "-" + codeChars(8);
    memCode = { code: code, day: today };
    saveJSON(KEY_CODE, memCode);
    return code;
  }

  function zeroBytes() {
    try {
      var z = window.KOFIU_0B;
      var s = z && z.snapshot ? z.snapshot() : null;
      return s && s.net ? Number(s.net.bytes) || 0 : 0;
    } catch (e) { return 0; }
  }

  /* 4주 시작 — 특강(2026-12-21) 다음 주 월요일. 특강 이후에 만들면 그다음 월요일. */
  function planStart(now) {
    var base = new Date((now || new Date()).getTime());
    var examEnd = new Date(EXAM.getTime() + 24 * 3600 * 1000);   // 특강 다음 날
    if (base.getTime() < examEnd.getTime()) base = examEnd;
    var d = new Date(base.getFullYear(), base.getMonth(), base.getDate(), 12);
    var add = (8 - d.getDay()) % 7;
    d.setDate(d.getDate() + add);
    return d;
  }
  function addDays(d, n) { var x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }

  function defaultState() {
    var rec = DEPTS.review.rec;
    return { dept: "review", grade: "B", flows: rec.flows.slice(), prompts: rec.prompts.slice(), deptName: "", author: "" };
  }
  function loadState() {
    var v = loadJSON(KEY_FORM, null);
    var s = defaultState();
    if (v && typeof v === "object") {
      if (DEPTS[v.dept]) s.dept = v.dept;
      if (GRADES[v.grade]) s.grade = v.grade;
      if (Array.isArray(v.flows)) s.flows = v.flows.filter(function (k) { return !!FLOWS[k]; }).slice(0, 3);
      if (Array.isArray(v.prompts)) s.prompts = v.prompts.filter(function (k) { return !!PMETA[k]; }).slice(0, MAX_PROMPTS);
      if (typeof v.deptName === "string") s.deptName = v.deptName.slice(0, 60);
      if (typeof v.author === "string") s.author = v.author.slice(0, 30);
    }
    return s;
  }
  function saveState() { saveJSON(KEY_FORM, st); }

  function choose(deptKey) {
    if (!DEPTS[deptKey]) return;
    st.dept = deptKey;
    st.flows = DEPTS[deptKey].rec.flows.slice();
    st.prompts = DEPTS[deptKey].rec.prompts.slice();
    saveState();
    paint();
  }

  /* ─────────────────────────────── 계획서 데이터 ─────────────────────────────── */
  function taskRows() {
    var rows = [];
    st.flows.forEach(function (k) {
      var f = FLOWS[k];
      if (!f) return;
      rows.push({ kind: "flow", key: k, name: f.name, tool: f.tool, io: f.io, effect: f.effect });
    });
    st.prompts.forEach(function (k) {
      var m = PMETA[k];
      if (!m) return;
      rows.push({ kind: "prompt", key: k, name: "P" + k.slice(1) + " " + m.short,
        tool: "실무 프롬프트 /prompts/#" + k + " · " + m.cat,
        io: m.io, effect: m.effect });
    });
    rows.forEach(function (r, i) { r.no = i + 1; });
    return rows;
  }

  function checklist(dept, grade) {
    var items = [
      ["망분리 경계 준수",
        "업무망 원본은 인터넷망으로 그대로 넘기지 않습니다. 넘길 때는 반입·반출 절차와 보안성 검토를 거칩니다(USB·메일·클라우드 동기화로 우회하지 않음)."],
      ["원문 외부 미전송(0바이트)",
        "분석·마스킹·문서 생성은 이 PC 브라우저에서 끝냅니다. AI를 쓸 때는 필요한 부분만 넣고, 브라우저 개발자도구 네트워크 탭에서 요청 0건을 확인합니다."],
      ["개인정보 마스킹",
        "성명·주민번호·계좌·전화·이메일·카드를 가명 코드로 바꾼 뒤 투입합니다. 매핑표는 로컬에만 두고 메일·메신저 첨부와 화면 공유를 하지 않습니다."],
      ["데이터 등급별 처리", grade.rule],
      ["산출물 원문 대조",
        "AI가 만든 수치·건수·비율·조문·원거래를 원문과 다시 대조합니다. 그럴듯한 오답(환각)은 검수로만 걸립니다."],
      ["사람의 판단·책임",
        "경보·요약은 검토 후보입니다. 유지·오탐·보류 판단과 보고 의무는 담당자와 보고책임자에게 있고, 도구가 대신하지 않습니다."],
      ["기록·증적",
        "실행 일시·사용 도구·입력 데이터 등급·검토 결과를 남겨, 같은 결과를 다시 만들 수 있게 합니다."],
      ["결과물 보관·반출",
        "산출물도 등급 기준으로 보관하고, 외부 SaaS 자동 동기화·자동 업로드를 쓰지 않습니다. 반출은 승인 절차를 따릅니다."]
    ];
    return items.map(function (x, i) { return { no: i + 1, item: x[0], how: x[1] }; });
  }

  function weeks(start) {
    var rows = [start, addDays(start, 7), addDays(start, 14), addDays(start, 21)];
    var taskNames = taskRows().map(function (r) { return r.name; });
    var lead = taskNames.slice(0, 2).join(", ") || "우선 적용 과제";
    var hasStr = st.flows.indexOf("strflow") >= 0;
    var hasMask = st.flows.indexOf("masker") >= 0;
    var hasAn = st.flows.indexOf("analyzer") >= 0;

    return [
      { w: "1주차", range: mdOf(rows[0]) + " ~ " + mdOf(addDays(rows[0], 6)), title: "준비",
        act: "대상 업무 1건과 데이터 등급(" + st.grade + ")을 정합니다. 브라우저 즐겨찾기에 harness/#analyzer · #masker · /prompts/를 두고, 실습 샘플 6종(가상 데이터)으로 1회씩 눌러 봅니다." +
          (hasMask ? " 마스킹→AI→역복원 1회를 가상 자료로 리허설합니다." : ""),
        out: "대상 업무 1건 · 등급 판정 메모 · 도구 점검 기록",
        check: "체크리스트 1~4번 확인" },
      { w: "2주차", range: mdOf(rows[1]) + " ~ " + mdOf(addDays(rows[1], 6)), title: "1차 적용",
        act: "선택 과제를 실제 업무 1건에 먼저 적용합니다 — " + lead +
          ". 처음부터 대량으로 돌리지 않고 1건으로 끝까지 해봅니다.",
        out: "과제별 초안·표 1건",
        check: "산출물 파일명·일시·입력 등급 기록" },
      { w: "3주차", range: mdOf(rows[2]) + " ~ " + mdOf(addDays(rows[2], 6)), title: "검증",
        act: "산출물을 원문과 대조하고 오탐·미탐·빠진 항목을 표시합니다. 1건당 소요 시간을 적용 전과 후로 적습니다." +
          (hasStr ? " 경보별 유지·오탐·보류 판단을 빠짐없이 남깁니다." : "") +
          (hasAn ? " 임계치를 바꿨다면 무엇을 왜 바꿨는지 한 줄로 남깁니다." : ""),
        out: "검증표 1장 · 소요 시간 비교",
        check: "체크리스트 5~7번 확인" },
      { w: "4주차", range: mdOf(rows[3]) + " ~ " + mdOf(addDays(rows[3], 6)), title: "정착·공유",
        act: "부서 동료 1명에게 5분 시연하고, 이번 4주에 고른 과제 " + taskNames.length + "건의 절차를 1쪽으로 정리합니다. 다음 분기에 추가할 과제 1개를 정합니다.",
        out: "절차서 1쪽 · 시연 기록 · 다음 과제 1개",
        check: "체크리스트 8번 포함 8/8 · 절차서에 링크·등급·판단 기준 명시" }
    ];
  }

  function metrics() {
    var hasStr = st.flows.indexOf("strflow") >= 0;
    var rows = [
      ["1건당 처리 시간", "적용 전 / 4주 후를 같은 1건으로 측정", "30% 이상 단축"],
      ["대조 오류", "수치·건수·조문·원거래를 원문과 대조", "0건"],
      ["마스킹 누락", "반출 전 잔여 식별요소 점검(P12·#masker)", "0건"],
      [hasStr ? "판단 기록" : "절차 준수", hasStr ? "경보별 유지·오탐·보류가 남았는지 확인" : "체크리스트 8항목을 실행 때마다 확인", hasStr ? "100%" : "8/8"]
    ];
    return rows;
  }

  function collect() {
    var dept = DEPTS[st.dept] || DEPTS.review;
    var grade = GRADES[st.grade] || GRADES.B;
    var start = planStart(new Date());
    var end = addDays(start, 27);
    var tasks = taskRows();
    var deptName = (st.deptName || "").trim();
    var author = (st.author || "").trim();
    return {
      issuedAt: new Date(), code: planCode(),
      dept: dept, deptKey: st.dept, grade: grade, gradeKey: st.grade,
      deptName: deptName, author: author,
      deptLine: (deptName ? deptName + " · " : "") + dept.label + "(" + dept.sub + ")",
      tasks: tasks, checklist: checklist(dept, grade), weeks: weeks(start), metrics: metrics(),
      start: start, end: end,
      flows: st.flows.slice(), prompts: st.prompts.slice(),
      zeroBytes: zeroBytes(),
      ua: (navigator.userAgent.match(/(Chrome|Firefox|Safari|Edg)\/[\d.]+/) || ["브라우저"])[0],
      view: innerWidth + "×" + innerHeight,
      host: location.host
    };
  }

  /* ─────────────────────────────── 공통 문장 ─────────────────────────────── */
  function goalLine(d) {
    var names = d.tasks.map(function (t) { return t.name; });
    return "이번 4주에 우선 적용할 과제는 다음 " + d.tasks.length + "건입니다 — " + names.join(" · ") +
      ". 목표는 " + d.dept.focus + "입니다. 4주 뒤 같은 1건으로 전/후를 비교해 계속 쓸지 판단합니다.";
  }
  /* ─────────────────────────────── 미리보기·인쇄·한글용 .doc 공용 HTML ─────────────────────────────── */
  function planBody(d, forPreview) {
    var trs = d.tasks.map(function (t) {
      return "<tr><td class='c'>" + t.no + "</td><td><b>" + esc(t.name) + "</b></td>" +
        "<td>" + esc(t.tool) + "</td><td>" + esc(t.io) + "</td><td>" + esc(t.effect) + "</td></tr>";
    }).join("");
    var crs = d.checklist.map(function (c) {
      return "<tr><td class='c'>" + c.no + "</td><td><b>" + esc(c.item) + "</b></td><td>" + esc(c.how) + "</td>" +
        "<td class='c box'>□</td></tr>";
    }).join("");
    var wrs = d.weeks.map(function (w) {
      return "<tr><td class='c'><b>" + esc(w.w) + "</b><br><span class='sm'>" + esc(w.range) + "</span></td>" +
        "<td><b>" + esc(w.title) + "</b></td><td>" + esc(w.act) + "</td><td>" + esc(w.out) + "</td>" +
        "<td class='sm'>" + esc(w.check) + "</td></tr>";
    }).join("");
    var mrs = d.metrics.map(function (m) {
      return "<tr><td><b>" + esc(m[0]) + "</b></td><td>" + esc(m[1]) + "</td><td class='c'>" + esc(m[2]) + "</td></tr>";
    }).join("");

    return (forPreview ? "<h2 class='doc-t'>" : "<h1>") + "현업 AI 적용 계획서" + (forPreview ? "</h2>" : "</h1>") +
      "<p class='sub'>2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」</p>" +
      "<table class='meta'><tbody>" +
        "<tr><th>문서번호</th><td>" + esc("KF-AI-PLAN-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-4)) + "</td>" +
        "<th>작성일</th><td>" + esc(stampOf(d.issuedAt)) + "</td></tr>" +
        "<tr><th>부서·담당업무</th><td colspan='3'>" + esc(d.deptLine) + "</td></tr>" +
        "<tr><th>작성자</th><td>" + esc(d.author || "미기재") + "</td><th>적용 기간</th><td>" +
          esc(fullDate(d.start) + " ~ " + fullDate(d.end) + " (4주)") + "</td></tr>" +
        "<tr><th>데이터 등급</th><td colspan='3'>" + esc(d.grade.tag + " — " + d.grade.rule) + "</td></tr>" +
      "</tbody></table>" +

      "<h2>1. 적용 목표</h2>" +
      "<p class='goal'>" + esc(d.dept.goal) + "</p>" +
      "<p class='goal2'>" + esc(goalLine(d)) + "</p>" +
      "<p class='goal2'>· <b>데이터 등급:</b> " + esc(d.gradeKey + " — " + d.grade.sub) +
        " &nbsp;· <b>적용 기간:</b> " + esc(fullDate(d.start) + " ~ " + fullDate(d.end)) + "</p>" +

      "<h2>2. 우선 적용 과제 (" + d.tasks.length + "건)</h2>" +
      "<table class='grid'><thead><tr><th style='width:4.4%'>No</th><th style='width:20.5%'>과제</th>" +
      "<th style='width:27%'>도구·프롬프트</th><th style='width:27%'>입력 → 산출물</th><th>기대효과</th></tr></thead><tbody>" +
      (trs || "<tr><td colspan='5' class='c'>선택한 과제가 없습니다.</td></tr>") + "</tbody></table>" +

      "<h2>3. 보안 준수 체크리스트 (8항목)</h2>" +
      "<table class='grid'><thead><tr><th style='width:4.4%'>No</th><th style='width:19.7%'>점검 항목</th>" +
      "<th>기준·확인 방법</th><th style='width:9%'>확인</th></tr></thead><tbody>" + crs + "</tbody></table>" +
      "<p class='note'>· 확인란은 실행할 때마다 손으로 표시합니다. 하나라도 비면 그 실행은 멈추고 원인을 먼저 확인합니다.</p>" +

      "<h2>4. 4주 실행 계획 (" + esc(fullDate(d.start) + " ~ " + fullDate(d.end)) + ")</h2>" +
      "<table class='grid'><thead><tr><th style='width:9.3%'>주차</th><th style='width:12.5%'>단계</th>" +
      "<th>활동</th><th style='width:20.8%'>산출물</th><th style='width:19%'>확인</th></tr></thead><tbody>" + wrs + "</tbody></table>" +

      "<h2>5. 성과 측정</h2>" +
      "<table class='grid'><thead><tr><th style='width:27%'>지표</th><th>측정 방법</th><th style='width:21%'>목표</th></tr></thead><tbody>" + mrs + "</tbody></table>" +

      "<div class='keep'><h2>6. 유의사항</h2>" +
      "<p class='note2'>· 이 계획서는 특강 후 4주 실행을 돕는 <b>초안</b>입니다 — 부서장 결재로 확정합니다.<br>" +
      "· 도구는 규칙 기반으로 <b>후보</b>를 만듭니다. 최종 판단과 보고 책임은 사람(담당자·보고책임자)에게 있습니다.<br>" +
      "· 마스킹은 반출 허가가 아닙니다. 데이터 등급 판단과 반출 승인은 기관 절차를 따릅니다.<br>" +
      "· 임계치를 바꿨다면 무엇을 왜 바꿨는지 남기고, <b>agency_profile.json</b>으로 화면·CLI 기준을 맞춥니다.<br>" +
      "· 4주 뒤 같은 1건으로 다시 측정해 계속 쓸지, 과제를 바꿀지 판단합니다.</p>" +

      "<table class='sign'><tbody><tr><th>담당</th><th>팀장</th><th>부서장</th></tr>" +
      "<tr><td class='sig'>" + esc(d.author || "") + "</td><td class='sig'></td><td class='sig'></td></tr></tbody></table>" +
      "<p class='foot'>KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/#plan · 생성 코드 " + esc(d.code) +
      " · 브라우저 로컬 생성(UTF-8 BOM) · 외부 전송 " + num(d.zeroBytes) + "B</p></div>";
  }

  var PLAN_CSS =
    "@page{size:A4;margin:14mm 14mm}" +
    "body{font-family:'Malgun Gothic','맑은 고딕','Apple SD Gothic Neo',sans-serif;color:#111;line-height:1.5;margin:0}" +
    "h1{font-size:19pt;text-align:center;letter-spacing:-.02em;margin:0 0 3pt}" +
    ".sub{font-size:8.4pt;text-align:center;color:#374151;margin:0 0 10pt}" +
    "h2{font-size:10.5pt;margin:10pt 0 3pt;padding-top:5pt;border-top:.6pt solid #9CA3AF;break-after:avoid;page-break-after:avoid}" +
    "table{width:100%;border-collapse:collapse;font-size:8.4pt;table-layout:fixed}" +
    "th,td{border:.6pt solid #6B7280;padding:2.8pt 4.6pt;vertical-align:top;word-break:break-all}" +
    ".meta th{background:#F3F4F6;font-weight:700;text-align:left;width:14%}" +
    ".grid th{background:#F3F4F6;font-weight:700;text-align:center}" +
    ".c{text-align:center}.box{font-size:12pt;line-height:1.2}" +
    ".sm{font-size:7.4pt;color:#374151}" +
    ".goal{font-size:9.2pt;margin:2pt 0 4pt;line-height:1.6}" +
    ".goal2{font-size:8.8pt;color:#1F2937;margin:2pt 0 0;line-height:1.55}" +
    ".note{font-size:7.8pt;color:#4B5563;margin:3pt 0 0;line-height:1.5}" +
    ".note2{font-size:8.4pt;color:#1F2937;margin:2pt 0 0;line-height:1.6}" +
    ".sign th{background:#F3F4F6;width:33.3%;font-size:8.6pt;font-weight:700;text-align:center}" +
    ".sign td{height:34pt;font-size:8.6pt;text-align:center;vertical-align:bottom}" +
    ".keep{break-inside:avoid;page-break-inside:avoid}" +
    ".foot{border-top:1pt solid #111;margin-top:10pt;padding-top:5pt;font-size:7.2pt;color:#374151}";

  function htmlDoc(d) {
    return "\ufeff" + "<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>" +
      "<meta http-equiv='Content-Type' content='text/html; charset=utf-8'>" +
      "<title>현업 AI 적용 계획서</title>" +
      "<style>" + PLAN_CSS + "</style></head><body>" + planBody(d) + "</body></html>";
  }

  /* ─────────────────────────────── 계획서 — WordprocessingML(.doc) ─────────────────────────────── */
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

  function wmlDoc(d) {
    var body = [];
    var metaGrid = [1500, 3319, 1500, 3319];

    body.push(para(run("현업 AI 적용 계획서", { b: 1, sz: 34 }), { align: "center", after: 40, line: 260 }));
    body.push(para(run("2026년도 FIU 전직원 기록물관리 기본 교육 — 「FIU 맞춤형 생성형 인공지능(AI) 활용 역량 강화」", { sz: 16, color: "374151" }),
      { align: "center", after: 150 }));

    body.push(tbl(metaGrid, [
      tr([cell("문서번호", 1500, { fill: "F3F4F6", b: 1 }),
        cell("KF-AI-PLAN-" + ymdOf(d.issuedAt) + "-" + d.code.replace(/[^A-Za-z0-9]/g, "").slice(-4), 3319),
        cell("작성일", 1500, { fill: "F3F4F6", b: 1 }), cell(stampOf(d.issuedAt), 3319)]),
      tr([cell("부서·담당업무", 1500, { fill: "F3F4F6", b: 1 }),
        cell(d.deptLine, W_TW - 1500, { span: 3 })]),
      tr([cell("작성자", 1500, { fill: "F3F4F6", b: 1 }), cell(d.author || "미기재", 3319),
        cell("적용 기간", 1500, { fill: "F3F4F6", b: 1 }),
        cell(fullDate(d.start) + " ~ " + fullDate(d.end) + " (4주)", 3319)]),
      tr([cell("데이터 등급", 1500, { fill: "F3F4F6", b: 1 }),
        cell(d.grade.tag + " — " + d.grade.rule, W_TW - 1500, { span: 3 })])
    ]));

    /* 1. 적용 목표 */
    body.push(para(run("1. 적용 목표", { b: 1, sz: 20 }), { before: 220, after: 60, border: true, keep: true }));
    body.push(para(run(d.dept.goal, { sz: 17 }), { after: 50, line: 250 }));
    body.push(para(run(goalLine(d), { sz: 17 }), { after: 40, line: 250 }));

    /* 2. 우선 적용 과제 */
    body.push(para(run("2. 우선 적용 과제 (" + d.tasks.length + "건)", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var tw = [420, 1980, 2600, 2600, 2038];
    var trs = [tr([th("No", tw[0]), th("과제", tw[1]), th("도구·프롬프트", tw[2]), th("입력 → 산출물", tw[3]), th("기대효과", tw[4])], { header: true })];
    if (!d.tasks.length) {
      trs.push(tr([cell("선택한 과제가 없습니다.", W_TW, { span: 5, align: "center" })]));
    }
    d.tasks.forEach(function (t) {
      trs.push(tr([
        cell(String(t.no), tw[0], { align: "center" }),
        cell(t.name, tw[1], { b: 1 }),
        cell(t.tool, tw[2], { sz: 16 }),
        cell(t.io, tw[3], { sz: 16 }),
        cell(t.effect, tw[4], { sz: 16 })
      ]));
    });
    body.push(tbl(tw, trs));

    /* 3. 보안 준수 체크리스트 */
    body.push(para(run("3. 보안 준수 체크리스트 (8항목)", { b: 1, sz: 20 }), { before: 200, after: 60, border: true, keep: true }));
    var cw = [420, 1900, 5300, 2018];
    var crs = [tr([th("No", cw[0]), th("점검 항목", cw[1]), th("기준·확인 방법", cw[2]), th("확인", cw[3])], { header: true })];
    d.checklist.forEach(function (c) {
      crs.push(tr([
        cell(String(c.no), cw[0], { align: "center" }),
        cell(c.item, cw[1], { b: 1 }),
        cell(c.how, cw[2], { sz: 16 }),
        cell("□", cw[3], { align: "center", sz: 22 })
      ]));
    });
    body.push(tbl(cw, crs));
    body.push(para(run("· 확인란은 실행할 때마다 손으로 표시합니다. 하나라도 비면 그 실행은 멈추고 원인을 먼저 확인합니다.", { sz: 15, color: "4B5563" }), { before: 60, after: 40 }));

    /* 4. 4주 실행 계획 */
    body.push(para(run("4. 4주 실행 계획 (" + fullDate(d.start) + " ~ " + fullDate(d.end) + ")", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var ww = [900, 1200, 3700, 2000, 1838];
    var wrs = [tr([th("주차", ww[0]), th("단계", ww[1]), th("활동", ww[2]), th("산출물", ww[3]), th("확인", ww[4])], { header: true })];
    d.weeks.forEach(function (w) {
      wrs.push(tr([
        cell(w.w + "\n" + w.range, ww[0], { align: "center", b: 1 }),
        cell(w.title, ww[1], { align: "center", b: 1 }),
        cell(w.act, ww[2], { sz: 16 }),
        cell(w.out, ww[3], { sz: 16 }),
        cell(w.check, ww[4], { sz: 15 })
      ]));
    });
    body.push(tbl(ww, wrs));

    /* 5. 성과 측정 */
    body.push(para(run("5. 성과 측정", { b: 1, sz: 20 }), { before: 180, after: 60, border: true, keep: true }));
    var mw = [2600, 5000, 2038];
    var mrs = [tr([th("지표", mw[0]), th("측정 방법", mw[1]), th("목표", mw[2])], { header: true })];
    d.metrics.forEach(function (m) {
      mrs.push(tr([cell(m[0], mw[0], { b: 1 }), cell(m[1], mw[1], { sz: 16 }), cell(m[2], mw[2], { align: "center" })]));
    });
    body.push(tbl(mw, mrs));

    /* 6. 유의사항 */
    body.push(para(run("6. 유의사항", { b: 1, sz: 20 }), { before: 180, after: 50, border: true, keep: true }));
    [
      "· 이 계획서는 특강 후 4주 실행을 돕는 초안입니다 — 부서장 결재로 확정합니다.",
      "· 도구는 규칙 기반으로 후보를 만듭니다. 최종 판단과 보고 책임은 사람(담당자·보고책임자)에게 있습니다.",
      "· 마스킹은 반출 허가가 아닙니다. 데이터 등급 판단과 반출 승인은 기관 절차를 따릅니다.",
      "· 임계치를 바꿨다면 무엇을 왜 바꿨는지 남기고, agency_profile.json 으로 화면·CLI 기준을 맞춥니다.",
      "· 4주 뒤 같은 1건으로 다시 측정해 계속 쓸지, 과제를 바꿀지 판단합니다."
    ].forEach(function (line) {
      body.push(para(run(line, { sz: 16, color: "1F2937" }), { after: 20, keep: line.indexOf("초안입니다") >= 0 }));
    });

    /* 결재란 */
    body.push(tbl([3212, 3213, 3213], [
      tr([th("담당", 3212, { sz: 16 }), th("팀장", 3213, { sz: 16 }), th("부서장", 3213, { sz: 16 })], { header: true }),
      tr([cell(d.author || " ", 3212, { align: "center" }), cell(" ", 3213), cell(" ", 3213)])
    ]));

    body.push(para(run("KoFIU 실무 하네스 · https://kofiu.archives.ai.kr/harness/#plan · 생성 코드 " + d.code +
      " · 브라우저 로컬 생성(UTF-8 BOM) · 외부 전송 " + num(d.zeroBytes) + "B", { sz: 14, color: "374151" }), { before: 160, after: 0 }));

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
  function flash(msg, warn) {
    var el = $("#plMsg");
    if (!el) return;
    el.textContent = msg;
    el.className = "pl-msg show" + (warn ? " warn" : "");
    clearTimeout(flash.t);
    flash.t = setTimeout(function () { el.className = "pl-msg"; }, 9000);
  }
  function baseName(d) {
    var who = d.author ? "_" + d.author.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_현업AI적용계획서_" + d.dept.label + who + "_" + ymdOf(d.issuedAt) + "_" + pad(d.issuedAt.getHours()) + pad(d.issuedAt.getMinutes());
  }
  function canIssue(d) {
    if (d.tasks.length) return true;
    flash("우선 적용 과제를 1개 이상 고르세요 — 「실행 흐름」 또는 「실무 프롬프트」에서 고르면 됩니다.", true);
    return false;
  }

  function issueWml() {
    var d = collect();
    if (!canIssue(d)) return null;
    var xml = "\ufeff" + wmlDoc(d);
    var gd = gateDoc(xml, "wml", "현업 AI 적용 계획서");
    xml = gd.text;
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    flash("계획서를 내려받았습니다 — 워드에서 바로 열립니다. 형식 경고가 뜨면 [예]를 누르거나, 아래 「한글용 .doc」을 받으세요. · 브라우저 로컬 생성 · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + ".doc", xml: xml, data: d, gate: gd.gate };
  }
  function issueHtmlDoc() {
    var d = collect();
    if (!canIssue(d)) return null;
    var html = htmlDoc(d);
    var gd = gateDoc(html, "html", "현업 AI 적용 계획서");
    html = gd.text;
    download(baseName(d) + "_한글용.doc", html, "application/msword;charset=utf-8");
    flash("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 워드에서도 그대로 열립니다. · 외부 전송 0B" + (gd.report ? " · " + gd.report : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return { name: baseName(d) + "_한글용.doc", html: html, data: d, gate: gd.gate };
  }
  function printPlan() {
    var d = collect();
    if (!canIssue(d)) return null;
    var w = window.open("", "_blank");
    if (!w) { flash("팝업이 막혔습니다 — 주소창 오른쪽의 팝업 허용을 눌러 주세요.", true); return null; }
    w.document.write(htmlDoc(d));  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) {} }, 300);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 인쇄 창 focus·print 실패를 의도적으로 무시(팝업 차단 등)
    return d;
  }

  /* ─────────────────────────────── 화면 ─────────────────────────────── */
  function chipDept(k) {
    var d = DEPTS[k];
    return '<button class="pl-chip" type="button" data-dept="' + k + '" aria-pressed="false">' +
      "<b>" + esc(d.label) + "</b><i>" + esc(d.sub) + "</i></button>";
  }
  function chipGrade(k) {
    var g = GRADES[k];
    return '<button class="pl-chip" type="button" data-grade="' + k + '" aria-pressed="false">' +
      "<b>" + esc(g.tag) + "</b><i>" + esc(g.sub) + "</i></button>";
  }
  function chipFlow(k) {
    var f = FLOWS[k];
    return '<button class="pl-chip" type="button" data-flow="' + k + '" aria-pressed="false">' +
      "<b>" + esc(f.icon + " " + f.label) + "</b><i>" + esc(f.sub) + "</i></button>";
  }
  function chipPrompt(k) {
    var m = PMETA[k];
    return '<button class="pl-chip sm" type="button" data-prompt="' + k + '" aria-pressed="false">' +
      "<b>P" + k.slice(1) + "</b><i>" + esc(m.short) + "</i></button>";
  }

  function paintChips() {
    $$("#plDept [data-dept]").forEach(function (b) {
      var on = b.getAttribute("data-dept") === st.dept;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.classList.toggle("on", on);
    });
    $$("#plGrade [data-grade]").forEach(function (b) {
      var on = b.getAttribute("data-grade") === st.grade;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.classList.toggle("on", on);
    });
    $$("#plFlows [data-flow]").forEach(function (b) {
      var on = st.flows.indexOf(b.getAttribute("data-flow")) >= 0;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.classList.toggle("on", on);
    });
    $$("#plPrompts [data-prompt]").forEach(function (b) {
      var on = st.prompts.indexOf(b.getAttribute("data-prompt")) >= 0;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      b.classList.toggle("on", on);
    });
  }

  function paint() {
    if (!st) st = loadState();
    paintChips();
    var d = collect();
    var stEl = $("#plState");
    if (stEl) {
      stEl.innerHTML = "<span><b>부서</b> " + esc(d.dept.label) + "</span>" +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        "<span><b>과제</b> " + d.tasks.length + "건</span>" +
        "<span><b>등급</b> " + esc(d.gradeKey) + "</span>" +
        "<span><b>기간</b> " + esc(mdOf(d.start) + " ~ " + mdOf(d.end)) + "</span>" +
        "<span><b>외부 전송</b> " + num(d.zeroBytes) + " B</span>";
    }
    var p = $("#plPaper");
    if (p) p.innerHTML = planBody(d, true);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
  }

  function init() {
    st = loadState();

    var deptBox = $("#plDept"), gradeBox = $("#plGrade"), flowBox = $("#plFlows"), promptBox = $("#plPrompts");
    if (deptBox) deptBox.innerHTML = DEPT_ORDER.map(chipDept).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    if (gradeBox) gradeBox.innerHTML = GRADE_ORDER.map(chipGrade).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    if (flowBox) flowBox.innerHTML = FLOW_ORDER.map(chipFlow).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    if (promptBox) promptBox.innerHTML = P_ORDER.map(chipPrompt).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음

    if (deptBox) deptBox.addEventListener("click", function (e) {
      var b = e.target.closest("[data-dept]");
      if (!b) return;
      choose(b.getAttribute("data-dept"));
      flash("「" + DEPTS[st.dept].label + "」 추천 조합으로 과제를 다시 채웠습니다 — 필요하면 아래에서 바꾸세요.", false);
    });
    if (gradeBox) gradeBox.addEventListener("click", function (e) {
      var b = e.target.closest("[data-grade]");
      if (!b) return;
      st.grade = b.getAttribute("data-grade");
      saveState(); paint();
    });
    if (flowBox) flowBox.addEventListener("click", function (e) {
      var b = e.target.closest("[data-flow]");
      if (!b) return;
      var k = b.getAttribute("data-flow");
      var i = st.flows.indexOf(k);
      if (i >= 0) st.flows.splice(i, 1); else st.flows.push(k);
      st.flows = FLOW_ORDER.filter(function (x) { return st.flows.indexOf(x) >= 0; });
      saveState(); paint();
    });
    if (promptBox) promptBox.addEventListener("click", function (e) {
      var b = e.target.closest("[data-prompt]");
      if (!b) return;
      var k = b.getAttribute("data-prompt");
      var i = st.prompts.indexOf(k);
      if (i >= 0) st.prompts.splice(i, 1);
      else {
        if (st.prompts.length >= MAX_PROMPTS) {
          flash("프롬프트는 최대 " + MAX_PROMPTS + "개까지 담습니다 — 가장 중요한 것부터 고르고, 나머지는 4주 뒤 다음 과제로 두세요.", true);
          return;
        }
        st.prompts.push(k);
      }
      st.prompts = P_ORDER.filter(function (x) { return st.prompts.indexOf(x) >= 0; });
      saveState(); paint();
    });

    var nameI = $("#plDeptName"), authI = $("#plAuthor");
    if (nameI) {
      nameI.value = st.deptName || "";
      nameI.addEventListener("input", function () { st.deptName = nameI.value.slice(0, 60); saveState(); paint(); });
    }
    if (authI) {
      authI.value = st.author || "";
      authI.addEventListener("input", function () { st.author = authI.value.slice(0, 30); saveState(); paint(); });
    }

    var bDoc = $("#plDoc"), bHwp = $("#plHwp"), bPrint = $("#plPrint");
    if (bDoc) bDoc.addEventListener("click", function () { issueWml(); });
    if (bHwp) bHwp.addEventListener("click", function () { issueHtmlDoc(); });
    if (bPrint) bPrint.addEventListener("click", function () { printPlan(); });

    paint();
  }

  window.KOFIU_PLAN = {
    DEPTS: DEPTS, DEPT_ORDER: DEPT_ORDER, FLOWS: FLOWS, FLOW_SEQ: FLOW_ORDER, PMETA: PMETA, P_ORDER: P_ORDER, GRADES: GRADES,
    state: function () { return JSON.parse(JSON.stringify(st)); },
    choose: choose,
    data: collect,
    html: function () { return htmlDoc(collect()); },
    wordml: function () { return "\ufeff" + wmlDoc(collect()); },
    issueWml: issueWml,
    issueHtmlDoc: issueHtmlDoc,
    paint: paint,
    planStart: planStart
  };

  if (typeof document !== "undefined") {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
  }
})();
