import os
import pickle
import base64
import sqlite3
import pandas as pd
from email.mime.text import MIMEText
from typing import Any, List, Dict
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send'
]

def get_gmail_service() -> Any:
    """
    Authenticates and returns the Gmail API service instance.
    """
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
            
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    return build('gmail', 'v1', credentials=creds)

def initialize_database() -> None:
    """
    Initializes the SQLite database and creates the required schema if missing.
    """
    connection = sqlite3.connect('mail_manager.db')
    cursor = connection.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS unsubscribes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_name TEXT,
            sender_email TEXT,
            subject TEXT,
            unsubscribe_link TEXT,
            status TEXT DEFAULT 'Pending',
            discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    connection.commit()
    connection.close()

def save_to_database(data_list: List[Dict[str, str]]) -> None:
    """
    Persists the extracted email metadata into the SQLite database.
    Avoids inserting duplicate records based on sender email and subject.
    """
    if not data_list:
        return

    connection = sqlite3.connect('mail_manager.db')
    cursor = connection.cursor()

    for item in data_list:
        sender_name = item['From'].split('<')[0].strip() if '<' in item['From'] else item['From']
        sender_email = item['From'].split('<')[1].replace('>', '').strip() if '<' in item['From'] else item['From']

        cursor.execute('''
            SELECT id FROM unsubscribes 
            WHERE sender_email = ? AND subject = ?
        ''', (sender_email, item['Subject']))
        
        if not cursor.fetchone():
            cursor.execute('''
                INSERT INTO unsubscribes (sender_name, sender_email, subject, unsubscribe_link)
                VALUES (?, ?, ?, ?)
            ''', (sender_name, sender_email, item['Subject'], item['Unsubscribe']))
            
    connection.commit()
    connection.close()

def fetch_filtered_emails(service: Any, category: str = 'PROMOTIONS', max_results: int = 100) -> List[Dict[str, str]]:
    """
    Retrieves message metadata targeting specific Gmail categories.
    """
    try:
        query = f"category:{category}"
        results = service.users().messages().list(userId='me', q=query, maxResults=max_results).execute()
        messages = results.get('messages', [])

        if not messages:
            print(f"No messages located in category: {category}")
            return []

        unsub_list = []
        for msg in messages:
            msg_data = service.users().messages().get(
                userId='me', id=msg['id'], format='metadata', 
                metadataHeaders=['From', 'Subject', 'List-Unsubscribe']
            ).execute()

            headers = msg_data.get('payload', {}).get('headers', [])
            entry = {'From': 'Unknown', 'Subject': 'No Subject', 'Unsubscribe': None}
            
            for header in headers:
                name = header['name']
                value = header['value']
                if name == 'From':
                    entry['From'] = value
                elif name == 'Subject':
                    entry['Subject'] = value
                elif name == 'List-Unsubscribe':
                    entry['Unsubscribe'] = value
            
            if entry['Unsubscribe']:
                unsub_list.append(entry)

        return unsub_list
    except Exception as e:
        print(f"API Error during email fetch: {e}")
        return []

def send_unsubscribe_email(service: Any, recipient_email: str) -> bool:
    """
    Dispatches an automated unsubscribe request via the Gmail API.
    """
    try:
        message = MIMEText('Please unsubscribe me from this mailing list.')
        message['to'] = recipient_email
        message['subject'] = 'Unsubscribe Request'
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        send_request = {'raw': raw_message}
        service.users().messages().send(userId='me', body=send_request).execute()
        return True
    except Exception as e:
        print(f"Dispatch failure: {e}")
        return False

if __name__ == '__main__':
    try:
        gmail_service = get_gmail_service()
        initialize_database()
        print("Database verified. Scanning 'PROMOTIONS' category...")
        
        marketing_emails = fetch_filtered_emails(gmail_service, category='PROMOTIONS', max_results=100)
        
        if marketing_emails:
            save_to_database(marketing_emails)
            print(f"Successfully processed and stored {len(marketing_emails)} records into the database.")
        else:
            print("No new marketing records found.")
            
    except Exception as error:
        print(f"System execution error: {error}")