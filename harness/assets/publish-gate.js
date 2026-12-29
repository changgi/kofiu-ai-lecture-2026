/*!
 * kofiu-publish-gate.js — 브라우저에서 만드는 결재 문서(.doc · HTML · 요약 .md)의 «출판 점검» 게이트
 *
 * 서버 파이프라인의 scripts/doc_publish_gate.py 와 같은 기준을 브라우저 단에서 가볍게 적용한다.
 * 문서를 만든 **직후** 같은 화면에서 교정·교열·마크업·서식·인코딩을 보고, 안전한 것은 자동으로 고친 뒤
 * 문서 말미에 「발행 점검」 한 줄을 찍고 배지로 결과를 보여 준다.
 *
 *   마크업 잔존 0  · 표지/제목·결재란·문서번호 구조 · 핵심 외래어/맞춤법/문장부호 정규화 ·
 *   AI투 문구 정화 · 인쇄 여백(A4) · UTF-8 BOM/인코딩 무결성
 *
 * 쓰는 법 (다른 스크립트에서)
 *   var g = window.KOFIU_PUBLISH_GATE.guard(xml, { kind: "wml", name: "현업 AI 적용 계획서" });
 *   g.text     // 점검이 끝난 문서 문자열 그대로 내려받기
 *   g.report   // "발행 점검 PASS — 교정 2건 자동 수정 · 마크업 0 · A4 여백 20mm · UTF-8 BOM ✓"
 *   g.gate     // { verdict, counts, findings, checks }
 *
 * 이 파일 하나로 동작한다(의존성 0 · 네트워크 0). 게이트가 없거나 오류가 나도 문서 생성은 막지 않는다.
 */
(function (global) {
  "use strict";

  var VERSION = "1.0.0";
  var S1 = "S1", S2 = "S2", S3 = "S3";
  var BOM = "\ufeff";

  /* ── 규칙 ───────────────────────────────────────────────────────────
     fix 가 있으면 자동 수정. sev: S1 고쳐야 함 · S2 검토 권장 · S3 참고 */
  var RULES = [
    /* 마크업 잔존 — 글자로 찍히면 안 되는 것 */
    { id: "M01", re: /(?<![*\d])\*\*([^*\n]*[가-힣A-Za-z][^*\n]{0,80})\*\*(?![*\d])/g, sev: S1,
      msg: "마크다운 굵게(**)가 글자로 남음", fix: function (m, p1) { return p1; } },
    { id: "M02", re: /^#{1,6}\s+(\S.*)$/gm, sev: S1, msg: "마크다운 제목 기호(#)가 글자로 남음",
      fix: function (m, p1) { return p1; } },
    { id: "M03", re: /&nbsp;|&amp;|&lt;|&gt;|&quot;/g, sev: S1, msg: "HTML 엔터티가 글자로 남음",
      fix: function (m) { return { "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"' }[m]; } },
    { id: "M04", re: /<br\s*\/?>/g, sev: S1, msg: "`<br/>` 태그가 글자로 남음", fix: " " },
    { id: "M05", re: /\]\(https?:\/\/[^)\s]+\)/g, sev: S2, msg: "마크다운 링크 문법이 남음" },
    { id: "M06", re: /\|\s*-{3,}/g, sev: S2, msg: "마크다운 표 구분선이 남음" },

    /* 외래어·맞춤법·띄어쓰기 (자동 수정) */
    { id: "E01", re: /컨텐츠/g, sev: S1, msg: "외래어 표기: 콘텐츠", fix: "콘텐츠" },
    { id: "E02", re: /메뉴얼/g, sev: S1, msg: "외래어 표기: 매뉴얼", fix: "매뉴얼" },
    { id: "E03", re: /데이타/g, sev: S1, msg: "외래어 표기: 데이터", fix: "데이터" },
    { id: "E04", re: /어플리케이션/g, sev: S1, msg: "외래어 표기: 애플리케이션", fix: "애플리케이션" },
    { id: "E05", re: /엑세스/g, sev: S1, msg: "외래어 표기: 액세스", fix: "액세스" },
    { id: "E06", re: /리더쉽/g, sev: S1, msg: "외래어 표기: 리더십", fix: "리더십" },
    { id: "K01", re: /몇일/g, sev: S1, msg: "맞춤법: 며칠", fix: "며칠" },
    { id: "K02", re: /왠만/g, sev: S1, msg: "맞춤법: 웬만", fix: "웬만" },
    { id: "K03", re: /오랫만/g, sev: S1, msg: "맞춤법: 오랜만", fix: "오랜만" },
    { id: "K04", re: /금새/g, sev: S1, msg: "맞춤법: 금세", fix: "금세" },
    { id: "K05", re: /역활/g, sev: S1, msg: "맞춤법: 역할", fix: "역할" },
    { id: "K06", re: /되요/g, sev: S1, msg: "맞춤법: 돼요", fix: "돼요" },
    { id: "K07", re: /됬/g, sev: S1, msg: "맞춤법: 됐", fix: "됐" },
    { id: "K08", re: /그 동안/g, sev: S1, msg: "띄어쓰기: 그동안", fix: "그동안" },
    { id: "K09", re: /한가지/g, sev: S1, msg: "띄어쓰기: 한 가지", fix: "한 가지" },
    { id: "K10", re: /여러가지/g, sev: S1, msg: "띄어쓰기: 여러 가지", fix: "여러 가지" },
    { id: "K11", re: /수 밖에/g, sev: S1, msg: "띄어쓰기: 수밖에", fix: "수밖에" },
    { id: "K12", re: /더이상/g, sev: S2, msg: "띄어쓰기: 더 이상", fix: "더 이상" },

    /* 문장부호 */
    { id: "P01", re: /\.\.\./g, sev: S2, msg: "말줄임표는 '…'", fix: "…" },
    { id: "P02", re: /\s+([,.;:!?])(?=\s|$)/g, sev: S1, msg: "문장부호 앞 공백",
      fix: function (m, p1) { return p1; } },
    { id: "P03", re: /[。、]/g, sev: S1, msg: "전각 문장부호(。·、) 혼입" },
    { id: "P04", re: /[（）［］｛｝]/g, sev: S2, msg: "전각 괄호 혼입" },
    { id: "P05", re: /\u318D/g, sev: S1, msg: "가운뎃점은 '·'(U+00B7)", fix: "·" },
    { id: "P06", re: /[!?]{2,}/g, sev: S3, msg: "문장부호 중복" },

    /* 피동·번역투 */
    { id: "T01", re: /되어진|되어질|되어지는/g, sev: S1, msg: "이중 피동 '되어진' → '된'" },
    { id: "T02", re: /에 의해/g, sev: S2, msg: "번역투 '-에 의해' → 행위자를 주어로" },
    { id: "T03", re: /에 있어서/g, sev: S2, msg: "번역투 '-에 있어서' → '-에서'" },

    /* AI투·구어체 (공공문서 문체) */
    { id: "A01", re: /새로운 지평|지평을 열/g, sev: S2, msg: "AI투: '새로운 지평' — 달라진 것을 숫자로" },
    { id: "A02", re: /지금 시작하세요|여정을 함께/g, sev: S2, msg: "AI투·CTA 상투구" },
    { id: "A03", re: /혁신적인|획기적인|전례 없는|게임 체인저/g, sev: S2, msg: "AI투·과장 형용" },
    { id: "A04", re: /시사하는 바가 크|시사점을 (준|던)다/g, sev: S2, msg: "AI투: '시사하는 바가 크다'" },
    { id: "A05", re: /결론적으로|요약하자면/g, sev: S3, msg: "AI투·상투구: '결론적으로'" },
    { id: "A06", re: /매우 중요(하다|합니다)|대단히 중요/g, sev: S3, msg: "AI투·강조" },
    { id: "A07", re: /여러분/g, sev: S2, msg: "호칭: 공문서에 '여러분'은 쓰지 않는다" },
    { id: "A08", re: /(해요|네요|어요|아요|죠)(?=[\s.!?,]|$)/g, sev: S2, msg: "구어체: 공문서는 '~합니다'체" }
  ];

  /* ── 보호 구간 — 판정하지 않는다 ────────────────────────────────────
     마스킹 토큰·가명, 법령 조문, 양식 빈칸, 영어 약어, 날짜·시각, 코드·URL, 문서번호 */
  var PROTECT = [
    /\[(?:성명|성함|이름|계좌|계좌번호|주민등록번호|주민번호|법인명|상호|연락처|휴대전화|전화번호|주소|생년월일|카드번호|사업자등록번호|사업자번호|여권번호|운전면허번호|이메일|IP|금액|날짜|일시|기관명|점포명|차량번호|건강보험번호|가명)\]/g,
    /[가-힣]\*[가-힣*]*[가-힣]/g,                  // 김*상 (별표로 가린 이름만)
    /\d[\d-]*\*{2,}[\d*-]*/g,                   // 110-***-******
    /#A\d{2,}|#P\d{2,}|#D\d{2,}/g,              // 가명 코드 #A01
    /\*{3,}|○{2,}|□{2,}/g,                      // 자리표시 *** ○○○
    /제\s?\d+조(?:의\s?\d+)?(?:제\s?\d+항)?(?:제\s?\d+호)?(?:제\s?\d+목)?/g,
    /(?:법|법률|시행령|시행규칙|고시|규정|약관)\s?제\s?\d+조(?:의\s?\d+)?/g,
    /_{3,}|\(\s{2,}\)|\[\s{2,}\]/g,
    /\b(?:KoFIU|FIU|STR|CTR|CDD|EDD|AML|CFT|PII|API|MCP|LLM|sLLM|JSON|CSV|XLSX|HTML|PDF|HWP|KST|AI|GPT|OCR|RAG|VPN|PC|URL|QR|CDP|RPA)\b/g,
    /\b[RSPEMTQDLKAM][0-9]{1,2}\b/g,            // 규칙·검사 ID (R13·E01·L05)
    /\d{4}[-./]\d{1,2}[-./]\d{1,2}\.?|\d{2}:\d{2}(?::\d{2})?|\(\s?KST\s?\)/g,
    /`[^`\n]*`|https?:\/\/[^\s)>\]]+|www\.[^\s)>\]]+/g,
    /[가-힣A-Za-z0-9]+\s*→\s*[가-힣A-Za-z0-9]+/g,   // 오표기 예시 '몇일→며칠' (기호보다 먼저 봐야 한다)
    /[→←↔⇒※✓✔•▪◦↑↓⟨⟩]/g
  ];

  /* ── 텍스트 구간 ──────────────────────────────────────────────────── */
  function kindOf(text) {
    if (/<w:wordDocument/.test(text.slice(0, 4000))) return "wml";
    if (/<html|<!DOCTYPE|<body|<style/i.test(text.slice(0, 4000))) return "html";
    return "text";
  }

  /** 사람이 읽는 글자만 뽑는다(태그·스타일 제외). */
  function plain(text, kind) {
    var s = text;
    if (kind === "wml") {
      var out = [], m, re = /<w:t(?:\s[^>]*)?>([\s\S]*?)<\/w:t>/g;
      while ((m = re.exec(s))) out.push(m[1]);
      s = out.join("\n");
    } else {
      s = s.replace(/<(style|script)\b[^>]*>[\s\S]*?<\/\1>/gi, " ");
      s = s.replace(/<[^>]{1,400}>/g, "\n");
    }
    return s.replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#x27;|&#39;/g, "'");
  }

  /** 글자 구간만 골라 fn 을 적용한다(태그·속성은 절대 건드리지 않는다). */
  function mapText(text, kind, fn) {
    if (kind === "wml") {
      return text.replace(/(<w:t(?:\s[^>]*)?>)([\s\S]*?)(<\/w:t>)/g, function (m, a, inner, b) {
        return a + fn(inner) + b;
      });
    }
    if (kind !== "html") return fn(text);
    var out = "", pos = 0, re = /<[^>]{1,400}>/g, m, raw = text, skip = 0;
    while ((m = re.exec(text))) {
      out += fn2(text.slice(pos, m.index), pos);
      out += m[0];
      if (/^<(style|script|head)\b/i.test(m[0])) skip++;
      else if (/^<\/(style|script|head)>/i.test(m[0]) && skip > 0) skip--;
      pos = m.index + m[0].length;
    }
    out += fn2(text.slice(pos), pos);
    return out;
    function fn2(seg, at) { return skip > 0 ? seg : fn(seg); }
  }

  /* ── 보호 구간 계산 · 안전 치환 ───────────────────────────────────── */
  function ranges(seg) {
    var rs = [], i, m, re;
    for (i = 0; i < PROTECT.length; i++) {
      re = new RegExp(PROTECT[i].source, "g");
      while ((m = re.exec(seg))) {
        rs.push([m.index, m.index + m[0].length]);
        if (m[0].length === 0) re.lastIndex++;
      }
    }
    return rs;
  }

  /** 보호 구간을 같은 길이의 NUL 로 가린 줄 — 검사는 이 줄에서 한다(원문 위치는 그대로). */
  function maskAll(line) {
    var rs = ranges(line);
    if (!rs.length) return line;
    var out = "";
    for (var i = 0; i < line.length; i++) {
      var hide = false;
      for (var k = 0; k < rs.length; k++) {
        if (i >= rs[k][0] && i < rs[k][1]) { hide = true; break; }
      }
      out += hide ? "\u0000" : line.charAt(i);
    }
    return out;
  }

  function overlaps(a, b, rs) {
    for (var i = 0; i < rs.length; i++) if (!(b <= rs[i][0] || a >= rs[i][1])) return true;
    return false;
  }

  function replaceSafe(seg, re, fix) {
    var rs = ranges(seg);
    return seg.replace(re, function () {
      var args = Array.prototype.slice.call(arguments);
      var offset = args[args.length - 2];
      var m = args[0];
      if (overlaps(offset, offset + m.length, rs)) return m;
      if (typeof fix === "function") return fix.apply(null, args);
      return fix;
    });
  }

  /* ── 따옴표 통일 ──────────────────────────────────────────────────── */
  function curly(seg, q) {
    var open = q === '"' ? "\u201c" : "\u2018", close = q === '"' ? "\u201d" : "\u2019";
    var pos = [], i;
    for (i = 0; i < seg.length; i++) if (seg.charAt(i) === q) pos.push(i);
    if (!pos.length || pos.length % 2) return seg;
    var mark = {}, k, a, b, content;
    for (k = 0; k < pos.length; k += 2) {
      a = pos[k]; b = pos[k + 1];
      content = seg.slice(a + 1, b);
      if (/[가-힣]/.test(content) && !/[<>]|https?:\/\//.test(content) && !/^[A-Za-z0-9 ,.%+\-]+$/.test(content)) {
        mark[a] = open; mark[b] = close;
      }
    }
    if (!Object.keys(mark).length) return seg;
    return seg.split("").map(function (ch, idx) { return mark[idx] || ch; }).join("");
  }

  /* ── 검사 ─────────────────────────────────────────────────────────── */
  function check(text, opt) {
    opt = opt || {};
    var kind = opt.kind || kindOf(text);
    var body = plain(text, kind);
    var findings = [], counts = { S1: 0, S2: 0, S3: 0 };
    var lines = body.split("\n");
    var skipMarkup = opt.markdown === true;      // .md 원고에서는 **·##·[]() 가 정상 문법

    lines.forEach(function (line) {
      if (!line.trim()) return;
      var scan = maskAll(line);            // 마스킹·법령·약어·오표기 예시는 판정하지 않는다
      RULES.forEach(function (r) {
        if (skipMarkup && /^M0[1-6]$/.test(r.id)) return;
        r.re.lastIndex = 0;
        var m, guard = 0;
        var re = new RegExp(r.re.source, r.multiline ? "gm" : "g");
        while ((m = re.exec(scan)) && guard++ < 40) {
          if (m[0] === "") { re.lastIndex++; continue; }
          findings.push({ rule: r.id, sev: r.sev, msg: r.msg,
                          text: line.substr(m.index, m[0].length).slice(0, 60) });
          counts[r.sev]++;
        }
      });
    });

    var checks = [];
    function add(id, level, detail) { checks.push({ id: id, level: level, detail: detail }); }

    /* 인코딩 — .doc 는 UTF-8 BOM 이 없으면 워드에서 한글이 깨진다 */
    var needBom = opt.bom === true ||
      (opt.bom !== false && (kind === "wml" ||
        /ProgId"?\s+content="?Word\.Document|urn:schemas-microsoft-com|mso-application/i.test(text)));
    if (needBom) {
      add("D01", text.charAt(0) === BOM ? "PASS" : "FAIL",
        text.charAt(0) === BOM ? "UTF-8 BOM 있음" : "UTF-8 BOM 없음 — 워드에서 한글이 깨질 수 있다");
    } else if (kind !== "text") {
      add("D01", "SKIP", "웹 페이지 — BOM 은 .doc 에서만 강제");
    }
    var hasCharset = /charset\s*=\s*['"]?utf-8/i.test(text) || /encoding\s*=\s*['"]UTF-8/i.test(text);
    add("D02", hasCharset ? "PASS" : "WARN", hasCharset ? "UTF-8 선언 있음" : "UTF-8 선언 없음");
    var bad = (text.match(/\ufffd/g) || []).length;
    add("D03", bad ? "FAIL" : "PASS", bad ? "깨진 글자(U+FFFD) " + bad + "개" : "깨진 글자 없음");

    /* 마크업 잔존 */
    var mk = findings.filter(function (f) { return /^M0[1-4]$/.test(f.rule); }).length;
    add("D05", mk ? "FAIL" : "PASS", mk ? "마크업이 글자로 남음 " + mk + "건" : "남은 마크업 없음(`<br/>`·`**`·`##`·`&nbsp;` 0건)");

    /* 서식 */
    var isWml = kind === "wml";
    var a4 = isWml ? /<w:pgSz[^>]*w:w=['"]11906['"]/i.test(text)
      : /@page[^{]*\{[^}]*size\s*:\s*A4/i.test(text);
    add("D09", a4 ? "PASS" : "WARN", a4 ? "A4 선언 있음" : "A4 선언 없음 — 인쇄 용지가 흔들린다");
    var marginOk = false, marginText = "";
    if (isWml) {
      var mg = /<w:pgMar[^>]*w:top=['"](\d+)['"]/i.exec(text);
      if (mg) {
        var mm = Math.round(+mg[1] / 56.7);
        marginOk = mm >= 12; marginText = mm + "mm";
      }
    } else {
      var pg = /@page[^{]*\{([^}]*)\}/i.exec(text);
      var mm2 = pg && /margin\s*:\s*([\d.]+)mm/i.exec(pg[1]);
      if (mm2) { marginOk = +mm2[1] >= 12; marginText = mm2[1] + "mm"; }
      if (!marginOk) {
        var bp = /body\s*\{[^}]*padding\s*:\s*([\d.]+)mm/i.exec(text);
        if (bp) { marginOk = +bp[1] >= 12; marginText = bp[1] + "mm"; }
      }
      if (pg && !marginOk) {
        var pm = /margin\s*:\s*([\d.]+)mm/i.exec(pg[1]);
        if (pm) { marginOk = +pm[1] >= 12; marginText = pm[1] + "mm"; }
      }
    }
    add("D10", marginOk ? "PASS" : "WARN", marginOk ? "인쇄 여백 " + marginText : "여백 12mm 미만이거나 선언 없음");
    var title = /<h1[\s>]/i.test(text) || /<w:pStyle w:val=['"]Title/i.test(text) ||
      /(심사분석서|의견서|확인서|계획서|보고서|분석서|가이드|안내서)/.test(body.slice(0, 400));
    add("D06", title ? "PASS" : "WARN", title ? "문서 제목 있음" : "문서 제목이 보이지 않는다");
    var signs = ["담당", "팀장", "과장", "확인자", "검토자", "결재", "서명"].filter(function (k) { return body.indexOf(k) >= 0; });
    add("D07", signs.length >= 2 ? "PASS" : (opt.profile === "guide" ? "SKIP" : "FAIL"),
      signs.length >= 2 ? "결재·확인란 " + signs.join("·") : "결재란(담당·팀장·과장/확인자)이 보이지 않는다");
    var docno = /(문서번호|발급번호|확인 코드)/.test(body);
    var dateok = /\d{4}[-.]\d{1,2}[-.]\d{1,2}|\d{4}년\s?\d{1,2}월/.test(body);
    add("D08", docno && dateok ? "PASS" : (opt.profile === "guide" ? "SKIP" : "WARN"),
      (docno ? "문서번호 있음" : "문서번호 없음") + " · " + (dateok ? "일자 있음" : "일자 없음"));

    var fail = checks.some(function (c) { return c.level === "FAIL"; });
    return {
      kind: kind, verdict: (counts[S1] || fail) ? "FAIL" : "PASS",
      counts: counts, findings: findings, checks: checks,
      chars: body.length, version: VERSION
    };
  }

  /* ── 안전 자동 수정 (글자 구간만) ─────────────────────────────────── */
  function fixText(seg, keepMarkup) {
    var out = seg, n = 0;
    /* 따옴표 — 짝이 맞을 때만 */
    if (/"[^"\n]*[가-힣]/.test(out)) {
      var q = curly(out, '"'); if (q !== out) { out = q; n++; }
    }
    if (/'[가-힣]/.test(out)) {
      var q1 = curly(out, "'"); if (q1 !== out) { out = q1; n++; }
    }
    RULES.forEach(function (r) {
      if (!r.fix) return;
      if (keepMarkup && /^M0[1-6]$/.test(r.id)) return;
      r.re.lastIndex = 0;
      var re = new RegExp(r.re.source, r.re.multiline ? "gm" : "g");
      var next = replaceSafe(out, re, r.fix);
      if (next !== out) { out = next; n++; }
    });
    return { text: out, n: n };
  }

  function fix(text, kind, opt) {
    var kind2 = kind || kindOf(text);
    var keepMarkup = !!(opt && opt.markdown);
    var fixed = 0;
    var out = mapText(text, kind2, function (seg) {
      var r = fixText(seg, keepMarkup);
      fixed += r.n;
      return r.text;
    });
    /* 문서 수준 — BOM·charset */
    if ((kind2 === "wml" || kind2 === "html") && out.charAt(0) !== BOM) {
      out = BOM + out;
      fixed++;
    }
    if (kind2 === "html" && !/charset\s*=\s*['"]?utf-8/i.test(out) && /<head[\s>]/i.test(out)) {
      out = out.replace(/<head([^>]*)>/i, '<head$1><meta charset="utf-8">');
      fixed++;
    }
    return { text: out, fixed: fixed };
  }

  /* ── 문서 말미 「발행 점검」 한 줄 ─────────────────────────────────── */
  function stampLine(res) {
    var c = res.counts;
    var parts = [
      res.verdict === "PASS" ? "발행 점검 PASS" : "발행 점검 확인 필요",
      "교정 S1 " + c.S1 + " · S2 " + c.S2,
      "마크업 " + (res.findings.filter(function (f) { return /^M0[1-4]$/.test(f.rule); }).length) + "건",
      "A4·여백 " + (res.checks.some(function (x) { return x.id === "D10" && x.level === "PASS"; }) ? "확인" : "미확인"),
      "UTF-8 BOM " + (res.checks.some(function (x) { return x.id === "D01" && x.level === "PASS"; }) ? "확인" : "—"),
      "게이트 v" + VERSION
    ];
    return parts.join(" · ");
  }

  function stamp(text, res, kind) {
    var line = stampLine(res);
    var when = new Date();
    var pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var at = when.getFullYear() + "-" + pad(when.getMonth() + 1) + "-" + pad(when.getDate()) +
      " " + pad(when.getHours()) + ":" + pad(when.getMinutes());
    if (kind === "wml") {
      /* WordML pPr 순서: spacing → jc (순서를 바꾸면 워드가 파일을 거부한다) */
      var p = "<w:p><w:pPr><w:spacing w:before='120'/><w:jc w:val='right'/></w:pPr><w:r><w:rPr>" +
        "<w:rFonts w:ascii='Malgun Gothic' w:hAnsi='Malgun Gothic' w:eastAsia='맑은 고딕' w:hint='eastAsia'/>" +
        "<w:color w:val='6B7280'/><w:sz w:val='14'/><w:szCs w:val='14'/></w:rPr>" +
        "<w:t>" + esc(line + " · " + at) + "</w:t></w:r></w:p>";
      var i = text.lastIndexOf("<w:sectPr");
      return i < 0 ? text.replace("</w:body>", p + "</w:body>") : text.slice(0, i) + p + text.slice(i);
    }
    if (kind === "html") {
      var div = "<div style=\"margin-top:10pt;padding-top:5pt;border-top:1pt solid #d1d5db;" +
        "font-size:7.4pt;color:#6b7280\">" + esc(line + " · " + at) + "</div>";
      return /<\/body>/i.test(text) ? text.replace(/<\/body>/i, div + "</body>") : text + div;
    }
    return text + "\n\n" + line + " (" + at + ")";
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ── 한 번에: 검사 → 수정 → 재검사 → 도장 ────────────────────────── */
  function guard(text, opt) {
    opt = opt || {};
    var kind = opt.kind || kindOf(text);
    var r1 = check(text, { kind: kind, profile: opt.profile, bom: opt.bom, markdown: opt.markdown });
    var out = text, fixed = 0;
    if (r1.counts.S1 > 0 || r1.verdict === "FAIL") {
      var f = fix(text, kind, { markdown: opt.markdown });
      out = f.text; fixed = f.fixed;
      r1 = check(out, { kind: kind, profile: opt.profile, bom: opt.bom, markdown: opt.markdown });
    }
    var res = r1;
    if (opt.stamp !== false) out = stamp(out, res, kind);
    var last = {
      verdict: res.verdict, counts: res.counts, checks: res.checks,
      findings: res.findings, fixed: fixed, name: opt.name || "",
      kind: kind, chars: res.chars, at: Date.now()
    };
    API.last = last;
    return { text: out, gate: last, report: report(last) };
  }

  function report(g) {
    if (!g) return "";
    var c = g.counts || { S1: 0, S2: 0, S3: 0 };
    var tail = g.verdict === "PASS" ? "통과" : "확인 필요";
    return "발행 점검 " + tail + (g.fixed ? " — 자동 교정 " + g.fixed + "건" : "") +
      " · S1 " + c.S1 + " · S2 " + c.S2 + (g.name ? " · " + g.name : "");
  }

  function badge(g, el) {
    var ok = g && g.verdict === "PASS";
    var html = '<span class="pg-badge" style="display:inline-block;margin-left:6px;padding:2px 8px;' +
      "border-radius:999px;font-size:11px;font-weight:700;vertical-align:middle;" +
      (ok ? "background:#065f46;color:#d1fae5;" : "background:#7f1d1d;color:#fee2e2;") + '">' +
      (ok ? "✓ 발행 점검 통과" : "! 발행 점검 확인") + "</span>";
    if (el) {
      var node = typeof el === "string"
        ? document.getElementById(el.charAt(0) === "#" ? el.slice(1) : el) : el;
      if (node) {
        var host = node.parentNode;
        var old = host && host.querySelector(".pg-badge");
        if (old) old.remove();
        var wrap = document.createElement("span");
        wrap.innerHTML = html;  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        if (host) host.insertBefore(wrap.firstChild, node.nextSibling);
      }
    }
    return html;
  }

  var API = {
    VERSION: VERSION, RULES: RULES, last: null,
    kindOf: kindOf, plain: plain, check: check, fix: fix, guard: guard,
    stamp: stamp, report: report, badge: badge
  };
  global.KOFIU_PUBLISH_GATE = API;
})(typeof window !== "undefined" ? window : this);
