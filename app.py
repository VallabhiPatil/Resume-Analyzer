import streamlit as st
from groq import Groq
import pdfplumber
import docx
import json
import pandas as pd
import os

from dotenv import load_dotenv


# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide"
)


# =====================================================
# API CONFIGURATION
# =====================================================

load_dotenv()


if "GROQ_API_KEY" in st.secrets:

    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]

else:

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")



if not GROQ_API_KEY:

    st.error(
        "❌ GROQ_API_KEY missing. Add it in .env or Streamlit Secrets."
    )

    st.stop()



client = Groq(
    api_key=GROQ_API_KEY
)



# =====================================================
# CSS
# =====================================================

st.markdown(
"""
<style>

.title {

font-size:42px;
font-weight:800;
color:#2563eb;

}


.subtitle {

font-size:18px;
color:#64748b;

}


</style>

""",
unsafe_allow_html=True
)



# =====================================================
# HEADER
# =====================================================

st.markdown(
    "<div class='title'>📄 AI Resume Analyzer</div>",
    unsafe_allow_html=True
)


st.markdown(
    "<div class='subtitle'>AI based ATS Resume Screening System</div>",
    unsafe_allow_html=True
)



# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:


    st.header("⚙️ Job Requirements")


    domain = st.text_input(
        "Target Domain",
        placeholder="Example: Data Science"
    )


    skills = st.text_area(
        "Required Skills",

        placeholder="""
Python
SQL
Machine Learning
AWS
Power BI
"""
    )


    uploaded_files = st.file_uploader(

        "Upload Resumes",

        type=[
            "pdf",
            "docx"
        ],

        accept_multiple_files=True

    )


    analyze_btn = st.button(

        "🚀 Analyze Resumes",

        use_container_width=True

    )



# =====================================================
# TEXT EXTRACTION
# =====================================================

def extract_pdf_text(file):

    text=""

    try:

        with pdfplumber.open(file) as pdf:

            for page in pdf.pages:

                content = page.extract_text()

                if content:

                    text += content + "\n"


    except Exception as e:

        text=str(e)


    return text




def extract_docx_text(file):

    text=""

    try:

        document = docx.Document(file)

        for para in document.paragraphs:

            text += para.text + "\n"


    except Exception as e:

        text=str(e)


    return text



# =====================================================
# SCORE BASED DECISION
# =====================================================

def get_recommendation(score):


    if score >= 85:

        return "✅ Shortlist"


    elif score >= 70:

        return "⚠️ Consider"


    else:

        return "❌ Reject"




# =====================================================
# AI ANALYSIS
# =====================================================

def analyze_resume(
        resume_text,
        domain,
        skills
):


    prompt=f"""

You are an expert ATS recruiter.

Analyze the candidate resume.

Job Domain:

{domain}


Required Skills:

{skills}



Resume:

{resume_text[:12000]}



Return ONLY valid JSON.


Format:

{{
"name":"",
"best_domain":"",
"match_percentage":0,
"strong_skills":[],
"missing_skills":[],
"good_points":[],
"weakness":[],
"summary":""
}}

"""


    try:


        response = client.chat.completions.create(


            model="llama-3.1-8b-instant",


            messages=[

                {

                    "role":"system",

                    "content":
                    "Return only JSON."

                },


                {

                    "role":"user",

                    "content":prompt

                }

            ],


            temperature=0,


            response_format={

                "type":"json_object"

            }

        )



        output=response.choices[0].message.content


        return json.loads(output)



    except Exception as e:


        return {


            "name":"Unknown",

            "best_domain":"Unknown",

            "match_percentage":0,

            "strong_skills":[],

            "missing_skills":[],

            "good_points":[],

            "weakness":[str(e)],

            "summary":"AI analysis failed"

        }



# =====================================================
# ANALYSIS
# =====================================================


if analyze_btn:


    if not uploaded_files:

        st.warning(
            "Upload resumes first."
        )


    elif not domain:

        st.warning(
            "Enter job domain."
        )


    elif not skills:

        st.warning(
            "Enter required skills."
        )


    else:


        results=[]


        progress=st.progress(0)


        status=st.empty()



        for index,file in enumerate(uploaded_files):


            status.info(
                f"Analyzing {file.name}"
            )



            if file.name.lower().endswith(".pdf"):


                resume_text = extract_pdf_text(file)


            else:


                resume_text = extract_docx_text(file)



            result = analyze_resume(

                resume_text,

                domain,

                skills

            )


            result["file"]=file.name



            try:

                result["match_percentage"] = int(

                    str(
                        result.get(
                            "match_percentage",
                            0
                        )
                    )
                    .replace("%","")

                )


            except:

                result["match_percentage"]=0



            # Score based decision

            result["recommendation"] = get_recommendation(

                result["match_percentage"]

            )



            results.append(result)



            progress.progress(

                (index+1)/len(uploaded_files)

            )



        status.success(
            "Analysis completed!"
        )



        results.sort(

            key=lambda x:x["match_percentage"],

            reverse=True

        )



        st.session_state.results=results



# =====================================================
# DISPLAY
# =====================================================


if "results" in st.session_state:


    results=st.session_state.results



    total=len(results)



    average=sum(

        r["match_percentage"]

        for r in results

    )//total



    shortlisted=len(

        [

            r for r in results

            if r["match_percentage"] >= 85

        ]

    )



    col1,col2,col3 = st.columns(3)



    col1.metric(

        "📄 Total Resumes",

        total

    )


    col2.metric(

        "⭐ Average Score",

        f"{average}%"

    )


    col3.metric(

        "✅ Shortlisted",

        shortlisted

    )



    st.divider()


    st.header(
        "🏆 Resume Ranking"
    )



    medals=[

        "🥇",

        "🥈",

        "🥉"

    ]



    for index,result in enumerate(results):


        medal = (

            medals[index]

            if index < 3

            else "📌"

        )



        with st.expander(

            f"{medal} Rank {index+1} | {result.get('name','Unknown')} | {result['match_percentage']}%",

            expanded=index==0

        ):


            left,right = st.columns(2)



            with left:


                st.metric(

                    "Match Score",

                    f"{result['match_percentage']}%"

                )


                st.write(

                    "🎯 Domain:",

                    result.get(
                        "best_domain",
                        "-"
                    )

                )


                st.write(

                    "📌 Decision:",

                    result.get(
                        "recommendation",
                        "-"
                    )

                )


                st.write(

                    "📂 File:",

                    result["file"]

                )



            with right:


                st.subheader("Summary")


                st.write(

                    result.get(
                        "summary",
                        "-"
                    )

                )



            st.subheader(
                "💪 Strong Skills"
            )


            st.write(

                result.get(
                    "strong_skills",
                    []
                )

            )



            st.subheader(
                "❌ Missing Skills"
            )


            st.write(

                result.get(
                    "missing_skills",
                    []
                )

            )



            st.subheader(
                "⚠️ Weakness"
            )


            st.write(

                result.get(
                    "weakness",
                    []
                )

            )



    st.divider()


    st.subheader(
        "📥 Export Report"
    )


    df=pd.DataFrame(results)



    st.download_button(

        "Download CSV",

        df.to_csv(index=False),

        "resume_analysis.csv",

        "text/csv",

        use_container_width=True

    )
