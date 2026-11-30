from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Iterable

from dotenv import load_dotenv
from google import genai
from google.genai import types
import pikepdf


if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
else:
    BASE_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = BASE_DIR
REFERENCE_DIR = RESOURCE_DIR / "reference"
LOG_DIR = BASE_DIR / "logs"
QUESTION_FILE = RESOURCE_DIR / "question.md"


def ensure_directories() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    if not getattr(sys, "frozen", False):
        REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
        (BASE_DIR / "Analysis" / "bin").mkdir(parents=True, exist_ok=True)
        (BASE_DIR / "Analysis" / "output").mkdir(parents=True, exist_ok=True)


def normalize_subject_id(value: str) -> str:
    subject_id = value.strip()
    if not subject_id:
        raise ValueError("Subject ID cannot be empty.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", subject_id):
        raise ValueError("Subject ID may contain only letters, numbers, underscores, and hyphens.")
    return subject_id


def parse_questions(path: Path) -> list[str]:
    if not path.exists():
        raise FileNotFoundError(f"Question file not found: {path}")

    text = path.read_text(encoding="utf-8")
    questions: list[str] = []
    for match in re.finditer(r'^###\s+(\d+)\.\s+[^\n]+\n\s*>\s*"?(.*?)"?\s*$',
                             text, flags=re.MULTILINE):
        question = re.sub(r"\s+", " ", match.group(2).strip())
        if question:
            questions.append(question)

    if len(questions) != 10:
        raise ValueError(f"Expected exactly 10 questions, found {len(questions)}.")
    return questions


def read_reference_documents() -> list[tuple[str, str]]:
    documents: list[tuple[str, str]] = []
    if not REFERENCE_DIR.exists():
        return documents

    for path in sorted(REFERENCE_DIR.iterdir()):
        if not path.is_file():
            continue
        try:
            if path.suffix.lower() in {".txt", ".md"}:
                documents.append((path.name, path.read_text(encoding="utf-8")))
            elif path.suffix.lower() == ".pdf":
                try:
                    from pypdf import PdfReader

                    repaired_pdf = BytesIO()
                    try:
                        with pikepdf.open(path, attempt_recovery=True) as pdf:
                            pdf.save(repaired_pdf)
                    except pikepdf.PdfError as exc:
                        print(
                            f"Warning: qpdf could not repair {path.name}; "
                            f"trying direct text extraction: {exc}"
                        )
                        reader = PdfReader(str(path))
                    else:
                        repaired_pdf.seek(0)
                        reader = PdfReader(repaired_pdf)

                    pages = [page.extract_text() or "" for page in reader.pages]
                    documents.append((path.name, "\n".join(pages)))
                except Exception as exc:
                    print(f"Warning: could not read PDF {path.name}: {exc}")
        except UnicodeDecodeError:
            print(f"Warning: skipped unreadable reference file: {path.name}")
    return documents


def retrieve_relevant_context(documents: list[tuple[str, str]],
                              transcript: list[dict],
                              limit: int = 5) -> str:
    if not documents:
        return "No local reference documents were available."

    query = "\n".join(
        f"{item['question']}\n{item['answer']}" for item in transcript
    ).lower()
    terms = set(re.findall(r"[a-zA-Z]+", query))
    scored: list[tuple[int, str, str]] = []

    for name, content in documents:
        lower = content.lower()
        score = sum(lower.count(term) for term in terms if len(term) >= 4)
        chunks = re.split(r"\n{2,}|(?<=\.)\s+", content)
        chunks = [chunk.strip() for chunk in chunks if len(chunk.strip()) > 40]
        for chunk in chunks:
            chunk_score = sum(chunk.lower().count(term) for term in terms if len(term) >= 4)
            scored.append((chunk_score + score // max(len(chunks), 1), name, chunk))

    scored.sort(key=lambda row: row[0], reverse=True)
    unique: list[str] = []
    seen: set[str] = set()
    for _, name, chunk in scored:
        key = chunk[:100]
        if key not in seen:
            unique.append(f"[Source: {name}]\n{chunk[:1800]}")
            seen.add(key)
        if len(unique) >= limit:
            break
    return "\n\n".join(unique) if unique else "No relevant reference passages found."


def create_schema() -> dict:
    return {
        "type": "OBJECT",
        "properties": {
            "anxiety_score_gad7": {
                "type": "INTEGER",
                "minimum": 0,
                "maximum": 21,
            },
            "depression_score_100": {"type": "NUMBER", "minimum": 0, "maximum": 100},
            "high_risk_detected": {"type": "BOOLEAN"},
            "risk_trigger_quotes": {"type": "ARRAY", "items": {"type": "STRING"}},
            "status_summary": {"type": "STRING"},
            "sleep_status": {"type": "STRING"},
            "stress_status": {"type": "STRING"},
            "emotional_status": {"type": "STRING"},
            "self_regulation_advice": {"type": "STRING"},
        },
        "required": [
            "anxiety_score_gad7",
            "depression_score_100",
            "high_risk_detected",
            "risk_trigger_quotes",
            "status_summary",
            "sleep_status",
            "stress_status",
            "emotional_status",
            "self_regulation_advice",
        ],
    }


def analyze_with_gemini(subject_id: str, transcript: list[dict],
                        context: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key.startswith("your_"):
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Create a .env file from .env.example."
        )

    client = genai.Client(api_key=api_key)
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    prompt = f"""
You are a non-clinical student mental-health and sleep check-in assistant.
Never diagnose a medical condition and never present scores as a clinical diagnosis.
Map the transcript to GAD-7-like anxiety dimensions and Zung SDS-like depression
dimensions. Estimate anxiety as an integer from 0 to 21, using the GAD-7 range.
Estimate depression on a 0-100 scale. These are non-clinical estimates, not diagnoses.

Analyze only this Subject ID: {subject_id}.
Do not retain or refer to information from any other subject.

High risk means explicit or clearly implied intent of self-harm, suicide,
hopelessness with current danger, or another severe immediate crisis.
If high risk, set high_risk_detected=true and place short direct quotes in
risk_trigger_quotes. Otherwise false and an empty array.

Use the retrieved references in recommendations and cite source names where useful.
Keep the final advice supportive, practical, and non-clinical.

RAG REFERENCES:
{context}

INTERVIEW TRANSCRIPT:
{json.dumps(transcript, ensure_ascii=False)}
"""
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=create_schema(),
            temperature=0.2,
        ),
    )
    if response.text is None:
        raise RuntimeError("Gemini returned no text for the evaluation.")
    result = json.loads(response.text)
    anxiety_score = result.get("anxiety_score_gad7")
    if (isinstance(anxiety_score, bool)
            or not isinstance(anxiety_score, int)
            or not 0 <= anxiety_score <= 21):
        raise RuntimeError(
            "Gemini returned an invalid GAD-7 anxiety score "
            "(expected an integer from 0 to 21)."
        )
    return result


def save_log(subject_id: str, transcript: list[dict], evaluation: dict) -> Path:
    timestamp = datetime.now(timezone.utc)
    log = {
        "subject_id": subject_id,
        "timestamp": timestamp.isoformat().replace("+00:00", "Z"),
        "qa_transcript": transcript,
        "ai_evaluation": evaluation,
    }
    filename = f"{subject_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
    path = LOG_DIR / filename
    path.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def print_evaluation(evaluation: dict) -> None:
    print("\n" + "=" * 72)
    print("NON-CLINICAL STATUS FEEDBACK")
    print("=" * 72)
    print(f"Anxiety estimate (GAD-7-like, 0-21): {evaluation['anxiety_score_gad7']}")
    print(f"Depression estimate (0-100): {float(evaluation['depression_score_100']):.1f}")
    print("\nStatus summary:")
    print(evaluation["status_summary"])
    print("\nSleep status:")
    print(evaluation["sleep_status"])
    print("\nStress status:")
    print(evaluation["stress_status"])
    print("\nEmotional status:")
    print(evaluation["emotional_status"])
    print("\nSelf-regulation advice:")
    print(evaluation["self_regulation_advice"])

    if evaluation["high_risk_detected"]:
        print("\n" + "!" * 72)
        print("HIGH-RISK SUPPORT - PRIORITY")
        print("!" * 72)
        print("CityU Student Development Services (SDS) Counselling Service:")
        print("  https://www.cityu.edu.hk/sds/web/active_scholarship_student_counselling.shtml")
        print("  SDS: (852) 3442 8478")
        print("24-hour crisis support: Contact Hong Kong emergency services at 999.")
        print("You can also call The Samaritans Hong Kong 24-hour hotline: +852 2896 0000.")
        print("If you may act on an urge to self-harm, move away from means and seek immediate help.")

    print("\nDisclaimer: This is informal self-reflection support, not a clinical diagnosis.")


def main() -> int:
    ensure_directories()
    load_dotenv(BASE_DIR / ".env")

    print("Student Mental Health and Sleep Check-in")
    print("Informal, non-clinical use only.\n")

    while True:
        try:
            subject_id = normalize_subject_id(input("Enter a unique Subject ID: "))
            break
        except ValueError as exc:
            print(f"Invalid Subject ID: {exc}")

    try:
        questions = parse_questions(QUESTION_FILE)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Configuration error: {exc}")
        return 1

    documents = read_reference_documents()
    transcript: list[dict] = []

    for index, question in enumerate(questions, start=1):
        print(f"\nQuestion {index}: {question}")
        answer = input("Answer: ").strip()
        while not answer:
            answer = input("Answer (cannot be blank): ").strip()
        transcript.append({
            "question_id": index,
            "question": question,
            "answer": answer,
        })

    print("\nInterview complete. Performing non-clinical analysis...")
    try:
        context = retrieve_relevant_context(documents, transcript)
        evaluation = analyze_with_gemini(subject_id, transcript, context)
        print_evaluation(evaluation)
        log_path = save_log(subject_id, transcript, evaluation)
        print(f"\nAssessment log saved: {log_path}")
    except Exception as exc:
        print(f"\nError during analysis: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
