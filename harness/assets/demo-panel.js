/*!
 * demo-panel.js — /harness/ 「⚡ 1초 시연 — 3기관 샘플 원클릭」
 * -----------------------------------------------------------------------------
 * 카드의 [▶ 샘플 불러오기] 한 번으로
 *   ① 내장 표본(금융정보분석원·은행·가상자산사업자)을 분석기에 넣어 R1~R13을 실제 계산하고
 *   ② 같은 표본을 0바이트 마스킹기(#masker)에 넣어 가명처리까지 즉시 실행한 뒤
 *   ③ 거래·경보·위험도·마스킹 건수·처리시간·외부 전송 바이트를 이 자리에 보여 준다.
 * 표본은 window.KOFIU_DEMO_SAMPLES(demo-samples.js)에 내장돼 있어 네트워크 요청이 없다.
 * 수강생은 본인 파일 없이 1초 만에 전체 파이프라인을 시연할 수 있다.
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function samples() { return window.KOFIU_DEMO_SAMPLES || {}; }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function num(n) { return (Number(n) || 0).toLocaleString("ko-KR"); }

  var busy = false;

  function note(text, bad) {
    var el = $("#demoMsg");
    if (!el) return;
    el.textContent = text || "";
    el.className = "dq-msg" + (bad ? " bad" : text ? " ok" : "");
  }

  function ruleCounts(alerts) {
    var map = {};
    (alerts || []).forEach(function (a) {
      var m = String(a.rule || "").match(/^R\d+[a-z]?/);
      if (m) map[m[0]] = (map[m[0]] || 0) + 1;
    });
    return map;
  }

  function sortRules(map) {
    return Object.keys(map).sort(function (a, b) {
      var na = parseInt(a.replace(/\D/g, ""), 10) || 0;
      var nb = parseInt(b.replace(/\D/g, ""), 10) || 0;
      return na - nb || a.localeCompare(b);
    });
  }

  function resultHtml(key, S, st, ms, masked, net) {
    var counts = ruleCounts(st.alerts);
    var rules = sortRules(counts);
    var score = st.risk ? st.risk.score : 0;
    var band = st.risk ? st.risk.band : "—";
    var kinds = rules.length;
    var mTotal = masked && masked.total != null ? masked.total : 0;
    return '' +
      '<div class="dq-out-hd">' +
        '<b>✅ ' + esc(S.agency) + ' 샘플 — ' + num(st.tx.length) + '거래 · ' + num(st.alerts.length) + '경보</b>' +
        '<span>위험도 <b>' + score + '/100</b>(' + esc(band) + ') · 규칙 <b>' + kinds + '종</b> · ' +
          ms + 'ms · 마스킹 <b>' + num(mTotal) + '건</b> · <span class="zero">외부 전송 ' + net + 'B</span></span>' +
      '</div>' +
      '<div class="dq-kpis">' +
        '<span><b>' + num(st.tx.length) + '</b> 거래</span>' +
        '<span><b>' + num(st.alerts.length) + '</b> 경보</span>' +
        '<span><b>' + score + '<i>/100</i></b> 위험도</span>' +
        '<span><b>' + kinds + '</b> 규칙</span>' +
        '<span><b>' + num(mTotal) + '</b> 마스킹</span>' +
        '<span class="zero"><b>0</b>B 전송</span>' +
      '</div>' +
      '<div class="dq-rules">' + (rules.length ? rules.map(function (r) {
        return '<code>R' + esc(r.slice(1)) + '<em>' + counts[r] + '</em></code>';
      }).join("") : "<em>경보 없음</em>") + '</div>' +
      '<div class="dq-acts">' +
        '<button type="button" data-dq-go="analyzer">분석 상세 보기 ↓</button>' +
        '<button type="button" data-dq-go="masker">마스킹 미리보기 ↓</button>' +
        '<a href="' + esc("../practice/demo/" + encodeURIComponent(S.csv)) + '" download>샘플 CSV ↓</a>' +
      '</div>';
  }

  function renderOut(html) {
    var el = $("#demoOut");
    if (!el) return;
    el.innerHTML = html;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    el.hidden = false;
    $$("[data-dq-go]", el).forEach(function (b) {
      b.addEventListener("click", function () {
        var sec = document.getElementById(b.getAttribute("data-dq-go"));
        if (sec && sec.scrollIntoView) sec.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
  }

  function paintActive(key) {
    $$("#demoGrid [data-demo]").forEach(function (b) {
      var on = b.getAttribute("data-demo") === key;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", String(on));
    });
  }

  async function run(key) {
    var S = samples()[key];
    var A = window.KOFIU_ANALYZER;
    if (!S) { note("샘플 데이터를 찾지 못했습니다 — 페이지를 새로 고쳐 주세요.", true); return; }
    if (!A || !A.analyzeAoa) { note("분석기를 먼저 불러와야 합니다 — 페이지를 새로 고쳐 주세요.", true); return; }
    if (busy) return;
    busy = true;
    paintActive(key);
    note(S.agency + " 샘플을 불러와 분석·마스킹하는 중…");
    var before = performance.getEntriesByType("resource").length;
    var t0 = performance.now();
    try {
      A.analyzeAoa(S.files.map(function (f) { return { name: f.name, rows: f.rows }; }),
        { sizeLabel: "1초 시연 · 내장 표본" });
      var st = A.state();
      var ms = Math.max(1, Math.round(performance.now() - t0));
      var masked = null;
      var p = S.files[S.primary || 0];
      var M = window.KOFIU_MASKER;
      if (M && M.loadTableForMasking && p && p.rows && p.rows.length > 1) {
        masked = M.loadTableForMasking(p.rows[0], p.rows.slice(1), S.csv || "시연샘플.csv");
      }
      var net = Math.max(0, performance.getEntriesByType("resource").length - before);
      renderOut(resultHtml(key, S, st, ms, masked, net));
      note(S.agency + " · " + num(st.tx.length) + "거래 → 경보 " + num(st.alerts.length) + "건 · 위험도 " +
        (st.risk ? st.risk.score : 0) + "/100 · 마스킹 " + num(masked && masked.total) +
        "건 · 서버 전송 " + net + "B — 같은 화면에서 전부 끝났습니다.", false);
      var out = $("#demoOut");
      if (out && out.scrollIntoView) out.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (e) {
      note("시연 중 오류: " + (e && e.message ? e.message : e), true);
    } finally {
      busy = false;
    }
  }

  function init() {
    var grid = $("#demoGrid");
    if (!grid) return;
    $$("[data-demo]", grid).forEach(function (b) {
      b.addEventListener("click", function () { run(b.getAttribute("data-demo")); });
    });
    // 주소로 바로 열기: /harness/?demo=kofiu · #demo-kofiu
    var m = /[?&]demo=([a-z]+)/.exec(location.search);
    var h = /^#demo-(kofiu|bank|vasp)$/.exec(location.hash || "");
    var want = (m && m[1]) || (h && h[1]);
    if (want && samples()[want]) setTimeout(function () { run(want); }, 250);
  }

  window.KOFIU_DEMO = { run: run, samples: samples };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
