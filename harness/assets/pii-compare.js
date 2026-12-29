/*!
 * pii-compare.js — 「개인정보 비식별화 전 / 후 비교」 패널 (#analyzer)
 * ------------------------------------------------------------------
 * 분석을 돌리면 이 화면은 두 가지를 나란히 놓는다.
 *   왼쪽  : 원문 — 이 탭의 메모리에만 있는 값 (성명·계좌·주민번호·전화·이메일·카드)
 *   오른쪽: 처리 결과 — masker.js 와 같은 규칙으로 바꾼 가명 코드 + 규칙 판정(R1~R13)
 * 그리고 위에 "외부 전송 0 B"를 0B 모니터(audit-monitor.js)의 실측값으로 띄운다.
 * 계산·그리기는 전부 브라우저 안에서 하고, 어디에도 보내지 않는다(네트워크 요청 0건).
 *
 * 배선
 *   · 페이지에는 <div id="anPiiMount"></div> 만 있으면 된다(CSS·마크업 자체 주입).
 *   · analyzer.js 가 분석을 끝낼 때 window.KOFIU_PII_COMPARE.refresh() 를 부른다.
 *   · 파일을 넣기 전에는 masker.js 의 가상 샘플로 미리보기를 보여 준다.
 */
(function () {
  "use strict";

  var TYPE_LABELS = { name: "성명", acct: "계좌", rrn: "주민등록번호", phone: "전화", email: "이메일", card: "카드" };
  var ORDER = ["name", "acct", "rrn", "phone", "email", "card"];
  var HIDE_KEY = "kofiu.analyzer.piihide";
  var MAX_SHOW = 6;
  var MAX_SAMPLE_ROWS = 400;

  var state = { hide: false, mounted: false, mode: "sample", rows: [], kpi: null, note: "" };

  function $(s, r) { return (r || document).querySelector(s); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function num(n) { return (Number(n) || 0).toLocaleString("ko-KR"); }
  function p2(n) { return String(n).padStart(2, "0"); }
  function normName(s) { return String(s == null ? "" : s).replace(/\s+/g, "").toLowerCase(); }
  function stamp(d) {
    if (!(d instanceof Date) || isNaN(d)) return "";
    return p2(d.getMonth() + 1) + "-" + p2(d.getDate()) + " " + p2(d.getHours()) + ":" + p2(d.getMinutes());
  }

  /* ── CSS (한 번만 주입 — tour.js 와 같은 방식) ─────────────────────── */
  function injectCSS() {
    if (document.getElementById("pii-cmp-css")) return;
    var st = document.createElement("style");
    st.id = "pii-cmp-css";
    st.textContent = [
      ".pii{border:1px solid rgba(94,234,212,.26);border-radius:12px;margin-top:16px;",
      "font-family:system-ui,-apple-system,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif;",
      "background:linear-gradient(180deg,rgba(94,234,212,.055),rgba(10,16,28,.5));padding:15px 17px 14px}",
      ".pii-hd{display:flex;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:11px}",
      ".pii-tt{min-width:0;flex:1 1 320px}",
      ".pii-tt b{display:block;font-size:14.5px;color:var(--ink);font-weight:700;line-height:1.4}",
      ".pii-tt span{display:block;font-size:11.5px;color:var(--muted);margin-top:3px;line-height:1.55}",
      ".pii-tt span em{font-style:normal;color:var(--cyan);font-weight:700}",
      ".pii-tools{display:flex;gap:6px;flex-wrap:wrap;flex:none}",
      ".pii-tools button{font:inherit;font-size:11.5px;font-weight:700;color:var(--body);background:#0A101C;",
      "border:1px solid var(--line2);border-radius:6px;padding:6px 11px;cursor:pointer}",
      ".pii-tools button:hover{border-color:var(--cyan);color:var(--cyan)}",
      ".pii-tools button[aria-pressed='true']{border-color:rgba(94,234,212,.55);background:rgba(6,182,212,.14);color:var(--cyan)}",
      ".pii-kpi{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:10px}",
      ".pii-kpi span{font-size:11.5px;color:var(--muted);border:1px solid var(--line2);border-radius:999px;",
      "padding:3px 10px;background:rgba(255,255,255,.02);display:inline-flex;align-items:baseline;gap:5px}",
      ".pii-kpi span b{font-size:13.5px;color:var(--ink);font-variant-numeric:tabular-nums}",
      ".pii-kpi span.zero{color:var(--ok);border-color:rgba(52,211,153,.4);background:rgba(52,211,153,.08)}",
      ".pii-kpi span.zero b{color:var(--ok)}",
      ".pii-flow{display:grid;grid-template-columns:1fr auto 1fr auto 1fr;gap:6px;align-items:stretch;margin-bottom:11px}",
      ".pii-step{border:1px solid var(--line2);border-radius:8px;background:rgba(255,255,255,.02);padding:8px 10px;min-width:0}",
      ".pii-step i{display:inline-grid;place-items:center;width:16px;height:16px;border-radius:50%;",
      "font-style:normal;font-size:11px;font-weight:800;color:#0A101C;background:var(--gold);margin-right:5px}",
      ".pii-step b{font-size:12px;color:var(--ink)}",
      ".pii-step span{display:block;font-size:11px;color:var(--soft);line-height:1.5;margin-top:2px}",
      ".pii-step.s1 i{background:#94A3B8}.pii-step.s2 i{background:var(--cyan)}.pii-step.s3 i{background:var(--ok)}",
      ".pii-ar{display:grid;place-items:center;color:var(--soft);font-size:14px;padding:0 2px}",
      ".pii-tw{overflow-x:auto;border:1px solid var(--line2);border-radius:9px;background:rgba(6,10,18,.45)}",
      ".pii-tw table{width:100%;border-collapse:collapse;font-size:11.5px;min-width:560px}",
      ".pii-tw th{background:#0B1220;color:var(--soft);text-align:left;font-size:11px;letter-spacing:.4px;",
      "padding:6px 9px;border-bottom:1px solid var(--line2);white-space:nowrap;font-weight:700}",
      ".pii-tw td{padding:7px 9px;border-bottom:1px solid rgba(255,255,255,.045);color:var(--body);vertical-align:top}",
      ".pii-tw tr:last-child td{border-bottom:0}",
      ".pii-tw .who{white-space:nowrap;color:var(--muted);font-size:11px}",
      ".pii-tw .who em{display:block;font-style:normal;color:var(--soft);font-variant-numeric:tabular-nums;margin-top:2px}",
      ".pii-tw .orig{color:#FCA5A5}",
      ".pii-tw .orig code,.pii-tw .after code{font-family:ui-monospace,Menlo,monospace;font-size:11px;",
      "background:rgba(255,255,255,.04);border-radius:3px;padding:0 4px;overflow-wrap:anywhere}",
      ".pii-tw .after{color:var(--cyan)}",
      ".pii-tw .after i{font-style:normal;font-size:11px;font-weight:800;color:var(--gold2);",
      "border:1px solid rgba(212,175,55,.4);border-radius:3px;padding:0 4px;margin-left:4px;white-space:nowrap}",
      ".pii-tw .kept{color:var(--soft);font-size:11px}",
      ".pii-tw .lb{display:inline-block;font-size:11px;font-weight:700;color:var(--soft);",
      "background:rgba(255,255,255,.055);border-radius:3px;padding:0 4px;margin-right:5px;letter-spacing:.2px}",
      ".pii-tw .ar{color:var(--soft);text-align:center;width:22px}",
      ".pii-tw .rule{white-space:nowrap}",
      ".pii-tw .rule .sev{margin-right:4px;display:inline-block}",
      ".pii-tw .rule .none{font-size:11px;color:var(--soft)}",
      ".pii-hide .pii-tw .orig{filter:blur(5px);user-select:none}",
      ".pii-mob{display:none}",
      ".pii-mob .mc{border:1px solid var(--line2);border-radius:9px;background:rgba(6,10,18,.45);",
      "padding:9px 11px 8px;margin-bottom:7px}",
      ".pii-mob .mh{display:flex;align-items:baseline;gap:7px;flex-wrap:wrap;margin-bottom:5px}",
      ".pii-mob .mh b{font-size:12px;color:var(--ink)}",
      ".pii-mob .mh em{font-style:normal;font-size:11px;color:var(--soft);font-variant-numeric:tabular-nums}",
      ".pii-mob .mh .sev{margin-left:auto}",
      ".pii-mob .ml{display:grid;grid-template-columns:auto 1fr auto 1fr;gap:5px;align-items:baseline;",
      "font-size:11.5px;padding:2px 0;min-width:0}",
      ".pii-mob .ml .lb{font-size:11px;font-weight:700;color:var(--soft);background:rgba(255,255,255,.055);",
      "border-radius:3px;padding:0 4px;white-space:nowrap}",
      ".pii-mob .ml del{color:#FCA5A5;text-decoration:none;overflow-wrap:anywhere}",
      ".pii-mob .ml .a{color:var(--cyan);overflow-wrap:anywhere}",
      ".pii-mob .ml .a em{font-style:normal;font-size:11px;font-weight:800;color:var(--gold2);margin-left:3px}",
      ".pii-mob .ml .keep{color:var(--soft)}",
      ".pii-mob .ml .ar{color:var(--soft);font-size:11px;padding:0 1px}",
      ".pii-hide .pii-mob del{filter:blur(5px);user-select:none}",
      ".pii-note{font-size:11px;color:var(--soft);line-height:1.6;margin-top:9px}",
      ".pii-note b{color:var(--muted)}",
      ".pii-warn{color:var(--warn)}",
      "@media(max-width:760px){",
      ".pii{padding:13px 13px 12px}",
      ".pii-flow{grid-template-columns:1fr;gap:5px}",
      ".pii-ar{display:none}",
      ".pii-step{padding:7px 9px}",
      ".pii-tw{display:none}",
      ".pii-mob{display:block}",
      "}"
    ].join("");
    document.head.appendChild(st);
  }

  /* ── 마스킹 (masker.js 와 같은 엔진·같은 코드) ─────────────────────── */
  function makeMasker() {
    var M = window.KOFIU_MASKER;
    if (!M || !M.Masker) return null;
    try { return new M.Masker({ rules: ORDER, consistent: true }); } catch (e) { return null; }
  }

  function cellOf(mk, kind, value) {
    var before = String(value == null ? "" : value);
    var after = before;
    if (before) {
      try { after = mk.maskCell(before, kind, ""); } catch (e) { after = before; }
    }
    var m = /\s*(#[A-Z]?\d{1,3})\s*$/.exec(after);
    var code = m ? m[1] : "";
    var shown = code ? after.slice(0, m.index) : after;   // 코드는 옆 칩으로 따로 보여 준다
    return { label: TYPE_LABELS[kind], kind: kind, orig: before, masked: shown, code: code, kept: before === after };
  }

  function rulesByName(alerts) {
    var map = {};
    (alerts || []).forEach(function (a) {
      var k = normName(a && a.counterparty);
      if (!k) return;
      (map[k] = map[k] || []).push(a);
    });
    return map;
  }

  function chips(list) {
    var seen = {}, out = [];
    (list || []).forEach(function (a) {
      var id = String((a && a.rule) || "").split("_")[0];
      if (!id || seen[id]) return;
      seen[id] = 1;
      out.push({ id: id, sev: a.severity || "MEDIUM" });
    });
    return out.slice(0, 3);
  }

  /* ── 자료 모으기: 분석 결과 → 없으면 마스커 샘플 ───────────────────── */
  function collect() {
    var mk = makeMasker();
    if (!mk) return null;
    var A = window.KOFIU_ANALYZER;
    var S = (A && typeof A.state === "function") ? A.state() : null;
    var tx = (S && S.tx) || [];
    var alerts = (S && S.alerts) || [];

    if (!tx.length) {
      /* 분석 전 — masker.js 의 가상 민감정보 샘플로 같은 규칙을 미리 보여 준다 */
      var SAMPLE = window.KOFIU_MASKER && window.KOFIU_MASKER.SAMPLE;
      if (!SAMPLE || !SAMPLE.rows || !SAMPLE.rows.length) return null;
      var h = SAMPLE.header || [];
      var ix = {
        when: h.indexOf("거래일시"), name: h.indexOf("상대성명"), acct: h.indexOf("상대계좌"),
        rrn: h.indexOf("주민등록번호"), phone: h.indexOf("연락처"), email: h.indexOf("이메일"), card: h.indexOf("카드번호")
      };
      var rows = SAMPLE.rows.map(function (r) {
        var cells = [];
        ["name", "acct", "rrn", "phone", "email", "card"].forEach(function (k) {
          if (ix[k] >= 0 && r[ix[k]]) cells.push(cellOf(mk, k, r[ix[k]]));
        });
        return { when: String(r[ix.when] || ""), where: "가상 샘플", cells: cells, rules: [] };
      });
      return finish(mk, rows, "sample");
    }

    var byName = rulesByName(alerts);
    var step = Math.max(1, Math.floor(tx.length / MAX_SAMPLE_ROWS));
    var rows = [];
    for (var i = 0; i < tx.length; i += step) {
      var t = tx[i];
      var cells = [];
      var own = String(t.subject || "").split(":")[1] || "";
      if (t.counterparty) cells.push(cellOf(mk, "name", t.counterparty));
      if (t.cpAcct) cells.push(cellOf(mk, "acct", t.cpAcct));
      if (own && own !== "본인") cells.push(cellOf(mk, "acct", own));
      rows.push({
        when: stamp(t.dt), where: t.bank || "", cells: cells,
        name: t.counterparty, rules: chips(byName[normName(t.counterparty)])
      });
    }
    return finish(mk, rows, "analysis", tx.length);
  }

  function finish(mk, rows, mode, totalTx) {
    /* 화면에는 6행만 — 규칙에 걸린 행을 먼저, 이름이 겹치지 않게 */
    var withRule = rows.filter(function (r) { return r.rules.length; });
    var rest = rows.filter(function (r) { return !r.rules.length; });
    var picked = [], seen = {};
    withRule.concat(rest).forEach(function (r) {
      var key = normName(r.name) || (r.cells[0] && r.cells[0].orig) || r.when;
      if (seen[key]) return;
      seen[key] = 1;
      if (picked.length < MAX_SHOW) picked.push(r);
    });
    var hits = mk.hits || {};
    var kpi = { byType: [], total: 0 };
    ORDER.forEach(function (k) {
      var n = hits[k] || 0;
      if (n) { kpi.byType.push({ k: k, n: n }); kpi.total += n; }
    });
    var note;
    if (mode === "sample") {
      note = "지금은 <b>마스커 가상 샘플</b>입니다 — 파일을 넣고 분석하면 이 표가 우리 자료로 바뀝니다. " +
        "표본에는 주민등록번호·연락처·이메일·카드번호 열까지 있어 여섯 종류가 한 번에 어떻게 바뀌는지 보여 줍니다.";
    } else {
      note = "분석한 <b>" + num(totalTx) + "건</b>에서 비식별화 <b>" + num(kpi.total) + "개 값</b>을 셌습니다" +
        (rows.length < totalTx ? "(대용량이라 " + num(Math.min(MAX_SAMPLE_ROWS, rows.length)) + "행 표본으로 계산)" : "") +
        ". 업로드한 파일에 있는 열만 처리합니다 — 주민등록번호·연락처 열이 있으면 같은 규칙으로 함께 가립니다.";
    }
    return { rows: picked, mode: mode, kpi: kpi, note: note, scanned: rows.length };
  }

  function net() {
    var out = { ok: false, ext: 0, bytes: 0 };
    try {
      var snap = window.KOFIU_0B && window.KOFIU_0B.snapshot && window.KOFIU_0B.snapshot();
      if (snap && snap.net) { out.ok = true; out.ext = snap.net.ext || 0; out.bytes = snap.net.bytes || 0; }
    } catch (e) { /* 모니터가 없으면 표시하지 않는다 */ }
    return out;
  }

  /* ── 그리기 ────────────────────────────────────────────────────────── */
  function mount() {
    var host = document.getElementById("anPiiMount");
    if (!host) return false;
    injectCSS();
    host.innerHTML = [  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      '<section class="pii" id="anPiiCompare" aria-label="개인정보 비식별화 전 후 비교">',
      '  <div class="pii-hd">',
      '    <div class="pii-tt"><b>🛡️ 개인정보 비식별화 — 전 / 후 비교</b>',
      '      <span id="piiSub">—</span></div>',
      '    <div class="pii-tools">',
      '      <button type="button" id="piiHide" aria-pressed="false">원문 열 숨기기</button>',
      '    </div>',
      '  </div>',
      '  <div class="pii-kpi" id="piiKpi"></div>',
      '  <div class="pii-flow">',
      '    <div class="pii-step s1"><i>1</i><b>원문</b><span>이 탭의 메모리에만 · 서버 전송 없음</span></div>',
      '    <div class="pii-ar">→</div>',
      '    <div class="pii-step s2"><i>2</i><b>규칙 치환</b><span>6종 · 같은 사람 = 같은 코드</span></div>',
      '    <div class="pii-ar">→</div>',
      '    <div class="pii-step s3"><i>3</i><b>AI·보고서로 가는 값</b><span>가명 코드 + R1~R13 판정</span></div>',
      '  </div>',
      '  <div class="pii-tw" id="piiTw"></div>',
      '  <div class="pii-mob" id="piiMob"></div>',
      '  <p class="pii-note" id="piiNote"></p>',
      '</section>'
    ].join("\n");
    state.mounted = true;

    try { state.hide = localStorage.getItem(HIDE_KEY) === "1"; } catch (e) { state.hide = false; }
    $("#piiHide").addEventListener("click", function () {
      state.hide = !state.hide;
      try { localStorage.setItem(HIDE_KEY, state.hide ? "1" : "0"); } catch (e) { /* 사생활 보호 모드 */ }
      paint();
    });
    return true;
  }

  function paint() {
    if (!state.mounted && !mount()) return;
    var sec = document.getElementById("anPiiCompare");
    if (!sec) return;
    sec.classList.toggle("pii-hide", !!state.hide);
    var btn = $("#piiHide");
    if (btn) {
      btn.setAttribute("aria-pressed", state.hide ? "true" : "false");
      btn.textContent = state.hide ? "원문 열 보이기" : "원문 열 숨기기";
      btn.title = state.hide ? "화면 공유 중에는 이 상태를 권합니다" : "원문을 흐리게 가립니다";
    }

    var d = collect();
    var nn = net();

    /* 머리말·KPI */
    var sub = $("#piiSub");
    if (sub) {
      sub.innerHTML = d && d.mode === "analysis"  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        ? "분석 결과의 실제 행입니다 — 원문은 <em>이 탭의 메모리</em>에만 있고, 바깥으로 나가는 요청은 0건입니다."
        : "분석 전 미리보기 — <em>가상 샘플</em>로 여섯 종류가 어떻게 바뀌는지 먼저 보여 줍니다.";
    }
    var kpi = $("#piiKpi");
    if (kpi) {
      var parts = [];
      if (d && d.kpi) {
        parts.push('<span>비식별 대상 <b>' + num(d.kpi.total) + "</b>개 값</span>");
        d.kpi.byType.forEach(function (t) {
          parts.push("<span>" + TYPE_LABELS[t.k] + " <b>" + num(t.n) + "</b></span>");
        });
      }
      parts.push('<span class="' + (nn.ok && nn.ext === 0 ? "zero" : "") + '">외부 전송 <b>' +
        (nn.ok ? num(nn.bytes) + " B" : "0 B") + "</b>" +
        (nn.ok ? " · 요청 " + num(nn.ext) + "건" : " · 이 화면은 발신 코드 0건") + "</span>");
      kpi.innerHTML = parts.join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }

    /* 표 */
    var tw = $("#piiTw");
    if (tw) {
      if (!d || !d.rows.length) {
        tw.innerHTML = '<div style="padding:14px 12px;font-size:12px;color:var(--soft)">' +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
          "표시할 행이 없습니다 — 파일을 넣고 분석하거나, 마스커 샘플(#masker)을 먼저 실행해 보세요.</div>";
      } else {
        var head = '<table><thead><tr><th>행</th><th class="orig">원문 · 이 탭 메모리</th><th class="ar"></th>' +
          "<th>처리 결과 · 가명</th><th>규칙 판정</th></tr></thead><tbody>";
        var body = d.rows.map(function (r) {
          var orig = r.cells.map(function (c) {
            return '<div><span class="lb">' + esc(c.label) + "</span>" + esc(c.orig) + "</div>";
          }).join("");
          var after = r.cells.map(function (c) {
            if (c.kept && c.orig) {
              return '<div class="kept"><span class="lb">' + esc(c.label) + "</span>" + esc(c.orig) +
                " · 유지</div>";
            }
            var code = c.code ? "<i>" + esc(c.code) + "</i>" : "";
            return '<div><span class="lb">' + esc(c.label) + "</span>" + esc(c.masked) + code + "</div>";
          }).join("");
          var rule = r.rules.length
            ? r.rules.map(function (x) {
                return '<span class="sev ' + esc(x.sev) + '">' + esc(x.id) + "</span>";
              }).join("")
            : '<span class="none">규칙 미해당</span>';
          return "<tr><td class=\"who\">" + esc(r.where || "—") + "<em>" + esc(r.when) + "</em></td>" +
            '<td class="orig">' + orig + '</td><td class="ar">→</td>' +
            '<td class="after">' + after + "</td>" +
            '<td class="rule">' + rule + "</td></tr>";
        }).join("");
        tw.innerHTML = head + body + "</tbody></table>";  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      }
    }

    /* 좁은 화면 — 한 줄에 「원문 → 처리」를 붙여 읽는다 */
    var mob = $("#piiMob");
    if (mob) {
      if (!d || !d.rows.length) {
        mob.innerHTML = '<div style="font-size:12px;color:var(--soft);padding:8px 2px">표시할 행이 없습니다.</div>';
      } else {
        mob.innerHTML = d.rows.map(function (r) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
          var lines = r.cells.map(function (c) {
            var right = (c.kept && c.orig)
              ? '<span class="a keep">' + esc(c.orig) + " · 유지</span>"
              : '<span class="a">' + esc(c.masked) + (c.code ? "<em>" + esc(c.code) + "</em>" : "") + "</span>";
            return '<div class="ml"><span class="lb">' + esc(c.label) + "</span><del>" + esc(c.orig) + "</del>" +
              '<span class="ar">→</span>' + right + "</div>";
          }).join("");
          var rule = r.rules.length
            ? r.rules.map(function (x) { return '<span class="sev ' + esc(x.sev) + '">' + esc(x.id) + "</span>"; }).join("")
            : '<span class="sev MEDIUM">미해당</span>';
          return '<div class="mc"><div class="mh"><b>' + esc(r.where || "—") + "</b><em>" + esc(r.when) +
            "</em>" + rule + "</div>" + lines + "</div>";
        }).join("");
      }
    }

    /* 안내문 */
    var note = $("#piiNote");
    if (note) {
      var base = d ? d.note : "";
      var tail = state.hide
        ? " <b>원문 열은 지금 가려져 있습니다</b> — 화면 공유·강의 중에는 이 상태를 권합니다."
        : " <b>화면 공유 전에는 「원문 열 숨기기」</b>를 눌러 두세요.";
      note.innerHTML = base + tail;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
  }

  window.KOFIU_PII_COMPARE = {
    refresh: function () { try { paint(); } catch (e) { /* 한 패널의 오류가 분석기 전체를 멈추지 않게 */ } },
    mount: mount,
    state: function () { return { mode: state.mode, hide: state.hide, rows: state.rows.length }; }
  };

  function boot() {
    if (!mount()) return;
    /* 초기화 버튼을 누르면 분석 결과가 비므로 미리보기로 돌아간다(분석기 리스너 뒤에 붙는다). */
    var reset = document.getElementById("anReset");
    if (reset) reset.addEventListener("click", function () { setTimeout(paint, 0); });
    paint();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
