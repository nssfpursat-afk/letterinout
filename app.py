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
    "នាយកដ្ឋានគ្រប់គ្រងថវិកា ហិរញ្ញវត្ថុ និងគណនេយ្យ",
    "នាយកដ្ឋានតាវកាលិកស​ន្តិសុខសង្គម",
    "នាយកដ្ឋានសេវាមូលដ្ឋាន​សុខាភិបាល",
    "នាយកដ្ឋានសេវាអតិថិជ​ន និងទំនាក់ទំនងសាធារណៈ",
    "នាយកដ្ឋានបច្ចេកវិទ្យាព័ត៌មាន",
    "នាយកដ្ឋានស្ដារនីតិសម្បទា",
    "រដ្ឋបាលខេត្តពោធិ៍សាត់",
    "មន្ទីរការងារ និងបណ្តុះបណ្តាលវិជ្ជាជីវៈខេត្តពោធិ៍សាត់",
    "ការិយាល័យសុខាភិបាលស្រុកប្រតិបត្តិសំពៅមាស",
    "ការិយាល័យសុខាភិបាលស្រុកប្រតិបត្តិក្រគរ",
    "ការិយាល័យសុខាភិបាលស្រុកប្រតិបត្តិបាកាន",
    "ការិយាល័យសុខាភិបាលស្រុកប្រតិបត្តិភ្នំក្រវ៉ាញ",
    "មន្ទីរសុខាភិបាលខេត្តពោធិ៍សាត់",
    "មន្ទីរពេទ្យបង្អែកបាកាន",
    "មន្ទីរពេទ្យបង្អែកក្រគរ",
    "មន្ទីរពេទ្យបង្អែកភ្នំក្រវ៉ាញ",
    "មន្ទីរពេទ្យបង្អែកកណ្ដៀង",
]

SENDER_OPTIONS = [
    "រដ្ឋបាលខេត្តពោធិ៍សាត់",
    "មន្ទីរការងារ និងបណ្តុះបណ្តាលវិជ្ជាជីវៈខេត្តពោធិ៍សាត់",
]

OWNER_OPTIONS = [
    "ហៀប មានិត",
    "អ៊ុន សុខកេង",
    "ហួន លីនដា",
    "ឈន ធារ៉ា",
    "ហែម ណារ៉ា",
    "ឡុង វណ្ណនី",
]

EN_MONTHS_SHORT = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}

KH_MONTHS_SHORT = {
    1: "មករា", 2: "កុម្ភៈ", 3: "មីនា", 4: "មេសា", 5: "ឧសភា", 6: "មិថុនា",
    7: "កក្កដា", 8: "សីហា", 9: "កញ្ញា", 10: "តុលា", 11: "វិច្ឆិកា", 12: "ធ្នូ",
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


def _extract_signer(r: dict) -> str:
    """ទាញឈ្មោះ ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា ពី record គ្រប់ទម្រង់ key។"""
    if not isinstance(r, dict):
        return ""
    keys = (
        "responsible",
        "signer",
        "signatory",
        "signer_name",
        "signerName",
        "head_of_unit",
        "headOfUnit",
        "unit_head",
        "approver",
        "leader",
    )
    for k in keys:
        val = r.get(k)
        if val is not None and str(val).strip():
            return str(val).strip()
    return ""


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


def format_date_khmer_display(val):
    d = _parse_date_safe(val)
    if not d:
        return to_khmer_digits(format_date_display(val))
    return to_khmer_digits(f"{d.day:02d}-{KH_MONTHS_SHORT[d.month]}-{d.year}")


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
    cp_label = "កន្លែងទទួល" if is_outgoing else "ក្រសួង មន្ទីរ-អង្គភាព"
    resp_label = "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា"
    doc_no = html.escape(clean_doc_number(rec.get("document_no") or rec.get("docNumber") or ""))
    doc_date = html.escape(format_date_display(rec.get("date") or rec.get("docDate") or ""))
    subject = html.escape(str(rec.get("subject") or "—"))
    cp = html.escape(str(rec.get("counterparty") or rec.get("senderOrReceiver") or "—"))
    resp = html.escape(_extract_signer(rec) or "—")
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

[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"],
[data-testid="stAppViewContainer"] .main [data-testid="stWidgetLabel"] *,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stWidgetLabel"],
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stWidgetLabel"] *,
[data-testid="stDialog"] [data-testid="stWidgetLabel"],
[data-testid="stDialog"] [data-testid="stWidgetLabel"] *,
[data-testid="stDialog"] label {
    color: #0b2946 !important;
    font-weight: 700 !important;
    font-size: 15.5px !important;
}

[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stHeading"],
[data-testid="stAppViewContainer"] [data-testid="stDialog"] [data-testid="stHeading"] *,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h1,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h2,
[data-testid="stAppViewContainer"] [data-testid="stDialog"] h3,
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

.rec-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px 22px;
}
.rec-item {
    padding: 5px 0 7px 0;
    border-bottom: 1px dashed var(--border-subtle);
}
.rec-item.full {
    grid-column: 1 / -1;
    border-bottom: none;
}
.rec-label {
    font-size: 15px;
    color: #0b2946 !important;
    font-weight: 700 !important;
}
.rec-val {
    font-size: 16px;
    color: var(--text-main);
    margin-top: 3px;
    word-break: break-word;
}

.compact-save-popover [data-testid="stPopover"] > button {
    width: 42px !important;
    height: 42px !important;
    min-width: 42px !important;
    padding: 0 !important;
    border-radius: 10px !important;
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    color: var(--navy-dark) !important;
}
.compact-save-popover [data-testid="stPopover"] > button [data-testid="stIconMaterial"] {
    display: none !important;
}

[data-testid="stForm"] [data-testid="stFormSubmitButton"] > button {
    min-height: 38px !important;
    height: 38px !important;
    padding: 0 10px !important;
    white-space: nowrap !important;
    font-size: 13px !important;
    border-radius: 8px !important;
}

iframe[title="streamlit_components_v1.components_html"] {
    display: none !important;
}

@media (max-width: 768px) {
    .block-container,
    [data-testid="stAppViewContainer"] .main .block-container,
    section.main > div.block-container {
        padding-top: 4.1rem !important;
    }
    .rec-grid { grid-template-columns: 1fr; }
    .doc-title { font-size: 20px !important; padding: 15px 18px !important; line-height: 1.85 !important; }
}
</style>""",
    unsafe_allow_html=True,
)


def clear_read_cache():
    _cached_read_api.clear()


@st.cache_data(ttl=60, show_spinner=False)
def _cached_read_api(apps_script_url: str, api_token: str, action: str, payload_json: str):
    payload = json.loads(payload_json) if payload_json else {}
    r = requests.post(
        apps_script_url,
        json={"token": api_token, "action": action, "payload": payload},
        timeout=35,
    )
    r.raise_for_status()
    data = r.json()
    ok = data.get("ok") if "ok" in data else data.get("success")
    if not ok:
        raise ValueError(data.get("error") or data.get("message") or "API error")
    return data


def _post_api(apps_script_url: str, api_token: str, action: str, payload: dict):
    r = requests.post(
        apps_script_url,
        json={"token": api_token, "action": action, "payload": payload},
        timeout=35,
    )
    r.raise_for_status()
    data = r.json()
    ok = data.get("ok") if "ok" in data else data.get("success")
    if not ok:
        raise ValueError(data.get("error") or data.get("message") or "API error")
    return data


def api(action, silent_error=False, **payload):
    a = st.secrets.get("app", {})
    apps_script_url = a.get("apps_script_url")
    api_token = a.get("api_token")
    if not apps_script_url or not api_token:
        st.error("សូមកំណត់ Apps Script URL និង API token ក្នុង Streamlit Secrets ជាមុន។")
        st.stop()
    try:
        if "role" not in payload and st.session_state.get("role"):
            payload["role"] = st.session_state.role
        spinner_msg = SPINNER_MESSAGES.get(action, "កំពុងដំណើរការ...")
        with st.spinner(spinner_msg):
            if action in READ_ACTIONS:
                payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
                data = _cached_read_api(apps_script_url, api_token, action, payload_json)
            else:
                data = _post_api(apps_script_url, api_token, action, payload)
                clear_read_cache()
        return data
    except Exception as e:
        if silent_error:
            return None
        st.error(f"ការភ្ជាប់ Google Sheets មានបញ្ហា៖ {e}")
        st.stop()


def normalize_doc_code(val):
    s = str(val or "").strip()
    u = s.upper()
    if u in ("OUTGOING", "OUT") or s == "លិខិតចេញ":
        return "OUTGOING"
    if u in ("INCOMING", "IN") or s == "លិខិតចូល":
        return "INCOMING"
    return u


def to_khmer_doc_type(val):
    code = normalize_doc_code(val)
    if code == "OUTGOING":
        return "លិខិតចេញ"
    if code == "INCOMING":
        return "លិខិតចូល"
    return str(val or "").strip()


def doc_badge_html(val):
    code = normalize_doc_code(val)
    label = to_khmer_doc_type(val) or "—"
    cls = "badge-in" if code == "INCOMING" else "badge-out"
    return f'<span class="doc-badge {cls}">{label}</span>'


def normalize_draft(raw):
    if not isinstance(raw, dict):
        return {}
    d = dict(raw)
    d["draft_id"] = d.get("draft_id") or d.get("draftId") or ""
    d["document_no"] = clean_doc_number(d.get("document_no") or d.get("docNumber") or "")
    d["date"] = format_date_display(d.get("date") or d.get("docDate") or "")
    d["doc_type"] = to_khmer_doc_type(d.get("doc_type") or d.get("docType") or "")
    d["counterparty"] = d.get("counterparty") or d.get("senderOrReceiver") or ""
    d["responsible"] = _extract_signer(d)
    d["notes"] = d.get("notes") or ""
    d["created_by"] = d.get("created_by") or d.get("requestedBy") or st.session_state.get("user", "")
    return d


def render_dropdown_or_custom(
    label: str,
    options: list,
    key_prefix: str,
    initial_value: str = "",
    placeholder: str = "វាយបញ្ចូលឈ្មោះដោយខ្លួនឯង...",
):
    nonce = get_form_nonce()
    clean_options = [str(x).strip() for x in options if str(x).strip()]
    choices = [BLANK_OPTION] + clean_options + [CUSTOM_OPTION]

    init_val = str(initial_value or "").strip()
    if init_val and init_val in clean_options:
        default_choice = init_val
        default_custom = ""
    elif init_val:
        default_choice = CUSTOM_OPTION
        default_custom = init_val
    else:
        default_choice = BLANK_OPTION
        default_custom = ""

    sel_key = f"{key_prefix}_{nonce}_sel"
    txt_key = f"{key_prefix}_{nonce}_custom"

    if sel_key not in st.session_state:
        st.session_state[sel_key] = default_choice
    if txt_key not in st.session_state:
        st.session_state[txt_key] = default_custom

    selected = st.selectbox(label, choices, key=sel_key)
    if selected == CUSTOM_OPTION:
        custom_val = st.text_input(
            f"បញ្ចូល{label}ដោយខ្លួនឯង",
            placeholder=placeholder,
            key=txt_key,
        )
        return custom_val.strip()
    if selected == BLANK_OPTION:
        return ""
    return selected.strip()


def show_record(r):
    is_outgoing = normalize_doc_code(r.get("doc_type") or r.get("docType")) == "OUTGOING"
    cp_label = "កន្លែងទទួល" if is_outgoing else "ក្រសួង មន្ទីរ-អង្គភាព"
    resp_label = "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា *"
    signer_val = _extract_signer(r)
    ordered_items = [
        ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
        (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
        (resp_label, signer_val, False),
        ("កំណត់សម្គាល់", r.get("notes", ""), True),
    ] if is_outgoing else [
        (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
        (resp_label, signer_val, False),
        ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
        ("កំណត់សម្គាល់", r.get("notes", ""), True),
    ]
    items_html = [
        f'<div class="{"rec-item full" if is_full else "rec-item"}"><div class="rec-label">{label}</div><div class="rec-val">{html.escape(str(raw_val or "—").strip() or "—")}</div></div>'
        for label, raw_val, is_full in ordered_items
    ]
    st.markdown(f'<div class="rec-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)


@st.dialog("✅ បានចុះបញ្ជីលិខិតចូលផ្លូវការ")
def incoming_confirmed_dialog(rec: dict):
    doc_no = clean_doc_number(rec.get("document_no") or rec.get("docNumber") or "")
    doc_date = format_date_display(rec.get("date") or rec.get("docDate") or "")
    st.markdown(
        f"""<div class="number-box">
            <div class="num-caption">លេខលិខិតចូលផ្លូវការ · {doc_badge_html("លិខិតចូល")}</div>
            <h2>{html.escape(doc_no)}</h2>
            <div class="num-meta">កាលបរិច្ឆេទ៖ {html.escape(doc_date)}</div>
        </div>""",
        unsafe_allow_html=True,
    )
    with st.container(border=True):
        show_record(rec)
    if st.button("យល់ព្រម / បិទ", type="primary", use_container_width=True, key="close_incoming_popup_btn"):
        st.session_state.pop("incoming_popup", None)
        st.rerun()


def _split_and_group_by_date(records):
    out_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING"]
    in_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "INCOMING"]

    def _group(rows):
        groups = []
        index_map = {}
        for r in rows:
            d = _parse_date_safe(r.get("docDate") or r.get("date") or r.get("doc_date"))
            key = d.isoformat() if d else str(r.get("docDate") or r.get("date") or "—")
            label = format_date_khmer_display(d) if d else to_khmer_digits(format_date_display(key))
            if key not in index_map:
                index_map[key] = len(groups)
                groups.append((label, []))
            groups[index_map[key]][1].append(r)
        return groups

    return _group(out_rows), _group(in_rows), len(out_rows), len(in_rows)


def _record_fields(r, is_outgoing: bool):
    doc_no = to_khmer_digits(clean_doc_number(r.get("docNumber") or r.get("document_no") or ""))
    subject = str(r.get("subject") or "—").strip() or "—"
    unit = str(r.get("senderOrReceiver") or r.get("counterparty") or "—").strip() or "—"
    signer = _extract_signer(r)
    notes = str(r.get("notes") or r.get("note") or "").strip()
    if is_outgoing:
        return [doc_no, subject, unit, signer, notes]
    return [doc_no, unit, subject, signer, notes]


def build_excel_bytes(records, mode: str = "split"):
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    out_groups, in_groups, _, _ = _split_and_group_by_date(records)
    wb = openpyxl.Workbook()

    thin = Side(style="thin", color="0F172A")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    title_font = Font(name="Khmer OS Siemreap", size=14, bold=True, color="1E3A8A")
    hdr_font = Font(name="Khmer OS Siemreap", size=11, bold=True, color="0F172A")
    date_font = Font(name="Khmer OS Siemreap", size=11, bold=True, color="1E3A8A")
    body_font = Font(name="Khmer OS Siemreap", size=10.5, color="0F172A")
    date_fill = PatternFill("solid", fgColor="EFF6FF")

    def _write_sheet(ws, title_text, headers, groups, is_outgoing, col_widths):
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
        t_cell = ws.cell(row=1, column=1, value=title_text)
        t_cell.font = title_font
        t_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        row_idx = 2
        for col_i, h in enumerate(headers, start=1):
            c = ws.cell(row=row_idx, column=col_i, value=h)
            c.font = hdr_font
            c.border = border
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[row_idx].height = 26
        row_idx += 1

        for date_label, rows in groups:
            ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=5)
            d_cell = ws.cell(row=row_idx, column=1, value=date_label)
            d_cell.font = date_font
            d_cell.fill = date_fill
            d_cell.alignment = Alignment(horizontal="center", vertical="center")
            for col_i in range(1, 6):
                ws.cell(row=row_idx, column=col_i).border = border
            ws.row_dimensions[row_idx].height = 22
            row_idx += 1

            for r in rows:
                vals = _record_fields(r, is_outgoing)
                for col_i, val in enumerate(vals, start=1):
                    c = ws.cell(row=row_idx, column=col_i, value=val)
                    c.font = body_font
                    c.border = border
                    align_h = "center" if col_i == 1 else "left"
                    c.alignment = Alignment(horizontal=align_h, vertical="center", wrap_text=True)
                ws.row_dimensions[row_idx].height = 28
                row_idx += 1

        for col_i, w in enumerate(col_widths, start=1):
            col_letter = openpyxl.utils.get_column_letter(col_i)
            ws.column_dimensions[col_letter].width = w

    out_headers = ["លេខលិខិត", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "កន្លែងទទួល", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]
    in_headers = ["លេខលិខិត", "ក្រសួង មន្ទីរ-អង្គភាព", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]

    if mode == "outgoing":
        ws = wb.active
        ws.title = "លិខិតចេញ"
        _write_sheet(ws, "របាយការណ៍ចុះបញ្ជីលិខិតចេញ", out_headers, out_groups, True, [16, 44, 28, 24, 20])
    elif mode == "incoming":
        ws = wb.active
        ws.title = "លិខិតចូល"
        _write_sheet(ws, "របាយការណ៍ចុះបញ្ជីលិខិតចូល", in_headers, in_groups, False, [16, 28, 44, 24, 20])
    else:
        ws_in = wb.active
        ws_in.title = "លិខិតចូល"
        _write_sheet(ws_in, "របាយការណ៍ចុះបញ្ជីលិខិតចូល", in_headers, in_groups, False, [16, 28, 44, 24, 20])
        ws_out = wb.create_sheet(title="លិខិតចេញ")
        _write_sheet(ws_out, "របាយការណ៍ចុះបញ្ជីលិខិតចេញ", out_headers, out_groups, True, [16, 44, 28, 24, 20])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def build_word_bytes(records, outgoing_count, incoming_count, keyword="", mode: str = "split"):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import parse_xml
    from docx.oxml.ns import qn

    W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    out_groups, in_groups, _, _ = _split_and_group_by_date(records)
    doc = Document()

    def _set_cell_borders(cell):
        tcPr = cell._tc.get_or_add_tcPr()
        for existing in tcPr.findall(qn("w:tcBorders")):
            tcPr.remove(existing)
        tcBorders = parse_xml(
            f'<w:tcBorders xmlns:w="{W_NS}">'
            '<w:top w:val="single" w:sz="6" w:space="0" w:color="0F172A"/>'
            '<w:left w:val="single" w:sz="6" w:space="0" w:color="0F172A"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="0F172A"/>'
            '<w:right w:val="single" w:sz="6" w:space="0" w:color="0F172A"/>'
            '</w:tcBorders>'
        )
        tcPr.append(tcBorders)

    def _set_cell_shading(cell, fill_hex):
        tcPr = cell._tc.get_or_add_tcPr()
        for existing in tcPr.findall(qn("w:shd")):
            tcPr.remove(existing)
        shd = parse_xml(f'<w:shd xmlns:w="{W_NS}" w:fill="{fill_hex}"/>')
        tcPr.append(shd)

    def _add_report_section(title_text, headers, groups, is_outgoing):
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_t = p_title.add_run(title_text)
        run_t.bold = True
        run_t.font.name = "Khmer OS Siemreap"

        table = doc.add_table(rows=1, cols=5)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr_cells = table.rows[0].cells
        for i, h in enumerate(headers):
            hdr_cells[i].text = h
            _set_cell_borders(hdr_cells[i])
            hdr_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

        for date_label, rows in groups:
            d_row = table.add_row().cells
            merged = d_row[0].merge(d_row[4])
            merged.text = date_label
            merged.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            _set_cell_shading(merged, "EFF6FF")
            for c in d_row:
                _set_cell_borders(c)

            for r in rows:
                vals = _record_fields(r, is_outgoing)
                row_cells = table.add_row().cells
                for i, val in enumerate(vals):
                    row_cells[i].text = val
                    _set_cell_borders(row_cells[i])
                    if i == 0:
                        row_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    out_headers = ["លេខលិខិត", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "កន្លែងទទួល", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]
    in_headers = ["លេខលិខិត", "ក្រសួង មន្ទីរ-អង្គភាព", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]

    if mode == "outgoing":
        _add_report_section("របាយការណ៍ចុះបញ្ជីលិខិតចេញ", out_headers, out_groups, True)
    elif mode == "incoming":
        _add_report_section("របាយការណ៍ចុះបញ្ជីលិខិតចូល", in_headers, in_groups, False)
    else:
        _add_report_section("របាយការណ៍ចុះបញ្ជីលិខិតចូល", in_headers, in_groups, False)
        doc.add_page_break()
        _add_report_section("របាយការណ៍ចុះបញ្ជីលិខិតចេញ", out_headers, out_groups, True)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def trigger_popup_pdf_report(records, outgoing_count, incoming_count, keyword="", mode: str = "split"):
    out_groups, in_groups, _, _ = _split_and_group_by_date(records)

    def _section_html(title_text, headers, groups, is_outgoing, page_break=False):
        pb = ' style="page-break-before: always;"' if page_break else ""
        th_html = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
        body_parts = []
        for date_label, rows in groups:
            body_parts.append(f'<tr><td colspan="5" class="date-row">{html.escape(date_label)}</td></tr>')
            for r in rows:
                vals = _record_fields(r, is_outgoing)
                tds = "".join(
                    f'<td class="{"num-col" if i == 0 else ""}">{html.escape(v)}</td>'
                    for i, v in enumerate(vals)
                )
                body_parts.append(f"<tr>{tds}</tr>")
        if not body_parts:
            body_parts.append('<tr><td colspan="5" style="text-align:center;">មិនមានទិន្នន័យ</td></tr>')
        return (
            f'<div{pb}>'
            f'<div class="rep-title">{html.escape(title_text)}</div>'
            f'<table><thead><tr>{th_html}</tr></thead><tbody>{"".join(body_parts)}</tbody></table>'
            f"</div>"
        )

    out_headers = ["លេខលិខិត", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "កន្លែងទទួល", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]
    in_headers = ["លេខលិខិត", "ក្រសួង មន្ទីរ-អង្គភាព", "កម្មវត្ថុ / ខ្លឹមសារលិខិត", "អ្នកចុះហត្ថលេខា", "កំណត់សម្គាល់"]

    sections = []
    if mode in ("split", "incoming"):
        sections.append(_section_html("របាយការណ៍ចុះបញ្ជីលិខិតចូល", in_headers, in_groups, False, page_break=False))
    if mode in ("split", "outgoing"):
        sections.append(_section_html("របាយការណ៍ចុះបញ្ជីលិខិតចេញ", out_headers, out_groups, True, page_break=(mode == "split")))

    html_doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>របាយការណ៍</title>
<style>
body{{font-family:"Kantumruy Pro","Khmer OS Siemreap",sans-serif;margin:24px;color:#0f172a;}}
.rep-title{{text-align:center;font-size:20px;font-weight:700;color:#1e3a8a;margin-bottom:14px;}}
table{{width:100%;border-collapse:collapse;font-size:13px;}}
th,td{{border:1px solid #0f172a;padding:7px 9px;vertical-align:middle;}}
th{{text-align:center;font-weight:700;background:#ffffff;color:#0f172a;}}
.date-row{{text-align:center;font-weight:700;color:#1e3a8a;background:#eff6ff;}}
.num-col{{text-align:center;white-space:nowrap;width:110px;}}
@media print{{.no-print{{display:none;}}}}
</style></head>
<body>
<div class="no-print" style="margin-bottom:12px;"><button onclick="window.print()">🖨️ បោះពុម្ព / PDF</button></div>
{"".join(sections)}
<script>window.onload=()=>setTimeout(()=>window.print(),200);</script>
</body></html>"""
    escaped_html = html_doc.replace("\\", "\\\\").replace("`", "\\`").replace("</script>", "<\\/script>")
    components.html(
        f"""<script>(function(){{const b=new Blob([`{escaped_html}`],{{type:'text/html;charset=utf-8'}});const u=URL.createObjectURL(b);const w=window.open(u,'_blank','width=1024,height=720');if(!w)alert('សូមអនុញ្ញាត Pop-up');}})();</script>""",
        height=1,
        width=1,
    )


@st.dialog("✏️ កែប្រែព័ត៌មានលិខិត")
def edit_dialog(record: dict, doc_type: str):
    rid = str(record.get("id") or record.get("record_id") or record.get("docNumber") or record.get("document_no") or "")
    doc_no = clean_doc_number(record.get("docNumber") or record.get("document_no") or record.get("doc_no") or "")
    doc_date = record.get("docDate") or record.get("date") or record.get("doc_date") or ""
    subject = record.get("subject") or ""
    unit = record.get("senderOrReceiver") or record.get("counterparty") or record.get("unit") or ""
    signer = _extract_signer(record)
    note = record.get("notes") or record.get("note") or record.get("remarks") or ""
    status = record.get("status") or "CONFIRMED"

    with st.form(f"edit_form_{doc_type}_{rid}"):
        new_doc_no = st.text_input("លេខលិខិត", value=str(doc_no))
        new_doc_date = st.text_input("កាលបរិច្ឆេទ", value=str(format_date_display(doc_date)))
        new_subject = st.text_area("កម្មវត្ថុ", value=str(subject), height=80)
        new_unit = st.text_input("កន្លែងទទួល / ក្រសួង មន្ទីរ-អង្គភាព", value=str(unit))
        new_signer = st.text_input("ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា", value=str(signer))
        new_note = st.text_area("កំណត់សម្គាល់", value=str(note), height=70)
        if st.form_submit_button("💾 រក្សាទុកការកែប្រែ", type="primary"):
            api(
                "updateRecord",
                username=st.session_state.user,
                doc_type=doc_type,
                docType=doc_type,
                id=rid,
                record_id=rid,
                docNumber=clean_doc_number(new_doc_no),
                docDate=new_doc_date.strip(),
                subject=new_subject.strip(),
                senderOrReceiver=new_unit.strip(),
                responsible=new_signer.strip(),
                signer=new_signer.strip(),
                notes=new_note.strip(),
                status=status,
            )
            st.success("បានកែប្រែដោយជោគជ័យ!")
            st.rerun()


@st.dialog("🗑️ បញ្ជាក់ការលុប")
def delete_dialog(record: dict, doc_type: str):
    rid = str(record.get("id") or record.get("record_id") or record.get("docNumber") or record.get("document_no") or "")
    doc_no = clean_doc_number(record.get("docNumber") or record.get("document_no") or record.get("doc_no") or rid)
    st.warning(f"តើអ្នកពិតជាចង់លុបលិខិតលេខ **{doc_no}** មែនទេ?")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("✅ បាទ/ចាស លុប", type="primary", use_container_width=True):
            api("deleteRecord", username=st.session_state.user, doc_type=doc_type, docType=doc_type, id=rid, record_id=rid, docNumber=doc_no)
            st.success("បានលុបរួចរាល់!")
            st.rerun()
    with c2:
        if st.button("❌ បោះបង់", use_container_width=True):
            st.rerun()


def render_doc_table(rows, doc_type: str):
    nonce = get_form_nonce()
    records = rows.to_dict(orient="records") if isinstance(rows, pd.DataFrame) else list(rows or [])
    if not records:
        st.info("មិនទាន់មានទិន្នន័យលិខិតក្នុងប្រភេទនេះទេ។")
        return

    is_out = doc_type.lower() == "outgoing"
    cp_col_name = "កន្លែងទទួល" if is_out else "ក្រសួង មន្ទីរ-អង្គភាព"

    table_rows = []
    options = []
    record_map = {}

    for row in records:
        doc_no = clean_doc_number(row.get("docNumber") or row.get("document_no") or row.get("doc_no") or "")
        doc_date = format_date_display(row.get("docDate") or row.get("date") or row.get("doc_date") or "")
        subject = str(row.get("subject") or "—")
        unit = str(row.get("senderOrReceiver") or row.get("counterparty") or row.get("unit") or "—")
        signer = _extract_signer(row) or "—"
        note = str(row.get("notes") or row.get("note") or row.get("remarks") or "—")

        table_rows.append({
            "លេខលិខិត": doc_no,
            "កាលបរិច្ឆេទ": doc_date,
            "កម្មវត្ថុ": subject,
            cp_col_name: unit,
            "អ្នកចុះហត្ថលេខា": signer,
            "កំណត់សម្គាល់": note,
        })
        label = f"{doc_no} — {subject[:40]}"
        options.append(label)
        record_map[label] = row

    df = pd.DataFrame(table_rows)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "លេខលិខិត": st.column_config.TextColumn("លេខលិខិត", width=180),
            "កាលបរិច្ឆេទ": st.column_config.TextColumn("កាលបរិច្ឆេទ", width=130),
            "កម្មវត្ថុ": st.column_config.TextColumn("កម្មវត្ថុ", width=250),
            cp_col_name: st.column_config.TextColumn(cp_col_name, width=160),
            "អ្នកចុះហត្ថលេខា": st.column_config.TextColumn("អ្នកចុះហត្ថលេខា", width=170),
            "កំណត់សម្គាល់": st.column_config.TextColumn("កំណត់សម្គាល់", width=150),
        },
    )

    c_sel, c_edit, c_del = st.columns([4.5, 1.0, 1.0])
    with c_sel:
        selected = st.selectbox(
            "ជ្រើសរើសលិខិតដើម្បីកែប្រែ ឬលុប",
            options=options,
            key=f"sel_{doc_type}_{nonce}",
            label_visibility="collapsed",
        )
    rec = record_map.get(selected)
    with c_edit:
        if st.button("✏️ កែប្រែ", key=f"btn_edit_{doc_type}_{nonce}", use_container_width=True):
            if rec:
                edit_dialog(rec, doc_type)
    with c_del:
        if st.button("🗑️ លុប", key=f"btn_del_{doc_type}_{nonce}", use_container_width=True):
            if rec:
                delete_dialog(rec, doc_type)


def login():
    st.markdown('<div class="doc-title">ប្រព័ន្ធកត់ត្រាលិខិតចេញ-ចូល</div>', unsafe_allow_html=True)
    nonce = get_form_nonce()
    _, mid, _ = st.columns([1, 1.15, 1])
    with mid:
        with st.container(border=True):
            st.subheader("ចូលប្រើប្រាស់ប្រព័ន្ធ")
            with st.form(f"login_form_{nonce}", clear_on_submit=True):
                u = st.text_input("ឈ្មោះអ្នកប្រើប្រាស់", placeholder="បញ្ចូលឈ្មោះអ្នកប្រើប្រាស់", key=f"login_user_{nonce}").strip()
                p = st.text_input("ពាក្យសម្ងាត់", type="password", placeholder="បញ្ចូលពាក្យសម្ងាត់", key=f"login_pass_{nonce}")
                ok = st.form_submit_button("ចូលប្រើប្រាស់", type="primary", use_container_width=True, key=f"login_btn_{nonce}")
            if ok:
                users = st.secrets.get("users", {})
                user = users.get(u)
                if user and user.get("password") == p:
                    set_persisted_auth(u, str(user.get("role", "staff")).lower())
                    st.rerun()
                else:
                    st.error("ឈ្មោះអ្នកប្រើប្រាស់ ឬពាក្យសម្ងាត់មិនត្រឹមត្រូវ។")


def _render_edit_fields(d, is_outgoing):
    nonce = get_form_nonce()
    draft_id = str(d.get("draft_id") or "draft")
    initial_signer = _extract_signer(d)

    if is_outgoing:
        subject_edit = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត", d.get("subject", ""), height=80, key=f"edit_subject_{nonce}")
        counterparty_edit = render_dropdown_or_custom(
            "កន្លែងទទួល",
            RECEIVER_OPTIONS,
            key_prefix=f"edit_cp_{draft_id}",
            initial_value=d.get("counterparty", ""),
            placeholder="ឧ. ក្រសួង ស្ថាប័ន មន្ទីរ អង្គភាព...",
        )
        responsible_edit = render_dropdown_or_custom(
            "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា *",
            OWNER_OPTIONS,
            key_prefix=f"edit_resp_{draft_id}",
            initial_value=initial_signer,
            placeholder="ឈ្មោះប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា",
        )
    else:
        counterparty_edit = st.text_input(
            "ក្រសួង មន្ទីរ-អង្គភាព *",
            value=str(d.get("counterparty", "")),
            placeholder="វាយបញ្ចូលឈ្មោះក្រសួង មន្ទីរ-អង្គភាព...",
            key=f"edit_cp_in_{draft_id}_{nonce}",
        ).strip()
        subject_edit = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត", d.get("subject", ""), height=80, key=f"edit_subject_{nonce}")
        responsible_edit = st.text_input(
            "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា *",
            value=initial_signer,
            placeholder="ឈ្មោះប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា",
            key=f"edit_resp_in_{draft_id}_{nonce}",
        ).strip()

    notes_edit = st.text_input("កំណត់សម្គាល់", d.get("notes", ""), key=f"edit_notes_{nonce}")
    return subject_edit, counterparty_edit, responsible_edit, notes_edit


def staff_page():
    st.markdown('<div class="doc-title">ស្នើសុំលេខលិខិតចេញ/ចុះបញ្ជីលិខិតចូល</div>', unsafe_allow_html=True)
    nonce = get_form_nonce()
    if "draft" not in st.session_state:
        st.session_state.draft = None

    if st.session_state.get("incoming_popup"):
        incoming_confirmed_dialog(st.session_state["incoming_popup"])

    if st.session_state.draft:
        d = normalize_draft(st.session_state.draft)
        is_out_draft = normalize_doc_code(d.get("doc_type")) == "OUTGOING"
        st.warning("លេខនេះជាលេខព្រាង ។ សូមពិនិត្យ និងបញ្ជាក់")
        st.markdown(
            f"""<div class="number-box">
                <div class="num-caption">លេខលិខិតព្រាង · {doc_badge_html(d["doc_type"])}</div>
                <h2>{html.escape(d["document_no"])}</h2>
                <div class="num-meta">កាលបរិច្ឆេទ៖ {html.escape(d["date"])}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            st.markdown("**សូមពិនិត្យព័ត៌មានទាំងអស់ម្ដងទៀត**")
            show_record(d)

        a, b = st.columns(2)
        with a:
            if st.button("✓ បញ្ជាក់ជាផ្លូវការ", type="primary", use_container_width=True):
                res = api("confirmDraft", draft_id=d["draft_id"], username=st.session_state.user)
                rec = res.get("record") or res.get("data") or {}
                if not isinstance(rec, dict):
                    rec = {}
                rec["document_no"] = clean_doc_number(rec.get("docNumber") or rec.get("document_no") or d.get("document_no", ""))
                rec.setdefault("date", format_date_display(rec.get("docDate") or d.get("date", "")))
                rec.setdefault("doc_type", d.get("doc_type", ""))
                rec.setdefault("subject", d.get("subject", ""))
                rec.setdefault("counterparty", d.get("counterparty", ""))
                rec.setdefault("responsible", _extract_signer(rec) or d.get("responsible", ""))
                rec.setdefault("notes", d.get("notes", ""))
                rec.setdefault("created_by", d.get("created_by", st.session_state.user))
                rec["target_sheet"] = rec.get("targetSheet") or ("Outgoing" if is_out_draft else "Incoming")
                send_telegram_notify(format_record_telegram_message(rec, is_outgoing=is_out_draft))
                st.session_state.last_confirmed = rec
                st.session_state.draft = None
                st.session_state.editing = False
                clear_selection_state(bump_nonce=True)
                st.rerun()
        with b:
            if st.button("✎ កែប្រែ", use_container_width=True):
                st.session_state.editing = not st.session_state.get("editing", False)
                st.rerun()

        if st.button("🏠 ត្រឡប់ទៅទំព័រដើម (បោះបង់លេខព្រាង)", use_container_width=True):
            if d.get("draft_id"):
                api("cancelDraft", silent_error=True, draft_id=d["draft_id"], username=st.session_state.user)
            clear_selection_state(bump_nonce=True)
            st.rerun()

        if st.session_state.get("editing"):
            with st.container(border=True):
                st.markdown("**កែប្រែព័ត៌មានសេចក្តីព្រាង**")
                subject_edit, counterparty_edit, responsible_edit, notes_edit = _render_edit_fields(d, is_out_draft)
                if st.button("រក្សាទុកការកែប្រែ និងពិនិត្យម្ដងទៀត", type="primary", key=f"save_edit_btn_{nonce}"):
                    res = api(
                        "updateDraft",
                        draft_id=d["draft_id"],
                        username=st.session_state.user,
                        subject=subject_edit,
                        counterparty=counterparty_edit,
                        responsible=responsible_edit,
                        signer=responsible_edit,
                        notes=notes_edit,
                    )
                    st.session_state.draft = normalize_draft(res.get("draft") or res.get("data") or {})
                    st.session_state.editing = False
                    st.rerun()
        return

    if st.session_state.get("last_confirmed"):
        r = st.session_state.pop("last_confirmed")
        sheet_label = r.get("target_sheet") or ("Outgoing" if normalize_doc_code(r.get("doc_type")) == "OUTGOING" else "Incoming")
        st.success(f"បានចុះបញ្ជីលេខផ្លូវការ៖ {clean_doc_number(r['document_no'])} (Sheet: {sheet_label})")
        with st.container(border=True):
            show_record(r)

    with st.container(border=True):
        doc_type = st.radio("ជ្រើសរើសប្រភេទលិខិត", ["លិខិតចេញ", "លិខិតចូល"], horizontal=True, key=f"new_doc_type_{nonce}")
        is_outgoing = doc_type == "លិខិតចេញ"

        if is_outgoing:
            subject = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត *", height=80, placeholder="ឧ. របាយការណ៍..., លិខិតអញ្ជើញ..., សំណើ...", key=f"new_subject_{nonce}")
            counterparty = render_dropdown_or_custom(
                "កន្លែងទទួល *",
                RECEIVER_OPTIONS,
                key_prefix="new_cp_out",
                placeholder="ឧ. ក្រសួង ស្ថាប័ន មន្ទីរ អង្គភាព...",
            )
            c1, c2 = st.columns([1, 1.3])
            with c1:
                responsible = render_dropdown_or_custom(
                    "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា *",
                    OWNER_OPTIONS,
                    key_prefix="new_resp_out",
                    placeholder="ឈ្មោះប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា",
                )
            with c2:
                notes = st.text_input("កំណត់សម្គាល់", placeholder="ឧ. ជាចំនួន..., / ភ្ជាប់ឧបសម្ព័ន្ធ...", key=f"new_notes_{nonce}")
            resp_required_label = "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា"
            cp_required_label = "កន្លែងទទួល"
        else:
            counterparty = st.text_input(
                "ក្រសួង មន្ទីរ-អង្គភាព *",
                placeholder="វាយបញ្ចូលឈ្មោះក្រសួង មន្ទីរ-អង្គភាព...",
                key=f"new_cp_in_{nonce}",
            ).strip()
            subject = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត *", height=80, placeholder="ឧ. របាយការណ៍..., លិខិតអញ្ជើញ..., សំណើ...", key=f"new_subject_{nonce}")
            c1, c2 = st.columns([1, 1.3])
            with c1:
                responsible = st.text_input(
                    "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា *",
                    placeholder="ឈ្មោះប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា",
                    key=f"new_resp_in_{nonce}",
                ).strip()
            with c2:
                notes = st.text_input("កំណត់សម្គាល់", placeholder="ឧ. ជាចំនួន..., / ភ្ជាប់ឧបសម្ព័ន្ធ...", key=f"new_notes_{nonce}")
            resp_required_label = "ប្រធានអង្គភាព / អ្នកចុះហត្ថលេខា"
            cp_required_label = "ក្រសួង មន្ទីរ-អង្គភាព"

        submit = st.button("ស្នើលេខចេញ" if is_outgoing else "ចុះបញ្ជីលិខិតចូល", type="primary", use_container_width=True, key=f"new_submit_btn_{nonce}")
        if submit:
            missing = [
                n for n, v in [
                    (cp_required_label, counterparty),
                    (resp_required_label, responsible),
                    ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", subject),
                ] if not str(v or "").strip()
            ]
            if missing:
                st.error("សូមបំពេញ៖ " + " ។ ".join(missing))
            else:
                today_str = date.today().isoformat()
                if is_outgoing:
                    res = api(
                        "reserveDraft",
                        username=st.session_state.user,
                        date=today_str,
                        docDate=today_str,
                        doc_type="OUTGOING",
                        docType="OUTGOING",
                        subject=subject.strip(),
                        counterparty=counterparty.strip(),
                        responsible=responsible.strip(),
                        signer=responsible.strip(),
                        notes=notes.strip(),
                    )
                    st.session_state.draft = normalize_draft(res.get("draft") or res.get("data") or {})
                    st.session_state.editing = False
                    st.rerun()
                else:
                    res_draft = api(
                        "reserveDraft",
                        username=st.session_state.user,
                        date=today_str,
                        docDate=today_str,
                        doc_type="INCOMING",
                        docType="INCOMING",
                        subject=subject.strip(),
                        counterparty=counterparty.strip(),
                        responsible=responsible.strip(),
                        signer=responsible.strip(),
                        notes=notes.strip(),
                    )
                    d_created = normalize_draft(res_draft.get("draft") or res_draft.get("data") or {})
                    res_conf = api("confirmDraft", draft_id=d_created["draft_id"], username=st.session_state.user)
                    rec = res_conf.get("record") or res_conf.get("data") or {}
                    if not isinstance(rec, dict):
                        rec = {}
                    rec["document_no"] = clean_doc_number(rec.get("docNumber") or rec.get("document_no") or d_created.get("document_no", ""))
                    rec.setdefault("date", format_date_display(rec.get("docDate") or d_created.get("date", "")))
                    rec.setdefault("doc_type", "លិខិតចូល")
                    rec.setdefault("subject", subject.strip())
                    rec.setdefault("counterparty", counterparty.strip())
                    rec.setdefault("responsible", _extract_signer(rec) or responsible.strip())
                    rec.setdefault("notes", notes.strip())
                    rec.setdefault("created_by", st.session_state.user)
                    rec["target_sheet"] = rec.get("targetSheet") or "Incoming"
                    send_telegram_notify(format_record_telegram_message(rec, is_outgoing=False))
                    st.session_state.last_confirmed = rec
                    st.session_state.incoming_popup = rec
                    clear_selection_state(bump_nonce=True, keep_popup=True)
                    st.rerun()


def admin_page():
    st.markdown('<div class="doc-title">ផ្ទាំងគ្រប់គ្រង Admin</div>', unsafe_allow_html=True)
    nonce = get_form_nonce()
    t1, t2, t3 = st.tabs(["ការកំណត់លេខ", "បញ្ជីលិខិតផ្លូវការ (ចេញ / ចូល)", "សំណើកែតម្រូវ"])

    with t1:
        s_res = api("getSettings")
        s = s_res.get("settings") or s_res.get("data") or {}
        with st.container(border=True):
            with st.form(f"settings_{nonce}"):
                prefix = st.text_input("អក្សរកាត់សម្រាប់តែលិខិតចេញ (ORG_SUFFIX)", s.get("ORG_SUFFIX") or s.get("prefix") or "ក.រ.គ./២៦")
                year = st.text_input("ឆ្នាំខ្លី (CURRENT_YEAR)", str(s.get("CURRENT_YEAR") or s.get("year_short") or "២៧"))
                c1, c2 = st.columns(2)
                with c1:
                    out = st.number_input("OUTGOING_COUNTER", min_value=0, value=int(float(s.get("OUTGOING_COUNTER") or s.get("out_next") or "0")))
                with c2:
                    inc = st.number_input("INCOMING_COUNTER", min_value=0, value=int(float(s.get("INCOMING_COUNTER") or s.get("in_next") or "0")))
                if st.form_submit_button("រក្សាទុកការកំណត់", type="primary"):
                    api(
                        "saveSettings",
                        username=st.session_state.user,
                        ORG_SUFFIX=prefix.strip(),
                        CURRENT_YEAR=str(year).strip(),
                        OUTGOING_COUNTER=int(out),
                        INCOMING_COUNTER=int(inc),
                    )
                    st.success("បានរក្សាទុកការកំណត់រួចរាល់។")

        with st.container(border=True):
            st.markdown("**📲 ការជូនដំណឹង Telegram**")
            tg_cfg = st.secrets.get("telegram", {})
            has_tg = bool(str(tg_cfg.get("bot_token") or "").strip() and str(tg_cfg.get("chat_id") or "").strip())
            st.caption("ស្ថានភាព Secrets៖ " + ("បានកំណត់ `[telegram]` រួចរាល់" if has_tg else "មិនទាន់បានកំណត់ `[telegram]`"))
            if st.button("📲 សាកល្បងផ្ញើសារ Telegram", key=f"btn_test_telegram_{nonce}"):
                now_str = datetime.now().strftime("%d-%b-%Y %H:%M:%S")
                test_msg = (
                    "<b>🔔 សាកល្បងជូនដំណឹង Telegram</b>\n"
                    f"• ប្រព័ន្ធ៖ ប្រព័ន្ធកត់ត្រាលិខិតចេញ-ចូល\n"
                    f"• អ្នកសាកល្បង៖ {html.escape(st.session_state.user)}\n"
                    f"• ពេលវេលា៖ {html.escape(now_str)}"
                )
                ok, detail = send_telegram_notify(test_msg, return_detail=True)
                if ok:
                    st.success(detail)
                else:
                    st.error(detail)

    with t2:
        if "admin_filters" not in st.session_state:
            st.session_state.admin_filters = {"keyword": "", "start_date": None, "end_date": None}
        if "admin_form_ver" not in st.session_state:
            st.session_state.admin_form_ver = 0

        v = st.session_state.admin_form_ver
        with st.form(f"admin_search_form_{nonce}", clear_on_submit=False):
            col_search, col_from, col_to, col_find, col_clear = st.columns(
                [3.4, 1.35, 1.35, 0.72, 0.72],
                vertical_alignment="bottom",
            )
            with col_search:
                f_keyword = st.text_input(
                    "ស្វែងរក",
                    value=st.session_state.admin_filters["keyword"],
                    placeholder="លេខលិខិត, កម្មវត្ថុ, អង្គភាព...",
                    key=f"admin_kw_{nonce}_{v}",
                )
            with col_from:
                f_start = st.date_input(
                    "ពីថ្ងៃទី",
                    value=st.session_state.admin_filters["start_date"],
                    format="DD-MM-YYYY",
                    key=f"admin_start_{nonce}_{v}",
                )
            with col_to:
                f_end = st.date_input(
                    "ដល់ថ្ងៃទី",
                    value=st.session_state.admin_filters["end_date"],
                    format="DD-MM-YYYY",
                    key=f"admin_end_{nonce}_{v}",
                )
            with col_find:
                submitted = st.form_submit_button("ស្វែងរក", type="primary", use_container_width=True, help="ស្វែងរក")
            with col_clear:
                cleared = st.form_submit_button("សម្អាត", use_container_width=True, help="សម្អាត")

        if submitted:
            if f_start and f_end and f_start > f_end:
                st.warning("កាលបរិច្ឆេទ «ពីថ្ងៃទី» ធំជាង «ដល់ថ្ងៃទី»។")
            st.session_state.admin_filters = {"keyword": f_keyword.strip(), "start_date": f_start, "end_date": f_end}
            st.rerun()

        if cleared:
            st.session_state.admin_filters = {"keyword": "", "start_date": None, "end_date": None}
            st.session_state.admin_form_ver += 1
            st.rerun()

        active = st.session_state.admin_filters
        keyword = active["keyword"]
        start_date = active["start_date"]
        end_date = active["end_date"]

        filter_parts = []
        if keyword:
            filter_parts.append(f"ពាក្យគន្លឹះ៖ «{keyword}»")
        if start_date:
            filter_parts.append(f"ពីថ្ងៃទី៖ {format_date_display(start_date)}")
        if end_date:
            filter_parts.append(f"ដល់ថ្ងៃទី៖ {format_date_display(end_date)}")
        st.caption("កំពុងបង្ហាញ៖ " + (" · ".join(filter_parts) if filter_parts else "បញ្ជីទាំងអស់"))

        rec_res = api("listRecords", keyword=keyword)
        records = rec_res.get("records") or rec_res.get("data") or []

        if start_date or end_date:
            filtered = []
            for r in records:
                d = _parse_date_safe(r.get("docDate") or r.get("date") or r.get("doc_date"))
                if d is None:
                    continue
                if start_date and d < start_date:
                    continue
                if end_date and d > end_date:
                    continue
                filtered.append(r)
            records = filtered

        _, _, out_count, in_count = _split_and_group_by_date(records)
        outgoing_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING"]
        incoming_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "INCOMING"]

        m1, m2, m3, m_save = st.columns([1.0, 1.0, 1.0, 0.32])
        m1.metric("លិខិតចេញ (Outgoing)", out_count)
        m2.metric("លិខិតចូល (Incoming)", in_count)
        m3.metric("សរុបទាំងអស់", len(records))
        with m_save:
            st.markdown('<div class="compact-save-popover" style="padding-top: 4px;">', unsafe_allow_html=True)
            with st.popover("💾", help="រក្សាទុក / នាំចេញរបាយការណ៍"):
                export_mode = st.radio(
                    "ជ្រើសរើសប្រភេទរបាយការណ៍",
                    options=["split", "incoming", "outgoing"],
                    format_func=lambda x: {
                        "split": "២ ប្រភេទ (ចូល + ចេញ)",
                        "incoming": "📥 តែលិខិតចូល",
                        "outgoing": "📤 តែលិខិតចេញ",
                    }[x],
                    key=f"export_mode_{nonce}",
                )
                mode_tag = {"split": "all_split", "incoming": "incoming", "outgoing": "outgoing"}[export_mode]

                if st.button("📄 PDF", use_container_width=True, key=f"pop_export_pdf_{nonce}"):
                    st.session_state.trigger_pdf_once = export_mode
                    st.rerun()
                try:
                    st.download_button(
                        "📝 Word",
                        build_word_bytes(records, out_count, in_count, keyword, mode=export_mode),
                        file_name=f"document_report_{mode_tag}_{date.today().isoformat()}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True,
                        key=f"pop_export_word_{nonce}",
                    )
                except ModuleNotFoundError:
                    st.caption("ខ្វះ python-docx")
                try:
                    st.download_button(
                        "📊 Excel",
                        build_excel_bytes(records, mode=export_mode),
                        file_name=f"document_report_{mode_tag}_{date.today().isoformat()}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        key=f"pop_export_excel_{nonce}",
                    )
                except ModuleNotFoundError:
                    st.caption("ខ្វះ openpyxl")
            st.markdown("</div>", unsafe_allow_html=True)

        pdf_mode = st.session_state.pop("trigger_pdf_once", None)
        if pdf_mode:
            trigger_popup_pdf_report(records, out_count, in_count, keyword, mode=pdf_mode)

        sub_out, sub_in = st.tabs([f"📤 លិខិតចេញ ({out_count})", f"📥 លិខិតចូល ({in_count})"])
        with sub_out:
            render_doc_table(outgoing_rows, doc_type="outgoing")
        with sub_in:
            render_doc_table(incoming_rows, doc_type="incoming")

    with t3:
        corr_res = api("listCorrections")
        items = corr_res.get("corrections") or corr_res.get("data") or []
        pending = [x for x in items if str(x.get("status", "")).lower() == "pending"]
        if not pending:
            st.info("មិនមានសំណើកំពុងរង់ចាំ។")
        for x in pending:
            cid = str(x.get("correction_id") or x.get("requestId") or "")
            with st.expander(f'{clean_doc_number(x.get("document_no") or x.get("docNumber") or "")} — {x.get("requested_by") or x.get("requestedBy") or "—"}'):
                st.write("ចំណុចត្រូវកែ៖", x.get("field") or "—")
                st.write("តម្លៃថ្មី៖", x.get("requested_value") or x.get("proposedChanges") or "—")
                st.write("មូលហេតុ៖", x.get("reason") or "—")
                with st.form(f"corr_{cid}_{nonce}"):
                    replacement = st.text_input("តម្លៃដែល Admin អនុម័ត", x.get("requested_value") or x.get("proposedChanges") or "")
                    decision = st.radio("លទ្ធផល", ["Approved", "Rejected"], horizontal=True)
                    if st.form_submit_button("ដោះស្រាយ", type="primary"):
                        api("resolveCorrection", correction_id=cid, username=st.session_state.user, decision=decision, replacement=replacement)
                        st.rerun()


restore_auth_from_query()

if "user" not in st.session_state:
    login()
else:
    with st.sidebar:
        render_sidebar_brand()
        st.markdown("## 📘 ប្រព័ន្ធចុះបញ្ជីលេខលិខិត")
        st.write("អ្នកប្រើ៖ " + st.session_state.user)
        st.write("តួនាទី៖ " + ("Admin" if st.session_state.role == "admin" else "Staff"))
        st.divider()
        if st.button("🏠 ទំព័រដើម", use_container_width=True, key="sidebar_home_btn"):
            if st.session_state.get("draft") and st.session_state["draft"].get("draft_id"):
                api("cancelDraft", silent_error=True, draft_id=st.session_state["draft"]["draft_id"], username=st.session_state.user)
            clear_selection_state(bump_nonce=True)
            st.rerun()
        if st.button("ចាកចេញ", use_container_width=True, key="sidebar_logout_btn"):
            clear_persisted_auth()
            st.rerun()
    admin_page() if st.session_state.role == "admin" else staff_page()

# --- ផ្ទាំងរក្សាសិទ្ធ (Copyright Footer) ---
st.markdown("---")
st.markdown(
    """
    <div style="
        text-align: center;
        font-family: 'Khmer OS Siemreap', 'Battambang', sans-serif;
        font-size: 12px;
        color: #1f4e78;
        line-height: 1.8;
        padding: 12px 0;
    ">
        © ២០២៧ <strong style="font-family: 'Khmer OS Siemreap', serif; color: #0b2e59;">រក្សាសិទ្ធិគ្រប់យ៉ាងដោយៈ សាខា ប.ស.ស. ខេត្តពោធិ៍សាត់</strong>។
        ហាមថតចម្លង ឬផ្សព្វផ្សាយបន្តដោយគ្មានការអនុញ្ញាតជាលាយលក្ខណ៍អក្សរ។ | All Rights Reserved by: NSSF Branch of Pursat Province . Unauthorized reproduction or distribution without prior written permission is strictly prohibited.
    </div>
    """,
    unsafe_allow_html=True,
)
