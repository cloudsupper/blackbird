import os

# List directory
LIST_DIRECTORY = "data"

# Username List
USERNAME_LIST_URL = (
    "https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json"
)
USERNAME_LIST_FILENAME = "wmn-data.json"
USERNAME_LIST_PATH = os.path.join(os.getcwd(), LIST_DIRECTORY, USERNAME_LIST_FILENAME)
USERNAME_METADATA_LIST_FILENAME = "wmn-metadata.json"
USERNAME_METADATA_LIST_PATH = os.path.join(
    os.getcwd(), LIST_DIRECTORY, USERNAME_METADATA_LIST_FILENAME
)

# Email List
EMAIL_LIST_FILENAME = "email-data.json"
EMAIL_LIST_PATH = os.path.join(os.getcwd(), LIST_DIRECTORY, EMAIL_LIST_FILENAME)

# Logs
LOG_DIRECTORY = "logs"
LOG_FILENAME = "blackbird.log"
LOG_PATH = os.path.join(os.getcwd(), LOG_DIRECTORY, LOG_FILENAME)

# Assets
ASSETS_DIRECTORY = "assets"
FONTS_DIRECTORY = "fonts"
IMAGES_DIRECTORY = "img"


# PDF
FONT_REGULAR_FILE = "Montserrat-Regular.ttf"
FONT_BOLD_FILE = "Montserrat-Bold.ttf"
FONT_NAME_REGULAR = "Montserrat"
FONT_NAME_BOLD = "Montserrat-Bold"

# AI configuration defaults
# Provider:
#   - "blackbird": legacy backend using API_URL + /analyze
#   - "openai": OpenAI-compatible API using OPENAI_API_KEY / OPENAI_KEY
#   - "openrouter": OpenRouter API using OPENROUTER_KEY
#   - "custom": arbitrary OpenAI-compatible endpoint
ai_provider = "blackbird"
ai_base_url = None
ai_endpoint = None
ai_model = None

# Optional explicit API key (overrides env and legacy key file)
ai_api_key = None

# Prompt configuration
ai_system_prompt = None
ai_system_prompt_file = None

# Last AI analysis result stored for current run
ai_analysis = None
