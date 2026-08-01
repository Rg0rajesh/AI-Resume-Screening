import re
import string
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import nltk

try:
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    STOPWORDS = set(stopwords.words('english'))
    LEMMATIZER = WordNetLemmatizer()
except:
    STOPWORDS = set()
    LEMMATIZER = None

# ----- COMPREHENSIVE SKILLS LIST -----
TECH_SKILLS = [
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'go', 'rust', 'swift',
    'kotlin', 'ruby', 'php', 'scala', 'r', 'matlab', 'perl', 'sql', 'nosql',
    'html', 'css', 'react', 'vue', 'angular', 'node', 'express', 'django', 'flask',
    'spring', 'rails', 'laravel', 'fastapi', 'graphql', 'rest', 'api',
    'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'cassandra',
    'oracle', 'sqlite', 'firebase', 'dynamodb',
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'ansible',
    'jenkins', 'gitlab', 'github', 'ci/cd', 'linux', 'bash', 'shell',
    'machine learning', 'deep learning', 'nlp', 'computer vision', 'ai',
    'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy',
    'spark', 'hadoop', 'kafka', 'airflow', 'tableau', 'power bi',
    'git', 'agile', 'scrum', 'jira', 'confluence', 'microservices',
    'blockchain', 'devops', 'mlops', 'data engineering', 'data science',
    'excel', 'powerpoint', 'word', 'selenium', 'pytest', 'junit',
    'opencv', 'bert', 'gpt', 'transformer', 'llm', 'rag',
    'android', 'ios', 'react native', 'flutter', 'mobile development',
    'network', 'security', 'cybersecurity', 'penetration testing',
    'figma', 'photoshop', 'ui/ux', 'product management', 'leadership'
]

def fix_broken_words(text):
    """Fix spaced-out letters: P y t h o n → python"""
    # Pattern: single chars separated by spaces forming a word
    fixed = re.sub(r'\b([A-Za-z]) (?=[A-Za-z] )', r'\1', text)
    fixed = re.sub(r'\b([A-Za-z]) ([A-Za-z])\b', r'\1\2', fixed)
    return fixed

def clean_text(text):
    """Normalize and clean extracted text"""
    if not text:
        return ''
    # Fix broken words first
    text = fix_broken_words(text)
    # Lowercase — case-insensitive matching
    text = text.lower()
    # Remove special characters but keep spaces and alphanumeric
    text = re.sub(r'[^\w\s\+\#\.\/\-]', ' ', text)
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def tokenize_and_lemmatize(text):
    """Basic tokenization and lemmatization"""
    text = clean_text(text)
    # Simple word tokenization
    tokens = re.findall(r'\b[a-z][a-z0-9\+\#\.\/\-]*\b', text)
    # Remove stopwords
    tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 1]
    # Lemmatize if available
    if LEMMATIZER:
        tokens = [LEMMATIZER.lemmatize(t) for t in tokens]
    return tokens

def extract_email(text):
    """Extract email from text — case-insensitive"""
    pattern = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(0).lower() if match else None

def extract_phone(text):
    """Extract phone number"""
    pattern = r'(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}'
    match = re.search(pattern, text)
    return match.group(0).strip() if match else None

def extract_name(text):
    """Extract name from first few lines"""
    lines = text.strip().split('\n')
    for line in lines[:5]:
        line = line.strip()
        # Skip lines with emails, phones, URLs
        if '@' in line or re.search(r'\d{7,}', line) or 'http' in line.lower():
            continue
        # A name is 2-4 words, mostly alphabetic
        words = line.split()
        if 2 <= len(words) <= 4:
            if all(re.match(r'^[A-Za-z\-\.]+$', w) for w in words):
                return line.title()
    # Fallback: use NER-like approach on first line
    first_line = lines[0].strip() if lines else 'Unknown'
    return first_line[:50] if first_line else 'Unknown Candidate'

def extract_skills(text, job_skills=None):
    """
    Extract skills from text — CASE-INSENSITIVE matching.
    Returns (found_skills, matched_skills, missing_skills)
    """
    text_lower = text.lower()
    
    found = []
    for skill in TECH_SKILLS:
        # Case-insensitive: skill is already lowercase, text_lower is lowercase
        # Use word boundary matching for short skills
        if len(skill) <= 3:
            pattern = r'\b' + re.escape(skill) + r'\b'
        else:
            pattern = re.escape(skill)
        if re.search(pattern, text_lower, re.IGNORECASE):
            found.append(skill)
    
    matched = []
    missing = []
    if job_skills:
        job_skills_lower = [s.strip().lower() for s in job_skills]
        for js in job_skills_lower:
            # Case-insensitive comparison
            if any(js in f.lower() or f.lower() in js for f in found):
                matched.append(js)
            else:
                missing.append(js)
    
    return found, matched, missing

def extract_experience_years(text):
    """Extract years of experience — case-insensitive"""
    text_lower = text.lower()
    
    # Patterns: "5 years", "5+ years", "5 yrs of experience"
    patterns = [
        r'(\d+\.?\d*)\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|exp)',
        r'(\d+\.?\d*)\+?\s*(?:years?|yrs?)\s+(?:in|of|working)',
        r'experience\s+of\s+(\d+\.?\d*)\s*(?:years?|yrs?)',
        r'(\d+)\+\s*(?:years?|yrs?)',
    ]
    
    max_years = 0
    for pattern in patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        for m in matches:
            try:
                val = float(m)
                if 0 < val < 50:
                    max_years = max(max_years, val)
            except:
                pass
    
    return max_years

def compute_tfidf_similarity(resume_text, job_description):
    """Compute cosine similarity using TF-IDF"""
    if not resume_text or not job_description:
        return 0.0
    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english')
        # Case-insensitive: both lowercased
        tfidf_matrix = vectorizer.fit_transform([
            resume_text.lower(), 
            job_description.lower()
        ])
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        return float(similarity)
    except:
        return 0.0

def check_resume_structure(text):
    """Check for key resume sections — case-insensitive"""
    text_lower = text.lower()
    sections = {
        'skills': ['skills', 'technical skills', 'competencies', 'expertise'],
        'education': ['education', 'qualification', 'degree', 'university', 'college'],
        'experience': ['experience', 'work history', 'employment', 'professional experience'],
        'projects': ['projects', 'portfolio', 'work samples', 'achievements'],
    }
    
    score = 0
    found_sections = []
    for section, keywords in sections.items():
        for kw in keywords:
            if kw in text_lower:
                score += 25
                found_sections.append(section)
                break
    
    return min(score, 100), found_sections

def compute_readability_score(text):
    """Simple readability score based on text properties"""
    if not text:
        return 0
    
    words = text.split()
    sentences = re.split(r'[.!?]+', text)
    
    if not words or not sentences:
        return 50
    
    avg_word_length = sum(len(w) for w in words) / len(words)
    avg_sentence_length = len(words) / max(len(sentences), 1)
    
    # Ideal: avg word length 4-7, avg sentence length 10-20
    word_score = max(0, 100 - abs(avg_word_length - 5.5) * 10)
    sent_score = max(0, 100 - abs(avg_sentence_length - 15) * 2)
    
    return (word_score + sent_score) / 2
