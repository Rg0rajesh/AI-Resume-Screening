import os
import json
import csv
import io
import pdfplumber
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, send_file, Response
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import re

from models import db, Company, Job, Candidate, Resume, CompanyCandidate, ChatbotLog
from nlp_utils import (
    clean_text, extract_email, extract_phone, extract_name,
    extract_skills, extract_experience_years
)
from ats_scorer import calculate_ats_score, generate_score_explanation
from chatbot import parse_chatbot_query
from email_utils import send_shortlist_email, send_rejection_email

app = Flask(__name__)
app.config['SECRET_KEY'] = 'resumeiq-secret-key-2024-burntsienna'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resumeiq.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Company, int(user_id))

def extract_text_from_pdf(file_path):
    """Extract text from PDF using pdfplumber"""
    try:
        text = ''
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ''
                text += page_text + '\n'
        return text
    except Exception as e:
        return f"Error extracting text: {str(e)}"

# ===================== ROUTES =====================

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()  # case-insensitive email
        password = request.form.get('password', '')
        
        if not name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('register.html')
        
        if Company.query.filter(Company.email.ilike(email)).first():
            flash('Email already registered.', 'error')
            return render_template('register.html')
        
        company = Company(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(company)
        db.session.commit()
        flash('Account created! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()  # case-insensitive
        password = request.form.get('password', '')
        
        # ilike for case-insensitive email lookup
        company = Company.query.filter(Company.email.ilike(email)).first()
        
        if company and check_password_hash(company.password, password):
            login_user(company)
            return redirect(url_for('dashboard'))
        
        flash('Invalid email or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('landing'))

@app.route('/dashboard')
@login_required
def dashboard():
    total = CompanyCandidate.query.filter_by(company_id=current_user.id).count()
    shortlisted = CompanyCandidate.query.filter_by(company_id=current_user.id, shortlisted=True).count()
    jobs_count = Job.query.filter_by(company_id=current_user.id).count()
    
    all_scores = [cc.ats_score for cc in CompanyCandidate.query.filter_by(company_id=current_user.id).all()]
    avg_score = round(sum(all_scores) / len(all_scores), 1) if all_scores else 0
    
    recent_candidates = CompanyCandidate.query.filter_by(
        company_id=current_user.id
    ).order_by(CompanyCandidate.created_at.desc()).limit(5).all()
    
    recent_list = []
    for cc in recent_candidates:
        c = db.session.get(Candidate, cc.candidate_id)
        j = db.session.get(Job, cc.job_id)
        recent_list.append({'candidate': c, 'job': j, 'cc': cc})
    
    jobs = Job.query.filter_by(company_id=current_user.id).order_by(Job.created_at.desc()).limit(5).all()
    
    return render_template('dashboard.html',
        total=total, shortlisted=shortlisted,
        jobs_count=jobs_count, avg_score=avg_score,
        recent_list=recent_list, jobs=jobs
    )

@app.route('/jobs')
@login_required
def jobs():
    all_jobs = Job.query.filter_by(company_id=current_user.id).order_by(Job.created_at.desc()).all()
    jobs_data = []
    for j in all_jobs:
        count = CompanyCandidate.query.filter_by(company_id=current_user.id, job_id=j.id).count()
        jobs_data.append({'job': j, 'candidate_count': count})
    return render_template('jobs.html', jobs_data=jobs_data)

@app.route('/jobs/create', methods=['GET', 'POST'])
@login_required
def create_job():
    if request.method == 'POST':
        role = request.form.get('role', '').strip()
        skills = request.form.get('skills', '').strip()
        experience = float(request.form.get('experience', 0) or 0)
        top_n = int(request.form.get('top_n', 10) or 10)
        description = request.form.get('description', '').strip()
        
        if not role or not skills:
            flash('Role and skills are required.', 'error')
            return render_template('create_job.html')
        
        job = Job(
            company_id=current_user.id,
            role=role,
            skills=skills,
            experience_required=experience,
            top_n=top_n,
            description=description
        )
        db.session.add(job)
        db.session.commit()
        flash(f'Job "{role}" created successfully!', 'success')
        return redirect(url_for('upload_resume', job_id=job.id))
    
    return render_template('create_job.html')

@app.route('/jobs/<int:job_id>/upload', methods=['GET', 'POST'])
@login_required
def upload_resume(job_id):
    job = Job.query.filter_by(id=job_id, company_id=current_user.id).first_or_404()
    
    if request.method == 'POST':
        files = request.files.getlist('resumes')
        processed = []
        errors = []
        
        for file in files:
            if not file or not file.filename:
                continue
            
            if not file.filename.lower().endswith('.pdf'):
                errors.append(f'{file.filename}: Only PDF files are supported')
                continue
            
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
            filename = timestamp + filename
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # Extract text
            raw_text = extract_text_from_pdf(file_path)
            
            # Extract data — case-insensitive
            email = extract_email(raw_text)
            phone = extract_phone(raw_text)
            name = extract_name(raw_text)
            
            # Deduplication by email+phone (case-insensitive)
            candidate = None
            if email:
                candidate = Candidate.query.filter(Candidate.email.ilike(email)).first()
            if not candidate and phone:
                candidate = Candidate.query.filter_by(phone=phone).first()
            
            if not candidate:
                candidate = Candidate(name=name, email=email, phone=phone)
                db.session.add(candidate)
                db.session.flush()
            
            # Store resume globally
            resume = Resume(
                candidate_id=candidate.id,
                file_path=filename,
                extracted_text=raw_text
            )
            db.session.add(resume)
            db.session.flush()
            
            # Calculate ATS score
            score_data = calculate_ats_score(
                raw_text, job.skills, job.experience_required, job.description
            )
            
            # Check if already linked to this company/job
            existing = CompanyCandidate.query.filter_by(
                company_id=current_user.id,
                candidate_id=candidate.id,
                job_id=job.id
            ).first()
            
            if not existing:
                cc = CompanyCandidate(
                    company_id=current_user.id,
                    candidate_id=candidate.id,
                    job_id=job.id,
                    resume_id=resume.id,
                    ats_score=score_data['total'],
                    matched_skills=', '.join(score_data['matched_skills']),
                    missing_skills=', '.join(score_data['missing_skills']),
                    experience_years=score_data['experience_years'],
                    shortlisted=score_data['total'] >= 60
                )
                db.session.add(cc)
            
            processed.append({'name': name, 'score': score_data['total']})
            db.session.commit()
        
        return jsonify({'processed': processed, 'errors': errors})
    
    existing_count = CompanyCandidate.query.filter_by(
        company_id=current_user.id, job_id=job_id
    ).count()
    
    return render_template('upload_resume.html', job=job, existing_count=existing_count)

@app.route('/candidates')
@login_required
def candidates():
    job_id = request.args.get('job_id', type=int)
    skill_filter = request.args.get('skill', '').strip().lower()  # case-insensitive
    score_min = request.args.get('score_min', 0, type=float)
    shortlisted_only = request.args.get('shortlisted', '').lower() == 'true'
    sort_by = request.args.get('sort', 'score')
    search = request.args.get('search', '').strip().lower()  # case-insensitive
    
    query = CompanyCandidate.query.filter_by(company_id=current_user.id)
    
    if job_id:
        query = query.filter_by(job_id=job_id)
    if shortlisted_only:
        query = query.filter_by(shortlisted=True)
    if score_min:
        query = query.filter(CompanyCandidate.ats_score >= score_min)
    if sort_by == 'score':
        query = query.order_by(CompanyCandidate.ats_score.desc())
    elif sort_by == 'name':
        query = query.order_by(CompanyCandidate.created_at.desc())
    
    all_cc = query.all()
    
    # Filter by skill and search — case-insensitive
    results = []
    for cc in all_cc:
        c = db.session.get(Candidate, cc.candidate_id)
        j = db.session.get(Job, cc.job_id)
        
        if skill_filter and skill_filter not in (cc.matched_skills or '').lower():
            continue
        if search:
            if (search not in (c.name or '').lower() and 
                search not in (c.email or '').lower() and
                search not in j.role.lower()):
                continue
        
        results.append({'candidate': c, 'job': j, 'cc': cc})
    
    jobs = Job.query.filter_by(company_id=current_user.id).all()
    
    return render_template('candidates.html',
        results=results, jobs=jobs,
        selected_job=job_id, skill_filter=skill_filter,
        score_min=score_min, shortlisted_only=shortlisted_only,
        search=search
    )

@app.route('/candidates/<int:cc_id>')
@login_required
def candidate_detail(cc_id):
    cc = CompanyCandidate.query.filter_by(id=cc_id, company_id=current_user.id).first_or_404()
    candidate = db.session.get(Candidate, cc.candidate_id)
    job = db.session.get(Job, cc.job_id)
    resume = db.session.get(Resume, cc.resume_id) if cc.resume_id else None
    
    score_data = calculate_ats_score(
        resume.extracted_text if resume else '',
        job.skills,
        job.experience_required,
        job.description
    )
    
    explanation = generate_score_explanation(score_data, candidate.name, job.role)
    
    return render_template('candidate_detail.html',
        cc=cc, candidate=candidate, job=job,
        resume=resume, score_data=score_data, explanation=explanation
    )

@app.route('/shortlisted')
@login_required
def shortlisted():
    job_id = request.args.get('job_id', type=int)
    
    query = CompanyCandidate.query.filter_by(
        company_id=current_user.id, shortlisted=True
    ).order_by(CompanyCandidate.ats_score.desc())
    
    if job_id:
        query = query.filter_by(job_id=job_id)
    
    all_cc = query.all()
    results = []
    for cc in all_cc:
        c = db.session.get(Candidate, cc.candidate_id)
        j = db.session.get(Job, cc.job_id)
        results.append({'candidate': c, 'job': j, 'cc': cc})
    
    jobs = Job.query.filter_by(company_id=current_user.id).all()
    
    return render_template('shortlisted.html', results=results, jobs=jobs, selected_job=job_id)

@app.route('/analytics')
@login_required
def analytics():
    all_cc = CompanyCandidate.query.filter_by(company_id=current_user.id).all()
    
    scores = [cc.ats_score for cc in all_cc]
    
    # Score distribution
    dist = {'0-20': 0, '21-40': 0, '41-60': 0, '61-80': 0, '81-100': 0}
    for s in scores:
        if s <= 20: dist['0-20'] += 1
        elif s <= 40: dist['21-40'] += 1
        elif s <= 60: dist['41-60'] += 1
        elif s <= 80: dist['61-80'] += 1
        else: dist['81-100'] += 1
    
    # Skill frequency
    skill_freq = {}
    for cc in all_cc:
        if cc.matched_skills:
            for skill in cc.matched_skills.split(', '):
                skill = skill.strip().lower()  # case-insensitive
                if skill:
                    skill_freq[skill] = skill_freq.get(skill, 0) + 1
    
    top_skills = sorted(skill_freq.items(), key=lambda x: x[1], reverse=True)[:10]
    
    # Per-job stats
    jobs = Job.query.filter_by(company_id=current_user.id).all()
    job_stats = []
    for j in jobs:
        jcc = CompanyCandidate.query.filter_by(company_id=current_user.id, job_id=j.id).all()
        jscores = [cc.ats_score for cc in jcc]
        job_stats.append({
            'role': j.role,
            'total': len(jcc),
            'shortlisted': sum(1 for cc in jcc if cc.shortlisted),
            'avg_score': round(sum(jscores)/len(jscores), 1) if jscores else 0
        })
    
    return render_template('analytics.html',
        total=len(all_cc),
        shortlisted=sum(1 for cc in all_cc if cc.shortlisted),
        avg_score=round(sum(scores)/len(scores), 1) if scores else 0,
        score_distribution=json.dumps(dist),
        top_skills=json.dumps(dict(top_skills)),
        job_stats=job_stats
    )

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        smtp_email = request.form.get('smtp_email', '').strip()
        smtp_password = request.form.get('smtp_password', '').strip()
        
        if name:
            current_user.name = name
            db.session.commit()
        
        if smtp_email:
            session['smtp_email'] = smtp_email
        if smtp_password:
            session['smtp_password'] = smtp_password
        
        flash('Settings saved!', 'success')
    
    return render_template('settings.html')

# ===================== API ENDPOINTS =====================

@app.route('/api/chatbot', methods=['POST'])
@login_required
def chatbot_api():
    data = request.json
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Empty query'})
    
    models = {
        'Company': Company, 'Job': Job,
        'Candidate': Candidate, 'CompanyCandidate': CompanyCandidate,
        'Resume': Resume
    }
    
    response = parse_chatbot_query(query, current_user.id, db, models)
    
    # Log
    log = ChatbotLog(
        company_id=current_user.id,
        query=query,
        response=json.dumps(response)
    )
    db.session.add(log)
    db.session.commit()
    
    return jsonify(response)

@app.route('/api/send-email', methods=['POST'])
@login_required
def send_email_api():
    data = request.json
    cc_id = data.get('cc_id')
    email_type = data.get('type', 'shortlist')
    
    smtp_email = session.get('smtp_email', '')
    smtp_password = session.get('smtp_password', '')
    
    if not smtp_email or not smtp_password:
        return jsonify({'success': False, 'message': 'SMTP not configured. Go to Settings.'})
    
    cc = CompanyCandidate.query.filter_by(id=cc_id, company_id=current_user.id).first()
    if not cc:
        return jsonify({'success': False, 'message': 'Candidate not found.'})
    
    candidate = db.session.get(Candidate, cc.candidate_id)
    job = db.session.get(Job, cc.job_id)
    
    if not candidate.email:
        return jsonify({'success': False, 'message': 'Candidate has no email address.'})
    
    if email_type == 'shortlist':
        success, msg = send_shortlist_email(
            smtp_email, smtp_password,
            candidate.name, candidate.email,
            job.role, current_user.name, cc.ats_score
        )
    else:
        missing = cc.missing_skills.split(', ') if cc.missing_skills else []
        success, msg = send_rejection_email(
            smtp_email, smtp_password,
            candidate.name, candidate.email,
            job.role, current_user.name, missing
        )
    
    if success:
        cc.email_sent = True
        db.session.commit()
    
    return jsonify({'success': success, 'message': msg})

@app.route('/api/bulk-email', methods=['POST'])
@login_required
def bulk_email_api():
    data = request.json
    job_id = data.get('job_id')
    email_type = data.get('type', 'shortlist')
    
    smtp_email = session.get('smtp_email', '')
    smtp_password = session.get('smtp_password', '')
    
    if not smtp_email or not smtp_password:
        return jsonify({'success': False, 'message': 'SMTP not configured.'})
    
    query = CompanyCandidate.query.filter_by(company_id=current_user.id)
    if job_id:
        query = query.filter_by(job_id=job_id)
    if email_type == 'shortlist':
        query = query.filter_by(shortlisted=True)
    
    sent = 0
    failed = 0
    for cc in query.all():
        candidate = db.session.get(Candidate, cc.candidate_id)
        job = db.session.get(Job, cc.job_id)
        if not candidate.email:
            continue
        
        if email_type == 'shortlist':
            success, _ = send_shortlist_email(
                smtp_email, smtp_password,
                candidate.name, candidate.email,
                job.role, current_user.name, cc.ats_score
            )
        else:
            missing = cc.missing_skills.split(', ') if cc.missing_skills else []
            success, _ = send_rejection_email(
                smtp_email, smtp_password,
                candidate.name, candidate.email,
                job.role, current_user.name, missing
            )
        
        if success:
            cc.email_sent = True
            sent += 1
        else:
            failed += 1
    
    db.session.commit()
    return jsonify({'success': True, 'sent': sent, 'failed': failed})

@app.route('/export/candidates')
@login_required
def export_candidates():
    all_cc = CompanyCandidate.query.filter_by(company_id=current_user.id).order_by(
        CompanyCandidate.ats_score.desc()
    ).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Name', 'Email', 'Phone', 'Role', 'ATS Score', 
                     'Matched Skills', 'Missing Skills', 'Experience (yrs)', 'Shortlisted'])
    
    for cc in all_cc:
        c = db.session.get(Candidate, cc.candidate_id)
        j = db.session.get(Job, cc.job_id)
        writer.writerow([
            c.name, c.email or '', c.phone or '',
            j.role, f'{cc.ats_score:.1f}',
            cc.matched_skills, cc.missing_skills,
            cc.experience_years, 'Yes' if cc.shortlisted else 'No'
        ])
    
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment;filename=candidates.csv'}
    )

@app.route('/export/shortlisted')
@login_required
def export_shortlisted():
    all_cc = CompanyCandidate.query.filter_by(
        company_id=current_user.id, shortlisted=True
    ).order_by(CompanyCandidate.ats_score.desc()).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Rank', 'Name', 'Email', 'Phone', 'Role', 'ATS Score', 'Matched Skills'])
    
    for i, cc in enumerate(all_cc, 1):
        c = db.session.get(Candidate, cc.candidate_id)
        j = db.session.get(Job, cc.job_id)
        writer.writerow([i, c.name, c.email or '', c.phone or '', j.role, f'{cc.ats_score:.1f}', cc.matched_skills])
    
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment;filename=shortlisted.csv'}
    )

@app.route('/api/toggle-shortlist/<int:cc_id>', methods=['POST'])
@login_required
def toggle_shortlist(cc_id):
    cc = CompanyCandidate.query.filter_by(id=cc_id, company_id=current_user.id).first_or_404()
    cc.shortlisted = not cc.shortlisted
    db.session.commit()
    return jsonify({'shortlisted': cc.shortlisted})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
