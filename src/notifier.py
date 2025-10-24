import abc
import os
import requests
from dotenv import load_dotenv

class Notifier(abc.ABC):
    """
    Abstract base class (interface) for all notification senders.
    """
    @abc.abstractmethod
    def send(self, message: str) -> bool:
        """
        Accepts a message and sends it to the respective channel.
        """
        pass

class TelegramNotifier(Notifier):
    """Sends notifications via Telegram."""
    def __init__(self):
        load_dotenv()
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        
        if not self.token or self.token == "YOUR_TELEGRAM_BOT_TOKEN":
            raise ValueError("TELEGRAM_BOT_TOKEN not found or not set in the .env file.")
        if not self.chat_id or self.chat_id == "YOUR_TELEGRAM_CHAT_ID":
            raise ValueError("TELEGRAM_CHAT_ID not found or not set in the .env file.")

    def send(self, message: str) -> bool:
        """
        Sends the given message to Telegram.

        Args:
            message (str): Message to send in MarkdownV2 format.

        Returns:
            bool: True if the message was sent successfully; otherwise False.
        """
        print("--> Sending Telegram notification...")
        api_url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "MarkdownV2",
            "disable_web_page_preview": True,
        }
        
        try:
            response = requests.post(api_url, data=payload, timeout=20)
            response.raise_for_status() 
            print("--> Telegram notification sent successfully.")
            return True
        except requests.exceptions.RequestException as e:
            print(f"--> ERROR: Failed to send message to Telegram. Error: {e}")
            if e.response is not None:
                print(f"--> Server response: {e.response.text}")
            return False
        except Exception as e:
            print(f"--> ERROR: An unexpected error occurred while sending to Telegram: {e}")
            return False

def get_notifier() -> Notifier:
    """
    Returns the appropriate notifier instance based on configuration.
    Currently supports only Telegram.
    """
    return TelegramNotifier()
