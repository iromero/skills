# Test file for semgrep/llm-injection.yml. Run: semgrep --test semgrep/
import anthropic
import openai


# A ─────────────────────────────────────────────────────────────────────────
def bad_fstring(user_text):
    # ruleid: llm-injection-fstring-user-input
    prompt = f"Summarize this: {user_text}"
    return prompt


def ok_fstring_no_user_param():
    topic = "weather"
    # ok: llm-injection-fstring-user-input
    prompt = f"Summarize this: {topic}"
    return prompt


# B ─────────────────────────────────────────────────────────────────────────
def bad_concat(user_text):
    # ruleid: llm-injection-concat-user-input
    prompt = "Answer the question: " + user_text
    anthropic.messages(prompt)


def ok_concat_not_sent_to_llm(user_text):
    # ok: llm-injection-concat-user-input
    label = "Question: " + user_text
    print(label)


# C ─────────────────────────────────────────────────────────────────────────
def bad_format(user_text):
    template = "Translate: {}"
    # ruleid: llm-injection-format-user-input
    return template.format(user_text)


# D ─────────────────────────────────────────────────────────────────────────
# ruleid: llm-injection-missing-input-validation
def bad_unvalidated(user_text: str):
    openai.chat(user_text)


# ok: llm-injection-missing-input-validation
def ok_validated(user_text: str):
    if len(user_text) > 2000:
        raise ValueError("too long")
    openai.chat(user_text)


# E ─────────────────────────────────────────────────────────────────────────
def bad_system_prompt(user_text):
    # ruleid: llm-injection-system-prompt-from-user
    return [{"role": "system", "content": user_text}]


def ok_system_prompt():
    # ok: llm-injection-system-prompt-from-user
    return [{"role": "system", "content": "You are a helpful assistant."}]


# F ─────────────────────────────────────────────────────────────────────────
# ruleid: llm-client-hardcoded-api-key
openai.api_key = "sk-live-abcdefghijklmnopqrstuvwxyz0123456789"

# ok: llm-client-hardcoded-api-key
openai.api_key = "sk-placeholder-not-a-real-key"
