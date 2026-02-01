import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

load_dotenv()

CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/callback")

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
TOKEN_PATH = Path(__file__).parent / "token.json"

CLIENT_CONFIG = {
    "web": {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": [REDIRECT_URI],
    }
}


def get_auth_url() -> str:
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
    flow.redirect_uri = REDIRECT_URI
    auth_url, _ = flow.authorization_url(
        access_type="offline", include_granted_scopes="true", prompt="consent"
    )
    return auth_url


def exchange_code(code: str) -> Credentials:
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
    flow.redirect_uri = REDIRECT_URI
    flow.fetch_token(code=code)
    creds = flow.credentials
    TOKEN_PATH.write_text(creds.to_json())
    return creds


def get_credentials() -> Credentials | None:
    if not TOKEN_PATH.exists():
        return None
    data = json.loads(TOKEN_PATH.read_text())
    creds = Credentials.from_authorized_user_info(data, SCOPES)
    if creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json())
    return creds


def build_gmail_service(creds: Credentials):
    return build("gmail", "v1", credentials=creds)


SEARCH_QUERIES = [
    # Application confirmations
    'subject:"application received"',
    'subject:"thank you for applying"',
    'subject:"thanks for applying"',
    'subject:"we received your application"',
    'subject:"application confirmation"',
    'subject:"your application to"',
    'subject:"your application for"',
    'subject:"your application at"',
    'subject:"application submitted"',
    'subject:"we got your application"',
    'subject:"successfully submitted"',
    'subject:"application has been received"',
    'subject:"confirming your application"',
    'subject:"has received your application"',
    'subject:"received your application"',
    # Interest / next steps
    'subject:"thank you for your interest"',
    'subject:"thanks for your interest"',
    'subject:"your recent application"',
    'subject:"you applied to"',
    'subject:"your submission"',
    'subject:"next steps"',
    'subject:"move forward"',
    'subject:"would like to move forward"',
    # Coding challenges / assessments (common in recruiting)
    'subject:"coding challenge" subject:application OR subject:intern OR subject:position',
    'subject:"coding assessment" subject:application OR subject:intern OR subject:position',
    'subject:"hackerrank" subject:application OR subject:intern OR subject:position',
    'subject:"hirevue" subject:interview',
    'subject:"codesignal"',
    'subject:"online assessment"',
    # Broader: "Careers" in sender + application keywords
    'from:careers subject:(application OR applied OR applying OR "next steps" OR "your interest")',
    'from:recruiting subject:(application OR applied OR applying OR "next steps" OR "your interest")',
    'from:talent subject:(application OR applied OR "your interest")',
    'from:noreply subject:(application OR applied OR "your interest" OR "next steps")',
    # ATS platform domains
    'from:greenhouse.io',
    'from:lever.co',
    'from:workday.com',
    'from:myworkday.com',
    'from:ashbyhq.com',
    'from:smartrecruiters.com',
    'from:icims.com',
    'from:jobvite.com',
    'from:taleo.net',
    'from:successfactors.com',
    'from:breezy.hr',
    'from:recruitee.com',
    'from:jazz.co',
    'from:applytojob.com',
    'from:dover.com',
    'from:ripplematch.com',
    'from:handshake.com',
    'from:wellfound.com',
    'from:hired.com',
]


def fetch_application_emails(creds: Credentials, after_date: str = "2025/08/01") -> list[dict]:
    service = build_gmail_service(creds)
    all_messages = []
    seen_ids = set()

    for query in SEARCH_QUERIES:
        full_query = f"{query} after:{after_date}"
        try:
            results = (
                service.users()
                .messages()
                .list(userId="me", q=full_query, maxResults=100)
                .execute()
            )
        except Exception:
            continue

        messages = results.get("messages", [])
        for msg_stub in messages:
            if msg_stub["id"] in seen_ids:
                continue
            seen_ids.add(msg_stub["id"])
            try:
                msg = (
                    service.users()
                    .messages()
                    .get(userId="me", id=msg_stub["id"], format="full")
                    .execute()
                )
                all_messages.append(msg)
            except Exception:
                continue

    return all_messages
