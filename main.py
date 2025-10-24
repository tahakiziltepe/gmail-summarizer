from src.auth import get_gmail_service
from src.config import load_rules
from src.gmail_service import GmailService
from src.processing import EmailProcessor

def main():
    """
    Main entry point of the application.
    Initializes modules and triggers the email processing flow.
    """
    print("Starting Gmail Automation System...")
    try:
        # Step 1: Load configuration rules.
        rules = load_rules()
        if not rules:
            print("No rules found. Please check the 'filters.yaml' file.")

        # Step 2: Initialize the Gmail API service.
        google_service = get_gmail_service()
        
        # Step 3: Create the Gmail service layer.
        gmail_service = GmailService(google_service)
        
        # Step 4: Initialize the email processor with the service and rules.
        processor = EmailProcessor(gmail_service, rules)
        
        # Step 5: Start processing emails.
        processor.process_emails()
        
        print("Processing completed.")

    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == '__main__':
    main()
