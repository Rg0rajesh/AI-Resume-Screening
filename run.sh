#!/bin/bash
# ResumeIQ — Quick Setup Script
echo "🚀 Setting up ResumeIQ..."

# Install dependencies
pip install flask flask-sqlalchemy flask-login flask-bcrypt pdfplumber scikit-learn nltk pandas numpy werkzeug python-dotenv --break-system-packages -q

# Download NLTK data
python3 -c "import nltk; nltk.download('stopwords',quiet=True); nltk.download('wordnet',quiet=True); nltk.download('punkt',quiet=True)"

# Initialize DB and seed demo data
python3 -c "
from app import app, db
from models import Company, Job, Candidate, Resume, CompanyCandidate
from werkzeug.security import generate_password_hash
from ats_scorer import calculate_ats_score
with app.app_context():
    db.create_all()
    if not Company.query.filter_by(email='demo@techhire.com').first():
        c = Company(name='TechHire Solutions', email='demo@techhire.com', password=generate_password_hash('demo123'))
        db.session.add(c)
        db.session.commit()
        print('Demo account created: demo@techhire.com / demo123')
    else:
        print('Demo account already exists')
"

echo ""
echo "✅ ResumeIQ is ready!"
echo ""
echo "📋 Demo Login:"
echo "   Email:    demo@techhire.com"
echo "   Password: demo123"
echo ""
echo "🌐 Starting server on http://localhost:5000"
echo ""
python3 app.py
