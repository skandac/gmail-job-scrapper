# Gmail Job Application Scraper

Automatically scans your Gmail for job application confirmation emails and tracks them in a dashboard. Extracts company name, role, source (ATS platform), and date from emails sent by recruiting platforms like Greenhouse, Lever, Workday, Ashby, RippleMatch, and more.

## Architecture

- **Backend**: FastAPI + SQLite + Google OAuth2 + Gmail API
- **Frontend**: React (Vite) with a sortable, filterable dashboard

## Setup

### 1. Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project (or select an existing one)
3. Enable the **Gmail API** at [APIs & Services > Library](https://console.cloud.google.com/apis/library/gmail.googleapis.com)
4. Go to **APIs & Services > Credentials** and create an **OAuth 2.0 Client ID** (Web application)
5. Add `http://localhost:8000/auth/callback` as an authorized redirect URI
6. Go to **APIs & Services > OAuth consent screen > Audience** and add your email as a test user

### 2. Backend

```bash
cd backend
cp .env.example .env
# Edit .env with your Google OAuth client ID and secret
pip install -r requirements.txt
uvicorn main:app --reload
```

The API runs at `http://localhost:8000`.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

The UI runs at `http://localhost:5173`.

## Usage

1. Open `http://localhost:5173`
2. Click **Sign in with Google** and authorize Gmail access
3. Click **Scan Gmail** to fetch application emails
4. View, filter, and sort your applications in the dashboard
5. Update application status (Applied / Interviewing / Offered / Rejected) from the table

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/auth/login` | Get Google OAuth URL |
| GET | `/auth/callback` | OAuth callback (redirects to frontend) |
| GET | `/auth/status` | Check authentication status |
| POST | `/scan?after_date=2025/08/01` | Scan Gmail for application emails |
| GET | `/applications?page=1&per_page=20&status=&source=&search=` | List applications (paginated) |
| GET | `/applications/stats` | Get counts by status and source |
| PATCH | `/applications/{id}?status=interviewing` | Update application status |
| DELETE | `/applications/{id}` | Delete an application |

## What It Detects

**Subject patterns**: "application received", "thank you for applying", "next steps", "your application to", "coding challenge", and more.

**ATS platforms**: Greenhouse, Lever, Workday, Ashby, SmartRecruiters, iCIMS, Jobvite, Taleo, RippleMatch, Handshake, and others.

**Sender patterns**: Emails from `careers@`, `recruiting@`, `talent@`, `noreply@` addresses containing application-related keywords.

## Project Structure

```
├── backend/
│   ├── main.py              # FastAPI routes
│   ├── database.py          # SQLAlchemy models
│   ├── gmail_client.py      # OAuth2 + Gmail API search
│   ├── parser.py            # Email parsing (company, role, source)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx
    │   └── components/
    │       ├── Dashboard.jsx
    │       └── ApplicationTable.jsx
    ├── index.html
    ├── vite.config.js
    └── package.json
```
