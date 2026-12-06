/*!
 * package.js — 「KoFIU 특강·하네스 통합 패키지」 브라우저 내 .zip 생성기
 * -----------------------------------------------------------------------------
 * 포털(/)과 하네스(/harness/)의 [통합 패키지 .zip] 버튼 하나로 아래 5개 파일을
 * 서버에 아무것도 보내지 않고 이 브라우저 안에서 조립해 내려받는다(외부 전송 0B).
 *
 *   00-안내.txt                     UTF-8
 *   01-실무-프롬프트-12종.csv        UTF-8 BOM · prompts-data.js 의 12종 전문
 *   02-R1-R13-탐지규칙-일람.csv      UTF-8 BOM · package-data.js 의 14행(R1b 포함)
 *   03-현업도입-자가진단-안내.doc    UTF-8 BOM · WordprocessingML(A4)
 *   04-1장-요약-핸드아웃.doc         UTF-8 BOM · WordprocessingML(A4 1장)
 *
 * ZIP은 무압축(store, method 0) · 파일명 UTF-8 플래그 0x0800 · CRC-32 포함 —
 * 한글 파일명이 Windows·macOS·Linux에서 모두 그대로 보인다.
 * 의존: assets/package-data.js · assets/prompts-data.js · assets/handout-data.js
 */
(function () {
  "use strict";

  var D = window.KOFIU_PACKAGE_DATA;
  var PD = window.KOFIU_PROMPTS;
  var HO = window.KOFIU_HANDOUT;
  if (!D || !PD || !HO) return;

  /* ── 공통 유틸 ─────────────────────────────────────────────────────────── */
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function kstNow() {
    var n = new Date();
    return new Date(n.getTime() + n.getTimezoneOffset() * 60000 + 9 * 3600000);
  }
  function ymd(d) { return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
  function stamp(d) {
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " +
      pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST";
  }
  function pcode(t) { return "P" + (String(t.no).length < 2 ? "0" + t.no : t.no); }
  function varLine(t) { return t.vars.map(function (x) { return x.label; }).join(" · "); }
  function xEsc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" }[c];
    }).replace(/\t/g, " ");
  }

  /* ── CSV (UTF-8 BOM · 항상 인용) ───────────────────────────────────────── */
  function csvCell(v) { return '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"'; }
  function toCsv(rows) { return "\ufeff" + rows.map(function (r) { return r.map(csvCell).join(","); }).join("\r\n") + "\r\n"; }

  function promptCsv() {
    var rows = [["번호", "분류", "제목", "등급", "출력 형식", "고르는 변수", "프롬프트 전문"]];
    PD.templates.forEach(function (t) {
      rows.push([pcode(t), PD.catName(t.cat), t.title, t.grade || "", t.format || "",
        t.vars.map(function (x) { return x.label + "=" + (x.def || ""); }).join(" · "),
        PD.build(t.id, PD.defaults(t), t.slot && t.slot.sample, t.format)]);
    });
    return toCsv(rows);
  }

  function ruleCsv() {
    var rows = [["규칙", "이름", "심각도", "표준 임계값", "근거 법령", "설명"]];
    D.rules.forEach(function (r) { rows.push([r.id, r.name, r.sev, r.threshold, r.law, r.note]); });
    return toCsv(rows);
  }

  /* ── WordprocessingML 공통 ─────────────────────────────────────────────── */
  var W_TW = 10546;
  var FONT = ["맑은 고딕", "Malgun Gothic"];

  function rPr(o) {
    o = o || {};
    var s = '<w:rPr><w:rFonts w:ascii="' + FONT[1] + '" w:hAnsi="' + FONT[1] + '" w:eastAsia="' + FONT[0] + '" w:hint="eastAsia"/>';
    if (o.b) s += "<w:b/>";
    if (o.i) s += "<w:i/>";
    if (o.color) s += '<w:color w:val="' + o.color + '"/>';
    if (o.sz) s += '<w:sz w:val="' + o.sz + '"/><w:szCs w:val="' + o.sz + '"/>';
    return s + "</w:rPr>";
  }
  function run(text, o) { return "<w:r>" + rPr(o) + '<w:t xml:space="preserve">' + xEsc(text) + "</w:t></w:r>"; }
  function para(content, o) {
    o = o || {};
    var pp = "<w:pPr>";
    if (o.keep) pp += "<w:keepNext/>";
    if (o.border) pp += "<w:pBdr><w:top w:val='single' w:sz='8' w:space='1' w:color='0F172A'/></w:pBdr>";
    pp += '<w:spacing w:before="' + (o.before || 0) + '" w:after="' + (o.after == null ? 40 : o.after) +
      '" w:line="' + (o.line || 240) + '" w:lineRule="auto"/>';
    if (o.align) pp += '<w:jc w:val="' + o.align + '"/>';
    pp += "</w:pPr>";
    return "<w:p>" + pp + (content == null ? "" : content) + "</w:p>";
  }
  function cell(content, width, o) {
    o = o || {};
    var tc = '<w:tcPr><w:tcW w:w="' + width + '" w:type="dxa"/>';
    if (o.span) tc += '<w:gridSpan w:val="' + o.span + '"/>';
    if (o.fill) tc += '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>';
    tc += '<w:vAlign w:val="' + (o.valign || "top") + '"/></w:tcPr>';
    var ps = String(content == null ? "" : content).split("\n").map(function (line) {
      return para(run(line, { sz: o.sz || 15, b: o.b, color: o.color }), { after: 0, line: 215 });
    }).join("");
    return "<w:tc>" + tc + (ps || run("", {})) + "</w:tc>";
  }
  function tbl(grid, rows, o) {
    o = o || {};
    var total = grid.reduce(function (a, b) { return a + b; }, 0);
    var bd = ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (k) {
      return "<w:" + k + " w:val='single' w:sz='4' w:space='0' w:color='" + (o.color || "94A3B8") + "'/>";
    }).join("");
    return "<w:tbl><w:tblPr><w:tblW w:w='" + total + "' w:type='dxa'/><w:jc w:val='center'/>" +
      "<w:tblBorders>" + bd + "</w:tblBorders>" +
      "<w:tblCellMar><w:top w:w='26' w:type='dxa'/><w:left w:w='54' w:type='dxa'/>" +
      "<w:bottom w:w='26' w:type='dxa'/><w:right w:w='54' w:type='dxa'/></w:tblCellMar></w:tblPr>" +
      "<w:tblGrid>" + grid.map(function (w) { return '<w:gridCol w:w="' + w + '"/>'; }).join("") + "</w:tblGrid>" +
      rows.join("") + "</w:tbl>";
  }
  function tr(cells, o) {
    o = o || {};
    return "<w:tr>" + (o.header ? "<w:trPr><w:tblHeader/></w:trPr>" : "<w:trPr><w:cantSplit/></w:trPr>") +
      cells.join("") + "</w:tr>";
  }
  function th(text, width, o) {
    o = o || {};
    return cell(text, width, { fill: "F1F5F9", b: 1, valign: "center", sz: o.sz || 15 });
  }
  function head(text, o) {
    o = o || {};
    return para(run(text, { b: 1, sz: 18, color: o.color || "1D4ED8" }),
      { before: o.before == null ? 150 : o.before, after: 36, border: o.border !== false, keep: true });
  }
  function wml(body, landscapeNote) {
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + "\n" +
      '<?mso-application progid="Word.Document"?>' + "\n" +
      '<w:wordDocument xmlns:w="http://schemas.microsoft.com/office/word/2003/wordml" ' +
      'xmlns:wx="http://schemas.microsoft.com/office/word/2003/auxHint" ' +
      'xmlns:o="urn:schemas-microsoft-com:office:office" ' +
      'xmlns:aml="http://schemas.microsoft.com/aml/2001/core" ' +
      'w:macrosPresent="no" w:embeddedObjPresent="no" w:ocxPresent="no" xml:space="preserve">' +
      "<w:docPr><w:view w:val='print'/><w:zoom w:percent='100'/><w:defaultTabStop w:val='720'/>" +
      "<w:drawingGridHorizontalSpacing w:val='360'/><w:characterSpacingControl w:val='compressPunctuation'/></w:docPr>" +
      "<w:fonts><w:defaultFonts w:ascii='" + FONT[1] + "' w:hAnsi='" + FONT[1] + "' w:eastAsia='" + FONT[0] + "' w:cs='" + FONT[1] + "'/></w:fonts>" +
      "<w:styles><w:style w:type='paragraph' w:default='on' w:styleId='Normal'><w:name w:val='Normal'/>" +
      "<w:rPr><w:rFonts w:ascii='" + FONT[1] + "' w:hAnsi='" + FONT[1] + "' w:eastAsia='" + FONT[0] + "' w:hint='eastAsia'/>" +
      "<w:sz w:val='16'/><w:szCs w:val='16'/></w:rPr></w:style>" +
      "<w:style w:type='table' w:styleId='TableNormal'><w:name w:val='Table Normal'/><w:rPr><w:sz w:val='15'/></w:rPr></w:style></w:styles>" +
      "<w:body>" + body.join("") +
      "<w:sectPr><w:pgSz w:w='11906' w:h='16838'/>" +
      "<w:pgMar w:top='623' w:right='680' w:bottom='623' w:left='680' w:header='300' w:footer='300' w:gutter='0'/>" +
      "<w:cols w:space='720'/><w:docGrid w:linePitch='312'/></w:sectPr>" +
      "</w:body></w:wordDocument>";
  }

  /* ── 03 · 현업 AI 도입 자가진단 안내 (.doc) ───────────────────────────── */
  function diagDoc(at) {
    var G = D.diag;
    var B = [];
    B.push(para(run(G.title + " — 안내", { b: 1, sz: 30 }), { align: "center", after: 16, line: 300 }));
    B.push(para(run(D.event.course + " · " + D.event.when, { sz: 14, color: "334155" }), { align: "center", after: 12, line: 200 }));
    B.push(para(run("강사 " + D.event.lecturer + " · 생성 " + stamp(at) + " · 브라우저 로컬 생성(외부 전송 0B)", { sz: 12, color: "475569" }), { align: "center", after: 26, line: 200 }));
    B.push(para(run(G.intro, { sz: 14 }), { after: 20, line: 230 }));

    B.push(head("1. 5문항 — 지금 우리 부서를 그대로 고릅니다"));
    var grid = [700, 4300, 5546];
    var rows = [tr([th("No", grid[0]), th("문항", grid[1]), th("보기 (배점)", grid[2])], { header: true })];
    G.questions.forEach(function (q) {
      rows.push(tr([
        cell(String(q.no), grid[0], { sz: 16, b: 1, color: "1D4ED8", valign: "center" }),
        cell(q.q, grid[1], { sz: 15 }),
        cell(q.opts.map(function (o) { return "□ " + o[0] + " (" + o[1] + "점)"; }).join("\n"), grid[2], { sz: 14 })
      ]));
    });
    B.push(tbl(grid, rows));

    B.push(head("2. 점수와 등급 — 100점 환산"));
    var g2 = [1200, 1800, 7546];
    B.push(tbl(g2, G.grades.map(function (g) {
      return tr([cell(g[0] + "점", g2[0], { b: 1, valign: "center" }), cell(g[1], g2[1], { b: 1 }), cell(g[2], g2[2])]);
    })));
    B.push(para(run("배점은 선택지마다 고정입니다 — 같은 답이면 같은 점수가 나옵니다. 화면(/harness/#diagnose)은 5문항을 고르는 즉시 점수·등급·추천 기능 1~3순위를 계산합니다.", { sz: 12, color: "475569" }), { before: 20, after: 16, line: 200 }));

    B.push(head("3. 4단계 — 재고, 정하고, 결재하고, 다시 잽니다"));
    B.push(tbl([W_TW], G.steps.map(function (s) {
      return tr([cell("▸ " + s[0] + "\n" + s[1], W_TW, { sz: 14 })]);
    })));

    B.push(head("4. 결재 전 체크리스트 8"));
    var c3 = [3515, 3515, 3516];
    var crows = [];
    for (var i = 0; i < G.checklist.length; i += 2) {
      crows.push(tr([
        cell("□ " + G.checklist[i], c3[0], { sz: 14 }),
        cell(G.checklist[i + 1] ? "□ " + G.checklist[i + 1] : "", c3[1], { sz: 14 }),
        cell("", c3[2], { sz: 14 })
      ]));
    }
    B.push(tbl(c3, crows));

    B.push(head("5. 4주 실행 계획 — 손으로 채우는 표"));
    var w4 = [1100, 3800, 3000, 2646];
    var plan = [tr([th("주차", w4[0]), th("할 일", w4[1]), th("산출물", w4[2]), th("확인", w4[3])], { header: true })];
    [["1주", "표본 1건 마스킹 · 데이터 등급 확정", "비식별화 파일 · 등급 메모", "□"],
     ["2주", "R1~R13 분석 · 경보 유지/오탐 판단", "분석 리포트 · STR 초안", "□"],
     ["3주", "4주 계획서(.doc) 결재 · 보안 체크", "결재 문서 · 체크리스트", "□"],
     ["4주", "같은 표본으로 효과 재측정", "전후 비교 1장", "□"]].forEach(function (r) {
      plan.push(tr(r.map(function (v, k) { return cell(v, w4[k], { sz: 14 }); })));
    });
    B.push(tbl(w4, plan));

    B.push(para(run("출처 · 재현", { b: 1, sz: 14 }), { before: 130, after: 10, line: 190 }));
    [D.event.home + " (포털)", D.event.harness + "#diagnose (자가진단)", D.event.harness + "#plan (4주 계획서)",
     "이 문서는 브라우저에서 로컬 생성했습니다(WordprocessingML · A4 · UTF-8 BOM · 외부 전송 0B)."].forEach(function (s) {
      B.push(para(run("· " + s, { sz: 11, color: "475569" }), { after: 6, line: 185 }));
    });
    B.push(para(run("※ 본 안내는 교육·검토용입니다. 최종 판단과 보고 책임은 담당자·보고책임자에게 있습니다.", { sz: 11, color: "7C2D12" }), { before: 24, after: 0, line: 185 }));
    return "\ufeff" + wml(B);
  }

  /* ── 04 · 1장 요약 핸드아웃 (.doc · A4 1장) ───────────────────────────── */
  function handoutDoc(at) {
    var B = [];
    var G1 = [560, 3080, 2950, 3956];
    var G2 = [5273, 5273];
    var G3 = [3515, 3515, 3516];
    B.push(para(run(HO.title, { b: 1, sz: 30 }), { align: "center", after: 14, line: 280 }));
    B.push(para(run(HO.subtitle + " · " + HO.event, { sz: 14, color: "334155" }), { align: "center", after: 10, line: 200 }));
    B.push(para(run(HO.when, { sz: 12, color: "475569" }), { align: "center", after: 20, line: 200 }));
    B.push(para(run(HO.lead, { sz: 13, color: "78350F" }), { after: 18, line: 200 }));

    B.push(head("1. 실무 프롬프트 12종 — 무엇을 넣고 무엇이 나오는가", { before: 100 }));
    var rows = [tr([th("No", G1[0]), th("프롬프트 · 출력 형식", G1[1]), th("넣는 것 (슬롯)", G1[2]),
      th("고르는 변수 (화면에서 선택)", G1[3])], { header: true })];
    PD.templates.forEach(function (t) {
      rows.push(tr([
        cell(pcode(t), G1[0], { sz: 14, color: "1D4ED8", b: 1 }),
        cell(t.title + " · " + t.format, G1[1], { sz: 15, b: 1 }),
        cell(t.slot.label, G1[2], { sz: 14 }),
        cell(varLine(t), G1[3], { sz: 14, color: "334155" })
      ]));
    });
    B.push(tbl(G1, rows));

    B.push(head("2. AI 보안 수칙 9 — 붙이기 전에", { before: 110 }));
    var rrows = [];
    for (var i = 0; i < HO.rules.length; i += 2) {
      var a = HO.rules[i], b = HO.rules[i + 1];
      rrows.push(tr([
        cell(a.n + ". " + a.h + " — " + a.b, G2[0], { sz: 13 }),
        cell(b ? (b.n + ". " + b.h + " — " + b.b) : "", G2[1], { sz: 13 })
      ]));
    }
    B.push(tbl(G2, rrows));

    B.push(head("3. 붙이기 전 3확인 · 오늘 3분", { before: 110 }));
    B.push(tbl(G3, [tr(HO.checks.map(function (c, k) {
      return cell("□ " + c.n + ". " + c.h + "\n" + c.b, G3[k], { sz: 13 });
    }))]));
    B.push(tbl(G3, [tr(HO.start.map(function (s, k) {
      return cell("▸ " + s.h + "\n" + s.b, G3[k], { sz: 13, color: "0F766E" });
    }))]));

    B.push(para(run("출처 · 재현 · 문서번호", { b: 1, sz: 13 }), { before: 90, after: 8, line: 190 }));
    HO.sources.concat([
      "생성 " + stamp(at) + " · 브라우저 로컬 생성(WordprocessingML · A4 1장 · UTF-8 BOM · 외부 전송 0B)"
    ]).forEach(function (line) { B.push(para(run("· " + line, { sz: 10, color: "475569" }), { after: 4, line: 175 })); });
    B.push(para(run(HO.disclaimer, { sz: 10, color: "7C2D12" }), { before: 18, after: 0, line: 175 }));
    return "\ufeff" + wml(B);
  }

  /* ── 00 · 안내.txt ─────────────────────────────────────────────────────── */
  function readme(at) {
    var L = [];
    L.push("KoFIU 특강·하네스 통합 패키지");
    L.push("=".repeat(46));
    L.push("");
    L.push("강의   " + D.event.title);
    L.push("과정   " + D.event.course);
    L.push("일시   " + D.event.when);
    L.push("강사   " + D.event.lecturer);
    L.push("생성   " + stamp(at) + " · 브라우저 로컬 조립(외부 전송 0B)");
    L.push("포털   " + D.event.home);
    L.push("하네스 " + D.event.harness);
    L.push("");
    L.push("구성 — 5개 파일");
    L.push("  00-안내.txt                 이 파일");
    L.push("  01-실무-프롬프트-12종.csv   실무 프롬프트 12종 전문 (UTF-8 BOM · Excel 바로 열림)");
    L.push("  02-R1-R13-탐지규칙-일람.csv R1~R13 탐지규칙 14행 — 임계값·근거 법령·설명 (UTF-8 BOM)");
    L.push("  03-현업도입-자가진단-안내.doc  5문항·100점·4주 계획 안내 (A4 · WordML · UTF-8 BOM)");
    L.push("  04-1장-요약-핸드아웃.doc        프롬프트 12종 + 보안 수칙 9 (A4 1장 · UTF-8 BOM)");
    L.push("");
    L.push("사용법");
    L.push("  1) 01·02 CSV는 Excel에서 바로 열립니다. 앞에 BOM(EF BB BF)이 붙어 한글이 깨지지 않습니다.");
    L.push("  2) 03·04 .doc는 Word·한글에서 [파일 → 불러오기]로 엽니다. 형식 경고가 뜨면 [예]를 누르세요.");
    L.push("  3) 프롬프트에는 실제 개인정보를 넣지 마세요. /harness/#masker에서 가명 처리한 표만 붙입니다.");
    L.push("  4) 본인 파일 없이 전체 흐름을 보려면 " + D.event.harness + " 의 [⚡ 1초 시연]에서");
    L.push("     금융정보분석원·은행·가상자산사업자 샘플을 1클릭으로 불러오세요(R1~R13 탐지 + 0바이트 마스킹).");
    L.push("");
    L.push("0바이트 원칙");
    L.push("  이 패키지는 서버에서 내려받은 파일이 아니라, 지금 열려 있는 페이지가 브라우저 메모리에서");
    L.push("  직접 조립한 ZIP입니다. 조립·다운로드 동안 외부로 나간 데이터는 0바이트이며,");
    L.push("  ZIP은 무압축(store) + 파일명 UTF-8 플래그(0x0800)로 한글 파일명이 모든 OS에서 그대로 보입니다.");
    L.push("");
    L.push("다시 만들기");
    L.push("  " + D.event.home + " 또는 " + D.event.harness + " 에서 [통합 패키지 .zip] 버튼을 누르면");
    L.push("  같은 5개 파일이 그때의 문구로 다시 조립됩니다.");
    L.push("");
    L.push("※ 본 자료는 교육·검토용입니다. 최종 판단과 보고 책임은 담당자·보고책임자에게 있습니다.");
    return L.join("\r\n") + "\r\n";
  }

  /* ── ZIP (store · UTF-8 flag 0x0800) ──────────────────────────────────── */
  var CRC_TABLE = (function () {
    var t = new Uint32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[n] = c >>> 0;
    }
    return t;
  })();

  function crc32(bytes) {
    var c = 0xFFFFFFFF;
    for (var i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }

  var enc = new TextEncoder();

  function dosDateTime(d) {
    var time = (d.getHours() << 11) | (d.getMinutes() << 5) | Math.floor(d.getSeconds() / 2);
    var date = ((d.getFullYear() - 1980) << 9) | ((d.getMonth() + 1) << 5) | d.getDate();
    return { time: time & 0xFFFF, date: date & 0xFFFF };
  }

  function zipStore(entries, at) {
    var dt = dosDateTime(at);
    var locals = [], centrals = [], offset = 0, total = 0;
    entries.forEach(function (e) {
      var name = enc.encode(e.name);
      var data = e.data;
      var crc = crc32(data);
      var lh = new Uint8Array(30 + name.length);
      var dv = new DataView(lh.buffer);
      dv.setUint32(0, 0x04034B50, true);
      dv.setUint16(4, 20, true);          // version needed
      dv.setUint16(6, 0x0800, true);      // UTF-8 filename flag
      dv.setUint16(8, 0, true);           // method 0 = store
      dv.setUint16(10, dt.time, true);
      dv.setUint16(12, dt.date, true);
      dv.setUint32(14, crc, true);
      dv.setUint32(18, data.length, true);
      dv.setUint32(22, data.length, true);
      dv.setUint16(26, name.length, true);
      dv.setUint16(28, 0, true);
      lh.set(name, 30);
      locals.push(lh, data);

      var ch = new Uint8Array(46 + name.length);
      var cv = new DataView(ch.buffer);
      cv.setUint32(0, 0x02014B50, true);
      cv.setUint16(4, 20, true);          // version made by
      cv.setUint16(6, 20, true);          // version needed
      cv.setUint16(8, 0x0800, true);
      cv.setUint16(10, 0, true);
      cv.setUint16(12, dt.time, true);
      cv.setUint16(14, dt.date, true);
      cv.setUint32(16, crc, true);
      cv.setUint32(20, data.length, true);
      cv.setUint32(24, data.length, true);
      cv.setUint16(28, name.length, true);
      cv.setUint16(30, 0, true);          // extra
      cv.setUint16(32, 0, true);          // comment
      cv.setUint16(34, 0, true);          // disk
      cv.setUint16(36, 0, true);          // internal attrs
      cv.setUint32(38, 0, true);          // external attrs
      cv.setUint32(42, offset, true);
      ch.set(name, 46);
      centrals.push(ch);

      offset += lh.length + data.length;
      total += ch.length;
    });

    var eocd = new Uint8Array(22);
    var ev = new DataView(eocd.buffer);
    ev.setUint32(0, 0x06054B50, true);
    ev.setUint16(4, 0, true);
    ev.setUint16(6, 0, true);
    ev.setUint16(8, entries.length, true);
    ev.setUint16(10, entries.length, true);
    ev.setUint32(12, total, true);
    ev.setUint32(16, offset, true);
    ev.setUint16(20, 0, true);

    var size = offset + total + eocd.length;
    var out = new Uint8Array(size);
    var p = 0;
    locals.forEach(function (b) { out.set(b, p); p += b.length; });
    centrals.forEach(function (b) { out.set(b, p); p += b.length; });
    out.set(eocd, p);
    return out;
  }

  /* ── 조립·내려받기 ─────────────────────────────────────────────────────── */
  function build(now) {
    var at = now || kstNow();
    var files = [
      { name: D.docs.readme, text: readme(at) },
      { name: D.docs.promptCsv, text: promptCsv() },
      { name: D.docs.ruleCsv, text: ruleCsv() },
      { name: D.docs.guideName, text: diagDoc(at) },
      { name: D.docs.handoutName, text: handoutDoc(at) }
    ];
    var entries = files.map(function (f) {
      return { name: f.name, data: typeof f.text === "string" ? enc.encode(f.text) : f.text };
    });
    var zip = zipStore(entries, at);
    return {
      at: at,
      name: "KoFIU_특강_하네스_통합패키지_" + ymd(at) + ".zip",
      files: files,
      entries: entries,
      bytes: zip
    };
  }

  function download(now) {
    var pkg = build(now);
    var blob = new Blob([pkg.bytes], { type: "application/zip" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = pkg.name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 8000);
    try {
      window.dispatchEvent(new CustomEvent("kofiu:package", { detail: { name: pkg.name, size: pkg.bytes.length } }));
    } catch (e) { /* 구형 브라우저 */ }
    return pkg;
  }

  function flash(el, text, bad) {
    if (!el) return;
    el.textContent = text;
    el.className = "pk-msg" + (bad ? " bad" : " ok");
  }

  function wire(btnId, msgId) {
    var btn = document.getElementById(btnId);
    var msg = document.getElementById(msgId);
    if (!btn) return;
    btn.addEventListener("click", function () {
      // 클릭 제스처 안에서 바로 조립·다운로드한다 — iOS Safari의 비동기 다운로드 차단을 피한다.
      var before = performance.getEntriesByType("resource").length;
      flash(msg, "5개 파일을 이 브라우저 안에서 조립하는 중…");
      try {
        var pkg = download();
        var net = Math.max(0, performance.getEntriesByType("resource").length - before);
        flash(msg, "내려받았습니다 — " + pkg.name + " · " + (pkg.bytes.length / 1024).toFixed(1) +
          "KB · 5개 파일 · 외부 전송 " + net + "B");
      } catch (e) {
        flash(msg, "조립하지 못했습니다: " + (e && e.message ? e.message : e), true);
      }
    });
  }

  window.KOFIU_PACKAGE = {
    version: D.version, updated: D.updated,
    build: build, download: download,
    readme: function () { return readme(kstNow()); },
    promptCsv: promptCsv, ruleCsv: ruleCsv,
    diagDoc: function () { return diagDoc(kstNow()); },
    handoutDoc: function () { return handoutDoc(kstNow()); },
    zipStore: zipStore, crc32: crc32,
    wire: wire
  };

  function init() {
    wire("pkDownload", "pkMsg");
    wire("pkDownloadH", "pkMsgH");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
