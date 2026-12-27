# JobConnectAI 1.0.0

### AI-Powered Job Portal

JobConnectAI is an AI-powered job portal designed to connect job seekers with recruiters. It provides job management, application tracking, resume analysis, and AI-powered job matching using Google Gemini.

## Features

- **User Authentication:** Candidate and recruiter registration and login.
- **Role-Based Access Control:** Separate permissions for candidates and recruiters.
- **Job Management:** Recruiters can create, publish, update, and close job listings.
- **Job Applications:** Candidates can apply for jobs and track application status.
- **Resume Management:** Secure PDF and DOCX resume uploads.
- **AI Resume Analysis:** Analyze resumes using Google Gemini.
- **AI Job Matching:** Generate job compatibility scores.
- **AI Career Assistant:** AI-powered career guidance and assistance.
- **Database Security:** Supabase authentication, Row Level Security (RLS), and access policies.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Database | Supabase |
| Authentication | Supabase Auth |
| AI Integration | Google Gemini |
| Resume Processing | PyPDF, python-docx |
| API Testing | Pytest |
| Frontend | HTML, CSS, JavaScript |
| Deployment Target | Vercel |

## Project Structure

```text
JobConnectAI/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   └── main.py
│   ├── .env.example
│   └── requirements.txt
│
├── frontend/
│
├── database/
│   ├── policies.sql
│   └── supabase_schema.sql
│
└── tests/
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/shrawan-labs/JobConnectAI.git
cd JobConnectAI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
cd backend
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file inside the `backend/` directory using `.env.example` as a template.

Configure your own:

- Supabase URL
- Supabase API key
- Google Gemini API key
- Gemini model

Never upload `.env` or API keys to GitHub.

### 6. Run the backend

```powershell
python -m uvicorn app.main:app --reload
```

Backend runs locally at:

`http://127.0.0.1:8000`

## API Documentation

After starting the backend, access:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health Check: `http://127.0.0.1:8000/health`

## Automated Testing

Run the test suite from the backend directory:

```powershell
$env:PYTHONPATH = (Get-Location).Path
python -m pytest ../tests/ -v
```

Latest recorded test result: **54 tests passed**.

## Database

JobConnectAI uses Supabase with the following main tables:

- `profiles`
- `jobs`
- `applications`
- `resumes`

Row Level Security policies help protect user data and enforce role-based access.

## Security

- Token-based authentication
- Role-based authorization
- Private resume storage
- Resume ownership checks
- Database Row Level Security
- Environment-based secret management

## Project Status

Backend development and core functionality have been tested. Production deployment and final production security verification remain pending.

## Author

**Shrawan**

GitHub: https://github.com/shrawan-labs

## License

This project is currently published without a specified open-source license. All rights reserved by the author unless a license is added.
