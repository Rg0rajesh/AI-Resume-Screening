#!/usr/bin/env python3
"""
ResumeIQ — Fast Setup & Run
Just run: python start.py
"""
import subprocess, sys, os

def install():
    pkgs = [
        "flask", "flask-sqlalchemy", "flask-login",
        "flask-bcrypt", "pdfplumber", "scikit-learn",
        "nltk", "pandas", "numpy", "werkzeug"
    ]
    print("Installing packages (first time only)...")
    subprocess.check_call([
        sys.executable, "-m", "pip", "install", "--quiet", *pkgs
    ])
    print("Packages ready\n")

def download_nltk():
    import nltk, os
    data_dir = os.path.expanduser("~/nltk_data")
    needed = ["stopwords", "wordnet", "punkt"]
    missing = [d for d in needed
               if not os.path.exists(os.path.join(data_dir, "corpora", d))
               and not os.path.exists(os.path.join(data_dir, "tokenizers", d))]
    if missing:
        print("Downloading NLTK data (once only)...")
        for d in missing:
            nltk.download(d, quiet=True)

def seed_demo(app, db):
    from models import Company, Job, Candidate, Resume, CompanyCandidate
    from werkzeug.security import generate_password_hash
    from ats_scorer import calculate_ats_score

    with app.app_context():
        db.create_all()
        if Company.query.filter_by(email="demo@resumeiq.com").first():
            return

        print("Seeding demo data...")
        c = Company(name="TechHire Solutions",
                    email="demo@resumeiq.com",
                    password=generate_password_hash("demo123"))
        db.session.add(c)
        db.session.flush()

        j1 = Job(company_id=c.id, role="Senior Data Scientist",
                 skills="Python, Machine Learning, TensorFlow, SQL, pandas, numpy",
                 experience_required=3, top_n=5,
                 description="AI/ML role for data science team")
        j2 = Job(company_id=c.id, role="Python Backend Developer",
                 skills="Python, Django, Flask, REST API, SQL, Docker",
                 experience_required=2, top_n=10)
        db.session.add_all([j1, j2])
        db.session.flush()

        demo = [
            ("Priya Sharma",  "priya@email.com",  "+91-9876543210",
             "Priya Sharma\nSKILLS\nPython Machine Learning TensorFlow Keras pandas numpy scikit-learn SQL PostgreSQL Docker AWS\nEXPERIENCE\nData Scientist Google 4 years\nEDUCATION\nM.Tech IIT Bombay\nPROJECTS\nDeep Learning NLP"),
            ("Rahul Verma",   "rahul@email.com",  "+91-9123456789",
             "Rahul Verma\nSKILLS\nPython Flask Django REST API SQL MongoDB Redis\nEXPERIENCE\nBackend Developer 2 years Infosys\nEDUCATION\nB.Tech CS\nPROJECTS\nREST APIs e-commerce"),
            ("Anjali Singh",  "anjali@email.com", "+91-9234567890",
             "Anjali Singh\nSKILLS\nPython pandas SQL Excel data analysis\nEXPERIENCE\n1 year junior analyst\nEDUCATION\nBCA graduate"),
            ("Karthik Nair",  "karthik@email.com","+91-9345678901",
             "Karthik Nair\nSKILLS\nPython Machine Learning scikit-learn pandas numpy SQL TensorFlow PyTorch Docker Kubernetes AWS\nEXPERIENCE\nSenior ML Engineer 6 years Amazon\nEDUCATION\nMS Data Science Stanford\nPROJECTS\nML pipelines"),
            ("Meera Patel",   "meera@email.com",  "+91-9456789012",
             "Meera Patel\nSKILLS\nPython Flask SQL PostgreSQL REST API Git\nEXPERIENCE\n2 years Python developer\nEDUCATION\nB.Tech IT\nPROJECTS\nMicroservices"),
        ]

        for name, email, phone, text in demo:
            cand = Candidate(name=name, email=email, phone=phone)
            db.session.add(cand); db.session.flush()
            res = Resume(candidate_id=cand.id,
                         file_path=f"demo_{cand.id}.pdf",
                         extracted_text=text)
            db.session.add(res); db.session.flush()
            score = calculate_ats_score(text, j1.skills,
                                        j1.experience_required, j1.description)
            cc = CompanyCandidate(
                company_id=c.id, candidate_id=cand.id,
                job_id=j1.id, resume_id=res.id,
                ats_score=score["total"],
                matched_skills=", ".join(score["matched_skills"]),
                missing_skills=", ".join(score["missing_skills"]),
                experience_years=score["experience_years"],
                shortlisted=score["total"] >= 60
            )
            db.session.add(cc)

        db.session.commit()
        print("Demo data ready\n")

if __name__ == "__main__":
    # Step 1 — install packages
    pkgs = [
        "flask", "flask-sqlalchemy", "flask-login",
        "flask-bcrypt", "pdfplumber", "scikit-learn",
        "nltk", "pandas", "numpy", "werkzeug"
    ]
    missing_pkgs = []
    for p in pkgs:
        try:
            __import__(p.replace("-", "_"))
        except ImportError:
            missing_pkgs.append(p)
    
    if missing_pkgs:
        install()

    # Step 2 — NLTK data (non-blocking if offline)
    try:
        download_nltk()
    except Exception:
        pass

    # Step 3 — seed DB
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    from app import app, db
    seed_demo(app, db)

    # Step 4 — run
    print("=" * 45)
    print("  ResumeIQ is running!")
    print("  http://127.0.0.1:5000")
    print()
    print("  demo@resumeiq.com")
    print("  demo123")
    print("=" * 45)
    print("  Press Ctrl+C to stop\n")

    app.run(debug=False, port=5000, use_reloader=False)
