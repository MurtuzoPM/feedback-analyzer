# Feedback Analyzer: speaker notes

10-minute presentation and live demo, about 2.5 minutes per person.
Lines in *[brackets]* are actions, not words to say. Speak slowly: about 300 words is 2.5 minutes.

| Order | Speaker | Slides | Time |
|---|---|---|---|
| 1 | Murtuzo Mamadziyoev | 1–4, 9: problem, solution, architecture, recommendations | ~2.5 min |
| 2 | Omina Aynulloeva | 5–6: dataset, topic classification | ~2.5 min |
| 3 | Zulhija Zavurbekova | 7–8: sentiment models, fairness across languages | ~2.5 min |
| 4 | Fariza Mavlododova | 10–11, 13: live demo, responsible AI, closing | ~2.5 min |
| All | everyone | 12: challenges (one each, about 15 seconds) | ~1 min |

**Before class:** Fariza starts the app (`streamlit run app.py`) and leaves the browser open on the Overview tab. The slides run on the same laptop.

---

## 1. Murtuzo Mamadziyoev: introduction and system design

**Slide 1: Title**

Good morning everyone. We are the Feedback Analyzer Group: Zulhija, Omina, Fariza and me, Murtuzo. Our project is the Feedback Analyzer, an AI tool that reads student course feedback in English, Russian and Tajik and turns it into a clear report for lecturers.

*[next slide]*

**Slide 2: Feedback that nobody reads**

Every semester our university asks students to fill in feedback surveys. The numeric ratings are easy to average. But the written comments are the most useful part, and they are hard to use: there are hundreds of them for each course, in three languages, and staff simply do not have time to read them all. So the information about what students liked, what confused them and what should change gets lost.

*[next slide]*

**Slide 3: Four intelligent behaviours**

The assignment asks for at least two intelligent behaviours. Our system has four. First, sentiment analysis: is a comment positive, neutral or negative? Second, topic classification: is it about teaching, materials, workload, assessment or facilities? Third, summarisation: a short summary of each course. And fourth, recommendation: concrete actions based on the most common complaints.

*[next slide]*

**Slide 4: Classical AI + modern ML**

Here is how it works, from left to right. We take the survey export as a CSV or Excel file. First we clean the text and detect the language. Then, very importantly, we remove personal data such as names, e-mails, phone numbers and student IDs, before any model sees the text. Then the sentiment and topic models label every comment. Finally the recommendation engine and the summariser produce the report, and everything is shown in a Streamlit dashboard.

The green boxes are classical, rule-based AI and the blue boxes are machine learning. Combining the two was a key idea of our project. Now Omina will explain our data.

*[hand over to Omina; Murtuzo returns for slide 9]*

**Slide 9: From comments to actions**

*[Murtuzo, after Zulhija]* Thank you, Zulhija. The labels by themselves are not enough; a lecturer wants to know what to do. Our recommendation engine is a small expert system with 25 rules in three languages. Each rule connects a topic and some keywords to an action. For example, if many students complain that slides are uploaded late, it suggests "upload slides 24 hours before class". A rule only fires on negative comments, and the more students mention a problem, the higher its priority. Every recommendation also shows the exact comments it is based on, so nothing is a black box. For the summary, we can work fully offline, or use an LLM such as ChatGPT or Claude to write a more natural summary from our statistics. Now Fariza will show you the live demo.

---

## 2. Omina Aynulloeva: data and topic classification

**Slide 5: Our labelled dataset**

Thank you, Murtuzo. To train and test our models we needed labelled data. We prepared 321 realistic student comments: 120 in English, 105 in Russian and 96 in Tajik. Each comment has two labels, a sentiment and a topic. As you can see on the chart, the dataset is balanced: every language has about the same number of positive, neutral and negative comments, and all five topics are equally represented.

We did not use real student data, to protect privacy.

To test the models honestly, we also wrote 45 extra comments, 15 per language, in a different, more informal style, like real students write. The models never saw these during training. This is our held-out test set, and all the results we show you come from it.

The hardest part of labelling was the neutral class. For example, "the lecturer speaks fast, it would help to slow down" is a suggestion, not really a complaint, so we labelled it neutral.

*[next slide]*

**Slide 6: Topics: trained vs zero-shot**

For topic classification we compared two approaches. The first is classical machine learning: we turn each comment into TF-IDF features, using both words and parts of words, and train a logistic regression classifier on our labels. Using parts of words is important for Russian and Tajik, because one word can have many different endings.

The second approach is zero-shot classification with a multilingual transformer called mDeBERTa. Zero-shot means it was never trained on our data; we only give it the names of the topics.

On the test set, our trained model reached 0.82 macro-F1, and the zero-shot model reached 0.76. A model that always guesses the same topic gets only 0.07. So training on our own labels was best. But zero-shot is still useful: if the department wants a new topic, it works without any new labelling. Now Zulhija will talk about sentiment.

---

## 3. Zulhija Zavurbekova: sentiment analysis and fairness

**Slide 7: Sentiment: knowledge helps**

Thank you, Omina. Sentiment was our most difficult task. Our first model used only TF-IDF features, like the topic model, and it reached just 0.65 macro-F1 on the test set. The reason is the small dataset: with 321 comments, it is hard for a model to learn that words like "not", "нет" or "намекунад" make a sentence negative.

So we added expert knowledge. We built a sentiment lexicon: lists of positive words, negative words and suggestion words in all three languages. We count these words in every comment and give the counts to the model as extra features. This raised the score from 0.65 to 0.75. This is a good example of combining classical AI with machine learning.

We also tested XLM-RoBERTa, a large pre-trained multilingual transformer from Hugging Face. It reached 0.68. Our best result, 0.80, came from a hybrid that averages our model and the transformer.

*[next slide]*

**Slide 8: Fair across languages?**

But the average score hides an important problem. This chart shows the results for each language. In English and Russian all models do well, above 0.77. In Tajik, the transformer scores only 0.17, which is no better than guessing. Tajik is a low-resource language: big models are trained mostly on English and Russian text. Our own model, trained on our Tajik comments, reaches 0.65.

So local data matters for local languages. Because of this, we report every language separately, and the app flags low-confidence predictions for a person to check. Our test set is small, only 15 comments per language, so these numbers are rough estimates. Now back to Murtuzo.

---

## 4. Fariza Mavlododova: live demo, responsible AI and closing

**Slide 10: Live demo**

Thank you, Murtuzo. Now let me show you the application running live.

*[switch to the browser, Overview tab]*

This is the dashboard with our demo survey: 420 anonymous comments from four courses and two semesters. At the top you can see 47% positive and 25% negative comments, and 34 pieces of personal data that were removed automatically. The charts show what students talk about, sentiment by course, and the trend between semesters.

*[click Course report, choose COMP2041 Databases]*

This is the report for one course. The summary is generated automatically. Here the main problem is teaching quality. *[open recommendation 1]* The system suggests publishing fixed office hours, and here are the exact comments behind it. Lecturers can download all of this as a PDF.

*[click Try a comment; type: Синфхона хеле хунук аст ва проектор кор намекунад.]*

Now a new Tajik comment: "The classroom is very cold and the projector doesn't work." The system detects Tajik, predicts negative, and the topic is facilities. This table shows which words caused the decision.

*[back to the slides]*

**Slide 11: Responsible AI by design**

We designed the tool to be responsible. Anonymity comes first: personal data is removed before any model or API sees it. We report accuracy for each language openly. A human stays in the loop: uncertain predictions are flagged, and every quote links back to the original comment. And most importantly, this tool is for improving courses. It should never be used alone to judge or punish teachers.

*[next slide: each member says one challenge, see below]*

**Slide 13: Thank you**

Thank you for listening. We are happy to answer your questions.

---

## Slide 12: Challenges and what we learned (everyone, about 15 seconds each)

- **Omina:** "My challenge was labelling consistently, especially deciding what is neutral. I learned that clear labelling rules matter as much as the model."
- **Zulhija:** "With only 321 examples, sentiment was weak at first. I learned that adding expert knowledge, our lexicon, can help more than changing the model."
- **Murtuzo:** "Pre-trained models know very little Tajik. I learned that for local languages, local data is essential."
- **Fariza:** "Transformers are slow on a normal laptop, so we made the fast classical models the default. I learned to design for the computer people really have."

---

## Likely questions and short answers

- **Why not use only transformers?** "They were weak on Tajik, slow on a laptop, and our hybrid was more accurate. Our own models also run fully offline, which is better for privacy."
- **Is the data real?** "No. We wrote realistic comments to protect student privacy. The app can analyse a real survey export: you just upload the CSV or Excel file."
- **How do you know the results are reliable?** "We tested on 45 comments the models never saw, reported each language separately, and compared against a simple baseline. The test set is small, so we treat the numbers as estimates."
- **What does macro-F1 mean?** "It is the average F1 score over all classes, so a model cannot get a high score by only predicting the most common class."
- **Is the LLM required?** "No, it is optional. Without an API key, the app writes the summary offline."
