# Automated LinkedIn Job Outreach System

> **An intelligent automation platform for LinkedIn job searching, recruiter outreach, and application tracking.**

---

## Disclaimer

> [!CAUTION]
> This project is **strictly for educational and demonstration purposes only**.

- **Do NOT** use this tool for mass scraping, spamming, or any illegal activities
- **Respect** LinkedIn's Terms of Service at all times
- **Use responsibly** with appropriate rate limiting
- The developers are **not responsible** for any misuse of this tool

---

## Overview

A full-stack Python/Flask automation platform that demonstrates:

- **LinkedIn job post searching** using Selenium browser automation
- **Recruiter information extraction** with BeautifulSoup HTML parsing
- **Professional email generation and sending** via Gmail SMTP
- **Application tracking** with SQLite database
- **Data export** to CSV and Excel formats

---

## Tech Stack

| Technology | Purpose |
|---|---|
| **Python 3.9+** | Core language |
| **Flask** | Web framework |
| **Selenium** | Browser automation |
| **BeautifulSoup4** | HTML parsing |
| **Gmail SMTP** | Email sending |
| **SQLAlchemy** | ORM / Database |
| **SQLite** | Database |
| **Pandas** | Data export (CSV/Excel) |
| **HTML/CSS/JS** | Frontend UI |

---

## Features

| Feature | Description |
|---|---|
|  **Secure Credentials** | Credential management via environment variables or web UI |
|  **Job Search** | LinkedIn job search with keyword filtering |
|  **Recruiter Extraction** | Automated recruiter information extraction |
|  **Email Outreach** | Professional email composition with resume attachment |
|  **Dashboard** | Interactive dashboard with statistics and quick actions |
|  **Bookmarking** | Save and track interesting job postings |
|  **Data Export** | CSV and Excel export of all scraped data |
|  **History Tracking** | Full search and email history logs |
|  **Modern UI** | Dark-themed design with glassmorphism effects |
|  **Responsive** | Fully responsive design for all screen sizes |

---

## Project Structure

```
assignment/
├── app.py                  # Flask application entry point
├── config.py               # Configuration management
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore              # Git ignore rules
├── README.md               # Project documentation
│
├── database/               # Database module
│   ├── __init__.py         # SQLAlchemy models & DB operations
│   └── outreach.db         # SQLite database (auto-created)
│
├── scraper/                # LinkedIn scraper module
│   └── __init__.py         # Selenium-based LinkedIn scraper
│
├── mailer/                 # Email module
│   └── __init__.py         # Gmail SMTP email sender
│
├── static/                 # Static assets
│   ├── css/
│   │   └── style.css       # Global styles (glassmorphism theme)
│   ├── js/
│   │   └── main.js         # Frontend JavaScript
│   └── uploads/            # Resume uploads directory
│       └── .gitkeep
│
├── templates/              # Jinja2 HTML templates
│   ├── base.html           # Base template with navigation
│   ├── login.html          # Login page
│   ├── dashboard.html      # Dashboard with statistics
│   ├── upload.html         # Resume upload page
│   ├── search.html         # Job search interface
│   ├── email.html          # Email composition page
│   └── history.html        # Search & email history
│
├── exports/                # Data export directory
│   ├── .gitkeep
│   └── sample_export.csv   # Sample export format
│
└── logs/                   # Application logs
    └── .gitkeep
```

---

## Setup Instructions

### Prerequisites

Before you begin, ensure you have:

-  **Python 3.9** or higher installed
-  **Google Chrome** browser installed
-  **Gmail account** with 2-Factor Authentication enabled
-  **LinkedIn account** (active)

### Step 1: Clone the Repository

```bash
git clone https://github.com/theritikkk/assignment
cd assignment
```

### Step 2: Create Virtual Environment

```bash
# Create the virtual environment
python -m venv venv

# Activate it
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate           # Windows
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your actual credentials
nano .env    # or use any text editor
```

### Step 5: Set Up Gmail App Password

> [!IMPORTANT]
> Gmail requires an **App Password** for SMTP access. Your regular Gmail password will NOT work.

1. Go to [Google Account Settings](https://myaccount.google.com/)
2. Navigate to **Security** → **2-Step Verification** (enable if not already)
3. Scroll down to **App Passwords**
4. Select app: **Mail**, Select device: **Other** (enter "LinkedIn Outreach")
5. Click **Generate**
6. Copy the **16-character password** to your `.env` file as `GMAIL_APP_PASSWORD`

### Step 6: Run the Application

```bash
python app.py
```

The application will be available at **`http://localhost:5000`** 🎉


---

## API Endpoints

### Pages

| Method | Endpoint | Description |
|---|---|---|
| `GET/POST` | `/` | Login page |
| `GET` | `/dashboard` | Main dashboard |
| `GET/POST` | `/upload` | Resume upload |
| `GET` | `/search` | Job search page |
| `GET` | `/email` | Email composition page |
| `GET` | `/history` | Search & email history |
| `GET` | `/logout` | Logout & clear session |

### API (AJAX)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/search` | Execute LinkedIn job search |
| `POST` | `/api/send-email` | Send outreach email |
| `POST` | `/api/bookmark/<id>` | Toggle job bookmark |
| `GET` | `/export/csv` | Download data as CSV |
| `GET` | `/export/excel` | Download data as Excel |

---

## Configuration

All configuration is managed through environment variables (`.env` file) and `config.py`:

| Variable | Description | Required | Default |
|---|---|---|---|
| `SECRET_KEY` | Flask secret key for sessions | **Yes** | — |
| `FLASK_ENV` | Environment mode | No | `development` |
| `FLASK_DEBUG` | Debug mode toggle | No | `1` |
| `LINKEDIN_EMAIL` | LinkedIn login email | Optional* | — |
| `LINKEDIN_PASSWORD` | LinkedIn password | Optional* | — |
| `GMAIL_EMAIL` | Gmail address for sending | Optional* | — |
| `GMAIL_APP_PASSWORD` | Gmail App Password (16-char) | Optional* | — |
| `USER_NAME` | Your display name | No | `User` |
| `CHROME_HEADLESS` | Run Chrome in headless mode | No | `true` |

> [!NOTE]
> *Credentials marked as Optional can be provided via the web UI login form instead of the `.env` file.

---

## Security Notes

> [!WARNING]
> Always follow these security best practices:

- **Session-based storage**: Credentials entered via UI are stored in Flask's server-side session, never in the database
- **Environment variables**: Sensitive data is loaded from `.env` which is git-ignored
- **App Password**: Gmail integration uses App Passwords, not your main Google password
- **Rate limiting**: Built-in delays in both the scraper and email modules to prevent abuse
- **Email cap**: Maximum of **5 emails per session** to prevent mass-sending
- **No credential logging**: Passwords and tokens are never written to log files

---

## Database Schema

The application uses SQLite with the following tables:

### Recruiters Table
| Column | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Auto-increment ID |
| `recruiter_name` | String | Recruiter's full name |
| `company_name` | String | Company name |
| `role_name` | String | Job role/title |
| `recruiter_url` | String | LinkedIn profile URL |
| `post_url` | String | Job post URL |
| `email` | String | Contact email |
| `source_keyword` | String | Search keyword used |
| `scraped_at` | DateTime | Timestamp of scraping |
| `bookmarked` | Boolean | Bookmark status |
| `email_sent` | Boolean | Email sent status |

### Search History Table
| Column | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Auto-increment ID |
| `keyword` | String | Search keyword |
| `results_count` | Integer | Number of results found |
| `searched_at` | DateTime | Timestamp of search |

### Email Log Table
| Column | Type | Description |
|---|---|---|
| `id` | Integer (PK) | Auto-increment ID |
| `recipient_email` | String | Recipient's email |
| `recipient_name` | String | Recipient's name |
| `subject` | String | Email subject line |
| `status` | String | Send status |
| `sent_at` | DateTime | Timestamp of send |

---

## Usage Workflow

1. **Login** → Enter LinkedIn and Gmail credentials
2. **Upload Resume** → Upload your resume (PDF/DOC/DOCX)
3. **Search Jobs** → Enter keywords to search LinkedIn job posts
4. **Review Results** → Browse extracted recruiter information
5. **Bookmark** → Star interesting opportunities
6. **Send Emails** → Compose and send professional outreach emails
7. **Track Progress** → Monitor sent emails and search history
8. **Export Data** → Download results as CSV or Excel

---

## Troubleshooting

| Issue | Solution |
|---|---|
| **Chrome not found** | Install Google Chrome or set correct path |
| **ChromeDriver error** | `webdriver-manager` auto-downloads the correct version |
| **Gmail auth failed** | Ensure you're using an **App Password**, not regular password |
| **LinkedIn CAPTCHA** | Run with `CHROME_HEADLESS=false` and solve manually |
| **Import errors** | Ensure virtual environment is activated and deps installed |
| **Port 5000 in use** | Change port in `app.py` or kill the process using port 5000 |

---

## License

This project is for **educational purposes only**. Released under the [MIT License](LICENSE).

---

## 👤 Author

**Ritik Raj**

---

<div align="center">

*Built for educational purposes*

</div>
