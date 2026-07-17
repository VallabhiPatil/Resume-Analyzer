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
# LOAD ENVIRONMENT VARIABLES
# =====================================================

load_dotenv()


GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY"
)


if not GROQ_API_KEY:

    st.error(
        "❌ GROQ_API_KEY not found. Add it in .env file."
    )

    st.stop()



# =====================================================
# GROQ CLIENT
# =====================================================

client = Groq(
    api_key=GROQ_API_KEY
)



# =====================================================
# CUSTOM CSS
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


.block {

background:#f8fafc;
padding:20px;
border-radius:15px;
border:1px solid #e2e8f0;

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
    "<div class='subtitle'>AI powered ATS resume screening system</div>",
    unsafe_allow_html=True
)



# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:


    st.header(
        "⚙️ Job Requirements"
    )


    domain = st.text_input(
        "Required Domain",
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



    analyze = st.button(

        "🚀 Analyze Resumes",

        use_container_width=True

    )



# =====================================================
# TEXT EXTRACTION
# =====================================================

def extract_pdf_text(file):

    text = ""


    try:

        with pdfplumber.open(file) as pdf:


            for page in pdf.pages:


                page_text = page.extract_text()


                if page_text:

                    text += page_text + "\n"



    except Exception as e:


        text = str(e)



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
# AI ANALYSIS
# =====================================================

def analyze_resume(
        resume_text,
        domain,
        skills
):


    prompt=f"""

You are an expert ATS recruiter.

Analyze the resume.

Required Domain:

{domain}


Required Skills:

{skills}



Resume:

{resume_text[:12000]}



Return ONLY JSON.

No markdown.
No explanation.



Format:


{{
"name":"",
"best_domain":"",
"match_percentage":0,
"strong_skills":[],
"missing_skills":[],
"good_points":[],
"weakness":[],
"recommendation":"",
"summary":""
}}

"""



    try:


        response = client.chat.completions.create(

            model="llama-3.3-70b-versatile",


            messages=[

                {

                    "role":"system",

                    "content":
                    "Return only valid JSON."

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



        output = response.choices[0].message.content



        return json.loads(output)



    except Exception as e:



        return {


            "name":"Unknown",

            "best_domain":"Unknown",

            "match_percentage":0,

            "strong_skills":[],

            "missing_skills":[],

            "good_points":[],

            "weakness":[

                str(e)

            ],

            "recommendation":
            "Manual Review",


            "summary":
            "AI processing failed"

        }



# =====================================================
# PROCESS RESUMES
# =====================================================


if analyze:


    if not uploaded_files:


        st.warning(
            "Please upload resumes."
        )


    elif not domain:


        st.warning(
            "Please enter domain."
        )


    elif not skills:


        st.warning(
            "Please enter skills."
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


                text = extract_pdf_text(file)



            else:


                text = extract_docx_text(file)



            result = analyze_resume(

                text,

                domain,

                skills

            )



            result["file"]=file.name



            results.append(result)



            progress.progress(

                (index+1)/len(uploaded_files)

            )



        status.success(
            "Analysis completed!"
        )



        # Convert scores

        for item in results:


            try:

                item["match_percentage"] = int(

                    str(
                        item.get(
                            "match_percentage",
                            0
                        )
                    )
                    .replace("%","")

                )


            except:


                item["match_percentage"]=0



        # Ranking

        results.sort(

            key=lambda x:x["match_percentage"],

            reverse=True

        )



        st.session_state.results = results



# =====================================================
# DISPLAY RESULTS
# =====================================================


if "results" in st.session_state:



    results = st.session_state.results



    st.divider()



    total=len(results)



    average=sum(

        r["match_percentage"]

        for r in results

    )//total



    shortlisted=len(

        [

            r for r in results

            if "hire"

            in r.get(

                "recommendation",

                ""

            ).lower()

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



    st.header(
        "🏆 Resume Rankings"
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

                    "Match",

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


                st.subheader(
                    "Summary"
                )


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

        label="Download CSV",

        data=df.to_csv(index=False),

        file_name="resume_analysis.csv",

        mime="text/csv",

        use_container_width=True

    )