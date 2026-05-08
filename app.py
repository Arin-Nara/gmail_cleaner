import streamlit as st
import pandas as pd
import sqlite3
import re
from typing import Any, Optional
from main import get_gmail_service, send_unsubscribe_email

def inject_custom_css() -> None:
    """
    Injects custom CSS to modernize the Streamlit interface.
    Implements card-like structures and hover effects.
    """
    st.markdown("""
        <style>
        .stMetric {
            background-color: #ffffff;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            border-left: 5px solid #ff4b4b;
        }
        @media (prefers-color-scheme: dark) {
            .stMetric {
                background-color: #1e1e27;
                border-left: 5px solid #ff4b4b;
            }
        }
        .stButton>button {
            border-radius: 6px;
            border: 1px solid #ff4b4b;
            color: #ff4b4b;
            transition: all 0.3s ease;
        }
        .stButton>button:hover {
            background-color: #ff4b4b;
            color: white;
        }
        </style>
    """, unsafe_allow_html=True)

def load_data() -> Optional[pd.DataFrame]:
    """
    Retrieves the dataset from the SQLite database.
    """
    try:
        conn = sqlite3.connect('mail_manager.db')
        df = pd.read_sql_query("SELECT * FROM unsubscribes", conn)
        conn.close()
        return df if not df.empty else None
    except sqlite3.OperationalError:
        return None

def extract_valid_url(text: str) -> Optional[str]:
    """
    Uses Regular Expressions to accurately extract the first valid HTTP/HTTPS URL 
    from a potentially malformed header string.
    """
    # Regex pattern to match http or https URLs
    url_pattern = re.compile(r'https?://[^\s<>"]+|www\.[^\s<>"]+')
    match = url_pattern.search(str(text))
    return match.group(0) if match else None

def extract_mailto(text: str) -> Optional[str]:
    """
    Extracts valid email addresses specifically for mailto links.
    """
    if "mailto:" in str(text).lower():
        email_pattern = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
        match = email_pattern.search(str(text))
        return match.group(0) if match else None
    return None

def main() -> None:
    """
    Primary execution flow for the Streamlit dashboard.
    """
    st.set_page_config(page_title="Inbox Detox", page_icon="🧹", layout="wide")
    inject_custom_css()
    
    st.title("🧹 Inbox Detox Dashboard")
    st.markdown("Filter, analyze, and remove marketing clutter using Gmail API.")
    st.divider()

    gmail_service: Any = None
    try:
        gmail_service = get_gmail_service()
    except Exception as e:
        st.error(f"Failed to authenticate with Google: {e}")
        return

    if not gmail_service:
        st.error("Authentication required to proceed.")
        return

    df = load_data()

    if df is not None:
        c1, c2, c3 = st.columns(3)
        c1.metric("Spammers Identified", len(df['sender_name'].unique()))
        c2.metric("Total Emails Captured", len(df))
        c3.metric("System Status", "Operational 🟢")
        
        st.write("") # Spacer

        tab_action, tab_data = st.tabs(["⚡ Action Center", "🗄️ Raw Database"])
        
        with tab_action:
            st.markdown("### Process Unsubscriptions")
            for index, row_data in df.iterrows():
                row: pd.Series = row_data
                
                # Using a cleaner expander header
                with st.expander(f"📥 {row.get('sender_name', 'Unknown')}  |  {row.get('subject', 'No Subject')}"):
                    st.caption(f"**From:** {row.get('sender_email', 'N/A')}  •  **Logged:** {row.get('discovered_at', 'N/A')}")
                    
                    raw_link: str = str(row.get('unsubscribe_link', ''))
                    
                    # Parse the link strictly
                    http_link = extract_valid_url(raw_link)
                    mailto_address = extract_mailto(raw_link)
                    
                    if http_link:
                        st.info("This sender uses a web-based unsubscription portal.")
                        st.link_button("🌐 Open Web Portal", http_link)
                        
                    elif mailto_address:
                        st.warning(f"Requires automated email to: {mailto_address}")
                        if st.button("✉️ Send Automated Request", key=f"btn_unsub_{index}"):
                            success: bool = send_unsubscribe_email(gmail_service, mailto_address)
                            if success:
                                st.success("Automated email successfully dispatched!")
                            else:
                                st.error("Failed to send the request. Please check API quotas.")
                    else:
                        st.error(f"Unparseable link format detected: {raw_link}")
                        
        with tab_data:
            st.dataframe(df, use_container_width=True, hide_index=True)
            
    else:
        st.info("The database is currently empty. Execute main.py to fetch new records.")

if __name__ == "__main__":
    main()