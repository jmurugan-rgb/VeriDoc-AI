# VeriDoc AI

A Streamlit app for comparing a salary certificate with a bank statement. It checks whether the names, dates and amounts agree, then helps a reviewer find the source lines behind each value.

**Try the example.** A synthetic certificate reports $5,000 in monthly net pay. The statement records a $3,800 salary deposit. VeriDoc flags the $1,200 difference and highlights each amount on its original page. The difference alone cannot establish fraud.

[Run locally](#run-locally) · [Pilot study](docs/research.md) · [Measurements](pilot_results.csv)



## Why use two extraction methods?

On a blurred image pair, the local pipeline recovered none of the 11 expected fields. Gemini recovered all 11. On clean images both methods recovered every field, and local processing finished sooner. These observations motivated an optional second reading for difficult files.

| Recorded pilot | Local OCR | Gemini |
|---|---:|---:|
| Correct fields across six conditions | 46/66 | 66/66 |
| Mean seconds per document pair | 1.97 | 5.93 |
| Known salary gap recovered | 3/6 | 6/6 |

One synthetic pair was transformed six ways. These measurements describe that pair only. [See failure examples, scoring and limitations](docs/research.md).



## How it works

```mermaid
flowchart TD
    A[Statement and certificate] --> B[PDF text or Tesseract OCR]
    B --> C{Hybrid checks flag a file?}
    C -->|No| F[Local reading]
    C -->|Yes| D{Cloud permission?}
    D -->|No| F
    D -->|Yes| E[Gemini reads flagged files]
    E --> G[Compare field coverage and flag conflicts]
    F --> H[Check names, dates, salary and balance]
    G --> H
    H --> I[Review results and source lines]
```

Hybrid starts locally. Missing fields trigger a second reading of the affected document when enabled. A name or period mismatch flags both files. A balance error flags the statement. A salary difference alone goes straight to human review.

Gemini replaces a document reading only if it retains all previously readable fields and adds at least one. Conflicting readings still require review. This rule measures completeness and can miss plausible errors.

## Run locally

Use Python 3.12 or newer and install [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with English language data. The app checks PATH and the default Windows installation folder. From the project folder in Windows Command Prompt run

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python generate_samples.py
python -m streamlit run app.py
```

On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate` for the first two steps. The sample generator overwrites its own example filenames.

1. Open **Verify documents** and select **Hybrid**. Leave cloud permission off.
2. Upload `samples/bank_statement.png` and `samples/salary_certificate.png`. Select **Verify Documents**.
3. Check for the $1,200 difference. Select **Locate source lines** and inspect **Salary Deposit**. The highlighted page can be downloaded as a PNG.

**Optional Gemini access.** Create a local .env file using .env.example as a template. Set GEMINI_API_KEY privately. Keep an existing .env intact. Gemini AI and Compare Both transmit both selected files to Google after consent. Hybrid transmits only flagged files if enabled. API usage may incur charges. Use synthetic examples only. Never commit keys or real financial documents.

## Run the tests and local benchmark

```bat
python -m unittest discover
python generate_test_images.py
python benchmark_local.py
```

Run the sample generator first. Tests use simulated Gemini responses. The benchmark scores all six image pairs locally and writes local_results.csv. The dashboard shows recorded pilot values independently of new runs.

## Code guide

| File | Responsibility |
|---|---|
| app.py | Research charts, mode selection and session results |
| extractor.py | PDF text, image thresholding and OCR |
| ai_engine.py | Schema-constrained Gemini extraction |
| verifier.py | Field parsing, decimal arithmetic and consistency checks |
| hybrid.py | Fallback rules and conflict reporting |
| traceability.py | Page coordinates and line highlighting |
| generate_samples.py, generate_test_images.py | Synthetic documents and controlled image variations |
| benchmark_local.py | Independent expected values and local scoring |

## Scope

This prototype assumes English labels, USD, one salary deposit and three expense categories. It does not authenticate documents, verify a person's identity or decide credit eligibility. Source matching depends on local text and may fail even when Gemini reads a value correctly.
