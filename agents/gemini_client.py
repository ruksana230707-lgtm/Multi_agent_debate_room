import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


ERROR_PREFIX = "Gemini API Error:"

# Used when GEMINI_MODELS is not set in .env
MODEL_NAME = "gemini-3.8-flash"

REQUEST_TIMEOUT = 30000
RETRY_DELAY = 1

_clients = {}


def get_gemini_keys():
    load_dotenv()

    keys = []

    for name in (
        "GEMINI_API_KEY",
        "GEMINI_API_KEY_2",
        "GEMINI_API_KEY_3"
    ):
        key = os.getenv(name, "").strip()

        if key and key not in keys:
            keys.append(key)

    return keys


def get_gemini_models():
    """Models to try, in order. Set GEMINI_MODELS=a,b,c in .env.
    Every model has its own free daily limit."""
    load_dotenv()

    raw = os.getenv("GEMINI_MODELS", "")
    models = [name.strip() for name in raw.split(",") if name.strip()]

    return models or [MODEL_NAME]


def get_gemini_client(api_key):
    if api_key not in _clients:
        _clients[api_key] = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=REQUEST_TIMEOUT
            )
        )

    return _clients[api_key]


def get_error_status(error):
    code = getattr(error, "code", None)

    if code is None:
        code = getattr(error, "status_code", None)

    return str(code or "").upper()


def is_quota_error(error):
    message = str(error).upper()
    status = get_error_status(error)

    return status == "429" or any(
        word in message
        for word in (
            "RESOURCE_EXHAUSTED",
            "RATE_LIMIT",
            "QUOTA"
        )
    )


def is_temporary_error(error):
    message = str(error).upper()
    status = get_error_status(error)

    return (
        status in ("408", "500", "502", "503", "504")
        or any(
            word in message
            for word in (
                "UNAVAILABLE",
                "SERVICE_UNAVAILABLE",
                "DEADLINE_EXCEEDED",
                "INTERNAL SERVER ERROR",
                "SERVER OVERLOADED",
                "TIMED OUT",
                "TIMEOUT",
                "CONNECTION RESET"
            )
        )
        or type(error).__name__ in (
            "TimeoutError",
            "ConnectError",
            "ReadTimeout",
            "ConnectTimeout",
            "RemoteProtocolError"
        )
    )


def get_wait_text(error):
    """Turn Gemini's 'retry in 1h49m32s' into 'about 1 hour 49 minutes'.
    Returns '' when Gemini gives no time."""
    text = str(error)
    seconds = None

    match = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", text)

    if match:
        seconds = float(match.group(1))
    else:
        match = re.search(
            r"retry in (?:(\d+)h)?(?:(\d+)m)?(\d+(?:\.\d+)?)s", text
        )

        if match:
            hours, minutes, secs = match.groups()
            seconds = (
                int(hours or 0) * 3600
                + int(minutes or 0) * 60
                + float(secs)
            )

    if seconds is None:
        return ""

    total_minutes = max(1, int(round(seconds / 60)))
    hours, minutes = divmod(total_minutes, 60)

    parts = []

    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")

    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")

    return "about " + " ".join(parts)


def safe_error_message(error, keys):
    message = str(error)

    for key in keys:
        if key:
            message = message.replace(key, "[REDACTED]")

    return message[:1500]


def generate_response(prompt):

    if not isinstance(prompt, str) or not prompt.strip():
        return f"{ERROR_PREFIX} Empty prompt received."

    api_keys = get_gemini_keys()

    if not api_keys:
        return f"{ERROR_PREFIX} No API keys found in .env."

    models = get_gemini_models()

    quota_hit = False
    busy_hit = False
    missing_models = []
    wait_text = ""

    # Models first: each model has its own free daily limit
    for model_name in models:

        skip_model = False

        for index, api_key in enumerate(api_keys):

            client = get_gemini_client(api_key)

            for attempt in range(2):

                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt.strip()
                    )

                    answer = response.text

                    if not answer or not answer.strip():
                        return (
                            f"{ERROR_PREFIX} "
                            "Gemini returned an empty response."
                        )

                    return answer.strip()

                except Exception as error:

                    print(
                        f"\nGemini diagnostic - "
                        f"Model {model_name}, "
                        f"Key {index + 1}, "
                        f"Attempt {attempt + 1}: "
                        f"{type(error).__name__}: "
                        f"{safe_error_message(error, api_keys)}\n"
                    )

                    if is_quota_error(error):
                        quota_hit = True
                        wait_text = wait_text or get_wait_text(error)
                        print("Quota reached. Trying the next key or model.")
                        break

                    if is_temporary_error(error):

                        if attempt == 0:
                            print("Temporary error. Retrying once...")
                            time.sleep(RETRY_DELAY)
                            continue

                        # A busy server affects the whole model, so a
                        # different key will not help: try the next model
                        busy_hit = True
                        skip_model = True
                        print("Still busy. Trying the next model.")
                        break

                    status = get_error_status(error)

                    if status in ("401", "403"):
                        return (
                            f"{ERROR_PREFIX} API authentication or "
                            "permission problem. Check your API key "
                            "and project settings."
                        )

                    if status == "404":
                        missing_models.append(model_name)
                        skip_model = True
                        break

                    return (
                        f"{ERROR_PREFIX} Request failed. "
                        "Check the terminal for the diagnostic."
                    )

            if skip_model:
                break

    # Nothing worked: explain the main reason
    if busy_hit:
        return (
            f"{ERROR_PREFIX} Gemini is busy right now. "
            "Please wait a moment and try again."
        )

    if quota_hit:
        when = f"in {wait_text}" if wait_text else "after the limit resets"

        return (
            f"{ERROR_PREFIX} The free daily AI limit is finished. "
            f"Please try again {when}, or add another model name "
            "to GEMINI_MODELS in your .env file."
        )

    if missing_models:
        return (
            f"{ERROR_PREFIX} Model not found: "
            f"{', '.join(missing_models)}. Check the model name."
        )

    return f"{ERROR_PREFIX} Request failed."
