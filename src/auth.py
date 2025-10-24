import os.path
import pickle
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

_BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

CREDENTIALS_FILE = os.getenv('GMAIL_CREDENTIALS_FILE', os.path.join(_BASE_DIR, 'credentials.json'))
TOKEN_FILE = os.getenv('GMAIL_TOKEN_FILE', os.path.join(_BASE_DIR, 'token.pickle'))

def get_gmail_service():
    """
    Authenticates user credentials and initializes the Gmail API service.
    Creates a new token if necessary or refreshes the existing one.

    Returns:
        googleapiclient.discovery.Resource: Service object for interacting with the Gmail API.
    """
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            from google.auth.transport.requests import Request
            creds.refresh(Request())
        else:
            raise RuntimeError(
                "No valid OAuth token. Generate token.pickle locally and upload it to Secret Manager."
            )

    from googleapiclient.discovery import build
    return build("gmail", "v1", credentials=creds)
