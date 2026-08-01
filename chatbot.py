import re
import json
from nlp_utils import TECH_SKILLS

def parse_chatbot_query(query, company_id, db, models):
    """
    Advanced chatbot parser — understands natural language commands.
    Case-insensitive matching throughout.
    """
    q = query.strip().lower()  # Case-insensitive
    
    Company = models['Company']
    Job = models['Job']
    Candidate = models['Candidate']
    CompanyCandidate = models['CompanyCandidate']
    Resume = models['Resume']
    
    # ---- SHOW TOP CANDIDATES ----
    top_match = re.search(r'(?:top|best|show)\s*(\d+)?\s*candidates?(?:\s+for\s+(.+))?', q)
    if top_match or re.search(r'show.*candidates?|list.*candidates?|all candidates?', q):
        n = 5
        role_filter = None
        if top_match:
            n = int(top_match.group(1)) if top_match.group(1) else 5
            role_filter = top_match.group(2)
        
        query_obj = CompanyCandidate.query.filter_by(company_id=company_id)
        if role_filter:
            # Case-insensitive role filter
            jobs = Job.query.filter(
                Job.company_id == company_id,
                Job.role.ilike(f'%{role_filter}%')
            ).all()
            if jobs:
                job_ids = [j.id for j in jobs]
                query_obj = query_obj.filter(CompanyCandidate.job_id.in_(job_ids))
        
        results = query_obj.order_by(CompanyCandidate.ats_score.desc()).limit(n).all()
        
        if not results:
            return {"type": "text", "content": "No candidates found for your query."}
        
        candidates_data = []
        for cc in results:
            c = db.session.get(Candidate, cc.candidate_id)
            j = db.session.get(Job, cc.job_id)
            candidates_data.append({
                'name': c.name,
                'email': c.email or 'N/A',
                'role': j.role,
                'score': cc.ats_score,
                'matched_skills': cc.matched_skills,
                'shortlisted': cc.shortlisted,
                'id': cc.id,
                'candidate_id': c.id
            })
        
        return {"type": "candidates_table", "content": candidates_data, "title": f"Top {n} Candidates"}
    
    # ---- FILTER BY SKILLS ----
    skill_match = re.search(r'(?:filter|find|show).*(?:with|having|skilled in)\s+(.+)', q)
    if skill_match:
        skills_query = skill_match.group(1)
        # Extract skill names — case-insensitive
        skill_names = [s.strip() for s in re.split(r'\band\b|,', skills_query)]
        
        all_cc = CompanyCandidate.query.filter_by(company_id=company_id).all()
        matching = []
        for cc in all_cc:
            matched = cc.matched_skills.lower() if cc.matched_skills else ''
            resume_text = ''
            if cc.resume:
                resume_text = cc.resume.extracted_text.lower()
            
            skill_found = all(
                s.lower() in matched or s.lower() in resume_text
                for s in skill_names if s
            )
            if skill_found:
                c = db.session.get(Candidate, cc.candidate_id)
                j = db.session.get(Job, cc.job_id)
                matching.append({
                    'name': c.name,
                    'email': c.email or 'N/A',
                    'role': j.role,
                    'score': cc.ats_score,
                    'matched_skills': cc.matched_skills,
                    'shortlisted': cc.shortlisted,
                    'id': cc.id,
                    'candidate_id': c.id
                })
        
        if not matching:
            return {"type": "text", "content": f"No candidates found with skills: {', '.join(skill_names)}"}
        return {"type": "candidates_table", "content": matching, "title": f"Candidates with {', '.join(skill_names)}"}
    
    # ---- SCORE FILTER ----
    score_match = re.search(r'(?:above|over|greater than|>=?)\s*(\d+)%?\s*(?:score)?', q)
    if score_match:
        threshold = float(score_match.group(1))
        results = CompanyCandidate.query.filter(
            CompanyCandidate.company_id == company_id,
            CompanyCandidate.ats_score >= threshold
        ).order_by(CompanyCandidate.ats_score.desc()).all()
        
        candidates_data = []
        for cc in results:
            c = db.session.get(Candidate, cc.candidate_id)
            j = db.session.get(Job, cc.job_id)
            candidates_data.append({
                'name': c.name, 'email': c.email or 'N/A',
                'role': j.role, 'score': cc.ats_score,
                'matched_skills': cc.matched_skills,
                'shortlisted': cc.shortlisted,
                'id': cc.id, 'candidate_id': c.id
            })
        
        return {"type": "candidates_table", "content": candidates_data, "title": f"Candidates Above {threshold}%"}
    
    # ---- WHY REJECTED / SELECTED ----
    if re.search(r'why.*reject|reason.*reject|not selected', q):
        return {
            "type": "guidance",
            "content": "To see why a candidate was rejected, go to **Candidate Details** page and click 'Score Breakdown'. Key factors:\n• Missing required skills\n• Low ATS score (<60%)\n• Insufficient experience\n• Poor resume structure\n\nUse the filter: *Filter candidates below 60% score* to find rejected candidates."
        }
    
    if re.search(r'why.*select|why.*shortlist|reason.*select', q):
        return {
            "type": "guidance",
            "content": "Selected candidates meet these criteria:\n• ATS Score ≥ 60%\n• Most required skills matched\n• Adequate experience\n• Good resume structure\n\nCheck the Candidate Details page for individual score breakdowns."
        }
    
    # ---- COMPARE CANDIDATES ----
    compare_match = re.search(r'compare.*?(\d+)?\s*candidates?', q)
    if compare_match:
        n = int(compare_match.group(1)) if compare_match.group(1) else 3
        results = CompanyCandidate.query.filter_by(
            company_id=company_id
        ).order_by(CompanyCandidate.ats_score.desc()).limit(n).all()
        
        if not results:
            return {"type": "text", "content": "No candidates to compare."}
        
        comparison = []
        for cc in results:
            c = db.session.get(Candidate, cc.candidate_id)
            j = db.session.get(Job, cc.job_id)
            comparison.append({
                'name': c.name, 'role': j.role, 'score': cc.ats_score,
                'matched_skills': cc.matched_skills or 'N/A',
                'missing_skills': cc.missing_skills or 'None',
                'experience': cc.experience_years,
                'shortlisted': '✅' if cc.shortlisted else '❌'
            })
        
        return {"type": "comparison_table", "content": comparison, "title": f"Comparing Top {n} Candidates"}
    
    # ---- ANALYTICS ----
    if re.search(r'how many|count|total|analytics|stats', q):
        total = CompanyCandidate.query.filter_by(company_id=company_id).count()
        shortlisted = CompanyCandidate.query.filter_by(company_id=company_id, shortlisted=True).count()
        
        scores = [cc.ats_score for cc in CompanyCandidate.query.filter_by(company_id=company_id).all()]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        return {
            "type": "stats",
            "content": {
                "total": total,
                "shortlisted": shortlisted,
                "rejected": total - shortlisted,
                "avg_score": round(avg_score, 1)
            }
        }
    
    # ---- GENERATE INTERVIEW QUESTIONS ----
    iq_match = re.search(r'(?:generate|create|give|show)\s+interview\s+questions?\s+(?:for\s+)?(.+)', q)
    if iq_match:
        role = iq_match.group(1).strip()
        questions = generate_interview_questions(role)
        return {"type": "questions", "content": questions, "title": f"Interview Questions for {role.title()}"}
    
    # ---- SUGGEST SKILLS ----
    skill_suggest = re.search(r'suggest\s+skills?\s+(?:for\s+)?(.+)', q)
    if skill_suggest:
        role = skill_suggest.group(1).strip()
        suggestions = suggest_skills_for_role(role)
        return {"type": "skills_list", "content": suggestions, "title": f"Recommended Skills for {role.title()}"}
    
    # ---- SEND EMAIL ----
    email_match = re.search(r'send\s+(?:mail|email)\s+(?:to\s+)?(?:all\s+)?(shortlisted|rejected|candidates)?', q)
    if email_match and ('send' in q or 'mail' in q):
        target = email_match.group(1) or 'candidates'
        
        if 'shortlist' in target or 'shortlisted' in target:
            return {
                "type": "email_action",
                "content": "Confirm: Send interview invitations to all shortlisted candidates?",
                "action_type": "shortlist"
            }
        elif 'reject' in target or 'rejected' in target:
            return {
                "type": "email_action",
                "content": "Confirm: Send rejection emails to all candidates with score < 60%?",
                "action_type": "rejection"
            }
        else:
            return {
                "type": "action_required",
                "content": "To send emails, please specify who: *'Send email to shortlisted'* or *'Send rejection emails'*. Candidates must have valid email addresses.",
                "action": "email"
            }

    
    # ---- EXPORT ----
    if re.search(r'download|export|csv|excel', q):
        return {
            "type": "action",
            "content": "Export options are available:",
            "actions": [
                {"label": "Export All Candidates (CSV)", "url": "/export/candidates"},
                {"label": "Export Shortlisted (CSV)", "url": "/export/shortlisted"}
            ]
        }
    
    # ---- AVERAGE SCORE ----
    if re.search(r'average.*score|mean.*score|avg.*score', q):
        scores = [cc.ats_score for cc in CompanyCandidate.query.filter_by(company_id=company_id).all()]
        avg = sum(scores) / len(scores) if scores else 0
        return {"type": "text", "content": f"📊 **Average ATS Score:** {avg:.1f}%\n\nBased on {len(scores)} candidate(s) in your system."}
    
    # ---- SHORTLISTED ----
    if re.search(r'shortlist|selected candidates?', q):
        results = CompanyCandidate.query.filter_by(
            company_id=company_id, shortlisted=True
        ).order_by(CompanyCandidate.ats_score.desc()).all()
        
        if not results:
            return {"type": "text", "content": "No shortlisted candidates yet. Candidates with ATS score ≥ 60% are automatically shortlisted."}
        
        data = []
        for cc in results:
            c = db.session.get(Candidate, cc.candidate_id)
            j = db.session.get(Job, cc.job_id)
            data.append({
                'name': c.name, 'email': c.email or 'N/A',
                'role': j.role, 'score': cc.ats_score,
                'matched_skills': cc.matched_skills,
                'shortlisted': True, 'id': cc.id, 'candidate_id': c.id
            })
        
        return {"type": "candidates_table", "content": data, "title": "Shortlisted Candidates"}
    
    # ---- DEFAULT ----
    return {
        "type": "help",
        "content": """**ResumeIQ Assistant — Available Commands:**

🔍 **Search & Filter**
• "Show top 5 candidates"
• "Best candidates for Data Analyst"
• "Filter candidates with Python and SQL"
• "Candidates above 80% score"
• "Show shortlisted candidates"

📧 **Email Actions**
• "Send email to shortlisted candidates"
• "Send rejection emails"

📊 **Analytics**
• "How many candidates applied?"
• "Average ATS score?"
• "Compare top 3 candidates"

🤖 **AI Assistance**
• "Generate interview questions for Data Scientist"
• "Suggest skills for Backend Developer"
• "Why is a candidate rejected?"

📥 **Export**
• "Export candidates CSV"
• "Download shortlisted list"
"""
    }

def generate_interview_questions(role):
    """Generate role-specific interview questions"""
    role_lower = role.lower()
    
    general = [
        "Tell me about yourself and your background.",
        "What are your greatest professional strengths?",
        "Where do you see yourself in 5 years?",
        "Why are you interested in this role?",
        "Describe a challenging situation and how you overcame it.",
    ]
    
    role_specific = {
        'data scientist': [
            "Explain the difference between supervised and unsupervised learning.",
            "How do you handle missing data in a dataset?",
            "What is overfitting and how do you prevent it?",
            "Describe a machine learning project you've worked on end-to-end.",
            "What evaluation metrics do you use for classification problems?",
            "Explain the bias-variance tradeoff.",
            "How do you perform feature engineering?",
        ],
        'python': [
            "Explain Python's GIL and its implications.",
            "What are decorators and how are they used?",
            "Difference between list, tuple, set, and dict?",
            "Explain generators and when to use them.",
            "How does Python's memory management work?",
        ],
        'backend': [
            "Explain RESTful API design principles.",
            "How do you handle database transactions?",
            "What is N+1 query problem and how do you solve it?",
            "Explain microservices vs monolithic architecture.",
            "How do you implement authentication and authorization?",
        ],
        'frontend': [
            "Explain the virtual DOM in React.",
            "What is CSS specificity?",
            "Explain async/await in JavaScript.",
            "How do you optimize web performance?",
            "What is responsive design?",
        ],
        'ml': [
            "Explain gradient descent.",
            "What is the difference between bagging and boosting?",
            "Explain the transformer architecture.",
            "How does backpropagation work?",
            "What is cross-validation?",
        ]
    }
    
    questions = general.copy()
    for key, qs in role_specific.items():
        if key in role_lower:
            questions.extend(qs)
            break
    
    return questions[:10]

def suggest_skills_for_role(role):
    """Suggest skills for a given role — case-insensitive"""
    role_lower = role.lower()
    
    skill_map = {
        'data scientist': ['Python', 'R', 'Machine Learning', 'TensorFlow', 'PyTorch', 
                          'SQL', 'Statistics', 'Pandas', 'NumPy', 'Scikit-learn',
                          'Data Visualization', 'Tableau', 'Deep Learning', 'NLP'],
        'backend': ['Python', 'Java', 'Node.js', 'SQL', 'REST API', 'Docker', 
                   'AWS', 'PostgreSQL', 'Redis', 'Microservices', 'Spring Boot', 'Django'],
        'frontend': ['JavaScript', 'React', 'Vue.js', 'HTML', 'CSS', 'TypeScript',
                    'Webpack', 'Jest', 'Figma', 'UI/UX', 'Next.js', 'Tailwind'],
        'ml engineer': ['Python', 'TensorFlow', 'PyTorch', 'MLOps', 'Docker', 'Kubernetes',
                        'AWS SageMaker', 'Feature Engineering', 'Model Deployment', 'Airflow'],
        'devops': ['Docker', 'Kubernetes', 'Terraform', 'AWS', 'CI/CD', 'Jenkins',
                  'Ansible', 'Linux', 'Bash', 'Monitoring', 'Prometheus', 'Git'],
        'fullstack': ['JavaScript', 'React', 'Node.js', 'Python', 'SQL', 'REST API',
                     'Docker', 'AWS', 'MongoDB', 'TypeScript', 'HTML/CSS'],
    }
    
    for key, skills in skill_map.items():
        if key in role_lower or role_lower in key:
            return skills
    
    # Generic tech skills
    return ['Python', 'SQL', 'Git', 'Problem Solving', 'Communication', 
            'Agile/Scrum', 'Data Analysis', 'Cloud Computing', 'API Development']
