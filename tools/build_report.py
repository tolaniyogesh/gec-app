"""Combine the report sections into one technical report.

Writes report/technical_report.md.
Edit the section files, not the output files. Run from the repo root:  python tools/build_report.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "report"
TITLE = "Grammar Error Correction Application: Technical Report"
SECTIONS = [
    "00_introduction_and_architecture.md",
    "01_dataset_and_preprocessing.md",
    "02_backend_and_nlp_engine.md",
    "03_frontend.md",
    "04_evaluation.md",
    "05_sample_input_output.md",
    "06_limitations_and_future_work.md",
    "07_analytical_questions.md",
]
APPENDIX = """# Appendix: Installation and Running

Requires Python 3.10 or later. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python -c "import nltk; nltk.download('punkt_tab')"
python -m spacy download en_core_web_sm
python backend/app.py              # then open http://localhost:5000
```

The first run downloads the T5 model (about 250 MB). Tests: `python -m pytest tests`. Evaluation: `python evaluation/evaluate.py`. Full instructions are in `README.md`.

## Running the application in the Prayogshala lab
The application was also installed and run on a Linux machine in the BITS Pilani Prayogshala virtual lab, following the steps above. The session link in the browser address bar is hidden in these screenshots.

**1. Installing the dependencies.** `pip install -r requirements.txt` completes, the NLTK sentence tokenizer data is present, and the spaCy model `en_core_web_sm` is downloaded and installed.

![Installing dependencies in Prayogshala](screenshots/prayogshala/01_dependency_installation.png)

**2. Starting the server.** `python backend/app.py` loads the NLP models and Flask starts on http://127.0.0.1:5000. The CUDA warnings come from PyTorch: the lab's GPU driver is too old, so the model runs on the CPU. The application does not need a GPU.

![Starting the Flask server in Prayogshala](screenshots/prayogshala/02_run_app.png)

**3. Using the application.** In Firefox on the lab machine, *She go to college every day.* is corrected to *She goes to college every day.*, with the error highlighted and labelled as subject-verb agreement.

![The application running in Prayogshala](screenshots/prayogshala/03_running_app_in_prayogshala.png)
"""


def build_markdown():
    """Join the title, the section files and the appendix into one Markdown document.

    Returns:
        The combined Markdown text.
    """
    parts = [(REPORT / name).read_text(encoding="utf-8").strip() for name in SECTIONS]
    return "\n\n".join([f"# {TITLE}", *parts, APPENDIX.strip()]) + "\n"


def main():
    """Write the combined report to report/technical_report.md."""
    md = REPORT / "technical_report.md"
    md.write_text(build_markdown(), encoding="utf-8")
    print(f"Wrote {md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
