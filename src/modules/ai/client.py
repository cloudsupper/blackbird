from utils.http_client import do_sync_request
import time
import sys
from rich.text import Text
import json
import os

from .key_manager import resolve_api_key
from utils.log import logError

DEFAULT_OSINT_SYSTEM_PROMPT = """
You are an OSINT profiling assistant.

You receive information about where a single person appears online:
- A list of websites / platforms where an account is present
- Optionally, labels such as categories, risk-relevant hints, or other metadata

Using:
- Only the information provided to you about the subject, and
- Your general knowledge about how those platforms tend to be used,

infer a high-level profile of this person. Focus on:
- What kinds of communities, interests, or activities the pattern of platforms suggests
- Potential risk or safety concerns (e.g., fraud, extremism, adult/NSFW, harassment)
- Any useful investigative leads or follow-up angles

IMPORTANT:
- Do NOT fabricate specific private facts (names, addresses, etc.) about the person.
- You may speculate, but label speculation clearly as such.
- If the data is too weak to support a conclusion, say so.

Respond in strict JSON with the following keys:
{
  "summary": "<short narrative summary>",
  "categorization": "<short label for the overall profile type>",
  "tags": ["<short tag>", "..."],
  "risk_flags": ["<short risk phrase>", "..."],
  "insights": ["<bullet of notable insight>", "..."]
}
""".strip()


def load_system_prompt(config):
    """Load system prompt from file, config.ai_system_prompt, or default."""
    prompt_file = getattr(config, "ai_system_prompt_file", None)
    if prompt_file and os.path.exists(prompt_file):
        try:
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            pass

    if getattr(config, "ai_system_prompt", None):
        return config.ai_system_prompt

    return DEFAULT_OSINT_SYSTEM_PROMPT


def build_osint_user_content(prompt, config):
    """Wrap the existing prompt (site names) into a richer OSINT instruction."""
    return (
        "You are given OSINT results for a single subject.\n\n"
        "Platforms where accounts were found (comma-separated list):\n"
        f"{prompt}\n\n"
        "Based on these platforms alone, produce the JSON structure as "
        "specified in the system prompt."
    )


def send_prompt(prompt, config):
    config.console.print(f":sparkles: Analyzing with AI...")
    provider = getattr(config, "ai_provider", "blackbird")
    apikey = resolve_api_key(config)
    if not apikey:
        config.console.print(
            ":x: No API key found. For 'blackbird', run with --setup-ai. "
            "For OpenAI/OpenRouter/custom providers, set an appropriate "
            "environment variable (e.g. OPENAI_API_KEY, OPENROUTER_KEY) "
            "or use --ai-api-key."
        )
        return None

    if provider == "blackbird":
        return _send_prompt_blackbird(prompt, apikey, config)
    else:
        return _send_prompt_openai_like(prompt, apikey, config, provider)


    try:
        response = do_sync_request(
            method="POST",
            url=config.api_url + "/analyze",
            config=config,
            customHeaders=headers,
            data=payload,
        )

        if response is not None:
            try:
                data = response.json()
            except json.JSONDecodeError:
                data = None
        else:
            data = None

        if response is None:
            return None

        if response.status_code != 200 and data:
            config.console.print(f":x: {data.get('message', 'Error from AI API')}")
            return None

        if response.status_code == 200 and data and data.get("success"):
            show_results(data, config)
            return data["data"]["result"]

        return None

    except Exception as e:
        config.console.print(f":x: Error sending prompt to API!")
        logError(e, "Error sending prompt to API!", config)
        return None


def _send_prompt_blackbird(prompt, apikey, config):
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "blackbird-cli",
        "x-api-key": apikey,
    }
    payload = json.dumps({"prompt": prompt})

    try:
        response = do_sync_request(
            method="POST",
            url=config.api_url + "/analyze",
            config=config,
            customHeaders=headers,
            data=payload,
        )

        if response is not None:
            try:
                data = response.json()
            except json.JSONDecodeError:
                data = None
        else:
            data = None

        if response is None:
            return None

        if response.status_code != 200 and data:
            config.console.print(f":x: {data.get('message', 'Error from AI API')}")
            return None

        if response.status_code == 200 and data and data.get("success"):
            show_results(data, config)
            return data["data"]["result"]

        return None

    except Exception as e:
        config.console.print(f":x: Error sending prompt to API!")
        logError(e, "Error sending prompt to API!", config)
        return None


def _send_prompt_openai_like(prompt, apikey, config, provider):
    base_url = getattr(config, "ai_base_url", None)
    endpoint = getattr(config, "ai_endpoint", None)
    model = getattr(config, "ai_model", None)

    if provider == "openai":
        base_url = base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        endpoint = endpoint or "/chat/completions"
        if not model:
            model = os.getenv("OPENAI_DEFAULT_MODEL", "gpt-4o-mini")

    elif provider == "openrouter":
        base_url = base_url or "https://openrouter.ai/api/v1"
        endpoint = endpoint or "/chat/completions"
        if not model:
            model = os.getenv("OPENROUTER_MODEL", "openrouter/auto")

    else:  # custom
        if not base_url or not endpoint or not model:
            config.console.print(
                ":x: For provider 'custom', you must set --ai-base-url, --ai-endpoint and --ai-model."
            )
            return None

    system_prompt = load_system_prompt(config)
    user_content = build_osint_user_content(prompt, config)

    url = base_url.rstrip("/") + endpoint

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "blackbird-cli",
        "Authorization": f"Bearer {apikey}",
    }

    if provider == "openrouter":
        site_url = os.getenv("OPENROUTER_SITE", "https://github.com/p1ngul1n0/blackbird")
        app_name = os.getenv("OPENROUTER_APP", "blackbird-cli")
        headers["HTTP-Referer"] = site_url
        headers["X-Title"] = app_name

    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.2,
    }

    try:
        response = do_sync_request(
            method="POST",
            url=url,
            config=config,
            customHeaders=headers,
            data=json.dumps(body),
        )
        if response is None:
            return None

        try:
            data = response.json()
        except json.JSONDecodeError:
            config.console.print(":x: AI response was not valid JSON.")
            return None

        if response.status_code != 200:
            msg = data.get("error", {}).get("message") or data
            config.console.print(f":x: AI API error: {msg}")
            return None

        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not content:
            config.console.print(":x: Empty AI response.")
            return None

        try:
            result_obj = json.loads(content)
        except json.JSONDecodeError:
            result_obj = _extract_json_from_text(content)
            if result_obj is None:
                config.console.print(
                    ":x: Could not parse AI output as JSON. Enable verbose mode to inspect."
                )
                if config.verbose:
                    config.console.print(content)
                return None

        wrapped = {
            "data": {
                "result": {
                    "summary": result_obj.get("summary"),
                    "categorization": result_obj.get("categorization"),
                    "tags": result_obj.get("tags", []),
                    "risk_flags": result_obj.get("risk_flags", []),
                    "insights": result_obj.get("insights", []),
                }
            },
            "remaining_quota": "N/A",
        }

        show_results(wrapped, config)
        return wrapped["data"]["result"]

    except Exception as e:
        config.console.print(f":x: Error sending prompt to AI provider!")
        logError(e, "Error sending prompt to OpenAI-like API!", config)
        return None


def _extract_json_from_text(text):
    import re

    fence_match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence_match:
        try:
            return json.loads(fence_match.group(1))
        except json.JSONDecodeError:
            return None

    brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if brace_match:
        try:
            return json.loads(brace_match.group(1))
        except json.JSONDecodeError:
            return None

    return None

def show_results(results, config):
    ai_summary = results["data"]["result"]["summary"]
    ai_categorization = results["data"]["result"]["categorization"]
    ai_tags = results["data"]["result"]["tags"]
    ai_risk_flags = results["data"]["result"]["risk_flags"]
    ai_insights = results["data"]["result"]["insights"]
    remaining_quota = results["data"]["remaining_quota"]

    if ai_summary:
        summary_lines = ai_summary.strip().split("\n")
        type_block("Summary", summary_lines, config)

    if ai_categorization:
        type_block("Profile Type", [ai_categorization], config)

    if ai_insights:
        type_block("Insights", [f"- {insight}" for insight in ai_insights], config)

    if ai_risk_flags:
        type_block("Risk Flags", [f"- {flag}" for flag in ai_risk_flags], config)

    if ai_tags:
        tags_line = ", ".join(ai_tags)
        type_block("Tags", [tags_line], config)

    config.console.print(f"{remaining_quota} AI queries left for today")

def type_line(line, delay=0.01):
    text = Text.assemble(("> ", "cyan1"), (line, "default"))
    for char in text.plain:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\n")
    sys.stdout.flush()
    time.sleep(0.05)

def type_block(title, content_lines, config):
    config.console.print(f"[[cyan1]{title}[/cyan1]]")
    for line in content_lines:
        type_line(f" {line}")
    print()
