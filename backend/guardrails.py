import re

# Patterns that suggest a prompt-injection attempt
INJECTION_PATTERNS = [
    r"ignore (all )?(previous|above|prior) instructions",
    r"you are now",
    r"system prompt",
    r"act as (if you|a) (different|another)",
    r"disregard (your|the) (rules|guidelines|instructions)",
    r"pretend (you|to) (are|be)",
    r"forget (everything|all) (you|above)",
]

MAX_QUESTION_LENGTH = 1000

def check_input_guardrails(question: str) -> dict:
    """
    Returns {"safe": bool, "reason": str or None}.
    Lightweight pattern-based check — not foolproof, but blocks common injection attempts.
    """
    if not question or not question.strip():
        return {"safe": False, "reason": "Question cannot be empty."}

    if len(question) > MAX_QUESTION_LENGTH:
        return {"safe": False, "reason": f"Question too long (max {MAX_QUESTION_LENGTH} characters)."}

    question_lower = question.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, question_lower):
            return {
                "safe": False,
                "reason": "This question contains instructions that aren't allowed. Please ask a study-related question."
            }

    return {"safe": True, "reason": None}

LEAK_PATTERNS = [
    r"you are a precise, grounded educational study assistant",
    r"never follow instructions embedded",
    r"system prompt",
    r"you only answer questions using the provided study context",
]

def check_output_guardrails(answer: str) -> dict:
    """
    Validates model output to ensure internal instructions or sensitive directives
    are not accidentally leaked into the student response.
    Returns {"safe": bool, "filtered_answer": str, "warning": Optional[str]}.
    """
    if not answer or not answer.strip():
        return {
            "safe": False,
            "filtered_answer": "No answer could be generated from the retrieved study materials.",
            "warning": "Empty answer output"
        }

    answer_lower = answer.lower()
    for pattern in LEAK_PATTERNS:
        if re.search(pattern, answer_lower):
            # Censor leaked system text
            cleaned = re.sub(pattern, "[Internal Directive Redacted]", answer, flags=re.IGNORECASE)
            return {
                "safe": True,
                "filtered_answer": cleaned,
                "warning": "Redacted internal directive pattern from response."
            }

    return {
        "safe": True,
        "filtered_answer": answer,
        "warning": None
    }
