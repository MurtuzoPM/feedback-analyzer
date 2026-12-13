# Data sources

| File | What it is | Used for |
|---|---|---|
| `raw/labelled.txt` → `labelled_comments.csv` | 321 synthetic comments (120 en, 105 ru, 96 tg), labelled with sentiment and topic | training, 5-fold cross-validation |
| `raw/heldout.txt` → `heldout_test.csv` | 45 synthetic comments (15 per language) in a more informal style | testing only |
| `raw/challenge.txt` → `challenge_set.csv` | 18 hard comments: 6 sarcastic, 6 mixed-sentiment, 6 code-switched | testing only (error analysis) |
| `external/finalDataset0.2.xlsx` → `public_university_feedback.csv` | real student feedback, public dataset (see below) | 70% training, 30% testing |
| `sample_survey.csv` | 420-response demo survey (4 courses, 2 semesters) built from the synthetic comments | dashboard demo |

## Synthetic comments: how they were generated

No real feedback from our university was used, because that would require institutional permission.
The synthetic comments were created from a list of
typical student concerns for each topic: teaching, materials, workload, assessment and facilities. Each
topic was written in positive, neutral and negative versions in English, Russian and Tajik. Team members
reviewed the comments and labels, and Tajik-speaking members checked the Tajik texts. The held-out
and challenge sets were written separately, in a different style, and were never used for training. The
sentiment lexicon (`fa/lexicon.py`) was built without looking at them.

**Limitations.** Synthetic comments are shorter, cleaner and more balanced than real feedback. Many
Russian and Tajik comments are close translations of English ones, and there are no spelling mistakes,
slang or very long comments. Scores measured on this data are therefore optimistic, which is why we
also test on the real public dataset below.

## Public dataset (real feedback)

*Student feedback dataset*, Kaggle, https://www.kaggle.com/datasets/brarajit18/student-feedback-dataset (file `finalDataset0.2.xlsx`): feedback from 185 students at a
university in North India, in English. There are 6 survey questions (teaching, course content,
examination, lab work, library facilities, extracurricular activities), each with a free-text answer
and a human label: -1 negative, 0 neutral, 1 positive.

- `fa/public_data.py` reshapes it into 1,105 labelled comments (one per student and question).
- **Topic mapping:** teaching → teaching, course content → materials, examination → assessment,
  library facilities → facilities. Lab work and extracurricular have no clean match, so those
  comments are used for sentiment only.
- **Split:** 70% training / 30% test, grouped so that identical answers (for example, the many "good"
  answers) never appear in both parts.
- **Limitations:** English only, 73% positive, half the answers are 1–3 words, and its "neutral" label
  often means *mixed* ("good but checking is not fair"). Its topic labels come from the survey question,
  not from the comment's content.
