
import json
import re

from agents.gemini_client import generate_response


def evaluate_round(
    topic,
    pro_argument,
    con_argument,
    language="English",
    round_number=1
):

    prompt = f"""
You are the NEUTRAL JUDGE in a formal AI debate.

Debate topic: {topic}
Language: {language}
Round: {round_number}

PRO AGENT ARGUMENT:
{pro_argument}

CON AGENT ARGUMENT:
{con_argument}

Evaluate both arguments fairly.

Scoring criteria:
1. Relevance to the topic
2. Logical reasoning
3. Strength of evidence and examples
4. Clarity and persuasiveness
5. Response to the opposing argument

Give each agent a score between 0 and 10.

Rules:
- Remain completely neutral.
- Judge argument quality, not personal opinion.
- Explain the strengths and weaknesses of both arguments.
- Higher score wins the round.
- Equal scores mean a tie.
- Respond in {language}.

Return ONLY valid JSON in this exact format:
{{
    "pro_score": 8,
    "con_score": 7,
    "round_winner": "Pro",
    "judge_feedback": "Your explanation here"
}}
"""

    response = generate_response(prompt)

    # Check for API errors before processing JSON
    if not response or response.startswith("Gemini API Error:"):
        return {
            "pro_score": None,
            "con_score": None,
            "round_winner": "Pending",
            "judge_feedback": response or "The Judge received no response."
        }

    try:
        # Remove Markdown code fences if Gemini adds them
        cleaned_response = re.sub(
            r"```(?:json)?|```",
            "",
            response,
            flags=re.IGNORECASE
        ).strip()

        result = json.loads(cleaned_response)

        # Validate required fields
        pro_score = float(result["pro_score"])
        con_score = float(result["con_score"])
        feedback = str(result["judge_feedback"]).strip()

        if not (0 <= pro_score <= 10):
            raise ValueError("Invalid Pro score.")

        if not (0 <= con_score <= 10):
            raise ValueError("Invalid Con score.")

        if not feedback:
            raise ValueError("Judge feedback is missing.")

        # Determine winner using actual scores
        if pro_score > con_score:
            winner = "Pro"
        elif con_score > pro_score:
            winner = "Con"
        else:
            winner = "Tie"

        return {
            "pro_score": pro_score,
            "con_score": con_score,
            "round_winner": winner,
            "judge_feedback": feedback
        }

    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        return {
            "pro_score": None,
            "con_score": None,
            "round_winner": "Pending",
            "judge_feedback": (
                "The Judge returned an invalid evaluation. "
                "This round was not saved. Please try again."
            )
        }
