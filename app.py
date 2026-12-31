from datetime import date, datetime
import base64
import hashlib
import hmac
import html
import io
import json
from pathlib import Path
import re
import uuid
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="ប្រព័ន្ធកត់ត្រាលិខិតចេញ-ចូល",
    page_icon="📘",
    layout="wide",
)

# =========================================================
# ព័ត៌មានអង្គភាព & ឡូហ្គូ (កែតាមតម្រូវការ)
# =========================================================
ORG_NAME_KH = "សាខា ប.ស.ស. ខេត្តពោធិ៍សាត់"
ORG_LOGO_FILE = "nssf_logo.png"
ORG_LOGO_URL = "https://raw.githubusercontent.com/nssfpursat-afk/letterinout/master/nssf_logo.png"
ORG_LOGO_FALLBACK_URL = "https://raw.githubusercontent.com/nssfpursat-afk/letterinout/main/nssf_logo.png"

# =========================================================
# បញ្ជីជម្រើស Dropdown (សម្រាប់លិខិតចេញ — កែជាឈ្មោះពិតពេលក្រោយ)
# =========================================================
BLANK_OPTION = "— សូមជ្រើសរើស —"
CUSTOM_OPTION = "ផ្សេងៗ (បញ្ចូលដោយខ្លួនឯង)..."

RECEIVER_OPTIONS = [
    "នាយកដ្ឋានអធិការកិច្ចសន្តិសុខសង្គម",
    "នាយកដ្ឋានបញ្ជិកា និងភាគទាន",
    "នាយកដ្ឋានរដ្ឋបាល និងគ្រប់គ្រងធនធានមនុស្ស",
    "នាយកដ្ឋានគោលនយោបាយសន្តិសុខសង្គម",
]

SENDER_OPTIONS = [
    "រដ្ឋបាលខេត្តពោធិ៍សាត់",
    "មន្ទីរការងារ និងបណ្តុះបណ្តាលវិជ្ជាជីវៈខេត្តពោធិ៍សាត់",
]

OWNER_OPTIONS = [
    "លោក ឈន ធារ៉ា",
    "លោក ស៊ុំ សន",
    "លោក ឡុង វណ្ណនី",
    "លោកស្រី វេង វណ្ណា",
    "លោក សុន តុលា",
]

EN_MONTHS_SHORT = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}

KH_DIGITS = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")

READ_ACTIONS = {"getSettings", "listRecords", "listCorrections"}
SPINNER_MESSAGES = {
    "getSettings": "កំពុងទាញយកការកំណត់...",
    "listRecords": "កំពុងទាញយកបញ្ជីលិខិត...",
    "listCorrections": "កំពុងទាញយកសំណើកែតម្រូវ...",
    "reserveDraft": "កំពុងចេញលេខព្រាង...",
    "updateDraft": "កំពុងរក្សាទុកសេចក្តីព្រាង...",
    "confirmDraft": "កំពុងបញ្ជាក់ចុះបញ្ជីផ្លូវការ...",
    "cancelDraft": "កំពុងបោះបង់លេខព្រាង...",
    "saveSettings": "កំពុងរក្សាទុកការកំណត់...",
    "updateRecord": "កំពុងកែប្រែព័ត៌មានលិខិត...",
    "deleteRecord": "កំពុងលុបលិខិត...",
    "resolveCorrection": "កំពុងដោះស្រាយសំណើ...",
}


def to_khmer_digits(text):
    return str(text or "").translate(KH_DIGITS)


def clean_doc_number(doc_no):
    s = str(doc_no or "").strip()
    s = re.sub(r"^(លេខចេញ|លេខចូល|ល\.ច|ល\.ទ)\s*", "", s)
    s = s.replace(" (ព្រាង)", "").strip()
    return s or "—"


def _auth_secret_key() -> bytes:
    token = str(st.secrets.get("app", {}).get("api_token", "default-secret-key"))
    return token.encode("utf-8")


def _sign_session(username: str, role: str) -> str:
    msg = f"{username}:{role}".encode("utf-8")
    return hmac.new(_auth_secret_key(), msg, hashlib.sha256).hexdigest()[:24]


def _bump_epoch():
    st.session_state["session_epoch"] = uuid.uuid4().hex[:8]


def get_form_nonce() -> str:
    if "session_epoch" not in st.session_state:
        _bump_epoch()
    return str(st.session_state["session_epoch"])


def clear_selection_state(bump_nonce: bool = True, keep_popup: bool = False):
    keys_to_remove = [
        k for k in list(st.session_state.keys())
        if k.endswith("_sel")
        or k.endswith("_custom")
        or k.startswith("new_")
        or k.startswith("edit_")
        or k.startswith("sel_")
        or k.startswith("admin_kw_")
        or k.startswith("admin_start_")
        or k.startswith("admin_end_")
        or k.startswith("login_")
    ]
    for k in keys_to_remove:
        st.session_state.pop(k, None)

    keys_to_clear = [
        "draft", "editing", "last_confirmed",
        "trigger_pdf_once", "admin_filters", "admin_form_ver",
    ]
    if not keep_popup:
        keys_to_clear.append("incoming_popup")
    for k in keys_to_clear:
        st.session_state.pop(k, None)

    if bump_nonce:
        _bump_epoch()


def set_persisted_auth(username: str, role: str):
    st.session_state.clear()
    _bump_epoch()
    st.session_state.user = username
    st.session_state.role = role
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]


def clear_persisted_auth():
    st.session_state.clear()
    _bump_epoch()
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]


def restore_auth_from_query():
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]
    if "session_epoch" not in st.session_state:
        _bump_epoch()


@st.cache_data(show_spinner=False)
def _load_logo_data_uri(logo_file: str) -> str:
    try:
        path = Path(__file__).resolve().parent / logo_file
        if not path.exists():
            path = Path(logo_file)
        if path.exists() and path.is_file():
            raw = path.read_bytes()
            ext = path.suffix.lower()
            mime = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".gif": "image/gif",
            }.get(ext, "image/png")
            b64 = base64.b64encode(raw).decode("ascii")
            return f"data:{mime};base64,{b64}"
    except Exception:
        pass
    return ""


def render_sidebar_brand():
    safe_org = html.escape(ORG_NAME_KH)
    logo_src = _load_logo_data_uri(ORG_LOGO_FILE)
    logo_url = str(ORG_LOGO_URL or "").strip()
    fallback_url = str(ORG_LOGO_FALLBACK_URL or "").strip()

    if logo_src:
        safe_src = html.escape(logo_src, quote=True)
        brand_html = f"""
        <div class="sidebar-brand">
            <img src="{safe_src}" alt="{safe_org}" class="sidebar-logo-img" />
            <div class="sidebar-logo-badge" style="display:none;">ប.ស.ស.</div>
            <div class="sidebar-org-name">{safe_org}</div>
        </div>
        """
    elif logo_url:
        safe_url = html.escape(logo_url, quote=True)
        safe_fallback = html.escape(fallback_url, quote=True)
        onerror_js = (
            f"if(this.dataset.fb!=='1'){{this.dataset.fb='1';this.src='{safe_fallback}';}}"
            f"else{{this.style.display='none';this.nextElementSibling.style.display='flex';}}"
            if fallback_url
            else "this.style.display='none';this.nextElementSibling.style.display='flex';"
        )
        brand_html = f"""
        <div class="sidebar-brand">
            <img src="{safe_url}" alt="{safe_org}" class="sidebar-logo-img" onerror="{onerror_js}" />
            <div class="sidebar-logo-badge" style="display:none;">ប.ស.ស.</div>
            <div class="sidebar-org-name">{safe_org}</div>
        </div>
        """
    else:
        brand_html = f"""
        <div class="sidebar-brand">
            <div class="sidebar-logo-badge">ប.ស.ស.</div>
            <div class="sidebar-org-name">{safe_org}</div>
        </div>
        """
    st.markdown(brand_html, unsafe_allow_html=True)


def _parse_date_safe(val):
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val

    s = str(val).strip()
    if not s or s == "—":
        return None
    if "(" in s:
        s = s.split("(", 1)[0].strip()

    formats = [
        "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d",
        "%d-%m-%Y", "%m-%d-%Y", "%d-%b-%Y",
        "%a %b %d %Y %H:%M:%S GMT%z", "%a %b %d %Y %H:%M:%S GMT", "%a %b %d %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue

    parts = s.split()
    if len(parts) >= 4:
        try:
            return datetime.strptime(" ".join(parts[:4]), "%a %b %d %Y").date()
        except ValueError:
            pass

    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def format_date_display(val):
    d = _parse_date_safe(val)
    if not d:
        s = str(val or "—").strip() or "—"
        if "(" in s:
            s = s.split("(", 1)[0].strip()
        return s
    return f"{d.day:02d}-{EN_MONTHS_SHORT[d.month]}-{d.year}"


def send_telegram_notify(text: str, return_detail: bool = False):
    tg = st.secrets.get("telegram", {})
    token = str(tg.get("bot_token") or "").strip()
    chat_id = str(tg.get("chat_id") or "").strip()
    if not token or not chat_id:
        err = "ខ្វះ [telegram] bot_token ឬ chat_id ក្នុង Streamlit Secrets។"
        return (False, err) if return_detail else None
    try:
        with st.spinner("កំពុងផ្ញើសារជូនដំណឹង Telegram..."):
            resp = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
        if not data.get("ok"):
            err = data.get("description") or "Telegram API បដិសេធការផ្ញើសារ។"
            return (False, err) if return_detail else None
        return (True, "ផ្ញើសារ Telegram បានជោគជ័យ!") if return_detail else None
    except Exception as e:
        err = f"បរាជ័យក្នុងការផ្ញើ៖ {e}"
        return (False, err) if return_detail else None


def format_record_telegram_message(rec: dict, is_outgoing: bool) -> str:
    doc_label = "📤 លិខិតចេញ (Outgoing)" if is_outgoing else "📥 លិខិតចូល (Incoming)"
    cp_label = "កន្លែងទទួល" if is_outgoing else "អង្គភាពផ្ញើ"
    resp_label = "អ្នកទទួលខុសត្រូវ (រៀបចំឯកសារ)" if is_outgoing else "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា"
    doc_no = html.escape(clean_doc_number(rec.get("document_no") or rec.get("docNumber") or ""))
    doc_date = html.escape(format_date_display(rec.get("date") or rec.get("docDate") or ""))
    subject = html.escape(str(rec.get("subject") or "—"))
    cp = html.escape(str(rec.get("counterparty") or rec.get("senderOrReceiver") or "—"))
    resp = html.escape(str(rec.get("responsible") or "—"))
    notes = html.escape(str(rec.get("notes") or "—"))
    by = html.escape(str(rec.get("created_by") or st.session_state.get("user") or "—"))
    return (
        f"<b>{doc_label}</b>\n"
        f"• លេខលិខិត៖ <b>{doc_no}</b>\n"
        f"• កាលបរិច្ឆេទ៖ {doc_date}\n"
        f"• កម្មវត្ថុ៖ {subject}\n"
        f"• {cp_label}៖ {cp}\n"
        f"• {resp_label}៖ {resp}\n"
        f"• កំណត់សម្គាល់៖ {notes}\n"
        f"• អ្នកបញ្ចូល៖ {by}"
    )


st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Battambang:wght@400;700&family=Kantumruy+Pro:wght@400;600;700&family=Moul&display=swap');

:root {
    --font-khmer: "Kantumruy Pro", "Khmer OS Battambang", "Khmer OS Siemreap", sans-serif;
    --font-title: "Kantumruy Pro", "Khmer OS Battambang", "Moul", serif;
    --navy-dark: #0b2946;
    --navy-main: #123f6b;
    --navy-light: #1d63a5;
    --gold: #f59e0b;
    --surface-bg: #f1f5f9;
    --card-bg: #ffffff;
    --soft-blue-bg: #eff6ff;
    --soft-blue-border: #bfdbfe;
    --text-main: #0f172a;
    --text-muted: #64748b;
    --border-subtle: #e2e8f0;
}

[data-testid="stAppViewContainer"] {
    background: radial-gradient(circle at top right, #e0f2fe 0%, var(--surface-bg) 45%);
}

[data-testid="stHeader"] {
    background: transparent !important;
    height: 3rem !important;
    z-index: 50 !important;
}

[data-testid="stAppViewContainer"] .main,
[data-testid="stDialog"],
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] *,
[data-testid="stHeading"],
[data-testid="stHeading"] *,
input, textarea, select {
    font-family: var(--font-khmer) !important;
    letter-spacing: 0px !important;
    text-shadow: none !important;
}

/* ប្លុកអក្សរលើប្រអប់បំពេញ (ទាំង Main និង Dialog/Popup) — ពណ៌ខៀវចាស់ */
[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"],
[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"] *,
[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"] p,
[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"] label,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stWidgetLabel"],
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stWidgetLabel"] *,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] label,
[data-testid="stDialog"] [data-testid="stWidgetLabel"],
[data-testid="stDialog"] [data-testid="stWidgetLabel"] *,
[data-testid="stDialog"] label {
    color: #0b2946 !important;
    font-weight: 700 !important;
    font-size: 15.5px !important;
    letter-spacing: 0px !important;
    text-shadow: none !important;
}

/* ពង្រីកចំណងជើងក្នុង Dialog / Popup */
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stHeading"],
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stHeading"] *,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h1,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h2,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h3,
[data-testid="stDialog"] [data-testid="stHeading"],
[data-testid="stDialog"] [data-testid="stHeading"] *,
[data-testid="stDialog"] h1,
[data-testid="stDialog"] h2,
[data-testid="stDialog"] h3 {
    color: #0b2946 !important;
    font-size: 24px !important;
    font-weight: 700 !important;
    line-height: 1.5 !important;
}

[data-testid="stIconMaterial"],
.material-symbols-rounded,
.material-symbols-outlined {
    font-family: "Material Symbols Rounded", "Material Icons" !important;
    font-weight: normal !important;
    font-style: normal !important;
}

[data-testid="stSidebarCollapsedControl"] button > *,
[data-testid="collapsedControl"] button > * {
    display: none !important;
}

[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
    top: 0.75rem !important;
    left: 0.75rem !important;
    z-index: 100 !important;
}

[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button {
    position: relative !important;
    width: 38px !important;
    height: 38px !important;
    min-width: 38px !important;
    border-radius: 8px !important;
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 !important;
    box-shadow: 0 2px 6px rgba(11, 41, 70, 0.08) !important;
}

[data-testid="stSidebarCollapsedControl"] button::after,
[data-testid="collapsedControl"] button::after {
    content: "☰" !important;
    font-family: var(--font-khmer), sans-serif !important;
    font-size: 18px !important;
    font-weight: 700 !important;
    color: var(--navy-dark) !important;
}

.block-container,
[data-testid="stAppViewContainer"] .main .block-container,
section.main > div.block-container {
    padding-top: 3.6rem !important;
    padding-bottom: 1.6rem !important;
    max-width: 1220px !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--navy-dark) 0%, var(--navy-main) 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.1);
}
[data-testid="stSidebar"] .block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 1rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}
.sidebar-brand {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 12px 10px 14px 10px;
    margin-bottom: 10px;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 14px;
}
.sidebar-logo-img {
    width: 112px;
    height: 112px;
    max-width: 100%;
    object-fit: contain;
    border-radius: 14px;
    background: #ffffff;
    padding: 6px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.sidebar-logo-badge {
    width: 96px;
    height: 96px;
    border-radius: 50%;
    background: linear-gradient(135deg, #fbbf24 0%, #d97706 100%);
    color: var(--navy-dark);
    font-weight: 700;
    font-size: 22px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 10px;
    border: 2px solid rgba(255, 255, 255, 0.85);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
.sidebar-org-name {
    font-size: 14.5px;
    font-weight: 700;
    color: #fef3c7 !important;
    line-height: 1.5;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
[data-testid="stSidebar"] [data-testid="stHeading"],
[data-testid="stSidebar"] [data-testid="stHeading"] * {
    color: #f8fafc !important;
    line-height: 1.6 !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.16) !important;
    margin: 0.6rem 0 !important;
}
[data-testid="stSidebar"] .stButton > button {
    background-color: #ffffff !important;
    color: var(--navy-dark) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    min-height: 36px !important;
    padding: 4px 10px !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #fef3c7 !important;
    color: var(--navy-dark) !important;
}
[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stButton > button span {
    color: var(--navy-dark) !important;
    font-weight: 700 !important;
}

/* Header Banner (ពង្រីកចំណងជើងធំ) */
.doc-title {
    position: relative;
    background: linear-gradient(105deg, var(--navy-dark) 0%, var(--navy-main) 58%, var(--navy-light) 100%);
    color: #ffffff !important;
    font-family: var(--font-title) !important;
    padding: 20px 28px 20px 32px !important;
    border-radius: 12px !important;
    border-left: 6px solid var(--gold) !important;
    font-size: 26px !important;
    font-weight: 700 !important;
    line-height: 1.85 !important;
    margin-top: 0.25rem !important;
    margin-bottom: 1.1rem !important;
    overflow: visible !important;
    box-shadow: 0 6px 18px rgba(11, 41, 70, 0.16);
}

/* Draft Number Box */
.number-box {
    background: linear-gradient(180deg, #ffffff 0%, var(--soft-blue-bg) 100%);
    border: 1px solid var(--soft-blue-border);
    padding: 16px 20px;
    border-radius: 12px;
    text-align: center;
    margin-bottom: 0.9rem;
    box-shadow: 0 3px 10px rgba(18, 63, 107, 0.06);
}
.number-box .num-caption {
    font-size: 15px;
    font-weight: 700;
    color: var(--navy-dark);
}
.number-box h2 {
    color: var(--navy-dark) !important;
    margin: 6px 0 !important;
    font-size: 32px !important;
    font-weight: 700 !important;
}
.number-box .num-meta {
    font-size: 14.5px;
    color: var(--navy-main);
    font-weight: 700;
}

/* Badges */
.doc-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 700;
    white-space: nowrap;
}
.badge-out {
    background-color: #dbeafe;
    color: #1e40af;
    border: 1px solid #93c5fd;
}
.badge-in {
    background-color: #ccfbf1;
    color: #115e59;
    border: 1px solid #5eead4;
}

/* Metrics */
[data-testid="stMetric"] {
    background: var(--card-bg) !important;
    border: 1px solid var(--border-subtle) !important;
    border-top: 3px solid var(--navy-light) !important;
    border-radius: 10px !important;
    padding: 10px 14px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
}
[data-testid="stMetricLabel"] p {
    font-size: 13px !important;
    color: var(--navy-dark) !important;
    font-weight: 700 !important;
}
[data-testid="stMetricValue"] {
    font-size: 25px !important;
    color: var(--navy-dark) !important;
    font-weight: 700 !important;
    line-height: 1.25 !important;
}
