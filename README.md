# Feedback Analyzer

COMP3071 Artificial Intelligence – Assignment: AI Application Group Project

An AI tool that reads student course-feedback comments in **English, Russian and Tajik** and turns them into a
dashboard and a PDF report for lecturers and department heads.

| Intelligent behaviour | How it works |
|---|---|
| Language understanding: **sentiment analysis** | TF-IDF (word + character n-grams) + a hand-built multilingual sentiment lexicon + logistic regression, trained on our labelled comments. Optional pre-trained multilingual **XLM-RoBERTa** transformer (Hugging Face), or a **hybrid** of both. |
| Classification: **topic detection** | TF-IDF + logistic regression over 5 topics (teaching, materials, workload, assessment, facilities), compared with **zero-shot** classification by a multilingual mDeBERTa NLI transformer. |
| Language generation: **summarisation** | Offline: extractive summary (TF-IDF centroid picks representative comments) + template generation. Optional: an **LLM** (OpenAI or Anthropic) writes a grounded summary that cites comment ids. |
| **Recommendation** | A rule-based expert system (25 multilingual rules) turns frequent negative issues into prioritised, concrete actions, each linked to its evidence comments. |
| Data-driven automation | Rule-based cleaning, language detection and anonymisation (names, e-mails, phones, student IDs) before any model sees the text. |

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # core (fast, offline)
pip install -r requirements-transformers.txt   # optional Hugging Face models (~2 GB with torch)

python build_data.py   # builds data/*.csv from data/raw/*.txt
python train.py        # trains the classical models into models/
python evaluate.py --transformers   # writes results/metrics.json + confusion matrices (omit flag for fast run)
streamlit run app.py   # opens the dashboard at http://localhost:8501
pytest -q              # tests
```

Optional LLM summaries: set `OPENAI_API_KEY` (default model `gpt-4o-mini`) or `ANTHROPIC_API_KEY`
(default `claude-haiku-5-5`), or paste a key in the sidebar. Without a key, the offline summary is used.

## Using your own survey

Upload a CSV or Excel file with one comment per row. Map the comment column (required) and, optionally, the
course, semester and numeric-rating columns in the sidebar.

## Project structure

```
app.py               Streamlit dashboard (6 tabs)
build_data.py        raw labelled text -> CSV; generates the demo survey
train.py             trains classical sentiment + topic models
evaluate.py          cross-validation, held-out test, per-language metrics, transformer comparison
fa/
  config.py          labels, paths, model names
  preprocess.py      cleaning, language detection, anonymisation (rule-based)
  lexicon.py         multilingual sentiment lexicon features
  models.py          classical + transformer models, explanations
  recommend.py       expert-system recommendation rules
  summarize.py       extractive summary + LLM summary
  pipeline.py        end-to-end pipeline
  report_pdf.py      PDF report
data/
  raw/labelled.txt   321 hand-labelled comments (language|sentiment|topic|text)
  raw/heldout.txt    45 separately written test comments (never used for training)
  sample_survey.csv  420-response demo survey for 4 courses and 2 semesters
results/             metrics.json, confusion matrices, held-out predictions
tests/               pytest tests
```

## Data note

The comments were written and labelled by the team to resemble real survey feedback. No real student
data is included. The demo survey contains fake names, e-mails and IDs so you can see the anonymisation work.

## Responsible use

The tool supports teaching improvement. It is not meant for judging staff. Accuracy differs by language
(see the *Model evaluation* tab), low-confidence predictions are flagged for human review, and every summary
and recommendation links back to the original anonymised comments.
