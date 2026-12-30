"""Local-first, per-document extraction. No model call without explicit opt-in."""
from time import perf_counter
from ai_engine import analyze_document
from extractor import extract_text
from verifier import BANK, CERT, parse, equal, verify_documents

HYBRID = "Hybrid"
DOCS = (("Bank statement", BANK), ("Salary certificate", CERT))


def run_hybrid(files, allow_cloud=False, local=extract_text, cloud=analyze_document):
    start = perf_counter()
    texts, routes, conflicts = [], [], []
    for file, (title, labels) in zip(files, DOCS):
        try:
            texts.append(local(file))
            reason = []
        except Exception as exc:
            texts.append("")
            reason = ["Local error (" + type(exc).__name__ + ")"]
        routes.append(dict(document=title, reasons=reason, engine="Local", attempted=False,
                           status="No fallback needed"))
    original = texts.copy()
    initial = verify_documents(*texts)
    for i, (_, labels) in enumerate(DOCS):
        missing = [k for k in labels if k in initial["missing"]]
        routes[i]["before"] = len(labels)-len(missing)
        routes[i]["total"] = len(labels)
        if missing:
            routes[i]["reasons"].append("Unreadable or absent: " + ", ".join(missing))
        for check in ("Name", "Period"):
            if initial["checks"][check] is False:
                routes[i]["reasons"].append(check + " mismatch across documents")
    if initial["checks"]["Closing balance"] is False:
        routes[0]["reasons"].append("Closing balance does not reconcile")

    for i, (file, (_, labels)) in enumerate(zip(files, DOCS)):
        route = routes[i]
        if not route["reasons"]:
            continue
        if not allow_cloud:
            route["status"] = "Fallback off · local result retained"
            continue
        route["attempted"] = True
        try:
            candidate = cloud(file, labels)
            fields = parse(candidate, labels)
        except Exception as exc:
            route["status"] = f"Gemini unavailable ({type(exc).__name__}) · local result retained"
            continue
        old = initial["fields"]
        for key, value in fields.items():
            if equal(old[key], value) is False:
                conflicts.append({"Field": key, "Local": str(old[key]), "Gemini": str(value)})
        if all(fields[k] is not None for k in labels if old[k] is not None) and any(
                fields[k] is not None and old[k] is None for k in labels):
            texts[i] = candidate
            route.update(engine="Gemini", status="More fields readable · check against source")
        else:
            route["status"] = "No coverage improvement · local result retained"

    result = verify_documents(*texts)
    for route, (_, labels) in zip(routes, DOCS):
        route["after"] = sum(result["fields"][k] is not None for k in labels)
    if conflicts:
        result["checks"]["Agreement on overlapping fields"] = False
    if any(initial["checks"][k] is False for k in ("Name","Period","Closing balance","Salary")):
        if any(initial["checks"][k] is False and result["checks"][k] is not False
               for k in ("Name","Period","Closing balance","Salary")):
            result["checks"]["Original discrepancy needs review"] = False
    result.update(routes=routes, conflicts=conflicts, original=original, texts=texts,
                  seconds=perf_counter()-start)
    return result


def show_route(st, result):
    st.subheader("Hybrid analysis")
    routes = result["routes"]
    calls = sum(r["attempted"] for r in routes)
    cards = st.columns(3)
    cards[0].metric("Local fields", f'{sum(r["before"] for r in routes)} / 11')
    cards[1].metric("Final fields", f'{sum(r["after"] for r in routes)} / 11')
    cards[2].metric("Gemini attempts", f"{calls} / 2")
    for col, route in zip(st.columns(2),routes):
        with col.container(border=True):
            st.markdown(f'**{route["document"]} · {route["engine"]}**')
            st.write(route["status"])
            st.caption(" • ".join(route["reasons"]) or "No missing fields or routing issues.")
    if result["conflicts"]:
        st.warning("The engines disagree. Review these fields against the original files.")
        st.dataframe(result["conflicts"],hide_index=True,width="stretch")
    if calls:
        with st.expander("Original local readings"):
            for text in result["original"]:
                st.code(text or "No readable text", language=None)
    st.caption("Counts measure completeness. A readable value can still be wrong. A salary gap alone stays local for review.")
