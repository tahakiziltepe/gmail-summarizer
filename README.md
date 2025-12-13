# Gmail Email Automation (with Gemini API)

This service processes emails in your Gmail inbox based on predefined rules. For every email, it generates a concise summary using the Google Gemini API and sends a Telegram notification. If an email matches a rule, it is also moved to the configured Gmail label and marked as read.

Key features:
- Summarization for all emails: Every email is summarized via the Gemini API (English by default) and sent to Telegram.
- Rule-based labeling: If a rule matches, the email is moved to the configured Gmail label and marked as read (notification includes Sender, Subject, Date, and the moved label).
- Non-matching emails: Emails that don't match any rule are only marked as read without being moved to any label.

## Architecture
- `main.py`: Application entry point
- `src/auth.py`: Gmail OAuth 2.0 authentication
- `src/config.py`: Reads `filters.yaml`
- `src/gmail_service.py`: Gmail API operations (read, label)
- `src/processing.py`: Orchestration, rule matching, notifications/summarization
- `src/gemini_service.py`: Summarization via Gemini API
- `src/notifier.py`: Telegram notifications

## Setup
1) Gmail API credentials
- In Google Cloud Console, go to APIs & Services → Credentials → Create Credentials → OAuth client ID (Desktop app).
- Download and save as `credentials.json` in the project root.
- On first run, a browser flow will grant access and a `token.pickle` will be created.

2) Environment variables (`.env`)
```
GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
TELEGRAM_CHAT_ID="YOUR_TELEGRAM_CHAT_ID"
# Optional
LOCAL_TIMEZONE="Europe/Istanbul"
# Optional overrides (used by src/auth.py)
# GMAIL_CREDENTIALS_FILE="/app/credentials.json"
# GMAIL_TOKEN_FILE="/app/token.pickle"
```

3) Install dependencies
```
pip install -r requirements.txt
```

## Configuration
Create or edit `filters.yaml` in the project root. See `filters.yaml.example` for a starting point.

Rule schema (per item):
- `sender` (string, optional): Match against the From header
- `subject` (string, optional): Match against the Subject header
- `sender_filter` ("equals" | "contains", default "contains")
- `subject_filter` ("equals" | "contains", default "contains")
- `label` (string, required if you want the email moved)

Notes:
- Matching is case-insensitive.
- If a filter key is omitted, `contains` is assumed.

### Optional: Content-based classification (currently disabled)
Content-based auto-labeling using `categories.yaml` is temporarily disabled. This feature allowed the app to use Gemini to classify emails into categories when no `filters.yaml` rule matched. This functionality may be re-enabled in future versions.

For now, only rule-based filtering from `filters.yaml` is active.

## Usage (local)
1) Adjust rules in `filters.yaml`.
2) Run the app:
```
python main.py
```

## Behavior
- Default search query: unread emails from the last 7 days (`is:unread newer_than:7d`).
- For each email:
  - The service attempts to produce a summary using Gemini (in English).
  - A Telegram notification is sent with the summary.
  - Labeling behavior:
    1. If a `filters.yaml` rule matches, move to its label and mark as read.
    2. If no rule matches, only mark as read without moving to any label.
 - Telegram messages are sent in MarkdownV2 with proper escaping. The template text in notifications is currently English (e.g., section titles), and the summary content is also in English by default. You can customize the template in `src/processing.py`.

## Docker
A simple container build is provided via `Dockerfile`.

Build and run:
```
docker build -t gmail-summarizer .
docker run --rm \
  -e GEMINI_API_KEY=YOUR_GEMINI_API_KEY \
  -e TELEGRAM_BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN \
  -e TELEGRAM_CHAT_ID=YOUR_TELEGRAM_CHAT_ID \
  -e LOCAL_TIMEZONE=Europe/Istanbul \
  -v "$PWD/credentials.json:/app/credentials.json:ro" \
  -v "$PWD/token.pickle:/app/token.pickle:ro" \
  gmail-summarizer
```

Tip: For production, prefer storing secrets in Secret Manager and mounting/injecting them at runtime rather than baking into the image.

## Cloud Run Job (quick deploy outline)
- For quick tests you may include `credentials.json` and `token.pickle` in the image (not recommended for production). In production, use Secret Manager.
- Steps (high level):
  - Build and push the image to Artifact Registry.
  - Create or update a Cloud Run Job and set environment variables:
    - `GEMINI_API_KEY`, `TELEGRAM_*`
    - Optional: `GMAIL_CREDENTIALS_FILE=/app/credentials.json`, `GMAIL_TOKEN_FILE=/app/token.pickle`, `LOCAL_TIMEZONE`
  - Execute the job and inspect logs.

## Troubleshooting
- Missing OAuth token: If you see “No valid OAuth token. Generate token.pickle locally and upload it to Secret Manager.”, run the app locally once with `credentials.json` to generate `token.pickle`.
- Telegram errors: Ensure both `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` are set and valid.
- Gemini errors: Ensure `GEMINI_API_KEY` is set and your quota is sufficient.
- YAML format errors: Validate `filters.yaml` structure; see `filters.yaml.example` for a working template.

## Notes
- Python version: 3.12
- Default Gmail search query: `is:unread newer_than:7d`
- MarkdownV2 escaping is applied for safe Telegram rendering.

<img width="2307" height="1484" alt="mermaid-diagram-2025-12-13-165518" src="https://github.com/user-attachments/assets/9f22fc2b-3902-468d-9e3b-43ae75443afd" />

