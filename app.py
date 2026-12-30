from datetime import date, datetime
import hashlib
import hmac
import html
import io
import json
import re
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
# ប្រើ raw.githubusercontent.com ជំនួស /blob/ (បើ repo ប្រើ branch main សូមប្តូរ master -> main)
ORG_LOGO_URL = "https://raw.githubusercontent.com/nssfpursat-afk/letterinout/master/nssf_logo.png"
ORG_LOGO_FALLBACK_URL = "https://raw.githubusercontent.com/nssfpursat-afk/letterinout/main/nssf_logo.png"

# =========================================================
# បញ្ជីជម្រើស Dropdown (បញ្ចូលឈ្មោះគំរូស្រាប់ — កែជាឈ្មោះពិតពេលក្រោយ)
# =========================================================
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


def get_form_nonce() -> int:
    if "form_nonce" not in st.session_state:
        st.session_state.form_nonce = 0
    return st.session_state.form_nonce


def clear_selection_state(bump_nonce: bool = True):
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

    for k in [
        "draft", "editing", "last_confirmed",
        "trigger_pdf_once", "admin_filters", "admin_form_ver",
    ]:
        st.session_state.pop(k, None)

    if bump_nonce:
        st.session_state.form_nonce = st.session_state.get("form_nonce", 0) + 1


def set_persisted_auth(username: str, role: str):
    next_nonce = st.session_state.get("form_nonce", 0) + 1
    st.session_state.clear()
    st.session_state.form_nonce = next_nonce
    st.session_state.user = username
    st.session_state.role = role
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]


def clear_persisted_auth():
    next_nonce = st.session_state.get("form_nonce", 0) + 1
    st.session_state.clear()
    st.session_state.form_nonce = next_nonce
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]


def restore_auth_from_query():
    for qp in ["u", "r", "s"]:
        if qp in st.query_params:
            del st.query_params[qp]
    if "form_nonce" not in st.session_state:
        st.session_state.form_nonce = 0


def render_sidebar_brand():
    safe_org = html.escape(ORG_NAME_KH)
    logo_url = str(ORG_LOGO_URL or "").strip()
    fallback_url = str(ORG_LOGO_FALLBACK_URL or "").strip()

    if logo_url:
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
        f"• ម្ចាស់លិខិត៖ {resp}\n"
        f"• កំណត់សម្គាល់៖ {notes}\n"
        f"• អ្នកបញ្ចូល៖ {by}"
    )


st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Battambang:wght@400;700&family=Kantumruy+Pro:wght@400;600;700&family=Moul&display=swap');

:root {
    --font-khmer: "Kantumruy Pro", "Khmer OS Battambang", "Khmer OS Siemreap", sans-serif;
    --font-title: "Moul", "Kantumruy Pro", "Khmer OS Battambang", serif;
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
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] *,
[data-testid="stHeading"],
[data-testid="stHeading"] *,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] *,
input, textarea, select {
    font-family: var(--font-khmer) !important;
    letter-spacing: 0px !important;
    text-shadow: none !important;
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
    padding: 10px 8px 12px 8px;
    margin-bottom: 8px;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 12px;
}
.sidebar-logo-img {
    width: 68px;
    height: 68px;
    object-fit: contain;
    border-radius: 12px;
    background: #ffffff;
    padding: 4px;
    margin-bottom: 8px;
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.2);
}
.sidebar-logo-badge {
    width: 60px;
    height: 60px;
    border-radius: 50%;
    background: linear-gradient(135deg, #fbbf24 0%, #d97706 100%);
    color: var(--navy-dark);
    font-weight: 700;
    font-size: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 8px;
    border: 2px solid rgba(255, 255, 255, 0.85);
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.2);
}
.sidebar-org-name {
    font-size: 13.5px;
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

/* Header Banner */
.doc-title {
    position: relative;
    background: linear-gradient(105deg, var(--navy-dark) 0%, var(--navy-main) 58%, var(--navy-light) 100%);
    color: #ffffff !important;
    font-family: var(--font-title) !important;
    padding: 16px 24px 16px 28px !important;
    border-radius: 12px !important;
    border-left: 6px solid var(--gold) !important;
    font-size: 17.5px !important;
    font-weight: 400 !important;
    line-height: 1.95 !important;
    margin-top: 0.25rem !important;
    margin-bottom: 1rem !important;
    overflow: visible !important;
    box-shadow: 0 6px 18px rgba(11, 41, 70, 0.16);
}

/* Draft Number Box */
.number-box {
    background: linear-gradient(180deg, #ffffff 0%, var(--soft-blue-bg) 100%);
    border: 1px solid var(--soft-blue-border);
    padding: 14px 18px;
    border-radius: 12px;
    text-align: center;
    margin-bottom: 0.8rem;
    box-shadow: 0 3px 10px rgba(18, 63, 107, 0.06);
}
.number-box .num-caption {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-muted);
}
.number-box h2 {
    color: var(--navy-dark) !important;
    margin: 4px 0 !important;
    font-size: 23px !important;
    font-weight: 700 !important;
}
.number-box .num-meta {
    font-size: 13px;
    color: var(--navy-main);
    font-weight: 600;
}

/* Badges */
.doc-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 12px;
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
    font-size: 12.5px !important;
    color: var(--text-muted) !important;
    font-weight: 600 !important;
}
[data-testid="stMetricValue"] {
    font-size: 24px !important;
    color: var(--navy-dark) !important;
    font-weight: 700 !important;
    line-height: 1.25 !important;
}

/* Record Grid */
.rec-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px 20px;
}
.rec-item {
    padding: 4px 0 6px 0;
    border-bottom: 1px dashed var(--border-subtle);
}
.rec-item.full {
    grid-column: 1 / -1;
    border-bottom: none;
}
.rec-label {
    font-size: 12px;
    color: var(--navy-main);
    font-weight: 700;
}
.rec-val {
    font-size: 14px;
    color: var(--text-main);
    margin-top: 2px;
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

/* Inline Filter Form Buttons */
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
    .doc-title { font-size: 15px !important; padding: 14px 16px !important; line-height: 1.9 !important; }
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
    choices = clean_options + [CUSTOM_OPTION]

    init_val = str(initial_value or "").strip()
    if init_val and init_val in clean_options:
        default_choice = init_val
        default_custom = ""
    elif init_val:
        default_choice = CUSTOM_OPTION
        default_custom = init_val
    else:
        default_choice = clean_options[0] if clean_options else CUSTOM_OPTION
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
    return selected.strip()


def show_record(r):
    is_outgoing = normalize_doc_code(r.get("doc_type") or r.get("docType")) == "OUTGOING"
    cp_label = "អ្នកទទួល / អង្គភាពទទួល" if is_outgoing else "អ្នកផ្ញើ / អង្គភាពផ្ញើ"
    ordered_items = [
        ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
        (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
        ("អ្នកទទួលខុសត្រូវ(រៀបចំឯកសារ) ***", r.get("responsible", ""), False),
        ("កំណត់សម្គាល់", r.get("notes", ""), True),
    ] if is_outgoing else [
        (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
        ("អ្នកទទួលខុសត្រូវ(រៀបចំឯកសារ) ***", r.get("responsible", ""), False),
        ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
        ("កំណត់សម្គាល់", r.get("notes", ""), True),
    ]
    items_html = [
        f'<div class="{"rec-item full" if is_full else "rec-item"}"><div class="rec-label">{label}</div><div class="rec-val">{html.escape(str(raw_val or "—").strip() or "—")}</div></div>'
        for label, raw_val, is_full in ordered_items
    ]
    st.markdown(f'<div class="rec-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)


def build_excel_bytes(records):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "បញ្ជីលិខិតចេញ-ចូល"
    ws.append(["ល.រ", "Sheet", "ប្រភេទលិខិត", "លេខលិខិត", "កាលបរិច្ឆេទ", "កម្មវត្ថុ", "អង្គភាពពាក់ព័ន្ធ", "អ្នកបញ្ចូល"])
    for idx, r in enumerate(records, start=1):
        ws.append([
            idx,
            r.get("sheetName") or ("Outgoing" if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING" else "Incoming"),
            to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—",
            clean_doc_number(r.get("docNumber") or r.get("document_no") or ""),
            format_date_display(r.get("docDate") or r.get("date") or ""),
            str(r.get("subject") or "—"),
            str(r.get("senderOrReceiver") or r.get("counterparty") or "—"),
            str(r.get("createdBy") or r.get("created_by") or "—"),
        ])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def build_word_bytes(records, outgoing_count, incoming_count, keyword=""):
    from docx import Document

    doc = Document()
    doc.add_heading("របាយការណ៍បញ្ជីលិខិតចេញ-ចូល", level=1)
    summary = (
        f"កាលបរិច្ឆេទ៖ {format_date_display(date.today())} | "
        f"លិខិតចេញ៖ {to_khmer_digits(outgoing_count)} | "
        f"លិខិតចូល៖ {to_khmer_digits(incoming_count)} | "
        f"សរុប៖ {to_khmer_digits(len(records))}"
    )
    if keyword:
        summary += f" | ពាក្យស្វែងរក៖ {keyword}"
    doc.add_paragraph(summary)
    headers = ["ល.រ", "ប្រភេទ", "លេខលិខិត", "កាលបរិច្ឆេទ", "កម្មវត្ថុ", "អង្គភាពពាក់ព័ន្ធ"]
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h
    for idx, r in enumerate(records, start=1):
        cells = table.add_row().cells
        cells[0].text = to_khmer_digits(idx)
        cells[1].text = to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—"
        cells[2].text = clean_doc_number(r.get("docNumber") or r.get("document_no") or "")
        cells[3].text = format_date_display(r.get("docDate") or r.get("date") or "")
        cells[4].text = str(r.get("subject") or "—")
        cells[5].text = str(r.get("senderOrReceiver") or r.get("counterparty") or "—")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def trigger_popup_pdf_report(records, outgoing_count, incoming_count, keyword=""):
    today_disp = format_date_display(date.today())
    filter_note = f"ពាក្យស្វែងរក៖ «{html.escape(keyword)}»" if keyword else "បញ្ជីទាំងអស់"
    rows_html = []
    for idx, r in enumerate(records, start=1):
        doc_no = html.escape(clean_doc_number(r.get("docNumber") or r.get("document_no") or ""))
        doc_t = html.escape(str(to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—"))
        d_str = html.escape(str(format_date_display(r.get("docDate") or r.get("date") or "")))
        subj = html.escape(str(r.get("subject") or "—"))
        cp = html.escape(str(r.get("senderOrReceiver") or r.get("counterparty") or "—"))
        by = html.escape(str(r.get("createdBy") or r.get("created_by") or "—"))
        rows_html.append(f"<tr><td>{to_khmer_digits(idx)}</td><td>{doc_t}</td><td>{doc_no}</td><td>{d_str}</td><td>{subj}</td><td>{cp}</td><td>{by}</td></tr>")
    tbody_content = "".join(rows_html) if rows_html else '<tr><td colspan="7" style="text-align:center;">មិនមានទិន្នន័យ</td></tr>'
    html_doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>របាយការណ៍</title>
<style>body{{font-family:"Kantumruy Pro",sans-serif;margin:24px;color:#0f172a;}}h2{{color:#0f3559;}}table{{width:100%;border-collapse:collapse;font-size:12px;}}th,td{{border:1px solid #cbd5e1;padding:6px;}}th{{background:#eff6ff;color:#0f3559;}}@media print{{.no-print{{display:none;}}}}</style></head>
<body><div class="no-print"><button onclick="window.print()">🖨️ បោះពុម្ព / PDF</button></div><h2>របាយការណ៍បញ្ជីលិខិតចេញ-ចូល</h2><div>{today_disp} · {filter_note} · ចេញ: {outgoing_count} · ចូល: {incoming_count} · សរុប: {len(records)}</div><br>
<table><thead><tr><th>ល.រ</th><th>ប្រភេទ</th><th>លេខលិខិត</th><th>កាលបរិច្ឆេទ</th><th>កម្មវត្ថុ</th><th>អង្គភាព</th><th>អ្នកបញ្ចូល</th></tr></thead><tbody>{tbody_content}</tbody></table>
<script>window.onload=()=>setTimeout(()=>window.print(),200);</script></body></html>"""
    escaped_html = html_doc.replace("\\", "\\\\").replace("`", "\\`").replace("</script>", "<\\/script>")
    components.html(f"""<script>(function(){{const b=new Blob([`{escaped_html}`],{{type:'text/html;charset=utf-8'}});const u=URL.createObjectURL(b);const w=window.open(u,'_blank','width=960,height=720');if(!w)alert('សូមអនុញ្ញាត Pop-up');}})();</script>""", height=1, width=1)


@st.dialog("✏️ កែប្រែព័ត៌មានលិខិត")
def edit_dialog(record: dict, doc_type: str):
    rid = str(record.get("id") or record.get("record_id") or record.get("docNumber") or record.get("document_no") or "")
    doc_no = clean_doc_number(record.get("docNumber") or record.get("document_no") or record.get("doc_no") or "")
    doc_date = record.get("docDate") or record.get("date") or record.get("doc_date") or ""
    subject = record.get("subject") or ""
    unit = record.get("senderOrReceiver") or record.get("counterparty") or record.get("unit") or ""
    note = record.get("notes") or record.get("note") or record.get("remarks") or ""
    status = record.get("status") or "CONFIRMED"

    with st.form(f"edit_form_{doc_type}_{rid}"):
        new_doc_no = st.text_input("លេខលិខិត", value=str(doc_no))
        new_doc_date = st.text_input("កាលបរិច្ឆេទ", value=str(format_date_display(doc_date)))
        new_subject = st.text_area("កម្មវត្ថុ", value=str(subject), height=80)
        new_unit = st.text_input("អង្គភាពពាក់ព័ន្ធ", value=str(unit))
        new_note = st.text_area("កំណត់សម្គាល់", value=str(note), height=70)
        if st.form_submit_button("💾 រក្សាទុកការកែប្រែ", type="primary"):
            api("updateRecord", username=st.session_state.user, doc_type=doc_type, docType=doc_type, id=rid, record_id=rid,
                docNumber=clean_doc_number(new_doc_no), docDate=new_doc_date.strip(), subject=new_subject.strip(),
                senderOrReceiver=new_unit.strip(), notes=new_note.strip(), status=status)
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

    table_rows = []
