from hybrid import HYBRID, run_hybrid, show_route
from traceability import evidence_panel
from decimal import Decimal
from time import perf_counter
import streamlit as st
from extractor import extract_text
from ai_engine import analyze_document
from verifier import BANK, CERT, verify_documents, equal

LOCAL = "Traditional OCR"
AI = "Gemini AI"
BOTH = "Compare Both"


def display(value):
    if value is None:
        return "Unavailable"
    return f"${value:,.2f}" if isinstance(value, Decimal) else str(value)


def run_method(method, bank, cert):
    start = perf_counter()
    files = [(bank, BANK), (cert, CERT)]
    texts = [extract_text(file) if method == LOCAL else analyze_document(file, fields)
             for file, fields in files]
    result = verify_documents(*texts)
    result.update(seconds=perf_counter()-start, texts=texts)
    return result


def compare(left, right):
    rows = []
    for key, a in left["fields"].items():
        b = right["fields"][key]
        match = equal(a, b)
        rows.append({"Field": key, LOCAL: display(a), AI: display(b),
                     "Agreement": {True: "Same", False: "Different", None: "Missing data"}[match]})
    return rows


def report(method, result):
    st.subheader(method)
    st.caption(f'{result["seconds"]:.2f} seconds for both documents, including verification')
    fields = result["fields"]
    cols = st.columns(3)
    cols[0].metric("Declared net salary", display(fields[CERT[2]]))
    cols[1].metric("Salary deposit", display(fields[BANK[3]]))
    cols[2].metric("Salary difference", display(result["gap"]))
    if all(result["checks"].values()):
        st.success("All five consistency checks passed.")
    else:
        st.warning("Manual review required. Check the results below.")
    labels = {True: "Passed", False: "Failed", None: "Unable to verify"}
    st.table([{"Check": k, "Result": labels[v]} for k, v in result["checks"].items()])
    if result["missing"]:
        st.write("Missing, repeated or unreadable fields", ", ".join(result["missing"]))
    if result["gap"] is None:
        st.info("Salary comparison needs matching names and periods plus two readable amounts.")
    cols = st.columns(3)
    cols[0].metric("Expected closing", display(result["expected"]))
    cols[1].metric("Reported closing", display(fields[BANK[-1]]))
    cols[2].metric("Balance difference", display(result["balance_gap"]))
    with st.expander("View extracted fields"):
        for title, text in zip(("Bank statement", "Salary certificate"), result["texts"]):
            st.write(title)
            st.code(text or "No readable fields", language=None)


import altair as alt
import pandas as pd
import hashlib

# Recorded pilot results, independent of uploads in the verification tab.
PILOT = [
    ("Clean", 11, 1.86, 11, 5.53),
    ("Blurred", 0, 2.33, 11, 5.14),
    ("Rotated", 7, 1.74, 11, 4.27),
    ("Low resolution", 6, 1.89, 11, 4.52),
    ("Noisy", 11, 2.14, 11, 12.07),
    ("Low contrast", 11, 1.84, 11, 4.05),
]

STYLE = """
<style>
.stApp {background:#f4f7fa; color:#132b40; color-scheme:light}
header[data-testid=stHeader]{background:transparent}
.block-container{max-width:1250px;padding:3.6rem 4% 4rem}
.brand{display:flex;align-items:center;gap:12px;font:700 23px/1.3 sans-serif;letter-spacing:-.8px}
.brand small{margin-left:auto;font:600 11px sans-serif;letter-spacing:1px;color:#426274}
.brand:before{content:"✓";background:#087762;color:white;border-radius:10px;padding:3px 9px}.brand b{color:#087964}
.hero{background:radial-gradient(circle at 95% 140%,#106d6c,transparent 43%),#102b42;color:#fff;padding:25px 30px;border-radius:17px;position:relative;overflow:hidden}
.hero strong{font:700 11px sans-serif;color:#8ce4cf;letter-spacing:1.8px}
.hero div{font:600 clamp(24px,3vw,34px)/1.3 sans-serif;letter-spacing:-1px;margin:7px 0}
.hero span{font:15px/1.6 sans-serif;color:#d3e4ed}
.hero svg{position:absolute;right:0;bottom:0;width:26%;height:100%}
@media(max-width:900px){.hero svg{display:none}.brand small{font-size:9px}}
[data-testid=stMetric],.st-key-plotAccuracy,.st-key-plotSeconds{background:white;border:1px solid #dae4ec;border-radius:16px;padding:17px 20px}
[data-testid=stMetricValue],[data-testid=stMetricValue] p{font-size:30px!important;font-weight:650;letter-spacing:-1px;color:#10364b}
[data-testid=stMetricLabel]{color:#476174}
[data-testid=stMetricLabel] p{font-size:14px}
[data-testid=stTabs] [role=tab]{padding:0 12px;font-weight:600}
[role=tab][aria-selected=true]{color:#087762!important}
[data-baseweb=tab-highlight],button[kind=primary]{background:#087762!important}
button[kind=primary]{border-color:#087762!important}
[data-testid=stCaptionContainer]{color:#50677a}
.note{padding:14px 18px;background:#e0f3ee;color:#11574e;border-radius:10px;font-size:15px}
@media(prefers-color-scheme:dark){.stApp{color:#132b40}}
</style>
"""


def hero(tag, title, description):
    lines = "".join(f'<path d="M0 {125+i} Q75 {20+i} 145 {75+i} T320 {-15+i}"/>' for i in range(0,100,7))
    st.html(f"""<div class="hero"><strong>{tag}</strong><div>{title}</div>
    <span>{description}</span><svg viewBox="0 0 300 165" preserveAspectRatio="none"
    fill="none" stroke="#70dfc4" opacity=".45" aria-hidden="true">{lines}</svg></div>""")


def dataset():
    rows = []
    for condition, n, sec, m, elapsed in PILOT:
        for method, hits, t in [(LOCAL,n,sec),(AI,m,elapsed)]:
            rows.append(dict(Condition=condition, Method=method, Correct=hits,
                             Fields=11, Accuracy=round(100*hits/11,2), Seconds=t,
                             Gap_detected=condition in ("Clean","Noisy","Low contrast") or method==AI))
    return pd.DataFrame(rows)


def chart(df, metric):
    accuracy = metric == "Accuracy"
    data = df.copy()
    data["Label"] = data[metric].map(lambda x: f"{x:.1f}%" if accuracy else f"{x:.2f}s")
    base = alt.Chart(data).encode(
        y=alt.Y("Condition:N", sort=[r[0] for r in PILOT], title=None,
                axis=alt.Axis(labelColor="#304961",labelFontSize=12,labelPadding=9,ticks=False,domain=False)),
        yOffset=alt.YOffset("Method:N",sort=[LOCAL,AI]),
        x=alt.X(metric+":Q",title=None,scale=alt.Scale(domain=[0,128 if accuracy else 16]),
                axis=alt.Axis(values=[0,25,50,75,100] if accuracy else [0,3,6,9,12],
                              gridColor="#ebeff3",domain=False,ticks=False)),
        tooltip=["Condition","Method","Correct","Fields","Label"])
    bars = base.mark_bar(cornerRadiusEnd=4,size=13).encode(
        color=alt.Color("Method:N",scale=alt.Scale(domain=[LOCAL,AI],range=["#345ea8","#05816e"]),
                        legend=alt.Legend(orient="top",title=None,symbolType="circle")))
    labels = base.mark_text(align="left",dx=4,fontSize=11,color="#233f55").encode(text="Label:N")
    return (bars+labels).properties(height=300).configure_view(stroke=None)


def research():
    hero("EXTRACTION BENCHMARK   /   PILOT 01","Accuracy and processing time",
         "One synthetic document pair tested under six image conditions.")
    data = dataset()
    view = st.segmented_control("Image conditions",["All conditions","Degraded only"],
                                default="All conditions",label_visibility="collapsed")
    if view == "Degraded only":
        data = data[data.Condition != "Clean"]
    cards = st.columns(4)
    for i, method in enumerate([LOCAL,AI]):
        part = data[data.Method == method]
        n,total = part.Correct.sum(),part.Fields.sum()
        cards[i].metric(method+" accuracy",f"{100*n/total:.1f}%")
        cards[i].caption(f"{n} of {total} fields correct")
        cards[i+2].metric(method+" time",f"{part.Seconds.mean():.2f} s")
        cards[i+2].caption("Mean per document pair")
    for col, metric, title in zip(st.columns(2),["Accuracy","Seconds"],
                                  ["Correct fields (%)","Time per pair (seconds)"]):
        with col.container(border=True,key="plot"+metric):
            st.markdown("#### "+title)
            st.altair_chart(chart(data,metric),width="stretch")
    hits = data.groupby("Method").Gap_detected.sum()
    st.html(f'<div class="note"><b>Salary discrepancy</b> &nbsp; Gemini identified the $1,200 gap in {hits[AI]} of {len(data)//2} conditions. Traditional OCR identified it in {hits[LOCAL]}.</div>')
    st.caption("Recorded pilot • One run per condition. Missing fields count as errors. Times include verification and, for Gemini, network latency. These results cannot predict performance on other templates.")
    with st.expander("View measurements and scoring method"):
        st.write("We checked 8 statement fields and 3 certificate fields against the original values after normalization. Each run used the same underlying data. The charts stay separate from live uploads.")
        st.dataframe(data,hide_index=True,width="stretch")
    st.download_button("Download filtered results · CSV",data.to_csv(index=False),
                       "veridoc_pilot.csv","text/csv",key=f"export_{len(data)}",on_click="ignore")


def workspace():
    hero("DOCUMENT REVIEW","Compare financial documents",
         "Check names, periods, deposits and balances using synthetic USD files.")
    mode = st.radio("Analysis mode",[LOCAL,AI,BOTH,HYBRID],horizontal=True)
    st.caption("Local mode uses embedded PDF text when available and Tesseract for images or scanned pages.")
    cols = st.columns(2)
    files = [col.file_uploader(title,type=["pdf","png","jpg","jpeg"]) for col,title in
             zip(cols,["Bank statement","Salary certificate"])]
    if mode == HYBRID:
        st.info("Local extraction runs first. Missing fields, name or period mismatches, or an inconsistent closing balance can trigger a second reading.")
        consent = st.checkbox("Allow Gemini to read flagged synthetic files only (up to two files per run, charges may apply).",key="hybrid_permission")
    else:
        consent = mode == LOCAL or st.checkbox("Send both synthetic documents to Gemini. API charges may apply.")
    signature = (mode,consent,tuple((f.name,hashlib.sha256(f.getvalue()).digest()) if f else None for f in files))
    if st.session_state.get("signature") != signature:
        st.session_state.update(signature=signature, reports={}, evidence=None)
    if st.button("Verify Documents",type="primary",disabled=(mode != HYBRID and not consent) or None in files):
        results = st.session_state.reports = {}
        st.session_state.evidence = None
        for method in ([LOCAL,AI] if mode==BOTH else [mode]):
            try:
                with st.spinner(f"Running {method}…"):
                    results[method] = run_hybrid(files, consent) if mode == HYBRID else run_method(method,*files)
            except Exception as exc:
                st.error(f"{method} failed ({type(exc).__name__}). Check the file, engine setup or API quota.")
    results = st.session_state.reports
    if HYBRID in results:
        show_route(st,results[HYBRID])
    if results:
        evidence_panel(st, files, results, display)
    if len(results)==2:
        rows = compare(results[LOCAL],results[AI])
        valid = sum(r["Agreement"]!="Missing data" for r in rows)
        same = sum(r["Agreement"]=="Same" for r in rows)
        st.subheader("Field comparison")
        st.write(f"{same} of {valid} comparable fields agree. {11-valid} lack data." if valid else "No fields could be compared.")
        st.caption("Agreement alone does not measure accuracy.")
        st.dataframe(rows,hide_index=True,width="stretch")
    for method,result in results.items():
        report(method,result)
    st.caption("For synthetic samples only. Balance checks assume a single deposit and three expense categories. These checks cannot establish authenticity or credit eligibility.")


def main():
    st.set_page_config(page_title="VeriDoc AI",page_icon="🔎",layout="wide")
    st.html(STYLE)
    st.html("""<div class="brand">
    <span>VeriDoc <b>AI</b></span><small>FINANCIAL DOCUMENT LAB</small></div>""")
    pilot, review = st.tabs(["Research dashboard","Verify documents"])
    with pilot:
        research()
    with review:
        workspace()


if __name__ == "__main__":
    main()
