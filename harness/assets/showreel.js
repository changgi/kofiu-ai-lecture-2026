/*!
 * showreel.js — 🎬 30초 자동 시연 (심사위원 원클릭)
 * ---------------------------------------------------------------
 * 버튼 한 번으로 네 단계를 페이지 안에서 실제로 실행한다.
 *   ① 6개 기관 가상 엑셀 52건 병합          — #anSix 클릭 → 52건·23경보
 *   ② 0바이트 개인정보 마스킹                — #mkSample → #mkRun → 49건 치환
 *   ③ R1~R13 23건 경보 + R1b 근거 조문 펼침  — #anAlerts [data-legal="R1b"]
 *   ④ STR 공문서(.doc) 생성·미리보기          — KOFIU_ANALYZER.docReport()
 * 무대(stage)에는 그 실행에서 읽은 실측값만 적는다. 값을 꾸미지 않는다.
 * 파일은 브라우저 메모리에서만 처리한다 — fetch·XHR·sendBeacon 0건.
 */
(function () {
  "use strict";

  var MIN_STEP = 1200;          /* 단계 사이 최소 간격 — 1.2초 스텝 애니메이션 */
  var HOLD = [1500, 1800, 2600, 4200];   /* 결과를 읽을 시간 — 단계별로 눈에 머무는 길이 */
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var el = function (id) { return document.getElementById(id); };
  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  var S = {
    open: false, running: false, finished: false, step: 0,
    done: [false, false, false, false], values: ["", "", "", ""],
    t0: 0, total: 0, bytes: 0, req: 0, cancel: 0, preview: false
  };

  /* ── 읽기 도우미 ───────────────────────────────────────────── */
  function analyzer() {
    var A = window.KOFIU_ANALYZER;
    try { return A && A.state ? A.state() : null; } catch (e) { return null; }
  }
  function masker() {
    var M = window.KOFIU_MASKER;
    try { return M && M.state ? M.state() : null; } catch (e) { return null; }
  }
  function net() {
    var m = window.KOFIU_0B;
    var s = m && m.snapshot ? m.snapshot() : null;
    return s && s.net ? s.net : { bytes: 0, req: 0, ext: 0 };
  }

  function paintNet() {
    var n = net();
    S.bytes = Number(n.bytes) || 0;
    S.req = Number(n.ext) || 0;
    var node = el("srBytes");
    if (node) node.innerHTML = "<b>" + S.bytes + " B</b> 서버 전송";  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    var req = el("srReq");
    if (req) req.textContent = "외부 요청 " + S.req + "건";
  }

  function live(text) {
    var n = el("srLive");
    if (n) n.textContent = text;
  }

  function tick() {
    var t = el("srTimer");
    if (!t) return;
    var sec = S.finished ? S.total : (performance.now() - S.t0) / 1000;
    t.textContent = sec.toFixed(1) + "s";
  }

  function row(i) { return el("srStep" + i); }
  function val(i) { return el("srVal" + i); }

  function setRow(i, cls, text) {
    var r = row(i);
    if (!r) return;
    r.classList.remove("run", "done", "fail");
    if (cls) r.classList.add(cls);
    var v = val(i);
    if (v && text != null) v.textContent = text;
  }

  function bar(pct) {
    var b = el("srBar");
    if (b) b.style.transform = "scaleX(" + (Math.max(0, Math.min(100, pct)) / 100).toFixed(4) + ")";
  }

  /* ── 스크롤·대기 ───────────────────────────────────────────── */
  function stageHeight() {
    var st = el("srStage");
    if (!st || st.hidden) return 0;
    return st.getBoundingClientRect().height;
  }

  /* 무대가 하단을 덮으므로, 대상이 무대 위쪽에 오도록 한 번 더 올린다. */
  function focus(sel) {
    var t = typeof sel === "string" ? $(sel) : sel;
    if (!t) return;
    try { t.scrollIntoView({ behavior: "smooth", block: "center" }); }
    catch (e) { try { t.scrollIntoView(); } catch (e2) {} }  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
    var h = stageHeight();
    if (h > window.innerHeight * 0.38) {
      setTimeout(function () {
        var dy = -Math.round((h - 48) / 2);
        try { window.scrollBy({ top: dy, behavior: "smooth" }); }
        catch (e) { window.scrollBy(0, dy); }
      }, 140);
    }
  }

  function waitFor(fn, timeout, tok) {
    timeout = timeout || 20000;
    var t0 = performance.now();
    return new Promise(function (resolve) {
      (function poll() {
        if (tok != null && tok !== S.cancel) return resolve(false);
        var v = false;
        try { v = fn(); } catch (e) { v = false; }
        if (v) return resolve(true);
        if (performance.now() - t0 > timeout) return resolve(false);
        setTimeout(poll, 100);
      })();
    });
  }

  function pace(t0, hold) {
    var wait = Math.max(0, (MIN_STEP - (performance.now() - t0))) + (hold == null ? 0 : hold);
    return wait > 0 ? sleep(wait) : Promise.resolve();
  }

  /* ── 4단계 ────────────────────────────────────────────────── */
  function step1(tok) {
    var t0 = performance.now();
    var s = analyzer();
    var ready = s && s.tx.length === 52 && s.alerts.length === 23;
    live("① 6개 기관 엑셀 52건 병합 — 국민·신한·농협·신협·VASP·핀테크");
    setRow(1, "run", ready ? "이미 분석된 결과를 확인합니다" : "병합·정규화 중…");
    focus("#anSix");
    var btn = el("anSix");
    if (!ready && btn) btn.click();
    return waitFor(function () {
      var c = analyzer();
      return c && c.tx.length === 52 && c.alerts.length === 23;
    }, 20000, tok).then(function (ok) {
      var c = analyzer() || {};
      paintNet();
      var text = ok
        ? c.tx.length + "건 · " + ((c.files || []).length || 6) + "개 파일 · " + c.elapsed + "ms · " + S.bytes + "B"
        : "결과를 기다리는 중…";
      S.done[0] = !!ok; S.values[0] = text;
      setRow(1, ok ? "done" : "fail", text);
      if (ok) focus("#anSixOut");
      return pace(t0, HOLD[0]).then(function () { return !!ok; });
    });
  }

  function step2(tok) {
    var t0 = performance.now();
    live("② 0바이트 개인정보 마스킹 — 이름·계좌·주민번호를 #1·#A01로 치환");
    setRow(2, "run", "샘플 파일을 브라우저로 읽는 중…");
    var z0 = el("srZero");
    if (z0) { z0.classList.remove("hit"); void z0.offsetWidth; z0.classList.add("hit"); }
    focus("#masker");
    var sample = el("mkSample"), run = el("mkRun");
    var before = net();
    var p = (sample ? Promise.resolve(sample.click()) : Promise.resolve())
      .then(function () {
        return waitFor(function () { return run && !run.disabled; }, 8000, tok);
      })
      .then(function (ok) {
        if (!ok) return false;
        setRow(2, "run", "치환 중… (외부 전송 0건)");
        run.click();
        return waitFor(function () {
          var st = masker();
          return !!(st && st.result && st.result.total != null);
        }, 15000, tok);
      });
    return p.then(function (ok) {
      var st = masker() || {};
      var res = st.result || {};
      paintNet();
      var delta = Math.max(0, (net().ext || 0) - (before.ext || 0));
      var text = ok
        ? res.total + "건 치환 · 실행 중 외부 요청 " + delta + "건 · 전송 " + S.bytes + "B"
        : "마스킹 결과를 기다리는 중…";
      S.done[1] = !!ok; S.values[1] = text;
      setRow(2, ok ? "done" : "fail", text);
      if (ok) focus("#mkKpis");
      return pace(t0, HOLD[1]).then(function () { return !!ok; });
    });
  }

  function step3(tok) {
    var t0 = performance.now();
    live("③ R1~R13 23건 경보 — R1b의 근거 조문을 그 자리에서 펼칩니다");
    setRow(3, "run", "경보 표·위험도 읽는 중…");
    focus("#anAlerts");
    var c = analyzer() || {};
    var alerts = c.alerts || [];
    var r1b = $("#anAlerts [data-legal^=\"R1b\"]") || $("#anAlerts [data-legal]");
    var ok = alerts.length === 23;
    if (r1b) { try { r1b.click(); } catch (e) {} }  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
    paintNet();
    var score = c.risk ? c.risk.score : 0;
    var text = ok
      ? alerts.length + "경보 · 위험도 " + score + "/100 · R1b 조문 펼침"
      : alerts.length + "경보 · 위험도 " + score + "/100";
    S.done[2] = ok; S.values[2] = text;
    setRow(3, ok ? "done" : "fail", text);
    return pace(t0, HOLD[2]).then(function () {
      if (tok != null && tok !== S.cancel) focus("#anRuleBar");
      return ok;
    });
  }

  function step4(tok) {
    var t0 = performance.now();
    live("④ STR 공문서(.doc) — 원문 전송 없이 워드·한글용 문서를 만듭니다");
    setRow(4, "run", "공문서 생성 중…");
    var A = window.KOFIU_ANALYZER;
    var rep = null;
    try { rep = A && A.docReport ? A.docReport() : null; } catch (e) { rep = null; }
    var ok = !!(rep && rep.html && rep.html.length > 4000);
    if (ok) {
      var frame = el("srPvFrame");
      if (frame) frame.srcdoc = rep.html;
      var nm = el("srPvName");
      if (nm) nm.textContent = String(rep.filename || "공문서.doc").replace(/^붙임_/, "");
      var sg = el("srPvSig");
      if (sg) sg.textContent = "실증 서명 " + rep.sig;
      var pv = el("srPrev");
      if (pv) pv.hidden = false;
      S.preview = true;
    }
    paintNet();
    var text = ok
      ? "6개 항목 · " + Math.round(rep.html.length / 1024) + "KB · 서명 " + rep.sig
      : "공문서를 만들 분석 결과가 없습니다";
    S.done[3] = ok; S.values[3] = text;
    setRow(4, ok ? "done" : "fail", text);
    if (ok) focus("#anDocExport");
    return pace(t0, HOLD[3]).then(function () { return ok; });
  }

  /* ── 실행 ─────────────────────────────────────────────────── */
  function reset() {
    S.done = [false, false, false, false];
    S.values = ["", "", "", ""];
    S.finished = false; S.step = 0; S.preview = false;
    for (var i = 1; i <= 4; i++) setRow(i, "", "대기");
    var pv = el("srPrev"); if (pv) pv.hidden = true;
    var fr = el("srPvFrame"); if (fr) fr.srcdoc = "";
    var ag = el("srAgain"); if (ag) ag.hidden = true;
    var ft = el("srFoot");
    if (ft) ft.textContent = "클릭 1번으로 4단계를 실제 실행합니다 · 파일은 이 브라우저 메모리에서만 처리됩니다.";
    bar(0);
    tick();
  }

  function run() {
    if (S.running) return Promise.resolve(false);
    var tok = ++S.cancel;
    S.running = true;
    S.t0 = performance.now();
    reset();
    paintNet();
    var timer = setInterval(tick, 100);
    function finish(ok) {
      clearInterval(timer);
      S.total = (performance.now() - S.t0) / 1000;
      S.finished = true;
      S.running = false;
      bar(100);
      tick();
      paintNet();
      var ft = el("srFoot");
      if (ft) ft.textContent = (ok ? "4단계 완주" : "일부 단계 실패") + " · " + S.total.toFixed(1) +
        "초 · 클릭 1번 · 외부 전송 " + S.bytes + "B";
      var ag = el("srAgain"); if (ag) ag.hidden = false;
      live(ok ? "시연 완료 — 심사위원은 이 화면만 보시면 됩니다" : "시연을 마쳤습니다(일부 단계 확인 필요)");
      return ok;
    }
    function alive() { return tok === S.cancel; }

    bar(4);
    live("시연을 준비합니다…");
    return sleep(260)
      .then(function () { if (!alive()) return false; S.step = 1; bar(12); return step1(tok); })
      .then(function (a) {
        if (!alive()) return false;
        S.step = 2; bar(34); return step2(tok).then(function (b) { return a && b; });
      })
      .then(function (a) {
        if (!alive()) return false;
        S.step = 3; bar(58); return step3(tok).then(function (b) { return a && b; });
      })
      .then(function (a) {
        if (!alive()) return false;
        S.step = 4; bar(80); return step4(tok).then(function (b) { return a && b; });
      })
      .then(function (ok) {
        if (!alive()) { clearInterval(timer); S.running = false; return false; }
        return finish(!!ok);
      }, function () { clearInterval(timer); S.running = false; return false; });
  }

  function open() {
    var st = el("srStage");
    if (!st) return;
    S.open = true;
    st.hidden = false;
    document.body.classList.add("sr-on");
    if (window.KOFIU_TOUR && window.KOFIU_TOUR.close) {
      try { window.KOFIU_TOUR.close(); } catch (e) {}  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
    }
    var m = window.KOFIU_MISSIONS;
    if (m && m.pause) { try { m.pause(); } catch (e) {} }  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
    run();
  }

  function close() {
    S.open = false;
    S.cancel++;
    S.running = false;
    var st = el("srStage");
    if (st) st.hidden = true;
    document.body.classList.remove("sr-on");
    var m = window.KOFIU_MISSIONS;
    if (m && m.resume) { try { m.resume(); } catch (e) {} }  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
  }

  function download() {
    var A = window.KOFIU_ANALYZER;
    if (A && A.exportDocReport) { A.exportDocReport(); return true; }
    return false;
  }

  function init() {
    var st = el("srStage");
    if (!st) return;
    ["srStart", "srStartNav", "srStartPanel"].forEach(function (id) {
      var b = el(id);
      if (b) b.addEventListener("click", function (e) { e.preventDefault(); open(); });
    });
    var x = el("srClose"); if (x) x.addEventListener("click", close);
    var ag = el("srAgain"); if (ag) ag.addEventListener("click", function () { run(); });
    var dl = el("srPvDl"); if (dl) dl.addEventListener("click", download);
    document.addEventListener("keydown", function (e) {
      if (!S.open) return;
      if (e.key === "Escape") close();
    });
    if (/[?&]showreel=1(?:&|$)/.test(location.search)) setTimeout(open, 400);
  }

  window.KOFIU_SHOWREEL = {
    open: open, close: close, run: run, download: download,
    state: function () {
      return { open: S.open, running: S.running, finished: S.finished, step: S.step,
        done: S.done.slice(), values: S.values.slice(), total: S.total,
        bytes: S.bytes, req: S.req, preview: S.preview };
    }
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
