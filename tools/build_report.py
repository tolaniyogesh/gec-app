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
