from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from database import JobApplication, get_db, init_db
from gmail_client import exchange_code, fetch_application_emails, get_auth_url, get_credentials
from parser import parse_email

app = FastAPI(title="Gmail Job Application Scraper")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


# ── Auth ─────────────────────────────────────────────────────────────────────

@app.get("/auth/login")
def login():
    return {"auth_url": get_auth_url()}


@app.get("/auth/callback")
def auth_callback(code: str):
    exchange_code(code)
    return RedirectResponse("http://localhost:5173?auth=success")


@app.get("/auth/status")
def auth_status():
    creds = get_credentials()
    return {"authenticated": creds is not None and creds.valid}


# ── Scan ─────────────────────────────────────────────────────────────────────

@app.post("/scan")
def scan_emails(after_date: str = Query(default="2025/08/01"), db: Session = Depends(get_db)):
    creds = get_credentials()
    if not creds or not creds.valid:
        raise HTTPException(status_code=401, detail="Not authenticated. Please login via /auth/login first.")

    emails = fetch_application_emails(creds, after_date=after_date)
    new_count = 0

    for msg in emails:
        parsed = parse_email(msg)
        if not parsed:
            continue
        exists = db.query(JobApplication).filter_by(email_id=parsed["email_id"]).first()
        if exists:
            continue
        app_record = JobApplication(**parsed)
        db.add(app_record)
        new_count += 1

    db.commit()
    return {"scanned": len(emails), "new_applications": new_count}


# ── Applications CRUD ────────────────────────────────────────────────────────

@app.get("/applications")
def list_applications(
    status: str | None = None,
    source: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(JobApplication)
    if status:
        q = q.filter(JobApplication.status == status)
    if source:
        q = q.filter(JobApplication.source == source)
    if search:
        pattern = f"%{search}%"
        q = q.filter(
            JobApplication.company_name.ilike(pattern) | JobApplication.role.ilike(pattern)
        )
    total = q.count()
    offset = (page - 1) * per_page
    applications = q.order_by(JobApplication.applied_date.desc()).offset(offset).limit(per_page).all()
    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
        "data": [
            {
                "id": a.id,
                "company_name": a.company_name,
                "role": a.role,
                "applied_date": a.applied_date.isoformat() if a.applied_date else None,
                "status": a.status,
                "email_id": a.email_id,
                "source": a.source,
            }
            for a in applications
        ],
    }


@app.get("/applications/stats")
def application_stats(db: Session = Depends(get_db)):
    total = db.query(JobApplication).count()

    status_counts = {}
    for s in ["applied", "interviewing", "offered", "rejected"]:
        status_counts[s] = db.query(JobApplication).filter(JobApplication.status == s).count()

    source_counts = {}
    sources = db.query(JobApplication.source).distinct().all()
    for (src,) in sources:
        source_counts[src] = db.query(JobApplication).filter(JobApplication.source == src).count()

    return {"total": total, "by_status": status_counts, "by_source": source_counts}


@app.patch("/applications/{app_id}")
def update_application(app_id: int, status: str = Query(...), db: Session = Depends(get_db)):
    app_record = db.query(JobApplication).filter_by(id=app_id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found")
    app_record.status = status
    db.commit()
    return {"id": app_record.id, "status": app_record.status}


@app.delete("/applications/{app_id}")
def delete_application(app_id: int, db: Session = Depends(get_db)):
    app_record = db.query(JobApplication).filter_by(id=app_id).first()
    if not app_record:
        raise HTTPException(status_code=404, detail="Application not found")
    db.delete(app_record)
    db.commit()
    return {"deleted": True}
