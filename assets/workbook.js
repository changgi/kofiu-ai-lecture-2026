/* KoFIU 실무 프롬프트 워크북 & Q&A 모범답안집 — 화면 + .doc 생성기 (네트워크 요청 0건)
   -----------------------------------------------------------------------------
   /prompts/#workbook 이 이 파일을 읽는다.
     · 부서(6)·난이도(3)로 12종을 걸러 카드로 보여 주고, 카드마다 [전문 복사]
     · 「워크북 .doc」 — WordprocessingML(A4) · UTF-8 BOM · 브라우저 로컬 생성
     · 「한글용 .doc」 — 같은 내용을 HTML 문서로 (한글 [파일 → 불러오기])
     · 「인쇄 미리보기」 — 팝업에 같은 조판을 띄우고 인쇄
   프롬프트 본문은 assets/prompts-data.js, 현장 Q&A 15선은 presenter/qa-data.js 에서 온다.
   이 파일은 화면과 문서 조판만 맡는다 — 데이터를 따로 들고 있지 않다.
*/
(function () {
  "use strict";

  var WB = window.KOFIU_WORKBOOK;
  if (!WB || !window.KOFIU_PROMPTS) return;
  var PD = window.KOFIU_PROMPTS;
  var QA = window.KOFIU_QA15 || null;

  var ORDER = PD.templates.map(function (t) { return t.id; });
  var state = { dept: "all", level: "all" };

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
  function ymd(d) { d = d || new Date(); return "" + d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()); }
  function stamp(d) { d = d || new Date(); return ymd(d) + "_" + pad(d.getHours()) + pad(d.getMinutes()); }
  function dayName(d) { return ["일", "월", "화", "수", "목", "금", "토"][d.getDay()]; }
  function fullDate(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + "(" + dayName(d) + ")"; }
  function stampOf(d) { return fullDate(d) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes()) + " KST"; }
  function num(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ","); }

  /* ── 목록 : 지금 화면에 보이는 프롬프트 ───────────────────────────────── */
  function visibleIds() { return WB.filter(state.dept, state.level, ORDER); }
  function promptText(t) { return PD.build(t.id, PD.defaults(t), "", t.format); }
  function pcode(t) { return "P" + (t.no.length < 2 ? "0" + t.no : t.no); }
  function levelOf(id) { return WB.meta(id).level; }
  function levelLabel(id) { return WB.levelName(levelOf(id)); }

  /* ── Q&A : 워크북 사용 6문항 + 현장 15선 ──────────────────────────────── */
  function qaGroups() {
    var groups = [];
    if (WB.qaExtra && WB.qaExtra.length) {
      groups.push({ key: "use", label: "A. 프롬프트·워크북 사용", hint: "붙이기 전에 나오는 질문",
        items: WB.qaExtra });
    }
    if (QA && QA.items && QA.items.length) {
      var cats = (QA.cats || []).slice();
      cats.forEach(function (c) {
        var items = QA.items.filter(function (it) { return it.cat === c.k; });
        if (items.length) {
          groups.push({ key: c.k, label: "B. 현장 질문 — " + c.label, hint: c.hint || "", items: items });
        }
      });
      /* 분류에 없는 문항이 있으면 마지막에 붙인다 */
      var known = {};
      cats.forEach(function (c) { known[c.k] = 1; });
      var rest = QA.items.filter(function (it) { return !known[it.cat]; });
      if (rest.length) groups.push({ key: "etc", label: "B. 현장 질문 — 기타", hint: "", items: rest });
    }
    return groups;
  }
  function qaCount() {
    var n = (WB.qaExtra || []).length;
    if (QA && QA.items) n += QA.items.length;
    return n;
  }

  /* ── 화면 ─────────────────────────────────────────────────────────────── */
  function chipHtml(kind, list, cur) {
    return list.map(function (o) {
      return '<button type="button" role="tab" data-' + kind + '="' + o.k + '"' +
        (o.k === cur ? ' class="on" aria-selected="true"' : ' aria-selected="false"') +
        '><b>' + esc(o.short || o.label) + "</b>" +
        (o.note ? "<i>" + esc(o.note) + "</i>" : "") + "</button>";
    }).join("");
  }

  function itemCount(kind, k) {
    var pool = ORDER;
    if (kind === "dept" && k !== "all") pool = pool.filter(function (id) { return WB.meta(id).depts.indexOf(k) >= 0; });
    if (kind === "level" && k !== "all") pool = pool.filter(function (id) { return levelOf(id) === k; });
    return pool.length;
  }

  function drawFilters() {
    var deptBox = document.getElementById("wbDept");
    var lvlBox = document.getElementById("wbLevel");
    if (!deptBox || !lvlBox) return;
    deptBox.innerHTML = WB.depts.map(function (o) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      var n = o.k === "all" ? ORDER.length : itemCount("dept", o.k);
      return '<button type="button" role="tab" data-dept="' + o.k + '"' +
        (o.k === state.dept ? ' class="on" aria-selected="true"' : ' aria-selected="false"') + ">" +
        "<b>" + esc(o.label) + "</b><em>" + n + "</em></button>";
    }).join("");
    lvlBox.innerHTML = WB.levels.map(function (o) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      var n = o.k === "all" ? ORDER.length : itemCount("level", o.k);
      return '<button type="button" role="tab" data-level="' + o.k + '"' +
        (o.k === state.level ? ' class="on" aria-selected="true"' : ' aria-selected="false"') + ">" +
        "<b>" + esc(o.label) + "</b><em>" + n + "</em></button>";
    }).join("");
    [].slice.call(deptBox.querySelectorAll("button")).forEach(function (b) {
      b.addEventListener("click", function () { state.dept = b.getAttribute("data-dept"); drawFilters(); drawList(); });
    });
    [].slice.call(lvlBox.querySelectorAll("button")).forEach(function (b) {
      b.addEventListener("click", function () { state.level = b.getAttribute("data-level"); drawFilters(); drawList(); });
    });
  }

  function drawList() {
    var box = document.getElementById("wbList");
    if (!box) return;
    var ids = visibleIds();
    box.innerHTML = ids.map(function (id) {  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
      var t = PD.byId(id), m = WB.meta(id);
      var depts = m.depts.map(function (k) { return WB.deptName(k); }).join(" · ");
      return '<article class="wbcard" data-id="' + id + '">' +
        '<div class="wbch"><span class="pno">' + pcode(t) + "</span>" +
        '<span class="lv lv-' + m.level + '">' + esc(levelLabel(id)) + " · " + m.min + "분</span>" +
        '<span class="dp">' + esc(depts) + "</span></div>" +
        "<h3>" + esc(t.title) + "</h3>" +
        '<p class="wbk">' + esc(t.purpose) + "</p>" +
        '<dl class="wbin"><dt>넣는 것</dt><dd>' + esc(t.slot.label) + "</dd>" +
        "<dt>나오는 것</dt><dd>" + esc(t.kicker) + "</dd>" +
        "<dt>데이터 등급</dt><dd>" + esc(t.grade) + "</dd></dl>" +
        '<p class="wbtip"><b>쓰는 법</b> ' + esc(m.tip) + "</p>" +
        '<div class="wbacts"><button type="button" class="copy" data-copy="' + id + '">전문 복사</button>' +
        '<a href="#' + id + '" data-open="' + id + '">빌더에서 변수 바꾸기 →</a></div>' +
        "</article>";
    }).join("");
    [].slice.call(box.querySelectorAll("[data-copy]")).forEach(function (b) {
      b.addEventListener("click", function () {
        copyText(promptText(PD.byId(b.getAttribute("data-copy"))), b, document.getElementById("wbMsg"));
      });
    });
    [].slice.call(box.querySelectorAll("[data-open]")).forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        var id = a.getAttribute("data-open");
        if (window.KOFIU_PROMPT_BUILDER) window.KOFIU_PROMPT_BUILDER.open(id);
        document.getElementById("builder").scrollIntoView({ block: "start", behavior: "smooth" });
      });
    });
    var cnt = document.getElementById("wbCount");
    if (cnt) {
      cnt.innerHTML = "<b>" + ids.length + "</b>종 표시" +  // nextsast:ignore KR-GOV-KISA-1-04-XSS-001 — esc() 이스케이프·정적 HTML 골격 템플릿(로컬 분석기, 서버 전송 0) — 외부 입력 없음
        (state.dept === "all" && state.level === "all" ? " · 12종 전체" :
          " · " + esc(state.dept === "all" ? "부서 전체" : WB.deptName(state.dept)) +
          " / " + esc(state.level === "all" ? "난이도 전체" : WB.levelName(state.level)));
    }
    var dl = document.getElementById("wbDoc");
    if (dl) dl.textContent = "워크북 .doc 내려받기 (" + ids.length + "종)";
    var dl2 = document.getElementById("wbHwp");
    if (dl2) dl2.textContent = "한글용 .doc (" + ids.length + "종)";
    var note = document.getElementById("wbScope");
    if (note) {
      note.textContent = "지금 화면에 보이는 " + ids.length + "종이 문서에 들어갑니다" +
        (ids.length === 12 ? " — 12종 전체." : " — 전체는 부서·난이도를 ‘전체’로 두세요.") +
        " · Q&A " + qaCount() + "문항과 체크리스트 8항목은 늘 함께 들어갑니다.";
    }
  }

  function copyText(text, btn, msgEl) {
    function ok() {
      var old = btn.textContent;
      btn.classList.add("ok");
      btn.textContent = "복사됨 ✓";
      if (msgEl) msgEl.textContent = "붙여넣을 곳으로 가서 Ctrl+V(맥은 ⌘V). [자료] 자리에 마스킹 표를 붙이세요.";
      setTimeout(function () { btn.classList.remove("ok"); btn.textContent = old; }, 2000);
    }
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-1000px";
      document.body.appendChild(ta);
      ta.select();
      var done = false;
      try { done = document.execCommand("copy"); } catch (e) { done = false; }
      ta.remove();
      if (done) ok();
      else if (msgEl) msgEl.textContent = "자동 복사가 막혀 있습니다 — [빌더에서 변수 바꾸기]로 열어 전체 복사를 누르세요.";
    }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(ok, fallback);
    else fallback();
  }

  /* ── WordprocessingML(.doc) 조판 ───────────────────────────────────────── */
  var W_TW = 9638;                     /* A4 11906 - 좌우 여백 1134×2 */
  var FONT = ["맑은 고딕", "Malgun Gothic"];
  var MONO = ["Consolas", "Consolas"];

  function rPr(o) {
    o = o || {};
    var ascii = o.mono ? MONO[0] : FONT[1];
    var s = '<w:rPr><w:rFonts w:ascii="' + ascii + '" w:hAnsi="' + ascii + '" w:eastAsia="' + FONT[0] + '" w:hint="eastAsia"/>';
    if (o.b) s += "<w:b/>";
    if (o.i) s += "<w:i/>";
    if (o.color) s += '<w:color w:val="' + o.color + '"/>';
    if (o.sz) s += '<w:sz w:val="' + o.sz + '"/><w:szCs w:val="' + o.sz + '"/>';
    return s + "</w:rPr>";
  }
  function run(text, o) {
    if (Array.isArray(text)) return text.join("");   /* 이미 run() 마크업을 이어 붙인 경우 */
    return "<w:r>" + rPr(o) + '<w:t xml:space="preserve">' + xEsc(text) + "</w:t></w:r>";
  }
  function para(content, o) {
    o = o || {};
    var pp = "<w:pPr>";
    if (o.keep) pp += "<w:keepNext/>";
    if (o.border) pp += "<w:pBdr><w:top w:val='single' w:sz='4' w:space='1' w:color='9CA3AF'/></w:pBdr>";
    pp += '<w:spacing w:before="' + (o.before || 0) + '" w:after="' + (o.after == null ? 60 : o.after) +
      '" w:line="' + (o.line || 252) + '" w:lineRule="auto"/>';
    if (o.ind) pp += '<w:ind w:left="' + o.ind + '"/>';
    if (o.align) pp += '<w:jc w:val="' + o.align + '"/>';
    pp += "</w:pPr>";
    var payload = content == null ? "" : (Array.isArray(content) ? content.join("") : content);
    return "<w:p>" + pp + payload + "</w:p>";
  }
  function cell(content, width, o) {
    o = o || {};
    var tc = '<w:tcPr><w:tcW w:w="' + width + '" w:type="dxa"/>';
    if (o.span) tc += '<w:gridSpan w:val="' + o.span + '"/>';
    if (o.fill) tc += '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>';
    tc += '<w:vAlign w:val="' + (o.valign || "top") + '"/></w:tcPr>';
    var ps = String(content == null ? "" : content).split("\n").map(function (line) {
      return para(run(line, { sz: o.sz || 17, b: o.b, color: o.color, mono: o.mono, align: o.align }),
        { after: 0, line: o.mono ? 236 : 240 });
    }).join("");
    return "<w:tc>" + tc + (ps || para("", {})) + "</w:tc>";
  }
  function tbl(grid, rows, o) {
    o = o || {};
    var bd = ["top", "left", "bottom", "right", "insideH", "insideV"].map(function (k) {
      return "<w:" + k + " w:val='single' w:sz='4' w:space='0' w:color='" + (o.color || "6B7280") + "'/>";
    }).join("");
    return "<w:tbl><w:tblPr><w:tblW w:w='" + W_TW + "' w:type='dxa'/><w:jc w:val='center'/>" +
      "<w:tblBorders>" + bd + "</w:tblBorders>" +
      "<w:tblCellMar><w:top w:w='34' w:type='dxa'/><w:left w:w='60' w:type='dxa'/>" +
      "<w:bottom w:w='34' w:type='dxa'/><w:right w:w='60' w:type='dxa'/></w:tblCellMar></w:tblPr>" +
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
    return cell(text, width, { fill: "F3F4F6", b: 1, align: "center", valign: "center", sz: o.sz || 16 });
  }
  function head(text, o) {
    o = o || {};
    return para(run(text, { b: 1, sz: 20, color: o.color || "0F172A" }),
      { before: o.before == null ? 220 : o.before, after: 70, border: o.border !== false, keep: true });
  }

  function docMeta() {
    var now = new Date();
    var opts = {
      at: now,
      author: (document.getElementById("wbAuthor") || {}).value || "",
      dept: (document.getElementById("wbDeptName") || {}).value || "",
      ids: visibleIds()
    };
    opts.code = "KF-AI-WB-" + ymd(now) + "-" + String(Math.abs(now.getTime()) % 10000);
    opts.count = opts.ids.length;
    return opts;
  }

  function countsByLevel(ids) {
    var c = { intro: 0, work: 0, deep: 0 };
    ids.forEach(function (id) { c[levelOf(id)] = (c[levelOf(id)] || 0) + 1; });
    return "입문 " + c.intro + " · 실무 " + c.work + " · 심화 " + c.deep;
  }

  function wmlDoc(d) {
    var body = [];
    var ids = d.ids;
    var qa = qaGroups();
    var qn = qaCount();

    /* ── 표지 ── */
    body.push(para(run(WB.event, { sz: 15, color: "374151" }), { align: "center", after: 30 }));
    body.push(para(run(WB.title, { b: 1, sz: 40 }), { align: "center", after: 0, line: 280 }));
    body.push(para(run(WB.title2, { b: 1, sz: 40 }), { align: "center", after: 40, line: 280 }));
    body.push(para(run(WB.subtitle, { sz: 17, color: "1E293B" }), { align: "center", after: 40 }));
    body.push(para(run(WB.when, { sz: 14, color: "4B5563" }), { align: "center", after: 160 }));

    var mg = [1500, 3319, 1500, 3319];
    body.push(tbl(mg, [
      tr([cell("문서번호", 1500, { fill: "F3F4F6", b: 1 }), cell(d.code, 3319),
        cell("발급", 1500, { fill: "F3F4F6", b: 1 }), cell(stampOf(d.at), 3319)]),
      tr([cell("작성자", 1500, { fill: "F3F4F6", b: 1 }), cell(d.author || "미기재", 3319),
        cell("소속·부서", 1500, { fill: "F3F4F6", b: 1 }), cell(d.dept || "미기재", 3319)]),
      tr([cell("담은 프롬프트", 1500, { fill: "F3F4F6", b: 1 }),
        cell(d.count + "종 (" + countsByLevel(ids) + ")", 3319),
        cell("예상 Q&A", 1500, { fill: "F3F4F6", b: 1 }), cell(qn + "문항 · 체크리스트 8항목", 3319)]),
      tr([cell("행사", 1500, { fill: "F3F4F6", b: 1 }), cell(WB.when, W_TW - 1500, { span: 3 })]),
      tr([cell("열람·재현", 1500, { fill: "F3F4F6", b: 1 }),
        cell("https://kofiu.archives.ai.kr/prompts/#workbook — 브라우저 로컬 생성 · 외부 전송 0B", W_TW - 1500, { span: 3 })])
    ]));

    /* ── 쓰는 법 3단계 ── */
    body.push(head("이 워크북 쓰는 법"));
    body.push(tbl([700, 3000, 5938], [tr([th("단계", 700), th("무엇을", 3000), th("왜", 5938)], { header: true })].concat(
      WB.steps.map(function (s) {
        return tr([cell(s.n, 700, { align: "center", b: 1, sz: 18 }), cell(s.h, 3000, { b: 1 }),
          cell(s.b, 5938, { sz: 15 })]);
      })
    )));

    /* ── 목차 ── */
    body.push(head("차례"));
    body.push(tbl([700, 3000, 5938], [tr([th("장", 700), th("내용", 3000), th("들어 있는 것", 5938)], { header: true })].concat([
      tr([cell("1", 700, { align: "center", b: 1 }), cell("데이터 등급과 망분리 주의사항", 3000, { b: 1 }),
        cell("등급 3갈래 · 주의 6항목 · 프롬프트별 등급", 5938, { sz: 15 })]),
      tr([cell("2", 700, { align: "center", b: 1 }), cell("실무 프롬프트 " + d.count + "종", 3000, { b: 1 }),
        cell("한눈에 표 · 프롬프트 전문 · 쓰는 법 · 주의", 5938, { sz: 15 })]),
      tr([cell("3", 700, { align: "center", b: 1 }), cell("예상 Q&A 모범답안 " + qn + "문항", 3000, { b: 1 }),
        cell("15초 답변(결론) · 60초 답변(근거) · 근거 3줄", 5938, { sz: 15 })]),
      tr([cell("4", 700, { align: "center", b: 1 }), cell("붙이기 전 체크리스트", 3000, { b: 1 }),
        cell("8항목 · 손으로 표시하는 확인란", 5938, { sz: 15 })]),
      tr([cell("부록", 700, { align: "center", b: 1 }), cell("출처·재현·면책", 3000, { b: 1 }),
        cell("프롬프트 원문 위치 · 검사 · 판단 책임", 5938, { sz: 15 })])
    ])));

    /* ── 1. 등급·망분리 ── */
    body.push(head("1. 데이터 등급과 망분리 주의사항", { border: false, before: 240 }));
    body.push(para(run("같은 프롬프트라도 넣는 데이터에 따라 쓸 수 있는 곳이 달라집니다. 등급이 애매하면 가장 높은 쪽(개인정보·망분리)으로 취급하세요.",
      { sz: 16, color: "1F2937" }), { after: 80 }));
    var gw = [800, 1400, 2100, 2900, 2438];
    body.push(tbl(gw, [tr([th("등급", gw[0]), th("이름", gw[1]), th("무엇", gw[2]), th("어디에 넣나", gw[3]), th("이 워크북에서는", gw[4])], { header: true })].concat(
      WB.grades.map(function (g) {
        return tr([cell(g.k, gw[0], { align: "center", b: 1 }), cell(g.name, gw[1], { b: 1 }),
          cell(g.what, gw[2], { sz: 15 }), cell(g.where, gw[3], { sz: 15 }), cell(g.wb, gw[4], { sz: 14 })]);
      })
    )));

    body.push(para(run("망분리 주의사항 6", { b: 1, sz: 18 }), { before: 200, after: 60, keep: true }));
    WB.airgap.forEach(function (a, i) {
      body.push(para([run((i + 1) + ") ", { b: 1, sz: 16 }), run(a.h, { b: 1, sz: 16 })], { after: 10, keep: true }));
      body.push(para(run(a.b, { sz: 15, color: "1F2937" }), { after: 60, ind: 240 }));
    });

    /* ── 2. 프롬프트 ── */
    body.push(head("2. 실무 프롬프트 " + d.count + "종", { border: false, before: 240 }));
    body.push(para(run("프롬프트 전문은 변수를 기본값으로 둔 상태입니다. 화면에서 변수를 바꾸면 문장이 다시 조립되고, [자료] 자리에 마스킹한 표를 붙이면 완성됩니다.",
      { sz: 16, color: "1F2937" }), { after: 90 }));

    /* 한눈에 표 */
    var ow = [500, 2300, 1400, 880, 740, 1250, 2568];
    var ors = [tr([th("No", ow[0]), th("프롬프트", ow[1]), th("부서·업무", ow[2]), th("난이도", ow[3]),
      th("소요", ow[4]), th("등급", ow[5]), th("넣는 것 → 나오는 것", ow[6])], { header: true })];
    ids.forEach(function (id) {
      var t = PD.byId(id), m = WB.meta(id);
      ors.push(tr([
        cell(pcode(t), ow[0], { align: "center", sz: 14 }),
        cell(t.title, ow[1], { b: 1, sz: 15 }),
        cell(m.depts.map(function (k) { return WB.deptName(k); }).join(" · "), ow[2], { sz: 14 }),
        cell(levelLabel(id), ow[3], { align: "center", sz: 14 }),
        cell(m.min + "분", ow[4], { align: "center", sz: 14 }),
        cell(t.grade, ow[5], { sz: 13 }),
        cell(t.slot.label + " → " + t.kicker, ow[6], { sz: 13 })
      ]));
    });
    body.push(tbl(ow, ors));

    /* 각 프롬프트 */
    ids.forEach(function (id) {
      var t = PD.byId(id), m = WB.meta(id);
      body.push(para(run(pcode(t) + " · " + t.title, { b: 1, sz: 22 }), { before: 300, after: 60, border: true, keep: true }));
      var mw = [1200, 2400, 1200, 2400, 2438];
      body.push(tbl(mw, [
        tr([cell("분류", 1200, { fill: "F3F4F6", b: 1 }), cell(PD.catName(t.cat), 2400),
          cell("난이도·소요", 1200, { fill: "F3F4F6", b: 1 }), cell(levelLabel(id) + " · " + m.min + "분", 2400),
          cell(t.grade, 2438, { fill: "FEF2F2", align: "center", color: "B91C1C", b: 1, sz: 15 })]),
        tr([cell("부서·업무", 1200, { fill: "F3F4F6", b: 1 }),
          cell(m.depts.map(function (k) { return WB.deptName(k); }).join(" · "), W_TW - 1200, { span: 4 })]),
        tr([cell("넣는 것", 1200, { fill: "F3F4F6", b: 1 }), cell(t.slot.label, 2400),
          cell("나오는 것", 1200, { fill: "F3F4F6", b: 1 }), cell(t.kicker, W_TW - 4800, { span: 2 })])
      ]));
      body.push(para(run("목적 — " + t.purpose, { sz: 15, color: "1F2937" }), { before: 60, after: 60 }));
      body.push(para(run("프롬프트 전문 (기본 변수 · 출력 " + t.format + ", " + t.formats.join(" / ") + " 전환 가능)",
        { b: 1, sz: 16, color: "1D4ED8" }), { before: 80, after: 40, keep: true }));
      /* 프롬프트 원문 — 한 칸 표(코드블록 모양) */
      body.push(tbl([W_TW], [tr([cell(promptText(t), W_TW, { mono: true, sz: 15, fill: "F8FAFC" })])], { color: "CBD5E1" }));
      body.push(para([run("쓰는 법  ", { b: 1, sz: 15, color: "0F766E" }), run(m.tip, { sz: 15 })], { before: 80, after: 20 }));
      body.push(para([run("주의  ", { b: 1, sz: 15, color: "B45309" }), run(m.watch, { sz: 15 })], { after: 40 }));
    });

    /* ── 3. Q&A ── */
    body.push(head("3. 예상 Q&A 모범답안 " + qn + "문항", { border: false, before: 300 }));
    body.push(para(run("15초 답변은 결론 한 문장(질문을 받고 바로), 60초 답변은 근거·수치·한계까지. 숫자는 이 하네스에서 실제로 측정한 값입니다.",
      { sz: 16, color: "1F2937" }), { after: 80 }));
    var qno = 0;
    qa.forEach(function (g) {
      body.push(para([run(g.label, { b: 1, sz: 18, color: "1D4ED8" }),
        run(g.hint ? "  · " + g.hint : "", { sz: 14, color: "6B7280" })],
        { before: 200, after: 60, border: true, keep: true }));
      g.items.forEach(function (it) {
        qno++;
        body.push(para([run("Q" + qno + ". ", { b: 1, sz: 17, color: "0F172A" }), run(it.q, { b: 1, sz: 17 })],
          { before: 120, after: 30, keep: true }));
        body.push(para([run("15초  ", { b: 1, sz: 14, color: "1D4ED8" }), run(it.a15, { sz: 15 })], { after: 20 }));
        body.push(para([run("60초  ", { b: 1, sz: 14, color: "0F766E" }), run(it.a60, { sz: 15 })], { after: 20 }));
        var ev = (it.ev || []).join(" · ");
        body.push(para(run("근거  " + ev, { sz: 14, color: "4B5563" }), { after: 60 }));
      });
    });

    /* ── 4. 체크리스트 ── */
    body.push(head("4. 붙이기 전 체크리스트 8항목", { border: false, before: 300 }));
    body.push(para(run("프롬프트가 좋아도 넣는 자료가 틀리면 소용없습니다. 복사한 뒤 붙이기 전에 이 여덟 줄을 손으로 표시하세요.",
      { sz: 16, color: "1F2937" }), { after: 80 }));
    var cw = [420, 2200, 5218, 1800];
    body.push(tbl(cw, [tr([th("No", cw[0]), th("점검 항목", cw[1]), th("기준·확인 방법", cw[2]), th("확인", cw[3])], { header: true })].concat(
      WB.checklist.map(function (c) {
        return tr([cell(String(c.no), cw[0], { align: "center" }),
          cell(c.item, cw[1], { b: 1, sz: 15 }),
          cell(c.how, cw[2], { sz: 14 }),
          cell("□", cw[3], { align: "center", sz: 26 })]);
      })
    )));
    body.push(para(run("· 하나라도 비면 그 실행은 멈추고 원인을 먼저 확인합니다 — 마스킹 누락은 되돌릴 수 없습니다.",
      { sz: 14, color: "4B5563" }), { before: 60, after: 40 }));

    /* ── 부록 ── */
    body.push(head("부록 — 출처·재현·면책", { border: false, before: 240 }));
    [
      "· 프롬프트 원문: https://kofiu.archives.ai.kr/prompts/ (assets/prompts-data.js 한 곳에서 관리)",
      "· 현장 Q&A 15선: https://kofiu.archives.ai.kr/presenter/ (presenter/qa-data.js · 화면 실측값 기준)",
      "· 워크북 화면: https://kofiu.archives.ai.kr/prompts/#workbook — 부서·난이도로 걸러 [전문 복사]",
      "· 데이터 등급 판단: https://kofiu.archives.ai.kr/faq/#q3 · 마스킹: https://kofiu.archives.ai.kr/harness/#masker",
      "· 이 문서는 브라우저에서 로컬 생성했습니다(WordprocessingML · A4 · UTF-8 BOM · 외부 전송 0B). 문서번호 " + d.code + ".",
      "· ※ 본 문서는 검토·교육용입니다. 최종 판단과 보고 책임은 담당자·보고책임자에게 있습니다. 마스킹은 반출 허가가 아닙니다."
    ].forEach(function (line) {
      body.push(para(run(line, { sz: 14, color: "374151" }), { after: 20 }));
    });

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
      "<w:sz w:val='18'/><w:szCs w:val='18'/></w:rPr></w:style>" +
      "<w:style w:type='table' w:styleId='TableNormal'><w:name w:val='Table Normal'/><w:rPr><w:sz w:val='16'/></w:rPr></w:style>" +
      "</w:styles>" +
      "<w:body>" + body.join("") +
      "<w:sectPr><w:pgSz w:w='11906' w:h='16838'/>" +
      "<w:pgMar w:top='1134' w:right='1134' w:bottom='1134' w:left='1134' w:header='720' w:footer='720' w:gutter='0'/>" +
      "<w:cols w:space='720'/><w:docGrid w:linePitch='360'/></w:sectPr>" +
      "</w:body></w:wordDocument>";
  }

  /* ── 한글용 .doc / 인쇄용 HTML ─────────────────────────────────────────── */
  function htmlDoc(d) {
    var ids = d.ids;
    var qa = qaGroups();
    var qn = qaCount();
    var H = [];
    H.push('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">');
    H.push("<title>" + esc(WB.title + " " + WB.title2) + "</title>");
    H.push("<style>" +
      "@page{size:A4;margin:16mm 14mm}" +
      "body{font-family:'맑은 고딕','Malgun Gothic',sans-serif;color:#0F172A;font-size:10.5pt;line-height:1.65;margin:0}" +
      "h1{font-size:20pt;margin:0 0 2mm;text-align:center;letter-spacing:-.02em}" +
      "h1 small{display:block;font-size:12pt;color:#374151;font-weight:400;margin-top:2mm}" +
      ".meta{font-size:9pt;color:#4B5563;text-align:center;margin:0 0 5mm}" +
      "table{width:100%;border-collapse:collapse;margin:0 0 3mm;font-size:9pt}" +
      "th,td{border:1px solid #9CA3AF;padding:1.6mm 2mm;vertical-align:top;text-align:left}" +
      "th{background:#F3F4F6;font-weight:700}" +
      "h2{font-size:13pt;margin:7mm 0 2mm;padding-top:2mm;border-top:1px solid #9CA3AF}" +
      "h3{font-size:11.5pt;margin:5mm 0 1.5mm;page-break-after:avoid}" +
      "pre{white-space:pre-wrap;word-break:break-word;background:#F8FAFC;border:1px solid #CBD5E1;padding:3mm;font-size:8.5pt;line-height:1.5;margin:0 0 2mm;font-family:'D2Coding',Consolas,'맑은 고딕',monospace}" +
      ".q{font-weight:700;margin:3.5mm 0 1mm;page-break-after:avoid}" +
      ".a{margin:0 0 .8mm}.a b{display:inline-block;min-width:14mm;font-size:8.5pt}" +
      ".a15 b{color:#1D4ED8}.a60 b{color:#0F766E}" +
      ".ev{font-size:8.5pt;color:#4B5563;margin:0 0 1mm}" +
      ".tip{font-size:9pt;margin:0 0 1mm}.tip b{color:#0F766E}.tip.w b{color:#B45309}" +
      ".foot{font-size:8.5pt;color:#374151;margin-top:3mm}" +
      ".cat{font-weight:700;color:#1D4ED8;font-size:10pt;margin:5mm 0 1mm;border-top:1px solid #9CA3AF;padding-top:2mm;page-break-after:avoid}" +
      ".chk{text-align:center;font-size:12pt}" +
      ".nw{white-space:nowrap}" +
      "</style></head><body>");

    H.push("<h1>" + esc(WB.title) + "<small>" + esc(WB.title2) + "</small></h1>");
    H.push('<p class="meta">' + esc(WB.event) + "<br>" + esc(WB.when) + "<br>문서번호 " + esc(d.code) +
      " · " + esc(stampOf(d.at)) + " · 작성자 " + esc(d.author || "미기재") + " · 부서 " + esc(d.dept || "미기재") + "</p>");

    H.push("<table><tr><th>담은 프롬프트</th><td>" + d.count + "종 (" + countsByLevel(ids) + ")</td><th>예상 Q&amp;A</th><td>" +
      qn + "문항 · 체크리스트 8항목</td></tr>" +
      "<tr><th>데이터 등급</th><td colspan='3'>가명 데이터 전용 — 성명·계좌·주민번호·전화·이메일·카드는 #masker로 지운 본문만 넣습니다(매핑표 반입 금지)</td></tr>" +
      "<tr><th>재현</th><td colspan='3'>https://kofiu.archives.ai.kr/prompts/#workbook — 브라우저 로컬 생성 · 외부 전송 0B</td></tr></table>");

    H.push("<h2>이 워크북 쓰는 법</h2><table><tr><th style='width:12mm'>단계</th><th style='width:45mm'>무엇을</th><th>왜</th></tr>");
    WB.steps.forEach(function (s) {
      H.push("<tr><td class='chk'>" + esc(s.n) + "</td><td><b>" + esc(s.h) + "</b></td><td>" + esc(s.b) + "</td></tr>");
    });
    H.push("</table>");

    H.push("<h2>1. 데이터 등급과 망분리 주의사항</h2>");
    H.push("<p>같은 프롬프트라도 넣는 데이터에 따라 쓸 수 있는 곳이 달라집니다. 등급이 애매하면 가장 높은 쪽(개인정보·망분리)으로 취급하세요.</p>");
    H.push("<table><colgroup><col style='width:8%'><col style='width:14%'><col style='width:22%'><col style='width:30%'><col style='width:26%'></colgroup>" +
      "<tr><th class='nw'>등급</th><th>이름</th><th>무엇</th><th>어디에 넣나</th><th>이 워크북에서는</th></tr>");
    WB.grades.forEach(function (g) {
      H.push("<tr><td class='chk'>" + esc(g.k) + "</td><td><b>" + esc(g.name) + "</b></td><td>" + esc(g.what) + "</td><td>" +
        esc(g.where) + "</td><td>" + esc(g.wb) + "</td></tr>");
    });
    H.push("</table>");
    H.push("<h3>망분리 주의사항 6</h3>");
    WB.airgap.forEach(function (a, i) {
      H.push("<p><b>" + (i + 1) + ") " + esc(a.h) + "</b><br>" + esc(a.b) + "</p>");
    });

    H.push("<h2>2. 실무 프롬프트 " + d.count + "종</h2>");
    H.push("<p>프롬프트 전문은 변수를 기본값으로 둔 상태입니다. 화면에서 변수를 바꾸면 문장이 다시 조립되고, [자료] 자리에 마스킹한 표를 붙이면 완성됩니다.</p>");
    H.push("<table><colgroup><col style='width:6%'><col style='width:24%'><col style='width:15%'><col style='width:9%'><col style='width:8%'><col style='width:13%'><col style='width:25%'></colgroup>" +
      "<tr><th>No</th><th>프롬프트</th><th>부서·업무</th><th class='nw'>난이도</th><th class='nw'>소요</th><th>등급</th><th>넣는 것 → 나오는 것</th></tr>");
    ids.forEach(function (id) {
      var t = PD.byId(id), m = WB.meta(id);
      H.push("<tr><td>" + pcode(t) + "</td><td><b>" + esc(t.title) + "</b></td><td>" +
        esc(m.depts.map(function (k) { return WB.deptName(k); }).join(" · ")) + "</td><td>" + esc(levelLabel(id)) +
        "</td><td>" + m.min + "분</td><td>" + esc(t.grade) + "</td><td>" + esc(t.slot.label + " → " + t.kicker) + "</td></tr>");
    });
    H.push("</table>");

    ids.forEach(function (id) {
      var t = PD.byId(id), m = WB.meta(id);
      H.push("<h3>" + pcode(t) + " · " + esc(t.title) + "</h3>");
      H.push("<table><tr><th>분류</th><td>" + esc(PD.catName(t.cat)) + "</td><th>난이도·소요</th><td>" +
        esc(levelLabel(id) + " · " + m.min + "분") + "</td><th>데이터 등급</th><td>" + esc(t.grade) + "</td></tr>" +
        "<tr><th>부서·업무</th><td colspan='5'>" + esc(m.depts.map(function (k) { return WB.deptName(k); }).join(" · ")) + "</td></tr>" +
        "<tr><th>넣는 것</th><td colspan='2'>" + esc(t.slot.label) + "</td><th>나오는 것</th><td colspan='2'>" + esc(t.kicker) + "</td></tr></table>");
      H.push("<p><b>목적</b> — " + esc(t.purpose) + "</p>");
      H.push("<p><b>프롬프트 전문</b> (기본 변수 · 출력 " + esc(t.format) + ", " + esc(t.formats.join(" / ")) + " 전환 가능)</p>");
      H.push("<pre>" + esc(promptText(t)) + "</pre>");
      H.push('<p class="tip"><b>쓰는 법</b> ' + esc(m.tip) + "</p>");
      H.push('<p class="tip w"><b>주의</b> ' + esc(m.watch) + "</p>");
    });

    H.push("<h2>3. 예상 Q&amp;A 모범답안 " + qn + "문항</h2>");
    H.push("<p>15초 답변은 결론 한 문장(질문을 받고 바로), 60초 답변은 근거·수치·한계까지. 숫자는 이 하네스에서 실제로 측정한 값입니다.</p>");
    var qno = 0;
    qa.forEach(function (g) {
      H.push('<p class="cat">' + esc(g.label) + (g.hint ? " · " + esc(g.hint) : "") + "</p>");
      g.items.forEach(function (it) {
        qno++;
        H.push('<p class="q">Q' + qno + ". " + esc(it.q) + "</p>");
        H.push('<p class="a a15"><b>15초</b>' + esc(it.a15) + "</p>");
        H.push('<p class="a a60"><b>60초</b>' + esc(it.a60) + "</p>");
        H.push('<p class="ev">근거 — ' + esc((it.ev || []).join(" · ")) + "</p>");
      });
    });

    H.push("<h2>4. 붙이기 전 체크리스트 8항목</h2>");
    H.push("<p>프롬프트가 좋아도 넣는 자료가 틀리면 소용없습니다. 복사한 뒤 붙이기 전에 이 여덟 줄을 손으로 표시하세요.</p>");
    H.push("<table><tr><th>No</th><th>점검 항목</th><th>기준·확인 방법</th><th>확인</th></tr>");
    WB.checklist.forEach(function (c) {
      H.push("<tr><td class='chk'>" + c.no + "</td><td><b>" + esc(c.item) + "</b></td><td>" + esc(c.how) + "</td><td class='chk'>□</td></tr>");
    });
    H.push("</table>");

    H.push("<h2>부록 — 출처·재현·면책</h2>");
    [
      "프롬프트 원문: https://kofiu.archives.ai.kr/prompts/ (assets/prompts-data.js 한 곳에서 관리)",
      "현장 Q&A 15선: https://kofiu.archives.ai.kr/presenter/ (presenter/qa-data.js · 화면 실측값 기준)",
      "워크북 화면: https://kofiu.archives.ai.kr/prompts/#workbook — 부서·난이도로 걸러 [전문 복사]",
      "데이터 등급 판단: https://kofiu.archives.ai.kr/faq/#q3 · 마스킹: https://kofiu.archives.ai.kr/harness/#masker",
      "이 문서는 브라우저에서 로컬 생성했습니다(HTML · A4 · UTF-8 BOM · 외부 전송 0B). 문서번호 " + d.code + ".",
      "※ 본 문서는 검토·교육용입니다. 최종 판단과 보고 책임은 담당자·보고책임자에게 있습니다. 마스킹은 반출 허가가 아닙니다."
    ].forEach(function (line) { H.push('<p class="foot">· ' + esc(line) + "</p>"); });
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
    var who = d.author ? "_" + d.author.replace(/[\\/:*?"<>|\s]/g, "") : "";
    return "KoFIU_실무프롬프트_워크북Q&A" + who + "_" + stamp(d.at);
  }
  function flash(msg) {
    var el = document.getElementById("wbMsg");
    if (!el) return;
    el.textContent = msg;
    clearTimeout(flash.t);
    flash.t = setTimeout(function () { el.textContent = ""; }, 12000);
  }

  function issueDoc() {
    var d = docMeta();
    var xml = "\ufeff" + wmlDoc(d);
    download(baseName(d) + ".doc", xml, "application/msword;charset=utf-8");
    flash("워크북을 내려받았습니다 — 워드에서 바로 열립니다. 형식 경고가 뜨면 [예]를 누르거나 아래 「한글용 .doc」을 받으세요. · " +
      d.count + "종 · Q&A " + qaCount() + "문항 · 외부 전송 0B");
    return xml;
  }
  function issueHwp() {
    var d = docMeta();
    var html = "\ufeff" + htmlDoc(d);
    download(baseName(d) + "_한글용.doc", html, "application/msword;charset=utf-8");
    flash("한글용 .doc를 내려받았습니다 — 한글은 [파일 → 불러오기]로 열고, 워드에서도 그대로 열립니다. · 외부 전송 0B");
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
    if (!document.getElementById("wbList")) return;
    var qn = document.getElementById("wbQaN");
    if (qn) qn.textContent = String(qaCount());
    drawFilters();
    drawList();
    var a = document.getElementById("wbDoc");
    var h = document.getElementById("wbHwp");
    var p = document.getElementById("wbPrint");
    if (a) a.addEventListener("click", issueDoc);
    if (h) h.addEventListener("click", issueHwp);
    if (p) p.addEventListener("click", printDoc);
    ["wbAuthor", "wbDeptName"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("input", function () { /* 문서는 누를 때 읽는다 */ });
    });
  }

  window.KOFIU_WORKBOOK_UI = {
    state: state,
    init: init,
    list: visibleIds,
    promptText: promptText,
    qaCount: qaCount,
    groups: qaGroups,
    doc: function () { return wmlDoc(docMeta()); },
    html: function () { return htmlDoc(docMeta()); },
    downloadDoc: issueDoc,
    downloadHwp: issueHwp,
    print: printDoc
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
