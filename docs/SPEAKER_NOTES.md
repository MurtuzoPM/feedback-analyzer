# Feedback Analyzer: speaker notes

10-minute presentation and live demo, about 2.5 minutes per person.
Lines in *[brackets]* are actions, not words to say. Speak slowly: about 300 words is 2.5 minutes.

| Order | Speaker | Slides | Time |
|---|---|---|---|
| 1 | Murtuzo Mamadziyoev | 1–4: problem, solution, architecture | ~2 min |
| 2 | Omina Aynulloeva | 5–7: data, topic classification, real-data test | ~2.5 min |
| 3 | Zulhija Zavurbekova | 8–10: sentiment, fairness across languages, where it fails | ~2.5 min |
| 4 | Murtuzo Mamadziyoev | 11: recommendations and summaries | ~0.5 min |
| 5 | Fariza Mavlododova | 12–13, 15: live demo, responsible AI, closing | ~2.5 min |
| All | everyone | 14: challenges (one each, about 10 seconds) | ~0.5 min |

**Before class (Fariza, about 10 minutes before):**
1. In a terminal: `cd ~/Desktop/ArtificialIntelligence/FeedbackAnalyzer`, then `git pull`, `source .venv/bin/activate` and `streamlit run app.py`.
2. Open **http://localhost:8501** in the browser yourself (the app does not open a browser tab on its own) and wait until the Overview tab shows the numbers.
3. Leave the browser on the Overview tab with "Sample survey (demo)" selected. The slides run on the same laptop.
4. Backup: if the laptop or the app fails, the screenshots on slide 12 and in `docs/screenshots/` show every step.

---

## 1. Murtuzo Mamadziyoev: introduction and system design

**Slide 1: Title**

Good morning everyone. We are the Feedback Analyzer Group: Zulhija, Omina, Fariza and me, Murtuzo. Our project is the Feedback Analyzer, an AI tool that reads student course feedback in English, Russian and Tajik and turns it into a clear report for lecturers.

*[next slide]*

**Slide 2: Feedback that nobody reads**

Every semester our university asks students to fill in feedback surveys. The numeric ratings are easy to average. But the written comments are the most useful part, and they are hard to use: there are hundreds of them for each course, in three languages, and staff do not have time to read them all. So the information about what students liked, what confused them and what should change gets lost.

*[next slide]*

**Slide 3: Four intelligent behaviours**

The assignment asks for at least two intelligent behaviours. Our system has four: sentiment analysis, topic classification, summarisation, and recommendation. Feedback tools already exist, but they usually work only in English and use one model. Our tool works in three languages, including Tajik, and we compare classical machine learning with modern transformers for each language and on real feedback. All the statistics and recommendations come from our own algorithms; an LLM is optional and only helps with wording.

*[next slide]*

**Slide 4: Classical AI + modern ML**

Here is how it works, from left to right. We take the survey export as a CSV or Excel file. First we clean the text and detect the language. Then we remove personal data such as names, e-mails, phone numbers and student IDs, before any model sees the text. Next, the sentiment and topic models label every comment. Finally, the recommendation engine and the summariser produce the report, and everything is shown in a Streamlit dashboard. Green boxes are classical, rule-based AI; blue boxes are machine learning. Now Omina will explain our data.

---

## 2. Omina Aynulloeva: data, topics and the real-data test

**Slide 5: Four data sets, kept apart**

Thank you, Murtuzo. We used four data sets. First, 321 labelled comments in English, Russian and Tajik. Using real feedback from our university would need institutional permission, so these comments are synthetic: they were created for this project from typical student concerns, and we reviewed every comment and label ourselves. Second, to test on real data, we used a public dataset from Kaggle: 1,105 real comments from students at a university in India, in English, labelled by people. We used 70% for training and kept 30% for testing. Third, 45 held-out comments in our three languages, and fourth, 18 deliberately difficult comments. The test sets are never used for training.

*[next slide]*

**Slide 6: Topics: trained vs zero-shot**

For topics we compared two approaches. Our own model turns each comment into TF-IDF features, using whole words and parts of words, and trains a logistic regression classifier. Parts of words matter for Russian and Tajik, because one word can have many endings. The other approach is a zero-shot transformer, which was never trained on our data. On the held-out set, our model reached 0.82 and zero-shot 0.76. On real comments, our model is much better: 0.85 on answers with at least four words. One-word answers like "good" do not have a topic at all.

*[next slide]*

**Slide 7: Is synthetic data enough?**

This was our most important experiment. A model trained only on our synthetic comments scored 0.75 on our test set, but only 0.45 on real feedback. So synthetic data alone was not enough. A model trained only on the real English data failed on Russian and Tajik. When we trained on both, we got 0.69 on real feedback and kept 0.75 on our multilingual test. This combined model is the one our app uses. Now Zulhija will explain sentiment in more detail.

---

## 3. Zulhija Zavurbekova: sentiment, fairness and errors

**Slide 8: Sentiment: knowledge helps**

Thank you, Omina. Sentiment was our hardest task. A plain TF-IDF model reached only 0.65 on the held-out set, because with few examples it is hard to learn that words like "not", "нет" or "намекунад" make a sentence negative. So we added expert knowledge: a sentiment lexicon with positive, negative and suggestion words in all three languages. The counts become extra features for the model, and the score rose to 0.75. This combines classical AI with machine learning.

*[next slide]*

**Slide 9: Fair across languages?**

Our professor warned us that a multilingual transformer does not automatically work well in every language, so we tested each language separately. We chose XLM-RoBERTa, a pre-trained sentiment model from Hugging Face, because it is multilingual and uses the same three classes. It is very good in English and Russian, but on Tajik it scores only 0.17, which is no better than guessing. Our own model, trained on our Tajik comments, reaches 0.55. The Tajik test set has only 15 comments, so this is a rough estimate, but the message is clear: local languages need local data.

*[next slide]*

**Slide 10: Where it still fails**

We also tested comments that are hard on purpose. Sarcasm is the biggest problem: "Oh great, another lecture where he reads the slides for two hours. Truly inspiring." Every word looks positive, so every model got it wrong; ours got only 1 out of 6 sarcastic comments right. Mixed comments, with praise and a complaint together, get only one label, so half of them are wrong. Code-switching, mixing two languages in one comment, worked well: 6 out of 6. We also found label noise in the public data: "very bad" is labelled positive. Back to Murtuzo.

---

## 4. Murtuzo Mamadziyoev: recommendations

**Slide 11: From comments to actions**

Thank you, Zulhija. A lecturer needs to know what to do, not just the labels. Our recommendation engine is a small expert system with 25 rules in three languages. A rule fires only on negative comments; for example, if students complain that slides arrive late, it suggests uploading them 24 hours before class. The more students mention a problem, the higher its priority, and every recommendation shows the exact comments behind it. Our code computes all the numbers first; an optional LLM can only rewrite these facts and must cite the comments. Now Fariza will show the live demo.

---

## 5. Fariza Mavlododova: live demo, responsible AI and closing

**Slide 12: Live demo**

Thank you, Murtuzo. Let me show you the application running live.

*[switch to the browser, Overview tab]*

This is our demo survey: 420 anonymous comments from four courses and two semesters. The labels at the top show which data and which model we are using. 48% are positive and 26% negative, and 34 pieces of personal data were removed automatically.

*[click Course report, choose COMP2041 Databases, open recommendation 1, point at the Download PDF report button]*

This is one course's report. The summary is generated automatically, and each recommendation shows the exact comments it is based on. Lecturers can download the whole report as a PDF with this button.

*[click Try a comment; type: Синфхона хеле хунук аст ва проектор кор намекунад.]*

A new Tajik comment: "The classroom is very cold and the projector doesn't work." The system detects Tajik, predicts negative and the topic facilities, and this table shows which words caused the decision.

*[sidebar: select "Real public dataset (English)"]*

The same dashboard also works on the real public data: 1,105 comments from 185 students.

*[click Model evaluation, scroll to the challenge set and the incorrect examples]*

And here are our test results, measured on data the models never saw during training, including the comments they got wrong.

*[back to the slides]*

**Slide 13: Responsible AI by design**

We designed the tool to be responsible. Personal data is removed before any model or API sees it. We report accuracy for each language openly. Uncertain predictions are flagged for a person, and every quote links back to its comment. And most importantly, the tool is for improving courses. It should never be used alone to judge or punish teachers.

*[next slide: each member says one challenge, see below]*

**Slide 15: Thank you**

Thank you for listening. We are happy to answer your questions.

---

## Slide 14: Challenges and what we learned (everyone, about 10 seconds each)

- **Omina:** "Our synthetic data looked good, but it scored only 0.45 on real feedback. I learned that real data is essential."
- **Zulhija:** "Every model failed on sarcasm. I learned that one label per comment is not always enough."
- **Murtuzo:** "Pre-trained models know very little Tajik. For local languages, local data is essential."
- **Fariza:** "Transformers are slow on a normal laptop, so we made the fast classical models the default."

---

## Likely questions and short answers

- **Is the data real?** "Our multilingual comments are synthetic and reviewed by us, because real university data needs permission. We also tested on 1,105 real comments from a public dataset."
- **Why not use only transformers?** "They failed on Tajik, were weaker on real feedback, and are slow on a laptop. Our own models also run fully offline, which is better for privacy."
- **How do you avoid testing on training data?** "Held-out and challenge comments are never used for training. The public data is split 70/30, and identical answers never appear in both parts."
- **What does macro-F1 mean?** "The average F1 score over all classes, so a model cannot score well by always predicting the most common class."
- **Is the LLM required?** "No. Without an API key, the app writes the summary itself from the numbers it calculated."
- **How is the code organised?** "The AI part is the `fa` package: preprocessing, models, lexicon, recommendations and summaries. The dashboard is separate, in `fa/ui`, with one file per tab, and `app.py` only connects them. We have 11 automated tests."
- **What does the confusion matrix show?** "Rows are the true labels and columns are the predicted ones. The diagonal is correct. Most mistakes involve neutral: on the real test, 34 of the 45 errors are neutral comments called positive or negative, or the other way round."
- **What happens with a new university's file?** "Choose 'Upload CSV / Excel', pick the comment column, and the same pipeline runs. No retraining is needed."
