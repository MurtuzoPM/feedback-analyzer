// Builds docs/Feedback_Analyzer_Presentation.pptx
// usage: NODE_PATH=<node_modules> node build_slides.js <project_dir> <apply_theme.js>
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");

const ROOT = process.argv[2];
const { applyTheme } = require(process.argv[3]);
const M = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "metrics.json"), "utf8"));
const SHOTS = path.join(ROOT, "docs", "screenshots");
const OUT = path.join(ROOT, "docs", "Feedback_Analyzer_Presentation.pptx");

const THEME = {
  name: "Feedback Analyzer",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1D2B36", lt1: "FFFFFF", dk2: "16404F", lt2: "EEF3F5",
    accent1: "1F6F8B", accent2: "2E8B57", accent3: "D1495B", accent4: "E9A23B",
    accent5: "9AA0A6", accent6: "5B6B78", hlink: "1F6F8B", folHlink: "5B6B78",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "Feedback Analyzer";
pres.author = "COMP3071 Group";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "DARK_TITLE",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.55, w: 8.8, h: 1.3, fontSize: 44, bold: true, color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.0, w: 8.8, h: 1.6, fontSize: 18, color: "CADCE3", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75, fontSize: 34, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Feedback Analyzer · COMP3071", options: { x: 0.5, y: 5.25, w: 5, h: 0.25, fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------------------------------------------------------------- helpers
async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
async function iconCircle(slide, Comp, x, y, d, fill, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name + " circle" });
  const pad = d * 0.27;
  slide.addImage({ data: await icon(Comp, "FFFFFF"), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: name + " icon" });
}
function text(slide, t, o) { slide.addText(t, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: "top" }, o)); }
function content(title, section) { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section }); s.addText(title, { placeholder: "title" }); return s; }
const f2 = (x) => (x == null ? "–" : (Math.round(x * 100 + 1e-9) / 100).toFixed(2));
const pct = (x) => Math.round(x * 100) + "%";
const get = (k) => M[k] || null;

const SPEAKERS = { intro: "Murtuzo Mamadziyoev", data: "Omina Aynulloeva", models: "Zulhija Zavurbekova", demo: "Fariza Mavlododova" };

(async () => {
  // ============================================================ 1 Title
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Introduction" });
  s.addText("Feedback Analyzer", { placeholder: "title" });
  s.addText([
    { text: "AI that reads student course feedback in English, Russian and Tajik", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Murtuzo Mamadziyoev · Zulhija Zavurbekova · Omina Aynulloeva · Fariza Mavlododova", options: { fontSize: 14, breakLine: true } },
    { text: "Feedback Analyzer Group · COMP3071 Artificial Intelligence · Fall 2026", options: { fontSize: 14 } },
  ], { placeholder: "body" });
  await iconCircle(s, fa.FaCommentDots, 8.35, 0.55, 1.05, HEX.accent1, "logo");
  s.addNotes(`Speaker: ${SPEAKERS.intro}. Introduce the team and the project in one sentence: we built an AI tool that turns hundreds of multilingual survey comments into a clear report with recommendations.`);

  // ============================================================ 2 Problem
  s = content("Feedback that nobody reads", "Introduction");
  const stats = [["100s", "comments per course\nevery semester"], ["3", "languages: English,\nRussian, Tajik"], ["0", "time for staff to read\nthem all carefully"]];
  stats.forEach(([n, l], i) => {
    const x = 0.5 + i * 3.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.35, w: 2.8, h: 2.0, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.12, objectName: `stat card ${i + 1}` });
    text(s, n, { x: x + 0.25, y: 1.5, w: 2.3, h: 0.95, fontSize: 54, bold: true, color: i === 2 ? C.accent3 : C.accent1, fontFace: THEME.headFontFace, valign: "middle" });
    text(s, l, { x: x + 0.25, y: 2.5, w: 2.3, h: 0.75, fontSize: 14, color: C.text1 });
  });
  text(s, "Numeric ratings are easy to average, but what students liked, what confused them and what should change is lost, so lecturers get no clear, timely feedback.",
    { x: 0.5, y: 3.65, w: 9.0, h: 0.9, fontSize: 16, color: C.text1 });
  s.addNotes(`Speaker: ${SPEAKERS.intro}. Explain the real problem at our university: end-of-semester surveys produce many free-text comments in three languages. Nobody has time to read them, so the most useful information is lost.`);

  // ============================================================ 3 Solution
  s = content("Four intelligent behaviours", "Introduction");
  const beh = [
    [fa.FaSmile, "Sentiment analysis", "Positive, neutral or negative for each comment, in 3 languages", HEX.accent2],
    [fa.FaTags, "Topic classification", "Teaching, materials, workload, assessment or facilities", HEX.accent1],
    [fa.FaFileAlt, "Summarisation", "A short course summary with representative quotes; optional LLM", HEX.dk2],
    [fa.FaLightbulb, "Recommendation", "Expert-system rules turn frequent complaints into concrete actions", HEX.accent4],
  ];
  for (let i = 0; i < beh.length; i++) {
    const [ic, h, d, col] = beh[i];
    const x = 0.5 + (i % 2) * 4.6, y = 1.3 + Math.floor(i / 2) * 1.85;
    await iconCircle(s, ic, x, y, 0.8, col, h);
    text(s, h, { x: x + 1.0, y: y + 0.02, w: 3.4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
    text(s, d, { x: x + 1.0, y: y + 0.45, w: 3.4, h: 0.9, fontSize: 14 });
  }
  s.addNotes(`Speaker: ${SPEAKERS.intro}. The assignment asks for at least two intelligent behaviours; we implemented four, plus rule-based language detection and anonymisation. Key idea: we combine classical AI (rules, lexicon, logistic regression) with modern deep learning (transformers, LLMs).`);

  // ============================================================ 4 Architecture
  s = content("Classical AI + modern ML", "Introduction");
  s.addImage({ path: path.join(ROOT, "docs", "architecture.png"), x: 0.75, y: 1.15, w: 8.5, h: 3.97, objectName: "architecture diagram" });
  s.addNotes(`Speaker: ${SPEAKERS.intro}. Walk through the pipeline left to right: survey export, cleaning and language detection, anonymisation BEFORE any model sees the text, sentiment and topic models, the recommendation expert system, summarisation, and finally the Streamlit dashboard and PDF report. Green boxes are classical or rule-based AI, blue boxes are machine learning.`);

  // ============================================================ 5 Data
  pres.addSection({ title: "Models and results" });
  s = content("Four data sets, kept apart", "Models and results");
  const n = M.data;
  const dsets = [
    [fa.FaPenFancy, String(n.labelled), "our labelled comments", "English, Russian, Tajik; synthetic, AI-assisted and reviewed by us · training", HEX.accent1],
    [fa.FaUniversity, String(n.public_train + n.public_test), "real student comments", `public Kaggle dataset, India, English · ${n.public_train} train / ${n.public_test} test`, HEX.accent2],
    [fa.FaClipboardCheck, String(n.heldout), "held-out comments", "en/ru/tg, informal style · test only", HEX.dk2],
    [fa.FaExclamationTriangle, String(n.challenge), "challenge comments", "sarcasm, mixed sentiment, code-switching · test only", HEX.accent4],
  ];
  for (let i = 0; i < dsets.length; i++) {
    const [ic, num, h, d, col] = dsets[i];
    const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.95;
    await iconCircle(s, ic, x, y + 0.1, 0.7, col, h);
    text(s, num, { x: x + 0.9, y, w: 1.5, h: 0.75, fontSize: 36, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "middle" });
    text(s, h, { x: x + 2.35, y: y + 0.05, w: 1.95, h: 0.7, fontSize: 15, bold: true, color: C.text2, valign: "middle" });
    text(s, d, { x: x + 0.9, y: y + 0.8, w: 3.45, h: 0.8, fontSize: 13 });
  }
  s.addNotes(`Speaker: ${SPEAKERS.data}. Four data sets: our ${n.labelled} synthetic multilingual comments (AI-assisted, reviewed by us; real university data would need permission), ${n.public_train + n.public_test} real public comments, ${n.heldout} held-out and ${n.challenge} challenge comments. Test sets are never used for training. Full script: SPEAKER_NOTES.md.`);

  // ============================================================ 6 Topic classification
  s = content("Topics: trained vs zero-shot", "Models and results");
  const tf = get("topic_final_heldout"), tz = get("topic_zeroshot_heldout"), tb = get("topic_majority_baseline_heldout");
  const tfp = get("topic_final_public"), tzp = get("topic_zeroshot_public"), tfl = get("topic_final_public_long");
  const tLabels = ["Majority baseline", "Zero-shot mDeBERTa", "Ours: TF-IDF + LR"];
  s.addChart(pres.charts.BAR, [
    { name: "Held-out (en/ru/tg)", labels: tLabels, values: [tb.macro_f1, tz.macro_f1, tf.macro_f1] },
    { name: "Real public test", labels: tLabels, values: [get("topic_majority_baseline_public").macro_f1, tzp.macro_f1, tfp.macro_f1] },
  ], {
    x: 0.5, y: 1.2, w: 5.6, h: 3.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2],
    showTitle: true, title: "Topic macro-F1 on unseen comments", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelColor: HEX.dk1, dataLabelFontSize: 10, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true, catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, objectName: "topic chart",
  });
  text(s, [
    { text: "Training on labels wins", options: { bold: true, color: C.text2, fontSize: 18, breakLine: true } },
    { text: `Ours: ${f2(tf.macro_f1)} on held-out, ${f2(tfl.macro_f1)} on real comments of 4+ words.`, options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: `Zero-shot needs no labels and reaches ${f2(tz.macro_f1)}, but only ${f2(tzp.macro_f1)} on real data.`, options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "One-word answers like “good” carry no topic at all.", options: {} },
  ], { x: 6.4, y: 1.35, w: 3.1, h: 3.6, fontSize: 14 });
  s.addNotes(`Speaker: ${SPEAKERS.data}. See SPEAKER_NOTES.md.`);

  // ============================================================ 7 Real data
  s = content("Is synthetic data enough?", "Models and results");
  const rLabels = ["Ours only", "Public only", "Ours + public (final)"];
  s.addChart(pres.charts.BAR, [
    { name: "Held-out (en/ru/tg)", labels: rLabels, values: [get("sentiment_classical_heldout").macro_f1, get("sentiment_publiconly_heldout").macro_f1, get("sentiment_final_heldout").macro_f1] },
    { name: "Real public test", labels: rLabels, values: [get("sentiment_classical_public").macro_f1, get("sentiment_publiconly_public").macro_f1, get("sentiment_final_public").macro_f1] },
  ], {
    x: 0.5, y: 1.2, w: 5.6, h: 3.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2],
    showTitle: true, title: "Sentiment macro-F1 by training data", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelColor: HEX.dk1, dataLabelFontSize: 10, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true, catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, objectName: "real data chart",
  });
  text(s, [
    { text: `${f2(get("sentiment_classical_public").macro_f1)} → ${f2(get("sentiment_final_public").macro_f1)}`, options: { bold: true, color: C.accent2, fontSize: 30, fontFace: THEME.headFontFace, breakLine: true } },
    { text: "on real feedback after adding real training data", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Synthetic data alone did not generalise. Real data alone fails on Russian and Tajik. Together they work on both.", options: {} },
  ], { x: 6.4, y: 1.35, w: 3.1, h: 3.6, fontSize: 14 });
  s.addNotes(`Speaker: ${SPEAKERS.data} (then hand over to Zulhija). See SPEAKER_NOTES.md.`);

  // ============================================================ 8 Sentiment lexicon
  s = content("Sentiment: knowledge helps", "Models and results");
  const sRows = [
    ["Baseline", get("sentiment_majority_baseline_heldout")],
    ["TF-IDF", get("sentiment_tfidf_only_heldout")],
    ["+ lexicon", get("sentiment_classical_heldout")],
    ["XLM-R", get("sentiment_transformer_heldout")],
  ].filter(r => r[1]);
  s.addChart(pres.charts.BAR, [{ name: "Macro F1", labels: sRows.map(r => r[0]), values: sRows.map(r => r[1].macro_f1) }], {
    x: 0.5, y: 1.2, w: 5.6, h: 3.8, barDir: "col", chartColors: [HEX.accent1], showLegend: false,
    showTitle: true, title: "Sentiment macro-F1, held-out set (en/ru/tg)", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelColor: HEX.dk1, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true, catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, objectName: "sentiment chart",
  });
  const sc = get("sentiment_classical_heldout"), so = get("sentiment_tfidf_only_heldout");
  text(s, [
    { text: `${f2(so.macro_f1)} → ${f2(sc.macro_f1)}`, options: { bold: true, color: C.accent2, fontSize: 30, fontFace: THEME.headFontFace, breakLine: true } },
    { text: "after adding our multilingual sentiment lexicon to the learned features", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "With few examples, words like “not”, “нет”, “намекунад” are hard to learn. The lexicon gives the model that knowledge directly.", options: {} },
  ], { x: 6.4, y: 1.35, w: 3.1, h: 3.6, fontSize: 14 });
  s.addNotes(`Speaker: ${SPEAKERS.models}. See SPEAKER_NOTES.md.`);

  // ============================================================ 9 Per-language
  s = content("Fair across languages?", "Models and results");
  const langs = ["en", "ru", "tg"], lnames = ["English", "Russian", "Tajik"];
  const perLang = [["Ours (final)", get("sentiment_final_heldout")], ["XLM-R", get("sentiment_transformer_heldout")], ["Hybrid", get("sentiment_hybrid_heldout")]].filter(r => r[1]);
  s.addChart(pres.charts.BAR, perLang.map(([nm, r]) => ({ name: nm, labels: lnames, values: langs.map(l => r.by_language[l].macro_f1) })), {
    x: 0.5, y: 1.2, w: 5.6, h: 3.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent4, HEX.accent2].slice(0, perLang.length),
    showTitle: true, title: "Sentiment macro-F1 by language (held-out)", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelColor: HEX.dk1, dataLabelFontSize: 10, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisHidden: true, catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, objectName: "language chart",
  });
  const tgTr = get("sentiment_transformer_heldout").by_language.tg.macro_f1;
  text(s, [
    { text: "Tajik is low-resource", options: { bold: true, color: C.text2, fontSize: 18, breakLine: true } },
    { text: `The pre-trained transformer scores only ${f2(tgTr)} on Tajik, no better than guessing. Our own Tajik labels reach ${f2(get("sentiment_final_heldout").by_language.tg.macro_f1)}.`, options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "We report every language separately and flag uncertain predictions.", options: {} },
  ], { x: 6.4, y: 1.35, w: 3.1, h: 3.6, fontSize: 14 });
  s.addNotes(`Speaker: ${SPEAKERS.models}. See SPEAKER_NOTES.md.`);

  // ============================================================ 10 Where it fails
  s = content("Where it still fails", "Models and results");
  const cf = get("challenge_final"), ct = get("challenge_transformer");
  const cLabels = ["Sarcasm", "Mixed sentiment", "Code-switching"], cKeys = ["sarcasm", "mixed", "code-switching"];
  s.addChart(pres.charts.BAR, [
    { name: "Ours (final)", labels: cLabels, values: cKeys.map(k => Math.round(cf[k] * 6)) },
    ...(ct ? [{ name: "XLM-R", labels: cLabels, values: cKeys.map(k => Math.round(ct[k] * 6)) }] : []),
  ], {
    x: 0.5, y: 1.2, w: 4.6, h: 3.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent4],
    showTitle: true, title: "Correct, out of 6 per type", titleFontSize: 13, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: HEX.dk1, dataLabelFontSize: 11, dataLabelFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    valAxisMinVal: 0, valAxisMaxVal: 6, valAxisHidden: true, catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt",
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, objectName: "challenge chart",
  });
  const fails = [
    ["“Oh great, another lecture where he reads the slides for two hours. Truly inspiring.”", "negative → predicted positive: sarcasm"],
    ["“Grading is fair, although feedback takes far too long.”", "mixed → predicted negative: one label is not enough"],
    ["“very bad”", "labelled positive in the public data: label noise"],
  ];
  fails.forEach(([q, why], i) => {
    const y = 1.25 + i * 1.25;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.4, y, w: 4.1, h: 1.1, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.08, objectName: `failure ${i + 1}` });
    text(s, q, { x: 5.55, y: y + 0.08, w: 3.8, h: 0.6, fontSize: 13, italic: true, color: C.text2 });
    text(s, why, { x: 5.55, y: y + 0.68, w: 3.8, h: 0.35, fontSize: 12, color: C.accent3 });
  });
  s.addNotes(`Speaker: ${SPEAKERS.models} (then hand over to Murtuzo). See SPEAKER_NOTES.md.`);

  // ============================================================ 11 Summary + recommendations
  pres.addSection({ title: "Demo and reflection" });
  s = content("From comments to actions", "Demo and reflection");
  s.addImage({ path: path.join(SHOTS, "02b_course_report_evidence.png"), x: 0.5, y: 1.2, w: 5.4, h: 3.6, sizing: { type: "crop", w: 5.4, h: 3.6 }, objectName: "course report screenshot" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.5, y: 1.2, w: 5.4, h: 3.6, fill: { type: "none" }, line: { color: "D5DCE0", width: 0.75 }, objectName: "screenshot frame" });
  text(s, [
    { text: "Recommendation expert system", options: { bold: true, color: C.text2, fontSize: 16, breakLine: true } },
    { text: "25 rules in 3 languages; priority = mentions × negativity", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Summary generation", options: { bold: true, color: C.text2, fontSize: 16, breakLine: true } },
    { text: "Offline: representative quotes + template. Optional LLM (OpenAI or Claude) cites comment ids", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 6 } },
    { text: "Transparent by design", options: { bold: true, color: C.text2, fontSize: 16, breakLine: true } },
    { text: "Every action links to its evidence comments", options: {} },
  ], { x: 6.2, y: 1.25, w: 3.3, h: 3.7, fontSize: 13 });
  s.addNotes(`Speaker: ${SPEAKERS.intro}. The recommendation engine is a small expert system: each rule links a topic and multilingual keywords to a concrete action, for example "upload slides 24 hours before class". It fires only on negative comments, and its priority grows with the number of mentions and how negative the topic is. Summaries work offline; an LLM can rewrite them, grounded in our statistics and citing comment ids.`);

  // ============================================================ 10 Live demo
  s = content("Live demo", "Demo and reflection");
  s.addImage({ path: path.join(SHOTS, "01_overview.png"), x: 3.6, y: 1.2, w: 5.9, h: 3.9, sizing: { type: "crop", w: 5.9, h: 3.9 }, objectName: "dashboard screenshot" });
  s.addShape(pres.shapes.RECTANGLE, { x: 3.6, y: 1.2, w: 5.9, h: 3.9, fill: { type: "none" }, line: { color: "D5DCE0", width: 0.75 }, objectName: "screenshot frame" });
  const steps = ["Overview: 420 comments, 4 courses", "Course report + PDF download", "Try a Tajik comment + why this label", "Real public data: 1,105 comments", "Model evaluation + errors"];
  steps.forEach((t, i) => {
    const y = 1.25 + i * 0.75;
    s.addShape(pres.shapes.OVAL, { x: 0.5, y, w: 0.45, h: 0.45, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `step ${i + 1} dot` });
    text(s, String(i + 1), { x: 0.5, y, w: 0.45, h: 0.45, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
    text(s, t, { x: 1.1, y: y - 0.02, w: 2.35, h: 0.55, fontSize: 13, valign: "middle" });
  });
  s.addNotes(`Speaker: ${SPEAKERS.demo}. Run: streamlit run app.py (start it BEFORE the presentation). 1) Overview tab: KPIs and charts. 2) Course report: choose COMP2041 Databases, open a recommendation to show the evidence, download the PDF. 3) Try a comment: type a Tajik or Russian sentence live. 4) Show the 'why' table of words. 5) Model evaluation tab. Backup: these screenshots, if the laptop fails.`);

  // ============================================================ 11 Responsible AI
  s = content("Responsible AI by design", "Demo and reflection");
  const eth = [
    [fa.FaUserSecret, "Anonymity first", "Names, e-mails, phones and IDs removed before any model or API"],
    [fa.FaBalanceScale, "Fairness across languages", "Accuracy reported per language; Tajik limits stated openly"],
    [fa.FaUserCheck, "Human in the loop", "Low-confidence predictions flagged; quotes link to originals"],
    [fa.FaHandsHelping, "Support, not judgement", "For improving courses, never for ranking or punishing staff"],
  ];
  for (let i = 0; i < eth.length; i++) {
    const [ic, h, d] = eth[i];
    const x = 0.5 + (i % 2) * 4.6, y = 1.3 + Math.floor(i / 2) * 1.85;
    await iconCircle(s, ic, x, y, 0.8, HEX.dk2, h);
    text(s, h, { x: x + 1.0, y: y + 0.02, w: 3.4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
    text(s, d, { x: x + 1.0, y: y + 0.45, w: 3.4, h: 0.9, fontSize: 14 });
  }
  s.addNotes(`Speaker: ${SPEAKERS.demo}. Link to learning objective 4: fairness, bias, transparency and responsible use. Anonymisation runs first, so external LLMs never see personal data. With the LLM switched off, everything stays on the local computer.`);

  // ============================================================ 12 Challenges
  s = content("Challenges and what we learned", "Demo and reflection");
  const ch = [
    ["Synthetic vs real data", "Trained on synthetic comments only, the model scored 0.45 on real feedback; adding real data gave 0.69"],
    ["Low-resource Tajik", "Pre-trained models know little Tajik: local data matters"],
    ["Sarcasm and mixed comments", "Every model fails on sarcasm; one label per comment is not enough"],
    ["Running on a laptop", "Transformers are slow on CPU, so the fast classical models are the default"],
  ];
  ch.forEach(([h, d], i) => {
    const y = 1.25 + i * 0.95;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y, w: 9.0, h: 0.8, fill: { color: C.background2 }, line: { color: C.background2 }, rectRadius: 0.08, objectName: `challenge ${i + 1}` });
    text(s, h, { x: 0.75, y, w: 2.6, h: 0.8, fontSize: 16, bold: true, color: C.text2, valign: "middle" });
    text(s, d, { x: 3.4, y, w: 5.9, h: 0.8, fontSize: 14, valign: "middle" });
  });
  s.addNotes("Full spoken script for every member: docs/SPEAKER_NOTES.md. All four members: each person names one challenge from their own part and what they learned. Keep each to about 20 seconds.");

  // ============================================================ 13 Close
  s = pres.addSlide({ masterName: "DARK_TITLE", sectionTitle: "Demo and reflection" });
  s.addText("Thank you", { placeholder: "title" });
  s.addText([
    { text: "Questions?", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Run it yourself: pip install -r requirements.txt · python train.py · streamlit run app.py", options: { fontSize: 14 } },
  ], { placeholder: "body" });
  await iconCircle(s, fa.FaComments, 8.35, 0.55, 1.05, HEX.accent1, "closing icon");
  s.addNotes("Invite questions. Likely questions: why not only use transformers (Tajik accuracy, speed, privacy); how big is the dataset; can it run on real survey data (yes: upload CSV/Excel and map the columns).");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
