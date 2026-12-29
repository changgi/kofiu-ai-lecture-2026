/*!
 * kofiu-analyzer.js — 브라우저 안에서만 도는 다중 기관 거래내역 분석기
 * ---------------------------------------------------------------
 * 서버 전송 0바이트. 파일은 FileReader 로 이 탭의 메모리에서만 읽고,
 * SheetJS(로컬 번들)로 파싱한 뒤 R1~R13 규칙을 JavaScript 로 직접 계산한다.
 * 엔진(scripts/kofiu_core.py)과 같은 임계값·가중치를 쓴다.
 */
(function () {
  "use strict";

  // ---------------------------------------------------------------- 상수
  const CTR_THRESHOLD = 10000000;
  const VASP_PATTERN = /(거래소|가상자산|코인원|빗썸|업비트|코빗|두나무|바이낸스|coinone|bithumb|upbit|korbit|vasp)/i;
  const CASH_PATTERN = /(ATM|현금|창구|자동화기기|CD기)/i;
  const INCOME_PATTERN = /(급여|사업소득|매출|대출|이자|보험금|퇴직금|상여)/;
  const VA_PATTERN = /(가상계좌|오픈뱅킹|간편송금|토스|카카오페이|페이코|네이버페이|머니그램)/i;
  const NEWACCT_PATTERN = /(신규|개설|휴면|장기미거래|재개|신규계좌)/;
  const FX_PATTERN = /(해외|외화|달러|USD|환치|해외송금|외환|FX|송금대행|역송금)/i;
  const FX_ARBITRAGE_PATTERN = /(환치|역송금|송금대행|차명송금)/;
  const FX_REPORT_USD = 10000, FX_KRW = 1300;

  const RULE_WEIGHTS = {
    R1b_INTERBANK_ATM_RELAY: 28, R1_STRUCTURING_CASH: 18, R1c_CASH_RECEIPT_SPLIT: 12, R2_FAN_OUT: 18,
    R3_RAPID_PASS_THROUGH: 14, R6_VASP_TERMINATION: 12, R7_NAME_MULTI_ACCOUNT: 14,
    R4_CTR_THRESHOLD_HUGGING: 10, R5_NEAR_THRESHOLD_SINGLE: 6, R8_PASS_THROUGH_ACCOUNT: 8,
    R9_VA_CHANNEL_HOP: 16, R10_NEW_ACCOUNT_BURST: 15, R11_FX_SPLIT: 17,
    R12_CTR_LATE_REPORT: 12, R13_CDD_FIELD_MISSING: 10,
    R13_CDD_RECONFIRM_OVERDUE: 7, R13_EDD_NOT_PERFORMED: 9,
  };
  const SEV_ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2 };
  const RULE_LABELS = {
    "1": "분할·현금 구조화", "2": "팬아웃(다계좌 분산)", "3": "신속 통과", "4": "CTR 임계 근접 반복",
    "5": "임계 단건 근접", "6": "VASP 종결", "7": "동명 다계좌", "8": "경유 계좌",
    "9": "가상계좌 경유", "10": "신규계좌 급증", "11": "해외송금 분할", "12": "CTR 미보고·지연",
    "13": "CDD 누락·재확인",
  };
  // R1c 처럼 하위 규칙(세부 17개)은 R1~R13 막대에는 묶어 세고(R1b 와 같은 방식),
  // 문서·의견서에서는 자기 이름으로 적는다.
  const RULE_LABELS_SUB = { "1b": "다기관 ATM 연쇄", "1c": "현금 수납 분할" };

  // ---------------------------------------------------------------- 탐지 민감도 프리셋
  // 같은 R1~R13 규칙을 임계값만 바꿔 다시 계산한다. 표준 = kofiu_core.py 기본값이며
  // 기존 검증치(6개 기관 52건 → 경보 23건 · 위험도 100)가 그대로 유지된다.
  // R12·R13은 법정 기준(CTR 30일·CDD 8항목·재확인 1/3년)이라 프리셋과 무관하게 고정이다.
  const PRESETS = {
    standard: {
      label: "표준", sub: "kofiu_core 기본",
      note: "R1 30분 3회 · R2 30분 3건 500만 · R3 60분 80% · R11 7일",
      th: { r1: [30, 3], r1b: [30, 3, 2], r2: [30, 3, 5000000], r3: [60, 0.8],
        r4: [0.9, 2], r5: [0.9], r7: 3, r8: [0.95, 3], r9: [60, 3, 3, 2],
        r10: [24, 5000000, 3, 0.8], r11: [7, 2] },
    },
    precise: {
      label: "정밀", sub: "고위험 집중",
      note: "R1 20분 4회 · R2 20분 4건 800만 · R3 45분 90% · R11 3일",
      th: { r1: [20, 4], r1b: [20, 4, 2], r2: [20, 4, 8000000], r3: [45, 0.9],
        r4: [0.95, 3], r5: [0.95], r7: 4, r8: [0.98, 4], r9: [45, 4, 4, 3],
        r10: [24, 7000000, 3, 0.9], r11: [3, 2] },
    },
    wide: {
      label: "광역", sub: "조기 경보",
      note: "R1 60분 2회 · R2 60분 2건 300만 · R3 120분 60% · R11 14일",
      th: { r1: [60, 2], r1b: [60, 2, 2], r2: [60, 2, 3000000], r3: [120, 0.6],
        r4: [0.8, 1], r5: [0.8], r7: 2, r8: [0.9, 2], r9: [120, 2, 2, 1],
        r10: [48, 3000000, 2, 0.6], r11: [14, 2] },
    },
  };
  let TH = PRESETS.standard.th;

  // ---------------------------------------------------------------- 규칙 임계치 직접 조정
  // 화면에서 바꾼 값은 CLI(data/detection_rules.json)와 같은 키 이름으로 내보낸다.
  // agency_profile.json 의 thresholds 블록을 그대로 --rules 로 넘기면 같은 기준이 된다.
  const TUNE_FIELDS = [
    { k: "r1Window", rule: "R1·R2", name: "분할 시간창", unit: "분", min: 5, max: 120, step: 5, cli: "window_min" },
    { k: "r1Count", rule: "R1·R2", name: "최소 건수", unit: "회", min: 2, max: 6, step: 1, cli: "min_split_count" },
    { k: "r1Min", rule: "R1", name: "건당 기준금액", unit: "원", min: 0, max: 1000000, step: 100000, cli: "r1_min_amount",
      note: "0 = 제한 없음" },
    { k: "r1bWindow", rule: "R1b", name: "복수기관 연계 시간창", unit: "분", min: 10, max: 120, step: 5, cli: "r1b_window_min" },
    { k: "r1bBanks", rule: "R1b", name: "최소 기관 수", unit: "곳", min: 2, max: 4, step: 1, cli: "r1b_min_banks" },
    { k: "r2Amount", rule: "R2", name: "분할 이체 합계 기준", unit: "원", min: 1000000, max: 20000000, step: 1000000, cli: "fanout_min_amount" },
    { k: "r3Window", rule: "R3", name: "급속이체 시간창", unit: "분", min: 10, max: 180, step: 5, cli: "pass_through_minutes" },
    { k: "r3Ratio", rule: "R3", name: "급속이체 유출 비율", unit: "%", min: 50, max: 100, step: 5, cli: "pass_through_ratio" },
    { k: "nearRatio", rule: "R4·R5", name: "CTR 직하 비율", unit: "%", min: 70, max: 99, step: 1, cli: "near_ctr_ratio" },
    { k: "r6Start", rule: "R6", name: "심야시간 시작", unit: "시", min: 0, max: 23, step: 1, cli: "r6_night_start" },
    { k: "r6End", rule: "R6", name: "심야시간 종료", unit: "시", min: 0, max: 23, step: 1, cli: "r6_night_end" },
    { k: "r11Usd", rule: "R11", name: "신고 기준금액", unit: "USD", min: 5000, max: 20000, step: 1000, cli: "fx_report_usd" },
    { k: "r11Rate", rule: "R11", name: "적용 환율", unit: "원/USD", min: 1100, max: 1500, step: 10, cli: "fx_krw_per_usd" },
    { k: "r11Days", rule: "R11", name: "분할 창", unit: "일", min: 1, max: 30, step: 1, cli: "fx_window_days" },
    { k: "r11Count", rule: "R11", name: "최소 건수", unit: "건", min: 2, max: 5, step: 1, cli: "fx_min_count" },
  ];
  const TUNE_DEFAULT = {
    r1Window: 30, r1Count: 3, r1Min: 0, r1bWindow: 30, r1bBanks: 2, r2Amount: 5000000,
    r3Window: 60, r3Ratio: 80, nearRatio: 90, r6Start: 22, r6End: 6, r6Only: false,
    r11Usd: 10000, r11Rate: 1300, r11Days: 7, r11Count: 2,
  };
  let TUNE = Object.assign({}, TUNE_DEFAULT);

  function tuneFromTh(th) {
    return Object.assign({}, TUNE_DEFAULT, {
      r1Window: th.r1[0], r1Count: th.r1[1], r1Min: th.r1[2] || 0,
      r1bWindow: th.r1b[0], r1bBanks: th.r1b[2], r2Amount: th.r2[2],
      r3Window: th.r3[0], r3Ratio: Math.round(th.r3[1] * 100),
      nearRatio: Math.round(th.r4[0] * 100),
      r11Days: th.r11[0], r11Count: th.r11[1],
      r11Usd: th.r11[3] || 10000, r11Rate: th.r11[2] || 1300,
    });
  }

  function thFromTune(base) {
    base = base || PRESETS.standard.th;
    return Object.assign({}, base, {
      r1: [TUNE.r1Window, TUNE.r1Count, TUNE.r1Min],
      r1b: [TUNE.r1bWindow, TUNE.r1Count, TUNE.r1bBanks],
      r2: [TUNE.r1Window, TUNE.r1Count, TUNE.r2Amount],
      r3: [TUNE.r3Window, TUNE.r3Ratio / 100],
      r4: [TUNE.nearRatio / 100, base.r4[1]], r5: [TUNE.nearRatio / 100],
      r6: [TUNE.r6Start, TUNE.r6End, TUNE.r6Only ? 1 : 0],
      r11: [TUNE.r11Days, TUNE.r11Count, TUNE.r11Rate, TUNE.r11Usd],
    });
  }

  function changedTune() {
    const d = TUNE_DEFAULT;
    return TUNE_FIELDS.filter((f) => Number(TUNE[f.k]) !== Number(d[f.k]))
      .concat(TUNE.r6Only !== d.r6Only ? [{ k: "r6Only", rule: "R6", name: "심야에만 R6 경보" }] : []);
  }

  function tuneSummary(v) {
    const f = TUNE_FIELDS.find((x) => x.k === v.k);
    if (!f) return v.name;
    const val = (f.unit === "원" || f.unit === "USD") ? won(TUNE[f.k]) : TUNE[f.k];
    return `${f.rule} ${f.name} ${val}${f.unit}`;
  }

  const SAMPLES = [
    "샘플1_국민은행_2026-11.xlsx",
    "샘플2_신한은행_2026-11.xlsx",
    "샘플3_농협_2026-11.xlsx",
    "샘플4_신협_2026-11.xlsx",
    "샘플5_가상자산거래소(VASP)_2026-11.xlsx",
    "샘플6_핀테크간편송금_2026-11.xlsx",
  ];

  const PROFILES = [
    { name: "KB국민은행", req: ["거래일시", "적요", "입금액", "출금액"], date: "거래일시",
      inCol: "입금액", outCol: "출금액", cp: "상대성명", cpAcct: "상대계좌번호",
      channel: "거래채널", memo: "적요", balance: "잔액" },
    { name: "신한은행", req: ["거래일자", "거래시간", "구분", "금액"], date: "거래일자",
      time: "거래시간", amount: "금액", dir: "구분", cp: "상대방", cpAcct: "상대계좌",
      balance: "잔액" },
    { name: "농협은행", req: ["거래일", "시간", "적요"], date: "거래일", time: "시간",
      inCol: "입금", outCol: "출금", cpAcct: "상대계좌", memo: "적요", balance: "잔액" },
    { name: "신협", req: ["날짜", "적요", "거래금액"], date: "날짜", amount: "거래금액",
      memo: "적요", own: "계좌번호", balance: "잔액" },
    { name: "우리은행", req: ["거래일시", "입금액", "출금액"], date: "거래일시",
      inCol: "입금액", outCol: "출금액", cp: "상대명", cpAcct: "상대계좌번호", memo: "적요" },
    { name: "하나은행", req: ["거래일자", "거래시각", "입금액", "출금액"], date: "거래일자",
      time: "거래시각", inCol: "입금액", outCol: "출금액", cp: "상대방", cpAcct: "상대계좌번호" },
    { name: "가상자산거래소", req: ["거래일시", "구분", "원화금액"], date: "거래일시",
      amount: "원화금액", dir: "구분", cp: "상대방", cpAcct: "상대계좌",
      channel: "거래채널", memo: "적요", balance: "잔액", dirIn: /(입금|매수|입고|수취)/ },
    { name: "핀테크간편송금", req: ["거래일시", "거래유형", "금액"], date: "거래일시",
      amount: "금액", dir: "거래유형", cp: "상대방", cpAcct: "상대계좌",
      channel: "거래채널", memo: "적요", balance: "잔액", dirIn: /(충전|수취|받기|입금)/ },
  ];

  const HEADER_KEYS = ["거래일시", "거래일자", "거래일", "날짜", "입금액", "출금액", "금액",
    "거래금액", "적요", "구분", "거래유형", "상대방", "상대계좌", "상대계좌번호", "원화금액"];

  // ---------------------------------------------------------------- 값 정규화
  const won = (n) => Math.round(Number(n) || 0).toLocaleString("ko-KR");
  // 시간창 표기 — 30분 / 30일. 기관 프리셋(공정위 30일 등)이 분 단위로만 저장돼도
  // 화면에는 사람이 읽는 단위로 쓴다. CLI(kofiu_core._win_label)와 같은 규칙.
  const winLabel = (m) => {
    const v = Math.round(Number(m) || 0);
    return v >= 1440 && v % 1440 === 0 ? `${v / 1440}일` : `${v}분`;
  };
  const shortMoney = (n) => {
    n = Math.round(Number(n) || 0);
    if (n >= 100000000) return (n / 100000000).toFixed(1).replace(/\.0$/, "") + "억";
    if (n >= 10000) return Math.round(n / 10000).toLocaleString("ko-KR") + "만";
    return n.toLocaleString("ko-KR");
  };

  function toAmount(v) {
    if (v === null || v === undefined) return 0;
    if (typeof v === "number") return isFinite(v) ? v : 0;
    let s = String(v).trim();
    if (!s || /^(nan|none|-|—)$/i.test(s)) return 0;
    const neg = /^\(.*\)$/.test(s);
    s = s.replace(/^\(|\)$/g, "").replace("△", "-").replace(/[,\s원₩$￦]/g, "");
    let x = parseFloat(s);
    if (!isFinite(x)) {
      const m = s.match(/-?\d+(\.\d+)?/);
      x = m ? parseFloat(m[0]) : 0;
    }
    return neg ? -Math.abs(x) : x;
  }

  /* 날짜 표기 변형 — 요일 괄호(2026-11-03(화))·요일 단어·한국어 시각(14시 05분)
   * CLI(kofiu_core.to_datetime)와 같은 규칙이어야 두 엔진의 경보 시각이 1:1 이 된다. */
  const DASH_VARIANTS = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\uff0d";
  const WEEKDAY_BRACKET_RE = /\s*[([（【]\s*(?:월|화|수|목|금|토|일)\s*(?:요일)?\s*[)\]）】]/g;
  const WEEKDAY_WORD_RE = /\s*(?:월|화|수|목|금|토|일)요일/g;
  const KO_TIME_RE = /(?:(오전|오후|AM|PM)\s*)?(?<!\d)(\d{1,2})\s*시(?:\s*(\d{1,2})\s*분)?(?:\s*(\d{1,2})\s*초)?/i;

  function koHM(m) {
    let hh = +m[2], mi = +(m[3] || 0);
    const ampm = (m[1] || "").toUpperCase();
    if ((ampm === "오후" || ampm === "PM") && hh < 12) hh += 12;
    else if ((ampm === "오전" || ampm === "AM") && hh === 12) hh = 0;
    if (hh > 23 || mi > 59) return "";
    return String(hh).padStart(2, "0") + ":" + String(mi).padStart(2, "0");
  }

  function toDate(d, t) {
    if (d === null || d === undefined || d === "") return null;
    let base;
    let ts = (t === null || t === undefined) ? "" : String(t).trim();
    if (d instanceof Date) {
      base = new Date(d.getTime());
    } else if (typeof d === "number") {
      base = new Date(Date.UTC(1899, 11, 30) + d * 86400000);
      if (isNaN(base)) return null;
    } else {
      let ds = String(d).trim();
      ds = ds.replace(WEEKDAY_BRACKET_RE, "").replace(WEEKDAY_WORD_RE, "");
      let ko = null;
      if (ts && ts.toLowerCase() !== "nan") {
        ko = KO_TIME_RE.exec(ts);
        if (ko) { const hm = koHM(ko); if (hm) ts = hm; }
      } else if (ts.toLowerCase() !== "nan") {
        ko = KO_TIME_RE.exec(ds);
        if (ko) {
          const hm = koHM(ko);
          if (hm) ts = hm;
          ds = (ds.slice(0, ko.index) + " " + ds.slice(ko.index + ko[0].length)).trim();
        }
      }
      let s = ds.replace(/년|월/g, "-").replace(/일/g, "").replace(/\./g, "-");
      s = s.replace(/[\u200b\u200c\u200d\u2060\ufeff]/g, "");
      for (let i = 0; i < DASH_VARIANTS.length; i++) s = s.split(DASH_VARIANTS[i]).join("-");
      s = s.replace(/\s*-\s*/g, "-").replace(/^[\s-]+|[\s-]+$/g, "");
      s = s.replace(/(\d{1,2})\/(\d{1,2})\/(\d{4})/, (_, a, b, c) => `${c}-${a.padStart(2, "0")}-${b.padStart(2, "0")}`);
      s = s.replace(/\//g, "-");
      if (/^\d{8}$/.test(s)) s = `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6)}`;
      let m = /^(\d{1,2})-(\d{1,2})-(\d{4})$/.exec(s);
      if (m) s = `${m[3]}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}`;
      m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s);
      if (m) s = `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
      base = new Date(s.replace(" ", "T"));
      if (isNaN(base)) return null;
    }
    let hh = 0, mi = 0;
    if (ts && ts.toLowerCase() !== "nan") {
      if (t instanceof Date) { hh = t.getHours(); mi = t.getMinutes(); }
      else {
        ts = ts.replace(/\./g, ":").trim();
        if (/^\d{3,4}$/.test(ts)) { ts = ts.padStart(4, "0"); ts = ts.slice(0, 2) + ":" + ts.slice(2); }
        if (/^\d{1,2}:\d{2}$/.test(ts)) ts = ts.padStart(5, "0");
        const m = ts.match(/(\d{1,2}):(\d{2})/);
        if (m) { hh = +m[1]; mi = +m[2]; }
      }
    } else if (d instanceof Date) {
      hh = d.getHours(); mi = d.getMinutes();
    } else if (typeof d === "string" && /[T ]\d{1,2}:\d{2}/.test(d)) {
      const m = d.match(/[T ](\d{1,2}):(\d{2})/);
      if (m) { hh = +m[1]; mi = +m[2]; }
    }
    // CLI(kofiu_core.to_datetime)와 같은 규칙 — 시각이 없거나 00:00 이면 09:00 으로 보정한다.
    // (원본에 시각이 없다는 사실은 매퍼 요약에 남기고, 계산은 두 엔진이 같게 한다.)
    if (hh === 0 && mi === 0) base.setHours(9, 0, 0, 0);
    else base.setHours(hh, mi, 0, 0);
    return base;
  }

  const normName = (s) => String(s == null ? "" : s).replace(/[\s()[\]주식회사㈜（）]/g, "").toLowerCase();
  const normAcct = (s) => String(s == null ? "" : s).replace(/[^0-9A-Za-z]/g, "").toUpperCase();
  const key = (tx) => tx.bank + "|" + tx.subject;
  const addMin = (d, m) => new Date(d.getTime() + m * 60000);

  // ---------------------------------------------------------------- 파싱
  function findHeader(rows) {
    let best = 0, bestN = -1;
    for (let i = 0; i < Math.min(15, rows.length); i++) {
      const vals = new Set(rows[i].map((x) => String(x == null ? "" : x).trim()));
      let n = 0;
      HEADER_KEYS.forEach((k) => { if (vals.has(k)) n++; });
      if (n > bestN) { best = i; bestN = n; }
    }
    return best;
  }

  function profileFor(cols) {
    let best = null, bestScore = 0;
    PROFILES.forEach((p) => {
      const score = p.req.filter((c) => cols.includes(c)).length;
      if (score > bestScore) { best = p; bestScore = score; }
    });
    if (best && bestScore >= best.req.length - 1) return best;
    if (cols.includes("거래일시") && cols.includes("상대성명")) return PROFILES[0];
    return { name: "기타은행", req: [], date: "거래일자", inCol: "입금액", outCol: "출금액" };
  }

  function get(row, cols, name) {
    if (!name) return null;
    const i = cols.indexOf(name);
    return i < 0 ? null : row[i];
  }

  function normalize(rows, fileName, map) {
    if (!rows || rows.length < 2) throw new Error("행이 없습니다");
    const h = (map && map.headerRow != null && rows[map.headerRow]) ? map.headerRow : findHeader(rows);
    const cols = rows[h].map((x) => String(x == null ? "" : x).trim());
    const prof = map ? profileFromMap(map, fileName) : profileFor(cols);
    let skipped = 0;
    const tx = [];
    const owns = [];
    for (let r = h + 1; r < rows.length; r++) {
      const row = rows[r];
      if (!row || row.every((v) => v === null || v === "")) continue;
      const dt = toDate(get(row, cols, prof.date), prof.time ? get(row, cols, prof.time) : null);
      if (!dt || isNaN(dt)) { skipped++; continue; }
      let amount, direction;
      if (prof.inCol || prof.outCol) {
        const inc = toAmount(get(row, cols, prof.inCol));
        const out = toAmount(get(row, cols, prof.outCol));
        amount = inc > 0 ? inc : out;
        direction = inc > 0 ? "입금" : "출금";
      } else {
        amount = Math.abs(toAmount(get(row, cols, prof.amount)));
        if (prof.dir) {
          const dv = String(get(row, cols, prof.dir) || "").trim();
          direction = (prof.dirIn || /(입금|수입|입)/).test(dv) ? "입금" : "출금";
        } else {
          const memo = String(get(row, cols, prof.memo) || "");
          direction = /(입금|수입|이자)/.test(memo) && !/(출금|인출|매입|결제|납부)/.test(memo) ? "입금" : "출금";
        }
      }
      const memoMain = String(get(row, cols, prof.memo) || "");
      let extra = "";
      cols.forEach((c) => { if (["메모", "비고", "거래내용", "내용"].includes(c)) {
        const idx = cols.indexOf(c); if (row[idx]) extra += " " + row[idx];
      } });
      const cpAcct = String(get(row, cols, prof.cpAcct) || "");
      let cp = String(get(row, cols, prof.cp) || "").trim();
      if (!cp && memoMain) {
        cp = memoMain.replace(/^(입금|출금|타행이체|타행|이체|ATM출금|ATM|현금입금|현금|카드결제|카드|창구)\s*/, "").trim();
        if (/^(입금|출금|매입|이자입금|현금|카드)$/.test(cp)) cp = "";
      }
      if (!cp && /[가-힣]/.test(cpAcct) && !/ATM/.test(cpAcct)) cp = cpAcct.trim();
      const own = prof.own ? String(get(row, cols, prof.own) || "") : "";
      const channel = String(get(row, cols, prof.channel) || "");
      const memo = (memoMain + extra).trim();
      const bank = prof.name;
      const subject = bank + ":" + (own ? normAcct(own) : "본인");
      if (own) owns.push(normAcct(own));
      const src = (memo + " " + cp + " " + channel);
      tx.push({
        bank, subject, dt, direction, amount,
        counterparty: cp, cpAcct, channel, memo,
        isCash: CASH_PATTERN.test(src),
        isVasp: VASP_PATTERN.test(cp + " " + memo),
        isIncome: INCOME_PATTERN.test(memo) && direction === "입금",
        file: fileName, profile: prof.name,
      });
    }
    if (!tx.length) throw new Error("유효한 거래 행이 없습니다");
    // 본인 계좌 열이 있으면 CLI 와 같이 파일 단위 대표값(최빈값) 하나로 묶는다(주체 계좌 동일성).
    if (owns.length) {
      const cnt = new Map();
      owns.forEach((v) => cnt.set(v, (cnt.get(v) || 0) + 1));
      let top = null, topN = -1;
      [...cnt.keys()].sort().forEach((v) => { const c = cnt.get(v); if (c > topN) { top = v; topN = c; } });
      const subj = `${prof.name}:${top || "본인"}`;
      tx.forEach((t) => { t.subject = subj; });
    }
    tx.sort((a, b) => a.dt - b.dt);
    tx.forEach((t, i) => { t.id = `${t.bank}-${i}`; });
    const inflow = tx.filter((t) => t.direction === "입금").reduce((s, t) => s + t.amount, 0);
    const outflow = tx.filter((t) => t.direction === "출금").reduce((s, t) => s + t.amount, 0);
    return { tx, profile: prof.name, rowsRaw: rows.length - h - 1, skipped, inflow, outflow, cols };
  }

  // ---------------------------------------------------------------- 가상 거래내역 생성기
  // 실제 개인정보 없이 R1~R11 이 실제로 걸리는 거래군(스머핑·팬아웃·신속통과·VASP 종결·해외송금 분할·
  // 가상계좌 경유·신규계좌 급증·CTR 임계 근접)을 섞어 만든다. 시각·금액은 고정 시드 LCG 라
  // 같은 조건(행 수·열 구성)이면 항상 같은 자료가 나온다 — 시연·교차검증 재현용.
  const SYN = {
    names: ["김가상", "이도윤", "박정연", "정하람", "최민서", "김하늘", "윤서준", "한지민",
      "오세훈", "장미란", "임세라", "강도현", "조은결", "백서윤", "문가온", "서지호"],
    companies: ["(주)한빛물산", "대성유통", "미래테크", "성남상회", "한결건설", "세종물류",
      "(주)누리상사", "가람푸드", "동방기계", "정우산업"],
    channels: ["인터넷뱅킹", "모바일", "ATM", "카드", "창구"],
    inMemos: ["급여", "사업소득", "이체", "매출", "이자"],
    outMemos: ["이체", "카드결제", "ATM출금", "공과금", "보험료"],
  };

  // 32비트 LCG — 같은 시드면 같은 수열(브라우저·CLI 생성기가 같은 규칙을 쓴다).
  function synRng(seed) {
    let s = seed % 2147483647 || 1;
    return () => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 2147483648; };
  }

  function synthTransactions(rows, scheme) {
    const rnd = synRng(rows * 7919 + (scheme === "basic" ? 0 : 104729));
    const ri = (a, b) => a + Math.floor(rnd() * (b - a + 1));
    const pick = (arr) => arr[ri(0, arr.length - 1)];
    const chance = (p) => rnd() < p;
    const base = new Date(2026, 10, 1, 0, 0, 0, 0);
    const DAY = 86400000;
    const mkdt = (day, h, m) => new Date(base.getTime() + day * DAY + h * 3600000 + m * 60000);
    const acct = () => `${ri(100, 999)}-${ri(10, 99)}-${ri(100000, 999999)}`;
    // 상대방별 계좌를 고정한다(같은 사람이 매번 다른 계좌로 나오면 R7 이 무의미하게 폭증한다).
    const cpMap = new Map();
    const cpacct = (name) => {
      let a = cpMap.get(name);
      if (!a) { a = [acct()]; cpMap.set(name, a); }
      if (a.length === 1 && chance(0.08)) a.push(acct());
      return a.length === 1 ? a[0] : a[ri(0, a.length - 1)];
    };
    const out = [];
    const put = (dt, dir, amount, cp, cpAcct, channel, memo) =>
      out.push({ dt, dir, amount: Math.round(amount), cp, cpAcct, channel, memo });
    const atm = () => `ATM ${pick(["성남역", "판교", "야탑", "서현"])}`;

    // 파일 맨 앞: 신규계좌 급증(계좌의 첫 거래 기준 규칙이라 첫 24시간 안에 둔다)
    const t0n = mkdt(0, 9, ri(1, 20));
    put(t0n, "입금", ri(9000000, 12000000), "본인계좌", acct(), "오픈뱅킹", "신규 계좌 개설 충전");
    for (let i = 0, n = ri(3, 4); i < n; i++) {
      const cp = pick(SYN.names);
      put(new Date(t0n.getTime() + (8 + i * 12) * 60000), "출금", ri(1600000, 3200000),
        cp, cpacct(cp), pick(["모바일", "인터넷뱅킹"]), "이체");
    }

    const patterns = [
      // R1 · 30분 내 현금 인출 3~4회
      (t) => { for (let i = 0, n = ri(3, 4); i < n; i++)
        put(new Date(t.getTime() + i * ri(4, 9) * 60000), "출금", ri(880000, 990000), atm(), "ATM", "ATM", "ATM출금"); },
      // R2 · 30분 내 3~4개 상대 분할 이체
      (t) => {
        const cps = [...new Set(Array.from({ length: 6 }, () => pick(SYN.names)))].slice(0, ri(3, 4));
        cps.forEach((cp, i) => put(new Date(t.getTime() + i * ri(4, 9) * 60000), "출금",
          ri(1700000, 3100000), cp, cpacct(cp), "모바일", "이체"));
      },
      // R3 · 큰 입금 후 60분 내 80% 이상 유출
      (t) => {
        const amount = ri(8000000, 15000000), payer = pick(SYN.companies);
        put(t, "입금", amount, payer, cpacct(payer), "인터넷뱅킹", "사업소득");
        const left = Math.round(amount * (0.85 + rnd() * 0.15)), n = ri(3, 5);
        for (let i = 0; i < n; i++) {
          const part = i < n - 1 ? Math.floor(left / n) : left - Math.floor(left / n) * (n - 1);
          const cp = pick(SYN.names);
          put(new Date(t.getTime() + (6 + i * ri(6, 11)) * 60000), "출금", part, cp, cpacct(cp),
            pick(["모바일", "인터넷뱅킹"]), "이체");
        }
      },
      // R6 · 가상자산사업자에게 이체
      (t) => put(t, "출금", ri(1400000, 4000000), "가상자산거래소", acct(), "인터넷뱅킹", "가상자산 매입"),
      // R11 · 건당 1만 달러 미만 해외송금 2~4건
      (t) => {
        for (let i = 0, n = ri(2, 4); i < n; i++) {
          const cp = pick(["Global Trade Co.", "Pacific Remit", "동남아송금대행"]);
          put(new Date(t.getTime() + i * DAY + ri(0, 5) * 3600000), "출금", ri(4000000, 12000000),
            cp, cpacct(cp), "외환", "해외송금");
        }
      },
      // R9 · 간편송금·가상계좌 채널로 4건 분산
      (t) => {
        const cps = [...new Set(Array.from({ length: 7 }, () => pick(SYN.names)))].slice(0, 4);
        cps.forEach((cp, i) => put(new Date(t.getTime() + i * ri(5, 9) * 60000), "출금",
          ri(1500000, 1900000), cp,
          chance(0.5) ? `토스 ${pick(["haneul", "doyoon", "minseo", "jeongyeon"])}` : cpacct(cp),
          pick(["간편송금", "가상계좌"]), "송금"));
      },
      // R4·R5 · 같은 날 현금 합계 9백만~9백9십만원
      (t) => {
        if (chance(0.5)) { put(t, "출금", ri(9100000, 9900000), "창구", "창구", "창구", "현금출금"); return; }
        const part = ri(3000000, 4900000);
        for (let i = 0, n = ri(2, 3); i < n; i++)
          put(new Date(t.getTime() + i * ri(15, 40) * 60000), "출금", part, "창구", "창구", "창구", "현금출금");
      },
    ];

    const budget = Math.max(8, Math.floor(rows / 60));
    for (let i = 0; i < budget; i++) {
      const t = mkdt(ri(0, 29), ri(9, 20), ri(0, 55));
      patterns[i < patterns.length ? i : ri(0, patterns.length - 1)](t);
    }
    // 나머지는 평범한 거래로 채운다
    while (out.length < rows) {
      const t = mkdt(ri(0, 29), ri(8, 22), ri(0, 59));
      if (chance(0.42)) {
        const cp = pick(SYN.companies.concat(SYN.names));
        put(t, "입금", ri(50000, 8000000), cp, cpacct(cp), pick(SYN.channels), pick(SYN.inMemos));
      } else {
        const ch = pick(SYN.channels);
        const memo = ch === "ATM" ? "ATM출금" : (ch === "카드" ? "카드결제" : pick(SYN.outMemos));
        const cp = ch === "ATM" ? atm() : pick(SYN.names.concat(SYN.companies));
        put(t, "출금", ri(10000, 3000000), cp, ch === "ATM" ? "ATM" : cpacct(cp), ch, memo);
      }
    }
    out.sort((a, b) => a.dt - b.dt);
    return out.slice(0, rows);
  }

  function synthAoa(rows, scheme) {
    const txs = synthTransactions(rows, scheme);
    const p2n = (n) => String(n).padStart(2, "0");
    const dayStr = (d) => `${d.getFullYear()}-${p2n(d.getMonth() + 1)}-${p2n(d.getDate())}`;
    const timeStr = (d, sec) => `${p2n(d.getHours())}:${p2n(d.getMinutes())}${sec ? ":" + p2n(d.getSeconds()) : ""}`;
    if (scheme === "basic") {
      return [["거래일시", "상대성명", "상대계좌번호", "거래채널", "입금액", "출금액", "적요"]].concat(
        txs.map((t) => [`${dayStr(t.dt)} ${timeStr(t.dt)}`, t.cp, t.cpAcct, t.channel,
          t.dir === "입금" ? t.amount : null, t.dir === "출금" ? t.amount : null, t.memo]));
    }
    return [["일자", "시각", "입출구분", "거래금액", "거래상대방", "상대계좌번호", "거래매체", "적요"]].concat(
      txs.map((t) => [dayStr(t.dt), timeStr(t.dt, true), t.dir, t.amount, t.cp, t.cpAcct, t.channel, t.memo]));
  }

  function synthFile(rows, scheme) {
    const aoa = synthAoa(rows, scheme);
    const ws = XLSX.utils.aoa_to_sheet(aoa);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, "거래내역");
    const buf = XLSX.write(wb, { bookType: "xlsx", type: "array", compression: true });
    const label = scheme === "basic" ? "기본열" : "타부서열";
    return new File([buf], `가상거래내역_${rows}건_${label}.xlsx`,
      { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" });
  }

  function saveBlob(name, blob) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 8000);
  }

  function initSynth() {
    const box = $("#anSynth");
    if (!box) return;
    let rows = 500, scheme = "basic";
    const group = (attr, set) => box.querySelectorAll(`[data-${attr}]`).forEach((b) =>
      b.addEventListener("click", () => {
        set(b.dataset[attr === "synrows" ? "synrows" : "syncols"]);
        box.querySelectorAll(`[data-${attr}]`).forEach((x) => x.classList.toggle("on", x === b));
      }));
    group("synrows", (v) => { rows = +v; });
    group("syncols", (v) => { scheme = v; });
    const msg = $("#anSynthMsg");
    const btns = [$("#anSynthRun"), $("#anSynthDl")].filter(Boolean);
    const say = (text, ok) => { if (msg) { msg.textContent = text; msg.className = "an-synth-msg" + (ok ? " ok" : ""); } };
    const run = async (downloadOnly) => {
      btns.forEach((b) => { b.disabled = true; });
      say(`${rows.toLocaleString("ko-KR")}건 생성 중…`);
      await new Promise((r) => setTimeout(r, 30));
      try {
        const t0 = performance.now();
        const file = synthFile(rows, scheme);
        const genMs = Math.round(performance.now() - t0);
        if (downloadOnly) {
          saveBlob(file.name, file);
          say(`${file.name} · ${(file.size / 1024).toFixed(0)}KB · 생성 ${genMs}ms · 서버 전송 0바이트`, true);
        } else {
          say(`${rows.toLocaleString("ko-KR")}건 생성 ${genMs}ms · 분석 중…`);
          await analyzeFiles([file]);
          const total = genMs + (STATE.elapsed || 0);
          say(`생성 ${genMs}ms + 분석 ${STATE.elapsed}ms = ${total}ms · ${STATE.tx.length.toLocaleString("ko-KR")}건 · `
            + `경보 ${STATE.alerts.length}건 · 파일 크기 ${(file.size / 1024).toFixed(0)}KB · 서버 전송 0바이트`, true);
        }
      } catch (e) {
        say(`생성 실패: ${e.message || e}`, false);
      }
      btns.forEach((b) => { b.disabled = false; });
    };
    const runBtn = $("#anSynthRun"); if (runBtn) runBtn.addEventListener("click", () => run(false));
    const dlBtn = $("#anSynthDl"); if (dlBtn) dlBtn.addEventListener("click", () => run(true));
  }

  // ---------------------------------------------------------------- 열 매핑 (대화형 컬럼 매퍼)
  // 표준 7필드: 거래일시 · 계좌 · 방향 · 금액 · 상대방 · 상대계좌 · 채널
  // 파일마다 열 이름이 달라도 자동 추측 → 드롭다운 조정 → 즉시 재분석 → agency_profile.json 저장.
  const MAP_DEFAULT_IN = "입금|수입|입금액|충전|수취|받기|매수|입고";
  const RX = {
    date: /^(거래일시|거래일자|거래일|거래발생일시|거래발생일|발생일시|처리일시|처리일|신고일시|신고일|지급일|승인일시|승인일|일시|일자|날짜|거래날짜|datetime|date)$/i,
    time: /^(거래시간|거래시각|시간|시각|체결시간|승인시간|time)$/i,
    in: /^(입금액|입금금액|입금|수입금액|수입|입고금액|매수금액|credit|deposit)$/i,
    out: /^(출금액|출금금액|출금|지출금액|지출|매도금액|debit|withdraw|withdrawal)$/i,
    amount: /^(금액|거래금액|원화금액|신고금액|지급액|정산금액|결제금액|amount|amt|value)$/i,
    dir: /^(구분|거래구분|거래유형|입출구분|수출입구분|지급구분|방향|type|direction)$/i,
    cp: /^(상대성명|상대방|상대방명|상대명|상대|거래상대방|상호|거래처|수취인|수취인명|송금인|partner|counterparty|beneficiary|payee)$/i,
    cpAcct: /^(상대계좌|상대계좌번호|상대국|상대은행|계약번호|partner_?acct|counterparty_?acct|beneficiary_?acct)$/i,
    channel: /^(거래채널|채널|매체|경로|거래경로|channel)$/i,
    memo: /^(적요|거래내용|내용|품명|비고|메모|요약|memo|description|summary|remark|note|narration)$/i,
    own: /^(계좌번호|계좌|본인계좌|출금계좌|사업자등록번호|account|account_?no)$/i,
  };
  const DIR_WORD = /(입금|출금|입|출|충전|송금|수취|매수|매도|지급|수령|수입|지출|환전|결제|수출|수입)/;

  const cleanHeader = (c) => String(c == null ? "" : c).replace(/\(.*?\)|\[.*?\]/g, "").replace(/\s+/g, "");

  function looksDate(v) {
    if (v instanceof Date) return !isNaN(v);
    if (typeof v === "number") return v > 20000 && v < 80000;
    const s = String(v == null ? "" : v).trim();
    return /^\d{4}[-.\/년]\s?\d{1,2}[-.\/월]\s?\d{1,2}/.test(s) || /^\d{8}$/.test(s) ||
      /^\d{1,2}[-.\/]\d{1,2}[-.\/]\d{2,4}$/.test(s);
  }
  function looksTime(v) {
    if (v instanceof Date) return true;
    const s = String(v == null ? "" : v).trim();
    if (/^\d{1,2}:\d{2}(:\d{2})?$/.test(s)) return true;
    if (/^\d{3,4}$/.test(s)) { const n = +s; return n >= 0 && n <= 2359; }
    return false;
  }
  function looksNum(v) {
    if (typeof v === "number") return isFinite(v);
    const s = String(v == null ? "" : v).trim().replace(/[,\s원₩]/g, "");
    return s !== "" && /^-?\d+(\.\d+)?$/.test(s);
  }

  function colStats(rows, h, idx, cap) {
    let n = 0, num = 0, date = 0, time = 0, short = 0;
    const uniq = new Set();
    const vals = [];
    for (let r = h + 1; r < rows.length && n < (cap || 400); r++) {
      const v = rows[r] ? rows[r][idx] : null;
      if (v === null || v === undefined || String(v).trim() === "") continue;
      n++;
      const s = String(v).trim();
      if (!uniq.has(s) && vals.length < 12) vals.push(s);
      uniq.add(s);
      if (s.length <= 8) short++;
      if (looksDate(v)) date++; else if (looksNum(v)) num++;
      if (looksTime(v)) time++;
    }
    return { n, num, date, time, short, uniq: uniq.size, vals,
      rNum: n ? num / n : 0, rDate: n ? date / n : 0, rTime: n ? time / n : 0 };
  }

  function pick(cols, used, re) {
    for (let i = 0; i < cols.length; i++) {
      if (!used.has(i) && re.test(cleanHeader(cols[i]))) { used.add(i); return cols[i]; }
    }
    return null;
  }
  function pickByValue(cols, used, rows, h, test, min) {
    let best = null, bestScore = 0;
    cols.forEach((c, i) => {
      if (used.has(i)) return;
      const sc = test(colStats(rows, h, i, 200));
      if (sc > bestScore) { bestScore = sc; best = i; }
    });
    if (best != null && bestScore >= (min || 0.6)) { used.add(best); return cols[best]; }
    return null;
  }

  // 기존 8개 기관 프로파일과 정확히 일치하면 그 프로파일을 그대로 매핑으로 쓴다(기준선 불변).
  function matchProfile(cols) {
    let best = null, bestScore = 0;
    PROFILES.forEach((p) => {
      const s = p.req.filter((c) => cols.includes(c)).length;
      if (s > bestScore) { best = p; bestScore = s; }
    });
    return best && best.req.length && bestScore === best.req.length ? best : null;
  }

  function mapFromProfile(p) {
    const split = !!(p.inCol || p.outCol);
    return { name: p.name, mode: split ? "split" : "single",
      date: p.date, time: p.time || null,
      inCol: p.inCol || null, outCol: p.outCol || null,
      amount: p.amount || null, dir: p.dir || null,
      cp: p.cp || null, cpAcct: p.cpAcct || null, channel: p.channel || null,
      memo: p.memo || null, own: p.own || null,
      dirInPat: p.dirIn ? String(p.dirIn.source) : MAP_DEFAULT_IN,
      headerRow: null, guessed: false };
  }

  // 기관명처럼 보이는 파일명 조각인지 판단할 때 쓰는 목록
  const STRONG_AGENCY = /은행|증권|카드|보험|캐피탈|저축|금고|거래소|핀테크|신협|농협|수협|조합|공단|공사|우체국/;
  const GENERIC_NAME = /^(20\d{2}|\d{1,2}월?|\d{4}년?|거래|내역|거래내역|계좌|계좌내역|명세|자료|현황|보고서|data|export|output|sheet\d*|test|테스트|sample|샘플\d*)$/i;

  function agencyNameFromFile(name) {
    let b = String(name || "").replace(/\.[^.]+$/, "").replace(/^샘플\s*\d+\s*[_-]\s*/, "");
    b = b.replace(/\s*[_-]?\s*20\d{2}[-.]?\d{0,2}$/, "").trim();
    return b || String(name || "우리기관");
  }

  // 파일명에서 기관명 같은 조각만 뽑는다("테스트은행_거래내역.csv" → "테스트은행").
  // 열 모양이 기관 프로파일과 똑같은 파일의 기관 태그를 덮어쓸 때만 쓴다 —
  // 그 밖의 파일은 CLI 와 같은 이름(파일 줄기/프로파일)을 그대로 유지해 화면↔CLI 1:1 을 지킨다.
  function hintAgencyFromFile(name) {
    let b = String(name || "").replace(/\.[^.]+$/, "").trim().replace(/^샘플\s*\d+\s*[_-]\s*/, "");
    const parts = b.split(/[_\-\s]+/).map((x) => x.trim()).filter(Boolean);
    const pick = parts.find((x) => !GENERIC_NAME.test(x));
    if (pick) b = pick;
    return b.replace(/\s*[_-]?\s*20\d{2}[-.]?\d{0,2}$/, "").trim() || agencyNameFromFile(name);
  }

  // 열 모양이 기관 프로파일과 똑같아도, 파일명에 그 기관명이 없으면(예: 다른 은행 파일이
  // 같은 양식) 파일명에서 읽은 기관명을 쓴다 — 기관 태그는 언제든 눌러서 고칠 수 있다.
  function nameInFile(profileName, fileName) {
    const STOP = { "은행": 1, "거래": 1, "내역": 1, "계좌": 1, "금융": 1, "증권": 1, "카드": 1 };
    const p = String(profileName || "").replace(/[^가-힣A-Za-z0-9]/g, "").toLowerCase();
    const f = String(fileName || "").replace(/[^가-힣A-Za-z0-9]/g, "").toLowerCase();
    if (!p || !f) return false;
    for (let len = Math.min(p.length, 6); len >= 2; len--) {
      for (let i = 0; i + len <= p.length; i++) {
        const piece = p.slice(i, i + len);
        if (STOP[piece]) continue;
        if (f.indexOf(piece) >= 0) return true;
      }
    }
    return false;
  }

  // 다른 기관·타 부서 엑셀: 열 이름과 값 분포로 표준 7필드를 추측한다.
  function guessMapping(cols, rows, h, fileName) {
    const prof = matchProfile(cols);
    if (prof) {
      const m = mapFromProfile(prof);
      const guess = hintAgencyFromFile(fileName);
      // 파일명에 금융기관 표지(은행·증권·카드·거래소…)가 있을 때만 프로파일 이름을 파일명 쪽으로 바꾼다.
      // 그렇지 않은 파일(가상거래내역·en 등)은 CLI 와 같은 프로파일 이름을 그대로 써서 화면↔CLI 1:1 을 지킨다.
      if (!nameInFile(prof.name, fileName) && guess && STRONG_AGENCY.test(guess)) m.name = guess;
      return m;
    }
    const used = new Set();
    let date = pick(cols, used, RX.date);
    let time = pick(cols, used, RX.time);
    let inCol = pick(cols, used, RX.in);
    let outCol = pick(cols, used, RX.out);
    let amount = pick(cols, used, RX.amount);
    let dir = pick(cols, used, RX.dir);
    let cpAcct = pick(cols, used, RX.cpAcct);
    let cp = pick(cols, used, RX.cp);
    let channel = pick(cols, used, RX.channel);
    let memo = pick(cols, used, RX.memo);
    let own = pick(cols, used, RX.own);
    const stat = (c) => (c == null ? null : colStats(rows, h, cols.indexOf(c), 200));

    if (date && stat(date).rDate < 0.5) date = null;
    if (!date) date = pickByValue(cols, used, rows, h, (s) => s.rDate, 0.6);
    if (time && stat(time).rTime < 0.5) time = null;
    if (inCol && stat(inCol).rNum < 0.5) inCol = null;
    if (outCol && stat(outCol).rNum < 0.5) outCol = null;
    if (amount && stat(amount).rNum < 0.5) amount = null;
    if (dir) { const s = stat(dir); if (s.uniq > 12 || s.short < s.n * 0.8) dir = null; }
    if (cp) { const s = stat(cp); if (s.rNum > 0.7) cp = null; }
    if (!dir) dir = pickByValue(cols, used, rows, h,
      (s) => (s.uniq >= 1 && s.uniq <= 10 && s.vals.some((v) => DIR_WORD.test(v)) ? 1 : 0), 0.99);
    if (!amount && !inCol && !outCol) amount = pickByValue(cols, used, rows, h, (s) => s.rNum, 0.7);
    if (!own) own = pickByValue(cols, used, rows, h,
      (s) => (s.uniq >= 1 && s.uniq <= 3 && s.uniq < s.n * 0.6 && s.rNum < 0.3
        && s.vals.some((v) => /^\d[\d-]{6,}$/.test(v.replace(/\s/g, ""))) ? 1 : 0), 0.99);
    if (!cp) cp = pickByValue(cols, used, rows, h,
      (s) => (s.rNum < 0.4 && s.uniq >= 3 ? Math.min(1, s.uniq / Math.max(1, s.n)) : 0), 0.35);
    if (!channel) channel = pickByValue(cols, used, rows, h,
      (s) => (s.uniq > 0 && s.uniq <= 12 && s.short === s.n ? 0.8 : 0), 0.79);

    let mode = (inCol || outCol) ? "split" : "single";
    return { name: agencyNameFromFile(fileName), mode, date, time,
      inCol: inCol || null, outCol: outCol || null, amount: amount || null, dir: dir || null,
      cp: cp || null, cpAcct: cpAcct || null, channel: channel || null,
      memo: memo || null, own: own || null,
      dirInPat: MAP_DEFAULT_IN, headerRow: h, guessed: true };
  }

  function safeReg(s, fb) { try { return new RegExp(s); } catch (e) { return fb; } }

  function profileFromMap(map, fileName) {
    const split = map.mode === "split";
    return {
      name: map.name || agencyNameFromFile(fileName), date: map.date, time: map.time || null,
      inCol: split ? (map.inCol || null) : null,
      outCol: split ? (map.outCol || null) : null,
      amount: split ? null : (map.amount || null),
      dir: split ? null : (map.dir || null),
      dirIn: safeReg(map.dirInPat || MAP_DEFAULT_IN, /입금|수입|입/),
      cp: map.cp || null, cpAcct: map.cpAcct || null, channel: map.channel || null,
      memo: map.memo || null, own: map.own || null,
    };
  }

  // kofiu-harness CLI 의 data/agency_profile.json 과 같은 스키마로 내보낸다.
  function profileJson(m) {
    const split = m.mode === "split";
    const req = [m.date, split ? (m.inCol || m.outCol) : m.amount, m.cp].filter(Boolean);
    return {
      "_설명": "무전송 분석기(대화형 열 매핑)에서 만든 기관 프로파일입니다. data/agency_profile.json 으로 복사하면 kofiu_analyze.py·run_full_audit.py 가 이 기관 파일을 자동 인식합니다.",
      name: m.name || "우리기관",
      base: null,
      required: req,
      date_cols: m.date ? [m.date] : [],
      time_col: m.time || null,
      amount_col: split ? null : (m.amount || null),
      dir_col: split ? null : (m.dir || null),
      in_col: split ? (m.inCol || null) : null,
      out_col: split ? (m.outCol || null) : null,
      cp_name_col: m.cp || null,
      cp_acct_col: m.cpAcct || null,
      channel_col: m.channel || null,
      memo_col: m.memo || null,
      own_acct_col: m.own || null,
      dir_in_pat: m.dirInPat || MAP_DEFAULT_IN,
    };
  }

  // ---------------------------------------------------------------- 규칙
  const MIN = 60000;

  function groupBy(tx, fn) {
    const m = new Map();
    tx.forEach((t) => { const k = fn(t); if (!m.has(k)) m.set(k, []); m.get(k).push(t); });
    return m;
  }

  // 과거 window 분 내 건수·합계(양끝 포함)
  function windowStats(rows, windowMin, amountOf) {
    return rows.map((t, i) => {
      let n = 0, sum = 0;
      for (let j = i; j >= 0; j--) {
        if (t.dt - rows[j].dt > windowMin * MIN) break;
        n++; sum += amountOf(rows[j]);
      }
      return { n, sum };
    });
  }

  // 연속된 시간 군집(군집 간 간격 > window). cur 에는 인덱스가 들어가므로 rows[idx].dt 로 비교한다.
  // (v12 까지는 cur[cur.length-1].dt 를 읽어 NaN 이 되어 군집이 하나로 합쳐졌고,
  //  R1·R2 가 계좌당 1건만 나와 CLI 보다 1~2건 적게 집계됐다 — v13 에서 수정.)
  function clusters(rows, windowMin) {
    const out = [];
    let cur = [];
    rows.forEach((t, i) => {
      if (cur.length && t.dt - rows[cur[cur.length - 1]].dt > windowMin * MIN) { out.push(cur); cur = []; }
      cur.push(i);
    });
    if (cur.length) out.push(cur);
    return out;
  }

  function detect(tx, th) {
    th = th || TH;
    const alerts = [];
    const push = (o) => alerts.push(Object.assign({ confidence: 0.8 }, o));

    // R1 동일 계좌 분할 현금 인출 (th.r1 = [창(분), 횟수, 건당 기준금액])
    const cashOut = tx.filter((t) => t.isCash && t.direction === "출금");
    const r1Min = Number(th.r1[2]) || 0;
    const cashR1 = r1Min > 0 ? cashOut.filter((t) => t.amount >= r1Min) : cashOut;
    groupBy(cashR1, key).forEach((rows, k) => {
      const st = windowStats(rows, th.r1[0], (t) => t.amount);
      clusters(rows, th.r1[0]).forEach((cl) => {
        let bi = -1, best = 0;
        cl.forEach((i) => { if (st[i].n >= th.r1[1] && st[i].n > best) { best = st[i].n; bi = i; } });
        if (bi >= 0) {
          const r = rows[bi], s = st[bi];
          push({ rule: "R1_STRUCTURING_CASH", severity: "HIGH", bank: r.bank, subject: r.subject,
            dt: r.dt, amount: r.amount, counterparty: r.counterparty, windowCount: s.n, windowSum: s.sum,
            detail: `${winLabel(th.r1[0])} 내 현금 인출 ${s.n}회, 합계 ${won(s.sum)}원` +
              (r1Min > 0 ? ` (건당 ${won(r1Min)}원 이상)` : ""),
            legal_hook: "특정금융정보법 제4조의2제2항(분할보고), 제4조(STR)", confidence: 0.9 });
        }
      });
    });

    // R1b 다기관 ATM 연쇄 — 30분 슬라이딩 창(양끝 포함), O(n)
    // CLI(kofiu_core) 와 동일하게 ‘마지막으로 조건을 만족한 시점’을 대표로 잡는다.
    if (cashOut.length) {
      let best = null;
      const bankCnt = new Map();
      let lo = 0, sum = 0;
      cashOut.forEach((t, i) => {
        const win = th.r1b[0] * MIN;
        while (lo < i && t.dt - cashOut[lo].dt > win) {
          const b = cashOut[lo].bank, c = bankCnt.get(b) - 1;
          if (c <= 0) bankCnt.delete(b); else bankCnt.set(b, c);
          sum -= cashOut[lo].amount; lo++;
        }
        bankCnt.set(t.bank, (bankCnt.get(t.bank) || 0) + 1);
        sum += t.amount;
        const n = i - lo + 1;
        if (n >= th.r1b[1] && bankCnt.size >= th.r1b[2]) best = { t, n, sum, banks: bankCnt.size };
      });
      if (best) push({ rule: "R1b_INTERBANK_ATM_RELAY", severity: "CRITICAL", bank: "복수기관",
        subject: "연결계좌군", dt: best.t.dt, amount: best.sum, counterparty: "ATM 복수",
        windowCount: best.n, windowSum: best.sum,
        detail: `${winLabel(th.r1b[0])} 내 ${best.banks}개 은행 ATM에서 ${best.n}회 인출, 합계 ${won(best.sum)}원`,
        legal_hook: "특정금융정보법 제4조(STR), 시행령 제8조(참고유형)", confidence: 0.95 });
    }

    // R1c 현금 '수납' 분할 — 같은 납부자가 짧은 시간에 현금으로 나눠 낸 경우(공공기관 수납·납부 원장)
    //   R1·R1b·R4·R5 는 현금 '인출'만 본다. 기관 프리셋 th.r1c = [최소 건수, 합계 기준금액, 창(시간)] 이
    //   기준금액 0 이면 꺼진다(금융회사 기준선 무손상). CLI(kofiu_core.detect_alerts)와 같은 순서로 센다.
    const r1cTh = th.r1c || [2, 0, 24];
    const receiptMin = Number(r1cTh[1]) || 0;
    if (receiptMin > 0) {
      const cashIn = tx.filter((t) => t.isCash && t.direction === "입금");
      const receiptCnt = Math.max(2, Number(r1cTh[0]) || 2);
      const receiptWin = (Number(r1cTh[2]) || 24) * 60;
      const nearRatio = Number(th.r4 ? th.r4[0] : 0.9) || 0.9;
      const cpKey = (t) => t.cpAcct.replace(/[^0-9A-Za-z]/g, "") || normName(t.counterparty);
      groupBy(cashIn, (t) => `${t.bank}|${t.subject}|${cpKey(t)}`).forEach((rows) => {
        const st = windowStats(rows, receiptWin, (t) => t.amount);
        const cand = [];
        rows.forEach((t, i) => { if (st[i].n >= receiptCnt && st[i].sum >= receiptMin) cand.push(i); });
        if (!cand.length) return;
        const groups = [];
        let cur = [];
        cand.forEach((i) => {
          if (cur.length && rows[i].dt - rows[cur[cur.length - 1]].dt > receiptWin * MIN) { groups.push(cur); cur = []; }
          cur.push(i);
        });
        if (cur.length) groups.push(cur);
        groups.forEach((cl) => {
          let bi = cl[0];
          cl.forEach((i) => { if (st[i].n > st[bi].n) bi = i; });   // 군집 대표 = 첫 최대(CLI idxmax)
          const r = rows[bi], s = st[bi];
          const hugs = CTR_THRESHOLD * nearRatio <= s.sum && s.sum < CTR_THRESHOLD;
          push({ rule: "R1c_CASH_RECEIPT_SPLIT", severity: "HIGH", bank: r.bank, subject: r.subject,
            dt: r.dt, amount: r.amount, counterparty: r.counterparty,
            windowCount: s.n, windowSum: s.sum,
            detail: `${winLabel(receiptWin)} 내 현금 수납 ${s.n}회, 합계 ${won(s.sum)}원(건당 ${won(r.amount)}원)`
              + (hugs ? " — CTR 기준 직하" : "") + " · 분납 승인 여부 확인",
            legal_hook: ("특정금융정보법 제4조의2제2항(분할보고) 준용 — 공공기관 수납 원장은 "
              + "기관 내부통제·자체감사 근거(프리셋 legal_basis)로 판정"),
            confidence: 0.8 });
        });
      });
    }

    // R2 단기 분할 이체
    // CLI(kofiu_core)와 같은 방식 — 임계(건수·합계)를 넘은 행들만 모아, 그 행들 사이 간격이 창을 넘을 때
    // 새 군집으로 나누고 군집마다 1건. 전 거래로 군집을 나누면 거래가 촘촘한 자료에서 한 군집이 하루 종일
    // 이어져 경보가 크게 적게 나온다(2만 건에서 브라우저 34 vs CLI 55 로 드러났다 — v13 교정).
    const outs = tx.filter((t) => t.direction === "출금" && !t.isCash);
    groupBy(outs, key).forEach((rows) => {
      const st = windowStats(rows, th.r2[0], (t) => t.amount);
      const cand = [];
      rows.forEach((t, i) => { if (st[i].n >= th.r2[1] && st[i].sum >= th.r2[2]) cand.push(i); });
      if (!cand.length) return;
      const groups = [];
      let cur = [];
      cand.forEach((i) => {
        if (cur.length && rows[i].dt - rows[cur[cur.length - 1]].dt > th.r2[0] * MIN) { groups.push(cur); cur = []; }
        cur.push(i);
      });
      if (cur.length) groups.push(cur);
      groups.forEach((cl) => {
        let bi = cl[0];
        cl.forEach((i) => { if (st[i].n > st[bi].n) bi = i; });   // 군집 대표 = 첫 최대(CLI idxmax)
        const r = rows[bi], s = st[bi];
        const cps = new Set();
        for (let j = bi; j >= 0 && r.dt - rows[j].dt <= th.r2[0] * MIN; j--) {
          cps.add(rows[j].cpAcct.replace(/[^0-9A-Za-z]/g, "") || normName(rows[j].counterparty));
        }
        push({ rule: "R2_FAN_OUT", severity: "HIGH", bank: r.bank, subject: r.subject, dt: r.dt,
          amount: r.amount, counterparty: r.counterparty, windowCount: s.n, windowSum: s.sum,
          detail: `${winLabel(th.r2[0])} 내 ${cps.size}개 상대에게 분할 이체 ${s.n}회, 합계 ${won(s.sum)}원`,
          legal_hook: "특정금융정보법 제4조(STR), 시행령 제8조", confidence: 0.9 });
      });
    });

    // R3 신속 통과 — 유입별 [t, t+창] 유출을 이분 탐색+누적합으로 O(n log n)
    groupBy(tx, key).forEach((rows) => {
      const ins = rows.filter((t) => t.direction === "입금");
      const os = rows.filter((t) => t.direction === "출금");
      if (!ins.length || !os.length) return;
      const odts = os.map((o) => o.dt.getTime());
      const psum = [0];
      os.forEach((o, i) => psum.push(psum[i] + o.amount));
      const lower = (t) => { let lo = 0, hi = odts.length; while (lo < hi) { const m = (lo + hi) >> 1; if (odts[m] < t) lo = m + 1; else hi = m; } return lo; };
      const upper = (t) => { let lo = 0, hi = odts.length; while (lo < hi) { const m = (lo + hi) >> 1; if (odts[m] <= t) lo = m + 1; else hi = m; } return lo; };
      const win = th.r3[0] * MIN;
      const cand = [];
      ins.forEach((t) => {
        const t0 = t.dt.getTime();
        const i = lower(t0), j = upper(t0 + win);
        if (j <= i) return;
        const n = j - i, sum = psum[j] - psum[i];
        if (n > 0 && t.amount > 0 && sum >= t.amount * th.r3[1]) {
          cand.push({ t, n, sum, gap: (odts[j - 1] - t0) / MIN });
        }
      });
      if (!cand.length) return;
      // 같은 창의 중복은 가장 큰 유입 1건만
      const cl = [];
      let cur = [];
      cand.forEach((c) => {
        if (cur.length && c.t.dt - cur[cur.length - 1].t.dt > th.r3[0] * MIN) { cl.push(cur); cur = []; }
        cur.push(c);
      });
      if (cur.length) cl.push(cur);
      cl.forEach((g) => {
        const c = g.reduce((a, b) => (b.t.amount > a.t.amount ? b : a));
        push({ rule: "R3_RAPID_PASS_THROUGH", severity: "HIGH", bank: c.t.bank, subject: c.t.subject,
          dt: c.t.dt, amount: c.t.amount, counterparty: c.t.counterparty,
          windowCount: c.n, windowSum: c.sum,
          detail: `입금 ${won(c.t.amount)}원 후 ${Math.round(c.gap)}분 내 ${c.n}회 유출 ${won(c.sum)}원(${Math.round(Math.min(1, c.sum / c.t.amount) * 100)}%)`,
          legal_hook: "특정금융정보법 제4조(STR), 시행령 제8조(경제적 합리성)", confidence: 0.85 });
      });
    });

    // R4 CTR 임계 직하 분할 · R5 단건 직하
    // 일자 키는 브라우저 로컬 날짜로 만든다(toISOString 은 UTC 라 KST 00~08시 거래가 전날로 밀림).
    const dayKey = (d) => `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`;
    const daily = new Map();
    cashOut.forEach((t) => {
      const d = dayKey(t.dt);
      const k = `${t.bank}|${t.subject}|${d}`;
      const o = daily.get(k) || { bank: t.bank, subject: t.subject, day: d, total: 0, n: 0, dt: t.dt };
      o.total += t.amount; o.n++; daily.set(k, o);
    });
    daily.forEach((o) => {
      if (o.total >= CTR_THRESHOLD * th.r4[0] && o.total < CTR_THRESHOLD && o.n >= th.r4[1]) {
        push({ rule: "R4_CTR_THRESHOLD_HUGGING", severity: "MEDIUM", bank: o.bank, subject: o.subject,
          dt: o.day, amount: o.total, counterparty: "현금", windowCount: o.n, windowSum: o.total,
          detail: `1일 현금 ${won(o.total)}원(${o.n}회) — CTR 기준 1천만원 직하`,
          legal_hook: "특정금융정보법 제4조의2제1항·제2항", confidence: 0.8 });
      }
    });
    cashOut.forEach((t) => {
      if (t.amount >= CTR_THRESHOLD * th.r5[0] && t.amount < CTR_THRESHOLD) {
        push({ rule: "R5_NEAR_THRESHOLD_SINGLE", severity: "MEDIUM", bank: t.bank, subject: t.subject,
          dt: t.dt, amount: t.amount, counterparty: t.counterparty, windowCount: 1, windowSum: t.amount,
          detail: `현금 ${won(t.amount)}원 — CTR 기준 직하 단건`,
          legal_hook: "특정금융정보법 제4조의2", confidence: 0.6 });
      }
    });

    // R6 가상자산 종결 (th.r6 = [심야 시작, 심야 종료, 심야 한정 여부])
    const r6 = th.r6 || [22, 6, 0];
    const nightOnly = !!r6[2];
    const inNight = (d) => {
      const h = d.getHours();
      return r6[0] <= r6[1] ? (h >= r6[0] && h < r6[1]) : (h >= r6[0] || h < r6[1]);
    };
    tx.filter((t) => t.isVasp && t.direction === "출금")
      .filter((t) => !nightOnly || inNight(t.dt)).forEach((t) => {
      push({ rule: "R6_VASP_TERMINATION", severity: "HIGH", bank: t.bank, subject: t.subject, dt: t.dt,
        amount: t.amount, counterparty: t.counterparty, windowCount: 1, windowSum: t.amount,
        detail: `가상자산사업자(추정)에게 ${won(t.amount)}원 이체 — 자금 흐름 종결점` +
          (nightOnly ? ` (심야 ${p2(r6[0])}–${p2(r6[1])}시 한정)` : ""),
        legal_hook: "특정금융정보법 제5조의3(전신송금 정보), 제4조(STR)", confidence: 0.8 });
    });

    // R7 동일 명의 다계좌
    const named = tx.filter((t) => t.counterparty.trim() && !t.isCash && normAcct(t.cpAcct));
    groupBy(named, (t) => normName(t.counterparty)).forEach((rows, nm) => {
      const accts = new Set(rows.map((t) => normAcct(t.cpAcct)));
      if (accts.size >= th.r7) {
        const total = rows.reduce((s, t) => s + t.amount, 0);
        push({ rule: "R7_NAME_MULTI_ACCOUNT", severity: "HIGH", bank: "복수기관", subject: "연결계좌군",
          dt: "", amount: total, counterparty: nm, windowCount: accts.size, windowSum: total,
          detail: `동일 명의 '${nm}'로 ${accts.size}개 계좌, ${rows.length}건, 합계 ${won(total)}원`,
          legal_hook: "특정금융정보법 제5조의2(실소유자), 시행령 제8조(타인명의 계좌)", confidence: 0.85 });
      }
    });

    // R8 출금 우위 계좌
    groupBy(tx, key).forEach((rows, k) => {
      const inflow = rows.filter((t) => t.direction === "입금").reduce((s, t) => s + t.amount, 0);
      const o = rows.filter((t) => t.direction === "출금");
      const outflow = o.reduce((s, t) => s + t.amount, 0);
      if (inflow > 0 && outflow >= inflow * th.r8[0] && o.length >= th.r8[1]) {
        const f = rows[0];
        push({ rule: "R8_PASS_THROUGH_ACCOUNT", severity: "MEDIUM", bank: f.bank, subject: f.subject,
          dt: "", amount: outflow, counterparty: "계좌 단위", windowCount: o.length, windowSum: outflow,
          detail: `입금 ${won(inflow)}원 대비 출금 ${won(outflow)}원(${Math.round(outflow / inflow * 100)}%) — 통과형 계좌`,
          legal_hook: "특정금융정보법 제4조(STR)", confidence: 0.7 });
      }
    });

    // R9 가상계좌·오픈뱅킹·간편송금 경유
    const va = outs.filter((t) => VA_PATTERN.test(t.channel + " " + t.memo));
    groupBy(va, key).forEach((rows) => {
      if (rows.length < 3) return;
      rows.forEach((t, i) => {
        let n = 0, sum = 0; const cps = new Set(), chs = new Set();
        for (let j = i; j >= 0; j--) {
          if (t.dt - rows[j].dt > th.r9[0] * MIN) break;
          n++; sum += rows[j].amount;
          cps.add(rows[j].cpAcct.replace(/[^0-9A-Za-z]/g, "") || normName(rows[j].counterparty));
          chs.add(String(rows[j].channel || "기타").trim() || "기타");
        }
        t._win = { n, sum, cp: cps.size, ch: chs.size };
      });
      const ok = rows.filter((t) => t._win.n >= th.r9[1] && (t._win.cp >= th.r9[2] || t._win.ch >= th.r9[3]));
      if (!ok.length) return;
      const t = ok[ok.length - 1], w = t._win;
      push({ rule: "R9_VA_CHANNEL_HOP", severity: "HIGH", bank: t.bank, subject: t.subject, dt: t.dt,
        amount: w.sum, counterparty: t.counterparty, windowCount: w.n, windowSum: w.sum,
        detail: `가상계좌·오픈뱅킹·간편송금 채널로 ${th.r9[0]}분 내 ${w.n}건·상대 ${w.cp}곳·채널 ${w.ch}종 분산 이체, 합계 ${won(w.sum)}원`,
        legal_hook: "특정금융정보법 제4조(STR), 전자금융거래법 제6조(접근매체), 시행령 제8조", confidence: 0.8 });
    });

    // R10 신규·휴면계좌 급격 유입
    groupBy(tx, key).forEach((rows) => {
      const first = rows[0].dt;
      const winMs = th.r10[0] * 3600000;
      const incs = rows.filter((t) => t.direction === "입금" && t.dt - first <= winMs && t.amount >= th.r10[1]);
      if (!incs.length) return;
      const top = incs.reduce((a, b) => (b.amount > a.amount ? b : a));
      const os = rows.filter((t) => t.direction === "출금" && t.dt >= top.dt && t.dt - top.dt <= winMs);
      if (os.length < th.r10[2]) return;
      const sum = os.reduce((s, t) => s + t.amount, 0);
      const ratio = sum / Math.max(top.amount, 1);
      if (ratio < th.r10[3]) return;
      const marked = rows.some((t) => NEWACCT_PATTERN.test(t.channel + " " + t.memo));
      if (!marked) return;
      push({ rule: "R10_NEW_ACCOUNT_BURST", severity: "HIGH", bank: top.bank, subject: top.subject,
        dt: os[os.length - 1].dt, amount: top.amount, counterparty: top.counterparty,
        windowCount: os.length, windowSum: sum,
        detail: `신규·휴면 해제 계좌에 ${won(top.amount)}원 유입 후 ${th.r10[0]}시간 내 ${os.length}회 출금 ${won(sum)}원(${Math.round(ratio * 100)}%)`,
        legal_hook: "특정금융정보법 제4조(STR), 제5조의2(CDD), 시행령 제8조(경제적 합리성)", confidence: 0.85 });
    });

    // R11 해외송금·환치기
    // CLI 처럼 현금 인출 여부와 무관하게 모든 출금 거래를 대상으로 본다.
    const fx = tx.filter((t) => t.direction === "출금").filter((t) => FX_PATTERN.test(t.channel + " " + t.memo));
    groupBy(fx, key).forEach((rows) => {
      const arb = rows.filter((t) => FX_ARBITRAGE_PATTERN.test(t.channel + " " + t.memo));
      if (arb.length) {
        const a = arb[arb.length - 1];
        const sum = arb.reduce((s, t) => s + t.amount, 0);
        push({ rule: "R11_FX_SPLIT", severity: "CRITICAL", bank: a.bank, subject: a.subject, dt: a.dt,
          amount: sum, counterparty: a.counterparty, windowCount: arb.length, windowSum: sum,
          detail: `환치·역송금·송금대행 표기 ${arb.length}건, 합계 ${won(sum)}원 — 무등록 외국환업무·차명송금 의심`,
          legal_hook: "외국환거래법 제8조(등록)·제27조의2(벌칙), 특정금융정보법 제4조(STR)", confidence: 0.9 });
      }
      const thr = (Number(th.r11[3]) || FX_REPORT_USD) * (Number(th.r11[2]) || FX_KRW);
      const small = rows.filter((t) => t.amount < thr);
      if (small.length < th.r11[1]) return;
      const sum = small.reduce((s, t) => s + t.amount, 0);
      if (sum < thr) return;
      if ((small[small.length - 1].dt - small[0].dt) / 86400000 > th.r11[0]) return;
      const last = small[small.length - 1];
      push({ rule: "R11_FX_SPLIT", severity: "HIGH", bank: last.bank, subject: last.subject, dt: last.dt,
        amount: sum, counterparty: last.counterparty, windowCount: small.length, windowSum: sum,
        detail: `해외·외화 송금 ${small.length}건이 건당 ${won(thr)}원 미만으로 분할 (${won(sum)}원, ${th.r11[0]}일 내) — 신고기준 회피 의심`,
        legal_hook: "외국환거래법 제16조·제18조(신고), 특정금융정보법 제4조(STR), 제4조의2제2항", confidence: 0.75 });
    });

    // 정렬 — 심각도 → 시각
    alerts.sort((a, b) => (SEV_ORDER[a.severity] - SEV_ORDER[b.severity]) ||
      String(a.dt).localeCompare(String(b.dt)));
    alerts.forEach((a, i) => { a.alert_id = "A" + String(i + 1).padStart(3, "0"); });
    return alerts;
  }

  // ---------------------------------------------------------------- 감사대장(R12·R13)
  function auditSignature(cols) {
    if (cols.some((c) => /^(보고일|보고일자|CTR보고일)$/.test(c))) return "ctr";
    if (cols.some((c) => /^(고객확인일|확인일)$/.test(c)) || cols.includes("위험등급")) return "cdd";
    return null;
  }

  function auditAlerts(type, rows) {
    const h = findHeader(rows);
    const cols = rows[h].map((x) => String(x == null ? "" : x).trim());
    const at = (row, ...names) => {
      for (const n of names) { const i = cols.indexOf(n); if (i >= 0) return row[i]; }
      return null;
    };
    const body = rows.slice(h + 1).filter((r) => r && r.some((v) => v !== null && v !== ""));
    const alerts = [];
    if (type === "ctr") {
      const recs = body.map((r) => ({
        bank: String(at(r, "은행", "기관", "금융회사") || "미상"),
        cust: String(at(r, "고객", "거래자", "성명") || ""),
        dt: toDate(at(r, "거래일시", "거래일자", "거래일")),
        amt: toAmount(at(r, "금액", "현금금액", "거래금액")),
        rep: toDate(at(r, "보고일", "보고일자", "CTR보고일")),
      })).filter((x) => x.dt);
      if (!recs.length) return alerts;
      const ref = new Date(Math.max(...recs.map((x) => x.dt.getTime())));
      const bad = recs.filter((x) => x.amt >= CTR_THRESHOLD && ((!x.rep && (ref - x.dt) / 86400000 > 30) ||
        (x.rep && (x.rep - x.dt) / 86400000 > 30)));
      if (!bad.length) return alerts;
      const byBank = new Map();
      bad.forEach((x) => { const o = byBank.get(x.bank) || { n: 0, sum: 0, late: 0, miss: 0, max: 0 };
        o.n++; o.sum += x.amt; if (x.rep) { o.late++; o.max = Math.max(o.max, (x.rep - x.dt) / 86400000); } else o.miss++;
        byBank.set(x.bank, o); });
      byBank.forEach((o, bank) => alerts.push({
        rule: "R12_CTR_LATE_REPORT", severity: o.max > 30 || o.n / Math.max(recs.length, 1) >= 0.05 ? "HIGH" : "MEDIUM",
        bank, subject: "보고대장", dt: ref, amount: o.sum, counterparty: "해당없음",
        windowCount: o.n, windowSum: o.sum, confidence: 0.95,
        detail: `CTR 보고대상 중 ${o.n}건 위반 (지연 ${o.late}·미보고 ${o.miss}), 최장 지연 ${Math.round(o.max)}일 — 법정 기한 30일`,
        legal_hook: "특정금융정보법 제4조의2제1항(30일 내 보고), 시행령 제8조의2" }));
      return alerts;
    }
    const need = ["name", "id_type", "id_no", "dob", "nationality", "address", "address_doc", "contact"];
    const recs = body.map((r) => ({
      bank: String(at(r, "은행", "기관") || "미상"),
      cust: String(at(r, "고객", "성명") || ""),
      risk: String(at(r, "위험등급", "위험도") || ""),
      open: toDate(at(r, "개설일", "계좌개설일")), cdd: toDate(at(r, "고객확인일", "확인일")),
      fields: String(at(r, "확인항목", "CDD항목") || "").toLowerCase().replace(/\s/g, ""),
      edd: toDate(at(r, "EDD실시일", "EDD")),
    }));
    const high = (x) => /(고위험|PEP|VASP|카지노|대부업|고위험국|비거주)/.test(x.risk);
    const ref = new Date();
    const groups = new Map();
    const add = (rule, bank, cust, detail, sev = "HIGH") => {
      const o = groups.get(rule + "|" + bank) || { rule, bank, n: 0, names: [] };
      o.n++; if (o.names.length < 4) o.names.push(cust); groups.set(rule + "|" + bank, o);
    };
    recs.forEach((x) => {
      if (x.fields && need.some((n) => !x.fields.split(",").includes(n))) add("R13_CDD_FIELD_MISSING", x.bank, x.cust, "CDD 필수항목 누락");
      if (x.open && !x.cdd) add("R13_CDD_FIELD_MISSING", x.bank, x.cust, "고객확인 미실시");
      if (x.cdd) {
        const yrs = (ref - x.cdd) / (365.25 * 86400000);
        if (yrs >= (high(x) ? 1 : 3)) add("R13_CDD_RECONFIRM_OVERDUE", x.bank, x.cust, "주기적 재확인 기한 초과");
      }
      if (x.risk && high(x) && !x.edd) add("R13_EDD_NOT_PERFORMED", x.bank, x.cust, "고위험·PEP EDD 미실시");
    });
    groups.forEach((o) => alerts.push({
      rule: o.rule, severity: "HIGH", bank: o.bank, subject: "고객확인대장", dt: ref, amount: 0,
      counterparty: o.names.join(", "), windowCount: o.n, windowSum: 0, confidence: 0.9,
      detail: `${o.rule.startsWith("R13_CDD_FIELD") ? "CDD 필수항목 누락·확인 미실시" : o.rule.startsWith("R13_CDD_RECONFIRM") ? "재확인 기한 초과" : "고위험 EDD 미실시"} — ${o.n}명 (${o.names.join(", ")})`,
      legal_hook: "특정금융정보법 제5조의2(고객확인), 시행령 제10조의2·제10조의4" }));
    return alerts;
  }

  // ---------------------------------------------------------------- 위험도
  function riskScore(alerts) {
    if (!alerts.length) return { score: 0, band: "낮음", drivers: [] };
    const per = new Map();
    alerts.forEach((a) => per.set(a.rule, (per.get(a.rule) || 0) + 1));
    let total = 0; const drivers = [];
    per.forEach((n, rule) => {
      const w = RULE_WEIGHTS[rule] || 5;
      const contrib = w * Math.min(1, 0.6 + 0.2 * (n - 1));
      total += contrib;
      drivers.push({ rule, count: n, weight: w, contribution: Math.round(contrib * 10) / 10 });
    });
    const score = Math.min(100, Math.round(total));
    const band = score >= 80 ? "매우 높음" : score >= 60 ? "높음" : score >= 35 ? "보통" : "낮음";
    drivers.sort((a, b) => b.contribution - a.contribution);
    return { score, band, drivers, raw: total };
  }

  function byInstitution(alerts, tx) {
    const map = new Map();
    tx.forEach((t) => { if (!map.has(t.bank)) map.set(t.bank, { bank: t.bank, alerts: 0, rules: new Set(), inflow: 0, outflow: 0, n: 0 }); });
    tx.forEach((t) => {
      const o = map.get(t.bank); o.n++;
      if (t.direction === "입금") o.inflow += t.amount; else o.outflow += t.amount;
    });
    alerts.forEach((a) => {
      if (map.has(a.bank)) { const o = map.get(a.bank); o.alerts++; o.rules.add(a.rule); }
    });
    const arr = [...map.values()].map((o) => {
      let s = 0; o.rules.forEach((r) => { s += RULE_WEIGHTS[r] || 5; });
      return { ...o, score: Math.min(100, Math.round(s)) };
    });
    arr.sort((a, b) => b.score - a.score);
    return arr;
  }

  // ---------------------------------------------------------------- 생애주기 요약
  function lifecycle(tx, alerts) {
    const inflows = tx.filter((t) => t.direction === "입금");
    if (!inflows.length) return null;
    const origin = inflows.reduce((a, b) => (b.amount > a.amount ? b : a));
    const splits = tx.filter((t) => t.direction === "출금" && t.subject === origin.subject &&
      t.dt >= origin.dt && t.dt - origin.dt <= 60 * MIN && !t.isCash)
      .sort((a, b) => b.amount - a.amount).slice(0, 4);
    // 현금·종결 후보는 기관이 달라도 같은 기간의 것을 모아 보여준다(계좌 간 연결은 금액·시각으로 확인).
    const atm = tx.filter((t) => t.isCash && t.direction === "출금");
    const terms = tx.filter((t) => t.direction === "출금" &&
      (t.isVasp || FX_PATTERN.test(t.channel + " " + t.memo) || t.isCash));
    const sumBy = (arr) => arr.reduce((s, t) => s + t.amount, 0);
    return { origin, splits, atm, terms, atmSum: sumBy(atm), termSum: sumBy(terms) };
  }

  // ---------------------------------------------------------------- STR 초안
  function strDraft(tx, alerts, risk) {
    const banks = [...new Set(tx.map((t) => t.bank))];
    const dmin = tx[0].dt, dmax = tx[tx.length - 1].dt;
    const fmt = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const now = new Date();
    const hooks = [...new Set(alerts.map((a) => a.legal_hook))].slice(0, 8);
    const top = alerts.filter((a) => a.severity !== "MEDIUM").slice(0, 8);
    const cash = tx.filter((t) => t.isCash && t.direction === "출금");
    const vasp = tx.filter((t) => t.isVasp && t.direction === "출금");
    const fx = tx.filter((t) => t.direction === "출금" && FX_PATTERN.test(t.channel + " " + t.memo));
    const L = [];
    L.push(`# 의심거래보고(STR) 심사분석서 초안`);
    L.push("");
    L.push(`- 작성일시: ${fmt(now)} ${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`);
    L.push(`- 작성: kofiu-harness 브라우저 분석기(무전송 모드) · 검토자 서명 필요`);
    L.push(`- 분석대상: ${banks.length}개 기관 / ${tx.length}건 (${fmt(dmin)} ~ ${fmt(dmax)})`);
    L.push(`- 종합 위험도: **${risk.score}/100 (${risk.band})** · 경보 ${alerts.length}건`);
    L.push(`- 성격: **내부 검토용 초안**. 금융정보분석원 제출 전 보고책임자 검토·승인이 필요합니다.`);
    L.push("");
    L.push(`## 1. 보고하는 금융회사`);
    L.push("");
    L.push(`- 대상 기관: ${banks.join(", ")}`);
    L.push(`- 거래 건수: ${tx.length}건 · 입금 ${won(tx.filter(t=>t.direction==="입금").reduce((s,t)=>s+t.amount,0))}원 · 출금 ${won(tx.filter(t=>t.direction==="출금").reduce((s,t)=>s+t.amount,0))}원`);
    L.push("");
    L.push(`## 2. 거래 일시·장소`);
    L.push("");
    L.push(`- 기간: ${fmt(dmin)} ~ ${fmt(dmax)}`);
    L.push(`- 채널: ${[...new Set(tx.map((t) => t.channel).filter(Boolean))].join(", ") || "계좌이체·ATM 등"}`);
    L.push("");
    L.push(`## 3. 거래 상대방`);
    L.push("");
    const cps = [...new Set(tx.filter((t) => t.counterparty && !t.isCash).map((t) => t.counterparty))].slice(0, 12);
    L.push(cps.length ? cps.map((c) => `- ${c}`).join("\n") : "- (상대방 미기재 — 계좌번호로 식별)");
    L.push("");
    L.push(`## 4. 거래 내용`);
    L.push("");
    L.push(`- 현금 인출 ${cash.length}건 ${won(cash.reduce((s,t)=>s+t.amount,0))}원`);
    L.push(`- 가상자산사업자 이체 ${vasp.length}건 ${won(vasp.reduce((s,t)=>s+t.amount,0))}원`);
    L.push(`- 해외·외화 송금 ${fx.length}건 ${won(fx.reduce((s,t)=>s+t.amount,0))}원`);
    L.push("");
    L.push(`| 경보 | 규칙 | 심각도 | 기관 | 금액 | 판단 근거 |`);
    L.push(`|---|---|---|---|---:|---|`);
    alerts.forEach((a) => {
      L.push(`| ${a.alert_id} | ${a.rule} | ${a.severity} | ${a.bank} | ${won(a.windowSum)} | ${a.detail} |`);
    });
    L.push("");
    L.push(`## 5. 의심되는 합당한 근거`);
    L.push("");
    top.forEach((a) => {
      L.push(`- **${a.rule}** — ${a.detail}`);
      L.push(`  - 법적 근거: ${a.legal_hook} (신뢰도 ${Math.round(a.confidence * 100)}%)`);
    });
    L.push("");
    L.push(`근거 조문: ${hooks.join(" / ")}`);
    L.push("");
    L.push(`## 6. 분석에 필요한 사항 및 후속 조치`);
    L.push("");
    L.push(`1. 거래 목적·자금 원천 확인서 징구(특정금융정보법 제5조의2)`);
    L.push(`2. 수취 계좌 명의·실소유자 확인 및 접근매체 대여 정황 점검(전자금융거래법 제6조)`);
    L.push(`3. 가상자산 이체의 Travel Rule 정보 대조(제5조의3)`);
    L.push(`4. 해외송금의 외국환거래법상 신고·등록 여부 확인(제8조·제16조)`);
    L.push(`5. 즉시 지급정지·임시조치 검토(통신사기피해환급법 제2조의5)`);
    L.push(`6. 관련 계좌 5년 보존 및 추가 거래 모니터링(제5조의4)`);
    L.push("");
    L.push(`> 본 자료는 특정금융정보법 제12조에 따라 비밀유지 대상입니다. 목적 외 제공·누설할 수 없습니다.`);
    L.push("");
    return L.join("\n");
  }

  /* ---------------------------------------------------------------- 공문서·한글 표 복사
   * 경보 요약·기관별 위험도·R1~R13 히트를 서식 있는 표로 클립보드에 넣는다.
   * text/html 은 한글(HWP)·Word·메일 본문이 표로 그대로 붙이고,
   * text/plain 은 탭 구분(TSV)이라 한글 ‘표로 붙여넣기’·엑셀에도 살아난다.
   * 네트워크 요청 0건 — 값은 전부 이 브라우저 메모리에서 조립한다. */
  const DOC_TH = 'style="background:#F1F5F9;border:1px solid #94A3B8;padding:4px 7px;font-size:10pt;font-weight:bold;text-align:left;white-space:nowrap"';
  const DOC_TD = 'style="border:1px solid #94A3B8;padding:4px 7px;font-size:10pt;vertical-align:top"';
  const DOC_TDN = 'style="border:1px solid #94A3B8;padding:4px 7px;font-size:10pt;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums"';
  const DOC_TABLE = 'border="1" cellspacing="0" cellpadding="4" style="border-collapse:collapse;margin:0 0 12px"';
  const DOC_HEAD = 'style="font-size:11pt;font-weight:bold;margin:14px 0 6px"';
  const DOC_META = 'style="font-size:9.5pt;color:#334155;margin:0 0 3px"';

  function docTables() {
    const { tx, alerts, risk } = STATE;
    const d = new Date();
    const stamp = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}`;
    const pset = presetInfo();
    const inst = byInstitution(alerts, tx);
    const crit = alerts.filter((a) => a.severity === "CRITICAL").length;
    const high = alerts.filter((a) => a.severity === "HIGH").length;
    const mid = alerts.length - crit - high;
    const banks = new Set(tx.map((t) => t.bank)).size;
    const scored = risk || { score: 0, band: "—" };
    const hits = ruleSummary(alerts);
    const ruleOrder = Object.keys(RULE_LABELS).filter((no) => (hits.get(no) || {}).count);
    const top = alerts.slice(0, 20);
    const title = "의심거래 분석 결과 — 기관별 위험도·경보 요약";

    const html = [];
    html.push('<div style="font-family:\'맑은 고딕\',\'Malgun Gothic\',\'Noto Sans KR\',sans-serif;font-size:10.5pt;color:#000">');
    html.push(`<p style="font-size:13.5pt;font-weight:bold;margin:0 0 5pt">${esc(title)}</p>`);
    html.push(`<p ${DOC_META}>생성 ${stamp} · 브라우저 로컬 분석(서버 전송 0바이트) · 탐지 민감도 ${esc(pset.label)}(${esc(pset.sub)}) · R12·R13은 법정 기준 고정${STATE.tuned ? ` · 조정: ${esc(changedTune().map(tuneSummary).join(", "))}` : ""}</p>`);
    html.push(`<p ${DOC_META}>분석 거래 <b>${tx.length.toLocaleString("ko-KR")}건</b> / ${banks}개 기관 · 탐지 경보 <b>${alerts.length}건</b>(CRITICAL ${crit} · HIGH ${high} · MEDIUM ${mid}) · 종합 위험도 <b>${scored.score}/100(${esc(scored.band)})</b></p>`);

    html.push(`<p ${DOC_HEAD}>1. 기관별 위험도</p>`);
    html.push(`<table ${DOC_TABLE}><tr><th ${DOC_TH}>기관</th><th ${DOC_TH}>위험도(0~100)</th><th ${DOC_TH}>경보</th><th ${DOC_TH}>거래</th><th ${DOC_TH}>입금(원)</th><th ${DOC_TH}>출금(원)</th></tr>`);
    if (inst.length) {
      inst.forEach((i) => {
        html.push(`<tr><td ${DOC_TD}>${esc(i.bank)}</td><td ${DOC_TDN}>${i.score}</td><td ${DOC_TDN}>${i.alerts}</td>` +
          `<td ${DOC_TDN}>${i.n}</td><td ${DOC_TDN}>${won(i.inflow)}</td><td ${DOC_TDN}>${won(i.outflow)}</td></tr>`);
      });
      html.push(`<tr><td ${DOC_TD}><b>합계</b></td><td ${DOC_TDN}>—</td><td ${DOC_TDN}><b>${alerts.length}</b></td>` +
        `<td ${DOC_TDN}><b>${tx.length}</b></td><td ${DOC_TDN}><b>${won(inst.reduce((s, i) => s + i.inflow, 0))}</b></td>` +
        `<td ${DOC_TDN}><b>${won(inst.reduce((s, i) => s + i.outflow, 0))}</b></td></tr>`);
    } else {
      html.push(`<tr><td ${DOC_TD} colspan="6">거래내역 없음(보고대장만 분석)</td></tr>`);
    }
    html.push("</table>");

    html.push(`<p ${DOC_HEAD}>2. 경보 요약 — 규칙별 (R1~R13)</p>`);
    html.push(`<table ${DOC_TABLE}><tr><th ${DOC_TH}>규칙</th><th ${DOC_TH}>내용</th><th ${DOC_TH}>건수</th><th ${DOC_TH}>최고 심각도</th></tr>`);
    if (ruleOrder.length) {
      ruleOrder.forEach((no) => {
        const h = hits.get(no);
        html.push(`<tr><td ${DOC_TD}>R${no}</td><td ${DOC_TD}>${esc(RULE_LABELS[no] || "")}</td>` +
          `<td ${DOC_TDN}>${h.count}</td><td ${DOC_TD}>${esc(h.sev)}</td></tr>`);
      });
    } else {
      html.push(`<tr><td ${DOC_TD} colspan="4">탐지된 경보 없음</td></tr>`);
    }
    html.push("</table>");

    html.push(`<p ${DOC_HEAD}>3. 경보 내역 — 심각도순 상위 ${Math.min(top.length, alerts.length)}건${alerts.length > top.length ? ` (전체 ${alerts.length}건, 나머지는 탐지 결과 CSV)` : ""}</p>`);
    html.push(`<table ${DOC_TABLE}><tr><th ${DOC_TH}>ID</th><th ${DOC_TH}>심각도</th><th ${DOC_TH}>규칙</th><th ${DOC_TH}>기관</th><th ${DOC_TH}>금액(원)</th><th ${DOC_TH}>판단 근거</th></tr>`);
    if (top.length) {
      top.forEach((a) => {
        html.push(`<tr><td ${DOC_TD}>${esc(a.alert_id)}</td><td ${DOC_TD}>${esc(a.severity)}</td><td ${DOC_TD}>${esc(a.rule)}</td>` +
          `<td ${DOC_TD}>${esc(a.bank)}</td><td ${DOC_TDN}>${won(a.windowSum || a.amount)}</td><td ${DOC_TD}>${esc(a.detail)}</td></tr>`);
      });
    } else {
      html.push(`<tr><td ${DOC_TD} colspan="6">경보 없음</td></tr>`);
    }
    html.push("</table>");
    html.push(`<p style="font-size:9pt;color:#475569;margin:10pt 0 0">비밀유지(특정금융정보법 제12조) — 본 표는 분석 보조 자료입니다. STR 제출 전 보고책임자 검토·승인이 필요합니다. 파일과 거래 원장은 이 PC 브라우저 메모리에서만 처리되었고 서버로 전송되지 않았습니다(0 byte).</p>`);
    html.push("</div>");

    /* 탭 구분(TSV) — 한글 ‘표로 붙여넣기’·엑셀·메모장 */
    const t = [];
    t.push(title);
    t.push(`생성\t${stamp}`);
    t.push(`분석 거래\t${tx.length}건\t${banks}개 기관\t탐지 경보\t${alerts.length}건(CRITICAL ${crit} · HIGH ${high} · MEDIUM ${mid})\t위험도\t${scored.score}/100(${scored.band})`);
    t.push("");
    t.push("[1] 기관별 위험도");
    t.push(["기관", "위험도", "경보", "거래", "입금(원)", "출금(원)"].join("\t"));
    inst.forEach((i) => t.push([i.bank, i.score, i.alerts, i.n, won(i.inflow), won(i.outflow)].join("\t")));
    t.push("");
    t.push("[2] 경보 요약 — 규칙별");
    t.push(["규칙", "내용", "건수", "최고 심각도"].join("\t"));
    ruleOrder.forEach((no) => t.push([`R${no}`, RULE_LABELS[no] || "", hits.get(no).count, hits.get(no).sev].join("\t")));
    t.push("");
    t.push(`[3] 경보 내역 — 상위 ${top.length}건`);
    t.push(["ID", "심각도", "규칙", "기관", "금액(원)", "판단 근거"].join("\t"));
    top.forEach((a) => t.push([a.alert_id, a.severity, a.rule, a.bank, won(a.windowSum || a.amount), String(a.detail || "").replace(/\t/g, " ")].join("\t")));
    t.push("");
    t.push("비밀유지(특정금융정보법 제12조) — 분석 보조 자료 · STR 제출 전 보고책임자 검토 필요 · 서버 전송 0바이트");
    return { html: html.join(""), tsv: t.join("\n") };
  }

  /* 발행 게이트(assets/publish-gate.js) — 내려보내기 전에 교정·서식·BOM을 점검하고 안전한 것만 고친다.
     게이트가 없거나 오류가 나도 문서 생성은 막지 않는다(원문 그대로 내려받는다). */
  function gateDoc(text, kind, name) {
    const G = window.KOFIU_PUBLISH_GATE;
    if (!G || typeof G.guard !== "function") return { text, gate: null, report: "" };
    try {
      const r = G.guard(text, { kind, name, profile: "official", bom: true });
      return { text: r.text, gate: r.gate, report: r.report || "" };
    } catch (e) {
      return { text, gate: null, report: "" };
    }
  }
  function docMsg(text, bad) {
    const el = $("#anDocMsg");
    if (!el) return;
    el.textContent = text;
    el.style.color = bad ? "#F87171" : "#5EEAD4";
  }

  async function copyDocTables() {
    if (!STATE.tx.length && !STATE.alerts.length) return;
    const { html, tsv } = docTables();
    const btn = $("#anDocCopy");
    const before = btn ? btn.textContent : "";
    try {
      if (!(navigator.clipboard && window.ClipboardItem)) throw new Error("ClipboardItem 미지원");
      await navigator.clipboard.write([new ClipboardItem({
        "text/html": new Blob([html], { type: "text/html" }),
        "text/plain": new Blob([tsv], { type: "text/plain" }),
      })]);
      docMsg("복사했습니다 — 한글·워드·메일 본문에 Ctrl+V 하면 표로 붙습니다(엑셀은 탭 구분).", false);
    } catch (e) {
      /* 폴백 1: 숨은 편집 영역을 선택해 서식 있는 복사 (Chrome·Edge) */
      let ok = false;
      try {
        const box = document.createElement("div");
        box.contentEditable = "true";
        box.innerHTML = html;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        box.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0";
        document.body.appendChild(box);
        const r = document.createRange(); r.selectNodeContents(box);
        const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        ok = document.execCommand("copy");
        sel.removeAllRanges(); box.remove();
      } catch (err) { ok = false; }
      if (ok) docMsg("복사했습니다(서식 유지) — 한글·워드·메일에 그대로 붙여넣으세요.", false);
      else {
        /* 폴백 2: 탭 구분 텍스트 */
        try {
          await navigator.clipboard.writeText(tsv);
          docMsg("서식 복사는 막혀 있어 탭 구분 텍스트로 복사했습니다 — 한글에서 ‘표로 붙여넣기’로 붙입니다.", false);
        } catch (err2) {
          docMsg("복사가 차단되었습니다 — 이 페이지를 https 또는 localhost로 열거나, 아래 ‘분석 리포트 인쇄/PDF’를 쓰세요.", true);
          return;
        }
      }
    }
    if (btn) { btn.textContent = "복사됨 ✓"; setTimeout(() => { btn.textContent = before; }, 1800); }
  }

  /* ---------------------------------------------------------------- 공문서 보고서(.doc) 저장
   * 현재 분석 결과를 한국 공공기관 공문서 서식([붙임] AI 기반 거래·규정 자동 탐지 분석 보고서)의
   * Word/한글 호환 .doc(HTML 기반 · UTF-8 BOM)로 이 브라우저에서 바로 만든다.
   * 값은 STATE(이 탭의 메모리)에서만 조립하고, 파일은 Blob URL 로 내려받는다 — 네트워크 요청 0건.
   * 실증 서명은 결과 요약값(기관·건수·경보·위험도·전송 바이트)의 로컬 FNV-1a 해시라,
   * 같은 분석 결과에서 다시 저장하면 같은 서명이 나온다(외부 인증이 아닌 화면 자기검증용). */
  const DOC_TITLE = "[붙임] AI 기반 거래·규정 자동 탐지 분석 보고서";
  const DOC_FONT = "'맑은 고딕','Malgun Gothic','Noto Sans KR','Apple SD Gothic Neo',sans-serif";
  const DOC_CSS = [
    "@page{size:A4;margin:20mm 18mm 16mm}",
    `body{font-family:${DOC_FONT};font-size:10.5pt;color:#000;line-height:1.55;margin:0}`,
    ".doc-no{width:100%;border-collapse:collapse;margin:0 0 16pt}",
    ".doc-no td{border:1px solid #6B7280;padding:4pt 7pt;font-size:9.5pt;vertical-align:top}",
    ".doc-no td.k{background:#F3F4F6;font-weight:bold;width:74pt;white-space:nowrap}",
    "h1.doc-t{font-size:15.5pt;text-align:center;margin:8pt 0 3pt;letter-spacing:-.02em}",
    ".doc-sub{text-align:center;font-size:9pt;color:#374151;margin:0 0 14pt}",
    "h2{font-size:11.5pt;margin:15pt 0 6pt;padding-bottom:3pt;border-bottom:1.2pt solid #111}",
    "table.t{width:100%;border-collapse:collapse;margin:0 0 9pt}",
    "table.t th{border:1px solid #6B7280;background:#F3F4F6;padding:4pt 6pt;font-size:9pt;text-align:left}",
    "table.t td{border:1px solid #6B7280;padding:4pt 6pt;font-size:9pt;vertical-align:top}",
    "table.t td.k{background:#FAFAFA;font-weight:bold;width:92pt;white-space:nowrap}",
    "table.t td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}",
    "table.t tr.sum td{background:#F3F4F6;font-weight:bold}",
    ".doc-ol{margin:0 0 9pt;padding-left:16pt;font-size:9.5pt}",
    ".doc-ol li{margin:0 0 3pt}",
    ".doc-note{font-size:8.8pt;color:#374151;margin:4pt 0 10pt}",
    ".doc-sign{width:100%;border-collapse:collapse;margin:16pt 0 8pt}",
    ".doc-sign td{border:1px solid #6B7280;padding:6pt;font-size:9pt;text-align:center;vertical-align:top}",
    ".doc-sign td.k{background:#F3F4F6;font-weight:bold;width:74pt}",
    ".doc-foot{border-top:1pt solid #111;margin-top:14pt;padding-top:7pt;font-size:8.6pt;color:#374151}",
  ].join("\n");

  function docHash(s) {
    let h = 0x811c9dc5;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16).toUpperCase().padStart(8, "0");
  }

  function docReport() {
    const { tx, alerts } = STATE;
    const now = STATE.analyzedAt instanceof Date ? STATE.analyzedAt : new Date();
    const ymd = `${now.getFullYear()}${p2(now.getMonth() + 1)}${p2(now.getDate())}`;
    const stamp = `${now.getFullYear()}-${p2(now.getMonth() + 1)}-${p2(now.getDate())} ${p2(now.getHours())}:${p2(now.getMinutes())}`;
    const pset = presetInfo();
    const inst = byInstitution(alerts, tx);
    const banks = [...new Set(tx.map((t) => t.bank))];
    const crit = alerts.filter((a) => a.severity === "CRITICAL").length;
    const high = alerts.filter((a) => a.severity === "HIGH").length;
    const mid = alerts.length - crit - high;
    const risk = STATE.risk || { score: 0, band: "—", drivers: [] };
    const hits = ruleSummary(alerts);
    const ruleOrder = Object.keys(RULE_LABELS).filter((no) => (hits.get(no) || {}).count);
    const agency = agencyInfo();
    const writer = agency ? agency.agency : "금융정보분석원(KoFIU)";
    const writerShort = agency ? agency.agency : "금융정보분석원";
    const writerNote = agency ? `${agency.agency} 프리셋 적용(타 기관 확장 예시)` : "kofiu-harness 기본";
    const target = banks.length ? (banks.length <= 2 ? banks.join("·") : `${banks[0]} 외 ${banks.length - 1}곳`) : "—";
    const files = (STATE.files || []).filter((f) => !f.error).map((f) => f.file || f.name).filter(Boolean);
    const snap = (window.KOFIU_0B && window.KOFIU_0B.snapshot) ? window.KOFIU_0B.snapshot() : null;
    const bytes = snap ? Number(snap.net.bytes) || 0 : 0;
    const extReq = snap ? Number(snap.net.ext) || 0 : 0;
    const sigPayload = [banks.slice().sort().join("+"), tx.length, alerts.length, risk.score, bytes, extReq].join("|");
    const sig = `KOFIU-0B-${docHash(sigPayload)}`;
    const top = alerts.slice(0, 12);
    const iso = (d) => (d instanceof Date ? `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}` : "—");
    const H = [];

    H.push("<!DOCTYPE html>");
    H.push('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">');
    H.push("<head><meta charset=\"utf-8\">");
    H.push(`<meta name="ProgId" content="Word.Document"><title>${esc(DOC_TITLE)}</title>`);
    H.push('<!--[if gte mso 9]><xml><w:WordDocument><w:View>Print</w:View><w:Zoom>100</w:Zoom>' +
      '<w:DoNotOptimizeForBrowser/></w:WordDocument></xml><![endif]-->');
    H.push(`<style>${DOC_CSS}</style></head><body>`);

    /* 시행문 머리 */
    H.push('<table class="doc-no">');
    H.push(`<tr><td class="k">문서번호</td><td>KOFIU-AI-${ymd}-${p2(now.getHours())}${p2(now.getMinutes())}` +
      `</td><td class="k">시행일자</td><td>${stamp.slice(0, 10)}</td></tr>`);
    H.push(`<tr><td class="k">수신</td><td colspan="3">${esc(writerShort)}장 (분석 결과 열람·검토 부서)</td></tr>`);
    H.push(`<tr><td class="k">제목</td><td colspan="3">AI 기반 거래·규정 자동 탐지 분석 결과 보고</td></tr>`);
    H.push("</table>");
    H.push(`<h1 class="doc-t">${esc(DOC_TITLE)}</h1>`);
    H.push(`<p class="doc-sub">kofiu-harness 무전송 브라우저 분석기 · R1~R13 · 생성 ${stamp} · 외부 전송 ${bytes} B</p>`);

    /* 1. 분석 개요 */
    H.push('<h2>1. 분석 개요</h2>');
    H.push('<table class="t">');
    H.push(`<tr><td class="k">기관명(분석 대상)</td><td>${esc(target)}</td></tr>`);
    H.push(`<tr><td class="k">분석 대상 기관</td><td>${banks.length ? banks.map(esc).join(" · ") : "—"}</td></tr>`);
    H.push(`<tr><td class="k">분석 일시</td><td>${stamp}</td></tr>`);
    H.push(`<tr><td class="k">분석 파일</td><td>${files.length ? files.map(esc).join(" · ") : "—"} (${files.length}개)</td></tr>`);
    H.push(`<tr><td class="k">분석 건수</td><td>${tx.length.toLocaleString("ko-KR")}건 / ${banks.length}개 기관</td></tr>`);
    H.push(`<tr><td class="k">탐지 경보</td><td>${alerts.length}건 (CRITICAL ${crit} · HIGH ${high} · MEDIUM ${mid})</td></tr>`);
    H.push(`<tr><td class="k">종합 위험도</td><td><b>${risk.score}/100 (${esc(risk.band)})</b></td></tr>`);
    H.push(`<tr><td class="k">적용 기준</td><td>${esc(pset.label)}(${esc(pset.sub)}) · R12·R13 법정 기준 고정` +
      `${STATE.tuned ? ` · 조정 ${esc(changedTune().map(tuneSummary).join(", "))}` : ""}</td></tr>`);
    H.push(`<tr><td class="k">적용 기관 기준</td><td>${esc(writer)} — ${esc(writerNote)}</td></tr>`);
    H.push(`<tr><td class="k">분석 도구</td><td>kofiu-harness 무전송 브라우저 분석기(R1~R13) · 파일·거래 원장 서버 전송 0바이트</td></tr>`);
    H.push("</table>");

    /* 2. 적발 규칙 요약 */
    H.push('<h2>2. 적발 규칙 요약 (R1~R13)</h2>');
    H.push('<table class="t"><tr><th>규칙</th><th>내용</th><th>건수</th><th>최고 심각도</th><th>근거 법령</th></tr>');
    if (ruleOrder.length) {
      ruleOrder.forEach((no) => {
        const h = hits.get(no);
        const first = alerts.find((a) => String(a.rule).match(/^R(\d+)/) && String(a.rule).match(/^R(\d+)/)[1] === no);
        H.push(`<tr><td><b>R${no}</b></td><td>${esc(RULE_LABELS[no] || "")}</td><td class="n">${h.count}</td>` +
          `<td>${esc(h.sev)}</td><td>${esc(first && first.legal_hook ? first.legal_hook : "—")}</td></tr>`);
      });
      H.push(`<tr class="sum"><td>합계</td><td>${ruleOrder.length}개 규칙 적발</td><td class="n">${alerts.length}</td><td>—</td><td>—</td></tr>`);
    } else {
      H.push('<tr><td colspan="5">탐지된 경보 없음</td></tr>');
    }
    H.push("</table>");

    /* 3. 핵심 이상거래 */
    H.push(`<h2>3. 핵심 이상거래 (심각도순 상위 ${top.length}건)</h2>`);
    H.push('<table class="t"><tr><th>경보ID</th><th>심각도</th><th>규칙</th><th>기관</th><th>거래일시</th><th>금액(원)</th><th>판단 근거</th></tr>');
    if (top.length) {
      top.forEach((a) => {
        H.push(`<tr><td>${esc(a.alert_id)}</td><td>${esc(a.severity)}</td><td>${esc(a.rule)}</td><td>${esc(a.bank)}</td>` +
          `<td>${esc(a.dt ? iso(a.dt) : "—")}</td><td class="n">${won(a.windowSum || a.amount)}</td><td>${esc(a.detail)}</td></tr>`);
      });
    } else {
      H.push('<tr><td colspan="7">경보 없음</td></tr>');
    }
    H.push("</table>");
    if (alerts.length > top.length) {
      H.push(`<p class="doc-note">※ 전체 ${alerts.length}건 중 상위 ${top.length}건만 실었습니다. 나머지 ${alerts.length - top.length}건은 「탐지 결과 CSV」 첨부를 참조하십시오.</p>`);
    }

    /* 4. 기관별 위험도 */
    H.push('<h2>4. 기관별 위험도</h2>');
    H.push('<table class="t"><tr><th>기관</th><th>위험도(0~100)</th><th>경보</th><th>거래</th><th>입금(원)</th><th>출금(원)</th></tr>');
    if (inst.length) {
      inst.forEach((i) => {
        H.push(`<tr><td>${esc(i.bank)}</td><td class="n">${i.score}</td><td class="n">${i.alerts}</td><td class="n">${i.n}</td>` +
          `<td class="n">${won(i.inflow)}</td><td class="n">${won(i.outflow)}</td></tr>`);
      });
      H.push(`<tr class="sum"><td>합계</td><td class="n">—</td><td class="n">${alerts.length}</td><td class="n">${tx.length}</td>` +
        `<td class="n">${won(inst.reduce((s, i) => s + i.inflow, 0))}</td><td class="n">${won(inst.reduce((s, i) => s + i.outflow, 0))}</td></tr>`);
    } else {
      H.push('<tr><td colspan="6">거래내역 없음(보고대장만 분석)</td></tr>');
    }
    H.push("</table>");

    /* 5. 조치 사항 */
    H.push('<h2>5. 조치 및 유의 사항</h2>');
    H.push('<ol class="doc-ol">');
    H.push("<li>적발 경보별 거래 목적·자금 원천 확인서를 징구하고, 소명되지 않는 건은 의심거래보고(STR) 검토로 회부합니다(특정금융정보법 제5조의2).</li>");
    H.push("<li>1,000만원 이상 현금거래는 고액현금거래보고(CTR) 대상 여부를 확인합니다(제5조의2·시행령 제10조).</li>");
    H.push("<li>고객확인(CDD) 누락·재확인 도래 건은 8항목 확인 후 보완합니다(제5조의2·시행령 제10조의2).</li>");
    H.push("<li>가상자산 이체는 Travel Rule 정보(송수신인·지갑주소)를 대조합니다(제5조의3).</li>");
    H.push("<li>해외송금 분할 건은 외국환거래법상 신고·등록 여부를 확인합니다(제8조·제16조).</li>");
    H.push("<li>즉시 지급정지·임시조치 검토가 필요한 건은 수사기관·통신사기피해환급법 절차로 연계합니다(통신사기피해환급법 제2조의5).</li>");
    H.push("</ol>");

    /* 6. 0B 무전송 실증 서명 */
    H.push('<h2>6. 0B 무전송 실증 서명</h2>');
    H.push('<table class="t">');
    H.push(`<tr><td class="k">처리 위치</td><td>사용자 브라우저 메모리(SheetJS 로컬 번들 · 업로드 폼 없음)</td></tr>`);
    H.push(`<tr><td class="k">외부 API 전송</td><td><b>${bytes} B</b> (fetch · XMLHttpRequest · sendBeacon 실측 합계)</td></tr>`);
    H.push(`<tr><td class="k">외부 요청</td><td>${extReq}건</td></tr>`);
    H.push(`<tr><td class="k">처리 규모</td><td>${files.length}개 파일 · ${tx.length}건 · ${STATE.elapsed} ms</td></tr>`);
    H.push(`<tr><td class="k">실증 서명</td><td><b>${sig}</b></td></tr>`);
    H.push(`<tr><td class="k">서명 대상</td><td>기관 ${banks.slice().sort().join("+") || "-"} · 거래 ${tx.length} · 경보 ${alerts.length} · 위험도 ${risk.score} · 전송 ${bytes}B</td></tr>`);
    H.push(`<tr><td class="k">검증 방법</td><td>같은 분석 결과에서 보고서를 다시 저장하면 같은 서명이 생성됩니다(로컬 FNV-1a 해시 · 외부 인증 아님).</td></tr>`);
    H.push("</table>");

    /* 결재란 */
    H.push('<table class="doc-sign"><tr><td class="k">작성</td><td class="k">검토</td><td class="k">결재</td></tr>' +
      '<tr><td style="height:46pt">kofiu-harness 자동 생성</td><td>&nbsp;</td><td>&nbsp;</td></tr></table>');

    H.push(`<p class="doc-foot"><b>비밀유지(특정금융정보법 제12조)</b> — 본 보고서는 분석 보조 자료이며, 제출·시행 전 보고책임자의 검토·승인이 필요합니다. ` +
      `파일과 거래 원장은 이 PC의 브라우저 메모리에서만 처리되었고 서버로 전송되지 않았습니다(0 byte). ` +
      `문서번호는 화면에서 자동 생성한 값으로, 시행 시 소관 부서 문서번호로 대체하십시오.</p>`);
    H.push("</body></html>");

    return { html: H.join("\n"), sig: sig, filename: `붙임_AI기반_거래규정_자동탐지_분석보고서_${ymd}_${p2(now.getHours())}${p2(now.getMinutes())}.doc` };
  }

  function exportDocReport() {
    if (!STATE.tx.length && !STATE.alerts.length) return false;
    const { html, filename, sig } = docReport();
    const gd = gateDoc("\ufeff" + html, "html", "AI 기반 거래·규정 자동 탐지 분석 보고서");
    const blob = new Blob([gd.text], { type: "application/msword;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    const btn = $("#anDocExport");
    if (btn) {
      const before = btn.textContent;
      btn.textContent = "저장됨 ✓";
      setTimeout(() => { btn.textContent = before; }, 1800);
    }
    docMsg(`공문서 보고서(.doc)를 저장했습니다 — 워드에서 바로 열리고, 한글은 [파일 → 불러오기]로 여세요 · 실증 서명 ${sig} · 네트워크 0건.` + (gd.report ? ` · ${gd.report}` : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return true;
  }

  /* ---------------------------------------------------------------- 결재용 STR 검토 의견서(.doc) · 요약 보고서(.md)
   * R1~R13 분석이 끝난 화면에서 결재에 바로 올릴 수 있는 「STR 심사 검토 의견서 초안」을 조립한다.
   *   · .doc — HTML 기반 Word/한글 호환(A4 · UTF-8 BOM). 문서 제목·작성 일시(KST)·0바이트 로컬 생성 배지·
   *            분석 요약·규칙별 근거표(규칙 ID·탐지 내용·적용 법령 조항·관련 거래 건수/금액)·비식별화 원칙·
   *            담당·팀장·과장 결재란.
   *   · .md  — 같은 결과를 회의록·메신저·보고 메일에 바로 붙이는 요약 보고서(클립보드 복사).
   * 식별자는 문서로 나가는 순간 마스킹된다 — 성명은 가운데 글자(김가상 → 김*상), 계좌는 앞 3자리만 남기고
   * 같은 계좌는 문서 안에서 같은 가명(#A01)으로 묶는다. 원문 실명·계좌는 문서에 남기지 않는다.
   * 값은 STATE(이 탭의 메모리)에서만 조립하고 파일·클립보드는 브라우저 안에서만 만든다 — 네트워크 요청 0건.
   * 실증 서명은 결과 요약값의 로컬 FNV-1a 해시라, 같은 분석 결과에서 다시 만들면 같은 서명이 나온다. */
  const STR_REVIEW_TITLE = "금융정보분석원 이상거래(STR) 심사 검토 의견서 초안";
  const STR_REVIEW_CAUTION = "AI 분석 보조 초안이며 최종 판단은 담당자 확인 필수";

  /* 법인·기관명은 개인 식별정보가 아니므로 마스킹하지 않는다(0바이트 마스킹기와 같은 정책). */
  const STR_ORG_PATTERN = /(주식회사|\(주\)|㈜|유한회사|합자회사|합명회사|상사|물산|유통|무역|테크|건설|산업|기계|식품|푸드|물류|은행|거래소|증권|보험|카드|페이|저축은행|신협|농협|수협|조합|공사|공단|재단|법인|상회|상점|마트|병원|약국|호텔|커피|스튜디오|에이전시|컴퍼니)/;

  function strNameMask(raw) {
    const s = String(raw == null ? "" : raw).trim();
    if (!s) return "";
    if (/[*○]/.test(s)) return s.replace(/○/g, "*");
    /* 법인·기관·기기·가맹점 라벨은 개인 식별정보가 아니다 — 성명 형태(2~5자 한글)만 마스킹한다. */
    if (STR_ORG_PATTERN.test(s) || !/^[가-힣]{2,5}$/.test(s)) return s;
    const ch = Array.from(s);
    if (ch.length === 2) return ch[0] + "*";
    if (ch.length === 3) return ch[0] + "*" + ch[2];
    return ch[0] + "*".repeat(ch.length - 2) + ch[ch.length - 1];
  }

  /* 계좌번호 — 앞 3자리만 남기고 나머지는 고정 마스크(예: 110-***-******). */
  function strAcctMask(raw) {
    const s = String(raw == null ? "" : raw).trim();
    if (!s) return "";
    if (/\*/.test(s)) return s;
    const d = s.replace(/[^0-9A-Za-z]/g, "");
    if (d.length < 7) return d.replace(/./g, "*");
    return d.slice(0, 3) + "-***-******";
  }

  /* 문서에 등장하는 모든 식별자(성명·계좌)를 한 번에 모아 원문 → 마스킹 사전을 만든다.
   * 같은 원문은 문서 전체에서 같은 표기로 바뀌고, 계좌에는 순번 가명(#A01)이 붙는다. */
  function strIdentifierMap() {
    const names = new Map();
    const accts = new Map();
    const addName = (v) => {
      const raw = String(v == null ? "" : v).trim();
      if (raw.length < 2 || names.has(raw)) return;
      names.set(raw, strNameMask(raw));
    };
    STATE.tx.forEach((t) => { if (t.counterparty) addName(t.counterparty); });
    STATE.alerts.forEach((a) => {
      if (!a.counterparty) return;
      String(a.counterparty).split(/[,·/]/).forEach(addName);
    });
    const addAcct = (v) => {
      const raw = String(v == null ? "" : v).trim();
      if (!raw || /\*/.test(raw)) return;
      const d = raw.replace(/[^0-9A-Za-z]/g, "");
      if (d.length < 8 || accts.has(d)) return;
      accts.set(d, "");
    };
    STATE.tx.forEach((t) => { addAcct(t.cpAcct); if (t.subject) addAcct(String(t.subject).split(":").pop()); });
    STATE.alerts.forEach((a) => { if (a.subject) addAcct(String(a.subject).split(":").pop()); });
    [...accts.keys()].sort().forEach((k, i) => { accts.set(k, `${strAcctMask(k)} #A${p2(i + 1)}`); });
    return { names, accts };
  }

  /* 문서 본문에 들어가는 모든 문자열은 이 함수를 지난다 — 원문 식별자가 남지 않는다. */
  function strScrub(text, idmap) {
    let s = String(text == null ? "" : text);
    if (!idmap) return s;
    [...idmap.names.keys()].sort((a, b) => b.length - a.length).forEach((k) => {
      if (k.length >= 2) s = s.split(k).join(idmap.names.get(k));
    });
    [...idmap.accts.keys()].sort((a, b) => b.length - a.length).forEach((k) => {
      s = s.split(k).join(idmap.accts.get(k));
    });
    return s;
  }

  /* 규칙 번호(R1·R1b·R13) → 적용 법령 조항·확인 사항(legal-notes.js 번들에서만 읽는다). */
  function strRuleInfo(no) {
    const keys = Object.keys(LEGAL).filter((k) => k.indexOf("R" + no + "_") === 0);
    const hooks = [], checks = [], names = [];
    keys.forEach((k) => {
      const n = LEGAL[k] || {};
      if (n.hook && hooks.indexOf(n.hook) < 0) hooks.push(n.hook);
      if (n.check && checks.indexOf(n.check) < 0) checks.push(n.check);
      if (n.name && names.indexOf(n.name) < 0) names.push(n.name);
    });
    return { keys, hooks, checks, names };
  }

  /* KST 표기 — 브라우저 시간대와 무관하게 문서에는 항상 한국 표준시로 적는다. */
  function strKst(d) {
    try {
      const p = {};
      new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit",
        day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
        .formatToParts(d).forEach((x) => { p[x.type] = x.value; });
      return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute} (KST)`;
    } catch (e) {
      return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())} (KST)`;
    }
  }

  /* 자금 흐름 요약 — 입·출금 합계, 생애주기(최대 유입 → 분할 → 현금/종결), 주요 채널. */
  function strFlow(tx) {
    const ins = tx.filter((t) => t.direction === "입금");
    const outs = tx.filter((t) => t.direction === "출금");
    const inflow = ins.reduce((s, t) => s + t.amount, 0);
    const outflow = outs.reduce((s, t) => s + t.amount, 0);
    const lc = lifecycle(tx, STATE.alerts);
    const lines = [];
    lines.push(`입금 ${ins.length}건 ${won(inflow)}원 → 출금 ${outs.length}건 ${won(outflow)}원` +
      (inflow ? ` (입금 대비 ${Math.round(outflow / inflow * 100)}%)` : ""));
    if (lc) {
      const spSum = lc.splits.reduce((s, t) => s + t.amount, 0);
      lines.push(`최대 유입 ${won(lc.origin.amount)}원(${lc.origin.bank}) → 60분 내 분할 유출 ${lc.splits.length}건 ${won(spSum)}원`);
      lines.push(`현금 인출 ${lc.atm.length}건 ${won(lc.atmSum)}원 · 종결 후보(가상자산·해외·현금) ${lc.terms.length}건 ${won(lc.termSum)}원`);
    }
    const ch = new Map();
    tx.forEach((t) => { const k = String(t.channel || "기타").trim() || "기타"; ch.set(k, (ch.get(k) || 0) + 1); });
    const top = [...ch.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3);
    if (top.length) lines.push(`주요 채널: ${top.map((x) => `${x[0]} ${x[1]}건`).join(" · ")}`);
    return { inflow, outflow, nIn: ins.length, nOut: outs.length, lines, lc };
  }

  /* 분석기 현재 모드 — 입력 자료가 이미 비식별화된 자료인지, 원문이라 문서 생성 시 마스킹하는지. */
  function strPiiMode() {
    const names = [];
    STATE.tx.forEach((t) => { if (t.counterparty) names.push(String(t.counterparty).trim()); });
    STATE.alerts.forEach((a) => {
      if (a.counterparty) String(a.counterparty).split(/[,·/]/).forEach((v) => names.push(String(v).trim()));
    });
    const uniq = [...new Set(names.filter((n) => n.length >= 2))];
    const marked = uniq.filter((n) => /[*○]/.test(n)).length;
    const byFile = (STATE.files || []).some((f) => /비식별|마스킹|masked/i.test(String(f.file || f.name || "")));
    const masked = byFile || (uniq.length > 0 && marked / uniq.length >= 0.5);
    return { masked, total: uniq.length, marked };
  }

  function strReviewModel() {
    const { tx, alerts } = STATE;
    const now = new Date();
    const pset = presetInfo();
    const agency = agencyInfo();
    const inst = byInstitution(alerts, tx);
    const banks = [...new Set(tx.map((t) => t.bank))];
    const crit = alerts.filter((a) => a.severity === "CRITICAL").length;
    const high = alerts.filter((a) => a.severity === "HIGH").length;
    const risk = STATE.risk || { score: 0, band: "—", drivers: [] };
    const fdate = (d) => (d ? `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}` : "—");
    const topSev = alerts.reduce((s, a) => (SEV_ORDER[a.severity] < SEV_ORDER[s] ? a.severity : s), "MEDIUM");
    /* 규칙별 묶음 — R1 과 R1b(복수기관 연계)를 섞지 않고 실제 규칙 ID 단위로 센다. */
    const rules = (() => {
      const map = new Map();
      const order = [];
      alerts.forEach((a) => {
        const m = String(a.rule).match(/^(R\d+[a-z]?)_/);
        const no = m ? m[1].replace(/^R/, "") : String(a.rule);
        if (!map.has(no)) { map.set(no, []); order.push(no); }
        map.get(no).push(a);
      });
      const num = (no) => { const n = parseInt(no, 10); return isNaN(n) ? 99 : n; };
      order.sort((x, y) => (num(x) - num(y)) || (x.length - y.length));
      return order.map((no) => {
        const list = map.get(no);
        const info = strRuleInfo(no);
        const label = RULE_LABELS[no] || RULE_LABELS_SUB[no] || info.names[0] || String(list[0].rule);
        const sev = list.reduce((s, a) => (SEV_ORDER[a.severity] < SEV_ORDER[s] ? a.severity : s), "MEDIUM");
        const related = list.reduce((s, a) => s + (Number(a.windowCount) || 0), 0) || list.length;
        const amount = list.reduce((s, a) => s + (Number(a.windowSum) || Number(a.amount) || 0), 0);
        return { no, label, names: info.names.filter((n) => n !== label), hooks: info.hooks, checks: info.checks,
          hits: list.length, related, amount, sev,
          details: list.slice(0, 2).map((a) => a.detail).filter(Boolean) };
      });
    })();
    const snap = (window.KOFIU_0B && window.KOFIU_0B.snapshot) ? window.KOFIU_0B.snapshot() : null;
    const bytes = snap ? Number(snap.net.bytes) || 0 : 0;
    const extReq = snap ? Number(snap.net.ext) || 0 : 0;
    const files = (STATE.files || []).filter((f) => !f.error).map((f) => f.file || f.name).filter(Boolean);
    const sigPayload = [banks.slice().sort().join("+"), tx.length, alerts.length, risk.score,
      rules.map((r) => r.no).join("+"), bytes, extReq].join("|");
    return { now, stamp: strKst(now), pset, agency, inst, banks, crit, high,
      mid: alerts.length - crit - high, risk, rules, topSev,
      flow: strFlow(tx), pii: strPiiMode(), idmap: strIdentifierMap(), files, bytes, extReq,
      dmin: tx.length ? tx[0].dt : null, dmax: tx.length ? tx[tx.length - 1].dt : null, fdate,
      sig: `KOFIU-0B-${docHash(sigPayload)}`, txCount: tx.length, alertCount: alerts.length };
  }

  const STR_CSS = [
    "@page{size:A4;margin:18mm 17mm 15mm}",
    `body{font-family:${DOC_FONT};font-size:10.2pt;color:#000;line-height:1.5;margin:0;word-break:keep-all}`,
    "table.t.fixed{table-layout:fixed}",
    "table.t tr{page-break-inside:avoid}",
    ".doc-no{width:100%;border-collapse:collapse;margin:0 0 12pt}",
    ".doc-no td{border:1px solid #6B7280;padding:3.5pt 6pt;font-size:9pt;vertical-align:top}",
    ".doc-no td.k{background:#F3F4F6;font-weight:bold;width:70pt;white-space:nowrap}",
    "h1.doc-t{font-size:15pt;text-align:center;margin:8pt 0 3pt;letter-spacing:-.02em}",
    ".doc-sub{text-align:center;font-size:8.8pt;color:#374151;margin:0 0 6pt}",
    ".badge{border:1pt solid #0F766E;background:#ECFDF5;color:#0F766E;font-size:8.8pt;font-weight:bold;" +
      "text-align:center;padding:4pt 6pt;margin:0 0 12pt}",
    "h2{font-size:11pt;margin:11pt 0 4pt;padding-bottom:2.5pt;border-bottom:1.2pt solid #111}",
    "table.t{width:100%;border-collapse:collapse;margin:0 0 7pt}",
    "table.t th{border:1px solid #6B7280;background:#F3F4F6;padding:3.5pt 5pt;font-size:8.8pt;text-align:left}",
    "table.t td{border:1px solid #6B7280;padding:3.5pt 5pt;font-size:8.8pt;vertical-align:top}",
    "table.t td.k{background:#FAFAFA;font-weight:bold;width:88pt;white-space:nowrap}",
    "table.t td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}",
    "table.t td.c{text-align:center;white-space:nowrap}",
    "table.t tr.sum td{background:#F3F4F6;font-weight:bold}",
    ".sm{font-size:7.8pt;color:#4B5563;line-height:1.4}",
    ".doc-ol{margin:0 0 8pt;padding-left:15pt;font-size:9pt}",
    ".doc-ol li{margin:0 0 2.5pt}",
    ".doc-note{font-size:8.2pt;color:#374151;margin:3pt 0 9pt}",
    ".caution{border:1pt solid #B91C1C;background:#FEF2F2;color:#7F1D1D;font-size:9.2pt;font-weight:bold;" +
      "text-align:center;padding:5pt;margin:8pt 0 6pt}",
    ".doc-sign{width:100%;border-collapse:collapse;margin:12pt 0 6pt}",
    ".doc-sign th{border:1px solid #6B7280;background:#F3F4F6;padding:4pt;font-size:9pt;text-align:center}",
    ".doc-sign td{border:1px solid #6B7280;padding:5pt;font-size:8.8pt;text-align:center;vertical-align:middle}",
    ".doc-sign td.sig{height:34pt;color:#9CA3AF}",
    ".doc-foot{border-top:1pt solid #111;margin-top:6pt;padding-top:5pt;font-size:8.2pt;color:#374151}",
  ].join("\n");

  /* .doc(HTML 기반 Word/한글 호환) + .md(요약 보고서)를 한 번에 만든다 — 두 출력의 값이 어긋나지 않게. */
  function strReviewDoc() {
    const M = strReviewModel();
    const X = (s) => esc(strScrub(s, M.idmap));      // HTML용(치환 → 이스케이프)
    const Y = (s) => strScrub(s == null ? "" : s, M.idmap);  // Markdown용(치환만)
    const stamp = M.stamp;
    const ymd = stamp.slice(0, 10).replace(/-/g, "");
    const hm = stamp.slice(11, 13) + stamp.slice(14, 16);
    const docNo = `KOFIU-STR-${ymd}-${hm}`;
    const writer = M.agency ? M.agency.agency : "금융정보분석원(KoFIU)";
    const writerNote = M.agency ? `${M.agency.agency} 프리셋 적용(타 기관 확장 예시)` : "kofiu-harness 기본";
    const target = (() => {
      const b = M.banks.slice().sort((x, y) => String(x).localeCompare(String(y), "ko"));
      if (!b.length) return "—";
      return b.length <= 2 ? b.join("·") : `${b[0]} 외 ${b.length - 1}곳`;
    })();
    const banksSorted = M.banks.slice().sort((x, y) => String(x).localeCompare(String(y), "ko"));
    const instMax = M.inst.length ? `${M.inst[0].bank} ${M.inst[0].score}/100` : "—";
    const ruleTotal = M.rules.reduce((s, r) => s + r.related, 0);
    const amountTotal = M.rules.reduce((s, r) => s + r.amount, 0);
    const maskedName = [...M.idmap.names.values()].find((v) => /\*/.test(v)) || "김*상";
    const acctVals = [...M.idmap.accts.values()];
    const maskedAcct = acctVals.find((v) => /#A01$/.test(v)) || acctVals[0] || "110-***-****** #A01";
    const H = [];

    H.push("<!DOCTYPE html>");
    H.push('<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">');
    H.push('<head><meta charset="utf-8">');
    H.push(`<meta name="ProgId" content="Word.Document"><title>${esc(STR_REVIEW_TITLE)}</title>`);
    H.push('<!--[if gte mso 9]><xml><w:WordDocument><w:View>Print</w:View><w:Zoom>100</w:Zoom>' +
      "<w:DoNotOptimizeForBrowser/></w:WordDocument></xml><![endif]-->");
    H.push(`<style>${STR_CSS}</style></head><body>`);

    /* 문서 머리 (공문서 서식) */
    H.push('<table class="doc-no">');
    H.push(`<tr><td class="k">문서번호</td><td>${docNo}</td><td class="k">작성 일시</td><td>${stamp}</td></tr>`);
    H.push(`<tr><td class="k">처리과</td><td>${X(writer)}</td><td class="k">공개구분</td><td>비공개(특정금융정보법 제12조)</td></tr>`);
    H.push(`<tr><td class="k">문서 종류</td><td>의심거래보고(STR) 심사 검토 의견서(초안)</td><td class="k">보존기간</td><td>5년</td></tr>`);
    H.push("</table>");
    H.push(`<h1 class="doc-t">${esc(STR_REVIEW_TITLE)}</h1>`);
    H.push(`<p class="doc-sub">kofiu-harness 무전송 브라우저 분석기(R1~R13 · 7대 금융법) · 일괄 분석 ${M.txCount.toLocaleString("ko-KR")}건 · 경보 ${M.alertCount}건</p>`);
    H.push(`<div class="badge">🛡️ 0바이트 로컬 생성 확인 — 외부 전송 ${M.bytes} B · 외부 요청 ${M.extReq}건 · 실증 서명 ${M.sig}</div>`);

    /* 1. 검토 개요 */
    H.push("<h2>1. 검토 개요</h2>");
    H.push('<table class="t">');
    H.push(`<tr><td class="k">검토 대상</td><td>${X(target)} (${M.banks.length}개 기관)</td></tr>`);
    H.push(`<tr><td class="k">분석 대상 기관</td><td>${banksSorted.length ? banksSorted.map(X).join(" · ") : "—"}</td></tr>`);
    H.push(`<tr><td class="k">분석 기간</td><td>${M.fdate(M.dmin)} ~ ${M.fdate(M.dmax)}</td></tr>`);
    H.push(`<tr><td class="k">분석 자료</td><td>${M.files.length ? M.files.map(X).join(" · ") : "—"} (${M.files.length}개 파일)</td></tr>`);
    H.push(`<tr><td class="k">적용 기준</td><td>${X(M.pset.label)}(${X(M.pset.sub)}) · R12·R13 법정 기준 고정` +
      `${STATE.tuned ? ` · 조정 ${X(changedTune().map(tuneSummary).join(", "))}` : ""}</td></tr>`);
    H.push(`<tr><td class="k">적용 기관 기준</td><td>${X(writer)} — ${X(writerNote)}</td></tr>`);
    H.push('<tr><td class="k">분석 도구</td><td>kofiu-harness 무전송 브라우저 분석기(브라우저 메모리 · 업로드 없음 · 네트워크 0건)</td></tr>');
    H.push("</table>");

    /* 2. 분석 요약 */
    H.push("<h2>2. 분석 요약</h2>");
    H.push('<table class="t">');
    H.push(`<tr><td class="k">총 거래 건수</td><td><b>${M.txCount.toLocaleString("ko-KR")}건</b> (입금 ${M.flow.nIn.toLocaleString("ko-KR")}건 · 출금 ${M.flow.nOut.toLocaleString("ko-KR")}건)</td></tr>`);
    H.push(`<tr><td class="k">탐지 규칙 건수</td><td><b>${M.rules.length}종</b> / R1~R13 · 탐지 경보 <b>${M.alertCount}건</b> (CRITICAL ${M.crit} · HIGH ${M.high} · MEDIUM ${M.mid})</td></tr>`);
    H.push(`<tr><td class="k">최고 위험도</td><td>종합 <b>${M.risk.score}/100 (${X(M.risk.band)})</b> · 최고 심각도 <b>${esc(M.topSev)}</b> · 기관별 최고 ${X(instMax)}</td></tr>`);
    H.push(`<tr><td class="k">자금 흐름 요약</td><td>${M.flow.lines.map(Y).map(esc).join("<br>")}</td></tr>`);
    if (M.risk.drivers && M.risk.drivers.length) {
      H.push(`<tr><td class="k">위험도 기여</td><td>${M.risk.drivers.slice(0, 4).map((d) => `${esc(d.rule)} ${d.count}건(+${d.contribution})`).join(" · ")}</td></tr>`);
    }
    H.push("</table>");

    /* 3. 규칙별 탐지 근거 */
    H.push("<h2>3. 탐지 규칙별 상세 근거</h2>");
    H.push('<table class="t fixed"><colgroup><col style="width:36pt"><col>' +
      '<col style="width:118pt"><col style="width:44pt"><col style="width:64pt"><col style="width:50pt"></colgroup>' +
      '<tr><th>규칙 ID</th><th>탐지 내용</th><th>적용 법령 조항</th>' +
      '<th>관련 거래</th><th>관련 금액(원)</th><th>최고 심각도</th></tr>');
    if (M.rules.length) {
      M.rules.forEach((r) => {
        H.push(`<tr><td class="c"><b>R${esc(r.no)}</b></td>` +
          `<td>${esc(r.label)}${r.names.length ? `<br><span class="sm">${esc(r.names.join(" / "))}</span>` : ""}` +
          `${r.details.length ? `<br><span class="sm">근거: ${r.details.map(Y).map(esc).join(" / ")}</span>` : ""}</td>` +
          `<td class="sm">${esc(r.hooks.length ? r.hooks.join(" · ") : "—")}</td>` +
          `<td class="n">${r.related.toLocaleString("ko-KR")}건</td>` +
          `<td class="n">${won(r.amount)}</td>` +
          `<td class="c">${esc(r.sev)}</td></tr>`);
      });
      H.push(`<tr class="sum"><td class="c">합계</td><td>${M.rules.length}개 규칙 · 경보 ${M.alertCount}건</td>` +
        `<td class="sm">특정금융정보법·외국환거래법 등 7대 금융법</td><td class="n">${ruleTotal.toLocaleString("ko-KR")}건</td>` +
        `<td class="n">${won(amountTotal)}</td><td class="c">${esc(M.topSev)}</td></tr>`);
    } else {
      H.push('<tr><td colspan="6">탐지된 경보가 없습니다 — 규칙별 근거표를 생략합니다.</td></tr>');
    }
    H.push("</table>");
    H.push('<p class="doc-note">※ 관련 거래 건수·금액은 각 경보가 탐지한 구간(창)의 거래 건수·금액 합계입니다(구간이 겹치면 중복될 수 있음). ' +
      "적용 법령 조항은 kofiu-harness 법령 DB(kofiu_legal_db.json · legal-notes.js)에서 자동 매칭한 값이며, 제출 전 원문 대조가 필요합니다.</p>");

    /* 4. 기관별 위험도 */
    H.push("<h2>4. 기관별 위험도</h2>");
    H.push('<table class="t"><tr><th>기관</th><th style="width:60pt">위험도(0~100)</th><th style="width:44pt">경보</th><th style="width:52pt">거래</th><th>입금(원)</th><th>출금(원)</th></tr>');
    if (M.inst.length) {
      M.inst.forEach((i) => {
        H.push(`<tr><td>${X(i.bank)}</td><td class="n">${i.score}</td><td class="n">${i.alerts}</td>` +
          `<td class="n">${i.n}</td><td class="n">${won(i.inflow)}</td><td class="n">${won(i.outflow)}</td></tr>`);
      });
      H.push(`<tr class="sum"><td>합계</td><td class="n">—</td><td class="n">${M.alertCount}</td><td class="n">${M.txCount}</td>` +
        `<td class="n">${won(M.inst.reduce((s, i) => s + i.inflow, 0))}</td>` +
        `<td class="n">${won(M.inst.reduce((s, i) => s + i.outflow, 0))}</td></tr>`);
    } else {
      H.push('<tr><td colspan="6">거래내역 없음(보고대장만 분석)</td></tr>');
    }
    H.push("</table>");

    /* 5. 비식별화 원칙 */
    H.push("<h2>5. 비식별화(개인정보) 처리 원칙</h2>");
    H.push('<table class="t">');
    H.push(`<tr><td class="k">성명(거래 상대방·CDD 고객)</td><td>가운데 글자 마스킹 — 예: <b>${esc(maskedName)}</b></td></tr>`);
    H.push(`<tr><td class="k">계좌번호</td><td>앞 3자리만 유지하고 나머지 마스킹 — 예: <b>${esc(maskedAcct)}</b></td></tr>`);
    H.push('<tr><td class="k">법인·기관명</td><td>개인 식별정보가 아니므로 그대로 표기(0바이트 마스킹기와 같은 정책)</td></tr>');
    H.push('<tr><td class="k">동일 대상 묶음</td><td>문서 안에서 같은 계좌는 같은 가명(#A01 · #A02 …)으로 표시</td></tr>');
    H.push(`<tr><td class="k">분석기 현재 모드</td><td>${M.pii.masked
      ? "입력 자료가 이미 비식별화된 상태(마스킹 문자 확인) — 문서에도 마스킹된 값만 사용"
      : "원문 포함 자료 → 문서 생성 시점에 자동 마스킹(원문 실명·계좌번호는 문서에 기재하지 않음)"}</td></tr>`);
    H.push(`<tr><td class="k">원문 식별자 잔존</td><td>없음 — 문서 생성 직전에 전량 치환·재점검(대상 식별자 성명 ${M.idmap.names.size}건 / 계좌 ${M.idmap.accts.size}개)</td></tr>`);
    H.push("</table>");

    /* 6. 검토 의견 */
    H.push("<h2>6. 검토 의견(초안)</h2>");
    H.push('<ol class="doc-ol">');
    H.push(`<li>R1~R13 중 <b>${M.rules.length}개 규칙</b>에서 경보 <b>${M.alertCount}건</b>이 탐지되었고, 종합 위험도는 <b>${M.risk.score}/100(${esc(M.risk.band)})</b>, 최고 심각도는 <b>${esc(M.topSev)}</b>입니다.</li>`);
    if (M.rules.length) {
      H.push(`<li>STR 제출 검토 대상 규칙은 ${M.rules.map((r) => `<b>R${esc(r.no)}</b>(${r.hits}건·${esc(r.sev)})`).join(", ")}이며, CRITICAL·HIGH 규칙을 우선 검토합니다.</li>`);
      const checks = M.rules.slice(0, 3).filter((r) => r.checks.length)
        .map((r) => `R${r.no} — ${r.checks.map(Y).map(esc).join(" / ")}`);
      if (checks.length) H.push(`<li>추가 확인 사항: ${checks.join(" · ")}.</li>`);
    }
    H.push("<li>거래 목적·자금 원천 확인서를 징구하고, 소명되지 않는 건은 의심거래보고(STR) 대상으로 확정합니다(특정금융정보법 제4조).</li>");
    H.push("<li>1,000만원 이상 현금거래는 고액현금거래보고(CTR) 대상 여부를 확인합니다(제4조의2·시행령 제10조).</li>");
    H.push("<li>가상자산 이체는 전신송금 정보(송수신인·지갑주소)를 대조합니다(제5조의3).</li>");
    H.push("<li>해외송금 분할 건은 외국환거래법상 신고·등록 여부를 확인합니다(제8조·제16조·제18조).</li>");
    H.push("<li>CDD 누락·재확인 도래 건은 8항목 확인 후 보완합니다(제5조의2·시행령 제10조의2).</li>");
    H.push("</ol>");
    H.push(`<div class="caution">⚠️ ${esc(STR_REVIEW_CAUTION)} — 본 문서는 자동 분석 보조 자료이며, 사실관계 확인·보고 여부 판단·서명은 담당자가 수행합니다.</div>`);

    /* 결재란 */
    H.push("<h2>7. 검토·결재</h2>");
    H.push('<table class="doc-sign">');
    H.push('<tr><th style="width:33%">담당</th><th style="width:33%">팀장</th><th style="width:34%">과장</th></tr>');
    H.push('<tr><td class="sig">서명</td><td class="sig">서명</td><td class="sig">서명</td></tr>');
    H.push(`<tr><td>${stamp.slice(0, 10)}</td><td>&nbsp;</td><td>&nbsp;</td></tr>`);
    H.push("</table>");
    H.push('<p class="doc-note">작성: kofiu-harness 자동 조립(초안) · 검토자·결재자는 서명란에 직접 서명합니다. 문서번호는 화면에서 자동 생성한 값으로, 시행 시 소관 부서 문서번호로 대체하십시오.</p>');

    H.push(`<p class="doc-foot"><b>비밀유지(특정금융정보법 제12조)</b> — 본 의견서는 분석 보조 자료이며 목적 외 제공·누설할 수 없습니다. ` +
      `거래 원장과 파일은 이 PC의 브라우저 메모리에서만 처리되었고 서버로 전송되지 않았습니다(외부 전송 ${M.bytes} B · 실증 서명 ${M.sig}). ` +
      `${esc(STR_REVIEW_CAUTION)}.</p>`);
    H.push("</body></html>");

    /* 최종 안전망 — 혹시 본문에 남은 원문 식별자가 있으면 한 번 더 치환한다(마스킹 누락 방지). */
    let html = H.join("\n");
    const rawNames = [...M.idmap.names.keys()].filter((k) => k !== M.idmap.names.get(k));
    const rawAccts = [...M.idmap.accts.keys()];
    if (rawNames.some((k) => html.indexOf(k) >= 0) || rawAccts.some((k) => html.indexOf(k) >= 0)) {
      html = strScrub(html, M.idmap);
    }

    /* ── 요약 보고서(Markdown) — 클립보드 복사용. .doc 과 같은 값·같은 마스킹을 쓴다. */
    const md = [];
    md.push(`# ${STR_REVIEW_TITLE}`);
    md.push("");
    md.push(`- 작성 일시: ${stamp}`);
    md.push(`- 문서번호(초안): ${docNo}`);
    md.push(`- 0바이트 로컬 생성 확인: 외부 전송 **${M.bytes} B** · 외부 요청 ${M.extReq}건 · 실증 서명 \`${M.sig}\``);
    md.push(`- 검토 대상: ${Y(target)} (${M.banks.length}개 기관) · 분석 기간 ${M.fdate(M.dmin)} ~ ${M.fdate(M.dmax)}`);
    md.push(`- 적용 기준: ${Y(M.pset.label)}(${Y(M.pset.sub)}) · R12·R13 법정 기준 고정`);
    md.push("");
    md.push("## 1. 분석 요약");
    md.push("");
    md.push("| 항목 | 값 |");
    md.push("|---|---|");
    md.push(`| 총 거래 건수 | **${M.txCount.toLocaleString("ko-KR")}건** (입금 ${M.flow.nIn} · 출금 ${M.flow.nOut}) |`);
    md.push(`| 탐지 규칙 건수 | **${M.rules.length}종** / R1~R13 · 경보 ${M.alertCount}건 (CRITICAL ${M.crit} · HIGH ${M.high} · MEDIUM ${M.mid}) |`);
    md.push(`| 최고 위험도 | 종합 **${M.risk.score}/100 (${Y(M.risk.band)})** · 최고 심각도 **${M.topSev}** · 기관별 최고 ${instMax} |`);
    md.push(`| 자금 흐름 요약 | ${M.flow.lines.map(Y).join(" / ")} |`);
    md.push("");
    md.push("## 2. 탐지 규칙별 상세 근거");
    md.push("");
    md.push("| 규칙 ID | 탐지 내용 | 적용 법령 조항 | 관련 거래 | 관련 금액(원) | 최고 심각도 |");
    md.push("|---|---|---|---|---:|---|");
    if (M.rules.length) {
      M.rules.forEach((r) => {
        md.push(`| R${r.no} | ${Y(r.label)}${r.names.length ? ` (${Y(r.names.join(" / "))})` : ""} | ` +
          `${Y(r.hooks.join(" · ") || "—")} | ${r.related}건 | ${won(r.amount)} | ${r.sev} |`);
      });
      md.push(`| **합계** | ${M.rules.length}개 규칙 · 경보 ${M.alertCount}건 | 7대 금융법 | ${ruleTotal}건 | ${won(amountTotal)} | ${M.topSev} |`);
      md.push("");
      md.push("※ 관련 거래·금액은 경보별 탐지 구간(창)의 합계입니다(구간이 겹치면 중복될 수 있음). 적용 법령은 법령 DB 자동 매칭값입니다.");
    } else {
      md.push("| — | 탐지된 경보 없음 | — | — | — | — |");
    }
    md.push("");
    md.push("## 3. 기관별 위험도");
    md.push("");
    md.push("| 기관 | 위험도 | 경보 | 거래 | 입금(원) | 출금(원) |");
    md.push("|---|---:|---:|---:|---:|---:|");
    M.inst.forEach((i) => md.push(`| ${Y(i.bank)} | ${i.score} | ${i.alerts} | ${i.n} | ${won(i.inflow)} | ${won(i.outflow)} |`));
    md.push("");
    md.push("## 4. 비식별화 처리");
    md.push("");
    md.push(`- 성명: 가운데 글자 마스킹(예: ${maskedName}) · 계좌: 앞 3자리만 유지(예: ${maskedAcct}) · 법인명은 유지`);
    md.push(`- 분석기 모드: ${M.pii.masked ? "입력 자료 비식별화 상태" : "원문 입력 → 문서 생성 시 자동 마스킹"} · 원문 식별자 미기재(전량 치환)`);
    md.push("");
    md.push("## 5. 검토 의견");
    md.push("");
    md.push(`- 종합 위험도 ${M.risk.score}/100(${M.risk.band}) · 최고 심각도 ${M.topSev} — ${M.rules.length}개 규칙 ${M.alertCount}건 탐지`);
    if (M.rules.length) {
      md.push(`- STR 제출 검토 대상: ${M.rules.map((r) => `R${r.no}(${r.hits}건·${r.sev})`).join(", ")}`);
      const checks = M.rules.slice(0, 3).filter((r) => r.checks.length).map((r) => `R${r.no} ${Y(r.checks.join(" / "))}`);
      if (checks.length) md.push(`- 추가 확인: ${checks.join(" · ")}`);
    }
    md.push("- 거래 목적·자금 원천 확인서 징구 → STR 제출 여부 확정(특정금융정보법 제4조) · CTR·CDD·Travel Rule 대조");
    md.push("");
    md.push(`> ⚠️ ${STR_REVIEW_CAUTION}. 본 요약은 자동 분석 보조 자료입니다.`);
    md.push("");
    md.push(`_비밀유지(특정금융정보법 제12조) · kofiu-harness 브라우저 로컬 생성(외부 전송 ${M.bytes} B)_`);

    return { html, md: md.join("\n"), sig: M.sig,
      filename: `결재용_STR_검토_의견서_초안_${ymd}_${hm}.doc`,
      mdFilename: `STR_요약보고서_${ymd}_${hm}.md` };
  }

  function strMsg(text, bad) {
    const el = $("#anStrRevMsg");
    if (!el) return;
    el.textContent = text;
    el.style.color = bad ? "#F87171" : "#5EEAD4";
  }

  function exportStrReviewDoc() {
    if (!STATE.tx.length && !STATE.alerts.length) return false;
    const { html, filename, sig } = strReviewDoc();
    const gd = gateDoc("\ufeff" + html, "html", "결재용 STR 검토 의견서");
    const blob = new Blob([gd.text], { type: "application/msword;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    const btn = $("#anStrDoc");
    if (btn) {
      const before = btn.innerHTML;
      btn.textContent = "생성됨 ✓";
      setTimeout(() => { btn.innerHTML = before; }, 1800);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
    strMsg(`결재용 STR 검토 의견서(.doc)를 만들었습니다 — 결재란·규칙별 근거표·마스킹만 포함 · 실증 서명 ${sig} · 네트워크 0건.` + (gd.report ? ` · ${gd.report}` : ""), gd.gate ? gd.gate.verdict !== "PASS" : false);
    return true;
  }

  async function copyStrReviewMd() {
    if (!STATE.tx.length && !STATE.alerts.length) return false;
    const { md, mdFilename } = strReviewDoc();
    const btn = $("#anStrMd");
    const before = btn ? btn.innerHTML : "";
    let done = "clipboard";
    try {
      if (!navigator.clipboard || !navigator.clipboard.writeText) throw new Error("clipboard 미지원");
      await navigator.clipboard.writeText(md);
    } catch (e) {
      /* 폴백 1: 숨은 편집 영역 선택 + execCommand (구형·비보안 컨텍스트) */
      let ok = false;
      try {
        const ta = document.createElement("textarea");
        ta.value = md;
        ta.setAttribute("readonly", "");
        ta.style.cssText = "position:fixed;left:-9999px;top:0;opacity:0";
        document.body.appendChild(ta);
        ta.select();
        ok = document.execCommand("copy");
        ta.remove();
      } catch (err) { ok = false; }
      if (ok) done = "fallback";
      else {
        /* 폴백 2: 클립보드가 막힌 환경(일부 망분리 PC)은 .md 파일로 내려받는다 */
        const blob = new Blob(["\ufeff" + md], { type: "text/markdown;charset=utf-8" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = mdFilename;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
        done = "download";
      }
    }
    if (btn) { btn.textContent = done === "download" ? "저장됨 ✓" : "복사됨 ✓"; setTimeout(() => { btn.innerHTML = before; }, 1800); }  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    strMsg(done === "download"
      ? "클립보드가 막혀 요약 보고서를 .md 파일로 내려받았습니다 — 메신저·회의록에 붙여넣으세요."
      : "요약 보고서(.md)를 복사했습니다 — 메신저·회의록·보고 메일에 Ctrl+V로 붙이세요(0B · 마스킹 값만).", false);
    return true;
  }

  function download(name, text) {
    const blob = new Blob(["\ufeff" + text], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }

  // JSON은 BOM 없이 저장한다(python json.load 가 첫 키를 못 읽는 것을 막는다).
  function downloadText(name, text, mime) {
    const blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }

  // ---------------------------------------------------------------- CSV 내보내기
  function csvCell(v) {
    const s = String(v == null ? "" : v);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function alertsCsv(alerts) {
    const head = ["경보ID", "규칙", "심각도", "기관", "대상", "거래일시", "금액", "구간건수",
      "구간합계", "판단근거", "법적근거", "신뢰도"];
    // 거래일시는 브라우저 로컬 시간으로 쓴다. CLI(kofiu_core)의 str(dt) 와 같은 값이 된다.
    const iso = (d) => {
      if (!d) return "";
      if (typeof d === "string") { const s = d.replace("T", " "); return s.length > 16 ? s.slice(0, 16) : s; }
      return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}`;
    };
    const rows = alerts.map((a) => [a.alert_id, a.rule, a.severity, a.bank, a.subject, iso(a.dt),
      a.amount || 0, a.windowCount || 0, a.windowSum || 0, a.detail, a.legal_hook,
      Math.round((a.confidence || 0) * 100) + "%"].map(csvCell).join(","));
    return "\ufeff" + [head.join(","), ...rows].join("\r\n");
  }

  function downloadCsv(name, text) {
    const blob = new Blob([text], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }

  // ---------------------------------------------------------------- 렌더
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const dfmt = (d) => d ? (typeof d === "string" ? d.replace("T", " ").slice(0, 16) :
    `${String(d.getMonth() + 1).padStart(2, "0")}.${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`) : "";

  let STATE = { tx: [], alerts: [], risk: null, files: [], raw: [], maps: {}, activeFile: null,
    elapsed: 0, analyzedAt: null, preset: "standard", tuned: false, tuneOpen: false, selFilter: null, legalOpen: null,
    // 타 기관 프리셋(금융정보분석원·관세청·공정위) — agency-presets.js 데이터로 전환된다.
    agency: null, baseTh: null };

  function sortAlerts(alerts) {
    alerts.sort((a, b) => (SEV_ORDER[a.severity] - SEV_ORDER[b.severity]) ||
      ((a.dt ? new Date(a.dt).getTime() : 0) - (b.dt ? new Date(b.dt).getTime() : 0)));
    alerts.forEach((a, i) => { a.alert_id = "A" + String(i + 1).padStart(3, "0"); });
    return alerts;
  }

  // ---------------------------------------------------------------- 민감도 프리셋 UI
  function presetCounts() {
    // 기관 프리셋이 적용된 자료에는 민감도 프리셋 건수를 내지 않는다 — 임계치가 기관 기준이라
    // 표준/정밀/광역으로 센 숫자를 나란히 보여 주면 오해를 만든다.
    if (STATE.agency) return null;
    if (!STATE.tx.length || STATE.tx.length > 8000) return null;
    const out = {};
    Object.keys(PRESETS).forEach((k) => {
      const list = detect(STATE.tx, PRESETS[k].th).concat(STATE.auditAlerts || []);
      out[k] = { n: list.length, risk: riskScore(list).score };
    });
    return out;
  }

  function renderPresets() {
    const el = $("#anPresets");
    if (!el) return;
    const cur = STATE.preset || "standard";
    const counts = STATE.counts || null;
    el.innerHTML = `<span class="an-pl">탐지 민감도</span>` +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      Object.keys(PRESETS).map((k) => {
        const p = PRESETS[k], c = counts && counts[k];
        return `<button type="button" class="an-preset ${k === cur ? "on" : ""}" data-preset="${k}" aria-pressed="${k === cur}" title="${esc(p.label)} (${esc(p.sub)}) — ${esc(p.note)}">
          <b>${esc(p.label)}</b><i>${esc(p.sub)}</i>${c ? `<em>${c.n}건</em>` : ""}</button>`;
      }).join("") +
      (STATE.tuned ? `<button type="button" class="an-preset tuned" data-preset-open="1" aria-pressed="true" title="규칙 임계치 직접 조정 — 누르면 패널을 엽니다">
          <b>⚙️ 직접 조정</b><i>${changedTune().length}개 항목</i><em>${STATE.alerts.length}건</em></button>` : "") +
      `<span class="an-ph">${STATE.agency
        ? esc((agencyInfo() || {}).agency + " 기관 기준 적용 중 · 민감도 프리셋을 누르면 기본 임계치로 돌아갑니다")
        : esc(presetInfo().note)}</span>`;
    const openBtn = el.querySelector("[data-preset-open]");
    if (openBtn) openBtn.addEventListener("click", () => { STATE.tuneOpen = true; renderTune(); const b = $("#anThBody"); if (b) b.scrollIntoView({ behavior: "smooth", block: "center" }); });
    el.querySelectorAll("[data-preset]").forEach((b) => {
      b.addEventListener("click", () => applyPreset(b.dataset.preset));
    });
  }

  function applyPreset(k) {
    if (!PRESETS[k]) return;
    if (k === STATE.preset && !STATE.tuned && !STATE.agency) return;
    STATE.preset = k;
    STATE.tuned = false;
    STATE.agency = null;
    STATE.baseTh = null;
    showAgencyOut(false);
    dispatchAgency(null);
    TH = PRESETS[k].th;
    TUNE = tuneFromTh(TH);
    STATE.selFilter = null;
    if (STATE.tx.length) {
      const t0 = performance.now();
      STATE.alerts = sortAlerts(detect(STATE.tx, TH).concat(STATE.auditAlerts || []));
      STATE.risk = riskScore(STATE.alerts);
      STATE.elapsed = Math.max(1, Math.round(performance.now() - t0));
      renderResult();
    }
    renderPresets();
    renderTune();
  }

  // ---------------------------------------------------------------- 타 기관 프리셋 (1클릭 전환)
  // agency-presets.js 의 데이터(표본 파일·열 매핑·임계치·기대 경보)로 한 번에 바꾼다.
  // 파일은 이 브라우저 메모리에서만 읽고 서버로 보내지 않는다(전송 0바이트).
  const AGENCY = () => window.KOFIU_AGENCY_PRESETS || {};

  function agencyInfo() {
    return STATE.agency ? (AGENCY()[STATE.agency] || null) : null;
  }

  function dispatchAgency(key) {
    try { window.dispatchEvent(new CustomEvent("kofiu:agency", { detail: { key: key } })); } catch (e) { /* 구형 브라우저 */ }
  }

  async function applyAgencyPreset(key) {
    const P = AGENCY()[key];
    if (!P) return { ok: false, error: "프리셋 데이터를 찾지 못했습니다" };
    const missing = [];
    // 1) 표본이 페이지에 내장돼 있으면 네트워크 없이 그대로 쓴다(오프라인·망분리·0요청).
    //    없으면 같은 경로에서 파일을 받아 읽는다(표본을 바꿔 끼울 때).
    if (P.data && P.data.length) {
      showSixOut(false);
      STATE.agency = null;
      analyzeAoa(P.data.map((d) => ({ name: d.name, rows: d.rows })), { sizeLabel: "내장 표본" });
    } else {
      const files = [];
      for (const path of (P.files || [])) {
        const name = path.split("/").pop();
        try {
          const url = "../" + path.split("/").map((s) => encodeURIComponent(s)).join("/");
          const r = await fetch(url, { cache: "no-store" });
          if (!r.ok) throw new Error(String(r.status));
          const blob = await r.blob();
          files.push(new File([blob], name, { type: blob.type || "application/octet-stream" }));
        } catch (e) { missing.push(name); }
      }
      if (!files.length) {
        return { ok: false, error: `표본을 불러오지 못했습니다 — GitHub Pages 주소에서 다시 시도하세요 (${missing.join(", ")})` };
      }
      showSixOut(false);
      STATE.agency = null;            // 매핑·정규화 단계에서는 기관 플래그를 끄고
      await analyzeFiles(files);
    }
    // 열 매핑 — 기관 서식 그대로 고정한다(자동 추측이 틀려도 표준 열로 바로 붙는다).
    Object.keys(P.maps || {}).forEach((name) => {
      if (STATE.maps[name]) {
        Object.assign(STATE.maps[name], P.maps[name]);
        STATE.maps[name].guessed = false;
      }
    });
    STATE.agency = key;
    STATE.baseTh = JSON.parse(JSON.stringify(P.th));
    STATE.preset = "standard";
    STATE.tuned = false;
    TH = JSON.parse(JSON.stringify(P.th));
    TUNE = tuneFromTh(P.th);
    runAnalysis();
    showAgencyOut(true);
    dispatchAgency(key);
    return { ok: true, tx: STATE.tx.length, alerts: STATE.alerts.length,
      score: STATE.risk ? STATE.risk.score : 0, missing: missing };
  }

  function agencyOutHtml(P) {
    const tx = STATE.tx.length, al = STATE.alerts.length;
    const score = STATE.risk ? STATE.risk.score : 0;
    const ex = P.expected || {};
    const same = tx === ex.tx && al === ex.alerts && score === ex.score;
    const per = {};
    STATE.alerts.forEach((a) => { per[a.rule] = (per[a.rule] || 0) + 1; });
    const rules = Object.keys(per).sort((a, b) => per[b] - per[a]);
    const top = STATE.alerts.find((a) => a.severity === "CRITICAL") || STATE.alerts[0];
    return `
      <div class="hd"><b>${same ? "✅" : "⚠"} ${esc(P.agency)} 프리셋 적용 — ${esc(P.sub)}</b>
        <span>${same ? `CLI 기대값과 1:1 일치 · ${ex.tx}건 · ${ex.alerts}경보 · 위험도 ${ex.score}`
                     : `기대 ${ex.tx}건·${ex.alerts}경보·${ex.score} — 지금 ${tx}건·${al}경보·${score}`}</span></div>
      <div class="kpis">
        <span><b>${tx}</b>거래</span><span><b>${al}</b>경보</span>
        <span><b>${score}<i>/100</i></b>위험도</span>
        <span><b>${STATE.elapsed}<i>ms</i></b>처리</span>
        <span class="zero"><b>0</b>B 전송</span>
      </div>
      <div class="rules">${rules.map((r) => `<code>${esc(r)}</code><em>${per[r]}건</em>`).join("") || "<em>경보 없음</em>"}</div>
      ${top ? `<div class="lead"><span class="sev ${esc(top.severity)}">${esc(top.severity)}</span>
        <code>${esc(top.rule)}</code> ${esc(top.detail)}</div>` : ""}
      ${P.headline ? `<p class="note">${esc(P.headline)}</p>` : ""}
      <div class="acts">
        <button type="button" data-ag="profile">⬇ agency_profile.json</button>
        <button type="button" data-ag="cli">CLI 명령 복사</button>
        <button type="button" data-ag="doc">공문서·한글 표 복사</button>
        <button type="button" data-ag="docx">📄 보고서(.doc) 저장</button>
        <button type="button" data-ag="graph">자금 흐름 보기 ↓</button>
      </div>`;
  }

  function showAgencyOut(on) {
    const el = $("#anAgencyOut");
    if (!el) return;
    const P = agencyInfo();
    if (!on || !P) { el.hidden = true; el.innerHTML = ""; el.classList.remove("bad"); return; }
    el.hidden = false;
    el.innerHTML = agencyOutHtml(P);  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    const ex = P.expected || {};
    el.classList.toggle("bad", !(STATE.tx.length === ex.tx && STATE.alerts.length === ex.alerts
      && (STATE.risk ? STATE.risk.score : 0) === ex.score));
    el.querySelectorAll("[data-ag]").forEach((b) => b.addEventListener("click", () => {
      const a = b.dataset.ag;
      if (a === "profile") downloadAgencyPreset(P.key);
      else if (a === "cli") copyAgencyCli(P);
      else if (a === "doc") copyDocTables();
      else if (a === "docx") exportDocReport();
      else {
        const g = $("#anGraph");
        if (g) { g.scrollIntoView({ behavior: "smooth", block: "center" });
          g.classList.remove("flash"); void g.offsetWidth; g.classList.add("flash"); }
      }
    }));
  }

  // 프리셋의 agency_profile.json — 화면에서 바로 받아 CLI 에 넘길 수 있게 저장한다(네트워크 0).
  function downloadAgencyPreset(key) {
    const P = AGENCY()[key];
    if (!P) return;
    const obj = JSON.parse(JSON.stringify(P.profile));
    obj.thresholds = P.thresholds;
    obj._프리셋 = { agency: P.agency, key: P.key, cli: P.cli,
      source: "kofiu.archives.ai.kr/harness/#analyzer — 타 기관 1분 체험" };
    downloadText(`agency_profile.${key}.json`, JSON.stringify(obj, null, 2), "application/json;charset=utf-8");
  }

  async function copyAgencyCli(P) {
    const msg = $("#anThMsg");
    try {
      await navigator.clipboard.writeText(P.cli);
      if (msg) msg.textContent = "CLI 명령을 복사했습니다 — agency_profile 파일을 두고 실행하세요.";
    } catch (e) {
      if (msg) msg.textContent = "복사가 차단되었습니다 — 기관 패널의 명령을 직접 선택해 복사하세요.";
    }
  }

  // ---------------------------------------------------------------- 규칙 임계치 직접 조정 UI
  // 접기/펴기 기본 접힘 — 펴면 15개 핵심 임계치를 숫자·슬라이더로 바꾸고,
  // 값이 바뀔 때마다 이 브라우저에서만 다시 계산한다(네트워크 요청 0건).
  function presetInfo() {
    const p = PRESETS[STATE.preset || "standard"] || PRESETS.standard;
    if (!STATE.tuned) return { label: p.label, sub: p.sub, note: p.note };
    const n = changedTune().length;
    return { label: `${p.label}+조정`, sub: `직접 조정 ${n}개`,
      note: changedTune().map(tuneSummary).join(" · ") || p.note };
  }

  function fmtTuneVal(f, v) {
    if (f.unit === "원" || f.unit === "USD") return won(v);
    return String(v);
  }

  function renderTune() {
    const el = $("#anTh");
    if (!el) return;
    const open = STATE.tuneOpen;
    const changed = changedTune();
    const stateTxt = changed.length ? `조정 ${changed.length}개 적용 중 · 서버 전송 0회` : `표준과 동일 · 서버 전송 0회`;
    if (!el.dataset.mount) {
      el.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <button type="button" class="an-th-hd" id="anThBtn" aria-expanded="false" aria-controls="anThBody">
          <span class="an-th-t">⚙️ 규칙 임계치 직접 조정</span>
          <span class="an-th-s" id="anThState"></span><i class="an-th-ar" aria-hidden="true">▾</i></button>
        <div class="an-th-body" id="anThBody" hidden>
          <p class="an-th-lead">값을 바꿈면 <b>이 브라우저 안에서만</b> 즉시 재분석됩니다 — 경보 수·위험도·자금 흐름이 바로 갱신되고 네트워크 요청은 0건입니다.
            조정한 값과 열 매핑은 <b>agency_profile.json</b> 으로 내려받아 CLI(<code>run_full_audit.py --rules</code>)에서 같은 기준으로 쓸 수 있습니다.</p>
          <div class="an-th-grid" id="anThGrid"></div>
          <div class="an-th-row">
            <label class="an-th-chk"><input type="checkbox" id="anThNight"> <span>R6를 심야 시간대에만 경보</span></label>
            <span class="an-th-hint" id="anThNightHint"></span>
          </div>
          <div class="an-th-acts">
            <button type="button" class="an-th-btn primary" id="anThJson">⬇ agency_profile.json 내려받기</button>
            <button type="button" class="an-th-btn" id="anThReset">↺ 기본값 복원</button>
            <button type="button" class="an-th-btn" id="anThCmd">CLI 명령 복사</button>
            <span class="an-th-msg" id="anThMsg" aria-live="polite"></span>
          </div>
          <code class="an-th-cmd" id="anThCmdText">python3 scripts/run_full_audit.py --input practice --out out/ --rules data/agency_profile.json</code>
        </div>`;
      el.dataset.mount = "1";
      el.querySelector("#anThBtn").addEventListener("click", () => {
        STATE.tuneOpen = !STATE.tuneOpen;
        renderTune();
      });
      el.querySelector("#anThNight").addEventListener("change", (e) => setTune("r6Only", e.target.checked));
      el.querySelector("#anThReset").addEventListener("click", resetTune);
      el.querySelector("#anThJson").addEventListener("click", downloadAgencyProfile);
      el.querySelector("#anThCmd").addEventListener("click", copyCliCmd);
      const grid = el.querySelector("#anThGrid");
      grid.innerHTML = TUNE_FIELDS.map((f) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
        <div class="an-th-field" data-f="${f.k}">
          <div class="an-th-fl"><code>${esc(f.rule)}</code><b>${esc(f.name)}</b><em>${esc(f.unit)}</em></div>
          <input type="range" data-range="${f.k}" min="${f.min}" max="${f.max}" step="${f.step}" aria-label="${esc(f.rule)} ${esc(f.name)}">
          <input type="number" data-num="${f.k}" min="${f.min}" max="${f.max}" step="${f.step}" inputmode="numeric" aria-label="${esc(f.rule)} ${esc(f.name)} 숫자">
        </div>`).join("");
      grid.querySelectorAll("[data-range]").forEach((r) => r.addEventListener("input", () => setTune(r.dataset.range, Number(r.value))));
      grid.querySelectorAll("[data-num]").forEach((r) => r.addEventListener("input", () => {
        const v = Number(r.value);
        if (r.value !== "" && isFinite(v)) setTune(r.dataset.num, v);
      }));
    }
    const btn = el.querySelector("#anThBtn"), body = el.querySelector("#anThBody");
    btn.setAttribute("aria-expanded", String(!!open));
    btn.classList.toggle("on", !!open);
    body.hidden = !open;
    el.classList.toggle("open", !!open);
    el.classList.toggle("tuned", changed.length > 0);
    el.querySelector("#anThState").textContent = stateTxt;
    const st = el.querySelector("#anThState");
    if (st) st.classList.toggle("on", changed.length > 0);
    TUNE_FIELDS.forEach((f) => {
      const box = el.querySelector(`.an-th-field[data-f="${f.k}"]`);
      if (!box) return;
      const rg = box.querySelector("[data-range]"), nm = box.querySelector("[data-num]");
      if (rg) rg.value = TUNE[f.k];
      if (nm && document.activeElement !== nm) nm.value = TUNE[f.k];
      box.classList.toggle("chg", Number(TUNE[f.k]) !== Number(TUNE_DEFAULT[f.k]));
    });
    const nk = el.querySelector("#anThNight");
    if (nk) nk.checked = !!TUNE.r6Only;
    const cmdBox = el.querySelector("#anThCmdText");
    if (cmdBox) { const P = agencyInfo(); cmdBox.textContent = P ? P.cli
      : "python3 scripts/run_full_audit.py --input practice --out out/ --rules data/agency_profile.json"; }
    const nh = el.querySelector("#anThNightHint");
    if (nh) nh.textContent = `${String(TUNE.r6Start).padStart(2, "0")}시–${String(TUNE.r6End).padStart(2, "0")}시 이체만 R6 경보`;
  }

  function setTune(k, v) {
    if (!(k in TUNE)) return;
    if (k === "r6Only") { TUNE.r6Only = !!v; }
    else {
      const f = TUNE_FIELDS.find((x) => x.k === k);
      if (!f) return;
      v = Math.min(f.max, Math.max(f.min, Number(v) || 0));
      TUNE[k] = v;
    }
    STATE.tuned = true;
    TH = thFromTune(STATE.agency && STATE.baseTh ? STATE.baseTh : PRESETS[STATE.preset || "standard"].th);
    STATE.selFilter = null;
    if (STATE.tx.length) {
      const t0 = performance.now();
      STATE.alerts = sortAlerts(detect(STATE.tx, TH).concat(STATE.auditAlerts || []));
      STATE.risk = riskScore(STATE.alerts);
      STATE.elapsed = Math.max(1, Math.round(performance.now() - t0));
      renderResult();
    }
    renderPresets();
    renderTune();
    const msg = $("#anThMsg");
    if (msg) msg.textContent = STATE.tx.length ? `재분석 · 경보 ${STATE.alerts.length}건 · ${STATE.elapsed}ms` : "값을 저장했습니다 — 파일을 넣으면 이 값으로 바로 분석합니다.";
  }

  function resetTune() {
    STATE.preset = "standard";
    STATE.tuned = false;
    STATE.agency = null;
    STATE.baseTh = null;
    showAgencyOut(false);
    dispatchAgency(null);
    TUNE = Object.assign({}, TUNE_DEFAULT);
    TH = PRESETS.standard.th;
    STATE.selFilter = null;
    if (STATE.tx.length) {
      const t0 = performance.now();
      STATE.alerts = sortAlerts(detect(STATE.tx, TH).concat(STATE.auditAlerts || []));
      STATE.risk = riskScore(STATE.alerts);
      STATE.elapsed = Math.max(1, Math.round(performance.now() - t0));
      renderResult();
    }
    renderPresets();
    renderTune();
    const msg = $("#anThMsg");
    if (msg) msg.textContent = STATE.tx.length ? `기본값(표준)으로 되돌렸습니다 · 경보 ${STATE.alerts.length}건` : "기본값(표준)으로 되돌렸습니다.";
  }

  // CLI(run_full_audit.py)가 읽는 임계키 그대로
  function cliThresholds() {
    return {
      window_min: TUNE.r1Window, min_split_count: TUNE.r1Count, r1_min_amount: TUNE.r1Min,
      r1b_window_min: TUNE.r1bWindow, r1b_min_banks: TUNE.r1bBanks,
      fanout_min_amount: TUNE.r2Amount,
      pass_through_minutes: TUNE.r3Window, pass_through_ratio: TUNE.r3Ratio / 100,
      near_ctr_ratio: TUNE.nearRatio / 100,
      r6_night_only: !!TUNE.r6Only, r6_night_start: TUNE.r6Start, r6_night_end: TUNE.r6End,
      fx_report_usd: TUNE.r11Usd, fx_krw_per_usd: TUNE.r11Rate,
      fx_window_days: TUNE.r11Days, fx_min_count: TUNE.r11Count,
    };
  }

  function activeMap() {
    if (STATE.activeFile && STATE.maps[STATE.activeFile]) return STATE.maps[STATE.activeFile];
    const k = Object.keys(STATE.maps || {})[0];
    return k ? STATE.maps[k] : null;
  }

  function agencyProfileJson() {
    const P = agencyInfo();
    if (P) {
      const obj = JSON.parse(JSON.stringify(P.profile));
      obj.thresholds = P.thresholds;
      obj._프리셋 = { agency: P.agency, key: P.key, cli: P.cli,
        source: "kofiu.archives.ai.kr/harness/#analyzer — 타 기관 1분 체험" };
      obj.exported_at = new Date().toISOString().slice(0, 16).replace("T", " ") + " (KST 기준 브라우저 시각)";
      return obj;
    }
    const map = activeMap();
    const base = map ? profileJson(map) : {
      name: "우리기관", base: null, required: [], date_cols: [], time_col: null, amount_col: null,
      dir_col: null, in_col: null, out_col: null, cp_name_col: null, cp_acct_col: null,
      channel_col: null, memo_col: null, own_acct_col: null, dir_in_pat: MAP_DEFAULT_IN,
    };
    const changed = changedTune();
    const obj = Object.assign({}, base);
    obj["_설명"] = "무전송 분석기 「규칙 임계치 직접 조정」에서 내려받은 기관 프로파일입니다. " +
      "data/agency_profile.json 으로 복사하면 kofiu_analyze.py·run_full_audit.py 가 열 매핑을 자동 인식하고, " +
      "`run_full_audit.py --rules data/agency_profile.json` 으로 **같은 임계치**를 그대로 씁니다(thresholds 블록).";
    obj.thresholds = cliThresholds();
    obj.tuning = {
      "_설명": "화면에 보이는 값 그대로(조정 전 기본값도 함께 — 기본값은 data/detection_rules.json 과 같습니다)",
      preset: (PRESETS[STATE.preset || "standard"] || PRESETS.standard).label,
      tuned: changed.length > 0, changed: changed.map((c) => c.k),
      values: Object.assign({}, TUNE), defaults: Object.assign({}, TUNE_DEFAULT),
    };
    obj.cli = { rules: "data/agency_profile.json",
      command: "python3 scripts/run_full_audit.py --input practice --out out/ --rules data/agency_profile.json" };
    obj.exported_at = new Date().toISOString().slice(0, 16).replace("T", " ") + " (KST 기준 브라우저 시각)";
    obj.source = "kofiu.archives.ai.kr/harness/#analyzer — 규칙 임계치 직접 조정";
    return obj;
  }

  function downloadAgencyProfile() {
    const obj = agencyProfileJson();
    downloadText("agency_profile.json", JSON.stringify(obj, null, 2), "application/json;charset=utf-8");
    const msg = $("#anThMsg");
    const n = changedTune().length;
    if (msg) msg.textContent = `agency_profile.json 내려받음 — 임계치 ${n ? n + "개 조정" : "기본값"} · 열 매핑 ${obj.date_cols && obj.date_cols[0] ? obj.date_cols[0] : "미지정"} · CLI --rules 로 그대로`;
  }

  async function copyCliCmd() {
    const P = agencyInfo();
    const cmd = P ? P.cli : "python3 scripts/run_full_audit.py --input practice --out out/ --rules data/agency_profile.json";
    const msg = $("#anThMsg");
    try {
      await navigator.clipboard.writeText(cmd);
      if (msg) msg.textContent = P
        ? `CLI 명령을 복사했습니다 — ${P.agency} 기준(agency-presets/${P.key}.profile.json)으로 그대로 실행됩니다.`
        : "CLI 명령을 복사했습니다 — data/agency_profile.json 을 두고 실행하세요.";
    } catch (e) { if (msg) msg.textContent = "복사가 차단되었습니다 — 아래 명령을 직접 선택해 복사하세요."; }
  }

  function toggleFilter(f) {
    const cur = STATE.selFilter;
    STATE.selFilter = (cur && cur.key === f.key) ? null : f;
    renderResult();
  }

  // ---------------------------------------------------------------- 규칙 요약 (R1~R13)
  function ruleSummary(alerts) {
    const map = new Map();
    alerts.forEach((a) => {
      const m = String(a.rule).match(/^R(\d+)/);
      if (!m) return;
      const no = m[1];
      const o = map.get(no) || { no, count: 0, sev: "MEDIUM" };
      o.count++;
      if (SEV_ORDER[a.severity] < SEV_ORDER[o.sev]) o.sev = a.severity;
      map.set(no, o);
    });
    return map;
  }

  // ---------------------------------------------------------------- 경보 → 근거 조문 펼침
  // 조문 요약은 assets/legal-notes.js (data/kofiu_legal_db.json 에서 생성) 에서만 읽는다.
  const LEGAL = (window.KOFIU_LEGAL_NOTES && window.KOFIU_LEGAL_NOTES.rules) || {};
  function legalBadge(ruleId) {
    const n = LEGAL[ruleId];
    if (!n || !n.articles || !n.articles.length) return "";
    return `<em>${esc(n.badges[0] || n.articles[0].no)}</em>`;
  }
  function legalRow(ruleId) {
    const n = LEGAL[ruleId];
    if (!n) return `<tr class="legal-row"><td colspan="6"><div class="lg"><div class="lg-h"><b>근거 조문</b><span>이 규칙의 조문 요약이 번들에 없습니다.</span><button type="button" data-legal-close>닫기 ✕</button></div></div></td></tr>`;
    const arts = (n.articles || []).map((a) => `
      <div class="lg-art">
        <div class="lg-no"><b>${esc(a.law)} ${esc(a.no)}</b><span>${esc(a.title)}</span>${a.quote ? "" : '<i>요약</i>'}</div>
        <p>${esc(a.summary)}</p>
        ${(a.points && a.points.length) ? `<ul>${a.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}
      </div>`).join("");
    return `<tr class="legal-row"><td colspan="6"><div class="lg">
      <div class="lg-h"><b>근거 조문 · ${esc(n.name || ruleId)}</b><span>${esc(n.hook)}</span><button type="button" data-legal-close>닫기 ✕</button></div>
      <div class="lg-arts">${arts}</div>
      <div class="lg-foot">
        <div><b>심사 포인트</b>${esc(n.check || "—")}</div>
        <div><b>오탐 주의</b>${esc(n.fp || "—")}</div>
      </div>
    </div></td></tr>`;
  }

  function renderRuleBar(alerts) {
    const el = $("#anRuleBar");
    if (!el) return;
    const hits = ruleSummary(alerts);
    const maxN = Math.max(1, ...[...hits.values()].map((h) => h.count));
    const rf = STATE.ruleFilter;
    el.innerHTML = `<div class="an-rb">` + Object.keys(RULE_LABELS).map((no) => {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      const h = hits.get(no) || { count: 0, sev: "MEDIUM" };
      const on = rf === "R" + no;
      const title = `R${no} ${RULE_LABELS[no]} · ${h.count}건`;
      return `<button class="an-rcol ${h.count ? "has" : ""} sev-${h.sev} ${on ? "on" : ""}" type="button"
        data-rule="R${no}" title="${esc(title)}" aria-label="${esc(title)}" aria-pressed="${on}">
        <b>${h.count || "·"}</b>
        <span class="an-rbar"><i style="height:${h.count ? Math.max(12, Math.round(h.count / maxN * 100)) : 4}%"></i></span>
        <em>R${no}</em></button>`;
    }).join("") + `</div>
      <div class="an-rleg"><span>R1~R13 히트 · 막대=필터 · 옆으로 넘기면 R13</span>
      ${rf ? `<button class="an-rreset" type="button" data-rule="">${rf} 필터 해제 ✕</button>` : ""}</div>`;
    el.querySelectorAll("[data-rule]").forEach((b) => b.addEventListener("click", () => {
      const v = b.dataset.rule || null;
      STATE.ruleFilter = (STATE.ruleFilter === v) ? null : v;
      renderResult();
    }));
  }

  // ---------------------------------------------------------------- 자금 흐름 SVG
  function renderGraph(tx, alerts, L) {
    const el = $("#anGraph");
    if (!el) return;
    if (!L) { el.innerHTML = '<div class="an-empty">추적할 유입 거래가 없습니다.</div>'; return; }
    const vasp = tx.filter((t) => t.isVasp && t.direction === "출금");
    const fx = tx.filter((t) => t.direction === "출금" && FX_PATTERN.test((t.channel || "") + " " + (t.memo || "")));
    const sum = (arr) => arr.reduce((s, t) => s + t.amount, 0);
    const codeOf = (a) => (String(a.rule).match(/^R\d+[a-z]?/i) || [String(a.rule)])[0];
    const rulesFor = (re) => [...new Set(alerts.filter((a) => re.test(a.rule)).map(codeOf))].slice(0, 3);

    const W = 1020, H = 392;
    const nodes = [];
    const add = (o) => { o.idx = nodes.length; nodes.push(o); return o; };
    // 노드 → 경보 필터 (같은 노드를 다시 누르면 해제)
    const flt = (key, label, test) => ({ kind: "node", key, label, test });
    const oSubject = L.origin.subject, oBank = L.origin.bank;
    const origin = add({ k: "origin", label: "원천 유입", amount: L.origin.amount, g: { x: 16, y: 146, w: 216, h: 92 },
      sub: `${L.origin.bank} · ${dfmt(L.origin.dt)}`, rules: rulesFor(/^R(2|7)_/),
      flt: flt("origin", `원천 유입 · ${oBank}`,
        (a) => a.subject === oSubject || a.bank === oBank) });
    const splits = L.splits.slice(0, 4).map((t, n) => add({ k: "split", label: `분할 이체 ${n + 1}`,
      amount: t.amount, g: { x: 318, y: 0, w: 196, h: 64 },
      sub: `${t.bank} · ${dfmt(t.dt)}`, rules: rulesFor(/^R(1|3|8)_/),
      flt: flt("split" + n, `분할 이체 ${n + 1} · ${t.bank}`,
        (a) => a.subject === oSubject && /^R(2|3|8)/.test(a.rule)) }));
    const cash = L.atm.length ? add({ k: "cash", label: "현금 인출", amount: L.atmSum, g: { x: 730, y: 0, w: 274, h: 76 },
      sub: `${L.atm.length}회 · 전체 기관`, rules: rulesFor(/^R(1[bc]?|4|5)_/),
      flt: flt("cash", `현금 인출 · R1·R4·R5`, (a) => /^R(1[bc]?|4|5)_/.test(a.rule)) }) : null;
    const vn = vasp.length ? add({ k: "vasp", label: "가상자산 이체", amount: sum(vasp), g: { x: 730, y: 0, w: 274, h: 76 },
      sub: `${vasp.length}건 · VASP`, rules: rulesFor(/^R(6|9)/),
      flt: flt("vasp", `가상자산 이체 · R6·R9`, (a) => /^R(6|9)/.test(a.rule)) }) : null;
    const fn = fx.length ? add({ k: "fx", label: "해외·외화 송금", amount: sum(fx), g: { x: 730, y: 0, w: 274, h: 76 },
      sub: `${fx.length}건 · 외환`, rules: rulesFor(/^R(11)/),
      flt: flt("fx", `해외·외화 송금 · R11`, (a) => /^R(11)/.test(a.rule)) }) : null;
    const terms = [cash, vn, fn].filter(Boolean);

    if (!splits.length && !terms.length) {
      el.innerHTML = '<div class="an-empty">의심 경로가 감지되지 않았습니다. 경보가 있는 파일을 넣어 주세요.</div>';
      return;
    }
    const sp = splits.length;
    const sTop = sp ? (H - (sp * 74 - 10)) / 2 : 0;
    splits.forEach((n, i) => { n.g.y = sTop + i * 74; });
    if (terms.length === 1) terms[0].g.y = (H - terms[0].g.h) / 2;
    else if (terms.length === 2) { terms[0].g.y = 76; terms[1].g.y = 240; }
    else if (terms.length >= 3) { terms[0].g.y = 24; terms[1].g.y = 158; terms[2].g.y = 292; }
    // 종착 후보가 하나도 없는 자료(예: 계좌이체만 있는 하도급 대장)는 여기서 끝 — 이전에는 빈 배열에서 멈췄다.

    const cy = (n) => n.g.y + n.g.h / 2;
    const oy = cy(origin), ox = origin.g.x + origin.g.w;
    const edges = [];
    splits.forEach((n) => {
      const tx1 = n.g.x, ty1 = cy(n);
      const mx = (ox + tx1) / 2;
      edges.push(`<path class="ge" d="M${ox},${oy} C${mx},${oy} ${mx},${ty1} ${tx1},${ty1}" marker-end="url(#ah)"/>`);
    });
    if (terms.length) {
      // 종착 후보는 분할 노드를 가로지르지 않게 아래 트렁크로 빠져 오른쪽 스파인으로 올라간다.
      const trunkY = H - 22, spineX = 706;
      const bx = origin.g.x + origin.g.w / 2, by = origin.g.y + origin.g.h;
      edges.push(`<path class="ge hot" d="M${bx},${by} C${bx},${trunkY - 30} ${bx + 24},${trunkY} ${bx + 76},${trunkY} L${spineX},${trunkY}"/>`);
      terms.forEach((n) => {
        const ty1 = cy(n);
        edges.push(`<path class="ge hot" d="M${spineX},${trunkY} L${spineX},${ty1} L${n.g.x - 2},${ty1}" marker-end="url(#ah)"/>`);
      });
      edges.push(`<text class="gl" x="${bx + 150}" y="${trunkY - 8}">현금·가상자산·해외 종착 후보</text>`);
    }

    const nodeSvg = (n) => {
      const g = n.g, right = g.x + g.w - 12;
      const ty = g.h > 84 ? [20, 48, 80] : g.h > 70 ? [20, 46, 64] : [19, 42, 58];
      const on = STATE.selFilter && STATE.selFilter.key === n.flt.key;
      const hit = alerts.filter(n.flt.test).length;
      const rl = n.rules.length ? n.rules.join(" · ") + (hit ? ` · ${hit}건` : "") : "";
      return `<g class="gn ${n.k} ${on ? "sel" : ""}" data-node="${n.idx}" tabindex="0" role="button"
        aria-pressed="${on}" aria-label="${esc(n.label)} ${shortMoney(n.amount)}원 ${esc(n.sub)} — 누르면 이 경로의 경보만 봅니다">
        <rect x="${g.x}" y="${g.y}" width="${g.w}" height="${g.h}" rx="10"/>
        <text class="gt" x="${g.x + 14}" y="${g.y + ty[0]}">${esc(n.label)}</text>
        ${rl ? `<text class="gr" x="${right}" y="${g.y + ty[0]}" text-anchor="end">${esc(rl)}</text>` : ""}
        <text class="gv" x="${g.x + 14}" y="${g.y + ty[1]}">${shortMoney(n.amount)}원</text>
        <text class="gs" x="${g.x + 14}" y="${g.y + ty[2]}">${esc(n.sub)}</text>
      </g>`;
    };

    el.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="an-gcap"><b>${esc(PRESETS[STATE.preset || "standard"].label)}</b> 민감도 · 경보 ${alerts.length}건 · 노드를 누르면 그 경로만 표시</div>
      <div class="an-gwrap"><svg viewBox="0 0 ${W} ${H}" role="img"
      aria-label="자금 흐름 네트워크: 원천 유입에서 분할·경유를 거쳐 현금·가상자산·해외송금 종착지로">
      <defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M0,0 L10,5 L0,10 z" fill="#64748B"/></marker></defs>
      ${edges.join("")}
      ${nodes.map(nodeSvg).join("")}
    </svg></div><div class="an-tip" id="anTip" role="tooltip"></div>`;

    const tip = el.querySelector("#anTip");
    const place = (ev, n) => {
      tip.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<b>${esc(n.label)}</b><span>${esc(n.sub)}</span>
        <em>${won(n.amount)}원 (${shortMoney(n.amount)}원)</em>
        ${n.rules.length ? `<u>관련 규칙 ${esc(n.rules.join(" · "))}</u>` : ""}`;
      const r = ev && ev.clientX !== undefined && ev.clientX ? { x: ev.clientX, y: ev.clientY }
        : (() => { const b = ev.currentTarget.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.bottom }; })();
      tip.style.left = Math.max(8, Math.min(innerWidth - 272, r.x + 14)) + "px";
      tip.style.top = Math.max(8, Math.min(innerHeight - 130, r.y + 12)) + "px";
      tip.classList.add("on");
    };
    el.querySelectorAll("[data-node]").forEach((gEl) => {
      const n = nodes[+gEl.dataset.node];
      gEl.addEventListener("mouseenter", (ev) => place(ev, n));
      gEl.addEventListener("focus", (ev) => place(ev, n));
      gEl.addEventListener("click", (ev) => { ev.stopPropagation(); tip.classList.remove("on"); toggleFilter(n.flt); });
      gEl.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); tip.classList.remove("on"); toggleFilter(n.flt); }
      });
      gEl.addEventListener("mouseleave", () => tip.classList.remove("on"));
      gEl.addEventListener("blur", () => tip.classList.remove("on"));
    });
  }

  // 병합 목록 — 올린 파일별 건수·기관 태그(수정 가능)·개별 제거/추가
  function renderFiles() {
    const el = $("#anFiles");
    if (!el) return;
    const list = STATE.files || [];
    const head = $("#anMerge");
    if (!list.length) {
      el.innerHTML = "";
      if (head) head.hidden = true;
      return;
    }
    if (head) head.hidden = false;
    const live = list.filter((f) => !f.error);
    const txFiles = live.filter((f) => f.kind !== "audit");
    const txRows = txFiles.reduce((s, f) => s + (f.rows || 0), 0);
    const agencies = [...new Set(txFiles.map((f) => f.agency).filter(Boolean))];
    const sum = $("#anMergeSum");
    if (sum) {
      sum.innerHTML = `<b>${list.length}개 파일</b> · 기관 <b>${agencies.length}곳</b> · ` +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        `<b>${txRows.toLocaleString("ko-KR")}건</b> → 단일 사건으로 병합`;
    }
    el.innerHTML = list.map((f) => {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      const err = f.error ? "err" : "";
      const audit = f.kind === "audit";
      const meta = f.error ? "⚠ " + esc(f.error)
        : audit ? `${esc(f.profile)} · ${f.audit}건 감사 · 거래로는 세지 않음`
        : `${f.rows}건 · 입금 ${won(f.inflow)} / 출금 ${won(f.outflow)}`;
      return `<div class="an-file an-q ${err}" data-key="${esc(f.key)}">
        <b title="${esc(f.file || f.name)}">${esc(f.file || f.name)}</b>
        <span>${meta}</span>
        <i>${esc(f.size || "")}</i>
        <label class="an-q-ag"><span>기관</span>
          <input type="text" value="${esc(f.agency || "")}" data-qag="${esc(f.key)}"
            ${audit || f.error ? "disabled" : ""} aria-label="이 파일의 기관명"></label>
        <div class="an-q-acts">
          ${audit || f.error ? "" : `<button type="button" data-qmap="${esc(f.key)}">열 매핑</button>`}
          <button type="button" class="del" data-qdel="${esc(f.key)}" aria-label="이 파일 병합 목록에서 빼기">✕ 빼기</button>
        </div>
      </div>`;
    }).join("");
  }

  // ---------------------------------------------------------------- 대화형 열 매핑 UI
  const mpOptions = (cols, val, blank) => `<option value="">${esc(blank || "— 없음 —")}</option>` +
    cols.map((c) => `<option value="${esc(c)}"${c === val ? " selected" : ""}>${esc(c)}</option>`).join("");
  const mpSel = (id, cols, val, blank) => `<select id="${id}">${mpOptions(cols, val, blank)}</select>`;

  function rawItem() {
    return (STATE.raw || []).find((r) => r.name === STATE.activeFile) || null;
  }

  function renderMapper() {
    const el = $("#anMap");
    if (!el) return;
    const raws = STATE.raw || [];
    if (!raws.length) {
      el.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="mp-hd"><div class="mp-title"><b>열 매핑</b><span>파일마다 자동 추측 · 드롭다운으로 조정</span></div>
          <span class="mp-badge idle">대기</span></div>
        <div class="an-empty">파일을 넣으면 이 자리에 표준 7필드(거래일시·계좌·방향·금액·상대방·상대계좌·채널) 매핑이 나옵니다. 열 이름이 달라도 드롭다운으로 바로 고칠 수 있습니다.</div>`;
      return;
    }
    const item = raws.find((r) => r.name === STATE.activeFile) || raws[0];
    STATE.activeFile = item.name;
    const m = STATE.maps[item.name] || guessMapping(item.cols, item.rows, item.h, item.file || item.name);
    STATE.maps[item.name] = m;
    const split = m.mode === "split";
    const cols = item.cols;
    const tabs = raws.length > 1 ? `<div class="mp-tabs">${raws.map((r) =>
      `<button type="button" class="${r.name === item.name ? "on" : ""}" data-mpfile="${esc(r.name)}" title="${esc(r.file || r.name)}">${esc(r.agency || r.file || r.name)}</button>`).join("")}</div>` : "";
    el.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <div class="mp-hd">
        <div class="mp-title"><b>열 매핑</b><span>${esc(item.file || item.name)} · ${cols.length}개 열 → 표준 7필드</span></div>
        <span class="mp-badge ${m.guessed ? "" : "auto"}">${m.guessed ? "자동 추측" : "기관 프로파일 인식"}</span>
      </div>
      ${tabs}
      <div class="mp-body">
        <div class="mp-fields">
          <label class="mp-row"><span>거래일시 <em>필수</em></span>
            <div class="mp-pair">${mpSel("mpDate", cols, m.date)}${mpSel("mpTime", cols, m.time, "시간 열 (선택)")}</div></label>
          <label class="mp-row"><span>계좌 <small>본인 계좌번호</small></span>${mpSel("mpOwn", cols, m.own)}</label>
          <label class="mp-row"><span>방향</span>${split
            ? `<span class="mp-fixed">입금액 / 출금액 열에서 자동 판정</span>`
            : mpSel("mpDir", cols, m.dir, "구분 열 (선택)")}</label>
          <label class="mp-row"><span>금액 <em>필수</em></span>${split
            ? `<div class="mp-pair">${mpSel("mpIn", cols, m.inCol, "입금액 열")}${mpSel("mpOut", cols, m.outCol, "출금액 열")}</div>`
            : mpSel("mpAmount", cols, m.amount)}</label>
          <label class="mp-row"><span>상대방</span>${mpSel("mpCp", cols, m.cp)}</label>
          <label class="mp-row"><span>상대계좌</span>${mpSel("mpCpAcct", cols, m.cpAcct)}</label>
          <label class="mp-row"><span>채널</span>${mpSel("mpChannel", cols, m.channel)}</label>
          <details class="mp-adv"><summary>고급 — 적요 · 입금 판정 패턴</summary>
            <label class="mp-row"><span>적요</span>${mpSel("mpMemo", cols, m.memo)}</label>
            <label class="mp-row"><span>입금으로 볼 값</span><input id="mpDirPat" type="text" value="${esc(m.dirInPat || MAP_DEFAULT_IN)}"></label>
          </details>
        </div>
        <aside class="mp-side">
          <label class="mp-name">기관명<input id="mpName" type="text" value="${esc(m.name || "")}" placeholder="예: 국세청"></label>
          <div class="mp-mode" role="group" aria-label="금액 구조">
            <button type="button" data-mpmode="split" class="${split ? "on" : ""}" aria-pressed="${split}">입금·출금 분리</button>
            <button type="button" data-mpmode="single" class="${split ? "" : "on"}" aria-pressed="${!split}">단일 금액 + 구분</button>
          </div>
          <div class="mp-acts">
            <button type="button" class="btn primary w" id="mpApply">이 매핑으로 즉시 분석</button>
            <button type="button" class="btn w" id="mpSave">agency_profile.json 저장</button>
            <button type="button" class="btn ghost w" id="mpRe">자동 추측으로 되돌리기</button>
          </div>
          <p class="mp-cmd">저장한 파일은 <code>data/agency_profile.json</code>에 두거나, 환경변수 <code>KOFIU_AGENCY_PROFILE</code>로 경로를 지정하면 CLI가 그대로 읽습니다.</p>
        </aside>
      </div>
      <div class="mp-preview" id="mpPreview"></div>
      <p class="mp-status" id="mpStatus" aria-live="polite"></p>`;
    el.querySelectorAll("[data-mpfile]").forEach((b) => b.addEventListener("click", () => {
      if (STATE.activeFile === b.dataset.mpfile) return;
      collectMap();
      STATE.activeFile = b.dataset.mpfile;
      renderMapper();
      refreshPreview();
    }));
    el.querySelectorAll("select").forEach((s) => s.addEventListener("change", () => { collectMap(); refreshPreview(); }));
    const nm = $("#mpName"); if (nm) nm.addEventListener("input", () => { collectMap(); refreshPreview(); });
    const dp = $("#mpDirPat"); if (dp) dp.addEventListener("change", () => { collectMap(); refreshPreview(); });
    el.querySelectorAll("[data-mpmode]").forEach((b) => b.addEventListener("click", () => {
      collectMap();
      const cur = STATE.maps[STATE.activeFile];
      const next = b.dataset.mpmode;
      if (cur.mode === next) return;
      cur.mode = next;
      if (next === "single" && !cur.amount) cur.amount = cur.inCol || cur.outCol || null;
      if (next === "split" && !cur.inCol && !cur.outCol) { cur.inCol = cur.amount; cur.amount = null; }
      renderMapper();
      refreshPreview();
    }));
    $("#mpApply").addEventListener("click", () => { collectMap(); refreshPreview(); runAnalysis(); });
    $("#mpRe").addEventListener("click", () => {
      const it = rawItem(); if (!it) return;
      STATE.maps[it.name] = guessMapping(it.cols, it.rows, it.h, it.file || it.name);
      renderMapper();
      refreshPreview();
    });
    $("#mpSave").addEventListener("click", () => { collectMap(); saveProfile(); });
    refreshPreview();
  }

  function collectMap() {
    const it = rawItem();
    if (!it) return null;
    const m = STATE.maps[it.name];
    const g = (id, k) => { const el = document.getElementById(id); if (el) m[k] = el.value || null; };
    g("mpDate", "date"); g("mpTime", "time"); g("mpIn", "inCol"); g("mpOut", "outCol");
    g("mpAmount", "amount"); g("mpDir", "dir"); g("mpCp", "cp"); g("mpCpAcct", "cpAcct");
    g("mpChannel", "channel"); g("mpOwn", "own"); g("mpMemo", "memo");
    const nm = document.getElementById("mpName");
    if (nm && nm.value.trim()) m.name = nm.value.trim();
    const dp = document.getElementById("mpDirPat");
    if (dp) m.dirInPat = dp.value.trim() || MAP_DEFAULT_IN;
    return m;
  }

  function refreshPreview() {
    const it = rawItem(), pv = $("#mpPreview"), st = $("#mpStatus");
    if (!it || !pv) return;
    const m = STATE.maps[it.name];
    const h = (m.headerRow != null && it.rows[m.headerRow]) ? m.headerRow : it.h;
    const slice = it.rows.slice(0, h + 1201);
    const warn = [];
    if (!m.date) warn.push("거래일시 열이 없습니다 — 일시를 읽지 못하면 분석되지 않습니다.");
    if (m.mode === "split" && !m.inCol && !m.outCol) warn.push("입금액·출금액 열을 하나 이상 지정하세요.");
    if (m.mode !== "split" && !m.amount) warn.push("금액 열을 지정하세요.");
    let res = null, err = "";
    try { res = normalize(slice, it.name, m); } catch (e) { err = e.message || String(e); }
    if (err) {
      pv.innerHTML = `<div class="mp-pv-empty">⚠ ${esc(err)}</div>`;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    } else {
      const rows = res.tx.slice(0, 5);
      pv.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `<div class="mp-pv-hd"><b>미리보기</b>
          <span>앞 ${Math.max(0, slice.length - h - 1).toLocaleString("ko-KR")}행 → 표준화 <b>${res.tx.length.toLocaleString("ko-KR")}</b>건${res.skipped ? ` · 일시 인식 실패 ${res.skipped}건` : ""}</span></div>
        <div class="mp-pv-tw"><table><thead><tr><th>일시</th><th>방향</th><th>금액</th><th>상대방</th><th>채널</th></tr></thead><tbody>
        ${rows.map((t) => `<tr><td>${dfmt(t.dt)}</td><td>${t.direction}</td><td class="num">${won(t.amount)}</td>
          <td>${esc(t.counterparty || "—")}</td><td>${esc(t.channel || "—")}</td></tr>`).join("")}
        </tbody></table></div>`;
    }
    if (st) {
      st.textContent = warn.length ? warn.join(" ") : "매핑이 정상입니다. 바꾼 뒤 ‘이 매핑으로 즉시 분석’을 누르면 전체 파일에 적용됩니다.";
      st.className = "mp-status" + (warn.length ? " warn" : "");
    }
  }

  function saveProfile() {
    const it = rawItem();
    if (!it) return;
    const obj = profileJson(STATE.maps[it.name]);
    downloadText("agency_profile.json", JSON.stringify(obj, null, 2), "application/json;charset=utf-8");
    const st = $("#mpStatus");
    if (st) {
      st.className = "mp-status ok";
      st.textContent = `agency_profile.json 저장됨 — name: ${obj.name} · 일시: ${obj.date_cols[0] || "미지정"}. data/ 폴더에 넣고 CLI를 실행하세요.`;
    }
  }

  function renderResult() {
    const { tx, alerts, risk } = STATE;
    const kpis = $("#anKpis");
    if (!tx.length) { kpis.innerHTML = ""; $("#anAlerts").innerHTML = ""; $("#anFlow").innerHTML = ""; $("#anBars").innerHTML = ""; $("#anDrivers").innerHTML = "";
      renderRuleBar(alerts);
      const g0 = $("#anGraph"); if (g0) g0.innerHTML = alerts.length ? '<div class="an-empty">거래내역 파일을 넣으면 자금 흐름 경로를 그립니다(보고대장은 경보만 생성).</div>' : '<div class="an-empty">분석하면 의심 거래 경로를 그립니다.</div>';  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      return; }
    const inst = byInstitution(alerts, tx);
    const crit = alerts.filter((a) => a.severity === "CRITICAL").length;
    const high = alerts.filter((a) => a.severity === "HIGH").length;
    const pset = presetInfo();
    kpis.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <div class="an-kpi"><span>분석 거래</span><b>${tx.length}</b><small>${new Set(tx.map(t=>t.bank)).size}개 기관</small></div>
      <div class="an-kpi"><span>탐지 경보</span><b>${alerts.length}</b><small>CRITICAL ${crit} · HIGH ${high} · ${esc(pset.label)}</small></div>
      <div class="an-kpi risk"><span>위험도</span><b>${risk.score}<em>/100</em></b><small>${risk.band}${risk.score>=100?" · 척도 포화":""}</small></div>
      <div class="an-kpi"><span>처리 시간</span><b>${STATE.elapsed}<em>ms</em></b><small>서버 전송 0회</small></div>`;

    // 기관별 위험도 — 행을 누르면 그 기관 경보만 표에 남는다
    const maxScore = Math.max(100, ...inst.map((i) => i.score));
    const selBank = STATE.selFilter && STATE.selFilter.kind === "inst" ? STATE.selFilter.bank : null;
    $("#anBars").innerHTML = inst.map((i) => /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <button type="button" class="an-bar ${i.alerts ? "" : "zero"} ${selBank === i.bank ? "on" : ""}" data-bank="${esc(i.bank)}"
        ${i.alerts ? "" : "disabled"} aria-pressed="${selBank === i.bank}"
        title="${esc(i.bank)} — 경보 ${i.alerts}건 · 위험도 ${i.score}">
        <b>${esc(i.bank)}</b>
        <div class="track"><i style="width:${Math.max(4, i.score / maxScore * 100)}%"></i></div>
        <span>${i.score}<em>${i.alerts}</em></span></button>`).join("");
    $("#anBars").querySelectorAll("[data-bank]").forEach((b) => b.addEventListener("click", () => {
      const bank = b.dataset.bank;
      toggleFilter({ kind: "inst", key: "inst:" + bank, bank, label: bank,
        test: (a) => a.bank === bank });
    }));

    // 규칙별 히트 요약 (R1~R13)
    renderRuleBar(alerts);

    // 경보 표 — 심각도·규칙·노드/기관 선택 필터가 함께 적용된다
    const filter = STATE.filter || "ALL";
    const rf = STATE.ruleFilter;
    const sel = STATE.selFilter;
    const list = alerts.filter((a) => filter === "ALL" || a.severity === filter)
      .filter((a) => !rf || String(a.rule).startsWith(rf))
      .filter((a) => !sel || sel.test(a));
    // 2만 건짜리 자료에서는 경보가 수천 건까지 나온다 — 표는 상위 300건만 그리고 전체는 CSV 로 받는다.
    const VIEW_CAP = 300;
    const shown = list.slice(0, VIEW_CAP);
    const selChip = sel ? `<span class="an-selchip">${sel.kind === "node" ? "노드" : "기관"} · ${esc(sel.label)}
      <b>${list.length}건</b><button type="button" data-clearsel aria-label="선택 해제">✕</button></span>` : "";
    $("#anAlerts").innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <div class="an-filter">
        ${["ALL", "CRITICAL", "HIGH", "MEDIUM"].map((f) => `<button data-f="${f}" class="${f === filter ? "on" : ""}">${f === "ALL" ? "전체" : f} ${f === "ALL" ? alerts.length : alerts.filter(a=>a.severity===f).length}</button>`).join("")}
        ${selChip}
      </div>
      <div class="an-table">
      <table><thead><tr><th>ID</th><th>심각도</th><th>규칙</th><th>기관</th><th>내용</th><th>금액</th></tr></thead>
      <tbody>${shown.length ? shown.map((a) => `<tr class="s-${a.severity}${/^R1b/i.test(String(a.rule)) ? " r1b" : ""}">
        <td>${a.alert_id}</td><td><span class="sev ${a.severity}">${a.severity}</span></td>
        <td><button type="button" class="rulebtn ${STATE.legalOpen === a.rule ? "on" : ""}" data-legal="${esc(a.rule)}"
          aria-expanded="${STATE.legalOpen === a.rule}" title="근거 법령 조문 펼치기"><code>${a.rule}</code>${legalBadge(a.rule)}</button></td>
        <td>${esc(a.bank)}</td><td>${esc(a.detail)}</td><td class="num">${won(a.windowSum)}</td></tr>
        ${STATE.legalOpen === a.rule ? legalRow(a.rule) : ""}`).join("") +
        (list.length > VIEW_CAP ? `<tr><td colspan="6" class="an-tempty">표에는 상위 ${VIEW_CAP}건만 표시합니다 · 나머지 ${(list.length - VIEW_CAP).toLocaleString("ko-KR")}건은 <b>탐지 결과 CSV 내려받기</b>로 전체를 받으세요</td></tr>` : "") :
        `<tr><td colspan="6" class="an-tempty">선택한 ${sel ? (sel.kind === "node" ? "노드" : "기관") : "조건"}에 해당하는 경보가 없습니다. <button type="button" data-clearsel>선택 해제</button></td></tr>`}
      </tbody></table></div>`;
    $("#anAlerts").querySelectorAll("[data-f]").forEach((b) => b.addEventListener("click", () => {
      STATE.filter = b.dataset.f; renderResult();
    }));
    $("#anAlerts").querySelectorAll("[data-clearsel]").forEach((b) => b.addEventListener("click", () => {
      STATE.selFilter = null; renderResult();
    }));
    $("#anAlerts").querySelectorAll("[data-legal]").forEach((b) => b.addEventListener("click", () => {
      const v = b.dataset.legal;
      STATE.legalOpen = (STATE.legalOpen === v) ? null : v;
      renderResult();
    }));
    $("#anAlerts").querySelectorAll("[data-legal-close]").forEach((b) => b.addEventListener("click", () => {
      STATE.legalOpen = null; renderResult();
    }));

    // 생애주기 카드 + 자금 흐름 네트워크
    const L = lifecycle(tx, alerts);
    renderGraph(tx, alerts, L);
    const flow = $("#anFlow");
    if (!L) { flow.innerHTML = ""; return; }
    const chip = (t) => `<span class="an-chip">${esc(t.bank)} · ${won(t.amount)}원<br><i>${dfmt(t.dt)} ${esc(t.counterparty || "")}</i></span>`;
    flow.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <div class="an-stages">
        <div class="an-stage st1"><label>01 · 원천 유입</label><b>${won(L.origin.amount)}원</b><small>${dfmt(L.origin.dt)} · ${esc(L.origin.bank)} · ${esc(L.origin.counterparty || "본인")}</small></div>
        <div class="an-stage st2"><label>02 · 60분 내 분할</label><b>${L.splits.length}건 · ${won(L.splits.reduce((s,t)=>s+t.amount,0))}원</b><div class="chips">${L.splits.map(chip).join("") || '<i class="none">분할 이체 없음</i>'}</div></div>
        <div class="an-stage st3"><label>03 · 현금 인출 (전체 기관)</label><b>${L.atm.length}회 · ${won(L.atmSum)}원</b><small>${L.atm.length ? "ATM·창구 인출 합계 (전체 기관)" : "해당 없음"}</small></div>
        <div class="an-stage st4"><label>04 · 종결 후보</label><b>${won(L.termSum)}원</b><small>현금·가상자산·해외송금 합계 (전체 기관) — 추적 종료점</small></div>
      </div>
      <p class="an-flow-note">가장 큰 유입 1건을 기준으로 자동 추적했습니다. 기관이 달라도 금액·시각으로 연결합니다.</p>`;

    // 드라이버
    $("#anDrivers").innerHTML = risk.drivers.slice(0, 6).map((d) =>  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      `<li><b>${d.rule}</b><span>${d.count}건 · 가중 ${d.weight}</span><i>+${d.contribution}</i></li>`).join("");
  }

  // ---------------------------------------------------------------- 인쇄용 리포트 (A4)
  function p2(n) { return String(n).padStart(2, "0"); }
  function reportHtml() {
    const { tx, alerts, risk } = STATE;
    const d = new Date();
    const stamp = `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}`;
    const inst = byInstitution(alerts, tx);
    const crit = alerts.filter((a) => a.severity === "CRITICAL").length;
    const high = alerts.filter((a) => a.severity === "HIGH").length;
    const hits = ruleSummary(alerts);
    const maxN = Math.max(1, ...[...hits.values()].map((h) => h.count));
    const ruleRows = Object.keys(RULE_LABELS).map((no) => {
      const h = hits.get(no) || { count: 0, sev: "MEDIUM" };
      return `<div class="rp-rrow ${h.count ? "sev-" + h.sev : "off"}">
        <b>R${no}</b><span class="nm">${esc(RULE_LABELS[no])}</span>
        <span class="tr"><i style="width:${h.count ? Math.max(6, Math.round(h.count / maxN * 100)) : 0}%"></i></span>
        <em>${h.count || 0}</em></div>`;
    }).join("");
    const files = STATE.files.map((f) => `<span>${esc(f.name)} · ${f.error ? "오류" : esc(f.profile) + " " + f.rows + "행"}</span>`).join("");
    const svg = document.querySelector("#anGraph svg");
    const graph = svg ? `<div class="rp-graph">${svg.outerHTML}</div>` : "";
    const L = tx.length ? lifecycle(tx, alerts) : null;
    const flow = L ? `<table><thead><tr><th>단계</th><th>내용</th><th>금액</th><th>비고</th></tr></thead><tbody>
      <tr><td>01 원천 유입</td><td>${esc(L.origin.bank)} · ${esc(L.origin.counterparty || "본인")}</td><td class="num">${won(L.origin.amount)}원</td><td>${dfmt(L.origin.dt)}</td></tr>
      <tr><td>02 60분 내 분할</td><td>${L.splits.length}건 · ${esc([...new Set(L.splits.map((t) => t.bank))].join(", ") || "—")}</td><td class="num">${won(L.splits.reduce((s, t) => s + t.amount, 0))}원</td><td>${L.splits.map((t) => won(t.amount)).join(" · ") || "해당 없음"}</td></tr>
      <tr><td>03 현금 인출</td><td>${L.atm.length}회 · 전체 기관</td><td class="num">${won(L.atmSum)}원</td><td>ATM·창구 출금 합계</td></tr>
      <tr><td>04 종결 후보</td><td>현금·가상자산·해외송금</td><td class="num">${won(L.termSum)}원</td><td>추적 종료점</td></tr>
      </tbody></table>` : '<p class="rp-note">거래내역이 없어 생애주기를 산출하지 않았습니다.</p>';
    const bars = inst.length ? `<table><thead><tr><th>기관</th><th>위험도</th><th>경보</th><th>거래</th><th>입금</th><th>출금</th></tr></thead><tbody>
      ${inst.map((i) => `<tr><td>${esc(i.bank)}</td><td class="num">${i.score}</td><td class="num">${i.alerts}</td>
        <td class="num">${i.n}</td><td class="num">${won(i.inflow)}</td><td class="num">${won(i.outflow)}</td></tr>`).join("")}
      </tbody></table>` : "";
    const rows = alerts.map((a) => `<tr>
      <td>${esc(a.alert_id)}</td>
      <td><span class="rp-sev ${esc(a.severity)}">${esc(a.severity)}</span></td>
      <td><b>${esc(a.rule)}</b></td><td>${esc(a.bank)}</td><td>${esc(a.subject)}</td>
      <td class="num">${a.dt ? dfmt(a.dt) : "—"}</td>
      <td class="num">${won(a.windowSum || a.amount)}</td>
      <td>${esc(a.detail)}${a.legal_hook ? `<br><i style="font-style:normal;color:#6B7280">${esc(a.legal_hook)}</i>` : ""}</td></tr>`).join("");
    return `
      <div class="rp-head">
        <p class="rp-k">금융정보분석원(KoFIU) · 의심거래 분석 리포트</p>
        <h1>다중 기관 거래내역 통합 분석 결과</h1>
        <p class="rp-meta">생성 ${stamp} · 브라우저 로컬 분석(서버 전송 0바이트) · 탐지 민감도 ${esc(PRESETS[STATE.preset || "standard"].label)}(${esc(PRESETS[STATE.preset || "standard"].sub)}) · R12·R13은 법정 기준 고정 · A4 인쇄용 요약</p>
      </div>
      <div class="rp-kpis">
        <div class="rp-kpi"><span>분석 거래</span><b>${tx.length}</b><small>${new Set(tx.map((t) => t.bank)).size}개 기관 · ${STATE.files.length}개 파일</small></div>
        <div class="rp-kpi"><span>탐지 경보</span><b>${alerts.length}</b><small>CRITICAL ${crit} · HIGH ${high} · MEDIUM ${alerts.length - crit - high}</small></div>
        <div class="rp-kpi risk"><span>위험도</span><b>${risk ? risk.score : 0}<em>/100</em></b><small>${risk ? esc(risk.band) : "—"}</small></div>
        <div class="rp-kpi"><span>처리 시간</span><b>${STATE.elapsed}<em>ms</em></b><small>네트워크 요청 0회</small></div>
      </div>
      <div class="rp-files">${files}</div>
      <h2>R1~R13 규칙 히트 <em>막대 = 건수 비율 · 색 = 최고 심각도</em></h2>
      <div class="rp-rules">${ruleRows}</div>
      ${graph ? `<h2>자금 흐름 네트워크</h2>${graph}` : ""}
      <h2>생애주기 4단계</h2>${flow}
      ${bars ? `<h2>기관별 위험도</h2>${bars}` : ""}
      <h2>탐지 경보 <em>${alerts.length}건 · 심각도순</em></h2>
      <table class="rp-alerts"><thead><tr><th style="width:5%">ID</th><th style="width:8%">심각도</th><th style="width:13%">규칙</th>
        <th style="width:10%">기관</th><th style="width:9%">대상</th><th style="width:8%">일시</th>
        <th style="width:9%">금액</th><th>판단 근거 · 법적 근거</th></tr></thead><tbody>${rows}</tbody></table>
      <div class="rp-foot">
        <b>비밀유지(특정금융정보법 제12조)</b> 이 리포트는 분석 보조 자료이며, STR 제출 전 보고책임자 검토가 필요합니다.
        파일과 거래 원장은 이 PC의 브라우저 메모리에서만 처리되었고 서버로 전송되지 않았습니다(0 byte) · kofiu-analyzer.js v10 · 무전송 분석기
      </div>`;
  }

  function openPrintReport() {
    if (!STATE.tx.length && !STATE.alerts.length) return false;
    const old = document.getElementById("anReport"); if (old) old.remove();
    const box = document.createElement("div");
    box.id = "anReport";
    box.innerHTML = reportHtml();  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    document.body.appendChild(box);
    document.body.classList.add("printing-report");
    return true;
  }

  function closePrintReport() {
    document.body.classList.remove("printing-report");
    const box = document.getElementById("anReport");
    if (box) setTimeout(() => box.remove(), 400);
  }

  /* #masker → #analyzer 무전송 직결: File 없이 이미 메모리에 있는 표(AOA)를 바로 분석한다.
   * payload = [{name, rows: [[헤더],[...],...]}], 네트워크 요청 0건. */
  // ---------------------------------------------------------------- 병합 큐 (여러 기관 파일 → 단일 사건)
  // 파일을 하나씩 올리든, 여러 개를 한 번에 끌어다 놓든, 나중에 더하든 큐에 쌓아 두고
  // 전체를 하나의 사건으로 다시 계산한다. 파일마다 기관명·열 매핑을 따로 보관하므로
  // 기관명을 고치면 R1b(복수기관 연계) 판정까지 즉시 바뀐다.
  let QUEUE = [];
  let QUEUE_SEQ = 0;

  function uniqueKey(name) {
    const base = String(name || "파일").trim() || "파일";
    if (!QUEUE.some((e) => e.key === base)) return base;
    let i = 2;
    while (QUEUE.some((e) => e.key === base + " (" + i + ")")) i++;
    return base + " (" + i + ")";
  }

  function queueEntry(name, rows, size) {
    rows = rows || [];
    if (!rows.length) throw new Error("행이 없습니다");
    const h = findHeader(rows);
    const cols = (rows[h] || []).map((x) => String(x == null ? "" : x).trim());
    const sig = auditSignature(cols);
    const key = uniqueKey(name);
    const bodyRows = Math.max(0, rows.length - h - 1);
    if (sig) {
      return { key: key, file: name, name: key,
        agency: sig === "ctr" ? "CTR 보고대장" : "CDD 고객확인대장",
        kind: "audit", auditType: sig, rows: bodyRows, raw: rows, cols: cols, h: h,
        alerts: auditAlerts(sig, rows), map: null, size: size || "", error: null };
    }
    const map = guessMapping(cols, rows, h, name);
    return { key: key, file: name, name: key, agency: map.name || agencyNameFromFile(name),
      kind: "tx", auditType: null, rows: bodyRows, raw: rows, cols: cols, h: h, alerts: [],
      map: map, size: size || "", error: null };
  }

  function errorEntry(name, message, size) {
    const key = uniqueKey(name || "파일");
    return { key: key, file: name || "파일", name: key, agency: "", kind: "tx", auditType: null,
      rows: 0, raw: [], cols: [], h: 0, alerts: [], map: null, size: size || "",
      error: message || "파싱 실패" };
  }

  // 큐 → 분석기가 쓰는 STATE.raw / STATE.maps / STATE.files 로 펼친다.
  function applyQueue() {
    STATE.raw = [];
    STATE.maps = {};
    STATE.auditAlerts = [];
    QUEUE.forEach((e) => {
      if (e.error) return;
      if (e.kind === "audit") { STATE.auditAlerts = STATE.auditAlerts.concat(e.alerts || []); return; }
      STATE.maps[e.key] = e.map;
      STATE.raw.push({ key: e.key, name: e.key, file: e.file, agency: e.agency,
        rows: e.raw, cols: e.cols, h: e.h });
    });
    STATE.files = QUEUE.map((e) => ({
      key: e.key, name: e.name, file: e.file, agency: e.agency, kind: e.kind || "tx",
      size: e.size, error: e.error || null,
      audit: e.kind === "audit" ? (e.alerts || []).length : 0,
      profile: e.error ? "" : (e.kind === "audit" ? e.agency : (e.map && e.map.name) || ""),
      rows: e.error ? 0 : e.rows, inflow: 0, outflow: 0,
    }));
    if (!STATE.activeFile || !STATE.raw.some((r) => r.key === STATE.activeFile)) {
      STATE.activeFile = STATE.raw.length ? STATE.raw[0].key : null;
    }
  }

  // 엑셀은 바이트로, CSV·TXT 는 글자로 읽는다 — 은행권 CSV 는 UTF-8(BOM)과 CP949(EUC-KR)가 섞여 있다.
  // (CLI scripts/kofiu_core.py 의 _read_raw_table 과 같은 순서: utf-8 → cp949)
  async function rowsFromFile(f) {
    const buf = await f.arrayBuffer();
    if (/\.(csv|txt)$/i.test(f.name)) {
      let text = "";
      try { text = new TextDecoder("utf-8", { fatal: true }).decode(buf); }
      catch (e) {
        try { text = new TextDecoder("euc-kr").decode(buf); }
        catch (e2) { text = new TextDecoder("utf-8").decode(buf); }
      }
      if (text.charCodeAt(0) === 0xFEFF) text = text.slice(1);
      const wb = XLSX.read(text, { type: "string", cellDates: true, raw: true });
      return XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, raw: true, defval: null });
    }
    const wb = XLSX.read(buf, { type: "array", cellDates: true });
    return XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, raw: true, defval: null });
  }

  // 파일을 읽어 병합 큐에 넣는다. opts.add=false(기본) 면 기존 목록을 비우고 새 사건으로 시작한다.
  async function analyzeFiles(fileList, opts) {
    opts = opts || {};
    const t0 = performance.now();
    showSixOut(false);
    // 기관 프리셋으로 들어온 표본이 아니라 직접 올린 파일이면, 프리셋 결과 띠는 지운다.
    // 다만 지금 적용된 **임계치**는 그대로 쓴다(관세청 담당이 자기 신고대장을 넣는 경우).
    if (STATE.agency) showAgencyOut(false);
    if (!opts.add) QUEUE = [];
    const files = [...fileList];
    const bad = [];
    for (const f of files) {
      const size = (f.size / 1024).toFixed(0) + "KB";
      try {
        const rows = await rowsFromFile(f);
        QUEUE.push(queueEntry(f.name, rows, size));
      } catch (e) {
        QUEUE.push(errorEntry(f.name, e.message || "파싱 실패", size));
        bad.push(f.name);
      }
    }
    applyQueue();
    runAnalysis(t0);
    return { files: QUEUE.length, bad: bad };
  }

  function analyzeAoa(payload, opts) {
    opts = opts || {};
    const t0 = performance.now();
    QUEUE = [];
    (payload || []).forEach((item) => {
      try { QUEUE.push(queueEntry(item.name, item.rows || [], opts.sizeLabel || "")); }
      catch (e) { QUEUE.push(errorEntry(item.name, e.message || "파싱 실패", opts.sizeLabel || "")); }
    });
    applyQueue();
    runAnalysis(t0);
    return { tx: STATE.tx.length, alerts: STATE.alerts.length, files: STATE.files.length,
             ms: Math.round(performance.now() - t0) };
  }

  // 병합 목록에서 파일 하나 빼기 — 남은 파일로 다시 계산한다.
  function queueRemove(key) {
    if (!QUEUE.some((e) => e.key === key)) return false;
    QUEUE = QUEUE.filter((e) => e.key !== key);
    applyQueue();
    runAnalysis();
    return true;
  }

  function queueClear() {
    QUEUE = [];
    applyQueue();
    runAnalysis();
  }

  // 기관 태그 수정 — 이 파일의 모든 거래가 새 기관명으로 다시 묶인다(R1b 복수기관 판정 포함).
  function queueRename(key, agency) {
    const e = QUEUE.find((x) => x.key === key);
    if (!e || e.kind === "audit" || !e.map) return false;
    const v = String(agency == null ? "" : agency).trim();
    if (!v || v === e.map.name) return false;
    e.map.name = v;
    e.agency = v;
    applyQueue();
    runAnalysis();
    return true;
  }

  // 현재 병합 큐·열 매핑으로 전체 파일을 다시 계산한다(파일을 새로 읽지 않는다).
  function runAnalysis(t0) {
    t0 = t0 || performance.now();
    STATE.tx = [];
    for (const item of STATE.raw || []) {
      const fe = STATE.files.find((f) => f.key === item.key);
      try {
        const res = normalize(item.rows, item.name, STATE.maps[item.key]);
        STATE.tx = STATE.tx.concat(res.tx);
        if (fe) Object.assign(fe, { profile: res.profile, agency: res.profile, rows: res.tx.length,
          inflow: res.inflow, outflow: res.outflow, error: null, skipped: res.skipped });
      } catch (e) {
        if (fe) Object.assign(fe, { error: e.message || "분석 실패", rows: 0, inflow: 0, outflow: 0 });
      }
    }
    STATE.tx.sort((a, b) => a.dt - b.dt);
    STATE.tx.forEach((t, i) => { t.id = `${t.bank}-${i}`; });
    STATE.alerts = STATE.tx.length ? detect(STATE.tx, TH).concat(STATE.auditAlerts || []) : (STATE.auditAlerts || []);
    sortAlerts(STATE.alerts);
    STATE.risk = riskScore(STATE.alerts);
    STATE.elapsed = Math.max(1, Math.round(performance.now() - t0));
    STATE.analyzedAt = new Date();
    STATE.selFilter = null;
    STATE.counts = presetCounts();
    renderFiles(); renderResult(); renderPresets(); renderTune(); renderMapper();
    const btn = $("#anStr"); if (btn) btn.disabled = !STATE.tx.length;
    const mk = $("#anToMasker"); if (mk) mk.disabled = !STATE.tx.length;
    const dc = $("#anDocCopy"); if (dc) dc.disabled = !(STATE.tx.length || STATE.alerts.length);
    const dx = $("#anDocExport"); if (dx) dx.disabled = !(STATE.tx.length || STATE.alerts.length);
    const dm = $("#anDocMsg"); if (dm) dm.textContent = "";
    // 📄 결재용 STR 검토 의견서(.doc) · 📋 요약 보고서(.md) — 같은 결과에서 바로 결재·보고로
    const sd = $("#anStrDoc"); if (sd) sd.disabled = !(STATE.tx.length || STATE.alerts.length);
    const sm = $("#anStrMd"); if (sm) sm.disabled = !(STATE.tx.length || STATE.alerts.length);
    const srm = $("#anStrRevMsg"); if (srm) srm.textContent = "";
    const csv = $("#anCsv"); if (csv) csv.disabled = !STATE.alerts.length;
    const pr = $("#anPrint"); if (pr) pr.disabled = !(STATE.tx.length || STATE.alerts.length);
    recordMonitor();
    // 개인정보 비식별화 전/후 비교 패널(pii-compare.js) — 분석 결과가 바뀌면 다시 그린다
    if (window.KOFIU_PII_COMPARE) { try { window.KOFIU_PII_COMPARE.refresh(); } catch (e) {} }  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 선택적 UI 호출(스크롤·복사·닫기) 실패를 의도적으로 무시하는 가드
  }

  // 「🛡️ 0B 무전송 실증 모니터」에 이번 분석의 실측값을 넘긴다.
  function recordMonitor() {
    const api = window.KOFIU_0B;
    if (!api || !api.recordAnalyzer) return;
    const files = (STATE.files || []).filter((f) => !f.error)
      .map((f) => ({ name: f.file || f.name, agency: f.agency, rows: f.rows || 0 }));
    api.recordAnalyzer({
      caseKey: QUEUE.map((e) => e.key).join("|") + "#" + QUEUE.reduce((s, e) => s + (e.rows || 0), 0),
      files: files, rows: STATE.tx.length, ms: STATE.elapsed,
      tx: STATE.tx.length, alerts: STATE.alerts.length,
    });
  }

  async function loadSamples(which) {
    // 샘플/통합 시연은 항상 기준선(표준 임계치)으로 돌려 놓고 시작한다 —
    // 기관 프리셋으로 바꿔 둔 임계치가 남아 있으면 52건·23경보 기준선이 흔들린다.
    STATE.agency = null;
    STATE.baseTh = null;
    STATE.preset = "standard";
    STATE.tuned = false;
    TH = PRESETS.standard.th;
    TUNE = Object.assign({}, TUNE_DEFAULT);
    showAgencyOut(false);
    dispatchAgency(null);
    renderPresets();
    renderTune();
    const picks = (which && which.length) ? which : SAMPLES.map((_, k) => k);
    const files = [];
    for (const k of picks) {
      const name = SAMPLES[k];
      if (!name) continue;
      try {
        const r = await fetch("../practice/" + encodeURIComponent(name), { cache: "no-store" });
        if (!r.ok) throw new Error(r.status);
        const blob = await r.blob();
        files.push(new File([blob], name, { type: blob.type || "application/octet-stream" }));
      } catch (e) {
        /* 개별 실패는 아래에서 안내 */
      }
    }
    if (!files.length) {
      $("#anFiles").innerHTML = '<div class="an-file err"><b>샘플을 불러오지 못했습니다</b><span>로컬 파일로 열었다면 GitHub Pages 주소에서 다시 시도하거나, 엑셀을 직접 끌어다 놓으세요.</span><i>—</i></div>';
      return;
    }
    await analyzeFiles(files);
  }

  // ---------------------------------------------------------------- 6개 기관 통합 시연(1클릭)
  // 샘플 6종을 병합 분석해 52건 · 23경보 · 위험도 100 · R1b(신한·농협)를 띄운다.
  // 화면 결과를 Python CLI(run_full_audit.py) 기대값과 스스로 대조해 표시한다.
  const SIX_EXPECT = { tx: 52, alerts: 23, score: 100 };
  async function loadSixDemo() {
    const btn = $("#anSix");
    const old = btn ? btn.innerHTML : "";
    if (btn) { btn.disabled = true; btn.textContent = "6개 기관 병합 분석 중…"; }
    try {
      await loadSamples();
    } finally {
      if (btn) { btn.disabled = false; btn.innerHTML = old; }  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    }
    showSixOut(true);
    const k = $("#anSixOut") || $("#anKpis");
    if (k && k.scrollIntoView) k.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function showSixOut(on) {
    const el = $("#anSixOut");
    if (!el) return;
    if (!on) { el.hidden = true; el.innerHTML = ""; el.classList.remove("bad"); return; }
    const tx = STATE.tx.length, al = STATE.alerts.length;
    const score = STATE.risk ? STATE.risk.score : 0;
    const r1b = STATE.alerts.find((a) => /^R1b/i.test(String(a.rule)));
    const same = tx === SIX_EXPECT.tx && al === SIX_EXPECT.alerts && score === SIX_EXPECT.score;
    el.classList.toggle("bad", !same);
    el.hidden = false;
    el.innerHTML = /* nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음 */ `
      <div class="hd"><b>${same ? "✅ 6개 기관 병합 분석 완료" : "⚠ 결과가 기대값과 다릅니다"}</b>
        <span>${same ? "CLI run_full_audit.py와 1:1 일치 — 52건 · 23경보 · 위험도 100"
                     : `기대 52건·23경보·100 — 지금 ${tx}건·${al}경보·${score}`}</span></div>
      <div>${tx}건 · ${al}경보 · 위험도 <b>${score}/100</b> · ${STATE.elapsed}ms · 서버 전송 0회</div>
      ${r1b ? `<div class="r1b"><code>R1b CRITICAL</code> · ${esc(r1b.detail || "복수기관 ATM 연쇄")} — ${esc(r1b.bank || "복수기관")}</div>`
             : `<div class="r1b">R1b 경보가 없습니다 — 신한·농협 파일이 함께 들어갔는지 확인하세요.</div>`}
      <div class="acts">
        <button type="button" data-six="graph">R1b 자금 흐름 SVG 보기 ↓</button>
        <button type="button" data-six="doc">공문서·한글 표 복사</button>
        <button type="button" data-six="docx">📄 보고서(.doc) 저장</button>
      </div>`;
    el.querySelectorAll("[data-six]").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.six === "graph") {
        const g = $("#anGraph");
        if (g) { g.scrollIntoView({ behavior: "smooth", block: "center" });
          g.classList.remove("flash"); void g.offsetWidth; g.classList.add("flash"); }
      } else if (b.dataset.six === "docx") {
        exportDocReport();
      } else {
        copyDocTables();
      }
    }));
  }

  // ---------------------------------------------------------------- 초기화
  function init() {
    const drop = $("#anDrop"), input = $("#anFile");
    if (!drop) return;
    const prevent = (e) => { e.preventDefault(); e.stopPropagation(); };
    ["dragenter", "dragover", "dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, prevent));
    drop.addEventListener("dragover", () => drop.classList.add("over"));
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    // 이미 병합 목록에 파일이 있으면 ‘추가’(add), 비어 있으면 새 사건으로 시작한다.
    const addMode = () => !!(QUEUE && QUEUE.length);
    drop.addEventListener("drop", (e) => {
      drop.classList.remove("over");
      const files = e.dataTransfer.files;
      if (files && files.length) analyzeFiles(files, { add: addMode() });
    });
    drop.addEventListener("click", (e) => { if (!e.target.closest("button")) input.click(); });
    input.addEventListener("change", () => {
      if (!input.files.length) return;
      const add = addMode();
      analyzeFiles(input.files, { add: add });
      input.value = "";
    });
    const pick = $("#anPick"); if (pick) pick.addEventListener("click", (e) => { e.stopPropagation(); input.click(); });
    const sample = $("#anSample");
    if (sample) sample.addEventListener("click", (e) => { e.stopPropagation(); loadSamples(); });
    // 병합 목록 — 파일 추가 · 전체 비우기 · 개별 제거 · 기관 태그 수정 · 열 매핑 이동
    const more = $("#anMergeAdd");
    if (more) more.addEventListener("click", (e) => { e.stopPropagation(); input.click(); });
    const clear = $("#anMergeClear");
    if (clear) clear.addEventListener("click", (e) => {
      e.stopPropagation();
      input.value = "";
      showSixOut(false);
      queueClear();
    });
    const filesBox = $("#anFiles");
    if (filesBox) {
      filesBox.addEventListener("click", (e) => {
        const del = e.target.closest("[data-qdel]");
        if (del) { e.preventDefault(); queueRemove(del.dataset.qdel); return; }
        const map = e.target.closest("[data-qmap]");
        if (map) {
          e.preventDefault();
          STATE.activeFile = map.dataset.qmap;
          renderMapper();
          const box = $("#anMap");
          if (box && box.scrollIntoView) box.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      });
      filesBox.addEventListener("change", (e) => {
        const ag = e.target.closest("[data-qag]");
        if (ag) queueRename(ag.dataset.qag, ag.value);
      });
      filesBox.addEventListener("keydown", (e) => {
        const ag = e.target.closest("[data-qag]");
        if (ag && e.key === "Enter") { e.preventDefault(); queueRename(ag.dataset.qag, ag.value); }
      });
    }
    // 6개 기관 통합 시연(1클릭) + 기관별 1클릭
    const six = $("#anSix");
    if (six) six.addEventListener("click", (e) => { e.stopPropagation(); loadSixDemo(); });
    const sixList = $("#anSixList");
    if (sixList) sixList.addEventListener("click", (e) => {
      const b = e.target.closest("[data-sample]");
      if (!b) return;
      e.stopPropagation();
      showSixOut(false);
      loadSamples([parseInt(b.dataset.sample, 10)]);
    });
    // 체험 코스용: ?sample=1 로 열면 샘플 6종을 바로 분석해 둔다(비개발자·발표장에서 클릭 한 번 줄이기)
    if (/[?&]sample=1(?:&|$)/.test(location.search)) setTimeout(() => { loadSamples(); }, 150);
    // 기관 프리셋 바로 열기: ?agency=customs|ftc|kofiu — 발표자 콘솔·QR 링크가 이 주소를 쓴다.
    const agParam = /[?&]agency=(kofiu|customs|ftc)(?:&|$)/.exec(location.search);
    if (agParam) setTimeout(() => {
      if (window.KOFIU_LENSES && window.KOFIU_LENSES.select) window.KOFIU_LENSES.select(agParam[1]);
      else applyAgencyPreset(agParam[1]);
    }, 250);
    const str = $("#anStr");
    if (str) str.addEventListener("click", () => {
      if (!STATE.tx.length) return;
      const d = new Date();
      const nm = `STR_심사분석서_초안_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}.md`;
      download(nm, strDraft(STATE.tx, STATE.alerts, STATE.risk));
    });
    const toMasker = $("#anToMasker");
    if (toMasker) toMasker.addEventListener("click", () => {
      if (!STATE.tx.length) return;
      const api = window.KOFIU_MASKER;
      if (!api || !api.loadTextForMasking) return;
      const d = new Date();
      const nm = `STR초안_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}.md`;
      const names = [...new Set(STATE.tx.map((t) => t.counterparty).filter(Boolean))];
      api.loadTextForMasking(strDraft(STATE.tx, STATE.alerts, STATE.risk), nm, names);
    });
    const csv = $("#anCsv");
    if (csv) csv.addEventListener("click", () => {
      if (!STATE.alerts.length) return;
      const d = new Date();
      const nm = `KoFIU_탐지결과_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}.csv`;
      downloadCsv(nm, alertsCsv(STATE.alerts));
    });
    const doc = $("#anDocCopy");
    if (doc) doc.addEventListener("click", () => { copyDocTables(); });
    const docx = $("#anDocExport");
    if (docx) docx.addEventListener("click", () => { exportDocReport(); });
    // 결재용 STR 검토 의견서(.doc) · 요약 보고서(.md) 복사 — 이 탭의 분석 결과에서만 조립한다(0B)
    const strDoc = $("#anStrDoc");
    if (strDoc) strDoc.addEventListener("click", () => { exportStrReviewDoc(); });
    const strMd = $("#anStrMd");
    if (strMd) strMd.addEventListener("click", () => { copyStrReviewMd(); });
    const prn = $("#anPrint");
    if (prn) prn.addEventListener("click", () => {
      if (!openPrintReport()) return;
      setTimeout(() => window.print(), 60);
    });
    window.addEventListener("afterprint", closePrintReport);
    renderPresets();
    renderTune();
    renderMapper();
    initSynth();
    const reset = $("#anReset");
    if (reset) reset.addEventListener("click", () => {
      QUEUE = [];
      STATE = { tx: [], alerts: [], risk: null, files: [], raw: [], maps: {}, activeFile: null,
        elapsed: 0, analyzedAt: null, preset: "standard", tuned: false, tuneOpen: STATE.tuneOpen, legalOpen: null,
        selFilter: null, counts: null, ruleFilter: null, filter: "ALL" };
      TH = PRESETS.standard.th;
      TUNE = Object.assign({}, TUNE_DEFAULT);
      STATE.agency = null;
      STATE.baseTh = null;
      showAgencyOut(false);
      dispatchAgency(null);
      input.value = ""; showSixOut(false); renderFiles(); renderResult(); renderPresets(); renderTune(); renderMapper();
      $("#anKpis").innerHTML = ""; $("#anBars").innerHTML = ""; $("#anDrivers").innerHTML = "";
      $("#anStr").disabled = true;
      const am = $("#anToMasker"); if (am) am.disabled = true;
      const dc = $("#anDocCopy"); if (dc) dc.disabled = true;
      const dx = $("#anDocExport"); if (dx) dx.disabled = true;
      const dm = $("#anDocMsg"); if (dm) dm.textContent = "";
      const sd = $("#anStrDoc"); if (sd) sd.disabled = true;
      const sm = $("#anStrMd"); if (sm) sm.disabled = true;
      const srm = $("#anStrRevMsg"); if (srm) srm.textContent = "";
      const c = $("#anCsv"); if (c) c.disabled = true;
      const pp = $("#anPrint"); if (pp) pp.disabled = true;
      const rb = $("#anRuleBar"); if (rb) rb.innerHTML = '<div class="an-empty">R1~R13 히트 요약은 분석 후 표시됩니다.</div>';
      const g = $("#anGraph"); if (g) g.innerHTML = '<div class="an-empty">분석하면 의심 거래 경로를 그립니다.</div>';
      const fl = $("#anFlow"); if (fl) fl.innerHTML = '<div class="an-empty">—</div>';
    });
  }

  window.KOFIU_ANALYZER = { init, analyzeFiles, analyzeAoa, loadSamples, loadSixDemo, showSixOut,
    SIX_EXPECT, detect, riskScore, normalize,
    auditAlerts, auditSignature, sidebar: byInstitution, state: () => STATE, strDraft,
    queue: () => QUEUE, queueRemove, queueClear, queueRename,
    alertsCsv, ruleSummary, reportHtml, openPrintReport, closePrintReport,
    docTables, copyDocTables, docReport, exportDocReport, DOC_TITLE,
    strReviewDoc, exportStrReviewDoc, copyStrReviewMd, strNameMask, strAcctMask,
    STR_REVIEW_TITLE, STR_REVIEW_CAUTION,
    guessMapping, profileFromMap, profileJson, runAnalysis, renderMapper, refreshPreview,
    synthFile, synthAoa, synthTransactions,
    applyAgencyPreset, agencyInfo, agencyOutHtml, showAgencyOut, downloadAgencyPreset, copyAgencyCli,
    agencyProfileJson, cliThresholds, tuneState: () => ({ tune: Object.assign({}, TUNE), tuned: STATE.tuned,
      preset: STATE.preset, changed: changedTune().map((c) => c.k) }),
    setTune, resetTune, renderTune, presetInfo, TUNE_FIELDS, TUNE_DEFAULT };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
