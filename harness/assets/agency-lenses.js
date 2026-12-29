/*!
 * agency-lenses.js — 타 기관 1분 체험 (금융정보분석원 · 관세청 · 공정거래위원회 · 한국자산관리공사)
 * ---------------------------------------------------------------
 * "우리 기관이면 이렇게 읽는다"를 1클릭으로 보여 주는 패널.
 * 데이터는 agency-presets.js(자동 생성: agency-presets/<key>.json)에서 온다.
 * 버튼을 누르면 표본 파일·열 매핑·임계치가 한 번에 바뀌고, 같은 브라우저 안에서
 * R1~R13이 다시 계산된다 — 서버 전송 0바이트.
 * 숫자·조문은 실무 참고치이며, 실제 적용 전 기관 서식·고시로 확인해야 한다.
 */
(function () {
  "use strict";

  const PRESETS = () => window.KOFIU_AGENCY_PRESETS || {};
  const ORDER = ["kofiu", "customs", "ftc", "kamco"];
  let current = "kofiu";
  let busy = false;

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function activeKey() {
    const A = window.KOFIU_ANALYZER;
    const s = A && A.state ? A.state() : null;
    return (s && s.agency) || null;
  }

  function panelHtml(key) {
    const P = PRESETS()[key];
    if (!P) return `<div class="lens-lead"><p>프리셋 데이터를 불러오지 못했습니다 — 페이지를 새로 고쳐 주세요.</p></div>`;
    const on = activeKey() === key;
    const ex = P.expected || {};
    const by = P.expected && P.expected.by_rule ? Object.keys(P.expected.by_rule) : [];
    return `
      <div class="lens-top">
        <div class="lens-lead">
          <div class="lens-tag">${esc(P.agency)} <em>${esc(P.tag)}</em></div>
          <p>${esc(P.summary)}</p>
          <p class="lens-expect"><b>${esc(P.headline)}</b>${by.length ? ` · 규칙 ${by.map(esc).join(" · ")}` : ""}</p>
        </div>
        <div class="lens-acts">
          <button type="button" class="lens-run${on ? " on" : ""}" data-run="${key}"${busy ? " disabled" : ""}>
            ${on ? "↻ 이 기관으로 다시 분석" : "▶ 이 기관으로 1클릭 전환"}</button>
          <button type="button" class="lens-copy" data-profile="${key}">⬇ agency_profile.json</button>
          <a class="lens-guide" href="docs-EXTENDING_FOR_YOUR_AGENCY.html" target="_blank" rel="noopener">확장 가이드 ↗</a>
        </div>
      </div>
      <div class="lens-grid">
        <div class="lens-col">
          <h5>엑셀 열 → 표준 7필드</h5>
          <table class="lens-map"><thead><tr><th>표준 필드</th><th>${esc(P.agency)}의 열</th><th>예시</th></tr></thead>
            <tbody>${(P.map_rows || []).map((r) => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td><code>${esc(r[2])}</code></td></tr>`).join("")}</tbody></table>
          <h5>이 기관에서는 이렇게 읽습니다</h5>
          <table class="lens-map lens-rules"><tbody>${(P.rules_ko || []).map((r) => `<tr>
            <td><code>${esc(r[0])}</code></td><td>${esc(r[1])}<i>${esc(r[2])}</i></td></tr>`).join("")}</tbody></table>
        </div>
        <div class="lens-col">
          <h5>바꾸는 임계치 (R1~R13 중)</h5>
          <ul class="lens-th">${(P.th_notes || []).map((t) => `<li><b>${esc(t[0])}</b><span>${esc(t[1])}</span></li>`).join("")}</ul>
          <h5>바꾸는 것 3가지</h5>
          <ul class="lens-changes">${(P.changes || []).map((c) => `<li>${esc(c)}</li>`).join("")}</ul>
          <h5>1분 체험 순서</h5>
          <ol class="lens-steps">${(P.steps || []).map((s) => `<li>${esc(s)}</li>`).join("")}</ol>
          ${P.warn ? `<p class="lens-warn">${esc(P.warn)}</p>` : ""}
        </div>
      </div>
      <div class="lens-cli">
        <span>CLI 1줄 — 같은 기준으로 다시 계산</span>
        <code id="lensCli">${esc(P.cli)}</code>
        <button type="button" class="lens-copy" data-cli="${key}">명령 복사</button>
      </div>`;
  }

  function render(key) {
    current = key;
    const panel = document.getElementById("anLensPanel");
    if (!panel) return;
    panel.innerHTML = panelHtml(key);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    document.querySelectorAll("#anLens [data-lens]").forEach((b) => {
      if (b.dataset.lens === "toggle") return;
      const on = b.dataset.lens === key;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", String(on));
    });
    const P = PRESETS()[key];
    const run = panel.querySelector("[data-run]");
    if (run) run.addEventListener("click", () => select(key));
    panel.querySelectorAll("[data-profile]").forEach((b) => b.addEventListener("click", () => {
      const A = window.KOFIU_ANALYZER;
      if (A && A.downloadAgencyPreset) A.downloadAgencyPreset(b.dataset.profile);
    }));
    panel.querySelectorAll("[data-cli]").forEach((b) => b.addEventListener("click", async () => {
      const p = PRESETS()[b.dataset.cli];
      if (!p) return;
      const before = b.textContent;
      try { await navigator.clipboard.writeText(p.cli); b.textContent = "복사됨 ✓"; }
      catch (e) { b.textContent = "복사 실패 — 명령을 직접 선택하세요"; }
      setTimeout(() => { b.textContent = before; }, 2200);
    }));
  }

  function setPanelOpen(open) {
    const panel = document.getElementById("anLensPanel");
    const t = document.querySelector('#anLens [data-lens="toggle"]');
    if (!panel) return;
    panel.classList.toggle("open", open);
    if (t) { t.setAttribute("aria-expanded", String(open));
      t.textContent = open ? "열 매핑·규칙 접기 ▴" : "열 매핑·규칙 바꾸기 ▾"; }
  }

  function note(text, bad) {
    const el = document.getElementById("lensMsg");
    if (!el) return;
    el.textContent = text || "";
    el.className = "lens-msg" + (bad ? " bad" : text ? " ok" : "");
  }

  async function select(key) {
    const A = window.KOFIU_ANALYZER;
    if (!A || !A.applyAgencyPreset) { note("분석기를 먼저 불러와야 합니다 — 페이지를 새로 고쳐 주세요.", true); return; }
    if (busy) return;
    busy = true;
    render(key);
    note(`${PRESETS()[key] ? PRESETS()[key].agency : key} 표본을 불러와 분석하는 중…`);
    try {
      const r = await A.applyAgencyPreset(key);
      if (r && r.ok) {
        note(`${PRESETS()[key].agency} · ${r.tx}건 → 경보 ${r.alerts}건 · 위험도 ${r.score}/100`
          + (r.missing && r.missing.length ? ` (파일 ${r.missing.length}개 누락)` : " · 서버 전송 0B"), false);
        // 결과가 먼저 보이도록 설명 패널은 접는다 — 버튼 한 번으로 다시 펼칠 수 있다.
        setPanelOpen(false);
        const box = document.getElementById("anAgencyOut");
        if (box && box.scrollIntoView) box.scrollIntoView({ behavior: "smooth", block: "center" });
      } else {
        note((r && r.error) || "전환하지 못했습니다", true);
      }
    } catch (e) {
      note("전환 중 오류: " + (e && e.message ? e.message : e), true);
    } finally {
      busy = false;
      render(key);
    }
  }

  function init() {
    const bar = document.getElementById("anLens");
    const panel = document.getElementById("anLensPanel");
    if (!bar || !panel) return;
    bar.querySelectorAll("[data-lens]").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.lens === "toggle") {
        setPanelOpen(!panel.classList.contains("open"));
        return;
      }
      render(b.dataset.lens);
      select(b.dataset.lens);   // 기관 버튼 하나로 바로 전환된다(1클릭 체험)
    }));
    // 분석기 안에서 기관이 바뀌면(민감도 프리셋·초기화·샘플) 버튼 상태를 다시 그린다.
    window.addEventListener("kofiu:agency", (e) => {
      const k = e.detail && e.detail.key;
      render(k || current);
    });
    render(current);
  }

  window.KOFIU_LENSES = { select, render, presets: PRESETS, order: ORDER };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
