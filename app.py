from flask import Flask, render_template, request
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import re
import fitz  # PyMuPDF

app = Flask(__name__)

# ── helpers ────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(file):
    doc = fitz.open(stream=file.read(), filetype="pdf")
    return "\n".join(page.get_text() for page in doc)

def calculate_similarity(resume, job_desc):
    tfidf = TfidfVectorizer(stop_words="english")
    matrix = tfidf.fit_transform([resume, job_desc])
    score = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
    return round(score * 100, 2)

def get_missing_keywords(resume, job_desc):
    resume_words = set(re.findall(r'\b[a-zA-Z]{3,}\b', resume.lower()))
    job_words    = set(re.findall(r'\b[a-zA-Z]{3,}\b', job_desc.lower()))
    stopwords = {"and","the","for","with","that","this","are","you","your",
                 "our","have","from","will","has","can","all","its","was","not"}
    missing = (job_words - resume_words) - stopwords
    return sorted(missing)[:15]

def detect_sections(resume):
    text = resume.lower()
    sections = {
        "Skills":     any(k in text for k in ["skills","technologies","tools","tech stack"]),
        "Experience": any(k in text for k in ["experience","internship","worked","employment"]),
        "Education":  any(k in text for k in ["education","degree","university","college","b.tech","b.e"]),
        "Projects":   any(k in text for k in ["project","built","developed","created","implemented"]),
        "Certifications": any(k in text for k in ["certificate","certification","certified","course"]),
    }
    return sections

def score_label(score):
    if score >= 70:
        return ("Strong Match", "strong", "🟢")
    elif score >= 40:
        return ("Moderate Match", "moderate", "🟡")
    else:
        return ("Weak Match", "weak", "🔴")

def resume_strength(sections):
    filled = sum(sections.values())
    if filled >= 4:
        return ("Complete", "strong")
    elif filled >= 2:
        return ("Needs Improvement", "moderate")
    else:
        return ("Incomplete", "weak")

# ── routes ─────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    job_desc = request.form.get("job_desc", "").strip()

    # Resume: PDF upload OR pasted text
    resume_text = ""
    if "resume_pdf" in request.files and request.files["resume_pdf"].filename:
        resume_text = extract_text_from_pdf(request.files["resume_pdf"])
    else:
        resume_text = request.form.get("resume_text", "").strip()

    if not resume_text or not job_desc:
        return render_template("index.html", error="Please provide both resume and job description.")

    score        = calculate_similarity(resume_text, job_desc)
    missing      = get_missing_keywords(resume_text, job_desc)
    sections     = detect_sections(resume_text)
    label, cls, emoji = score_label(score)
    strength, scls    = resume_strength(sections)

    return render_template("result.html",
        score=score, label=label, cls=cls, emoji=emoji,
        missing=missing, sections=sections,
        strength=strength, scls=scls,
        resume_len=len(resume_text.split()),
        jd_len=len(job_desc.split())
    )

if __name__ == "__main__":
    app.run(debug=True)
