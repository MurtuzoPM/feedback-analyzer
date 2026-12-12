# Live demo script (about 2.5 minutes)

**Before class:** open a terminal in the project folder, activate the virtual environment and run
`streamlit run app.py`. Open http://localhost:8501 and leave it open on the Overview tab. Keep the
classical models selected (they are instant). Transformer models are slow on a laptop CPU.

| Step | Do | Say |
|---|---|---|
| 1 | **Overview** tab | "420 anonymous comments from 4 courses in 3 languages. 34 pieces of personal data were removed automatically. The charts show topics and sentiment by course and semester." |
| 2 | **Course report** → choose *COMP2041 Databases* | "The summary is generated automatically. Teaching quality is the main problem here." |
| 3 | Open recommendation 1 | "Our expert system suggests a concrete action and shows the exact comments it is based on, so nothing is a black box." |
| 4 | Click **Download PDF report** | "Department heads get a short PDF report." |
| 5 | **Try a comment** → type live, e.g. `Синфхона хеле хунук аст ва проектор кор намекунад.` ("The classroom is very cold and the projector doesn't work.") | "Tajik is detected, the comment is negative, the topic is facilities, and this table shows which words caused it. A recommendation rule fires for the projector." |
| 6 | Type `Dr. Karimov is great, email me at a@b.com` | "Names and e-mails are removed before anything is analysed." |
| 7 | Sidebar → **Real public dataset (English)** | "The same dashboard on real data: 1,105 comments from 185 students at a university in India." |
| 8 | **Model evaluation** tab | "We tested on comments the model never saw, including real feedback, and report each language separately. Here are the mistakes it still makes." |

**Backup:** if the laptop or the network fails, use the screenshots in `docs/screenshots/` (also on slides 9 and 10).
