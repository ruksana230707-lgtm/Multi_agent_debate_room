
from agents.gemini_client import generate_response


def generate_con_argument(
    topic,
    language="English",
    round_number=1,
    previous_arguments=None
):

    previous_arguments = previous_arguments or []

    previous_context = "\n".join(previous_arguments)

    prompt = f"""
You are the CON AGENT in a formal AI debate.

Your position is to OPPOSE the topic.

DEBATE TOPIC:
{topic}

LANGUAGE:
{language}

CURRENT ROUND:
{round_number}

PREVIOUS ARGUMENTS:
{previous_context if previous_context else "This is the first round."}

YOUR TASK:

Present a strong and convincing argument opposing the topic.

STRUCTURE YOUR RESPONSE EXACTLY LIKE THIS:

**Opening Statement**
Write a short introduction opposing the topic.

**Key Points**

1. First key argument with clear reasoning and an example.
2. Second key argument with clear reasoning and an example.
3. Third key argument with clear reasoning and an example.
4. Fourth key argument with clear reasoning and an example.

**Response to Opposition**
Respond directly to the Pro Agent's earlier arguments when available.

**Closing Statement**
End with a short, persuasive conclusion.

IMPORTANT RULES:
- Give 3 to 4 meaningful key points.
- Use clear and understandable language.
- Avoid repeating earlier arguments.
- Use logical reasoning and relevant examples.
- Do not invent statistics or facts.
- Remain focused on opposing the topic.
- Do not declare a debate winner.
- Respond entirely in {language}.
"""

    return generate_response(prompt)
