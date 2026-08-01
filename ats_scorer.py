from nlp_utils import (
    extract_skills, extract_experience_years, compute_tfidf_similarity,
    check_resume_structure, compute_readability_score, clean_text
)

def calculate_ats_score(resume_text, job_skills_str, experience_required, job_description=''):
    """
    ATS Scoring:
    - Skill Match (40%)
    - Experience Match (20%)
    - Keyword Similarity (15%)
    - Resume Structure (15%)
    - Readability (10%)
    """
    job_skills = [s.strip() for s in job_skills_str.split(',') if s.strip()]
    
    cleaned_text = clean_text(resume_text)
    
    # 1. Skill Match (40%)
    found_skills, matched_skills, missing_skills = extract_skills(cleaned_text, job_skills)
    if job_skills:
        skill_score = (len(matched_skills) / len(job_skills)) * 100
    else:
        skill_score = len(found_skills) * 5
    skill_score = min(skill_score, 100)
    
    # 2. Experience Match (20%)
    exp_years = extract_experience_years(cleaned_text)
    if experience_required > 0:
        exp_score = min((exp_years / experience_required) * 100, 100)
    else:
        exp_score = 80 if exp_years > 0 else 50
    
    # 3. Keyword Similarity (15%)
    job_text = job_skills_str + ' ' + job_description
    keyword_score = compute_tfidf_similarity(cleaned_text, job_text) * 100
    
    # 4. Resume Structure (15%)
    structure_score, found_sections = check_resume_structure(resume_text)
    
    # 5. Readability (10%)
    readability_score = compute_readability_score(cleaned_text)
    
    # Weighted total
    total = (
        skill_score * 0.40 +
        exp_score * 0.20 +
        keyword_score * 0.15 +
        structure_score * 0.15 +
        readability_score * 0.10
    )
    
    return {
        'total': round(total, 2),
        'skill_score': round(skill_score, 2),
        'exp_score': round(exp_score, 2),
        'keyword_score': round(keyword_score, 2),
        'structure_score': round(structure_score, 2),
        'readability_score': round(readability_score, 2),
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'found_skills': found_skills,
        'experience_years': exp_years,
        'found_sections': found_sections,
    }

def generate_score_explanation(score_data, candidate_name, job_role):
    """Generate human-readable explanation for score"""
    total = score_data['total']
    
    if total >= 80:
        verdict = 'SELECTED - Strong candidate'
        emoji = '✅'
    elif total >= 60:
        verdict = 'SHORTLISTED - Good candidate'
        emoji = '🔶'
    else:
        verdict = 'REJECTED - Below threshold'
        emoji = '❌'
    
    explanation = f"""
**{emoji} {verdict}**

**Candidate:** {candidate_name}
**Role:** {job_role}
**Overall ATS Score:** {total:.1f}%

**Score Breakdown:**
• Skill Match (40%): {score_data['skill_score']:.1f}% 
• Experience Match (20%): {score_data['exp_score']:.1f}%
• Keyword Similarity (15%): {score_data['keyword_score']:.1f}%
• Resume Structure (15%): {score_data['structure_score']:.1f}%
• Readability (10%): {score_data['readability_score']:.1f}%

**Matched Skills:** {', '.join(score_data['matched_skills']) or 'None'}
**Missing Skills:** {', '.join(score_data['missing_skills']) or 'None'}
**Experience:** {score_data['experience_years']} years detected

**Recommendations:**
"""
    
    if score_data['missing_skills']:
        explanation += f"• Candidate should develop: {', '.join(score_data['missing_skills'][:3])}\n"
    if score_data['experience_years'] < 1:
        explanation += "• More professional experience needed\n"
    if score_data['structure_score'] < 75:
        explanation += "• Resume structure needs improvement (add sections: skills, experience, education, projects)\n"
    
    return explanation.strip()
