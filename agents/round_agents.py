import json
import math
import os
import re

from dotenv import load_dotenv

from agents.gemini_client import generate_response, ERROR_PREFIX


# ---------------------------------
# SHARED HELPERS
# ---------------------------------

def _context(previous_arguments):
    """Last part of the earlier arguments (keeps the prompt short)."""
    return "\n".join(previous_arguments or [])[-1000:]


def _format_rules(language):
    return f"""
FORMAT RULES (very important):
- Each AI argument: exactly 5 numbered points and nothing else.
- Each point: 2 to 3 short lines, with one clear claim and its reason or example.
- No introduction, no conclusion, no headings.
- Do not repeat earlier arguments. Do not invent facts or statistics.
- Judge feedback: 3 to 4 short lines explaining why one side scored higher,
  or why they tied. Do not write the winner as a heading.
- Score each side from 0 to 10 for relevance, logic, evidence and
  persuasiveness. Use one decimal place (for example 7.5 and 8.0).
  Be honest and neutral. Do not give equal scores: decide which side
  was even slightly stronger.
- Write ALL text values in {language}.
"""


def _build_result(pro_argument, con_argument, pro_score, con_score, feedback):
    """Work out the winner from the scores and add it under the verdict."""

    if pro_score > con_score:
        winner = "Pro"
        winner_line = "**Winner: Pro**"
    elif con_score > pro_score:
        winner = "Con"
        winner_line = "**Winner: Con**"
    else:
        winner = "Tie"
        winner_line = "**Result: Tie**"

    return {
        "pro_argument": pro_argument,
        "con_argument": con_argument,
        "pro_score": pro_score,
        "con_score": con_score,
        "round_winner": winner,
        "judge_feedback": f"{feedback}\n\n{winner_line}"
    }


def _parse_round(response):
    """Read the JSON answer. Returns a dict, or None if it is not usable.

    Only the structure is checked (texts present, scores 0 to 10).
    Rejecting an answer wastes a request, so the format of the points
    is controlled by the prompt and is not re-checked here.
    """
    try:
        if not isinstance(response, str):
            return None

        cleaned = re.sub(
            r"```(?:json)?", "", response, flags=re.IGNORECASE
        ).replace("```", "").strip()

        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end == -1:
            return None

        data = json.loads(cleaned[start:end + 1], strict=False)

        if not isinstance(data, dict):
            return None

        pro_argument = data.get("pro_argument")
        con_argument = data.get("con_argument")
        feedback = data.get("judge_feedback")

        if not all(
            isinstance(value, str) and value.strip()
            for value in (pro_argument, con_argument, feedback)
        ):
            return None

        raw_pro = data.get("pro_score")
        raw_con = data.get("con_score")

        if isinstance(raw_pro, bool) or isinstance(raw_con, bool):
            return None

        pro_score = float(raw_pro)
        con_score = float(raw_con)

        if not (
            math.isfinite(pro_score)
            and math.isfinite(con_score)
            and 0 <= pro_score <= 10
            and 0 <= con_score <= 10
        ):
            return None

        pro_score = int(pro_score) if pro_score.is_integer() else pro_score
        con_score = int(con_score) if con_score.is_integer() else con_score

        return _build_result(
            pro_argument.strip(),
            con_argument.strip(),
            pro_score,
            con_score,
            feedback.strip()
        )

    except (ValueError, TypeError, OverflowError, json.JSONDecodeError):
        return None


def _demo_mode():
    load_dotenv()
    return os.getenv("DEMO_MODE") == "1"


def _send_request(prompt):
    """ONE AI request, then check the answer. (DEMO_MODE=1 uses no request.)"""

    if _demo_mode():
        points = "\n".join(
            f"{number}. Demo point {number}: a short example argument."
            for number in range(1, 6)
        )
        return _build_result(
            points, points, 8, 7,
            "Demo mode: this is a sample verdict.\n"
            "No AI request was used for this round."
        )

    response = generate_response(prompt)

    if not response:
        return {"error": "The AI returned an empty response. Please try again."}

    if response.startswith(ERROR_PREFIX):
        return {"error": response}

    result = _parse_round(response)

    if result:
        return result

    return {
        "error": (
            "The AI returned an incomplete answer. "
            "The round was not saved. Please try again."
        )
    }


# ---------------------------------
# AI VS AI
# ---------------------------------

def generate_full_round(
    topic,
    language="English",
    round_number=1,
    previous_arguments=None
):
    """Both AI arguments and the Judge, in ONE request."""

    prompt = f"""
You are running ONE round of a formal debate with three roles:
the PRO AGENT, the CON AGENT and a NEUTRAL JUDGE.

TOPIC: {topic}
ROUND: {round_number}

PREVIOUS ARGUMENTS:
{_context(previous_arguments) or "This is the first round."}

PRO AGENT: argue to SUPPORT the topic.
CON AGENT: argue to OPPOSE the topic and respond to the Pro points.
JUDGE: evaluate both sides.
{_format_rules(language)}
Return ONLY valid JSON, no other text. Use \\n for line breaks inside the
text and escape any double quotes:
{{
    "pro_argument": "1. ...\\n2. ...\\n3. ...\\n4. ...\\n5. ...",
    "con_argument": "1. ...\\n2. ...\\n3. ...\\n4. ...\\n5. ...",
    "pro_score": 8,
    "con_score": 7,
    "judge_feedback": "3 to 4 short lines"
}}
"""

    return _send_request(prompt)


# ---------------------------------
# HUMAN VS AI
# ---------------------------------

def generate_human_ai_round(
    topic,
    human_side,
    human_argument,
    language="English",
    round_number=1,
    previous_arguments=None
):
    """The AI argues the other side and the Judge scores both, in ONE request.
    The human's text is shown to the Judge and is never changed."""

    if not isinstance(human_side, str):
        return {"error": "Invalid human debate side."}

    human_side = human_side.strip().title()

    if human_side not in ("Pro", "Con"):
        return {"error": "Invalid human debate side."}

    if not isinstance(human_argument, str) or not human_argument.strip():
        return {"error": "Please submit your argument first."}

    human_argument = human_argument.strip()

    ai_side = "Con" if human_side == "Pro" else "Pro"
    human_key = "pro_argument" if human_side == "Pro" else "con_argument"
    ai_key = "con_argument" if human_side == "Pro" else "pro_argument"

    prompt = f"""
You are running ONE round of a formal debate between a HUMAN and an AI,
with a NEUTRAL JUDGE.

TOPIC: {topic}
ROUND: {round_number}

PREVIOUS ARGUMENTS:
{_context(previous_arguments) or "This is the first round."}

The HUMAN argues the {human_side.upper()} side. The human's argument
(do NOT rewrite or repeat it):
{human_argument}

AI AGENT: write the {ai_side.upper()} argument and respond to the human's points.
JUDGE: score the human's argument and the AI's argument fairly.
{_format_rules(language)}
Return ONLY valid JSON, no other text. Use \\n for line breaks inside the
text and escape any double quotes. For the human's side write exactly
"HUMAN" (it is replaced afterwards):
{{
    "{ai_key}": "1. ...\\n2. ...\\n3. ...\\n4. ...\\n5. ...",
    "{human_key}": "HUMAN",
    "pro_score": 8,
    "con_score": 7,
    "judge_feedback": "3 to 4 short lines"
}}
"""

    result = _send_request(prompt)

    if result.get("error"):
        return result

    # Keep the human's original text exactly as submitted
    result[human_key] = human_argument

    return result


# ---------------------------------
# HUMAN VS HUMAN
# ---------------------------------

def evaluate_human_round(
    topic,
    pro_argument,
    con_argument,
    language="English",
    round_number=1,
    previous_arguments=None
):
    """The Judge scores two human arguments in ONE request."""

    if not isinstance(pro_argument, str) or not isinstance(con_argument, str):
        return {"error": "Both participants must submit valid arguments."}

    pro_argument = pro_argument.strip()
    con_argument = con_argument.strip()

    if not pro_argument or not con_argument:
        return {"error": "Both participants must submit their arguments."}

    prompt = f"""
You are a NEUTRAL JUDGE of a debate between two humans.

TOPIC: {topic}
ROUND: {round_number}

PREVIOUS ARGUMENTS:
{_context(previous_arguments) or "None."}

HUMAN PRO ARGUMENT:
{pro_argument}

HUMAN CON ARGUMENT:
{con_argument}

Do not write or rewrite any argument. Only judge.
{_format_rules(language)}
Return ONLY valid JSON, no other text. Use \\n for line breaks inside the
text and escape any double quotes. For both arguments write exactly
"HUMAN" (they are replaced afterwards):
{{
    "pro_argument": "HUMAN",
    "con_argument": "HUMAN",
    "pro_score": 8,
    "con_score": 7,
    "judge_feedback": "3 to 4 short lines"
}}
"""

    result = _send_request(prompt)

    if result.get("error"):
        return result

    # Keep both original human texts exactly as submitted
    result["pro_argument"] = pro_argument
    result["con_argument"] = con_argument

    return result
