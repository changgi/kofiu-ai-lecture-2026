/*!
 * agency-lenses.js — 타 기관 1분 체험 (열 매핑 · 규칙 · 근거 바꾸기)
 * ---------------------------------------------------------------
 * 무전송 분석기 위에 "우리 기관이면 이렇게 읽는다"를 얹는 패널.
 * 서버 호출 0건 · 모든 문구는 kofiu-harness 의 EXTENDING_FOR_YOUR_AGENCY.md 와
 * data/agency_profile.example.json 을 화면용으로 옮긴 것이다.
 * 숫자·조문은 예시이며, 실제 적용 전 기관 서식·고시로 확인해야 한다.
 */
(function () {
  "use strict";

  const LENSES = {
    kofiu: {
      label: "금융정보분석원",
      sub: "기본 · CTR/CDD",
      tag: "그대로 쓰기",
      summary: "특금법 CTR 1거래일 현금 1,000만원, CDD 8항목이 법정 기준입니다. 임계값을 바꾸지 않고 그대로 쓰는 것이 기본값입니다.",
      map: [
        ["거래일시", "거래일시 / 거래일자 + 거래시간", "2026-11-03 14:22"],
        ["계좌", "계좌번호", "110-***-8842"],
        ["방향", "구분 (입금/출금)", "출금"],
        ["금액", "입금액 / 출금액 또는 금액", "9,400,000"],
        ["상대방", "상대성명 · 상대방", "김**"],
        ["상대계좌", "상대계좌번호", "신한 110-***"],
        ["채널", "거래채널 · 적요", "ATM"],
      ],
      changes: [
        "임계값 — kofiu_core.py 기본값 그대로 (R12·R13은 법정 기준 고정)",
        "규칙 문구 — R1~R13 그대로",
        "법령 — 특정금융정보법 [시행 2026.10.2.] 그대로",
      ],
      steps: [
        "샘플 6종을 그대로 투입 — 52건 · 경보 23건 · 위험도 100이 기준선",
        "경보의 규칙 코드를 눌러 근거 조문과 심사 포인트 확인",
        "run_all_tests.sh 로 362개 검사(브라우저↔CLI 교차검증 포함) 통과 확인",
      ],
      profile: {
        name: "금융정보분석원", base: "KB국민은행",
        required: ["거래일시", "적요", "입금액", "출금액"], date_cols: ["거래일시"],
        amount_col: "금액", dir_col: "구분", cp_name_col: "상대성명",
        cp_acct_col: "상대계좌번호", memo_col: "적요", dir_in_pat: "입금|수입|충전|수취|매수",
      },
    },
    customs: {
      label: "관세청",
      sub: "외환 · 분할 신고",
      tag: "신고 기준금액으로",
      summary: "외국환거래법 제16조(지급·수령 방법 신고)·제18조(자본거래 신고) 위반 신호를 봅니다. R11 해외송금 분할을 중심으로, R4·R5의 1,000만원을 '신고 기준금액'으로 바꿔 씁니다.",
      map: [
        ["거래일시", "신고일시 · 처리일시", "2026-11-03 09:12"],
        ["계좌", "신고번호 · 거래ID", "F2026-11-0031"],
        ["방향", "수출/수입 · 송금/수취", "수입"],
        ["금액", "신고금액(USD) · 원화환산액", "USD 9,800"],
        ["상대방", "거래상대방 · 수출입업체", "H** Trading"],
        ["상대계좌", "상대국 · 상대계좌", "HK · ***"],
        ["채널", "통관채널 · 결제방법", "전자결제"],
      ],
      changes: [
        "R11 — 창 7일 → 30일, 동일 상대국·동일 단가 3건 반복",
        "R4·R5 — 1,000만원 → 신고 기준 USD 1만(원화 1,300만)",
        "legal_hook — 외국환거래법 제16조·제18조, 관세법 제38조(과세가격)",
      ],
      steps: [
        "신고 1건씩은 적법 — 같은 상대·같은 단가가 반복되는지를 봅니다",
        "R11 경보의 금액·시각을 신고번호와 대조",
        "과세가격 조정은 관세평가 담당자 검토로 넘깁니다",
      ],
      warn: "관세법 조문·기준은 예시입니다. 실제 적용 전 관세청 고시와 신고 서식으로 확인하세요.",
      profile: {
        name: "관세청", base: "KB국민은행",
        required: ["신고일시", "신고번호", "수출입구분", "신고금액"],
        date_cols: ["신고일시"], amount_col: "신고금액", dir_col: "수출입구분",
        cp_name_col: "거래상대방", cp_acct_col: "상대국", memo_col: "품명",
        dir_in_pat: "수입|수취|입금",
      },
    },
    ftc: {
      label: "공정거래위원회",
      sub: "하도급 · 자금",
      tag: "분할 발주·지급 지연",
      summary: "하도급법 제13조(대금 지급)·제13조의2(지연이자) 위반 신호를 거래내역으로 봅니다. R2(다계좌 분산)를 '동일 원사업자 → 다수 수급사업자 분할 지급', R3(신속 통과)를 '지급 직후 유용'으로 읽습니다.",
      map: [
        ["거래일시", "지급일 · 세금계산서 발행일", "2026-11-03"],
        ["계좌", "사업자등록번호", "123-45-67890"],
        ["방향", "지급/수령 · 지급수단", "지급"],
        ["금액", "지급액(공급가액)", "48,000,000"],
        ["상대방", "수급사업자 상호", "**정밀"],
        ["상대계좌", "하도급계약번호", "2026-하도급-118"],
        ["채널", "결제수단 · 어음만기", "현금 / 어음 90일"],
      ],
      changes: [
        "R2 — 30분 3건 → 30일 3건, 금액 500만 → 1,000만(분할 발주)",
        "R3 — 60분 80% → 7일 80%(대금 지급 후 즉시 유용)",
        "R10 — 신규 수급사업자 24시간 급증 → 30일 3곳 이상",
      ],
      steps: [
        "목적물·품목이 같은데 계약만 쪼개졌는지 확인",
        "지급일이 법정 지급기일(60일)을 넘겼는지 계산",
        "지연이자·감액 정황은 하도급법 제11조·제13조의2로 검토",
      ],
      warn: "하도급법 조문·기준은 예시입니다. 실제 사건은 공정위 사건 처리 절차와 계약서로 확인하세요.",
      profile: {
        name: "공정거래위원회", base: "KB국민은행",
        required: ["지급일", "사업자등록번호", "지급구분", "지급액"],
        date_cols: ["지급일"], amount_col: "지급액", dir_col: "지급구분",
        cp_name_col: "수급사업자", cp_acct_col: "하도급계약번호", memo_col: "품목",
        dir_in_pat: "수령|수취|입금",
      },
    },
  };

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  let current = "kofiu";

  function panelHtml(key) {
    const L = LENSES[key];
    return `
      <div class="lens-top">
        <div class="lens-lead">
          <div class="lens-tag">${esc(L.label)} <em>${esc(L.tag)}</em></div>
          <p>${esc(L.summary)}</p>
        </div>
        <div class="lens-acts">
          <button type="button" class="lens-copy" data-lens-copy="${key}">열 매핑 JSON 복사</button>
          <a class="lens-guide" href="docs-EXTENDING_FOR_YOUR_AGENCY.html" target="_blank" rel="noopener">확장 가이드 열기 ↗</a>
        </div>
      </div>
      <div class="lens-grid">
        <div class="lens-col">
          <h5>엑셀 열 → 표준 7필드</h5>
          <table class="lens-map"><thead><tr><th>표준 필드</th><th>${esc(L.label)}의 열</th><th>예시</th></tr></thead>
            <tbody>${L.map.map((r) => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td><code>${esc(r[2])}</code></td></tr>`).join("")}</tbody></table>
        </div>
        <div class="lens-col">
          <h5>바꾸는 것 3가지</h5>
          <ul class="lens-changes">${L.changes.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>
          <h5>1분 체험 순서</h5>
          <ol class="lens-steps">${L.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>
          ${L.warn ? `<p class="lens-warn">${esc(L.warn)}</p>` : ""}
        </div>
      </div>`;
  }

  function render(key) {
    current = key;
    const panel = document.getElementById("anLensPanel");
    if (!panel) return;
    panel.innerHTML = panelHtml(key);
    document.querySelectorAll("#anLens [data-lens]").forEach((b) => {
      if (b.dataset.lens === "toggle") return;
      const on = b.dataset.lens === key;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", String(on));
    });
    panel.querySelectorAll("[data-lens-copy]").forEach((b) => b.addEventListener("click", async () => {
      const L = LENSES[b.dataset.lensCopy];
      const text = JSON.stringify(L.profile, null, 2);
      try {
        await navigator.clipboard.writeText(text);
        b.textContent = "복사됨 ✓  data/agency_profile.json";
        setTimeout(() => { b.textContent = "열 매핑 JSON 복사"; }, 2200);
      } catch (e) {
        b.textContent = "복사 실패 — 브라우저 권한 확인";
        setTimeout(() => { b.textContent = "열 매핑 JSON 복사"; }, 2600);
      }
    }));
  }

  function init() {
    const bar = document.getElementById("anLens");
    const panel = document.getElementById("anLensPanel");
    if (!bar || !panel) return;
    bar.querySelectorAll("[data-lens]").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.lens === "toggle") {
        const open = panel.classList.toggle("open");
        b.setAttribute("aria-expanded", String(open));
        b.textContent = open ? "열 매핑·규칙 접기 ▴" : "열 매핑·규칙 바꾸기 ▾";
        return;
      }
      render(b.dataset.lens);
    }));
    render(current);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
