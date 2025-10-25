import os
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from src.gemini_service import GeminiService
from src.notifier import get_notifier
from src.config import load_categories

class EmailProcessor:
    """
    Processes emails according to predefined rules.
    """
    def __init__(self, gmail_service, rules):
        """
        Initializes the EmailProcessor.

        Args:
            gmail_service (GmailService): Service object for Gmail API operations.
            rules (list): List of email filtering rules.
        """
        self.gmail_service = gmail_service
        self.rules = rules
        self.gemini_service = GeminiService()
        self.categories = load_categories()  # Mapping: key -> label name
        try:
            self.notifier = get_notifier()
        except ValueError as e:
            print(f"ERROR: Notification system could not be initialized: {e}")
            self.notifier = None
        
        self.label_map = self._prepare_labels()

    def _prepare_labels(self):
        """
        Retrieves or creates IDs for all labels used in the rules and categories.
        """
        if not self.rules:
            # Still consider category labels even if no rules
            rule_labels = []
        else:
            rule_labels = [rule['label'] for rule in self.rules if 'label' in rule]
        category_labels = list(set(self.categories.values())) if self.categories else []
        label_names = list(set(rule_labels + category_labels))
        if not label_names:
            return {}
        return self.gmail_service.get_or_create_labels(label_names)

    def _matches_rule(self, email_details, rule):
        """
        Checks whether an email matches a specific rule.
        """
        sender = email_details.get('sender', '').lower()
        subject = email_details.get('subject', '').lower()
        rule_sender = rule.get('sender', '').lower()
        rule_subject = rule.get('subject', '').lower()
        sender_filter = rule.get('sender_filter', 'contains')
        subject_filter = rule.get('subject_filter', 'contains')

        sender_match = not rule_sender or \
                       (sender_filter == 'equals' and rule_sender == sender) or \
                       (sender_filter == 'contains' and rule_sender in sender)
        subject_match = not rule_subject or \
                        (subject_filter == 'equals' and rule_subject == subject) or \
                        (subject_filter == 'contains' and rule_subject in subject)
        return sender_match and subject_match

    def _format_date(self, date_str: str) -> str:
        """Converts the Gmail 'Date' header to local format (TR default): DD.MM.YYYY HH:MM.
        The timezone can be specified via the LOCAL_TIMEZONE environment variable (default Europe/Istanbul)."""
        try:
            if not date_str:
                return "No Date"
            dt = parsedate_to_datetime(date_str)
            if dt is None:
                return date_str
            # Target timezone
            tz_name = os.getenv("LOCAL_TIMEZONE", "Europe/Istanbul")
            try:
                tz = ZoneInfo(tz_name)
            except Exception:
                tz = ZoneInfo("UTC")
            # Assume UTC if source tz is unknown
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=ZoneInfo("UTC"))
            local_dt = dt.astimezone(tz)
            return local_dt.strftime("%d.%m.%Y %H:%M")
        except Exception:
            return date_str or "No Date"

    def _escape_markdown_v2(self, text):
        """Escape special characters for Telegram MarkdownV2."""
        escape_chars = r'_*[]()~`>#+-=|{}.!'
        return "".join(f"\\{char}" if char in escape_chars else char for char in str(text))

    def _format_telegram_message(self, details, summary, moved_label_name=None):
        """Create a Telegram message in MarkdownV2 format."""
        sender = self._escape_markdown_v2(details.get('sender', 'Unknown'))
        subject = self._escape_markdown_v2(details.get('subject', 'No Subject'))
        date_text = self._escape_markdown_v2(self._format_date(details.get('date', '')))
        summary_text = self._escape_markdown_v2(summary)

        message = (
            f"*📨 New E\\-mail Summary*\n\n"
            f"*👨🏻‍💻 Sender:*\n{sender}\n\n"
            f"*📌 Subject:*\n{subject}\n\n"
            f"*📅 Date:* {date_text}\n\n"
            f"*✏️ Summary:*\n{summary_text}\n\n"
        )

        if moved_label_name:
            label_text = self._escape_markdown_v2(moved_label_name)
            message += f"*📁 Target Folder:*\n{label_text}\n\n"
        
        return message

    def _format_empty_message_notification(self, details, moved_label_name=None):
        """Informational message for emails moved upon rule match (MarkdownV2)."""
        sender = self._escape_markdown_v2(details.get('sender', 'Unknown'))
        subject = self._escape_markdown_v2(details.get('subject', 'No Subject'))
        date_text = self._escape_markdown_v2(self._format_date(details.get('date', '')))
        
        message = (
            f"*📨 New E\\-mail Summary*\n\n"
            f"*👨🏻‍💻 Sender:*\n{sender}\n\n"
            f"*📌 Subject:*\n{subject}\n\n"
            f"*📅 Date:* {date_text}\n\n"
            f"*⚠️ E\\-mail content is empty or could not be retrieved\\. Summary is not available\\.*"
        )

        if moved_label_name:
            label_text = self._escape_markdown_v2(moved_label_name)
            message += f"*📁 Target Folder:*\n{label_text}\n\n"
            
        return message

    def process_emails(self):
        """
        Retrieves unread emails and processes them according to the rules.
        """
        unread_messages = self.gmail_service.get_unread_messages()
        if not unread_messages:
            if self.notifier:
                self.notifier.send("No new e\\-mail found\\.")
            print('No new emails to process.')
            return

        print(f'Processing: {len(unread_messages)} unread email(s) found...\n' + '='*50)
        
        for message in unread_messages:
            message_id = message['id']
            details = self.gmail_service.get_message_details(message_id)
            
            print(f"From: {details['sender']}\nSubject: {details['subject']}")

            # Always obtain the summary if possible
            email_body = details.get('body')
            summary = ""
            if email_body and email_body.strip():
                print("--> Sending to Gemini for summarization...")
                summary = self.gemini_service.summarize_text(email_body)
                print(f"Summary:\n{summary}")
            else:
                print("--> Email body is empty or could not be retrieved; cannot summarize.")

            target_label_name = None
            rule_matched = False
            predicted_label_name = None
            for rule in self.rules:
                if self._matches_rule(details, rule):
                    target_label_name = rule['label']
                    rule_matched = True
                    break

            # If no rule matched, apply content-based classification (fallback)
            if not rule_matched and email_body and email_body.strip() and self.categories:
                predicted_key = self.gemini_service.classify_text(email_body, list(self.categories.keys()))
                if predicted_key:
                    predicted_label_name = self.categories.get(predicted_key)
                    if predicted_label_name:
                        target_label_name = predicted_label_name
            
            # Send notification
            if self.notifier:
                if summary:
                    telegram_message = self._format_telegram_message(details, summary, target_label_name)
                    self.notifier.send(telegram_message)
                else:
                    empty_message_msg = self._format_empty_message_notification(details, target_label_name)
                    self.notifier.send(empty_message_msg)

            # Labeling and marking as read
            if rule_matched and target_label_name:
                target_label_id = self.label_map.get(target_label_name)
                if target_label_id:
                    print(f"--> Rule matched. Moving to label '{target_label_name}'...")
                    self.gmail_service.modify_message_labels(
                        message_id,
                        add_label_ids=[target_label_id],
                        remove_label_ids=['INBOX', 'UNREAD']
                    )
                    print("--> Move completed and marked as read.")
                else:
                    print(f"--> ERROR: Label '{target_label_name}' not found. Skipping.")
            elif target_label_name:
                # Classified but no rule matched: move accordingly
                target_label_id = self.label_map.get(target_label_name)
                if target_label_id:
                    print(f"--> Classified. Moving to label '{target_label_name}'...")
                    self.gmail_service.modify_message_labels(
                        message_id,
                        add_label_ids=[target_label_id],
                        remove_label_ids=['INBOX', 'UNREAD']
                    )
                    print("--> Move completed and marked as read.")
                else:
                    print(f"--> ERROR: Classified label '{target_label_name}' not found. Skipping move.")
                    # Mark as read even if move failed
                    self.gmail_service.modify_message_labels(
                        message_id,
                        add_label_ids=[],
                        remove_label_ids=['UNREAD']
                    )
                    print("--> Email marked as read.")
            else:
                # Mark as read even if no rule matched
                self.gmail_service.modify_message_labels(
                    message_id,
                    add_label_ids=[],
                    remove_label_ids=['UNREAD']
                )
                print("--> Email marked as read.")
            
            print('='*50 + '\n')