import uuid
from typing import Any, Dict, List

TECHNICAL_BANK = [
    ("Explain the difference between synchronous and asynchronous execution in {role} workflows.", "technical"),
    ("How would you design a scalable REST API for a high-traffic {company} feature?", "technical"),
    ("Describe how indexing works in databases and when an index might hurt write performance.", "technical"),
    ("How do you diagnose and resolve performance bottlenecks in production?", "technical"),
    ("Explain authentication vs. authorization and how you secure JWT-based APIs.", "technical"),
    ("What strategies do you use for automated testing and CI/CD reliability?", "technical"),
]

HR_BANK = [
    ("Tell me about yourself and why you are interested in the {role} position at {company}.", "hr"),
    ("Describe a challenging project or bug you solved and what you learned from it.", "hr"),
    ("Tell me about a time you disagreed with a teammate or stakeholder. How did you handle it?", "hr"),
    ("Where do you see your career heading over the next 2 to 3 years?", "hr"),
    ("How do you prioritize tasks when facing multiple tight deadlines?", "hr"),
]

CODING_BANK = [
    ("Given an array of integers and a target sum, return the indices of two numbers that add up to the target. Explain time and space complexity.", "coding"),
    ("Write an algorithm to detect a cycle in a linked list and discuss edge cases.", "coding"),
    ("Design a function to check whether a string containing brackets is validly balanced.", "coding"),
    ("How would you implement an LRU cache with O(1) get and put operations?", "coding"),
]


def generate_questions(
    role: str,
    company: str = "",
    interview_type: str = "mixed",
    difficulty: str = "medium",
    count: int = 8,
) -> List[Dict[str, Any]]:
    comp = company.strip() or "our team"
    pool: List[tuple] = []
    if interview_type == "technical":
        pool = TECHNICAL_BANK
    elif interview_type == "hr":
        pool = HR_BANK
    elif interview_type == "coding":
        pool = CODING_BANK
    else:
        pool = TECHNICAL_BANK[:4] + HR_BANK[:3] + CODING_BANK[:3]

    questions: List[Dict[str, Any]] = []
    for idx, (tpl, cat) in enumerate(pool[:count]):
        questions.append(
            {
                "id": f"q-{idx + 1}-{uuid.uuid4().hex[:6]}",
                "category": cat,
                "difficulty": difficulty,
                "question": tpl.format(role=role, company=comp),
                "tips": (
                    "Use the STAR method (Situation, Task, Action, Result) with measurable outcomes."
                    if cat == "hr"
                    else "Structure your answer: clarify assumptions, explain trade-offs, and give a concrete example."
                ),
            }
        )
    return questions


def evaluate_answer(question: str, answer: str, category: str = "technical") -> Dict[str, Any]:
    words = answer.strip().split()
    word_count = len(words)
    lowered = answer.lower()

    if word_count < 10:
        score = 35
        feedback = "Your answer is too brief. Expand with concrete details, reasoning, and an example."
        strengths = ["Direct attempt at answering the prompt."]
        improvements = [
            "Aim for 60-180 words covering context, approach, and outcome.",
            "Include at least one real example from a project or internship.",
        ]
    else:
        depth_hits = sum(
            1
            for kw in (
                "example", "because", "therefore", "result", "impact", "trade-off", "complexity",
                "index", "cache", "test", "scale", "performance", "security", "team", "learned",
                "o(n)", "o(1)", "api", "database", "latency", "docker", "metrics",
            )
            if kw in lowered
        )
        length_bonus = 25 if 40 <= word_count <= 250 else 15
        score = min(95, 40 + length_bonus + depth_hits * 7)
        strengths = []
        if word_count >= 40:
            strengths.append("Good level of detail and elaboration.")
        if depth_hits >= 2:
            strengths.append("Included relevant technical/behavioral reasoning keywords.")
        if not strengths:
            strengths.append("Clear structure and on-topic response.")

        improvements = []
        if "example" not in lowered and category != "coding":
            improvements.append("Add a specific project or real-world example to make the answer more memorable.")
        if category == "coding" and "complexity" not in lowered and "o(" not in lowered:
            improvements.append("Explicitly state the time and space complexity (Big-O) of your solution.")
        if category == "hr" and "result" not in lowered and "learned" not in lowered:
            improvements.append("Close with the measurable outcome or takeaway (the 'Result' in STAR).")
        if not improvements:
            improvements.append("Strong answer. Consider practicing concise delivery within 90-120 seconds.")

        feedback = (
            f"Evaluated {word_count} words across clarity, relevance, and depth. "
            + ("Solid response." if score >= 75 else "Good foundation — see suggestions below to sharpen it.")
        )

    return {
        "score": score,
        "feedback": feedback,
        "strengths": strengths,
        "improvements": improvements,
        "word_count": word_count,
    }
