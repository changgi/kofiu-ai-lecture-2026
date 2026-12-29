/* KoFIU AI 실무 프롬프트 12종 · 보안 수칙 1장 요약 핸드아웃 — 화면 + .doc 생성기 (네트워크 요청 0건)
   -----------------------------------------------------------------------------
   /prompts/#handout 이 이 파일을 읽는다.
     · 왼쪽: A4 한 장에 실제로 들어가는 조판을 그대로 축소해 보여 준다(미리보기)
     · 「핸드아웃 .doc」 — WordprocessingML(A4·1장) · UTF-8 BOM · 브라우저 로컬 생성
     · 「한글용 .doc」 — 같은 내용을 HTML 문서로 (한글 [파일 → 불러오기]) · 인쇄 미리보기도 같은 조판
   프롬프트 12종은 assets/prompts-data.js, 보안 수칙은 assets/handout-data.js 에서 온다.
   이 파일은 조판만 맡는다 — 데이터를 따로 들고 있지 않다.
*/
(function () {
  "use strict";

  var HO = window.KOFIU_HANDOUT;
  var PD = window.KOFIU_PROMPTS;
  if (!HO || !PD) return;

  /* ── 공통 유틸 ─────────────────────────────────────────────────────────── */
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function xEsc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;" }[c];
    }).replace(/\t/g, " ");
  }
  function ymd(d) { return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
  function dayName(d) { return ["일", "월", "화", "수", "목", "금", "토"][d.getDay()]; }
  function fullDate(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "(" + dayName(d) + ")"; }
  function stampOf(d) { return fullDate(d) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST"; }
  function stamp(d) { return ymd(d) + "_" + pad(d.getHours()) + pad(d.getMinutes()); }

  /* 기기 시간대와 무관하게 KST(UTC+9)로 적는다 */
  function kstNow() {
    var now = new Date();
    return new Date(now.getTime() + now.getTimezoneOffset() * 60000 + 9 * 3600000);
  }

  function pcode(t) { return "P" + (t.no.length < 2 ? "0" + t.no : t.no); }
  function varLine(t) {
    return t.vars.map(function (x) { return x.label; }).join(" · ");
  }
  function valLine(t) {
    return t.vars.slice(0, 3).map(function (x) {
      return x.label + "=" + (x.def || "");
    }).join(" · ");
  }

  /* ── 미리보기 (화면) ───────────────────────────────────────────────────── */
  function drawPreview() {
    var rows = document.getElementById("hoRows");
    var rules = document.getElementById("hoRules");
    var foot = document.getElementById("hoFootL");
    if (rows) {
      rows.innerHTML = PD.templates.map(function (t) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        return '<div class="horow"><span class="n">' + esc(pcode(t)) + "</span><span class=\"m\">" +
          '<span class="t">' + esc(t.title) + '</span> <span class="d">· ' + esc(t.format) + "</span>" +
          '<span class="v">' + esc(t.slot.label) + " · " + esc(varLine(t)) + "</span></span></div>";
      }).join("");
    }
    if (rules) {
      rules.innerHTML = HO.rules.map(function (r) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        return "<div><b>" + r.n + "</b> " + esc(r.h) + " — " + esc(r.b) + "</div>";
      }).join("");
    }
    if (foot) {
      foot.textContent = "프롬프트 " + PD.templates.length + " · 보안 수칙 " + HO.rules.length +
        " · 확인 " + HO.checks.length + " · " + (HO.updated || "");
    }
  }

  /* ── 입력값 ───────────────────────────────────────────────────────────── */
  function docMeta() {
    var at = kstNow();
    var d = {
      at: at,
      name: (document.getElementById("hoName") || {}).value || "",
      dept: (document.getElementById("hoDept") || {}).value || "",
      count: PD.templates.length
    };
    d.code = "KF-AI-HO-" + ymd(at) + "-" + String((at.getTime() % 10000) + 10000).slice(1);
    return d;
  }

  /* ── WordprocessingML(.doc) 조판 — A4 한 장 ────────────────────────────── */
  var W_TW = 10546;                       /* A4 11906 - 좌우 여백 680×2 */
  var FONT = ["맑은 고딕", "Malgun Gothic"];

  function rPr(o) {
    o = o || {};
    var s = '<w:rPr><w:rFonts w:ascii="' + FONT[1] + '" w:hAnsi="' + FONT[1] + '" w:eastAsia="' + FONT[0] + '" w:hint="eastAsia"/>';
    if (o.b) s += "<w:b/>";
    if (o.color) s += '<w:color w:val="' + o.color + '"/>';
    if (o.sz) s += '<w:sz w:val="' + o.sz + '"/><w:szCs w:val="' + o.sz + '"/>';
    return s + "</w:rPr>";
  }
  function run(text, o) {
    return "<w:r>" + rPr(o) + '<w:t xml:space="preserve">' + xEsc(text) + "</w:t></w:r>";
  }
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
      return para(run(line, { sz: o.sz || 16, b: o.b, color: o.color }), { after: 0, line: 220 });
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
    return cell(text, width, { fill: "F1F5F9", b: 1, valign: "center", sz: o.sz || 16 });
  }
  function head(text, o) {
    o = o || {};
    return para(run(text, { b: 1, sz: 18, color: o.color || "1D4ED8" }),
      { before: o.before == null ? 150 : o.before, after: 36, border: o.border !== false, keep: true });
  }

  function wmlDoc(d) {
    var body = [];
    var G1 = [560, 3080, 2950, 3956];
    var G2 = [5273, 5273];
    var G3 = [3515, 3515, 3516];

    /* 표제 */
    body.push(para(run(HO.title, { b: 1, sz: 32 }), { align: "center", after: 20, line: 300 }));
    body.push(para(run(HO.subtitle + " · " + HO.event, { sz: 15, color: "334155" }), { align: "center", after: 16, line: 210 }));
    body.push(para(run(HO.when, { sz: 14, color: "475569" }), { align: "center", after: 30, line: 210 }));
    body.push(para(run(HO.lead, { sz: 14, color: "78350F" }), { after: 26, line: 210 }));

    /* 1. 프롬프트 12종 */
    body.push(head("1. 실무 프롬프트 12종 — 무엇을 넣고 무엇이 나오는가"));
    var rows = [tr([th("No", G1[0]), th("프롬프트 · 출력 형식", G1[1]), th("넣는 것 (슬롯)", G1[2]),
      th("고르는 변수 (화면에서 선택)", G1[3])], { header: true })];
    PD.templates.forEach(function (t) {
      rows.push(tr([
        cell(pcode(t), G1[0], { sz: 15, color: "1D4ED8", b: 1 }),
        cell(t.title + " · " + t.format, G1[1], { sz: 16, b: 1 }),
        cell(t.slot.label, G1[2], { sz: 15 }),
        cell(varLine(t), G1[3], { sz: 15, color: "334155" })
      ]));
    });
    body.push(tbl(G1, rows));

    /* 2. 보안 수칙 9 */
    body.push(head("2. AI 보안 수칙 9 — 붙이기 전에"));
    var rrows = [];
    for (var i = 0; i < HO.rules.length; i += 2) {
      var a = HO.rules[i], b = HO.rules[i + 1];
      rrows.push(tr([
        cell(a.n + ". " + a.h + " — " + a.b, G2[0], { sz: 15 }),
        cell(b ? (b.n + ". " + b.h + " — " + b.b) : "", G2[1], { sz: 15 })
      ]));
    }
    body.push(tbl(G2, rrows));

    /* 3. 3확인 + 오늘 3분 */
    body.push(head("3. 붙이기 전 3확인 · 오늘 3분"));
    body.push(tbl(G3, [tr(HO.checks.map(function (c, k) {
      return cell("□ " + c.n + ". " + c.h + "\n" + c.b, G3[k], { sz: 15 });
    }))]));
    body.push(tbl(G3, [tr(HO.start.map(function (s, k) {
      return cell("▸ " + s.h + "\n" + s.b, G3[k], { sz: 15, color: "0F766E" });
    }))]));

    /* 꼬리 — 출처·문서번호·KST */
    body.push(para(run("출처 · 재현 · 문서번호", { b: 1, sz: 15 }), { before: 130, after: 16, line: 200 }));
    HO.sources.concat([
      "인쇄본: 성명 " + (d.name || "미기재") + " · 부서 " + (d.dept || "미기재") + " · 생성 " + stampOf(d.at) +
      " · 문서번호 " + d.code,
      "이 문서는 브라우저에서 로컬 생성했습니다(WordprocessingML · A4 1장 · UTF-8 BOM · 외부 전송 0B)."
    ]).forEach(function (line) {
      body.push(para(run("· " + line, { sz: 12, color: "475569" }), { after: 8, line: 190 }));
    });
    body.push(para(run(HO.disclaimer, { sz: 12, color: "7C2D12" }), { before: 30, after: 0, line: 190 }));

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
      "<w:styles>" +
      "<w:style w:type='paragraph' w:default='on' w:styleId='Normal'><w:name w:val='Normal'/>" +
      "<w:rPr><w:rFonts w:ascii='" + FONT[1] + "' w:hAnsi='" + FONT[1] + "' w:eastAsia='" + FONT[0] + "' w:hint='eastAsia'/>" +
      "<w:sz w:val='16'/><w:szCs w:val='16'/></w:rPr></w:style>" +
      "<w:style w:type='table' w:styleId='TableNormal'><w:name w:val='Table Normal'/><w:rPr><w:sz w:val='15'/></w:rPr></w:style>" +
      "</w:styles>" +
      "<w:body>" + body.join("") +
      "<w:sectPr><w:pgSz w:w='11906' w:h='16838'/>" +
      "<w:pgMar w:top='623' w:right='680' w:bottom='623' w:left='680' w:header='300' w:footer='300' w:gutter='0'/>" +
      "<w:cols w:space='720'/><w:docGrid w:linePitch='312'/></w:sectPr>" +
      "</w:body></w:wordDocument>";
  }

  /* ── 한글용 .doc / 인쇄 미리보기 — 같은 조판 ───────────────────────────── */
  function htmlDoc(d) {
    var H = [];
    H.push('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">');
    H.push("<title>" + esc(HO.title + " — 1장 요약") + "</title>");
    H.push("<style>" +
      "@page{size:A4;margin:11mm 12mm}" +
      "body{font-family:'맑은 고딕','Malgun Gothic',sans-serif;color:#0F172A;font-size:8.4pt;line-height:1.45;margin:0}" +
      "h1{font-size:16pt;margin:0 0 1.2mm;text-align:center;letter-spacing:-.02em}" +
      ".sub{font-size:7.2pt;color:#334155;text-align:center;margin:0 0 .5mm}" +
      ".when{font-size:7pt;color:#475569;text-align:center;margin:0 0 1mm}" +
      ".lead{font-size:7pt;color:#78350F;margin:0 0 1.1mm}" +
      "h2{font-size:9.4pt;color:#1D4ED8;margin:2.2mm 0 1mm;padding-top:.8mm;border-top:1px solid #0F172A;page-break-after:avoid}" +
      "table{width:100%;border-collapse:collapse;margin:0 0 1.2mm;table-layout:fixed}" +
      "th,td{border:1px solid #94A3B8;padding:.7mm 1.1mm;vertical-align:top;text-align:left;word-break:keep-all}" +
      "th{background:#F1F5F9;font-weight:700}" +
      "td.n{color:#1D4ED8;font-weight:700;white-space:nowrap}" +
      "td.p b{font-size:8.8pt}" +
      "td.h{color:#047857}" +
      ".foot{font-size:6.4pt;color:#475569;margin:.4mm 0 0}" +
      ".dis{font-size:6.4pt;color:#7C2D12;margin:1mm 0 0}" +
      ".nw{white-space:nowrap}" +
      "</style></head><body>");
    H.push("<h1>" + esc(HO.title) + "</h1>");
    H.push('<p class="sub">' + esc(HO.subtitle) + " · " + esc(HO.event) + "</p>");
    H.push('<p class="when">' + esc(HO.when) + "</p>");
    H.push('<p class="lead">' + esc(HO.lead) + "</p>");

    H.push("<h2>1. 실무 프롬프트 12종 — 무엇을 넣고 무엇이 나오는가</h2>");
    H.push("<table><colgroup><col style='width:5.3%'><col style='width:29.2%'><col style='width:28%'><col style='width:37.5%'></colgroup>" +
      "<tr><th>No</th><th>프롬프트 · 출력 형식</th><th>넣는 것 (슬롯)</th><th>고르는 변수 (화면에서 선택)</th></tr>");
    PD.templates.forEach(function (t) {
      H.push("<tr><td class='n'>" + esc(pcode(t)) + "</td><td class='p'><b>" + esc(t.title) + "</b> · " +
        esc(t.format) + "</td><td>" + esc(t.slot.label) + "</td><td>" + esc(varLine(t)) + "</td></tr>");
    });
    H.push("</table>");

    H.push("<h2>2. AI 보안 수칙 9 — 붙이기 전에</h2>");
    H.push("<table><colgroup><col style='width:50%'><col style='width:50%'></colgroup>");
    for (var i = 0; i < HO.rules.length; i += 2) {
      var a = HO.rules[i], b = HO.rules[i + 1];
      H.push("<tr><td><b>" + a.n + ". " + esc(a.h) + "</b> — " + esc(a.b) + "</td><td>" +
        (b ? "<b>" + b.n + ". " + esc(b.h) + "</b> — " + esc(b.b) : "") + "</td></tr>");
    }
    H.push("</table>");

    H.push("<h2>3. 붙이기 전 3확인 · 오늘 3분</h2>");
    H.push("<table><colgroup><col style='width:33.3%'><col style='width:33.3%'><col style='width:33.4%'></colgroup><tr>");
    HO.checks.forEach(function (c) {
      H.push("<td>□ <b>" + c.n + ". " + esc(c.h) + "</b><br>" + esc(c.b) + "</td>");
    });
    H.push("</tr></table>");
    H.push("<table><colgroup><col style='width:33.3%'><col style='width:33.3%'><col style='width:33.4%'></colgroup><tr>");
    HO.start.forEach(function (s) {
      H.push("<td class='h'>▸ <b>" + esc(s.h) + "</b><br>" + esc(s.b) + "</td>");
    });
    H.push("</tr></table>");

    HO.sources.concat([
      "인쇄본: 성명 " + (d.name || "미기재") + " · 부서 " + (d.dept || "미기재") + " · 생성 " + stampOf(d.at) +
      " · 문서번호 " + d.code,
      "이 문서는 브라우저에서 로컬 생성했습니다(HTML · A4 1장 · UTF-8 BOM · 외부 전송 0B)."
    ]).forEach(function (line) { H.push('<p class="foot">· ' + esc(line) + "</p>"); });
    H.push('<p class="dis">' + esc(HO.disclaimer) + "</p>");
    H.push("</body></html>");
    return H.join("");
  }

  /* ── 내려받기·인쇄 ─────────────────────────────────────────────────────── */
  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }
  function baseName(d) {
    var who = d.name ? "_" + d.name.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_실무프롬프트12_보안수칙_핸드아웃" + who + "_" + stamp(d.at);
  }
  function flash(msg) {
    var el = document.getElementById("hoMsg");
    if (!el) return;
    el.textContent = msg;
    clearTimeout(flash.t);
    flash.t = setTimeout(function () { el.textContent = ""; }, 12000);
  }

  function issueDoc() {
    var d = docMeta();
    var xml = "\ufeff" + wmlDoc(d);
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    flash("한 장 핸드아웃을 내려받았습니다 — 워드에서 바로 열립니다(A4 1장). 형식 경고가 뜨면 [예]를 누르거나 「한글용 .doc」을 받으세요. · KST " +
      stampOf(d.at) + " · 외부 전송 0B");
    return xml;
  }
  function issueHwp() {
    var d = docMeta();
    var html = "\ufeff" + htmlDoc(d);
    download(baseName(d) + "_한글용.doc", html, "application/msword;charset=utf-8");
    flash("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 인쇄는 A4 1장으로 나옵니다. · 외부 전송 0B");
    return html;
  }
  function printDoc() {
    var d = docMeta();
    var w = window.open("", "_blank");
    if (!w) { flash("팝업이 막혔습니다 — 주소창 오른쪽의 팝업 허용을 눌러 주세요."); return null; }
    w.document.write(htmlDoc(d));  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
    w.document.close();
    setTimeout(function () { try { w.focus(); w.print(); } catch (e) {} }, 350);  // nextsast:ignore KR-GOV-KISA-4-03-EXCEPT-001 — 인쇄 창 focus·print 실패를 의도적으로 무시(팝업 차단 등)
    return true;
  }

  /* ── 시작 ─────────────────────────────────────────────────────────────── */
  function init() {
    if (!document.getElementById("hoRows")) return;
    drawPreview();
    var a = document.getElementById("hoDoc");
    var h = document.getElementById("hoHwp");
    var p = document.getElementById("hoPrint");
    if (a) a.addEventListener("click", issueDoc);
    if (h) h.addEventListener("click", issueHwp);
    if (p) p.addEventListener("click", printDoc);
  }

  window.KOFIU_HANDOUT_UI = {
    rows: function () { return PD.templates.map(function (t) { return { no: pcode(t), title: t.title, slot: t.slot.label, vars: varLine(t) }; }); },
    doc: function () { return wmlDoc(docMeta()); },
    html: function () { return htmlDoc(docMeta()); },
    downloadDoc: issueDoc,
    downloadHwp: issueHwp,
    print: printDoc,
    kst: kstNow
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
