# Resume verification report

Primary source: `Denilson_Pinto_Resume_Real.pdf` (one page). Its text is stored in
[`data/resume_extract.txt`](../data/resume_extract.txt) with the phone number removed, and
`scripts/validate_assets.py` checks every skill, organisation, role, degree, year, certification and
the summary in [`data/portfolio.json`](../data/portfolio.json) against that text on every run.

Secondary sources: the previous live README (commit `822db72`), and the public code of each repository
(cloned and read during this build in a sandbox with read-only access; commit dates run from 2026-06-07 to 2026-09-11).

Rule applied everywhere: **the resume wins for professional facts; anything not on the resume is either
left out or shown with its source stated.** No skill, role, certification, achievement or metric was invented.

## 1. What the resume says

| Item | Resume text |
| :--- | :--- |
| Name | DENILSON PINTO B |
| Title line | AI Engineer — Machine Learning — LLM Engineer — Generative AI |
| Summary | AI Data Science undergraduate (Final Year, 2027) with experience building AI applications using Python, NLP, ML and Generative AI. |
| Skills (14) | Python, SQL, Machine Learning, NLP, Generative AI, LLMs, Pandas, NumPy, Streamlit, NLTK, Git, GitHub, Gemini API, Power BI |
| Experience | CodeOrbit, AI Intern, 2026 (Artificial Intelligence & Data Science) · Cognifyz Technologies, Software Development Intern, 2026, Remote · SaiKet Systems, Data Science Intern, 2026, Remote |
| Projects | Smart AI Resume Analyzer, AI Cyber Detective, AI Smart Interview Guide (all 2026) |
| Education | B.Tech Artificial Intelligence & Data Science, CSI College of Engineering, Ketti, 2024–2027 · Diploma in Computer Engineering, 2021–2024, 80% |
| Certifications | Prompt Engineering Certification · Cloud Computing Internship Certificate · CodeOrbit Internship in Artificial Intelligence & Data Science · Cognifyz Technologies Internship in Software Development · SaiKet Systems Internship in Data Science |
| Contact | email, LinkedIn and GitHub link annotations on the PDF; a phone number |
| Not on the resume | achievements section, responsibilities for any internship, project metrics, deep learning, computer vision, databases other than SQL, cloud or deployment tools, FlashDrop |

## 2. Discrepancies between the resume and the previous README, and how each was resolved

| # | Topic | Previous README | Resume | Resolution in the new README |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Title | "AI Engineer \| LLM Engineer" | AI Engineer — Machine Learning — LLM Engineer — Generative AI | Uses the resume line. |
| 2 | Skills | About 45 technologies: TensorFlow, PyTorch, scikit-learn, OpenCV, Keras, Dart, JavaScript, HTML, CSS, Flutter, Node.js, Express, Android Studio, MongoDB, MySQL, Firebase, SQLite, Matplotlib, Excel, VS Code, Jupyter, Linux, Swagger | 14 skills | The skills section shows **only the 14 resume skills**. Technologies that appear in the public repositories but not on the resume are shown on a separate, labelled line ("Also used in my project repositories"). The rest are not shown. |
| 3 | Skills on the resume but not in the old README | Gemini API, NLTK, Power BI | Listed | Added. No public repository uses NLTK or Power BI, so nothing on GitHub demonstrates them; they appear because the resume lists them. |
| 4 | "Areas of interest" | Deep Learning, Computer Vision, RAG, AI Agents | Not listed | Dropped from the skills section. Computer vision appears only as the domain of the AI Vision Pro repository. |
| 5 | Projects | Six projects plus FlashDrop | Three projects | All six kept because each has a public repository that was checked. Cards say whether the project is on the resume. AI Vision Pro, CodeOrbit Rule-Based Chatbot and TechNova 2K26 are **not on the resume**. |
| 6 | FlashDrop | Featured, "currently under development" | Not on the resume | Kept as the featured final-year project because the owner's brief and the previous README say so. Marked "In development"; every module is PLANNED unless the README config block says otherwise. |
| 7 | Experience wording | "Artificial Intelligence Intern" | "AI Intern" | Uses the resume wording. Modes (Remote) and field come from the resume. No responsibilities are claimed because the resume lists none. |
| 8 | Education | No marks, "CSI College of Engineering" | 80% for the diploma, "Ketti" | Added the 80% and "Ketti". The diploma institution is not stated on the resume and is shown as "—". |
| 9 | Certifications | Section missing | Five items | Added exactly as listed. Issuers for the first two are not stated on the resume and the table says so. |
| 10 | LinkedIn URL | `linkedin.com/in/b-denilsonpinto` | `https://www.linkedin.com/in/b-denilsonpinto` | Same profile; uses the resume form. |
| 11 | Phone | Not shown | On the resume | **Not published** in the public README (privacy). The validator fails the build if the number appears in the README. |
| 12 | "Open to opportunities", "currently pursuing", "developing FlashDrop" | In the About list | Not stated | Kept because they are the owner's own wording; they are not resume facts. |
| 13 | Achievements | None | None | None shown. |

## 3. Resume wording versus what the code does

These are the cases where the resume describes a project more strongly than the public repository supports.
The README cards follow the **code**. Consider adjusting either the resume line or the repository.

| Project | Resume line | What the repository does | Evidence |
| :--- | :--- | :--- | :--- |
| Smart AI Resume Analyzer Pro | "ATS Resume Analyzer using NLP and Gemini API" | Rule-based scoring with regular expressions and keyword lists. No Gemini call and no NLP library. `pandas` is listed in `requirements.txt` but never imported. | `requirements.txt` (streamlit, PyPDF2, numpy, matplotlib, reportlab, pandas); only `import re` in `skills.py`; no `gemini`, `genai`, `nltk`, `spacy` or `sklearn` anywhere. |
| AI Cyber Detective | "Phishing URL Detection and Scam Classification" | Classifies pasted **message text** into scam categories (phishing, fake job, OTP theft, investment, lottery, tech support) and asks Gemini to explain the result. No URL parsing or URL feature extraction. | No `urlparse`, URL handling or `http` strings in any `.py` file; uses `google-genai`. |
| AI Smart Interview Guide | "AI Interview Platform with Speech Recognition" | Matches: browser speech-to-text (`streamlit-mic-recorder`), text-to-speech (`edge-tts`), Gemini evaluation, Plotly charts. | Imports in `app.py`, `voice_engine.py`, `interview_engine.py`. |

## 4. Repository facts used for the project cards

| Repository | Stack shown | Source of the stack | Demo |
| :--- | :--- | :--- | :--- |
| Smart-AI-Resume-Analyzer-Pro | Python, Streamlit, PyPDF2, NumPy, Matplotlib, ReportLab | requirements and imports | streamlit.app link carried over from the old README |
| AI-Cyber-Detective | Python, Streamlit, Gemini API, Matplotlib, ReportLab | requirements (`google-genai`), engine code | streamlit.app link carried over |
| AI-Smart-Interview-Guide | Python, Streamlit, Gemini API, edge-tts, Plotly, ReportLab | requirements and imports | none |
| AI-Vision-Pro | Python, TensorFlow, MobileNetV2, Streamlit, NumPy, Pillow | requirements, `app.py` (top-3 ImageNet predictions) | none |
| CodeOrbit-Rule-Based-Chatbot | Python, Streamlit | requirements, `app.py` | none |
| iste.csice.edu.in | HTML, CSS, JavaScript, GitHub Pages | file listing | https://thedenilsonpinto.github.io/iste.csice.edu.in/ |

No card states a score, accuracy, user count or speed, because none of those is documented.

## 5. How the categories were made

The resume lists skills as one flat line. The five headings on the README (Programming Languages; AI, ML and LLMs;
Data Science; Application Development; Developer Tools) are **my grouping** of those 14 items. The items themselves are verbatim.
Categories suggested in the brief that the resume does not support (Deep Learning, Computer Vision, Databases,
Cloud and Deployment) are intentionally absent.

## 6. Character and civilian experience

The soldier is a fictional, Indian Army-inspired avatar built from the owner's supplied illustration. The README says
so explicitly, and the three internships are described as civilian internships. Nothing in the repository claims military service.

## 7. Open questions for the owner

1. Smart AI Resume Analyzer Pro and AI Cyber Detective: update the resume wording, or add the missing capability to the repository?
2. Issuers of the Prompt Engineering and Cloud Computing certificates are not on the resume. Adding them would complete the table.
3. Diploma institution is not on the resume.
4. Are AI Vision Pro, the Chatbot and TechNova 2K26 worth adding to the resume?
5. Should the planned FlashDrop modules be marked IN PROGRESS or COMPLETED? Edit `FLASHDROP_IN_PROGRESS` / `FLASHDROP_BUILT` in the README config block.
