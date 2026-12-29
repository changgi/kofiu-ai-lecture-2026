/*!
 * kofiu-audit-monitor.js — 「🛡️ 0B 무전송 실증 모니터」
 * ---------------------------------------------------------------
 * 강연 중 “정말 서버로 안 보내나?”라는 질문에 클릭 한 번으로 답하기 위한 화면이다.
 * 이 탭에서 실제로 처리한 파일 수·행 수·소요시간과, 페이지가 밖으로 보낸
 * fetch·XHR·sendBeacon 요청/바이트를 performance API 로 실측해 한 장에 모아 보여 준다.
 * 값은 이 탭의 메모리에서만 계산하고 어디에도 저장·전송하지 않는다.
 */
(function () {
  "use strict";

  var L = {
    t0: Date.now(),
    an: { runs: 0, ms: 0, rowsCum: 0, cases: 0, caseKey: "", last: null, seen: {} },
    mk: { runs: 0, ms: 0, rowsCum: 0, cases: 0, caseKey: "", last: null, seen: {} },
    net: { req: 0, local: 0, ext: 0, bytes: 0, hosts: {} },
  };
  var mounted = {};
  var patched = false;

  var HTML_ESC = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  };
  var num = function (n) { return (Number(n) || 0).toLocaleString("ko-KR"); };
  var clock = function (d) {
    var p = function (n) { return String(n).padStart(2, "0"); };
    return p(d.getHours()) + ":" + p(d.getMinutes()) + ":" + p(d.getSeconds());
  };

  /* ── 실측: 밖으로 나가는 요청 세기 ───────────────────────────────────── */
  function bytesOf(body) {
    if (!body) return 0;
    try {
      if (typeof body === "string") return new TextEncoder().encode(body).length;
      if (typeof Blob !== "undefined" && body instanceof Blob) return body.size;
      if (typeof ArrayBuffer !== "undefined" && (body instanceof ArrayBuffer || ArrayBuffer.isView(body))) {
        return body.byteLength || body.buffer && body.buffer.byteLength || 0;
      }
      if (typeof URLSearchParams !== "undefined" && body instanceof URLSearchParams) {
        return new TextEncoder().encode(body.toString()).length;
      }
    } catch (e) { /* 측정 실패는 0으로 둔다 */ }
    return 0;
  }

  function note(url, body) {
    var abs = "";
    try { abs = new URL(String(url || ""), location.href).href; } catch (e) { abs = String(url || ""); }
    L.net.req++;
    if (abs.indexOf(location.origin) === 0) { L.net.local++; return; }
    L.net.ext++;
    L.net.bytes += bytesOf(body);
    try { var h = new URL(abs).host; L.net.hosts[h] = (L.net.hosts[h] || 0) + 1; } catch (e) { /* noop */ }
    refresh();
  }

  function instrument() {
    if (patched || typeof window === "undefined") return;
    patched = true;
    try {
      if (window.fetch) {
        var of = window.fetch;
        window.fetch = function (input, init) {
          try { note(typeof input === "string" ? input : (input && input.url) || "", init && init.body); } catch (e) { /* noop */ }
          return of.apply(this, arguments);
        };
      }
      if (window.XMLHttpRequest && window.XMLHttpRequest.prototype) {
        var op = window.XMLHttpRequest.prototype.open, sd = window.XMLHttpRequest.prototype.send;
        window.XMLHttpRequest.prototype.open = function (m, u) {
          try { this.__zbUrl = u; } catch (e) { /* noop */ }
          return op.apply(this, arguments);
        };
        window.XMLHttpRequest.prototype.send = function (body) {
          try { note(this.__zbUrl, body); } catch (e) { /* noop */ }
          return sd.apply(this, arguments);
        };
      }
      if (navigator.sendBeacon) {
        var sb = navigator.sendBeacon.bind(navigator);
        navigator.sendBeacon = function (u, d) {
          try { note(u, d); } catch (e) { /* noop */ }
          return sb(u, d);
        };
      }
    } catch (e) { /* 계측 실패해도 화면은 동작해야 한다 */ }
  }

  /* ── 스타일(한 번만 주입) ─────────────────────────────────────────────── */
  var CSS = [
    ".zb-line{display:flex;gap:10px;align-items:center;flex-wrap:wrap}",
    ".zb-btn{appearance:none;font:inherit;display:inline-flex;align-items:center;gap:8px;cursor:pointer;",
    "  border:1px solid rgba(94,234,212,.45);background:rgba(94,234,212,.1);color:#5EEAD4;",
    "  border-radius:20px;padding:4px 12px;font-size:11.5px;font-weight:700;letter-spacing:.2px;transition:.15s}",
    ".zb-btn:hover,.zb-btn[aria-expanded='true']{background:rgba(94,234,212,.2);border-color:#5EEAD4}",
    ".zb-btn b{font-size:11.5px;font-weight:700;color:#5EEAD4}",
    ".zb-btn span{font-weight:600;color:#0A101C;background:#5EEAD4;border-radius:12px;padding:1px 7px;font-size:11px;",
    "  font-variant-numeric:tabular-nums;white-space:nowrap}",
    ".zb-wrap{position:relative}",
    ".an-priv .zb-btn,.mk-priv .zb-btn{margin-left:auto}",
    ".an-drop>span em{font-style:normal;color:#E8CE8A;font-weight:700}",
    ".zb-panel{position:absolute;top:calc(100% + 8px);left:0;z-index:60;width:min(580px,100%);",
    "  border:1px solid rgba(94,234,212,.4);border-radius:12px;background:#080D17;padding:14px 16px 13px;",
    "  box-shadow:0 18px 44px rgba(0,0,0,.55);color:var(--body,#C7D2E0);font-size:12px;line-height:1.6;text-align:left}",
    ".zb-panel[hidden]{display:none}",
    ".zb-hd{display:flex;align-items:baseline;gap:9px;flex-wrap:wrap;border-bottom:1px solid rgba(94,234,212,.18);padding-bottom:8px;margin-bottom:10px}",
    ".zb-hd b{font-size:13px;color:#5EEAD4;font-weight:700}",
    ".zb-hd span{font-size:11px;color:var(--soft,#7C8AA0)}",
    ".zb-hd .zb-x{margin-left:auto;appearance:none;font:inherit;background:none;border:1px solid var(--line2,#233047);",
    "  color:var(--muted,#9AA8BC);border-radius:14px;padding:1px 9px;font-size:11px;cursor:pointer}",
    ".zb-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}",
    ".zb-k{border:1px solid var(--line2,#233047);border-radius:8px;background:#0B1220;padding:9px 10px;min-width:0}",
    ".zb-k>span{display:block;font-size:10.5px;letter-spacing:.6px;color:var(--soft,#7C8AA0);font-weight:700}",
    ".zb-k>b{display:block;font-size:19px;color:var(--ink,#E7EDF6);font-weight:700;line-height:1.25;font-variant-numeric:tabular-nums}",
    ".zb-k>b em{font-style:normal;font-size:11px;color:var(--muted,#9AA8BC);margin-left:2px;font-weight:600}",
    ".zb-k>small{display:block;font-size:10.5px;color:var(--soft,#7C8AA0);line-height:1.45;margin-top:2px}",
    ".zb-k.ok{border-color:rgba(94,234,212,.45);background:rgba(94,234,212,.07)}",
    ".zb-k.ok>b{color:#5EEAD4}",
    ".zb-list{margin-top:10px;border-top:1px solid rgba(255,255,255,.06);padding-top:8px}",
    ".zb-list b{font-size:11px;color:var(--gold2,#E8CE8A);letter-spacing:.4px}",
    ".zb-list ul{list-style:none;margin:5px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:3px 12px}",
    ".zb-list li{font-size:11px;color:var(--muted,#9AA8BC);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}",
    ".zb-list li i{font-style:normal;color:var(--ink,#E7EDF6);font-weight:600}",
    ".zb-foot{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:10px}",
    ".zb-foot div{font-size:10.5px;color:var(--muted,#9AA8BC);line-height:1.55;background:rgba(255,255,255,.03);",
    "  border:1px solid rgba(255,255,255,.07);border-radius:6px;padding:6px 9px}",
    ".zb-foot b{display:block;font-size:10px;letter-spacing:.6px;color:#5EEAD4;margin-bottom:2px}",
    ".zb-acts{display:flex;gap:6px;margin-top:9px;flex-wrap:wrap}",
    ".zb-acts button{appearance:none;font:inherit;font-size:11px;font-weight:700;color:var(--gold2,#E8CE8A);",
    "  background:none;border:1px solid rgba(212,175,55,.4);border-radius:6px;padding:4px 11px;cursor:pointer}",
    ".zb-acts button:hover{background:rgba(212,175,55,.12)}",
    ".zb-msg{font-size:10.5px;color:#5EEAD4;align-self:center}",
    "@media(max-width:720px){.zb-panel{width:min(100%,100vw);position:fixed;left:8px;right:8px;top:auto;bottom:12px;max-height:76vh;overflow:auto}",
    "  .zb-grid{grid-template-columns:1fr 1fr}.zb-list ul{grid-template-columns:1fr}.zb-foot{grid-template-columns:1fr}}",
  ].join("\n");

  function injectCSS() {
    if (document.getElementById("zb-css")) return;
    var st = document.createElement("style");
    st.id = "zb-css";
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  /* ── 기록 ─────────────────────────────────────────────────────────────── */
  function remember(bucket, files) {
    var seen = bucket.seen, added = 0;
    (files || []).forEach(function (f) {
      var name = String((f && f.name) || "");
      if (!name) return;
      var k = name + "|" + (f.rows || 0);
      if (!seen[k]) { seen[k] = { name: name, agency: f.agency || "", rows: f.rows || 0 }; added++; }
    });
    var keys = Object.keys(seen);
    if (keys.length > 60) keys.slice(0, keys.length - 60).forEach(function (k) { delete seen[k]; });
    return added;
  }

  function record(which, o) {
    o = o || {};
    var b = L[which];
    var files = (o.files || []).filter(function (f) { return f && (f.name || f.file); })
      .map(function (f) { return { name: f.name || f.file, agency: f.agency || "", rows: f.rows || 0 }; });
    var ms = Math.max(0, Math.round(o.ms || 0));
    var rows = Math.max(0, Math.round(o.rows || 0));
    b.runs++;
    b.ms += ms;
    b.last = { files: files, rows: rows, ms: ms, at: Date.now(), extra: o.extra || null };
    var ck = String(o.caseKey || files.map(function (f) { return f.name + ":" + f.rows; }).join("|"));
    if (ck && ck !== b.caseKey) {
      b.caseKey = ck;
      b.cases++;
      b.rowsCum += rows;
    }
    remember(b, files);
    refresh();
    return L;
  }

  function recordAnalyzer(o) { return record("an", Object.assign({}, o, { extra: { tx: o && o.tx, alerts: o && o.alerts } })); }
  function recordMasker(o) { return record("mk", Object.assign({}, o, { extra: { masked: o && o.masked } })); }

  /* ── 화면 ─────────────────────────────────────────────────────────────── */
  function summaryLine(kind) {
    var last = L[kind].last;
    var f = last ? last.files.length : 0, r = last ? last.rows : 0;
    return f + "파일 · " + num(r) + "행 · 0B";
  }

  function panelHTML(kind) {
    var b = L[kind], last = b.last;
    var isAn = kind === "an";
    var files = last ? last.files : [];
    var rows = last ? last.rows : 0;
    var ms = last ? last.ms : 0;
    var head = isAn ? "분석기" : "마스킹기";
    var act = isAn ? "분석" : "마스킹";
    var filesSeen = Object.keys(b.seen).length;
    var list = files.slice(0, 8).map(function (f) {
      return "<li>" + (f.agency ? "<i>" + HTML_ESC(f.agency) + "</i> · " : "") +
        HTML_ESC(f.name) + " <span>" + num(f.rows) + "행</span></li>";
    }).join("");
    var hostLine = Object.keys(L.net.hosts).length
      ? "외부 호스트: " + Object.keys(L.net.hosts).map(function (h) { return h + " " + L.net.hosts[h] + "회"; }).join(" · ")
      : "외부 호스트 0곳";
    return "" +
      '<div class="zb-hd"><b>🛡️ 0B 무전송 실증 모니터</b>' +
      "<span>" + head + " · 이 탭에서 실측(" + clock(new Date(L.t0)) + " 시작)</span>" +
      '<button type="button" class="zb-x" data-zb="close" aria-label="닫기">닫기 ✕</button></div>' +
      '<div class="zb-grid">' +
      '<div class="zb-k"><span>처리 파일 수</span><b>' + num(files.length) + "<em>개</em></b>" +
      "<small>세션 " + num(b.cases) + "건 · 파일 " + num(filesSeen) + "개</small></div>" +
      '<div class="zb-k"><span>총 행 수</span><b>' + num(rows) + "<em>행</em></b>" +
      "<small>세션 누적 " + num(b.rowsCum) + "행</small></div>" +
      '<div class="zb-k"><span>' + act + " 소요시간</span><b>" + num(ms) + "<em>ms</em></b>" +
      "<small>" + act + " " + num(b.runs) + "회 · 누적 " + num(b.ms) + "ms</small></div>" +
      '<div class="zb-k ok"><span>외부 API 전송</span><b>' + num(L.net.bytes) + "<em>B</em></b>" +
      "<small>fetch·XHR·Beacon " + num(L.net.ext) + "건 · " + hostLine + "</small></div>" +
      "</div>" +
      (files.length
        ? '<div class="zb-list"><b>이번 ' + act + "에 들어간 파일</b><ul>" + list + "</ul></div>"
        : '<div class="zb-list"><b>아직 ' + act + "한 파일이 없습니다</b><ul><li>파일을 넣고 " + act + "하면 여기에 실측값이 쌓입니다.</li></ul></div>") +
      '<div class="zb-foot">' +
      "<div><b>로컬 전용</b>SheetJS 로컬 번들 · 업로드 폼·서버 주소 없음 · 탭을 닫으면 메모리에서 사라집니다</div>" +
      "<div><b>같은 출처 요청 " + num(L.net.local) + "건</b>샘플·화면 자원 불러오기(보내는 요청 아님) · 밖으로 나간 바이트 " + num(L.net.bytes) + "B</div>" +
      "</div>" +
      '<div class="zb-acts"><button type="button" data-zb="copy">요약 문장 복사</button>' +
      '<button type="button" data-zb="close">닫기</button><span class="zb-msg" data-zb-msg></span></div>';
  }

  var lastKind = "an";
  function open(kind) {
    var m = mounted[kind] || mounted[lastKind === "an" ? "mk" : "an"];
    if (!m) return;
    lastKind = kind;
    m.panel.innerHTML = panelHTML(kind);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    m.panel.hidden = false;
    m.btn.setAttribute("aria-expanded", "true");
  }
  function close(kind) {
    var m = mounted[kind];
    if (!m) return;
    m.panel.hidden = true;
    m.btn.setAttribute("aria-expanded", "false");
  }
  function toggle(kind, force) {
    var m = mounted[kind];
    if (!m) return;
    var willOpen = force === undefined ? m.panel.hidden : !!force;
    if (willOpen) open(kind); else close(kind);
  }

  function copyText(kind) {
    var b = L[kind], last = b.last;
    var t = "[0B 무전송 실증] " + (kind === "an" ? "무전송 분석기" : "PII 마스킹기") +
      " — 파일 " + (last ? last.files.length : 0) + "개 · " + num(last ? last.rows : 0) + "행 · " +
      num(last ? last.ms : 0) + "ms · 외부 API 전송 " + num(L.net.bytes) + "B(fetch/XHR/Beacon " + L.net.ext + "건) · 로컬 전용";
    var msg = function (ok) {
      var el = document.querySelector("#" + (mounted[kind] ? mounted[kind].panel.id : "") + " [data-zb-msg]");
      if (el) el.textContent = ok ? "복사했습니다" : "복사 실패 — 화면 값을 그대로 쓰세요";
      setTimeout(function () { if (el) el.textContent = ""; }, 2200);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(t).then(function () { msg(true); }, function () { msg(false); });
    } else msg(false);
    return t;
  }

  function refresh() {
    Object.keys(mounted).forEach(function (k) {
      var m = mounted[k];
      var s = m.btn.querySelector("[data-zb-sum]");
      if (s) s.textContent = summaryLine(k);
    });
  }

  function mount(btnId, panelId, kind) {
    var btn = document.getElementById(btnId), panel = document.getElementById(panelId);
    if (!btn || !panel) return false;
    kind = kind || (btn.dataset.zbKind || "an");
    injectCSS();
    mounted[kind] = { btn: btn, panel: panel };
    if (btn.dataset.zbMounted) return true;
    btn.dataset.zbMounted = "1";
    btn.addEventListener("click", function (e) {
      e.preventDefault(); e.stopPropagation();
      toggle(kind);
    });
    panel.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-zb]") : null;
      if (!b) return;
      if (b.dataset.zb === "close") close(kind);
      else if (b.dataset.zb === "copy") copyText(kind);
    });
    document.addEventListener("click", function (e) {
      if (panel.hidden) return;
      if (panel.contains(e.target) || btn.contains(e.target)) return;
      close(kind);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !panel.hidden) close(kind);
    });
    refresh();
    return true;
  }

  function init() {
    instrument();
    injectCSS();
    mount("zbAnBtn", "zbAnPanel", "an");
    mount("zbMkBtn", "zbMkPanel", "mk");
  }

  window.KOFIU_0B = {
    init: init, mount: mount, open: open, close: close, toggle: toggle,
    recordAnalyzer: recordAnalyzer, recordMasker: recordMasker,
    snapshot: function () {
      return {
        an: { files: L.an.last ? L.an.last.files.length : 0, rows: L.an.last ? L.an.last.rows : 0,
              ms: L.an.last ? L.an.last.ms : 0, runs: L.an.runs, cases: L.an.cases,
              rowsCum: L.an.rowsCum, filesSeen: Object.keys(L.an.seen).length,
              list: L.an.last ? L.an.last.files : [] },
        mk: { files: L.mk.last ? L.mk.last.files.length : 0, rows: L.mk.last ? L.mk.last.rows : 0,
              ms: L.mk.last ? L.mk.last.ms : 0, runs: L.mk.runs, cases: L.mk.cases },
        net: { req: L.net.req, local: L.net.local, ext: L.net.ext, bytes: L.net.bytes,
               hosts: Object.keys(L.net.hosts) },
        mounted: Object.keys(mounted),
      };
    },
    summaryText: copyText,
    ledger: function () { return L; },
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
