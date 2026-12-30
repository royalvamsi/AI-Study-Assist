"""Safe user messages without provider request bodies or credentials."""


def message(error):
    code = getattr(error, "status_code", None)
    if code == 429:
        return "The AI provider reached its usage limit. Wait a minute and try again."
    if code in (401, 403):
        return "The AI provider rejected access. Check the configured key and model permissions."
    if code == 404:
        return "The configured AI model is unavailable. Check the model setting."
    if isinstance(error, TimeoutError) or "Timeout" in type(error).__name__:
        return "The AI request timed out. Try a shorter task."
    return "Unable to finish this task. Try again or check the provider configuration."
