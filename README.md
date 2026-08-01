# ResumeIQ — AI-Powered Resume Screening System

> Premium ATS platform with NLP, semantic matching, AI chatbot, and Burnt Sienna design theme.

---

## 🚀 Quick Start

```bash
cd resumeiq
bash run.sh
# Open: http://localhost:5000
# Demo login: demo@techhire.com / demo123
```

---

## 🔑 Case-Insensitive Matching (Key Feature)

All skill and text matching is **fully case-insensitive**:

| Resume text | Job Requirement | Match? |
|---|---|---|
| `PYTHON` | `python` | ✅ Yes |
| `Machine Learning` | `machine learning` | ✅ Yes |
| `TENSORFLOW` | `TensorFlow` | ✅ Yes |
| `sql` | `SQL` | ✅ Yes |
| `User@GMAIL.COM` | email extract | ✅ → `user@gmail.com` |

**How it works:**
- `clean_text()` lowercases all text before matching
- `extract_skills()` uses `re.IGNORECASE` flag
- Email/phone extracted with case-insensitive regex  
- Login email stored and queried with `.ilike()` (case-insensitive SQL)
- Search and filters use `.lower()` and `.ilike()`

---

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, Vanilla JS |
| Backend | Python 3 + Flask |
| Database | SQLite + Flask-SQLAlchemy |
| NLP | NLTK, scikit-learn TF-IDF |
| PDF | pdfplumber |
| Auth | Flask-Login + bcrypt |
| Email | SMTP via Gmail App Password |

---

## 📁 Project Structure

```
resumeiq/
├── app.py              # Flask app + all routes
├── models.py           # SQLAlchemy DB models
├── nlp_utils.py        # NLP: clean, extract, match (case-insensitive)
├── ats_scorer.py       # 5-factor ATS scoring engine
├── chatbot.py          # NL chatbot command parser
├── email_utils.py      # Gmail SMTP email sending
├── static/
│   ├── css/style.css   # Full Burnt Sienna premium CSS
│   ├── js/main.js      # Chatbot UI + helpers
│   └── uploads/        # Uploaded PDF storage
└── templates/
    ├── base.html        # Sidebar + chatbot layout
    ├── landing.html     # Public landing page
    ├── login.html       # Auth
    ├── register.html    # Auth
    ├── dashboard.html   # Main dashboard
    ├── jobs.html        # Job listings
    ├── create_job.html  # Create job form
    ├── upload_resume.html  # Drag-drop upload
    ├── candidates.html  # Candidate list + filters
    ├── candidate_detail.html  # Score breakdown
    ├── shortlisted.html # Shortlisted table
    ├── analytics.html   # Charts + stats
    └── settings.html    # SMTP config
```

---

## 🎯 ATS Scoring Formula

```
Total = Skill Match × 0.40
      + Experience Match × 0.20
      + Keyword Similarity × 0.15
      + Resume Structure × 0.15
      + Readability × 0.10
```

Auto-shortlist threshold: **≥ 60%**

---

## 🤖 Chatbot Commands

```
"Show top 5 candidates"
"Best candidates for Data Analyst"
"Filter candidates with Python and SQL"
"Candidates above 80% score"
"Show shortlisted candidates"
"Compare top 3 candidates"
"How many candidates applied?"
"Average ATS score?"
"Generate interview questions for Data Scientist"
"Suggest skills for Backend Developer"
"Send email to shortlisted candidates"
"Export candidates CSV"
```

---

## 📧 Gmail SMTP Setup

1. Enable 2FA on your Google account
2. Go to: Google Account → Security → App Passwords
3. Generate a 16-character app password
4. Enter in **Settings** page (session-stored only)

---

## 🎨 Design Theme

```css
--primary:    #E97451  /* Burnt Sienna */
--dark-bg:    #1A1A1A
--cream:      #FDF6F0
--gold:       #D4A373
--muted-brown:#6B4F4F
```

Fonts: **DM Serif Display** (headings) + **Poppins** (body)

---

## 📊 Database Schema

```sql
companies(id, name, email, password)
jobs(id, company_id, role, skills, experience_required, top_n)
candidates(id, name, email, phone)          -- global, deduplicated
resumes(id, candidate_id, file_path, extracted_text)
company_candidates(id, company_id, candidate_id, job_id, ats_score, 
                   matched_skills, missing_skills, experience_years, shortlisted)
chatbot_logs(id, company_id, query, response)
```
