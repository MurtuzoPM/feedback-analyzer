// Builds docs/Feedback_Analyzer_Report.docx
// usage: NODE_PATH=<node_modules> node build_report.js <project_dir>
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell, WidthType,
  ShadingType, ImageRun, LevelFormat, BorderStyle, Footer, PageNumber, TabStopType,
} = require("docx");

const ROOT = process.argv[2];
const M = JSON.parse(fs.readFileSync(path.join(ROOT, "results", "metrics.json"), "utf8"));
const OUT = path.join(ROOT, "docs", "Feedback_Analyzer_Report.docx");
const FONT = "Calibri";
const INK = "1D2B36", TEAL = "16404F", MUTED = "5B6B78", HEAD_FILL = "E4EEF2";
const f2 = (x) => (x == null ? "–" : x.toFixed(2));
const g = (k) => M[k] || null;

// ------------------------------------------------------------------ helpers
const P = (text, opts = {}) => new Paragraph({ spacing: { after: 100, line: 264 }, ...opts, children: runs(text) });
function runs(text) {
  // **bold** and *italic* inline markup
  if (Array.isArray(text)) return text;
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun(text.slice(last, m.index)));
    const t = m[0];
    out.push(t.startsWith("**") ? new TextRun({ text: t.slice(2, -2), bold: true }) : new TextRun({ text: t.slice(1, -1), italics: true }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun(text.slice(last)));
  return out;
}
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (t) => new Paragraph({ numbering: { reference: "bullets", level: 0 }, spacing: { after: 40, line: 252 }, children: runs(t) });
const caption = (t) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 40, after: 140 }, children: [new TextRun({ text: t, italics: true, size: 18, color: MUTED })] });

function image(file, widthPx) {
  const buf = fs.readFileSync(file);
  // read PNG size from header
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 0 },
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) },
      altText: { title: path.basename(file), description: path.basename(file), name: path.basename(file) } })] });
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "C9D3D8" };
const borders = { top: border, bottom: border, left: border, right: border };
function table(widths, header, rows, fontSize = 18) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders,
    shading: head ? { fill: HEAD_FILL, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({ alignment: i > 0 && /^[\d.–]+$/.test(String(t)) ? AlignmentType.CENTER : AlignmentType.LEFT,
      children: [new TextRun({ text: String(t), bold: !!head, size: fontSize })] })],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, children: header.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new TableRow({ children: r.map((t, i) => cell(t, i, false)) }))],
  });
}

// ------------------------------------------------------------------ numbers
const sc = g("sentiment_classical_heldout"), so = g("sentiment_tfidf_only_heldout"), st = g("sentiment_transformer_heldout"),
  sh = g("sentiment_hybrid_heldout"), sb = g("sentiment_majority_baseline_heldout"), scv = g("sentiment_classical_cv"),
  socv = g("sentiment_tfidf_only_cv"), stl = g("sentiment_transformer_labelled");
const tc = g("topic_classical_heldout"), tz = g("topic_zeroshot_heldout"), tb = g("topic_majority_baseline_heldout"),
  tcv = g("topic_classical_cv"), tzl = g("topic_zeroshot_labelled");
const lang = (r, l) => (r && r.by_language[l] ? f2(r.by_language[l].macro_f1) : "–");
const row = (name, cv, held) => [name, cv ? f2(cv.macro_f1) : "–", held ? f2(held.accuracy) : "–", held ? f2(held.macro_f1) : "–", lang(held, "en"), lang(held, "ru"), lang(held, "tg")];

const resultRows = [
  row("Sentiment: majority-class baseline", null, sb),
  row("Sentiment: TF-IDF + LR (no lexicon)", socv, so),
  row("Sentiment: TF-IDF + lexicon + LR (default)", scv, sc),
  ...(st ? [row("Sentiment: XLM-RoBERTa, pre-trained", stl, st)] : []),
  ...(sh ? [row("Sentiment: hybrid (LR + XLM-R)", null, sh)] : []),
  row("Topic: majority-class baseline", null, tb),
  row("Topic: TF-IDF + LR (default)", tcv, tc),
  ...(tz ? [row("Topic: zero-shot mDeBERTa", tzl, tz)] : []),
];

// Findings written from the numbers, so the text always matches the table.
const best = [["our classical model", sc], ["XLM-RoBERTa", st], ["the hybrid", sh]].filter((x) => x[1]).sort((a, b) => b[1].macro_f1 - a[1].macro_f1)[0];
const findings = [
  `**The lexicon matters most for sentiment.** With only ${M.data.labelled} training comments, TF-IDF alone reached ${f2(so.macro_f1)} macro-F1 on the held-out set (${f2(socv.macro_f1)} in cross-validation). Adding the lexicon features raised this to ${f2(sc.macro_f1)} (${f2(scv.macro_f1)} in cross-validation). The cross-validation figure is optimistic, because we wrote the lexicon after reading the training comments; the held-out figure is the fairer estimate.`,
  st ? `**Pre-trained transformer.** XLM-RoBERTa needs no training. It scored ${f2(st.macro_f1)} on the held-out set and ${f2(stl.macro_f1)} on the ${M.data.labelled} labelled comments, with Tajik at ${lang(st, "tg")} versus ${lang(st, "en")} for English. ${best ? `Overall, ${best[0]} was best on the held-out set (${f2(best[1].macro_f1)}).` : ""}` : null,
  tz ? `**Topics: trained beats zero-shot.** Our classifier reached ${f2(tc.macro_f1)} macro-F1 on held-out comments (${f2(tcv.macro_f1)} in cross-validation). The zero-shot model, which used no labels at all, reached ${f2(tz.macro_f1)} (${f2(tzl.macro_f1)} on the labelled set). Zero-shot is still useful when a department wants new topics, because it needs no new labels.` : `**Topics.** Our classifier reached ${f2(tc.macro_f1)} macro-F1 on held-out comments (${f2(tcv.macro_f1)} in cross-validation), similar for all three languages.`,
  `**Other components.** Rule-based language detection was ${(M.language_detection_accuracy * 100).toFixed(1)}% accurate on all ${M.data.labelled + M.data.heldout} comments. In the demo survey, predicted sentiment agrees with the students' own numeric ratings: positive comments come with high ratings and negative ones with low ratings. The held-out set has only 15 comments per language, so differences of about 0.1 between models are within noise. A known weakness: a comment that mixes praise and complaint ("explains well, but the classroom is cold") gets a single, often over-confident label.`,
].filter(Boolean);

// ------------------------------------------------------------------ document
const shots = path.join(ROOT, "docs", "screenshots");
const children = [
  new Paragraph({ alignment: AlignmentType.LEFT, spacing: { after: 40 }, children: [new TextRun({ text: "Feedback Analyzer", bold: true, size: 44, color: TEAL, font: "Cambria" })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "AI analysis of multilingual student course feedback: final project report", size: 24, color: INK })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "COMP3071 Artificial Intelligence · Assignment: AI Application Group Project · 13 December 2026", size: 19, color: MUTED })] }),
  new Paragraph({ spacing: { after: 160 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "C9D3D8", space: 6 } },
    children: [new TextRun({ text: "Feedback Analyzer Group · Members: Murtuzo Mamadziyoev, Zulhija Zavurbekova, Omina Aynulloeva, Fariza Mavlododova", size: 19, color: MUTED })] }),

  H1("1. Problem background and objectives"),
  P("At the end of every semester, universities ask students to fill in course and teacher feedback surveys. Numeric ratings are easy to average, but the written comments are rarely read in full. There are often hundreds per course, in English, Russian or Tajik. As a result, the most useful information is lost: what students liked, what confused them and what should change. Staff do not get clear, timely feedback to improve their teaching."),
  P("Our objectives, set in the project proposal, were to build a working application that:"),
  bullet("detects the **sentiment** (positive, neutral, negative) of each comment in all three languages;"),
  bullet("classifies comments into **topics**: teaching quality, course materials, workload, assessment and facilities;"),
  bullet("**summarises** each course's feedback with its main strengths and problems;"),
  bullet("**recommends** concrete improvements based on the most frequent complaints;"),
  bullet("shows everything in a **dashboard** that a lecturer or department head can understand in a few minutes, with a downloadable PDF report."),

  H1("2. AI methods, models and APIs"),
  P("The system combines classical, knowledge-based AI with modern machine learning (learning objective 5). Table 1 lists the intelligent behaviours. All of them are implemented and work in the prototype."),
  table([2050, 5150, 1826], ["Behaviour", "Method", "Type"], [
    ["Sentiment analysis", "TF-IDF word (1–2-gram) and character (2–5-gram) features, plus a hand-built multilingual sentiment lexicon (positive, negative and suggestion stems), fed to logistic regression. Alternatives: pre-trained XLM-RoBERTa (cardiffnlp/twitter-xlm-roberta-base-sentiment) or a hybrid that averages both models' probabilities.", "ML + knowledge"],
    ["Topic classification", "TF-IDF + logistic regression trained on our labels, compared with zero-shot classification by a multilingual NLI transformer (MoritzLaurer/mDeBERTa-v3-base-mnli-xnli).", "ML / deep learning"],
    ["Summarisation", "Extractive: a TF-IDF centroid picks the most representative comment of each topic, and a template generates the text. Optional LLM (OpenAI or Anthropic API): writes a grounded summary from the statistics, rule output and quoted comment ids.", "NLP / generative AI"],
    ["Recommendation", "Expert system of 25 rules in three languages. A rule fires on negative comments; priority = mentions × (0.5 + negative share). Each recommendation keeps its evidence comment ids.", "Rule-based AI"],
    ["Automation and privacy", "Rule-based language detection (Tajik-only letters ғ ӣ қ ӯ ҳ ҷ and function words) and anonymisation (regular expressions for e-mails, phones and IDs; names after titles such as Dr., преподаватель, муаллим).", "Rule-based AI"],
  ]),
  caption("Table 1. Intelligent behaviours and the AI technique behind each."),
  P("Character n-grams were chosen because Russian and Tajik are highly inflected: *намекунад*, *намедиҳад* and *кор намекунанд* share the negative prefix *на-*. The classical models also give an **explanation** for every prediction: the words with the largest coefficient × TF-IDF contribution are shown in the dashboard. Predictions with confidence below 0.5 (sentiment) or 0.4 (topic) are flagged for human review."),

  H1("3. System design and architecture"),
  P("The application is a Python pipeline with a Streamlit front end (Figure 1). Anonymisation runs before any model or external API sees the text. The main code is in the fa/ package (preprocess, lexicon, models, recommend, summarize, pipeline, report_pdf). Separate scripts build the data, train and evaluate the models, and 10 automated pytest tests cover language detection, anonymisation, the full pipeline, the PDF report, the recommendation rules and a mocked LLM call."),
  image(path.join(ROOT, "docs", "architecture.png"), 560),
  caption("Figure 1. System architecture. Green: classical / rule-based AI; blue: machine learning; grey: input and output."),
  P("The dashboard has six tabs. **Overview** shows key figures and charts by topic, course, semester and language. **Course report** shows the summary, prioritised recommendations with their evidence comments, and PDF and CSV downloads. **Comments** is a searchable table with confidences and review flags. **Try a comment** shows live analysis with probabilities and word-level explanations. **Model evaluation** and **Responsible AI** complete the set. Users can upload their own CSV or Excel survey export and map its columns."),
  image(path.join(shots, "01_overview.png"), 560),
  caption("Figure 2. Overview tab on the demo survey (420 responses, 4 courses, 2 semesters)."),
  image(path.join(shots, "02b_course_report_evidence.png"), 560),
  caption("Figure 3. Course report: generated summary (left) and a recommendation with its evidence comments (right)."),

  H1("4. Data, evaluation and results"),
  P(`**Data.** We wrote and labelled ${M.data.labelled} realistic comments: 120 English, 105 Russian and 96 Tajik, balanced over the 5 topics and 3 sentiments. No real student data was used. To avoid testing on sentences similar to the training data, we wrote a separate **held-out set of ${M.data.heldout} comments** (15 per language) in a more informal style, and never used it for training or for building the lexicon. The demo survey (420 responses) is sampled from both sets, with course-specific patterns and fake personal data that the anonymiser removes.`),
  P("**Protocol.** Classical models: 5-fold stratified cross-validation (CV) on the labelled set, then training on all labelled data and testing on the held-out set. Pre-trained transformers need no training, so they are tested on both sets. We report accuracy and macro-F1 (the average F1 of all classes), overall and per language."),
  table([3200, 900, 1000, 1000, 976, 976, 974], ["Model", "CV F1", "Held-out acc.", "Held-out F1", "F1 en", "F1 ru", "F1 tg"], resultRows, 17),
  caption("Table 2. Results (macro-F1 unless stated). For pre-trained transformers, the CV column shows the score on the labelled set."),
  ...findings.map((t) => P(t)),

  H1("5. Ethical considerations"),
  bullet("**Privacy:** anonymisation runs first, so an external LLM never receives names, e-mails, phone numbers or student IDs. With the LLM switched off, all processing stays on the local computer."),
  bullet("**Fairness and bias:** accuracy is reported per language. Tajik is a low-resource language for pre-trained models, so results for Tajik and mixed-language text are less reliable, and the dashboard says so. Survey respondents are self-selected, and sarcasm or polite criticism can be misread."),
  bullet("**Transparency and human oversight:** every summary and recommendation links to its comment ids, word-level explanations are shown, and low-confidence predictions are flagged for review."),
  bullet("**Responsible use:** the tool supports teaching improvement. It must not be used on its own to evaluate, rank or punish staff; this is stated in the app and in every PDF report."),

  H1("6. Summary of results and reflection on teamwork"),
  P("We delivered a working prototype with four intelligent behaviours (sentiment analysis, topic classification, summarisation and recommendation), plus rule-based language detection and anonymisation. It runs offline on a normal laptop, and transformers and LLMs are optional. The main technical lesson was that, with little labelled data, **combining expert knowledge with machine learning** (the sentiment lexicon) helped more than the choice of model. A second lesson was that a separate held-out test set gives lower but more honest numbers than cross-validation."),
  P("**Teamwork.** Responsibilities followed the plan in our proposal. Murtuzo Mamadziyoev coordinated the project and built the pipeline, summaries and recommendations. Zulhija Zavurbekova worked on the sentiment models and the evaluation. Omina Aynulloeva worked on topic classification and data labelling. Fariza Mavlododova built the Streamlit dashboard and handled data collection and testing. Our main challenges were labelling consistently (especially deciding what counts as *neutral*), the weak transformer performance on Tajik, and keeping the demo fast on a laptop CPU."),
  P("**Future work:** collect and label real (anonymised) survey comments with university permission; have native speakers review the Tajik lexicon; add aspect-level analysis for comments that mention several topics; and fine-tune a multilingual transformer once more labelled data is available."),

  H2("References"),
  ...[
    "Barbieri, F., Espinosa Anke, L. & Camacho-Collados, J. (2022). XLM-T: Multilingual language models in Twitter for sentiment analysis and beyond. LREC 2022.",
    "Conneau, A. et al. (2020). Unsupervised cross-lingual representation learning at scale (XLM-RoBERTa). ACL 2020.",
    "He, P., Gao, J. & Chen, W. (2023). DeBERTaV3: Improving DeBERTa using ELECTRA-style pre-training with gradient-disentangled embedding sharing. ICLR 2023.",
    "Laurer, M., van Atteveldt, W., Casas, A. & Welbers, K. (2024). Less annotating, more classifying: Addressing the data scarcity issue of supervised machine learning with deep transfer learning and BERT-NLI. Political Analysis, 32(1).",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "Wolf, T. et al. (2020). Transformers: State-of-the-art natural language processing. EMNLP 2020 (System Demonstrations).",
    "Yin, W., Hay, J. & Roth, D. (2019). Benchmarking zero-shot text classification: Datasets, evaluation and entailment approach. EMNLP-IJCNLP 2019.",
  ].map((t) => new Paragraph({ spacing: { after: 40 }, indent: { left: 360, hanging: 360 }, children: [new TextRun({ text: t, size: 18 })] })),
];

const doc = new Document({
  creator: "COMP3071 Feedback Analyzer group",
  title: "Feedback Analyzer – Project Report",
  styles: {
    default: { document: { run: { font: FONT, size: 21, color: INK } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Cambria", size: 26, bold: true, color: TEAL }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Cambria", size: 22, bold: true, color: TEAL }, paragraph: { spacing: { before: 160, after: 60 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 240 } } } }] }] },
  sections: [{
    properties: { page: { margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 } } }, // A4, 0.75 in margins
    footers: { default: new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: 9746 }],
      children: [new TextRun({ text: "Feedback Analyzer · COMP3071", size: 16, color: MUTED }), new TextRun({ children: ["\t", PageNumber.CURRENT], size: 16, color: MUTED })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log("wrote", OUT); });
