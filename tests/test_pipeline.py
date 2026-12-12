import pandas as pd
import pytest

from fa.config import SAMPLE_SURVEY_CSV, SENTIMENTS, TOPICS
from fa.pipeline import analyse, prepare
from fa.preprocess import anonymise, clean_text, detect_language
from fa.recommend import recommend
from fa.report_pdf import build_pdf
from fa.summarize import extractive_summary, summary_to_markdown


@pytest.mark.parametrize("text,lang", [
    ("The slides were great and very clear.", "en"),
    ("Преподаватель объясняет очень понятно.", "ru"),
    ("Муаллим хеле хуб мефаҳмонад.", "tg"),
    ("Лекции в Moodle выкладывают вовремя.", "ru"),
    ("The teacher is good but домашние задания очень сложные и длинные", "mixed"),
])
def test_language_detection(text, lang):
    assert detect_language(text) == lang


def test_anonymise_removes_personal_data():
    text = "Dr. Nazarov was late. Email me at a.b@uni.edu or +992 93 555 12 34, ID 2023104587."
    out, n = anonymise(text)
    assert "Nazarov" not in out and "a.b@uni.edu" not in out and "2023104587" not in out and "555" not in out
    assert n == 4
    ru, _ = anonymise("Преподаватель Иванова объясняет хорошо.")
    assert "Иванова" not in ru
    tg, _ = anonymise("Муаллим Раҳимзода хуб аст.")
    assert "Раҳимзода" not in tg
    extra, _ = anonymise("I liked Farrukh's examples", ["Farrukh"])
    assert "Farrukh" not in extra


def test_clean_text():
    assert clean_text("  hello \n\n world http://x.com  ") == "hello world"


def test_full_pipeline_and_report():
    raw = pd.read_csv(SAMPLE_SURVEY_CSV).head(80)
    df = analyse(prepare(raw, "comment", "course", "semester", "rating"))
    assert set(df.sentiment) <= set(SENTIMENTS) and set(df.topic) <= set(TOPICS)
    assert df.sentiment_conf.between(0, 1).all()
    # predicted sentiment should agree with the numeric rating
    means = df.groupby("sentiment").rating.mean()
    assert means["positive"] > means["negative"]
    recs = recommend(df)
    parts = extractive_summary(df, recs)
    md = summary_to_markdown(parts, recs)
    assert "comments were analysed" in md
    pdf = build_pdf(df, "Test", md, recs, parts["quotes"])
    assert pdf[:4] == b"%PDF"


def test_recommendations_have_evidence():
    df = pd.DataFrame({
        "response_id": [1, 2, 3, 4],
        "comment": ["The projector is too dim", "The projector broke again", "Projector never works", "Nice room"],
        "topic": ["facilities"] * 4,
        "sentiment": ["negative", "negative", "negative", "positive"],
    })
    recs = recommend(df)
    assert recs[0].issue == "Projector problems"
    assert recs[0].evidence_ids == [1, 2, 3]


def test_llm_summary_request(monkeypatch):
    """The LLM call is mocked: checks the prompt is grounded and the response is parsed (no network)."""
    from fa import summarize
    raw = pd.read_csv(SAMPLE_SURVEY_CSV).head(60)
    df = analyse(prepare(raw, "comment", "course", "semester", "rating"))
    sent = {}

    def fake_post(url, headers, body, timeout=60):
        sent.update(url=url, body=body)
        if "openai" in url:
            return {"choices": [{"message": {"content": "**Overview** ok"}}]}
        return {"content": [{"type": "text", "text": "**Overview** ok"}]}

    monkeypatch.setattr(summarize, "_post", fake_post)
    for provider in ["openai", "anthropic"]:
        out = summarize.llm_summary(df, recommend(df), "Test course", provider, api_key="test")
        assert out == "**Overview** ok"
        prompt = str(sent["body"]["messages"][-1]["content"])
        assert "Statistics (JSON)" in prompt and "[#" in prompt
    with pytest.raises(RuntimeError):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        summarize.llm_summary(df, [], provider="openai")


def test_public_dataset_loader_and_split():
    from fa.public_data import PUBLIC_XLSX, load_public, split_public
    pub = load_public(PUBLIC_XLSX)
    assert len(pub) > 1000 and set(pub.sentiment) == set(SENTIMENTS)
    assert set(pub.topic) <= set(TOPICS) | {""}
    train, test = split_public(pub)
    norm = lambda s: set(s.str.lower().str.strip(" .!"))  # noqa: E731
    assert not (norm(train.text) & norm(test.text)), "identical texts leaked between train and test"
