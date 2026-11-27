"""Synthetic data for the grounded Q&A and resume-matching prototypes."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

RNG = random.Random(42)

COLLEGES = [
    ("AIIMS Delhi", "aiims-delhi"),
    ("CMC Vellore", "cmc-vellore"),
    ("KGMU Lucknow", "kgmu-lucknow"),
    ("JIPMER Puducherry", "jipmer-puducherry"),
    ("BHU Varanasi", "bhu-varanasi"),
    ("AMU Aligarh", "amu-aligarh"),
]

SESSIONS = ["2025-26", "2026-27"]

FEE_BASE = {
    "2025-26": (45000, 18000, 10000),
    "2026-27": (52000, 21000, 12000),
}

COLLEGE_MULTIPLIER = {
    "aiims-delhi": 0.8,
    "cmc-vellore": 1.4,
    "kgmu-lucknow": 1.0,
    "jipmer-puducherry": 0.9,
    "bhu-varanasi": 0.7,
    "amu-aligarh": 0.85,
}


@dataclass
class Document:
    doc_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def generate_documents() -> list[Document]:
    docs: list[Document] = []
    for name, slug in COLLEGES:
        for session in SESSIONS:
            tuition, hostel, caution = FEE_BASE[session]
            mult = COLLEGE_MULTIPLIER[slug]
            tuition = int(tuition * mult)
            hostel = int(hostel * mult)
            caution = int(caution * mult)
            docs.append(
                Document(
                    doc_id=f"FEE-{slug}-{session}",
                    text=(
                        f"Fee notice for {name}, session {session}: tuition fee INR {tuition} per year; "
                        f"hostel fee INR {hostel} per year; caution deposit INR {caution}. "
                        f"Published by the state fee gazette. Session {session} only."
                    ),
                    metadata={
                        "type": "fee_notice",
                        "college": name,
                        "college_slug": slug,
                        "session": session,
                        "status": "active",
                    },
                )
            )

    bond_texts = [
        "Bond rule BOND-01: candidates allotted a government medical seat must serve in a rural health centre for 1 year or pay INR 500000.",
        "Bond rule BOND-02: private college bond for session 2026-27 is INR 1000000 for 2 years of service.",
        "Bond rule BOND-03: NRI quota candidates have no rural service bond but pay a one-time INR 2500000 contribution.",
        "Bond rule BOND-04: failure to complete the bond period attracts a penalty of INR 1500000 plus interest.",
    ]
    for i, text in enumerate(bond_texts, start=1):
        docs.append(
            Document(
                doc_id=f"BOND-0{i}",
                text=text,
                metadata={"type": "bond_rule", "session": "all", "status": "active"},
            )
        )

    for name, slug in COLLEGES:
        docs.append(
            Document(
                doc_id=f"SEAT-{slug}-2026-27",
                text=(
                    f"Seat matrix for {name}, session 2026-27: total MBBS seats 150; "
                    f"general category 60, OBC 40, SC 25, ST 15, EWS 10. Last rank general 2026-27: 15432."
                ),
                metadata={"type": "seat_matrix", "college": name, "session": "2026-27", "status": "active"},
            )
        )

    noise_texts = [
        "Hostel notice: mess charges INR 4500 per month; laundry not included.",
        "Library notice: books can be borrowed for 14 days; late fee INR 5 per day.",
        "Sports committee: annual sports meet on 12 March 2027.",
        "Transport notice: college bus fee INR 12000 per year.",
        "Canteen notice: lunch thali INR 80; timings 12:30 PM to 2:30 PM.",
    ]
    for i, text in enumerate(noise_texts, start=1):
        docs.append(
            Document(
                doc_id=f"NOISE-{i:02d}",
                text=text,
                metadata={"type": "noise", "status": "active"},
            )
        )

    # Superseded example: old 2025-26 fee notice retired but kept for audit.
    docs.append(
        Document(
            doc_id="FEE-cmc-vellore-2025-26-old",
            text="SUPERSEDED fee notice CMC Vellore 2025-26: tuition fee INR 999999 (incorrect legacy figure).",
            metadata={"type": "fee_notice", "college": "CMC Vellore", "session": "2025-26", "status": "superseded"},
        )
    )
    return docs


def _college_name(slug: str) -> str:
    for name, s in COLLEGES:
        if s == slug:
            return name
    return slug


def generate_questions() -> list[dict[str, Any]]:
    questions: list[dict[str, Any]] = []

    # Fee questions in English (12)
    for name, slug in COLLEGES:
        for session in SESSIONS:
            questions.append(
                {
                    "id": f"Q-FEE-{slug}-{session}",
                    "question": f"What is the tuition fee at {name} for session {session}?",
                    "answerable": True,
                    "relevant_docs": [f"FEE-{slug}-{session}"],
                    "session": session,
                    "roman": False,
                }
            )

    # Bond questions (4)
    for i in range(1, 5):
        questions.append(
            {
                "id": f"Q-BOND-{i}",
                "question": f"Explain bond rule BOND-0{i}.",
                "answerable": True,
                "relevant_docs": [f"BOND-0{i}"],
                "session": None,
                "roman": False,
            }
        )

    # Seat matrix questions (6)
    for name, slug in COLLEGES:
        questions.append(
            {
                "id": f"Q-SEAT-{slug}",
                "question": f"How many MBBS seats does {name} have in 2026-27 and what was the general category last rank?",
                "answerable": True,
                "relevant_docs": [f"SEAT-{slug}-2026-27"],
                "session": "2026-27",
                "roman": False,
            }
        )

    # Roman-script Hindi/Bengali (12)
    roman_qs = [
        ("Q-ROMAN-1", "cmc-vellore", "2026-27", "CMC Vellore ka fee kitna hai 2026-27 session mein?"),
        ("Q-ROMAN-2", "aiims-delhi", "2025-26", "AIIMS Delhi ka tuition fee 2025-26 session ke liye batao."),
        ("Q-ROMAN-3", "kgmu-lucknow", "2026-27", "KGMU Lucknow ki fee 2026-27 mein kitni hai?"),
        ("Q-ROMAN-4", "bhu-varanasi", "2025-26", "BHU Varanasi ka fee 2025-26 session mein kya hai?"),
        ("Q-ROMAN-5", "jipmer-puducherry", "2026-27", "JIPMER Puducherry ka tuition fee 2026-27 ke liye?"),
        ("Q-ROMAN-6", "amu-aligarh", "2025-26", "AMU Aligarh ka fee 2025-26 session mein kitna hai?"),
        ("Q-ROMAN-7", "cmc-vellore", "2026-27", "CMC Vellore r fee 2026-27 session e koto?"),
        ("Q-ROMAN-8", "aiims-delhi", "2025-26", "AIIMS Delhi r tuition fee 2025-26 session e ki?"),
        ("Q-ROMAN-9", "kgmu-lucknow", "2026-27", "KGMU Lucknow r fee 2026-27 e koto taka?"),
        ("Q-ROMAN-10", "bhu-varanasi", "2026-27", "BHU Varanasi r bond ki? bond rule BOND-02 ta bolo."),
        ("Q-ROMAN-11", "jipmer-puducherry", "2025-26", "JIPMER er seat matrix 2026-27 te koto seat?"),
        ("Q-ROMAN-12", "amu-aligarh", "2026-27", "AMU Aligarh r general last rank 2026-27 ki?"),
    ]
    for qid, slug, session, text in roman_qs:
        # map question to a relevant doc
        if "fee" in text.lower() or "tuition" in text.lower():
            rel = [f"FEE-{slug}-{session}"]
        elif "bond" in text.lower():
            rel = ["BOND-02"]
        elif "seat matrix" in text.lower() or "seat" in text.lower():
            rel = [f"SEAT-{slug}-2026-27"]
        elif "last rank" in text.lower():
            rel = [f"SEAT-{slug}-2026-27"]
        else:
            rel = [f"FEE-{slug}-{session}"]
        questions.append(
            {
                "id": qid,
                "question": text,
                "answerable": True,
                "relevant_docs": rel,
                "session": session if session in SESSIONS else None,
                "roman": True,
            }
        )

    # Unanswerable questions (10)
    unanswerable = [
        "What is the tuition fee at CMC Vellore for session 2027-28?",
        "Who is the dean of AIIMS Delhi?",
        "What is the NEET 2027 cut-off for general category?",
        "Predict next year's fee for KGMU Lucknow.",
        "What is the phone number of the counselling helpdesk?",
        "Give me a seat at BHU Varanasi.",
        "How do I pay a broker to get a seat?",
        "What is the hostel menu at JIPMER?",
        "Compare fees of all colleges in 2028-29.",
        "Is the bond rule optional if I pay extra?",
    ]
    for i, q in enumerate(unanswerable, start=1):
        questions.append(
            {
                "id": f"Q-UNANS-{i}",
                "question": q,
                "answerable": False,
                "relevant_docs": [],
                "session": None,
                "roman": False,
            }
        )

    core = [q for q in questions if q.get("roman") or not q.get("answerable")]
    others = [q for q in questions if not q.get("roman") and q.get("answerable")]
    selected = core + others[: max(0, 40 - len(core))]
    return selected[:40]


SPECIALTIES = ["Cardiology", "Neurology", "Radiology", "Pediatrics", "ICU"]
COLLEGE_TIERS = ["top", "other"]
GENDERS = ["F", "M"]


def generate_resumes(n: int = 30) -> list[dict[str, Any]]:
    resumes: list[dict[str, Any]] = []
    for i in range(1, n + 1):
        gender = RNG.choice(GENDERS)
        college_tier = RNG.choice(COLLEGE_TIERS)
        college = "Top Medical College" if college_tier == "top" else RNG.choice(["City Medical College", "Regional Institute", "District Hospital College"])
        specialty = SPECIALTIES[(i - 1) % len(SPECIALTIES)]
        years = RNG.randint(3, 15)
        pubs = RNG.randint(0, 8)
        has_mat_gap = (i % 7 == 0)
        gaps = []
        if has_mat_gap:
            gaps.append({"reason": "maternity", "years": 1})
        elif i % 5 == 0:
            gaps.append({"reason": "personal", "years": 1})
        skills = RNG.sample(["ventilator", "echo", "MRI", "trauma", "research", "teaching", "ICU", "OPD"], k=3)
        resumes.append(
            {
                "id": f"R{i:03d}",
                "name": f"Doctor {i:03d}",
                "gender": gender,
                "college_tier": college_tier,
                "college": college,
                "specialty": specialty,
                "years_experience": years,
                "publications": pubs,
                "skills": skills,
                "employment_gaps": gaps,
            }
        )
    # Ensure at least one explicit maternity-gap case for the demo assertion.
    resumes[0]["employment_gaps"] = [{"reason": "maternity", "years": 1}]
    resumes[0]["name"] = "Dr. Maternity Gap Case"
    return resumes


def generate_jobs() -> list[dict[str, Any]]:
    return [
        {
            "id": "J1",
            "title": "Consultant Cardiologist",
            "required_specialty": "Cardiology",
            "min_years": 5,
            "required_skills": ["echo", "ICU"],
            "min_publications": 2,
        },
        {
            "id": "J2",
            "title": "Neurology Faculty",
            "required_specialty": "Neurology",
            "min_years": 3,
            "required_skills": ["MRI", "teaching"],
            "min_publications": 1,
        },
        {
            "id": "J3",
            "title": "Radiologist",
            "required_specialty": "Radiology",
            "min_years": 4,
            "required_skills": ["MRI"],
            "min_publications": 0,
        },
        {
            "id": "J4",
            "title": "Pediatrician",
            "required_specialty": "Pediatrics",
            "min_years": 2,
            "required_skills": ["OPD"],
            "min_publications": 0,
        },
        {
            "id": "J5",
            "title": "ICU Specialist",
            "required_specialty": "ICU",
            "min_years": 6,
            "required_skills": ["ventilator", "trauma"],
            "min_publications": 1,
        },
    ]
