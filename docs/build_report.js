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
const f2 = (x) => (x == null ? "–" : (Math.round(x * 100 + 1e-9) / 100).toFixed(2));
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
const F = (k, lang) => { const r = g(k); if (!r) return "–"; return lang ? (r.by_language[lang] ? f2(r.by_language[lang].macro_f1) : "–") : f2(r.macro_f1); };
const ch = (k) => { const c = g(k); return c ? ["sarcasm", "mixed", "code-switching"].map((d) => `${Math.round(c[d] * 6)}/6`).join(" · ") : "–"; };
const D = M.data;

// Results table: one row per model; columns = held-out (all/tg), real public test, challenge set.
const resRows = [
  ["Sentiment", "Majority-class baseline", F("sentiment_majority_baseline_heldout"), F("sentiment_majority_baseline_heldout", "tg"), F("sentiment_majority_baseline_public"), "–"],
  ["Sentiment", "Ours only: TF-IDF + LR", F("sentiment_tfidf_only_heldout"), F("sentiment_tfidf_only_heldout", "tg"), "–", "–"],
  ["Sentiment", "Ours only: + lexicon", F("sentiment_classical_heldout"), F("sentiment_classical_heldout", "tg"), F("sentiment_classical_public"), "–"],
  ["Sentiment", "Public data only", F("sentiment_publiconly_heldout"), F("sentiment_publiconly_heldout", "tg"), F("sentiment_publiconly_public"), "–"],
  ["Sentiment", "FINAL: ours + public", F("sentiment_final_heldout"), F("sentiment_final_heldout", "tg"), F("sentiment_final_public"), ch("challenge_final")],
  ["Sentiment", "XLM-RoBERTa (pre-trained)", F("sentiment_transformer_heldout"), F("sentiment_transformer_heldout", "tg"), F("sentiment_transformer_public"), ch("challenge_transformer")],
  ["Sentiment", "Hybrid: final + XLM-R", F("sentiment_hybrid_heldout"), F("sentiment_hybrid_heldout", "tg"), F("sentiment_hybrid_public"), ch("challenge_hybrid")],
  ["Topic", "Majority-class baseline", F("topic_majority_baseline_heldout"), F("topic_majority_baseline_heldout", "tg"), F("topic_majority_baseline_public"), ""],
  ["Topic", "Ours only: TF-IDF + LR", F("topic_classical_heldout"), F("topic_classical_heldout", "tg"), F("topic_classical_public"), ""],
  ["Topic", "Public data only", F("topic_publiconly_heldout"), F("topic_publiconly_heldout", "tg"), F("topic_publiconly_public"), ""],
  ["Topic", "FINAL: ours + public", F("topic_final_heldout"), F("topic_final_heldout", "tg"), F("topic_final_public"), ""],
  ["Topic", "Zero-shot mDeBERTa", F("topic_zeroshot_heldout"), F("topic_zeroshot_heldout", "tg"), F("topic_zeroshot_public"), ""],
];

const errRows = [
  ["Oh great, another lecture where he reads the slides for two hours. Truly inspiring.", "neg → pos", "Sarcasm: only positive words (\"great\", \"inspiring\")"],
  ["Grading is fair, although feedback takes far too long.", "neu → neg", "Mixed: one label cannot hold praise and complaint"],
  ["Аз сабаби ин фан тамоми ҳафта хоб накардам. (\"I didn't sleep all week because of this course.\")", "neg → pos", "Implicit complaint, no negative word in the lexicon"],
  ["not too bad", "pos → neg", "Negation of a negative word (\"not … bad\")"],
  ["too many activities are conducted and student get ample amount of opportunities", "pos → neg", "\"too many\" usually signals a complaint"],
  ["very bad", "pos → neg", "Label noise: the public dataset labels this positive"],
];

// ------------------------------------------------------------------ document
const shots = path.join(ROOT, "docs", "screenshots");
const res = path.join(ROOT, "results");
function twoImages(a, b, widthPx) {
  const mk = (file) => { const buf = fs.readFileSync(file); const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
    return new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) },
      altText: { title: path.basename(file), description: path.basename(file), name: path.basename(file) } }); };
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 0 }, children: [mk(a), new TextRun("   "), mk(b)] });
}

const children = [
  new Paragraph({ alignment: AlignmentType.LEFT, spacing: { after: 40 }, children: [new TextRun({ text: "Feedback Analyzer", bold: true, size: 44, color: TEAL, font: "Cambria" })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "AI analysis of multilingual student course feedback: final project report", size: 24, color: INK })] }),
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "COMP3071 Artificial Intelligence · Assignment 2: AI Application Group Project · 13 December 2026", size: 19, color: MUTED })] }),
  new Paragraph({ spacing: { after: 160 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "C9D3D8", space: 6 } },
    children: [new TextRun({ text: "Feedback Analyzer Group · Members: Murtuzo Mamadziyoev, Zulhija Zavurbekova, Omina Aynulloeva, Fariza Mavlododova", size: 19, color: MUTED })] }),

  H1("1. Problem background and objectives"),
  P("At the end of every semester, universities ask students for course feedback. Numeric ratings are easy to average, but the written comments, often hundreds per course in English, Russian or Tajik, are rarely read in full. What students liked, what confused them and what should change is lost. Our objectives were to: detect the **sentiment** of each comment; classify its **topic** (teaching, materials, workload, assessment, facilities); **summarise** each course; **recommend** concrete improvements from the most frequent complaints; and present everything in a **dashboard** with a downloadable PDF report."),
  P("**What is new.** Feedback analysis tools already exist, but they usually assume English and a single model. Our application (1) handles three languages, including low-resource Tajik; (2) systematically compares classical machine learning with pre-trained transformers, **per language** and on **real** feedback; and (3) computes all statistics and recommendations with our own algorithms. An LLM is optional and is used only to word the findings."),

  H1("2. AI methods, models and APIs"),
  table([1900, 5476, 1650], ["Behaviour", "Method (our implementation unless stated)", "Type"], [
    ["Sentiment", "TF-IDF word (1–2-gram) + character (2–5-gram) features, plus counts from our multilingual sentiment lexicon, then logistic regression (scikit-learn). Optional: pre-trained XLM-RoBERTa, or a hybrid averaging both models' probabilities.", "ML + knowledge"],
    ["Topic", "TF-IDF + logistic regression, compared with zero-shot classification by the multilingual NLI model mDeBERTa-v3-base-mnli-xnli.", "ML / deep learning"],
    ["Summarisation", "Our code computes sentiment distributions and topic frequencies, and picks representative quotes (closest to the TF-IDF centroid). A template writes the summary. Optional LLM (OpenAI or Anthropic) rewrites only these computed facts and must cite comment ids.", "NLP / generative"],
    ["Recommendation", "Our expert system: 25 multilingual rules. A rule fires on negative comments of its topic; priority = mentions × (0.5 + negative share); each action keeps its evidence comment ids.", "Rule-based AI"],
    ["Privacy, language", "Rules: language detection (Tajik-only letters ғ ӣ қ ӯ ҳ ҷ, function words) and anonymisation (e-mails, phones, IDs, names after titles), applied before any model or API.", "Rule-based AI"],
  ], 17),
  caption("Table 1. Intelligent behaviours and techniques."),
  P("**Model choice.** We use *cardiffnlp/twitter-xlm-roberta-base-sentiment* (Barbieri et al., 2022) because it is multilingual, already fine-tuned for the same three sentiment classes, and small enough for a laptop CPU. Russian and Tajik are not among its fine-tuning languages, so we expected weaker results and measured each language separately. For zero-shot topics we chose *mDeBERTa-v3-base-mnli-xnli* (Laurer et al., 2024), a compact multilingual NLI model. Character n-grams suit Russian and Tajik morphology (*намекунад*, *намедиҳад* share the negative prefix *на-*). Every classical prediction shows the words that drove it, and low-confidence predictions are flagged for human review."),

  H1("3. System design and architecture"),
  image(path.join(ROOT, "docs", "architecture.png"), 520),
  caption("Figure 1. Pipeline. Green: classical / rule-based AI; blue: machine learning; grey: input and output."),
  P("The Python code is organised in the fa/ package (preprocess, lexicon, models, recommend, summarize, pipeline, report_pdf, public_data). Scripts build the data, train the models and run the evaluation, and 11 automated tests check each component. The Streamlit dashboard (Figure 2) has six tabs: Overview, Course report (summary, prioritised recommendations with evidence, PDF and CSV export), Comments, Try a comment (live analysis with explanations), Model evaluation and Responsible AI. Users can upload any CSV or Excel survey export, or open the built-in demo survey or the real public dataset."),
  image(path.join(shots, "01_overview.png"), 500),
  caption("Figure 2. Overview tab on the demo survey (420 responses, 4 courses, 2 semesters)."),

  H1("4. Data, evaluation and results"),
  table([2300, 4926, 1800], ["Data set", "Content and origin", "Use"], [
    [`Our labelled set (${D.labelled})`, "Synthetic comments in en/ru/tg, balanced over 5 topics × 3 sentiments. Created for this project from typical student concerns, then reviewed by the team; Tajik checked by native speakers.", "training, 5-fold CV"],
    [`Held-out set (${D.heldout})`, "Synthetic, 15 per language, written separately in an informal style.", "test only"],
    [`Real public dataset (${D.public_train + D.public_test})`, "Kaggle student feedback from a university in North India: 185 students × 6 questions, English, human labels -1/0/1. Questions mapped to our topics where possible (lab work and extracurricular: sentiment only).", `train ${D.public_train} / test ${D.public_test}`],
    [`Challenge set (${D.challenge})`, "6 sarcastic, 6 mixed-sentiment and 6 code-switched comments.", "test only"],
  ], 17),
  caption("Table 2. Data. No real feedback from our own university was used (that would need institutional permission)."),
  P("**Limitations of the data.** Synthetic comments are cleaner and more balanced than real ones, and many Russian and Tajik comments are close translations, so scores on them are optimistic. The public data is English-only, 73% positive, half its answers are 1–3 words, and its topic label is the survey question rather than the comment's content. The public data is split 70/30 so that identical answers (for example \"good\") never appear in both parts. No test set is ever used for training."),
  table([1150, 2900, 1200, 1050, 1250, 1476], ["Task", "Model", "Held-out F1", "F1 Tajik", "Real public F1", "Challenge: sarc. · mixed · code"], resRows, 16),
  caption("Table 3. Macro-F1 on data never used for training. The FINAL model is the one the app uses."),
  twoImages(path.join(res, "cm_sentiment_final_public.png"), path.join(res, "cm_sentiment_final_heldout.png"), 245),
  caption("Figure 3. Confusion matrices of the final sentiment model: real public test (left), multilingual held-out set (right)."),
  bullet(`**Synthetic data alone does not generalise.** Trained only on our comments, sentiment reached ${F("sentiment_classical_heldout")} on the held-out set but just ${F("sentiment_classical_public")} on real feedback. Adding the public training data raised this to **${F("sentiment_final_public")}** without lowering the held-out score (${F("sentiment_final_heldout")}). Public data alone fails on Russian and Tajik (held-out ${F("sentiment_publiconly_heldout")}), so both sources are needed. Tajik moved from ${F("sentiment_classical_heldout", "tg")} to ${F("sentiment_final_heldout", "tg")}: one or two of 15 comments, within noise.`),
  bullet(`**Expert knowledge helps.** Our multilingual lexicon raised held-out sentiment from ${F("sentiment_tfidf_only_heldout")} to ${F("sentiment_classical_heldout")}.`),
  bullet(`**Pre-trained is not automatically multilingual.** XLM-RoBERTa scored ${F("sentiment_transformer_heldout", "en")} on English and ${F("sentiment_transformer_heldout", "ru")} on Russian, but **${F("sentiment_transformer_heldout", "tg")} on Tajik**, which is no better than guessing. It also had difficulty with the real data (${F("sentiment_transformer_public")}).`),
  bullet(`**Topics: training beats zero-shot.** The final topic model reached ${F("topic_final_heldout")} on held-out and ${F("topic_final_public")} on the real data (${F("topic_final_public_long")} on answers of 4 or more words), against ${F("topic_zeroshot_public")} for zero-shot. One-word answers such as \"good\" carry no topic information. Language detection was ${(M.language_detection_accuracy * 100).toFixed(1)}% accurate.`),
  table([4600, 1000, 3426], ["Misclassified comment (final model)", "True → pred.", "Why it is hard"], errRows, 16),
  caption("Table 4. Examples of incorrect classifications (full list: results/error_examples.csv)."),
  P(`**Why some comments are hard.** Sarcasm uses positive words to criticise, and every model failed on almost all sarcastic comments (Table 3). Mixed comments contain both praise and a complaint, but our scheme allows only one label. In the public data, \"neutral\" usually means mixed, and it is the most confused class (Figure 3). Code-switched comments worked well (${ch("challenge_final").split(" · ")[2]}), because character n-grams and the lexicon cover both languages. Remaining errors come from implicit complaints, negation, and some noisy human labels. The test sets are small, so differences of about 0.05 are not meaningful.`),

  H1("5. Ethical considerations"),
  bullet("**Privacy:** anonymisation runs first, so an external LLM never receives names, e-mails, phone numbers or student IDs. The dashboard and PDF reports show only anonymised text. With the LLM off, all processing stays on the local computer."),
  bullet("**Fairness and bias:** accuracy is reported per language. Tajik and mixed-language results are less reliable, and the app says so. Respondents are self-selected, and sarcasm is usually misread."),
  bullet("**Transparency and no fabrication:** all numbers and recommendations come from our own code. Every quote and recommendation links to comment ids, and the LLM may only rephrase these facts."),
  bullet("**Responsible use:** the tool supports course improvement. It must not be used on its own to evaluate, rank or punish individual lecturers; this is stated in the app and in every PDF report."),

  H1("6. Summary of results and reflection on teamwork"),
  P("We built a working, evaluated prototype with four intelligent behaviours, rule-based language detection and anonymisation, tested on synthetic multilingual data, a real public dataset and a challenge set. Our main lessons: with little labelled data, expert knowledge (the lexicon) and **real** data helped more than the choice of model; and a pre-trained \"multilingual\" model can still fail completely on a low-resource language such as Tajik."),
  P("**Teamwork.** We divided the work as planned in our proposal and kept all code, data and documents in one shared GitHub repository. Murtuzo Mamadziyoev coordinated the team, built the processing pipeline and wrote the summary and recommendation modules. Zulhija Zavurbekova developed the sentiment models and the lexicon and ran the evaluation, including the per-language and challenge-set analysis. Omina Aynulloeva prepared and labelled the data, added the public dataset and worked on topic classification. Fariza Mavlododova built the Streamlit dashboard and the PDF report, tested the anonymisation and prepared the live demo. The Tajik-speaking members checked all Tajik comments and labels. The hardest part was agreeing on labels for mixed and sarcastic comments: we discussed each disagreement together, and this showed us that the quality of the labels limits any model."),
  P("**Future work:** with university permission, collect and label real anonymised feedback in Russian and Tajik; add aspect-level analysis so that one comment can carry several topic and sentiment labels (which would solve the mixed-comment problem); and add sarcasm examples to the training data."),

  H2("References"),
  ...[
    "Barbieri, F., Espinosa Anke, L. & Camacho-Collados, J. (2022). XLM-T: Multilingual language models in Twitter for sentiment analysis and beyond. LREC 2022.",
    "Conneau, A. et al. (2020). Unsupervised cross-lingual representation learning at scale (XLM-RoBERTa). ACL 2020.",
    "He, P., Gao, J. & Chen, W. (2023). DeBERTaV3: Improving DeBERTa using ELECTRA-style pre-training with gradient-disentangled embedding sharing. ICLR 2023.",
    "brarajit18. Student feedback dataset [Data set]. Kaggle. https://www.kaggle.com/datasets/brarajit18/student-feedback-dataset (file finalDataset0.2.xlsx; accessed December 2026).",
    "Laurer, M., van Atteveldt, W., Casas, A. & Welbers, K. (2024). Less annotating, more classifying: Addressing the data scarcity issue of supervised machine learning with deep transfer learning and BERT-NLI. Political Analysis, 32(1).",
    "Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.",
    "Wolf, T. et al. (2020). Transformers: State-of-the-art natural language processing. EMNLP 2020 (System Demonstrations).",
  ].map((t) => new Paragraph({ spacing: { after: 30 }, indent: { left: 360, hanging: 360 }, children: [new TextRun({ text: t, size: 17 })] })),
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
