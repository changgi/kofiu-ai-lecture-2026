/*!
 * tour.js — 🎯 1분 핵심 시연 투어 (심사위원·초심자용)
 * ---------------------------------------------------------------
 * 상단 히어로·툴바의 버튼 한 번으로 3단계를 안내한다.
 *   ① 6개 기관 52건 병합 → 23경보(51ms · 0B)   — #anSix 를 그 자리에서 실행
 *   ② 관세청·공정위 1클릭 기관 확산            — #anLens 프리셋 전환
 *   ③ PII 비식별화 → 프롬프트 직결              — #masker 샘플 마스킹
 * 투어는 화면을 스크롤하고 기존 버튼을 대신 눌러 줄 뿐, 값을 바꾸지 않는다.
 * 모든 계산은 페이지 안에서만 — 네트워크 요청 0건.
 */
(function () {
  "use strict";

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var state = { open: false, i: 0, done: [0, 0, 0], t0: 0, busy: false, finished: false };

  var STEPS = [
    {
      no: "1",
      title: "6개 기관 52건 → 23경보",
      lead: "국민·신한·농협·신협·가상자산거래소·핀테크, 서식이 다른 여섯 파일을 한 번에 병합합니다. 파일은 이 브라우저 메모리에서만 읽고 R1~R13을 JavaScript로 계산합니다 — 업로드 폼도, fetch도 없습니다.",
      target: "#analyzer"
    },
    {
      no: "2",
      title: "관세청·공정위 — 같은 엔진, 1클릭 확산",
      lead: "열 이름·임계치·근거 법령만 바꾸면 다른 기관 업무가 됩니다. 관세청은 외국환거래법 R11(분할 신고)으로 9건→3경보, 공정위는 하도급법 자금 흐름으로 10건→3경보를 잡습니다.",
      target: "#anLens"
    },
    {
      no: "3",
      title: "PII 비식별화 → 프롬프트 직결",
      lead: "이름·계좌·주민번호를 #1·#A01로 바꾼 표가 그대로 AI 프롬프트의 자료 칸에 들어갑니다. 원문은 PC 밖으로 나가지 않고, AI가 쓴 답변은 매핑표로 이 브라우저에서 되돌립니다.",
      target: "#masker"
    }
  ];

  function injectCSS() {
    if (document.getElementById("tour-css")) return;
    var st = document.createElement("style");
    st.id = "tour-css";
    st.textContent = [
      ".tour-bar{position:fixed;left:50%;transform:translateX(-50%);top:84px;width:min(1060px,calc(100vw - 24px));",
      "z-index:75;border:1px solid rgba(212,175,55,.55);border-radius:8px;background:linear-gradient(180deg,#0D1524,#080D17);",
      "box-shadow:0 18px 48px rgba(0,0,0,.55);color:var(--ink,#E7EDF7);overflow:hidden}",
      ".tour-bar[hidden]{display:none}",
      ".tour-in{display:flex;align-items:center;gap:14px;padding:11px 12px 10px 14px}",
      ".tour-no{flex:none;width:34px;height:34px;border:1px solid var(--gold,#D4AF37);border-radius:50%;",
      "display:grid;place-items:center;font-size:13px;font-weight:800;color:var(--gold2,#F0D77A);letter-spacing:0}",
      ".tour-copy{min-width:0;flex:1 1 auto}",
      ".tour-copy b{display:block;font-size:13.5px;color:var(--ink,#E7EDF7);letter-spacing:-.01em;line-height:1.35}",
      ".tour-copy span{display:block;font-size:11.5px;color:var(--muted,#9AA7BD);line-height:1.55;margin-top:2px}",
      ".tour-live{flex:none;font-size:11.5px;font-weight:700;color:var(--cyan,#5EEAD4);white-space:nowrap;",
      "border:1px solid rgba(94,234,212,.32);background:rgba(94,234,212,.07);border-radius:5px;padding:5px 9px}",
      ".tour-acts{flex:none;display:flex;align-items:center;gap:6px}",
      ".tour-acts button{font-family:inherit;font-size:11.5px;font-weight:700;color:var(--ink,#E7EDF7);background:transparent;",
      "border:1px solid var(--line2,#26324A);border-radius:5px;padding:6px 11px;cursor:pointer;white-space:nowrap}",
      ".tour-acts button:hover{border-color:var(--gold,#D4AF37);color:var(--gold2,#F0D77A)}",
      ".tour-acts button.primary{background:var(--gold,#D4AF37);border-color:var(--gold,#D4AF37);color:#0A101C}",
      ".tour-acts button.primary:hover{background:var(--gold2,#F0D77A);color:#0A101C}",
      ".tour-acts button.alt{color:var(--gold2,#F0D77A);border-color:rgba(212,175,55,.45)}",
      ".tour-acts button.x{border:0;padding:6px 8px;font-size:13px;color:var(--soft,#6F7D95)}",
      ".tour-acts button[disabled]{opacity:.45;cursor:progress}",
      ".tour-prog{height:2px;background:rgba(212,175,55,.16)}",
      ".tour-prog i{display:block;height:100%;width:100%;transform:scaleX(0);transform-origin:left center;background:var(--gold,#D4AF37);transition:transform .28s cubic-bezier(.4,0,.2,1)}",
      ".tour-flash{outline:2px solid var(--gold,#D4AF37);outline-offset:4px;border-radius:6px;transition:outline-color .2s}",
      "@media(max-width:860px){",
      "body.tour-on{padding-bottom:168px}",
      ".tour-bar{top:auto;bottom:10px;width:calc(100vw - 16px)}",
      ".tour-in{flex-wrap:wrap;gap:8px 10px;padding:10px 10px 9px 11px}",
      ".tour-no{width:26px;height:26px;font-size:11.5px}",
      ".tour-copy{flex:1 1 calc(100% - 40px)}",
      ".tour-copy b{font-size:12.5px}.tour-copy span{font-size:11px}",
      ".tour-live{order:4}.tour-acts{order:5;margin-left:auto}",
      "}",
      "@media(prefers-reduced-motion:reduce){.tour-bar,.tour-prog i{transition:none}}"
    ].join("");
    document.head.appendChild(st);
  }

  function el(id) { return document.getElementById(id); }

  function metrics(text) {
    var live = el("tourLive");
    if (live) live.textContent = text;
  }

  function paint() {
    var s = STEPS[state.i] || STEPS[0];
    var bar = el("tourBar");
    if (!bar) return;
    el("tourNo").textContent = state.finished ? "✓" : s.no;
    el("tourTitle").textContent = state.finished ? "1분 투어 완료" : s.title;
    el("tourWhy").textContent = state.finished
      ? "세 단계를 모두 마쳤습니다. 같은 화면에서 공문서 보고서(.doc)까지 바로 받을 수 있습니다."
      : s.lead;
    var progEl = el("tourProg");
    if (progEl) progEl.style.transform = state.finished ? "scaleX(1)"
      : "scaleX(" + Math.min(1, state.i / STEPS.length + 0.08).toFixed(3) + ")";
    var next = el("tourNext"), prev = el("tourPrev"), alt = el("tourAlt");
    next.textContent = state.finished ? "다시 시작 ↺" : (state.i === STEPS.length - 1 ? "투어 마치기 ✓" : "다음 단계 →");
    next.disabled = false;
    prev.disabled = state.i === 0 && !state.finished;
    alt.hidden = true;
    alt.textContent = "";
    if (!state.finished && state.i === 1) {
      alt.hidden = false;
      alt.textContent = "공정위도 1클릭 →";
      alt.dataset.act = "ftc";
    } else if (!state.finished && state.i === 2) {
      alt.hidden = false;
      alt.textContent = "프롬프트 복사";
      alt.dataset.act = "copy";
    } else if (state.finished) {
      alt.hidden = false;
      alt.textContent = "📄 보고서(.doc) 받기";
      alt.dataset.act = "doc";
    }
    bar.hidden = false;
  }

  function scrollTo(sel, block) {
    var t = typeof sel === "string" ? $(sel) : sel;
    if (!t) return;
    try { t.scrollIntoView({ behavior: "smooth", block: block || "center" }); }
    catch (e) { t.scrollIntoView(); }
  }

  function flash(node) {
    if (!node) return;
    node.classList.add("tour-flash");
    setTimeout(function () { node.classList.remove("tour-flash"); }, 2600);
  }

  function waitFor(fn, timeout) {
    timeout = timeout || 12000;
    var t0 = performance.now();
    return new Promise(function (resolve) {
      (function tick() {
        var v = false;
        try { v = fn(); } catch (e) { v = false; }
        if (v) return resolve(true);
        if (performance.now() - t0 > timeout) return resolve(false);
        setTimeout(tick, 120);
      })();
    });
  }

  function analyzerState() {
    var A = window.KOFIU_ANALYZER;
    if (!A || !A.state) return null;
    return A.state();
  }

  function zeroBytes() {
    var m = window.KOFIU_0B, snap = m && m.snapshot ? m.snapshot() : null;
    return snap ? snap.net.bytes : 0;
  }

  function step1() {
    var s = analyzerState();
    var ready = s && s.tx.length === 52 && s.alerts.length === 23;
    var btn = el("anSix");
    if (!ready && btn) btn.click();
    return waitFor(function () {
      var c = analyzerState();
      return c && c.tx.length === 52 && c.alerts.length === 23;
    }, 20000).then(function (ok) {
      var c = analyzerState() || {};
      var sc = c.risk ? c.risk.score : 0;
      metrics(ok ? (c.tx.length + "건 · " + c.alerts.length + "경보 · 위험도 " + sc + " · " + c.elapsed + "ms · " + zeroBytes() + "B")
                 : "결과를 기다리는 중…");
      scrollTo("#anSixOut", "center");
      flash($("#anSixOut"));
      state.done[0] = ok ? 1 : 0;
      return ok;
    });
  }

  function step2() {
    scrollTo("#anLens", "center");
    var b = $('#anLens [data-lens="customs"]');
    if (b) b.click();
    return waitFor(function () {
      var c = analyzerState();
      return c && c.agency === "customs";
    }, 15000).then(function (ok) {
      var c = analyzerState() || {};
      metrics(ok ? ("관세청 " + c.tx.length + "건 · " + c.alerts.length + "경보 · 위험도 " + (c.risk ? c.risk.score : 0))
                 : "관세청 표본을 불러오는 중…");
      scrollTo("#anAgencyOut", "center");
      flash($("#anAgencyOut"));
      state.done[1] = ok ? 1 : 0;
      return ok;
    });
  }

  function switchAgency(key) {
    var b = $('#anLens [data-lens="' + key + '"]');
    if (b) b.click();
    return waitFor(function () {
      var c = analyzerState();
      return c && c.agency === key;
    }, 15000).then(function (ok) {
      var c = analyzerState() || {};
      var name = { customs: "관세청", ftc: "공정위", kofiu: "금융정보분석원" }[key] || key;
      metrics(ok ? (name + " " + c.tx.length + "건 · " + c.alerts.length + "경보 · 위험도 " + (c.risk ? c.risk.score : 0))
                 : name + " 전환 중…");
      var alt = el("tourAlt");
      if (alt && key === "ftc") { alt.dataset.act = "customs"; alt.textContent = "관세청으로 되돌리기"; }
      scrollTo("#anAgencyOut", "center");
      flash($("#anAgencyOut"));
      return ok;
    });
  }

  function step3() {
    scrollTo("#masker", "center");
    var sample = el("mkSample"), run = el("mkRun");
    if (sample) sample.click();
    return waitFor(function () { return run && !run.disabled; }, 8000).then(function () {
      if (run) run.click();
      return waitFor(function () {
        var copy = el("mkCopy");
        var st = window.KOFIU_MASKER && window.KOFIU_MASKER.state ? window.KOFIU_MASKER.state() : null;
        return (copy && !copy.disabled) || (st && st.result);
      }, 15000);
    }).then(function (ok) {
      var st = window.KOFIU_MASKER && window.KOFIU_MASKER.state ? window.KOFIU_MASKER.state() : null;
      var n = st && st.result && st.result.total != null ? st.result.total : (st && st.stats ? st.stats.total : 0);
      metrics(ok ? ("비식별화 " + (n || "완료") + "건 · 프롬프트 조립 완료 · 0B") : "마스킹 결과를 기다리는 중…");
      scrollTo("#mkPrompt", "center");
      flash($("#mkPrompt"));
      state.done[2] = ok ? 1 : 0;
      return ok;
    });
  }

  function enter(i) {
    state.i = i;
    state.finished = false;
    paint();
    metrics("실행 중…");
    var fn = [step1, step2, step3][i];
    state.busy = true;
    var nx = el("tourNext"), pv = el("tourPrev"), al = el("tourAlt");
    var label = nx ? nx.textContent : "";
    if (nx) { nx.disabled = true; nx.textContent = "실행 중…"; }
    if (pv) pv.disabled = true;
    if (al) al.disabled = true;
    var done = function () {
      state.busy = false;
      if (nx) { nx.disabled = false; nx.textContent = label; }
      if (pv) pv.disabled = false;
      if (al) al.disabled = false;
      return true;
    };
    var p = fn ? fn() : Promise.resolve(true);
    return p.then(done, function () { return done(); });
  }

  function finish() {
    state.finished = true;
    state.busy = false;
    var sec = Math.max(1, Math.round((performance.now() - state.t0) / 1000));
    metrics("총 " + sec + "초 · 클릭 3번 · 서버 전송 " + zeroBytes() + "B");
    paint();
  }

  function open() {
    if (!el("tourBar")) return;
    state.open = true;
    state.t0 = performance.now();
    state.finished = false;
    document.body.classList.add("tour-on");
    enter(0);
  }

  function close() {
    state.open = false;
    var bar = el("tourBar");
    if (bar) bar.hidden = true;
    document.body.classList.remove("tour-on");
  }

  function next() {
    if (state.busy) return;
    if (state.finished) { state.i = 0; state.t0 = performance.now(); state.done = [0, 0, 0]; enter(0); return; }
    if (state.i >= STEPS.length - 1) { finish(); return; }
    enter(state.i + 1);
  }

  function prev() {
    if (state.busy) return;
    if (state.finished) { state.finished = false; state.i = STEPS.length - 1; paint(); return; }
    if (state.i > 0) enter(state.i - 1);
  }

  function alt() {
    var btn = el("tourAlt");
    var act = btn && btn.dataset.act;
    if (act === "ftc") { switchAgency("ftc"); return; }
    if (act === "customs") { switchAgency("customs"); return; }
    if (act === "copy") {
      var c = el("mkCopy");
      if (c) c.click();
      var live = el("tourLive");
      var before = live ? live.textContent : "";
      metrics("프롬프트를 복사했습니다 — 클라우드 AI에 붙여넣으세요");
      setTimeout(function () { metrics(before); }, 2600);
      return;
    }
    if (act === "doc") {
      var A = window.KOFIU_ANALYZER;
      if (A && A.exportDocReport) A.exportDocReport();
      scrollTo("#anDocExport", "center");
      flash($("#anDocExport"));
    }
  }

  function init() {
    injectCSS();
    var bar = el("tourBar");
    if (!bar) return;
    var starts = [el("tourStart"), el("tourStartNav"), el("tourStartHero")];
    starts.forEach(function (b) { if (b) b.addEventListener("click", function (e) { e.preventDefault(); open(); }); });
    el("tourNext").addEventListener("click", next);
    el("tourPrev").addEventListener("click", prev);
    el("tourClose").addEventListener("click", close);
    el("tourAlt").addEventListener("click", alt);
    document.addEventListener("keydown", function (e) {
      if (!state.open) return;
      if (e.key === "Escape") close();
      else if (e.key === "ArrowRight") next();
      else if (e.key === "ArrowLeft") prev();
    });
    if (/[?&]tour=1(?:&|$)/.test(location.search)) setTimeout(open, 500);
  }

  window.KOFIU_TOUR = { open: open, close: close, next: next, prev: prev,
    step: function (i) { return enter(i); }, state: function () { return { open: state.open, i: state.i, finished: state.finished, done: state.done.slice() }; },
    STEPS: STEPS };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
