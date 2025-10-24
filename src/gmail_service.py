import base64
from googleapiclient.errors import HttpError

class GmailService:
    """
    Manages all operations related to the Gmail API.
    This class abstracts API calls and simplifies email operations.
    """
    def __init__(self, service):
        """
        Initializes the GmailService.

        Args:
            service: Google API client resource.
        """
        self.service = service

    def get_unread_messages(self, query='is:unread newer_than:7d'):
        """
        Lists unread emails that match the specified query.

        Args:
            query (str): Gmail search query to filter emails.

        Returns:
            list: A list of found email messages or an empty list.
        """
        try:
            results = self.service.users().messages().list(userId='me', labelIds=['INBOX'], q=query).execute()
            return results.get('messages', [])
        except HttpError as error:
            print(f"An error occurred while fetching emails: {error}")
            return []

    def _decode_message_part(self, part):
        """
        Decodes the content of an email part from base64.
        Recursively processes multipart messages.
        """
        body = ""
        if part.get("body") and part.get("body").get("data"):
            data = part.get("body").get("data")
            body = base64.urlsafe_b64decode(data).decode("utf-8", errors='ignore')
        
        if "parts" in part:
            for sub_part in part["parts"]:
                body += self._decode_message_part(sub_part)
        
        return body

    def get_message_details(self, message_id):
        """
        Retrieves details such as sender, subject, date, and body of a specific email.

        Args:
            message_id (str): The ID of the email to fetch details for.

        Returns:
            dict: A dictionary containing 'sender', 'subject', 'date', and 'body' keys.
        """
        try:
            # 'full' format also includes the email body.
            msg = self.service.users().messages().get(userId='me', id=message_id, format='full').execute()
            
            payload = msg.get('payload', {})
            headers = payload.get('headers', [])
            
            details = {
                'subject': next((h['value'] for h in headers if h['name'].lower() == 'subject'), ''),
                'sender': next((h['value'] for h in headers if h['name'].lower() == 'from'), ''),
                'date': next((h['value'] for h in headers if h['name'].lower() == 'date'), ''),
                'body': ''
            }
            # Get and decode the email body
            if "parts" in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain':
                        details['body'] = self._decode_message_part(part)
                        break # Exit loop once plain text content is found
                # If plain text is absent, search for HTML content (optional)
                if not details['body']:
                     for part in payload['parts']:
                        if part['mimeType'] == 'text/html':
                            details['body'] = self._decode_message_part(part)
                            break
            else:
                # For non-multipart emails
                details['body'] = self._decode_message_part(payload)

            return details
        except HttpError as error:
            print(f"An error occurred while fetching email details: {error}")
            return {'sender': '', 'subject': '', 'date': '', 'body': ''}

    def get_or_create_labels(self, label_names):
        """
        Retrieves IDs for the given label names. Creates labels if they do not exist.

        Args:
            label_names (list): Names of labels to fetch or create IDs for.

        Returns:
            dict: A mapping from label names to their IDs.
        """
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            existing_labels = {label['name']: label['id'] for label in labels}
            
            label_map = {}
            for name in set(label_names):
                if name in existing_labels:
                    label_map[name] = existing_labels[name]
                else:
                    print(f"Label '{name}' not found, creating...")
                    label_body = {
                        'name': name,
                        'labelListVisibility': 'labelShow',
                        'messageListVisibility': 'show' 
                    }
                    created_label = self.service.users().labels().create(userId='me', body=label_body).execute()
                    label_map[name] = created_label['id']
            return label_map
        except HttpError as error:
            print(f"An error occurred while managing labels: {error}")
            return {}

    def modify_message_labels(self, message_id, add_label_ids, remove_label_ids):
        """
        Modifies an email's labels (add/remove).

        Args:
            message_id (str): ID of the email to modify.
            add_label_ids (list): List of label IDs to add.
            remove_label_ids (list): List of label IDs to remove.
        """
        try:
            modify_body = {
                'addLabelIds': add_label_ids,
                'removeLabelIds': remove_label_ids
            }
            self.service.users().messages().modify(userId='me', id=message_id, body=modify_body).execute()
        except HttpError as error:
            print(f"An error occurred while modifying email labels: {error}")
