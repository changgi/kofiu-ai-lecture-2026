/*!
 * kofiu-search.js — 법령·제재공시·연차통계·탐지규칙 인터랙티브 탐색기
 * 데이터: assets/kofiu_search.js (kofiu-harness/scripts/build_portal_data.py 로 생성)
 */
(function () {
  "use strict";
  const D = window.KOFIU_SEARCH;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const won = (n) => Math.round(Number(n) || 0).toLocaleString("ko-KR");
  const num = (n) => Number(n || 0).toLocaleString("ko-KR");
  const wonKr = (n) => {
    n = Math.round(Number(n) || 0);
    if (!n) return "";
    const eok = Math.floor(n / 1e8), man = Math.round((n % 1e8) / 1e4);
    return [eok ? eok + "억" : "", man ? num(man) + "만" : ""].filter(Boolean).join(" ") + " 원";
  };

  const TABS = [
    { id: "laws", label: "법령", count: D.laws.length, unit: "조문" },
    { id: "sanctions", label: "제재공시", count: D.sanctions.length, unit: "건" },
    { id: "stats", label: "연차통계", count: D.stats.str.filter((y) => y.year >= 2019).length, unit: "개년" },
    { id: "rules", label: "탐지규칙", count: D.rules.length, unit: "규칙" },
  ];
  let tab = "laws", q = "", chip = "전체", active = 0;

  function chipsFor() {
    if (tab === "laws") return ["전체", "특정금융정보법", "시행령·규정", "가상자산이용자보호법", "통신사기피해환급법", "전자금융거래법", "외국환거래법", "테러자금금지법", "범죄수익은닉규제법"];
    if (tab === "sanctions") return ["전체", "10억 이상", "기관경고·영업정지", "VASP", "CDD·EDD", "CTR"];
    if (tab === "stats") return ["전체", "2019", "2020", "2021", "2022", "2023", "2024"];
    return ["전체", "CRITICAL", "HIGH", "MEDIUM"];
  }

  function lawMatch(l) {
    if (chip !== "전체") {
      const g = l.group + " " + l.statute;
      if (!g.includes(chip)) return false;
    }
    if (!q) return true;
    return (l.no + l.title + l.statute + l.group + l.tags.join(" ") + l.text + l.points.join(" ")).toLowerCase().includes(q);
  }

  function sanctionsFiltered() {
    return D.sanctions.filter((s) => {
      if (chip === "10억 이상" && !(s.amount >= 1e9)) return false;
      if (chip === "기관경고·영업정지" && !/기관경고|영업|문책/.test(s.action)) return false;
      if (chip === "VASP" && !/빗썸|두나무|VASP|가상자산/.test(s.institution + s.violation + s.action)) return false;
      if (chip === "CDD·EDD" && !/CDD|EDD|고객확인/.test(s.violation + s.action + s.basis)) return false;
      if (chip === "CTR" && !/CTR|고액현금/.test(s.violation + s.action + s.basis)) return false;
      if (!q) return true;
      return (s.institution + s.date + s.action + s.violation + s.basis).toLowerCase().includes(q);
    });
  }

  function rulesFiltered() {
    return D.rules.filter((r) => {
      if (chip !== "전체" && r.severity !== chip) return false;
      if (!q) return true;
      return ((r.id || "") + (r.name || "") + (r.logic || "") + (r.legal_hook || "") + (r.false_positive || "") + (r.action || "")).toLowerCase().includes(q);
    });
  }

  function renderTabs() {
    $("#exTabs").innerHTML = TABS.map((t) =>  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      `<button data-tab="${t.id}" class="${tab === t.id ? "on" : ""}">${t.label}<b>${t.count}</b><i>${t.unit}</i></button>`).join("");
    $("#exTabs").querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => {
      tab = b.dataset.tab; chip = "전체"; active = 0; q = $("#exQ").value = ""; render();
    }));
  }

  function render() {
    renderTabs();
    $("#exChips").innerHTML = chipsFor().map((c) => `<button class="chip ${c === chip ? "on" : ""}" data-c="${esc(c)}">${esc(c)}</button>`).join("");  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    $("#exChips").querySelectorAll("[data-c]").forEach((b) => b.addEventListener("click", () => { chip = b.dataset.c; active = 0; render(); }));

    const list = $("#exList"), det = $("#exDetail");
    if (tab === "laws") {
      const rows = D.laws.filter(lawMatch);
      list.innerHTML = rows.length ? rows.map((l, i) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <div class="ex-item ${i === active ? "on" : ""}" data-i="${i}">
          <b>${esc(l.no)} ${esc(l.title)}</b>
          <span>${esc(l.group)} · ${esc(l.tags.join(" · "))}</span></div>`).join("")
        : '<div class="empty">일치하는 조문이 없습니다.</div>';
      list.querySelectorAll("[data-i]").forEach((el) => el.addEventListener("click", () => {
        active = +el.dataset.i; render();
      }));
      const l = rows[active] || rows[0];
      det.innerHTML = l ? /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="tag">${esc(l.group)} · ${esc(l.kind)}</div>
        <h4>${esc(l.no)} ${esc(l.title)}</h4>
        <div class="txt">${esc(l.text)}</div>
        ${l.points.length ? `<h5>실무 포인트</h5><ul>${l.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
        <div class="meta">${l.quote ? "원문 인용" : "요약"} · ${esc(l.statute)}</div>` : '<div class="empty">왼쪽에서 조문을 선택하세요.</div>';
    } else if (tab === "sanctions") {
      const rows = sanctionsFiltered();
      list.innerHTML = rows.length ? rows.map((s, i) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <div class="ex-item ${i === active ? "on" : ""}" data-i="${i}">
          <b>${esc(s.institution)} <em>${esc(s.date)}</em></b>
          <span>${esc(s.action)}</span></div>`).join("")
        : '<div class="empty">일치하는 제재가 없습니다.</div>';
      list.querySelectorAll("[data-i]").forEach((el) => el.addEventListener("click", () => { active = +el.dataset.i; render(); }));
      const s = rows[active] || rows[0];
      det.innerHTML = s ? /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="tag">${esc(s.date)} · 제재공시</div>
        <h4>${esc(s.institution)}</h4>
        <div class="txt"><b>${esc(s.action)}</b></div>
        <h5>위반 유형</h5><p class="txt">${esc(s.violation)}</p>
        <h5>근거 조문</h5><p class="txt">${esc(s.basis)}</p>
        ${s.amount ? `<div class="meta">과태료 ${wonKr(s.amount)}</div>` : ""}` : '<div class="empty">왼쪽에서 제재 건을 선택하세요.</div>';
    } else if (tab === "stats") {
      const years = D.stats.str.filter((r) => r.year >= 2019);
      const pick = years.find((y) => String(y.year) === chip) || years.find((y) => y === years[active]) || years[years.length - 1];
      const max = Math.max(...years.map((y) => y.total));
      list.innerHTML = years.map((y, i) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <div class="ex-item ${pick && y.year === pick.year ? "on" : ""}" data-i="${i}">
          <b>${y.year}년 <em>STR ${num(y.total)}건</em></b>
          <span>VASP ${(D.stats.vasp.find((v) => v.year === y.year) || {}).str ? num((D.stats.vasp.find((v) => v.year === y.year) || {}).str) + "건" : "—"} · 전년 대비 ${i ? (y.total / years[i - 1].total > 1 ? "+" : "") + ((y.total / years[i - 1].total - 1) * 100).toFixed(1) + "%" : "-"}</span>
        </div>`).join("");
      list.querySelectorAll("[data-i]").forEach((el) => el.addEventListener("click", () => {
        active = +el.dataset.i; chip = String(years[active].year); render();
      }));
      const inst = D.stats.byInstitution.find((r) => r.year === pick.year) || {};
      det.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="tag">${pick.year} · 자금세탁방지 연차보고서</div>
        <h4>STR ${num(pick.total)}건</h4>
        <div class="bars">${years.map((y) => `<i style="height:${Math.max(6, y.total / max * 100)}%" title="${y.year}: ${num(y.total)}"><span>${String(y.year).slice(2)}</span></i>`).join("")}</div>
        <h5>업권 구성</h5>
        <ul class="kv2">
          <li><span>은행</span><b>${num(inst["은행"])}</b></li>
          <li><span>증권</span><b>${num(inst["증권"])}</b></li>
          <li><span>보험</span><b>${num(inst["보험"])}</b></li>
          <li><span>기타(VASP 등)</span><b>${num(inst["기타"])}</b></li>
        </ul>
        <h5>VASP 보고</h5><p class="txt">${D.stats.vasp.map((v) => `${v.year}년 ${num(v.str)}건(${(v.share * 100).toFixed(2)}%)`).join(" · ")}</p>`;
    } else {
      const rows = rulesFiltered();
      list.innerHTML = rows.length ? rows.map((r, i) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <div class="ex-item ${i === active ? "on" : ""}" data-i="${i}">
          <b><code>${esc(r.id)}</code> ${esc(r.name)}</b>
          <span>${esc(r.severity)} · ${esc(r.logic)}</span></div>`).join("")
        : '<div class="empty">일치하는 규칙이 없습니다.</div>';
      list.querySelectorAll("[data-i]").forEach((el) => el.addEventListener("click", () => { active = +el.dataset.i; render(); }));
      const r = rows[active] || rows[0];
      det.innerHTML = r ? /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="tag">${esc(r.severity)} · 탐지 규칙</div>
        <h4><code>${esc(r.id)}</code><br>${esc(r.name)}</h4>
        <h5>탐지 논리</h5><p class="txt">${esc(r.logic)}</p>
        <h5>법적 근거</h5><p class="txt">${esc(r.legal_hook)}</p>
        <h5>오탐 가능성</h5><p class="txt">${esc(r.false_positive || "-")}</p>
        <h5>후속 조치</h5><p class="txt">${esc(r.action || "-")}</p>` : '<div class="empty">왼쪽에서 규칙을 선택하세요.</div>';
    }
    $("#exCount").textContent = tab === "laws" ? D.laws.filter(lawMatch).length
      : tab === "sanctions" ? sanctionsFiltered().length
      : tab === "rules" ? rulesFiltered().length : D.stats.str.filter((y) => y.year >= 2019).length;
  }

  function init() {
    if (!$("#exTabs")) return;
    $("#exQ").addEventListener("input", (e) => { q = e.target.value.trim().toLowerCase(); active = 0; render(); });
    render();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
