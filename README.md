#Inbox Detox: Automated Gmail Cleanup Dashboard

An end-to-end data processing tool and interactive dashboard designed to identify, analyze, and manage marketing emails and spam directly from your Gmail inbox.

#Overview

Inbox Detox leverages the Gmail API to securely scan incoming messages, utilizing Regular Expressions to extract hidden unsubscription headers (`List-Unsubscribe`). It structures this raw metadata into a local SQLite database and provides a sleek, interactive Streamlit frontend for users to execute both web-based and automated API-driven unsubscriptions.

#Key Features

* **Secure API Integration:** Utilizes OAuth 2.0 and the Google Client Library for secure, read-only and send-only access to Gmail.
* **Intelligent Parsing:** Implements RegEx to parse malformed HTTP and `mailto` headers accurately, preventing application crashes.
* **Data Persistence:** Uses SQLite to store unsubscription records, preventing duplicate API calls and tracking user actions over time.
* **Automated Unsubscription:** Automatically dispatches SMTP requests via the Gmail API for senders requiring email-based unsubscription.
* **Interactive Analytics UI:** A responsive Streamlit dashboard featuring data tables, metric summaries, and action-oriented expander components.

#Technology Stack

* **Backend / Logic:** Python 3.x
* **Frontend:** Streamlit, Custom HTML/CSS
* **Database:** SQLite3
* **Data Manipulation:** Pandas
* **Third-Party APIs:** Google Workspace (Gmail API)

#Local Setup & Installation

#Clone the Repository
```bash
git clone [https://github.com/your-username/gmail-inbox-detox.git](https://github.com/your-username/gmail-inbox-detox.git)
cd gmail-inbox-detox