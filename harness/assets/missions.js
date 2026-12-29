/*!
 * kofiu-missions.js — 🎯 실전 실습 미션 5종 (수강생·심사위원 체험 챌린지)
 * ---------------------------------------------------------------
 * 페이지의 기존 버튼을 그대로 쓰게 하고, 그 결과를 이 탭의 메모리에서만 확인해
 * 자동으로 체크한다. 다섯 개를 모두 마치면 연습용 수료 배지와 요약 리포트를 만든다.
 *   ① #masker  가상 샘플 → 마스킹 실행            (지운다)
 *   ② #analyzer 6개 기관 통합 시연 → 52건·23경보   (찾는다)
 *   ③ #analyzer 타 기관 1클릭 전환 (관세청·공정위)  (넓힌다)
 *   ④ #analyzer 공문서 보고서(.doc) 저장           (보고한다)
 *   ⑤ #masker  STR 프롬프트 결합 + 0바이트 복원    (돌려쓴다)
 * 검사는 0.4초마다 상태를 읽기만 한다 — 값을 바꾸거나 요청을 보내지 않는다(네트워크 0건).
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var KEY = "kofiu.missions.v2";
  var TOTAL = 5;

  var A = function () { return window.KOFIU_ANALYZER; };
  var M = function () { return window.KOFIU_MASKER; };
  var Z = function () { return window.KOFIU_0B; };
  var esc = function (s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var pad = function (n) { return String(n).padStart(2, "0"); };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };

  function anState() { try { var a = A(); return a && a.state ? a.state() : null; } catch (e) { return null; } }
  function mkState() { try { var m = M(); return m && m.state ? m.state() : null; } catch (e) { return null; } }
  function zeroBytes() {
    var z = Z(), s = z && z.snapshot ? z.snapshot() : null;
    return s ? s.net.bytes : 0;
  }
  function clockOf(d) { d = d || new Date(); return pad(d.getHours()) + ":" + pad(d.getMinutes()); }

  /* ── 미션 정의 — check 는 이 탭의 실제 상태만 본다 ─────────────────── */
  var MISSIONS = [
    {
      id: 1, icon: "🛡️", name: "지운다", title: "민감정보 0바이트 마스킹",
      do: "「0바이트 마스킹」에서 <em>가상 민감정보 샘플 1클릭</em> → <em>마스킹 실행</em>",
      exp: "마스킹 49건 · 주민번호·계좌가 #1·#A01로 · 실행 중 네트워크 0건",
      go: "#masker", need: "여기서는 이 탭의 메모리에만 올립니다 — 업로드 폼이 없습니다.",
      check: function () {
        var s = mkState();
        if (!s || !s.result) return false;
        var r = s.result;
        return (r.total || 0) >= 10 && (r.network || 0) === 0;
      },
      evidence: function () {
        var s = mkState(), r = s.result;
        return "마스킹 " + num(r.total) + "건 · " + r.ms + "ms · 실행 중 네트워크 " + (r.network || 0) +
          "건 · 외부 전송 " + zeroBytes() + "B";
      },
      photo: "#mkKpis"
    },
    {
      id: 2, icon: "🔍", name: "찾는다", title: "R1~R13로 여섯 기관 이상거래 탐지",
      do: "「엑셀 분석기」 맨 위 <em>🔥 6개 기관 통합 시연</em>",
      exp: "52건 · 경보 23건 · 위험도 100 · R1b CRITICAL(신한·농협 복수기관)",
      go: "#analyzer", need: "여섯 파일을 한 번에 병합해 R1~R13을 JavaScript로 계산합니다.",
      check: function () {
        var s = anState();
        if (!s || s.tx.length !== 52 || s.alerts.length !== 23) return false;
        if (!s.risk || s.risk.score !== 100) return false;
        return s.alerts.some(function (a) { return /^R1b/i.test(String(a.rule)); });
      },
      evidence: function () {
        var s = anState();
        var r1b = s.alerts.filter(function (a) { return /^R1b/i.test(String(a.rule)); })[0] || {};
        return s.tx.length + "건 · " + s.alerts.length + "경보 · 위험도 " + (s.risk ? s.risk.score : 0) +
          "/100 · " + s.elapsed + "ms · R1b " + (r1b.severity || "—") + " · 외부 전송 " + zeroBytes() + "B";
      },
      photo: "#anSixOut"
    },
    {
      id: 3, icon: "🏛️", name: "넓힌다", title: "다른 기관 업무로 1클릭 전환",
      do: "분석기의 <em>타 기관 1분 체험</em>에서 <em>관세청</em> 또는 <em>공정거래위원회</em>",
      exp: "관세청 9건 → 3경보(R11) / 공정위 10건 → 3경보(R2·R3·R10) · 표본 내장, 네트워크 0건",
      go: "#anLens", need: "열 이름·임계치·근거 법령만 바뀌고 엔진은 그대로입니다.",
      check: function () {
        var s = anState();
        if (!s || !s.agency) return false;
        if (s.agency === "customs") return s.tx.length === 9 && s.alerts.length === 3;
        if (s.agency === "ftc") return s.tx.length === 10 && s.alerts.length === 3;
        return false;
      },
      evidence: function () {
        var s = anState();
        var name = { customs: "관세청", ftc: "공정거래위원회" }[s.agency] || s.agency;
        return name + " " + s.tx.length + "건 → " + s.alerts.length + "경보 · 위험도 " +
          (s.risk ? s.risk.score : 0) + " · 외부 전송 " + zeroBytes() + "B";
      },
      photo: "#anAgencyOut"
    },
    {
      id: 4, icon: "📄", name: "보고한다", title: "공문서 보고서(.doc) 원클릭",
      do: "분석 결과 오른쪽 <em>📄 공문서 보고서(.doc) 저장</em>",
      exp: "문서번호·수신·R1~R13 적발 요약·결재란이 있는 .doc 1장 + 0B 실증 서명",
      go: "#anDocExport", need: "미션 2의 분석 결과를 그대로 씁니다 — 먼저 분석이 있어야 합니다.",
      check: function () {
        var s = anState(), msg = $("#anDocMsg");
        if (!s || !s.tx.length || !msg) return false;
        return /공문서 보고서\(\.doc\)를 저장했습니다/.test(msg.textContent || "");
      },
      evidence: function () {
        var msg = ($("#anDocMsg") || {}).textContent || "";
        var sig = (msg.match(/실증 서명\s*([A-Z0-9-]+)/) || [])[1] || "—";
        var s = anState() || { tx: [] };
        return "공문서 보고서(.doc) 저장 · " + s.tx.length + "건 · 0B 실증 서명 " + sig;
      },
      photo: "#anDocMsg"
    },
    {
      id: 5, icon: "🔄", name: "돌려쓴다", title: "프롬프트 결합 → 0바이트 복원",
      do: "마스킹 결과 아래 <em>STR 심사요지서</em> 틀 → <em>예시 AI 답변 불러오기</em> → <em>0바이트로 원문 복원</em>",
      exp: "완성 프롬프트 1장 + 복원 9건 — 매핑표는 이 PC에만 남습니다",
      go: "#mkTplChips", need: "미션 1의 마스킹 결과를 그대로 씁니다 — 지운다·묻는다·되돌린다.",
      check: function () {
        var s = mkState();
        if (!s || !s.result || s.tplId !== "p01") return false;
        return !!(s.umText && s.umText.length > 50);
      },
      evidence: function () {
        var s = mkState();
        var prompt = ($("#mkPrompt") || {}).textContent || "";
        var um = ($("#mkUmStatus") || {}).textContent || "";
        return "STR 심사요지서 프롬프트 " + num(prompt.length) + "자 · " + (um.replace(/\s+/g, " ").slice(0, 60) || "복원 완료");
      },
      photo: "#mkPrompt"
    }
  ];
  var BY = {};
  MISSIONS.forEach(function (m) { BY[m.id] = m; });

  /* ── 상태 ───────────────────────────────────────────────────────── */
  var st = { done: {}, startedAt: 0, completedAt: 0, code: "" };
  var timer = 0;
  function load() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return;
      var o = JSON.parse(raw);
      if (o && o.done) st.done = o.done;
      st.startedAt = o.startedAt || 0;
      st.completedAt = o.completedAt || 0;
      st.code = o.code || "";
    } catch (e) { /* 저장소를 못 쓰면 이번 방문만 기록 */ }
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) { /* noop */ }
  }
  function doneCount() { return MISSIONS.filter(function (m) { return st.done[m.id]; }).length; }
  function allDone() { return doneCount() === TOTAL; }

  /* ── 화면 ───────────────────────────────────────────────────────── */
  function items() { return $$("#msList .ms-item"); }
  function itemOf(id) { return $('#msList .ms-item[data-ms="' + id + '"]'); }

  function paintItem(m) {
    var li = itemOf(m.id);
    if (!li) return;
    var d = st.done[m.id];
    li.classList.toggle("done", !!d);
    var chip = $(".ms-state", li);
    if (chip) {
      chip.textContent = d ? "완료 " + clockOf(new Date(d.at)) : "미완료";
      chip.className = "ms-state" + (d ? " on" : "");
    }
    var ev = $(".ms-ev", li);
    if (ev) {
      ev.hidden = !d;
      ev.textContent = d ? d.ev : "";
    }
  }

  function paint() {
    var n = doneCount();
    items().forEach(function (li) { paintItem(BY[+li.dataset.ms]); });
    var bar = $("#msBar"), cnt = $("#msCount"), hint = $("#msHint");
    if (bar) bar.style.transform = "scaleX(" + (n / TOTAL).toFixed(4) + ")";
    if (cnt) cnt.textContent = n + " / " + TOTAL;
    if (hint) hint.textContent = n === 0 ? "미션을 하나씩 눌러 시작하세요 — 순서는 상관없습니다."
      : n === TOTAL ? "다섯 개를 모두 마쳤습니다 — 수료 배지와 리포트를 확인하세요."
      : "남은 " + (TOTAL - n) + "개 · 지금까지 " + fmtDur(Date.now() - (st.startedAt || Date.now()));
    var dock = $("#msDock");
    if (dock) {
      dock.classList.toggle("done", n === TOTAL);
      $(".ms-dock-n", dock).textContent = n + "/" + TOTAL;
      dock.setAttribute("aria-label", "실습 미션 " + n + "/" + TOTAL + " — 누르면 미션으로 이동");
      $(".ms-dock-ring", dock).style.setProperty("--p", (n / TOTAL * 360) + "deg");
    }
    var nav = $("#navMs");
    if (nav) nav.textContent = n + "/5";
    if (n === TOTAL) showBadge(); else hideBadge();
  }

  function fmtDur(ms) {
    var s = Math.max(0, Math.round(ms / 1000));
    var m = Math.floor(s / 60);
    return m ? m + "분 " + pad(s % 60) + "초" : s + "초";
  }

  function toast(msg, tone) {
    var t = $("#msToast");
    if (!t) return;
    t.innerHTML = msg;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    t.className = "ms-toast show" + (tone ? " " + tone : "");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { t.className = "ms-toast"; }, 3400);
  }

  /* ── 검사 루프 ──────────────────────────────────────────────────── */
  /* 자동 시연(showreel)이 도는 동안에는 잠시 멈춘다 — 무대 위에 알림이 겹치지 않게. */
  var paused = false;
  function pause() { paused = true; clearInterval(timer); timer = 0; }
  function resume() { paused = false; if (!timer && !allDone()) timer = setInterval(poll, 400); }

  function poll() {
    if (paused) return;
    var changed = false;
    MISSIONS.forEach(function (m) {
      if (st.done[m.id]) return;
      var ok = false;
      try { ok = m.check(); } catch (e) { ok = false; }
      if (!ok) return;
      var ev = "";
      try { ev = m.evidence(); } catch (e) { ev = ""; }
      st.done[m.id] = { at: Date.now(), ev: ev };
      if (!st.startedAt) st.startedAt = Date.now();
      changed = true;
      toast("✅ 미션 " + m.id + " 완료 — <b>" + esc(m.name) + "</b> " + esc(ev) +
        " <i>(" + doneCount() + "/" + TOTAL + ")</i>");
    });
    if (changed) {
      if (allDone() && !st.completedAt) { st.completedAt = Date.now(); st.code = makeCode(); }
      if (allDone()) { clearInterval(timer); timer = 0; }
      save();
      paint();
      try {
        document.dispatchEvent(new CustomEvent("kofiu:mission", {
          detail: { done: doneCount(), total: TOTAL, code: st.code }
        }));
      } catch (e) { /* noop */ }
    }
  }

  /* ── 수료 배지 · 리포트 ─────────────────────────────────────────── */
  function makeCode() {
    var src = MISSIONS.map(function (m) { return m.id + ":" + (st.done[m.id] || {}).at; }).join("|") +
      "|" + st.completedAt;
    var h1 = 0x811c9dc5, h2 = 0x1000193;
    for (var i = 0; i < src.length; i++) {
      h1 ^= src.charCodeAt(i); h1 = (h1 * 16777619) >>> 0;
      h2 = (h2 + src.charCodeAt(i) * (i + 7)) >>> 0;
    }
    var A36 = h1.toString(36).toUpperCase().slice(-4);
    var B36 = h2.toString(36).toUpperCase().slice(-4);
    return "KOFIU-5M-" + A36 + "-" + B36;
  }

  function when() {
    var d = new Date(st.completedAt || Date.now());
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " +
      pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST";
  }

  function reportText() {
    var lines = [];
    lines.push("KoFIU 하네스 — 실전 실습 미션 5종 수료 리포트 (연습용)");
    lines.push("───────────────────────────────────────────────");
    lines.push("일시       " + when());
    lines.push("결과       " + doneCount() + " / " + TOTAL + " 완료 · 총 " +
      fmtDur((st.completedAt || Date.now()) - (st.startedAt || Date.now())));
    lines.push("인증 코드  " + (st.code || makeCode()));
    lines.push("환경       " + (navigator.userAgent.match(/(Chrome|Firefox|Safari|Edg)\/[\d.]+/) || ["브라우저"])[0] +
      " · " + innerWidth + "×" + innerHeight + " · " + location.host + location.pathname);
    lines.push("무전송     외부 전송 " + zeroBytes() + "B · 이 탭의 메모리에서만 계산");
    lines.push("");
    MISSIONS.forEach(function (m) {
      var d = st.done[m.id];
      lines.push("[" + m.id + "] " + m.icon + " " + m.name + " — " + m.title);
      lines.push("     " + (d ? "완료 " + clockOf(new Date(d.at)) + " · " + d.ev : "미완료"));
      lines.push("");
    });
    lines.push("※ 이 리포트는 12·21 특강 실습 체험용입니다. 실제 수료증이 아닙니다.");
    return lines.join("\n");
  }

  function reportHtml() {
    var rows = MISSIONS.map(function (m) {
      var d = st.done[m.id];
      return "<tr><td>" + m.id + "</td><td>" + esc(m.icon + " " + m.name) + "</td><td>" + esc(m.title) +
        "</td><td>" + (d ? esc(clockOf(new Date(d.at))) : "—") + "</td><td>" + esc(d ? d.ev : "미완료") + "</td></tr>";
    }).join("");
    return "<h1>KoFIU 하네스 — 실전 실습 미션 5종 수료 리포트</h1>" +
      "<p><b>결과</b> " + doneCount() + " / " + TOTAL + " 완료 · 총 " +
      fmtDur((st.completedAt || Date.now()) - (st.startedAt || Date.now())) +
      " · <b>인증 코드</b> " + esc(st.code || makeCode()) + "</p>" +
      "<p><b>일시</b> " + esc(when()) + " · <b>환경</b> " + esc(innerWidth + "×" + innerHeight) +
      " · <b>외부 전송</b> " + zeroBytes() + "B</p>" +
      "<table border=1 cellspacing=0 cellpadding=5><thead><tr><th>#</th><th>미션</th><th>내용</th>" +
      "<th>완료</th><th>근거</th></tr></thead><tbody>" + rows + "</tbody></table>" +
      "<p style='font-size:11px;color:#666'>※ 12·21 특강 실습 체험용 리포트입니다. 실제 수료증이 아닙니다.</p>";
  }

  function showBadge() {
    var box = $("#msBadge");
    if (!box || !box.hidden) { if (box) paintBadge(); return; }
    box.hidden = false;
    paintBadge();
    setTimeout(function () { try { box.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (e) {} }, 120);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
  }
  function hideBadge() { var b = $("#msBadge"); if (b) { b.hidden = true; } }

  function paintBadge() {
    var code = st.code || makeCode();
    var el = $("#msBdMeta");
    if (el) el.innerHTML = esc(when()) + " · 총 " + fmtDur((st.completedAt || Date.now()) - (st.startedAt || Date.now())) +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      " · 외부 전송 " + zeroBytes() + "B";
    var c = $("#msBdCode");
    if (c) c.textContent = code;
    var r = $("#msReport");
    if (r) r.textContent = reportText();
  }

  /* 발행 게이트(assets/publish-gate.js) — 내려보내기 전에 교정·서식·BOM을 점검하고 안전한 것만 고친다.
     게이트가 없거나 오류가 나도 리포트 생성은 막지 않는다(원문 그대로 내려받는다). */
  function gateDoc(text, kind, name) {
    var G = window.KOFIU_PUBLISH_GATE;
    if (!G || typeof G.guard !== "function") return { text: text, gate: null };
    try {
      var r = G.guard(text, { kind: kind, name: name, profile: "guide", bom: true });
      return { text: r.text, gate: r.gate };
    } catch (e) {
      return { text: text, gate: null };
    }
  }
  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }

  function copyText(txt) {
    var done = function () { toast("인증 코드를 복사했습니다 — 채팅에 붙여 넣으세요."); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done, function () { fallback(txt); done(); });
    } else { fallback(txt); done(); }
  }
  function fallback(txt) {
    var ta = document.createElement("textarea");
    ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
    document.body.removeChild(ta);
  }

  function printReport() {
    var w = window.open("", "_blank");
    if (!w) { toast("팝업이 막혔습니다 — 브라우저 주소창 오른쪽의 팝업 허용을 눌러 주세요.", "warn"); return; }
    w.document.write("<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><title>실습 미션 수료 리포트</title>" +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      "<style>body{font-family:'Malgun Gothic','Apple SD Gothic Neo',sans-serif;color:#111;padding:26px;line-height:1.6}" +
      "h1{font-size:19px;margin:0 0 12px;letter-spacing:-.02em}table{width:100%;border-collapse:collapse;font-size:11.5px;margin-top:10px}" +
      "th,td{border:1px solid #999;padding:5px;text-align:left;vertical-align:top}th{background:#f2f2f2}" +
      "p{font-size:12px;margin:4px 0}@media print{@page{margin:14mm}}</style></head><body>" +
      reportHtml() + "</body></html>");
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) {} }, 250);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 인쇄 창 focus·print 실패를 의도적으로 무시(팝업 차단 등)
  }

  function reset() {
    st = { done: {}, startedAt: 0, completedAt: 0, code: "" };
    try { localStorage.removeItem(KEY); } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 저장소 사용 불가(사생활 모드 등) 시 조용히 건너뛰는 의도적 가드
    hideBadge();
    paint();
    if (!timer) timer = setInterval(poll, 400);
    toast("미션 기록을 지웠습니다 — 1번부터 다시 도전하세요.");
  }

  /* ── 연결 ───────────────────────────────────────────────────────── */
  function go(sel) {
    var t = sel && $(sel);
    if (!t) { toast("이 미션의 무대를 찾지 못했습니다 — 페이지를 새로 열어 주세요.", "warn"); return; }
    try { t.scrollIntoView({ behavior: "smooth", block: "center" }); } catch (e) { t.scrollIntoView(); }
    t.classList.remove("ms-flash"); void t.offsetWidth; t.classList.add("ms-flash");
    setTimeout(function () { t.classList.remove("ms-flash"); }, 2200);
  }

  function init() {
    load();
    var list = $("#msList");
    if (!list) return;
    items().forEach(function (li) {
      var m = BY[+li.dataset.ms];
      if (!m) return;
      var b = $(".ms-go", li);
      if (b) b.addEventListener("click", function () { go(m.go); });
      var p = $(".ms-photo", li);
      if (p) p.addEventListener("click", function () { go(m.photo); });
    });
    var rb = $("#msReset");
    if (rb) rb.addEventListener("click", reset);
    var dock = $("#msDock");
    if (dock) dock.addEventListener("click", function () {
      if (allDone()) { var b = $("#msBadge"); if (b) { b.hidden = false; paintBadge(); } }
      go("#missions");
    });
    var copy = $("#msBdCopy");
    if (copy) copy.addEventListener("click", function () { copyText(st.code || makeCode()); });
    var md = $("#msBdMd");
    if (md) md.addEventListener("click", function () {
      download("KoFIU_실습미션_수료리포트_" + (st.code || "").replace(/[^\w-]/g, "") + ".md",
        "\ufeff" + reportText(), "text/markdown;charset=utf-8");
    });
    var doc = $("#msBdDoc");
    if (doc) doc.addEventListener("click", function () {
      var gd = gateDoc("\ufeff<html><head><meta charset='utf-8'></head><body>" + reportHtml() + "</body></html>", "html", "실습미션 수료리포트");
      download("KoFIU_실습미션_수료리포트.doc", gd.text, "application/msword;charset=utf-8");
    });
    var pr = $("#msBdPrint");
    if (pr) pr.addEventListener("click", printReport);
    paint();
    timer = allDone() ? 0 : setInterval(poll, 400);
    if (/[?&]missions=1(?:&|$)/.test(location.search)) setTimeout(function () { go("#missions"); }, 400);
  }

  window.KOFIU_MISSIONS = {
    MISSION_LIST: MISSIONS,
    state: function () { return { done: Object.keys(st.done).map(Number), total: TOTAL, code: st.code }; },
    report: reportText, reset: reset, poll: poll, go: go, pause: pause, resume: resume
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
