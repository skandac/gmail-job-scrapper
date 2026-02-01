import base64
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


def get_header(msg: dict, name: str) -> str:
    headers = msg.get("payload", {}).get("headers", [])
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def get_body_text(msg: dict) -> str:
    payload = msg.get("payload", {})

    # Collect all text parts, preferring plain text
    texts = []
    _extract_parts(payload, texts)

    # Prefer plain text over HTML
    plain = [t for t in texts if t[0] == "text/plain"]
    if plain:
        return plain[0][1]
    html = [t for t in texts if t[0] == "text/html"]
    if html:
        return _strip_html(html[0][1])
    return ""


def _extract_parts(part: dict, results: list):
    mime = part.get("mimeType", "")
    data = part.get("body", {}).get("data")

    if data and mime in ("text/plain", "text/html"):
        text = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        results.append((mime, text))

    for sub in part.get("parts", []):
        _extract_parts(sub, results)


def _strip_html(html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&#\d+;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


SOURCE_DOMAINS = {
    "greenhouse.io": "Greenhouse",
    "lever.co": "Lever",
    "workday.com": "Workday",
    "myworkday.com": "Workday",
    "ashbyhq.com": "Ashby",
    "smartrecruiters.com": "SmartRecruiters",
    "icims.com": "iCIMS",
    "jobvite.com": "Jobvite",
    "taleo.net": "Taleo",
    "successfactors.com": "SAP SuccessFactors",
    "breezy.hr": "Breezy",
    "recruitee.com": "Recruitee",
    "jazz.co": "JazzHR",
    "applytojob.com": "ApplyToJob",
    "dover.com": "Dover",
    "ripplematch.com": "RippleMatch",
    "handshake.com": "Handshake",
    "wellfound.com": "Wellfound",
    "hired.com": "Hired",
}


def detect_source(from_addr: str, body: str) -> str:
    from_lower = from_addr.lower()
    for domain, name in SOURCE_DOMAINS.items():
        if domain in from_lower:
            return name
    body_lower = body[:3000].lower()
    for domain, name in SOURCE_DOMAINS.items():
        if domain in body_lower:
            return name
    return "Direct"


# ── Company extraction ───────────────────────────────────────────────────────

GENERIC_SENDER_NAMES = {
    "no-reply", "noreply", "careers", "jobs", "recruiting", "talent",
    "notifications", "team", "hiring", "hr", "do not reply", "donotreply",
    "no reply", "info", "support", "hello", "apply", "recruitment",
}

# Suffixes to strip from display names like "MathWorks Careers" -> "MathWorks"
DISPLAY_NAME_SUFFIXES = re.compile(
    r"\s+(?:Careers|Recruiting|Recruitment|Talent|Hiring|Jobs|HR|Team|"
    r"Notifications|No-?Reply|Staffing)\s*$",
    re.IGNORECASE,
)

SUBJECT_COMPANY_PATTERNS = [
    # "Your application to Google" / "Your application at Google"
    r"(?:application|applied)\s+(?:to|at|with|for)\s+(.+?)(?:\s*[-–—|!]|\s+(?:has|was|is|for the|$))",
    # "You applied to Google"
    r"you applied to\s+(.+?)(?:\s*[-–—|!]|\s+(?:has|was|is|$))",
    # "Google - Application Received" or "Google | Thanks for applying"
    r"^(.+?)\s*[-–—|:]\s*(?:application|thank|thanks|we received|confirming|your|next steps)",
    # "Thank you for applying to Google"
    r"(?:thank you|thanks)\s+for\s+(?:applying|your (?:interest|application))\s+(?:to|at|with)\s+(.+?)(?:\s*[!.,?]|$)",
    # "Thanks for your interest in Google"
    r"(?:thank you|thanks)\s+for\s+your\s+interest\s+in\s+(.+?)(?:\s*[!.,?]|$)",
    # "Application received - Google"
    r"(?:application\s+(?:received|confirmed|submitted))\s*[-–—|:]\s*(.+?)(?:\s*[!.,]|$)",
]

BODY_COMPANY_PATTERNS = [
    # "MathWorks has received" / "eBay would like to move forward"
    r"([A-Z][A-Za-z0-9&.'\s]{1,40}?)\s+(?:has received|received the|would like to|has reviewed|reviewed your|is pleased|is excited|wants to move)",
    r"(?:thank(?:s| you)\s+for\s+(?:applying|your (?:interest|application))\s+(?:to|at|with))\s+(.+?)(?:[!.,;\n?])",
    r"(?:application\s+(?:to|at|with|for))\s+(.+?)(?:\s+(?:has been|was|is)|[.,;\n])",
    r"(?:interest in (?:joining|working at|a position at))\s+(.+?)(?:[.,;\n!])",
    r"(?:team at|join)\s+(.+?)(?:[.,;\n!])",
    r"(?:at|with|from)\s+([A-Z][A-Za-z0-9\s&.']+?)(?:\s+(?:and we|we have|has received|received your|confirms|is pleased))",
    # "position: ... at Google" or "role at Google"
    r"(?:position|role|opportunity)\s+at\s+(.+?)(?:[.,;\n!])",
    # "Google would like to move forward"
    r"([A-Z][A-Za-z0-9&.'\s]{1,40}?)\s+(?:would like to|wants to|is interested in)\s+(?:move forward|proceed|schedule|connect)",
]


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    # Remove trailing prepositions/articles
    text = re.sub(r"\s+(?:the|a|an|to|at|for|in|on|with)\s*$", "", text, flags=re.IGNORECASE)
    return text[:120] if text else ""


def extract_company(from_addr: str, subject: str, body: str) -> str:
    # 1. Try subject line patterns first (most reliable)
    for pattern in SUBJECT_COMPANY_PATTERNS:
        m = re.search(pattern, subject, re.IGNORECASE)
        if m:
            company = _clean(m.group(1))
            if len(company) > 1 and company.lower() not in GENERIC_SENDER_NAMES:
                return company

    # 2. Try "From" display name
    display_match = re.match(r"^(.+?)\s*<", from_addr)
    if display_match:
        name = display_match.group(1).strip().strip('"').strip("'")
        # Strip generic suffixes: "MathWorks Careers" -> "MathWorks"
        name = DISPLAY_NAME_SUFFIXES.sub("", name).strip()
        if name.lower() not in GENERIC_SENDER_NAMES and len(name) > 1:
            return name

    # 3. Try body patterns
    clean_body = body[:2000]
    for pattern in BODY_COMPANY_PATTERNS:
        m = re.search(pattern, clean_body, re.IGNORECASE)
        if m:
            company = _clean(m.group(1))
            if len(company) > 1 and company.lower() not in GENERIC_SENDER_NAMES:
                return company

    return "Unknown Company"


# ── Role extraction ──────────────────────────────────────────────────────────

ROLE_PATTERNS = [
    # "application for the Software Engineer in Test Intern - EDG, (36437) position"
    r"application for\s+(?:the\s+)?(.+?)\s*(?:,\s*\(?\d+\)?)?\s+position",
    # "for the Software Engineer position/role"
    r"for the\s+(.+?)\s+(?:position|role|opening|job)",
    # "application for Software Engineer"
    r"application for\s+(?:the\s+)?(?:position of\s+)?(.+?)(?:\s+(?:position|role|at|with)|[.,;\n])",
    # "applied for Software Engineer"
    r"applied (?:for|to)\s+(?:the\s+)?(?:position of\s+)?(.+?)(?:\s+(?:position|role|at|with)|[.,;\n])",
    # "position: Software Engineer" or "role: Software Engineer"
    r"(?:position|role|job title)\s*[:]\s*(.+?)(?:[.,;\n]|$)",
    # "for the position: 2026 Software Engineering Intern"
    r"(?:the position|the role)\s*[:]\s*(.+?)(?:[.,;\n]|$)",
    # "regarding your Software Engineer application"
    r"regarding (?:your|the)\s+(.+?)\s+(?:application|candidacy)",
    # "interest in the Software Engineer"
    r"interest in (?:the\s+)?(.+?)(?:\s+(?:position|role|opening|at|with)|[.,;\n])",
    # "move forward with next steps for the position: 2026 Software Engineering Intern"
    r"(?:next steps|move forward)\s+(?:for|with)\s+(?:the\s+)?(?:position\s*[:]\s*)?(.+?)(?:[.,;\n]|$)",
    # Subject: "Software Engineer - Company" (role before dash)
    r"^(.+?)\s*[-–—|]\s*[A-Z]",
]

ROLE_BLACKLIST = {
    "your", "the", "this", "a", "an", "our", "my", "that", "it",
    "unknown", "position", "role", "job", "opening",
}

# Clean up extracted role text
ROLE_CLEANUP = re.compile(r"\s*[-–—]\s*(?:EDG|REQ|ID)?\s*,?\s*\(?\d+\)?\.?\s*$", re.IGNORECASE)


def extract_role(subject: str, body: str) -> str:
    # Try subject first, then body
    for text in [subject, body[:2000]]:
        for pattern in ROLE_PATTERNS:
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                role = _clean(m.group(1))
                # Strip trailing job IDs like "- EDG, (36437)"
                role = ROLE_CLEANUP.sub("", role).strip()
                first_word = role.split()[0].lower() if role else ""
                if len(role) > 3 and first_word not in ROLE_BLACKLIST:
                    return role
    return "Unknown Role"


# ── Main parse function ──────────────────────────────────────────────────────

def parse_email(msg: dict) -> dict | None:
    email_id = msg.get("id", "")
    subject = get_header(msg, "Subject")
    from_addr = get_header(msg, "From")
    date_str = get_header(msg, "Date")
    body = get_body_text(msg)

    if not email_id:
        return None

    try:
        applied_date = parsedate_to_datetime(date_str)
    except Exception:
        applied_date = datetime.now(timezone.utc)

    source = detect_source(from_addr, body)
    company = extract_company(from_addr, subject, body)
    role = extract_role(subject, body)

    return {
        "email_id": email_id,
        "company_name": company,
        "role": role,
        "applied_date": applied_date,
        "status": "applied",
        "source": source,
    }
