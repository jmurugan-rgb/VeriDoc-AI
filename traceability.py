"""Local line-level evidence for VeriDoc's synthetic document templates."""
from collections import defaultdict
from io import BytesIO
import re
import cv2
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageOps
from extractor import pytesseract
from verifier import BANK, CERT, parse, equal


def raster(page):
    pix = page.get_pixmap(dpi=220, colorspace=pymupdf.csRGB)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def photo(file):
    with Image.open(BytesIO(file.getvalue())) as image:
        return ImageOps.exif_transpose(image).convert("RGB")


def ocr_lines(image):
    gray = np.asarray(image.convert("L"))
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    data = pytesseract.image_to_data(binary, output_type=pytesseract.Output.DICT, timeout=45)
    groups = defaultdict(list)
    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue
        key = tuple(data[k][i] for k in ("block_num", "par_num", "line_num"))
        x, y, w, h = (data[k][i] for k in ("left", "top", "width", "height"))
        groups[key].append((word, x, y, x+w, y+h))
    for words in groups.values():
        text, x, y, right, bottom = zip(*words)
        yield " ".join(text), (min(x), min(y), max(right), max(bottom)), "Local OCR"


def document_lines(file):
    if file.name.lower().endswith(".pdf"):
        with pymupdf.open(stream=file.getvalue(), filetype="pdf") as pdf:
            for n, page in enumerate(pdf, 1):
                if page.get_text().strip():
                    for block in page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
                        for line in block.get("lines", []):
                            text = "".join(span["text"] for span in line["spans"])
                            rect = pymupdf.Rect(line["bbox"]) * page.rotation_matrix
                            box = tuple(round(v*220/72) for v in rect)
                            yield n, text, box, "PDF text"
                else:
                    for row in ocr_lines(raster(page)):
                        yield n, *row
    else:
        for row in ocr_lines(photo(file)):
            yield 1, *row


def index_file(file, labels):
    found = {k: [] for k in labels}
    for n, text, box, source in document_lines(file):
        for key in labels:
            if re.match(r"^\s*" + re.escape(key) + r"\s*:", text, re.I):
                found[key].append((n, text, box, source, parse(text, labels)[key]))
    return found


def match(rows, expected):
    if expected is None:
        return "No extracted value", None
    if len(rows) > 1:
        return "Repeated label", None
    if not rows:
        return "Label not located", None
    if not equal(rows[0][-1], expected):
        return "Value unconfirmed", None
    return "Located", rows[0]


def highlight(file, row):
    page, _, (x,y,r,b), _, _ = row
    if file.name.lower().endswith(".pdf"):
        with pymupdf.open(stream=file.getvalue(), filetype="pdf") as pdf:
            image = raster(pdf[page-1])
    else:
        image = photo(file)
    scale = max(2, round(image.width/420))
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rounded_rectangle((x-3*scale,y-scale,r+3*scale,b+scale), radius=scale*2,
                           fill=(255,201,40,65), outline=(185,113,0,255), width=scale)
    crop = image.crop((max(0,x-image.width//20), max(0,y-image.height//12),
                       min(image.width,max(r+image.width//20,x+image.width//2)),
                       min(image.height,b+image.height//12)))
    return crop, image


def evidence_panel(st, files, results, display):
    st.divider()
    st.subheader("Source evidence")
    st.caption("Locate a field on its original page. This local lookup makes no Gemini requests.")
    if st.button("Locate source lines"):
        with st.spinner("Reading both documents locally…"):
            index = {}
            for file, labels in zip(files, (BANK, CERT)):
                try:
                    index.update(index_file(file, labels))
                except Exception as error:
                    st.warning(f"Could not index {file.name} ({type(error).__name__}). Check Tesseract or the file.")
            st.session_state.evidence = index
    index = st.session_state.get("evidence")
    if not index:
        return
    left, right = st.columns([2,3])
    with left:
        method = st.selectbox("Extraction result", list(results))
        values = results[method]["fields"]
        field = st.selectbox("Field to inspect", ["Salary Deposit","Monthly Net Salary"] +
                             [k for k in values if k not in ("Salary Deposit","Monthly Net Salary")])
        file = files[0 if field in BANK else 1]
        st.metric(field, display(values[field]))
        st.text(file.name)
        states = {k: match(index[k],v) if k in index else ("Lookup unavailable",None)
                  for k,v in values.items()}
        status, row = states[field]
        located = sum(item is not None for _,item in states.values())
        st.caption(f"{located} of {len(states)} fields located across both files")
        st.progress(located/len(states))
    with right:
        if row:
            n, line, box, source, _ = row
            st.markdown(f"**Page {n} · {source}**")
            crop, image = highlight(file, row)
            st.image(crop, width="stretch")
            st.code(line, language=None)
            with st.expander("View full highlighted page"):
                st.image(image,width="stretch")
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            st.download_button("Download highlighted page", buffer.getvalue(),
                               f"{field.replace(' ','_')}_page_{n}.png","image/png",on_click="ignore")
        else:
            st.warning(status + ". No unique matching line could be confirmed. Review the original document.")
    with st.expander("All field locations"):
        st.dataframe([{"Field":k,"Value":display(values[k]),"Document":"Bank" if k in BANK else "Salary",
                       "Page":item[0] if item else None,"Status":status}
                      for k,(status,item) in states.items()],hide_index=True,width="stretch")
    st.caption("Highlights show matching lines, not proof of authenticity. The salary difference is calculated from Salary Deposit and Monthly Net Salary.")
