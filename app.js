"use strict";
(() => {
  const $ = (id) => document.getElementById(id), SVG = "http://www.w3.org/2000/svg";
  const R = window.AMAN.results, plain = R.stress["As designed"], LIVE = document.documentElement.dataset.live === "1";
  const TEAM = ["#14604f", "#a4500b", "#7b2a63", "#1f4f9c", "#5c6f10", "#8c2b1f", "#51379a", "#2a2a22", "#00707f", "#a8326e", "#6e5210", "#3f6b2a"];
  const LINES = { "Aman": "#bb3324", "Aman, map not corrected": "#2b5a99", "Follow finds": "#b0801f", "Old map first": "#8a4f9e", "Sweep in rows": "#2f8a55" };
  const state = { lang: "ar", week: 0, timer: 0, busy: false, over: false, area: null, layers: { risk: true, map: true, routes: true, truth: false } };
  let D, sketch, truth, sheet, risk, heat, hidden;

  const T = {
    ar: {
      name: "أمان", tagline: "يخطط لمسح الألغام في الصحراء الغربية، ويصحح الخريطة القديمة كلما عادت الفرق بنتائجها.",
      sheetLabel: "اللوحة", sheetName: "غرب العلمين", gridLabel: "خلية التخطيط", gridName: "٢٥٠ × ٢٥٠ مترا",
      notice: "التضاريس حقيقية. مواقع الألغام كلها مفترضة لاختبار الطريقة، ولا يحكم بهذه الصفحة على أمان أي أرض.",
      mapTitle: "حملة مسح كاملة، أسبوعا بأسبوع", reportTitle: "تقرير الموقف", foundLabel: "من الخلايا الملوثة عثر عليها",
      countLabel: "الخلايا الملوثة", rivalLabel: "لو تتبعت الفرق ما تعثر عليه فقط", surveyedLabel: "ما مسح من الأرض", errorLabel: "متوسط خطأ الخريطة القديمة",
      sheetsTitle: "تصحيح لوحات الخريطة القديمة", sheetsNote: "لكل لوحة من الأربع: الحلقة هي الإزاحة الحقيقية، والنقطة هي ما استنتجه أمان من نتائج المسح. نصف عرض المربع ٢٫٤ كم.",
      keyTitle: "مفتاح الخريطة", key: ["خلية عثر فيها على تلوث (المحاطة بدائرة: هذا الأسبوع)", "الخريطة القديمة، مرسومة حيث يرى أمان أنها تنتمي", "احتمال التلوث كما يقدره أمان", "المعسكر، منه تخرج الفرق وإليه تعود", "خطوط كنتور كل ٥ أمتار من ارتفاعات حقيقية"],
      storyTitle: "من ١٩٤٢ إلى اليوم", photoNote: "مهندسون من الجيش الثامن البريطاني يكسحون ممرا بين الألغام في مصر، ١٩٤٢. المتحف الوطني للجيش البريطاني، ملكية عامة (CC0).", photoAlt: "صورة من ١٩٤٢: جندي يمرر كاشف ألغام على الرمل بين شريطين، وآخر يمشي خلفه",
      story1: "تركت معارك الصحراء الغربية ألغاما بين منخفض القطارة وساحل العلمين، ويتولى سلاح المهندسين تطهيرها. أما الخرائط البريطانية الباقية فقد وصفها مسؤول هندسي عسكري مصري بأنها رسوم تقريبية، وعثر على ألغام في مناطق لا تذكرها.", story2: "من هنا جاءت الفكرة: ألا تقرأ الخريطة كما هي، بل أن تصحح نتائج المسح موضعها أسبوعا بعد أسبوع، فيعود ما رسم عليها مفيدا.", storySource: "المصدر: Mine Action Review، تطهير الألغام ٢٠٢٥، مصر",
      teamsTitle: "مسارات هذا الأسبوع", curveTitle: "ما يعثر عليه كل أسلوب بالجهد نفسه", waysTitle: "ما الذي يصنع الفرق؟", stressTitle: "وحين تسوء الظروف؟",
      stressNote: "الإعدادات نفسها دون إعادة ضبط، مع خرائط أو أجهزة كشف أسوأ.", howTitle: "خطوات العمل", limitsTitle: "ما لا يفعله أمان", tableTitle: "الأرقام في جدول",
      footer: "الارتفاعات: Copernicus DEM GLO-30، © DLR e.V. 2010–2014 و © Airbus Defence and Space GmbH 2014–2018، مقدمة ضمن برنامج كوبرنيكوس من الاتحاد الأوروبي ووكالة الفضاء الأوروبية. البرنامج: مصطفى الشريف، رخصة MIT.",
      play: "تشغيل", pause: "إيقاف", week: "الأسبوع", before: "قبل البدء", other: "English", of: "من", km: "كم", km2: "كم²", team: "فريق", way: "الأسلوب",
      cells: (n) => (n >= 3 && n <= 10 ? "خلايا" : "خلية"), layers: { risk: "الاحتمال", map: "الخريطة القديمة", routes: "المسارات", truth: "الحقيقة المخفية" }, chance: "احتمال التلوث",
      ways: { "Aman": "أمان", "Aman, no look-ahead": "أمان دون نظر إلى الأسابيع التالية", "Aman, map not corrected": "أمان دون تصحيح الخريطة", "Aman, no spatial field": "أمان دون ربط الخلايا المتجاورة", "Follow finds": "تتبع ما عثر عليه", "Old map first": "الخريطة القديمة أولا", "Sweep in rows": "مسح صفا بعد صف" },
      stress: { "As designed": "الظروف الأساسية", "Map twice as far out": "الخريطة أبعد عن مكانها بمرتين", "Half the belts not on the map": "نصف الأحزمة غير مرسوم", "Detector misses 30%": "الكاشف يفوت ٣٠٪ من التلوث" },
      how: ["تبدأ كل خلية باحتمال تلوث من الخريطة القديمة، مع الشك في موضع الخريطة نفسها.", "كل نتيجة مسح، عثرت على شيء أو لم تعثر، تحرك لوحات الخريطة نحو مكانها وتغير تقدير الخلايا المجاورة.", "تحسب قيمة كل خلية: فرصة العثور الآن، وما ستعلمه الفرق عن الأسابيع التالية.", "توزع أفضل الخلايا على الفرق في مسارات لا تتجاوز ساعات الأسبوع، ثم تتكرر الدورة."],
      limits: ["لا يعلن أي أرض آمنة. يرتب أين يبدأ المسح، والقرار للمهندسين.", "لم يجرب على حقل ألغام حقيقي. النتائج من عوالم مولدة بالحاسب، صممت لتخالف بعض افتراضات النموذج.", "ساعات المسح وسرعة التنقل ودقة الكاشف افتراضات للتخطيط، وليست أرقاما من القوات المسلحة.", "الخلية ٦٫٢٥ هكتار. تحديد موضع اللغم داخلها وإزالته عمل المتخصصين وحدهم."],
      curveNote: (n) => `متوسط ${n} عالما لم تستخدم في أي اختيار.`, waysNote: (w, n) => `نسبة ما عثر عليه بعد ٤٠ أسبوعا، وبين القوسين مجال ثقة ٩٥٪. تفوق أمان على تتبع ما عثر عليه في ${w} من ${n} عالما.`,
      roomTitle: "غرفة القيادة", roomNote: "خطط حملة جديدة أسبوعا بأسبوع. كل شيء يحسب على هذا الجهاز دون إنترنت.", worldLabel: "رقم العالم المفترض", teamCount: "عدد الفرق", firstLabel: "أرض مطلوبة أولا (أو ارسمها على الخريطة)",
      start: "ابدأ حملة", next: "خطط الأسبوع التالي", areas: ["لا يوجد", "الشمال الغربي", "الشمال الشرقي", "الجنوب الغربي", "الجنوب الشرقي", "المرسومة على الخريطة"], working: "يحسب أمان المسارات…", ready: "الحملة جاهزة. هذه هي الخريطة القديمة كما هي.", over: "انتهت الأسابيع الأربعون.", done: (n) => `عثرت الفرق هذا الأسبوع على ${n} ${T.ar.cells(n)} ملوثة أخرى.`, failed: "تعذر الاتصال بالخادم على هذا الجهاز.",
    },
    en: {
      name: "Aman", tagline: "Plans mine survey in the Western Desert, and corrects the old map as teams report back.",
      sheetLabel: "Sheet", sheetName: "West of El Alamein", gridLabel: "Planning cell", gridName: "250 × 250 m",
      notice: "The ground is real. Every mine position is invented to test the method; never use this page to judge whether land is safe.",
      mapTitle: "One whole survey campaign, week by week", reportTitle: "Situation report", foundLabel: "of the contaminated cells found",
      countLabel: "Contaminated cells", rivalLabel: "If teams only followed their finds", surveyedLabel: "Ground surveyed", errorLabel: "Old map's average error",
      sheetsTitle: "Putting the old map's sheets back", sheetsNote: "For each of the four sheets: the ring is the true displacement, the dot is what Aman worked out from the survey results. Each box is 2.4 km from centre to edge.",
      keyTitle: "Key", key: ["Cell found contaminated (circled: this week)", "The old map, drawn where Aman believes it belongs", "Chance of contamination, as Aman estimates it", "Camp, where teams leave from and return to", "Contours every 5 m, from real elevations"],
      storyTitle: "From 1942 to today", photoNote: "Sappers of the British Eighth Army sweeping a lane between mines, Egypt, 1942. National Army Museum, public domain (CC0).", photoAlt: "A 1942 photograph: a soldier passes a mine detector over the sand between two tapes, another walks behind",
      story1: "The desert war left mines between the Qattara Depression and the coast at El Alamein, and Egypt's military engineers clear them. An Egyptian military engineering official has described the surviving British maps as sketches, and mines have been found in areas they do not mark.", story2: "That is where the idea came from: not to read the map as it stands, but to let survey results correct where it belongs, week after week, until what was drawn on it is useful again.", storySource: "Source: Mine Action Review, Clearing the Mines 2025, Egypt",
      teamsTitle: "Routes this week", curveTitle: "What each way finds for the same effort", waysTitle: "What makes the difference?", stressTitle: "And when conditions are worse?",
      stressNote: "The same settings, not retuned, with worse maps or detectors.", howTitle: "How it works", limitsTitle: "What Aman does not do", tableTitle: "The numbers in a table",
      footer: "Elevation: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA. Software: Mustafa ElSherif, MIT licence.",
      play: "Play", pause: "Pause", week: "Week", before: "Before the first week", other: "العربية", of: "of", km: "km", km2: "km²", team: "Team", way: "Way of deciding",
      cells: (n) => (n === 1 ? "cell" : "cells"), layers: { risk: "Risk", map: "Old map", routes: "Routes", truth: "Hidden truth" }, chance: "Chance of contamination",
      ways: Object.fromEntries(Object.keys(plain).map((k) => [k, k])), stress: { ...Object.fromEntries(Object.keys(R.stress).map((k) => [k, k])), "As designed": "Main setting" },
      how: ["Every cell starts with a chance of contamination from the old map, along with doubt about where that map belongs.", "Each survey result, find or no find, pulls the map's sheets toward their place and changes the estimate for nearby cells.", "Every cell gets a value: its chance of a find now, plus what it would teach the teams about the weeks ahead.", "The best cells are shared among the teams in routes that fit the week's hours, and the cycle repeats."],
      limits: ["It never declares land safe. It ranks where survey should start; engineers decide.", "It has not been tried on any real minefield. Results come from generated worlds, built to break some of the model's assumptions.", "Survey hours, travel speed and detector accuracy are planning assumptions, not figures from the armed forces.", "A cell is 6.25 hectares. Finding and removing a mine inside it is work for specialists only."],
      curveNote: (n) => `Average of ${n} worlds that no choice was made on.`, waysNote: (w, n) => `Share found after 40 weeks, with 95% intervals. Aman beat following finds in ${w} of ${n} worlds.`,
      roomTitle: "Planning room", roomNote: "Run a new campaign week by week. Everything is worked out on this machine, with no internet.", worldLabel: "Invented world, number", teamCount: "Teams", firstLabel: "Ground needed first (or draw it on the map)",
      start: "Start a campaign", next: "Plan the next week", areas: ["None", "North-west", "North-east", "South-west", "South-east", "Drawn on the map"], working: "Aman is working out the routes…", ready: "Ready. This is the old map as it was drawn.", over: "All forty weeks are done.", done: (n) => `The teams found ${n} more contaminated ${T.en.cells(n)} this week.`, failed: "Could not reach the server on this machine.",
    },
  };
  const t = () => T[state.lang];
  const num = (v, d = 0) => v.toLocaleString(state.lang === "ar" ? "ar-EG" : "en", { maximumFractionDigits: d, minimumFractionDigits: d });
  const pct = (v, d = 0) => num(100 * v, d) + (state.lang === "ar" ? "٪" : "%");
  const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
  const s = (tag, attrs, text) => { const e = document.createElementNS(SVG, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text !== undefined) e.textContent = text; return e; };
  const swatch = (c) => { const e = el("span", undefined, "sw"); e.style.background = c; return e; };
  const bytes = (b) => Uint8Array.from(atob(b), (c) => c.charCodeAt(0));

  // The map -------------------------------------------------------------------------------
  const canvas = $("map"), ctx = canvas.getContext("2d"), relief = new Image();
  relief.onload = () => draw();
  relief.src = "relief.webp";

  function raster(paint) {
    const c = document.createElement("canvas"); c.width = D.cols; c.height = D.rows;
    const x = c.getContext("2d"), im = x.createImageData(D.cols, D.rows);
    for (let i = 0; i < D.cols * D.rows; i++) im.data.set(paint(i), 4 * i);
    x.putImageData(im, 0, 0);
    return c;
  }
  const shade = (r) => raster((i) => { const p = (r[i] / 255) ** 2; return [196, 58, 40, 215 * Math.max(0, (p - 0.08) / 0.92)]; });

  function load(d) {
    D = d; sketch = bytes(d.sketch); truth = bytes(d.truth); sheet = bytes(d.sheet); risk = d.risk.map(bytes); heat = [];
    hidden = raster((i) => (truth[i] ? [42, 42, 34, 150] : [0, 0, 0, 0]));
    state.week = d.risk.length - 1; $("week").max = state.week;
    const [w, so, e, n] = d.window, frame = $("frame"); frame.querySelectorAll(".tick").forEach((x) => x.remove());
    for (let k = 0; k <= 5; k++) {
      const x = el("span", (w + (e - w) * k / 5).toFixed(2) + "° E", "tick x" + (k === 0 ? " first" : k === 5 ? " last" : "")), y = el("span", (n - (n - so) * k / 5).toFixed(2) + "° N", "tick y");
      x.style.left = 20 * k + "%"; y.style.top = 20 * k + "%";
      frame.append(x, y);
    }
  }

  const cell = (c) => [(c % D.cols) + 0.5, Math.floor(c / D.cols) + 0.5];
  function draw() {
    if (!D) return;
    const W = D.cols, H = D.rows, wide = canvas.clientWidth, k = wide / W, dpr = Math.min(window.devicePixelRatio || 1, 2), w = state.week, on = state.layers;
    if (!wide) return;
    canvas.style.height = H * k + "px"; canvas.width = Math.round(wide * dpr); canvas.height = Math.round(H * k * dpr);
    ctx.setTransform(k * dpr, 0, 0, k * dpr, 0, 0); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    if (relief.complete && relief.naturalWidth) ctx.drawImage(relief, 0, 0, W, H); else { ctx.fillStyle = "#e9dfc4"; ctx.fillRect(0, 0, W, H); }
    ctx.globalCompositeOperation = "multiply";
    ctx.strokeStyle = "rgba(70,90,120,.35)"; ctx.lineWidth = 0.09; ctx.beginPath();
    for (let j = 1; j < 5; j++) { ctx.moveTo(W * j / 5, 0); ctx.lineTo(W * j / 5, H); ctx.moveTo(0, H * j / 5); ctx.lineTo(W, H * j / 5); }
    ctx.stroke();
    if (on.risk) ctx.drawImage(heat[w] ||= shade(risk[w]), 0, 0);
    if (on.map) {
      // Each sheet is drawn where Aman now believes it belongs: its estimated error taken out.
      ctx.fillStyle = "rgba(43,90,153,.62)";
      for (let i = 0; i < W * H; i++) if (sketch[i]) { const [dx, dy] = D.shifts[w][sheet[i]]; ctx.fillRect((i % W) - dx / D.cell_km + 0.14, Math.floor(i / W) - dy / D.cell_km + 0.14, 0.72, 0.72); }
    }
    ctx.globalCompositeOperation = "source-over";
    if (on.truth) { ctx.imageSmoothingEnabled = false; ctx.drawImage(hidden, 0, 0); }
    if (on.routes) {
      ctx.lineWidth = 0.34; ctx.lineJoin = "round";
      D.routes[w].forEach((r, n) => { if (!r.length) return; ctx.strokeStyle = TEAM[n % TEAM.length]; ctx.beginPath(); ctx.moveTo(...D.camp); for (const c of r) ctx.lineTo(...cell(c)); ctx.closePath(); ctx.stroke(); });
    }
    ctx.strokeStyle = "#a3170b"; ctx.lineWidth = 0.24; ctx.lineCap = "round"; ctx.beginPath();
    for (let j = 0; j <= w; j++) for (const c of D.alarms[j]) if (truth[c]) { const [x, y] = cell(c); ctx.moveTo(x - 0.36, y - 0.36); ctx.lineTo(x + 0.36, y + 0.36); ctx.moveTo(x + 0.36, y - 0.36); ctx.lineTo(x - 0.36, y + 0.36); }
    ctx.stroke(); ctx.lineWidth = 0.2; ctx.beginPath();
    for (const c of D.alarms[w]) if (truth[c]) { const [x, y] = cell(c); ctx.moveTo(x + 1, y); ctx.arc(x, y, 1, 0, 7); }
    ctx.stroke();
    const [cx, cy] = D.camp;
    ctx.fillStyle = "#faf4e3"; ctx.strokeStyle = "#2a2a22"; ctx.lineWidth = 0.3; ctx.beginPath(); ctx.moveTo(cx - 1.5, cy + 1); ctx.lineTo(cx, cy - 1.4); ctx.lineTo(cx + 1.5, cy + 1); ctx.closePath(); ctx.fill(); ctx.stroke();
    if (state.area) { const [a, b, c, d] = state.area; ctx.strokeStyle = "#2f6b32"; ctx.lineWidth = 0.42; ctx.setLineDash([1.3, 0.8]); ctx.strokeRect(b, a, d - b, c - a); ctx.setLineDash([]); }
    // Scale bar and north, as on any sheet.
    const km = 1 / D.cell_km, x0 = 3, y0 = H - 3;
    ctx.fillStyle = "rgba(250,244,227,.86)"; ctx.fillRect(x0 - 1.4, y0 - 4.2, 5 * km + 5.4, 6); ctx.fillStyle = "#2a2a22"; ctx.strokeStyle = "#2a2a22"; ctx.lineWidth = 0.16;
    for (let j = 0; j < 5; j++) { if (j % 2 === 0) ctx.fillRect(x0 + j * km, y0 - 0.8, km, 0.8); } ctx.strokeRect(x0, y0 - 0.8, 5 * km, 0.8);
    ctx.font = `${13 / k}px "Plex Arabic", sans-serif`; ctx.textAlign = "center"; ctx.direction = "ltr";
    for (const j of [0, 5]) ctx.fillText(num(j) + (j ? " " + t().km : ""), x0 + j * km + (j ? 0.6 : 0), y0 - 1.5);
    ctx.beginPath(); ctx.moveTo(W - 4, 7); ctx.lineTo(W - 3, 2); ctx.lineTo(W - 2, 7); ctx.lineTo(W - 3, 6); ctx.closePath(); ctx.fill(); ctx.fillText(state.lang === "ar" ? "ش" : "N", W - 3, 7 + 14 / k);
  }
  const spot = (e) => { const b = canvas.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * D.cols, (e.clientY - b.top) / b.height * D.rows, b]; };
  let from = null;
  const hold = (v, top) => Math.min(Math.max(v, 0), top);
  canvas.addEventListener("pointerdown", (e) => { if (!LIVE || e.pointerType === "touch" || e.button) return; from = spot(e); canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    const [x, y, b] = spot(e), tip = $("tip"), c = Math.floor(x), r = Math.floor(y);
    if (from && Math.hypot(x - from[0], y - from[1]) > 1.5) {
      const xs = [from[0], x].map((v) => hold(v, D.cols)).sort((a, z) => a - z), ys = [from[1], y].map((v) => hold(v, D.rows)).sort((a, z) => a - z);
      state.area = [Math.floor(ys[0]), Math.floor(xs[0]), Math.max(Math.ceil(ys[1]), Math.floor(ys[0]) + 1), Math.max(Math.ceil(xs[1]), Math.floor(xs[0]) + 1)];
      $("first").value = "5"; tip.hidden = true; draw(); return;
    }
    if (c < 0 || r < 0 || c >= D.cols || r >= D.rows) { tip.hidden = true; return; }
    tip.hidden = false; tip.textContent = `${t().chance}: ${pct((risk[state.week][r * D.cols + c] / 255) ** 2, 1)}`; tip.dir = document.documentElement.dir;
    tip.style.left = hold(e.clientX - b.left, b.width - 95) < 95 ? "95px" : Math.min(e.clientX - b.left, b.width - 95) + "px"; tip.style.top = Math.max(e.clientY - b.top, 46) + "px";
  });
  canvas.addEventListener("pointerup", () => { from = null; });
  canvas.addEventListener("pointerleave", () => { $("tip").hidden = true; });

  // The margin ----------------------------------------------------------------------------
  function show() {
    const w = state.week, x = t(), name = w + D.first_week;
    draw();
    $("week").value = w; $("week").setAttribute("aria-valuetext", name ? `${x.week} ${name}` : x.before);
    $("week-label").textContent = name ? `${x.week} ${num(name)} ${x.of} ${num(40)}` : x.before;
    $("found").textContent = pct(D.found[w] / D.mined);
    $("count").textContent = `${num(D.found[w])} ${x.of} ${num(D.mined)}`; $("rival").textContent = pct(D.rival_found[w] / D.mined);
    $("surveyed").textContent = `${num(D.surveyed[w] * D.cell_km ** 2)} ${x.km2} (${pct(D.surveyed[w] / (D.cols * D.rows))})`;
    const err = D.true_shifts.reduce((a, r, k) => a + Math.hypot(r[0] - D.shifts[w][k][0], r[1] - D.shifts[w][k][1]), 0) / D.true_shifts.length;
    $("error").textContent = `${num(err, 2)} ${x.km}`;
    $("sheets").replaceChildren(...D.true_shifts.map((real, k) => {
      const g = s("svg", { viewBox: "-24 -24 48 48", role: "img", "aria-label": `${k + 1}: ${D.shifts[w][k].join(", ")} km` }), [rx, ry] = real.map((v) => v * 10), [ax, ay] = D.shifts[w][k].map((v) => v * 10);
      g.append(s("path", { d: "M-24 0H24M0-24V24", stroke: "#cfc09a", "stroke-width": 0.6 }), s("line", { x1: 0, y1: 0, x2: ax, y2: ay, stroke: "#2b5a99", "stroke-width": 1.4 }), s("circle", { cx: rx, cy: ry, r: 4, fill: "none", stroke: "#2a2a22", "stroke-width": 1.3 }), s("circle", { cx: ax, cy: ay, r: 2.4, fill: "#bb3324" }));
      return g;
    }));
    const out = D.routes[w].filter((r) => r.length).length;
    $("teams").replaceChildren(...(out ? D.routes[w].map((r, n) => { const li = el("li"); li.append(swatch(TEAM[n % TEAM.length]), el("span", `${x.team} ${num(n + 1)}`), el("b", `${num(r.length)} ${x.cells(r.length)}`)); return li; }) : [el("li", "–")]));
  }
  function key() {
    const box = () => s("svg", { viewBox: "0 0 30 22", "aria-hidden": "true" });
    const marks = [
      [s("path", { d: "M11 7l8 8m0-8l-8 8", stroke: "#a3170b", "stroke-width": 2.4 }), s("circle", { cx: 15, cy: 11, r: 9, fill: "none", stroke: "#a3170b", "stroke-width": 1.6 })],
      [0, 8, 16].map((y) => s("rect", { x: 11, y, width: 7, height: 6, fill: "#2b5a99", opacity: 0.7 })),
      [s("rect", { x: 2, y: 4, width: 9, height: 14, fill: "#c43a28", opacity: 0.2 }), s("rect", { x: 11, y: 4, width: 9, height: 14, fill: "#c43a28", opacity: 0.5 }), s("rect", { x: 20, y: 4, width: 9, height: 14, fill: "#c43a28", opacity: 0.9 })],
      [s("path", { d: "M5 18L15 4l10 14z", fill: "#faf4e3", stroke: "#2a2a22", "stroke-width": 2 })],
      [s("path", { d: "M0 7c10-7 18 6 30 0M0 16c10-7 18 6 30 0", fill: "none", stroke: "#8f5a28", "stroke-width": 1.6 })],
    ];
    $("key").replaceChildren(...marks.map((m, i) => { const li = el("li"), b = box(); b.append(...m); li.append(b, el("span", t().key[i])); return li; }));
  }

  // The results ---------------------------------------------------------------------------
  let axis;
  function curve() {
    const box = $("curve"), w = box.clientWidth || 600, h = 340, L = 52, B = 34, top = 0.8, n = plain["Aman"].found_by_week.length;
    const x = (i) => L + (w - L - 18) * i / n, y = (v) => 14 + (h - B - 14) * (1 - v / top);
    axis = { x, y, n, w, L };
    box.setAttribute("viewBox", `0 0 ${w} ${h}`); box.setAttribute("aria-label", t().curveTitle); box.replaceChildren();
    for (const v of [0, 0.2, 0.4, 0.6, 0.8]) box.append(s("line", { x1: L, x2: w - 18, y1: y(v), y2: y(v), stroke: "#9fb4be", "stroke-width": v ? 0.8 : 1.6 }), s("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, pct(v)));
    for (const v of [10, 20, 30, 40]) box.append(s("text", { x: x(v), y: h - 11, "text-anchor": "middle" }, num(v)));
    box.append(s("text", { x: x(5), y: h - 11, "text-anchor": "middle" }, t().week), s("line", { id: "cross", y1: 14, y2: h - B, stroke: "#2a2a22", "stroke-width": 1, "stroke-dasharray": "3 3", visibility: "hidden" }));
    for (const [k, c] of Object.entries(LINES).reverse()) box.append(s("polyline", { points: [0, ...plain[k].found_by_week].map((v, i) => `${x(i)},${y(v)}`).join(" "), fill: "none", stroke: c, "stroke-width": k === "Aman" ? 3.6 : 2, "stroke-linejoin": "round" }));
    $("curve-legend").replaceChildren(...Object.entries(LINES).map(([k, c]) => { const e = el("span"); e.append(swatch(c), el("span", t().ways[k])); return e; }));
  }
  const plot = $("curve"), said = $("curve-tip");
  plot.addEventListener("pointermove", (e) => {
    const b = plot.getBoundingClientRect(), i = Math.round((e.clientX - b.left - axis.L) / (axis.w - axis.L - 18) * axis.n), line = $("cross");
    if (i < 1 || i > axis.n) { said.hidden = true; line.setAttribute("visibility", "hidden"); return; }
    line.setAttribute("x1", axis.x(i)); line.setAttribute("x2", axis.x(i)); line.setAttribute("visibility", "visible");
    said.replaceChildren(el("b", `${t().week} ${num(i)}`), ...Object.keys(LINES).map((k) => el("div", `${t().ways[k]}: ${pct(plain[k].found_by_week[i - 1])}`)));
    said.hidden = false; said.dir = document.documentElement.dir; said.style.top = "170px"; said.style.left = Math.min(Math.max(axis.x(i), 130), axis.w - 130) + "px";
  });
  plot.addEventListener("pointerleave", () => { said.hidden = true; $("cross").setAttribute("visibility", "hidden"); });

  const bar = (label, v, ours, extra) => { const e = el("div", undefined, "bar"), tr = el("div", undefined, "track"), f = el("div", undefined, "fill" + (ours ? " us" : "")); f.style.width = 100 * v + "%"; tr.append(f); e.append(el("span", label), el("b", extra ? `${pct(v)} (${extra})` : pct(v)), tr); return e; };
  function results() {
    const x = t(), rival = plain["Follow finds"];
    $("curve-note").textContent = x.curveNote(num(R.worlds)); $("ways-note").textContent = x.waysNote(num(rival.aman_won), num(R.worlds));
    $("ways").replaceChildren(...Object.entries(plain).sort((a, b) => b[1].found - a[1].found).map(([k, v]) => bar(x.ways[k], v.found, k === "Aman", v.found_ci95.map((c) => num(100 * c)).join("–"))));
    $("stress").replaceChildren(...Object.entries(R.stress).map(([k, v]) => { const d = el("div"); d.append(el("h3", x.stress[k]), bar(x.ways["Aman"], v["Aman"].found, true), bar(x.ways["Follow finds"], v["Follow finds"].found, false)); return d; }));
    $("how").replaceChildren(...x.how.map((v) => el("li", v))); $("limits").replaceChildren(...x.limits.map((v) => el("li", v)));
    const weeks = [10, 20, 30, 40], head = el("tr"), body = Object.entries(plain).map(([k, v]) => { const r = el("tr"); const h = el("th", x.ways[k]); h.scope = "row"; r.append(h, ...weeks.map((w) => el("td", pct(v.found_by_week[w - 1], 1)))); return r; });
    head.append(...[x.way, ...weeks.map((w) => `${x.week} ${num(w)}`)].map((v) => { const h = el("th", v); h.scope = "col"; return h; }));
    $("table").replaceChildren(head, ...body);
    curve();
  }

  // The planning room, when the page is served by `aman serve` ----------------------------
  const tell = (what) => { state.said = what; $("room-state").textContent = what ? what(t()) : ""; };
  async function ask(path, body) {
    state.busy = true; buttons(); tell((x) => x.working);
    try {
      const reply = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), answer = await reply.json();
      if (!reply.ok) { tell(() => answer.error); return null; }
      return answer;
    } catch { tell((x) => x.failed); return null; } finally { state.busy = false; buttons(); }
  }
  const buttons = () => { $("start").disabled = state.busy; $("next").disabled = state.busy || state.over || !D || D.first_week !== 0; };
  const whole = (id) => { const e = $(id), v = Math.round(hold(+e.value || 0, +e.max)); e.value = Math.max(v, +e.min); return +e.value; };
  $("start").onclick = async () => {
    stop();
    const d = await ask("api/new", { world: whole("world"), teams: whole("team-count") });
    if (d) { state.over = false; load(d); show(); tell((x) => x.ready); }
    buttons();
  };
  $("next").onclick = async () => {
    stop();
    const d = await ask("api/next", { teams: whole("team-count"), first: state.area });
    if (!d) return;
    for (const k of ["routes", "alarms", "shifts", "found", "surveyed", "rival_found"]) D[k].push(d[k]);
    risk.push(bytes(d.risk)); state.week = risk.length - 1; $("week").max = state.week; state.over = d.over;
    const fresh = d.found - D.found[state.week - 1];
    show(); buttons(); tell((x) => (d.over ? x.over : x.done(fresh)).replace(String(fresh), num(fresh)));
  };
  $("first").onchange = (e) => {
    const k = +e.target.value, r = Math.floor(D.rows / 2), c = Math.floor(D.cols / 2);
    if (k === 5) return;
    state.area = k ? [k > 2 ? r : 0, k % 2 ? 0 : c, k > 2 ? D.rows : r, k % 2 ? c : D.cols] : null;
    draw();
  };

  // Controls ------------------------------------------------------------------------------
  function speak() {
    const x = t(); document.documentElement.lang = state.lang; document.documentElement.dir = state.lang === "ar" ? "rtl" : "ltr";
    document.querySelectorAll("[data-t]").forEach((e) => { e.textContent = x[e.dataset.t]; });
    $("lang").textContent = x.other; $("play").textContent = state.timer ? x.pause : x.play; $("week").setAttribute("aria-label", x.week); canvas.setAttribute("aria-label", x.mapTitle); $("photo").alt = x.photoAlt;
    const colours = { risk: "#c43a28", map: "#2b5a99", routes: "#14604f", truth: "#2a2a22" };
    $("layers").replaceChildren(...Object.keys(colours).map((k) => { const b = el("button"); b.type = "button"; b.dataset.layer = k; b.setAttribute("aria-pressed", state.layers[k]); b.append(swatch(colours[k]), el("span", x.layers[k])); b.onclick = () => { state.layers[k] = !state.layers[k]; b.setAttribute("aria-pressed", state.layers[k]); draw(); }; return b; }));
    const now = $("first").value || "0"; $("first").replaceChildren(...x.areas.map((v, i) => { const o = el("option", v); o.value = i; return o; })); $("first").value = now;
    if (state.said) tell(state.said);
    key(); results(); show();
  }
  const stop = () => { clearInterval(state.timer); state.timer = 0; $("play").textContent = t().play; };
  $("play").onclick = () => {
    if (state.timer) return stop();
    const last = risk.length - 1;
    if (state.week === last) state.week = -1;
    const step = () => { state.week++; show(); if (state.week >= last) stop(); };
    state.timer = setInterval(step, 700); $("play").textContent = t().pause; step();
  };
  $("week").oninput = (e) => { stop(); state.week = +e.target.value; show(); };
  $("lang").onclick = () => { state.lang = state.lang === "ar" ? "en" : "ar"; speak(); };
  if (LIVE) { $("room").hidden = false; $("frame").classList.add("pick"); }
  load(window.AMAN); speak(); buttons();
  new ResizeObserver(() => { draw(); curve(); }).observe($("curve"));
  document.fonts?.ready.then(() => draw());
})();
