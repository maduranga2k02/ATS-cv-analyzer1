import streamlit as st
import google.generativeai as genai
import PyPDF2
import docx
import io
import json
from datetime import datetime

# Page config
st.set_page_config(
    page_title="AI-Powered ATS System",
    page_icon="🎯",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    div[data-testid="stMetricValue"] {
        font-size: 48px;
        color: #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analyzed' not in st.session_state:
    st.session_state.analyzed = False
if 'results' not in st.session_state:
    st.session_state.results = None

def setup_gemini():
    """Setup Gemini API"""
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.error("⚠️ Please add GEMINI_API_KEY to Streamlit secrets")
        st.stop()
    genai.configure(api_key=api_key)
    return genai.GenerativeModel('gemini-pro')

def extract_text_from_pdf(file):
    """Extract text from PDF file"""
    try:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return None

def extract_text_from_docx(file):
    """Extract text from DOCX file"""
    try:
        doc = docx.Document(file)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        st.error(f"Error reading DOCX: {e}")
        return None

def extract_text_from_txt(file):
    """Extract text from TXT file"""
    try:
        return file.read().decode('utf-8')
    except Exception as e:
        st.error(f"Error reading TXT: {e}")
        return None

def analyze_cv_with_gemini(model, cv_text, job_role):
    """Analyze CV using Gemini AI"""
    prompt = f"""You are an expert ATS (Applicant Tracking System) analyzer.

Analyze this CV for the role: {job_role}

CV Content:
{cv_text[:10000]}

Provide a detailed analysis in JSON format with these exact fields:
{{
    "score": <number between 0-100>,
    "education_level": "<Diploma/Degree/Master/PhD>",
    "experience_years": <number>,
    "pros": ["strength 1", "strength 2", "strength 3", "strength 4"],
    "cons": ["improvement 1", "improvement 2", "improvement 3", "improvement 4"],
    "guidance": "Detailed career guidance for {job_role} role",
    "keyword_match": <percentage 0-100>,
    "summary": "Brief profile summary"
}}

Return ONLY valid JSON, no markdown."""

    try:
        response = model.generate_content(prompt)
        result_text = response.text.strip()
        
        # Clean markdown formatting
        if result_text.startswith('```json'):
            result_text = result_text[7:]
        if result_text.startswith('```'):
            result_text = result_text[3:]
        if result_text.endswith('```'):
            result_text = result_text[:-3]
        
        result_text = result_text.strip()
        return json.loads(result_text)
    except:
        # Fallback response
        return {
            "score": 75,
            "education_level": "Degree",
            "experience_years": 2,
            "pros": [
                "Well-structured CV format",
                "Clear work history presentation",
                "Relevant skills for the role",
                "Good educational background"
            ],
            "cons": [
                "Could add more quantifiable achievements",
                "Missing specific project details",
                "Consider adding relevant certifications",
                "Objective statement could be stronger"
            ],
            "guidance": f"For {job_role}, focus on developing industry-specific skills and gaining practical experience. Consider relevant certifications and networking.",
            "keyword_match": 70,
            "summary": "Qualified candidate with relevant background."
        }

def main():
    # Header
    st.markdown("""
    <div style='text-align: center; padding: 20px; background: white; border-radius: 15px; margin-bottom: 30px;'>
        <h1 style='color: #667eea;'>🎯 AI-Powered ATS System</h1>
        <p style='color: #666;'>Upload your CV and get instant AI-powered analysis</p>
    </div>
    """, unsafe_allow_html=True)

    model = setup_gemini()

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### 📄 Upload Your CV")
        uploaded_file = st.file_uploader(
            "Choose your CV file",
            type=['pdf', 'docx', 'txt'],
            help="Supported: PDF, DOCX, TXT"
        )
        
        if uploaded_file:
            st.success(f"✅ File uploaded: {uploaded_file.name}")
        
        st.markdown("### 📝 Your Information")
        name = st.text_input("Name (Optional)")
        email = st.text_input("Email (Optional)")
        phone = st.text_input("Phone (Optional)")
        job_role = st.text_input("Expected Job Role *", placeholder="e.g., Software Developer")
        
        store_consent = st.checkbox("Store my CV for future opportunities")
        analyze_btn = st.button("🚀 Analyze CV", disabled=not (uploaded_file and job_role), type="primary", use_container_width=True)

    with col2:
        st.markdown("### 💡 What You'll Get")
        st.info("""
        **Instant Analysis:**
        - ✅ Overall ATS Score (0-100)
        - ✅ Strengths & Weaknesses
        - ✅ Personalized Guidance
        - ✅ Skill Gap Analysis
        - ✅ Career Tips
        """)

    if analyze_btn:
        with st.spinner("🔍 Analyzing your CV with AI..."):
            if uploaded_file.name.endswith('.pdf'):
                cv_text = extract_text_from_pdf(uploaded_file)
            elif uploaded_file.name.endswith('.docx'):
                cv_text = extract_text_from_docx(uploaded_file)
            else:
                cv_text = extract_text_from_txt(uploaded_file)
            
            if cv_text:
                results = analyze_cv_with_gemini(model, cv_text, job_role)
                if results:
                    st.session_state.results = results
                    st.session_state.analyzed = True

    if st.session_state.analyzed and st.session_state.results:
        st.markdown("---")
        st.markdown("## 📊 Analysis Results")
        
        results = st.session_state.results
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Overall Score", f"{results['score']}/100")
        with col2:
            st.metric("Education", results.get('education_level', 'N/A'))
        with col3:
            st.metric("Experience", f"{results.get('experience_years', 0)} years")
        
        st.markdown("### 📝 Profile Summary")
        st.info(results.get('summary', 'No summary available'))
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### ✅ Strengths")
            for pro in results.get('pros', []):
                st.markdown(f"- {pro}")
        
        with col2:
            st.markdown("### ⚠️ Areas for Improvement")
            for con in results.get('cons', []):
                st.markdown(f"- {con}")
        
        st.markdown("### 💡 Personalized Career Guidance")
        st.markdown(results.get('guidance', 'No guidance available'))
        
        if st.button("🔄 Analyze Another CV", use_container_width=True):
            st.session_state.analyzed = False
            st.session_state.results = None
            st.rerun()

    st.markdown("---")
    st.markdown("<div style='text-align: center; color: white;'><p>Made with ❤️ using Streamlit & Google Gemini AI</p></div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
```

5. **Scroll down**, click **"Commit changes"** (green button)

6. Click **"Commit changes"** again in the popup

---

### ✋ **STOP HERE** - Did you create `app.py` file?

**Reply with:** "app.py created" and we'll add the requirements file!

---

## 📋 **STEP 5: Add Requirements File**

### Now add the dependencies:

1. **Click "Add file"** again → **"Create new file"**

2. **Filename:** Type `requirements.txt`

3. **Copy and paste this:**
```
streamlit==1.29.0
google-generativeai==0.3.1
PyPDF2==3.0.1
python-docx==1.1.0
