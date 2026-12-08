import streamlit as st
from recruitment_assistant.ai import (
    generate_jd_package, optimize_reach, compare_jds, test_groq_connection,
    get_model_order,
)
from recruitment_assistant.research import search_market
from recruitment_assistant.exporters import make_docx, make_pdf

st.set_page_config(page_title="AI Recruitment Assistant", page_icon="🧭", layout="wide")
st.title("🧭 AI Recruitment & Job Description Assistant")
st.caption("HR workspace · JD creation · Market research · Candidate-reach optimization")

with st.sidebar:
    st.header("Workspace")
    page = st.radio("Navigate", [
        "Create a JD", "Optimize candidate reach", "Compare JDs", "Model status", "How to use"
    ])
    st.divider()
    st.caption("AI provider: Groq")
    st.caption("No database or permanent JD history")
    with st.expander("Model fallback order"):
        for i, model in enumerate(get_model_order(), 1):
            st.write(f"{i}. `{model}`")

def get_secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default

if page == "Create a JD":
    st.subheader("1. Hiring requirements")
    with st.form("jd_form"):
        c1, c2 = st.columns(2)
        with c1:
            title = st.text_input("Job title / designation", placeholder="e.g. Production Engineer")
            department = st.text_input("Department", placeholder="e.g. Production")
            location = st.text_input("Location", placeholder="e.g. Pune, Maharashtra")
            experience = st.text_input("Experience", placeholder="e.g. 2–5 years")
            education = st.text_input("Education / qualifications")
            industry = st.text_input("Industry", placeholder="e.g. Industrial machinery manufacturing")
        with c2:
            employment = st.selectbox("Employment type", ["Full-time", "Part-time", "Contract", "Internship"])
            salary = st.text_input("Salary range (optional)")
            must_have = st.text_area("Essential / must-have requirements", height=120)
            preferred = st.text_area("Preferred / good-to-have skills", height=100)
        responsibilities = st.text_area("Known responsibilities / duties", height=110)
        company_context = st.text_area("Company / role context (optional)", height=80)
        research_mode = st.radio(
            "Research mode",
            ["Quick AI generation", "Research-assisted generation"],
            horizontal=True
        )
        versions = st.selectbox("Number of JD versions", [1, 2, 3], index=2)
        submitted = st.form_submit_button("Create job description", type="primary", use_container_width=True)

    if submitted:
        if not title.strip() or not must_have.strip():
            st.error("Please provide a job title and essential requirements.")
        else:
            req = {
                "title": title.strip(), "department": department, "location": location,
                "experience": experience, "education": education, "industry": industry,
                "employment": employment, "salary": salary, "must_have": must_have,
                "preferred": preferred, "responsibilities": responsibilities,
                "company_context": company_context,
            }
            sources = []
            research_notes = ""
            if research_mode == "Research-assisted generation":
                with st.spinner("Searching public job-market sources..."):
                    try:
                        sources, research_notes = search_market(title, industry, location)
                    except Exception as exc:
                        st.warning(f"Market research could not complete: {exc}. Continuing with AI-only generation.")
            progress = st.progress(0, text="Preparing the JD...")
            status = st.empty()
            try:
                package = generate_jd_package(
                    req, research_notes, int(versions),
                    progress_callback=lambda n, msg: (progress.progress(n, text=msg), status.caption(msg))
                )
                st.session_state["jd_package"] = package
                st.session_state["jd_sources"] = sources
                st.session_state["jd_req"] = req
                st.success("Job description package created.")
            except Exception as exc:
                st.error(str(exc))
                st.info("Check your Groq API key, model availability, and account rate limits.")
            finally:
                progress.empty()

    package = st.session_state.get("jd_package")
    if package:
        st.divider()
        st.subheader("2. Review and edit")
        versions_data = package.get("versions", [])
        labels = [v.get("label", f"Version {i+1}") for i, v in enumerate(versions_data)]
        selected = st.selectbox("Select a JD version", range(len(labels)), format_func=lambda i: labels[i])
        current = versions_data[selected]
        edited = st.text_area("Editable job description", current["content"], height=620, key=f"jd_edit_{selected}")
        current["content"] = edited
        package["versions"] = versions_data
        st.session_state["jd_package"] = package
        st.caption(f"Generated using: {package.get('model_used', 'Groq fallback chain')}")
        d1, d2 = st.columns(2)
        with d1:
            docx = make_docx(st.session_state.get("jd_req", {}).get("title", "Job Description"), edited)
            st.download_button(
                "Download Word (.docx)", docx,
                file_name="job_description.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )
        with d2:
            pdf = make_pdf(st.session_state.get("jd_req", {}).get("title", "Job Description"), edited)
            st.download_button(
                "Download PDF", pdf, file_name="job_description.pdf",
                mime="application/pdf", use_container_width=True
            )

        st.subheader("3. Candidate reach recommendations")
        if st.button("Analyze candidate reach for this JD", type="secondary"):
            with st.spinner("Reviewing job titles, keywords and requirements..."):
                try:
                    reach = optimize_reach(st.session_state.get("jd_req", {}), edited)
                    st.session_state["reach_result"] = reach
                except Exception as exc:
                    st.error(str(exc))
        if st.session_state.get("reach_result"):
            st.markdown(st.session_state["reach_result"])

        sources = st.session_state.get("jd_sources", [])
        if sources:
            st.subheader("Market research sources")
            st.caption("Public search results are leads for HR review, not verified labour-market statistics.")
            for source in sources:
                st.markdown(f"- [{source['title']}]({source['url']})")
                if source.get("snippet"):
                    st.caption(source["snippet"])

elif page == "Optimize candidate reach":
    st.subheader("Candidate-reach optimization")
    st.write("Paste a JD or role requirements. The assistant will identify alternative titles, sourcing keywords and potentially restrictive criteria.")
    role = st.text_input("Role title")
    jd_text = st.text_area("Paste job description / requirements", height=360)
    if st.button("Analyze reach", type="primary"):
        if not jd_text.strip():
            st.warning("Paste a job description first.")
        else:
            with st.spinner("Analyzing candidate reach..."):
                try:
                    st.markdown(optimize_reach({"title": role}, jd_text))
                except Exception as exc:
                    st.error(str(exc))

elif page == "Compare JDs":
    st.subheader("Compare two job descriptions")
    left, right = st.columns(2)
    with left:
        jd_a = st.text_area("JD A", height=360, key="compare_a")
    with right:
        jd_b = st.text_area("JD B", height=360, key="compare_b")
    if st.button("Compare job descriptions", type="primary"):
        if not jd_a.strip() or not jd_b.strip():
            st.warning("Please provide both job descriptions.")
        else:
            with st.spinner("Comparing requirements and wording..."):
                try:
                    st.markdown(compare_jds(jd_a, jd_b))
                except Exception as exc:
                    st.error(str(exc))

elif page == "Model status":
    st.subheader("Groq connection and fallback status")
    st.write("The app tries the configured models in order. Temporary failures, rate limits and unavailable models trigger the next model.")
    if st.button("Test Groq connection", type="primary"):
        with st.spinner("Testing configured Groq models..."):
            try:
                result = test_groq_connection()
                st.success(f"Connected successfully using `{result['model']}`.")
                st.write(result["message"])
                st.session_state["last_model_test"] = result
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.get("last_model_test"):
        st.json(st.session_state["last_model_test"])

else:
    st.subheader("How to use")
    st.markdown("""
1. Enter the role, location, experience, education, essential skills and preferred skills.
2. Choose **Quick AI generation** or **Research-assisted generation**.
3. Select one, two or three JD versions.
4. Review and edit the generated JD. Download Word or PDF.
5. Run candidate-reach optimization to explore alternate titles, sourcing keywords and requirements that may be unnecessarily restrictive.
6. Use **Compare JDs** to compare two drafts.

### Important safeguards
- The AI must not silently remove or weaken essential hiring criteria.
- Recommendations to broaden requirements are suggestions for HR approval.
- Public search results are not guaranteed to be complete, current or representative.
- HR must validate legal wording, compensation, qualifications and final selection criteria.

### Privacy and access
- This app does not use a database and does not maintain a JD library/history.
- Generated content is held in the active Streamlit session and may disappear when the session ends or the app restarts.
- Download documents that need to be retained.
- Set Streamlit Community Cloud sharing to **Only specific people** and invite authorized HR users.
""")
