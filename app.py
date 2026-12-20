from datetime import date, datetime
import io
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="ប្រព័ន្ធកត់ត្រាលិខិតចេញ-ចូល",
    page_icon="📘",
    layout="wide",
)

EN_MONTHS_SHORT = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dec",
}

KH_MONTHS = {
    1: "មករា",
    2: "កុម្ភៈ",
    3: "មីនា",
    4: "មេសា",
    5: "ឧសភា",
    6: "មិថុនា",
    7: "កក្កដា",
    8: "សីហា",
    9: "កញ្ញា",
    10: "តុលា",
    11: "វិច្ឆិកា",
    12: "ធ្នូ",
}

KH_DIGITS = str.maketrans("0123456789", "០១២៣៤៥៦៧៨៩")


def to_khmer_digits(text):
    return str(text or "").translate(KH_DIGITS)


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
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%m-%d-%Y",
        "%d-%b-%Y",
        "%a %b %d %Y %H:%M:%S GMT%z",
        "%a %b %d %Y %H:%M:%S GMT",
        "%a %b %d %Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue

    parts = s.split()
    if len(parts) >= 4:
        short_4 = " ".join(parts[:4])
        try:
            return datetime.strptime(short_4, "%a %b %d %Y").date()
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


st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Battambang:wght@400;700&family=Kantumruy+Pro:wght@400;600;700&family=Moul&display=swap');

:root {
    --font-khmer: "Kantumruy Pro", "Khmer OS Battambang", "Khmer OS Siemreap", sans-serif;
    --font-title: "Moul", "Kantumruy Pro", "Khmer OS Battambang", serif;
    --navy-dark: #0f3559;
    --navy-main: #123f6b;
    --navy-light: #1e609e;
    --gold-accent: #ffd700;
    --surface-bg: #f4f7fb;
    --soft-blue-bg: #eef5fc;
    --soft-blue-border: #c5dcf5;
    --text-main: #0f172a;
    --text-muted: #475569;
    --border-subtle: #e2e8f0;
}

[data-testid="stAppViewContainer"] {
    background-color: var(--surface-bg);
}

/* កំណត់ Font និងពណ៌អក្សរខ្មែរទូទៅ ដោយមិនសង្កត់លើ Icon */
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

/* រក្សា Font Icon ដើមរបស់ Streamlit ឱ្យដំណើរការធម្មតា */
[data-testid="stIconMaterial"],
.material-symbols-rounded,
.material-symbols-outlined {
    font-family: "Material Symbols Rounded", "Material Icons" !important;
    font-weight: normal !important;
    font-style: normal !important;
    letter-spacing: normal !important;
    text-transform: none !important;
}

/* ជំនួសប៊ូតុងបើក Sidebar (ពេល Sidebar បិទ) ទៅជាសញ្ញា ☰ */
[data-testid="stSidebarCollapsedControl"] button > *,
[data-testid="collapsedControl"] button > * {
    display: none !important;
}

[data-testid="stSidebarCollapsedControl"] button,
[data-testid="collapsedControl"] button {
    position: relative !important;
    width: 38px !important;
    height: 38px !important;
    min-width: 38px !important;
    border-radius: 8px !important;
    background-color: #eef5fc !important;
    border: 1px solid #c5dcf5 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 !important;
    box-shadow: 0 2px 6px rgba(15, 53, 89, 0.08) !important;
}

[data-testid="stSidebarCollapsedControl"] button:hover,
[data-testid="collapsedControl"] button:hover {
    background-color: #dcebfa !important;
    border-color: #9ec5ec !important;
}

[data-testid="stSidebarCollapsedControl"] button::after,
[data-testid="collapsedControl"] button::after {
    content: "☰" !important;
    font-family: var(--font-khmer), sans-serif !important;
    font-size: 19px !important;
    font-weight: 700 !important;
    line-height: 1 !important;
    color: #0f3559 !important;
    display: inline-block !important;
}

/* ស្ដារ Icon ភ្នែក (visibility) ក្នុងប្រអប់ពាក្យសម្ងាត់ */
[data-testid="stTextInput"] [data-testid="stIconMaterial"],
[data-testid="stTextInput"] button [data-testid="stIconMaterial"] {
    font-family: "Material Symbols Rounded", "Material Icons" !important;
    font-size: 20px !important;
    line-height: 1 !important;
    color: #475569 !important;
    opacity: 1 !important;
}

/* បង្កើន padding-top ឱ្យផុតពីរបារ Header របស់ Streamlit */
.block-container,
[data-testid="stAppViewContainer"] .main .block-container,
section.main > div.block-container {
    padding-top: 3.5rem !important;
    padding-bottom: 1.2rem !important;
    max-width: 1120px !important;
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
    padding-top: 0.7rem !important;
    padding-bottom: 0.7rem !important;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--navy-dark) 0%, var(--navy-main) 100%) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
[data-testid="stSidebar"] .block-container {
    padding-top: 1.1rem !important;
    padding-bottom: 1rem !important;
    padding-left: 1.05rem !important;
    padding-right: 1.05rem !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
[data-testid="stSidebar"] [data-testid="stHeading"],
[data-testid="stSidebar"] [data-testid="stHeading"] * {
    color: #ffffff !important;
    font-family: var(--font-khmer) !important;
    line-height: 1.65 !important;
    letter-spacing: 0px !important;
    text-shadow: none !important;
}
[data-testid="stSidebar"] [data-testid="stIconMaterial"] {
    color: #ffffff !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.16) !important;
    margin: 0.65rem 0 !important;
}

/* Logout button inside sidebar */
[data-testid="stSidebar"] .stButton > button {
    background-color: #ffffff !important;
    color: #0f3559 !important;
    border: 1px solid #cbd5e1 !important;
    font-weight: 600 !important;
    opacity: 1 !important;
    visibility: visible !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background-color: #e0f2fe !important;
    color: #0c2d48 !important;
    border-color: #7dd3fc !important;
}
[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stButton > button span {
    color: #0f3559 !important;
    font-weight: 600 !important;
}

/* Page Title Banner */
.doc-title {
    background: linear-gradient(95deg, var(--navy-dark) 0%, var(--navy-main) 55%, var(--navy-light) 100%);
    color: #ffffff !important;
    font-family: var(--font-title) !important;
    padding: 15px 22px !important;
    border-radius: 10px !important;
    font-size: 18px !important;
    font-weight: 400 !important;
    line-height: 1.9 !important;
    margin-top: 0.25rem !important;
    margin-bottom: 0.85rem !important;
    box-shadow: 0 3px 10px rgba(15, 53, 89, 0.14);
    overflow: visible !important;
}

/* Draft Number Highlight Box */
.number-box {
    background: linear-gradient(180deg, #f4f9ff 0%, var(--soft-blue-bg) 100%);
    border: 1px solid var(--soft-blue-border);
    padding: 12px 16px;
    border-radius: 10px;
    text-align: center;
    margin-top: 0.2rem;
    margin-bottom: 0.7rem;
    color: var(--navy-dark);
    box-shadow: 0 2px 5px rgba(18, 63, 107, 0.05);
}
.number-box .num-caption {
    font-size: 13.5px;
    font-weight: 600;
    color: var(--text-muted);
    line-height: 1.6 !important;
}
.number-box h2 {
    color: var(--navy-light) !important;
    margin: 3px 0 !important;
    font-size: 22px !important;
    font-weight: 700 !important;
    line-height: 1.6 !important;
}
.number-box .num-meta {
    font-size: 13.5px;
    color: var(--navy-main);
    line-height: 1.6 !important;
    margin-top: 1px;
}

/* Badges for Outgoing vs Incoming */
.doc-badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    line-height: 1.5 !important;
}
.badge-out {
    background-color: #dbeafe;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
}
.badge-in {
    background-color: #ccfbf1;
    color: #0f766e;
    border: 1px solid #99f6e4;
}

/* Record Details Grid */
.rec-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 6px 20px;
    padding: 2px 2px;
}
.rec-item {
    padding: 4px 0 6px 0;
    border-bottom: 1px dashed var(--border-subtle);
}
.rec-item.full {
    grid-column: 1 / -1;
    border-bottom: none;
    padding-bottom: 2px;
}
.rec-label {
    font-size: 12.5px;
    color: var(--navy-main);
    font-weight: 700;
    line-height: 1.55 !important;
}
.rec-val {
    font-size: 14.5px;
    color: var(--text-main);
    line-height: 1.65 !important;
    margin-top: 2px;
    word-break: break-word;
}

/* Compact Save (💾) Droplist Button */
.compact-save-popover [data-testid="stPopover"] > button {
    width: 40px !important;
    height: 40px !important;
    min-width: 40px !important;
    padding: 0 !important;
    border-radius: 10px !important;
    background-color: #eef5fc !important;
    border: 1px solid #c5dcf5 !important;
    color: #0f3559 !important;
    font-size: 17px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    box-shadow: 0 2px 6px rgba(15, 53, 89, 0.08) !important;
}
.compact-save-popover [data-testid="stPopover"] > button:hover {
    background-color: #dcebfa !important;
    border-color: #9ec5ec !important;
}
.compact-save-popover [data-testid="stPopover"] > button [data-testid="stIconMaterial"] {
    display: none !important;
}

/* លាក់ iframe print trigger */
iframe[title="streamlit_components_v1.components_html"] {
    display: none !important;
}

/* =====================================================================
   កែឱ្យ "ឈ្មោះម្ចាស់លិខិត" ស្មើនឹងប្រអប់ផ្សេងៗ (កម្ពស់ + Placeholder)
   ===================================================================== */
[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) {
    padding: 0 !important;
    margin-bottom: 0.35rem !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) [data-testid="stWidgetLabel"] p {
    font-family: var(--font-khmer) !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    color: var(--navy-dark) !important;
    line-height: 1.6 !important;
    padding: 0 !important;
    margin: 0 0 0.15rem 0 !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) div[data-baseweb="base-input"],
[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) div[data-baseweb="input"] {
    min-height: 42px !important;
    height: 42px !important;
    border-radius: 8px !important;
    background-color: #ffffff !important;
    align-items: center !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) input {
    font-family: var(--font-khmer) !important;
    font-size: 14px !important;
    line-height: 1.5 !important;
    color: #0f172a !important;
    padding: 8px 12px !important;
    margin: 0 !important;
    height: 100% !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) input::placeholder {
    font-family: var(--font-khmer) !important;
    font-size: 13.5px !important;
    line-height: 1.5 !important;
    color: #8a95a6 !important;
    opacity: 1 !important;
}

[data-testid="stHorizontalBlock"] {
    align-items: flex-start !important;
    gap: 0.75rem !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) [data-testid="stWidgetLabel"],
[data-testid="stTextInput"]:has(input[aria-label*="កំណត់សម្គាល់"]) [data-testid="stWidgetLabel"] {
    min-height: 28px !important;
    display: flex !important;
    align-items: flex-end !important;
    margin-bottom: 4px !important;
}

[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) {
    margin-top: -2px !important;
}

/* =====================================================================
   ប្លុកសញ្ញាផ្កាយក្រហម (*) សម្រាប់ Field ដែលមិនអាចរំលងបាន
   ===================================================================== */
[data-testid="stTextInput"]:has(input[aria-label*="កម្មវត្ថុ / ខ្លឹមសារលិខិត"]) [data-testid="stWidgetLabel"] p::after,
[data-testid="stTextArea"]:has(textarea[aria-label*="កម្មវត្ថុ / ខ្លឹមសារលិខិត"]) [data-testid="stWidgetLabel"] p::after,
[data-testid="stTextInput"]:has(input[aria-label*="កន្លែងទទួល"]) [data-testid="stWidgetLabel"] p::after,
[data-testid="stTextInput"]:has(input[aria-label*="អង្គភាពផ្ញើ"]) [data-testid="stWidgetLabel"] p::after,
[data-testid="stTextInput"]:has(input[aria-label*="ឈ្មោះម្ចាស់លិខិត"]) [data-testid="stWidgetLabel"] p::after {
    content: " *" !important;
    color: #dc2626 !important;
    font-weight: 700 !important;
    font-size: 15px !important;
    vertical-align: baseline !important;
    line-height: 1 !important;
    margin-left: 2px !important;
}

@media (max-width: 768px) {
    .rec-grid {
        grid-template-columns: 1fr;
        gap: 6px;
    }
    .doc-title {
        font-size: 16px;
        padding: 13px 16px !important;
    }
}

[data-testid="stVerticalBlock"] > div {
    gap: 0.35rem !important;
}
[data-testid="stTextInput"],
[data-testid="stTextArea"],
[data-testid="stNumberInput"],
[data-testid="stRadio"] {
    margin-bottom: 0.35rem !important;
}
[data-testid="stWidgetLabel"] p {
    font-size: 14px !important;
    font-weight: 700 !important;
    color: var(--navy-dark) !important;
    line-height: 1.6 !important;
    margin-bottom: 0.15rem !important;
}
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {
    font-family: var(--font-khmer) !important;
    border-radius: 8px !important;
    padding: 0.42rem 0.9rem !important;
    font-weight: 600 !important;
    line-height: 1.6 !important;
}
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 6px;
    margin-bottom: 0.45rem;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    padding: 6px 14px !important;
    border-radius: 8px 8px 0 0 !important;
    font-weight: 600 !important;
}
</style>""",
    unsafe_allow_html=True,
)


def api(action, **payload):
    a = st.secrets.get("app", {})
    if not a.get("apps_script_url") or not a.get("api_token"):
        st.error("សូមកំណត់ Apps Script URL និង API token ក្នុង Streamlit Secrets ជាមុន។")
        st.stop()
    try:
        if "role" not in payload and st.session_state.get("role"):
            payload["role"] = st.session_state.role
        r = requests.post(
            a["apps_script_url"],
            json={"token": a["api_token"], "action": action, "payload": payload},
            timeout=35,
        )
        r.raise_for_status()
        data = r.json()
        ok = data.get("ok") if "ok" in data else data.get("success")
        if not ok:
            raise ValueError(data.get("error") or data.get("message") or "API error")
        return data
    except Exception as e:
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
    if code == "OUTGOING":
        return f'<span class="doc-badge badge-out">{label}</span>'
    if code == "INCOMING":
        return f'<span class="doc-badge badge-in">{label}</span>'
    return f'<span class="doc-badge badge-out">{label}</span>'


def normalize_draft(raw):
    if not isinstance(raw, dict):
        return {}
    d = dict(raw)
    d["draft_id"] = d.get("draft_id") or d.get("draftId") or ""
    d["document_no"] = d.get("document_no") or d.get("docNumber") or ""
    raw_date = d.get("date") or d.get("docDate") or ""
    d["date"] = format_date_display(raw_date)
    d["doc_type"] = to_khmer_doc_type(d.get("doc_type") or d.get("docType") or "")
    d["counterparty"] = d.get("counterparty") or d.get("senderOrReceiver") or ""
    d["notes"] = d.get("notes") or ""
    d["created_by"] = d.get("created_by") or d.get("requestedBy") or st.session_state.get("user", "")
    return d


def show_record(r):
    is_outgoing = normalize_doc_code(r.get("doc_type") or r.get("docType")) == "OUTGOING"
    cp_label = "អ្នកទទួល / អង្គភាពទទួល" if is_outgoing else "អ្នកផ្ញើ / អង្គភាពផ្ញើ"

    if is_outgoing:
        ordered_items = [
            ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
            (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
            ("ឈ្មោះម្ចាស់លិខិត", r.get("responsible", ""), False),
            ("កំណត់សម្គាល់", r.get("notes", ""), True),
        ]
    else:
        ordered_items = [
            (cp_label, r.get("counterparty") or r.get("senderOrReceiver", ""), False),
            ("ឈ្មោះម្ចាស់លិខិត", r.get("responsible", ""), False),
            ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", r.get("subject", ""), True),
            ("កំណត់សម្គាល់", r.get("notes", ""), True),
        ]

    items_html = []
    for label, raw_val, is_full in ordered_items:
        val = str(raw_val or "—").strip() or "—"
        cls = "rec-item full" if is_full else "rec-item"
        items_html.append(
            f'<div class="{cls}"><div class="rec-label">{label}</div><div class="rec-val">{val}</div></div>'
        )
    st.markdown(f'<div class="rec-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)


def build_excel_bytes(records):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "បញ្ជីលិខិតចេញ-ចូល"

    headers = [
        "ល.រ",
        "Sheet",
        "ប្រភេទលិខិត",
        "លេខលិខិត",
        "កាលបរិច្ឆេទ",
        "កម្មវត្ថុ",
        "អង្គភាពពាក់ព័ន្ធ",
        "អ្នកបញ្ចូល",
        "ស្ថានភាព",
    ]
    ws.append(headers)

    for idx, r in enumerate(records, start=1):
        raw_date = r.get("docDate") or r.get("date") or ""
        ws.append([
            idx,
            r.get("sheetName") or ("Outgoing" if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING" else "Incoming"),
            to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—",
            r.get("docNumber") or r.get("document_no") or "—",
            format_date_display(raw_date),
            str(r.get("subject") or "—"),
            str(r.get("senderOrReceiver") or r.get("counterparty") or "—"),
            str(r.get("createdBy") or r.get("created_by") or "—"),
            str(r.get("status") or "—"),
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def build_word_bytes(records, outgoing_count, incoming_count, keyword=""):
    from docx import Document

    doc = Document()
    doc.add_heading("របាយការណ៍បញ្ជីលិខិតចេញ-ចូល", level=1)

    summary_text = (
        f"កាលបរិច្ឆេទរបាយការណ៍៖ {format_date_display(date.today())} | "
        f"លិខិតចេញ៖ {to_khmer_digits(outgoing_count)} | "
        f"លិខិតចូល៖ {to_khmer_digits(incoming_count)} | "
        f"សរុបទាំងអស់៖ {to_khmer_digits(len(records))}"
    )
    if keyword:
        summary_text += f" | ពាក្យស្វែងរក៖ {keyword}"
    doc.add_paragraph(summary_text)

    headers = ["ល.រ", "ប្រភេទ", "លេខលិខិត", "កាលបរិច្ឆេទ", "កម្មវត្ថុ", "អង្គភាពពាក់ព័ន្ធ", "ស្ថានភាព"]
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"

    for i, h in enumerate(headers):
        table.rows[0].cells[i].text = h

    for idx, r in enumerate(records, start=1):
        row_cells = table.add_row().cells
        row_cells[0].text = to_khmer_digits(idx)
        row_cells[1].text = to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—"
        row_cells[2].text = str(r.get("docNumber") or r.get("document_no") or "—")
        row_cells[3].text = format_date_display(r.get("docDate") or r.get("date") or "")
        row_cells[4].text = str(r.get("subject") or "—")
        row_cells[5].text = str(r.get("senderOrReceiver") or r.get("counterparty") or "—")
        row_cells[6].text = str(r.get("status") or "—")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.getvalue()


def trigger_popup_pdf_report(records, outgoing_count, incoming_count, keyword=""):
    today_disp = format_date_display(date.today())
    filter_note = f"ពាក្យស្វែងរក៖ «{keyword}»" if keyword else "បញ្ជីទាំងអស់"

    rows_html = []
    for idx, r in enumerate(records, start=1):
        raw_date = r.get("docDate") or r.get("date") or ""
        doc_no = str(r.get("docNumber") or r.get("document_no") or "—").replace("<", "&lt;")
        doc_t = str(to_khmer_doc_type(r.get("docType") or r.get("doc_type")) or "—").replace("<", "&lt;")
        d_str = str(format_date_display(raw_date)).replace("<", "&lt;")
        subj = str(r.get("subject") or "—").replace("<", "&lt;")
        cp = str(r.get("senderOrReceiver") or r.get("counterparty") or "—").replace("<", "&lt;")
        by = str(r.get("createdBy") or r.get("created_by") or "—").replace("<", "&lt;")
        status = str(r.get("status") or "—").replace("<", "&lt;")
        rows_html.append(
            f"<tr><td>{to_khmer_digits(idx)}</td><td>{doc_t}</td><td>{doc_no}</td><td>{d_str}</td><td>{subj}</td><td>{cp}</td><td>{by}</td><td>{status}</td></tr>"
        )

    tbody_content = "".join(rows_html) if rows_html else '<tr><td colspan="8" style="text-align:center;">មិនមានទិន្នន័យ</td></tr>'

    html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>របាយការណ៍បញ្ជីលិខិតចេញ-ចូល</title>
<style>
  body {{ font-family: "Kantumruy Pro", "Khmer OS Battambang", "Khmer OS Siemreap", sans-serif; margin: 24px; color: #0f172a; }}
  h2 {{ margin: 0 0 6px 0; color: #0f3559; }}
  .meta {{ font-size: 13px; color: #475569; margin-bottom: 12px; }}
  .summary {{ display: flex; gap: 20px; background: #eef5fc; border: 1px solid #c5dcf5; padding: 10px 14px; border-radius: 6px; margin-bottom: 14px; font-size: 14px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f1f5f9; font-weight: 700; color: #0f3559; }}
  @media print {{ .no-print {{ display: none; }} }}
</style>
</head>
<body>
  <div class="no-print" style="margin-bottom: 12px;">
    <button onclick="window.print()" style="padding: 8px 14px; background: #123f6b; color: #fff; border: none; border-radius: 6px; cursor: pointer;">🖨️ បោះពុម្ព / រក្សាទុកជា PDF</button>
  </div>
  <h2>របាយការណ៍បញ្ជីលិខិតចេញ-ចូល</h2>
  <div class="meta">កាលបរិច្ឆេទរបាយការណ៍៖ {today_disp} · {filter_note}</div>
  <div class="summary">
    <div><strong>លិខិតចេញ៖</strong> {to_khmer_digits(outgoing_count)}</div>
    <div><strong>លិខិតចូល៖</strong> {to_khmer_digits(incoming_count)}</div>
    <div><strong>សរុបទាំងអស់៖</strong> {to_khmer_digits(len(records))}</div>
  </div>
  <table>
    <thead>
      <tr>
        <th>ល.រ</th><th>ប្រភេទ</th><th>លេខលិខិត</th><th>កាលបរិច្ឆេទ</th><th>កម្មវត្ថុ</th><th>អង្គភាពពាក់ព័ន្ធ</th><th>អ្នកបញ្ចូល</th><th>ស្ថានភាព</th>
      </tr>
    </thead>
    <tbody>{tbody_content}</tbody>
  </table>
  <script>
    window.onload = function() {{
      setTimeout(function() {{ window.print(); }}, 200);
    }};
  </script>
</body>
</html>"""

    escaped_html = (
        html_doc.replace("\\", "\\\\")
        .replace("`", "\\`")
        .replace("</script>", "<\\/script>")
    )
    components.html(
        f"""<script>
        (function() {{
            const blob = new Blob([`{escaped_html}`], {{ type: 'text/html;charset=utf-8' }});
            const url = URL.createObjectURL(blob);
            const win = window.open(url, '_blank', 'width=960,height=720');
            if (!win) {{
                alert('សូមអនុញ្ញាត Pop-up សម្រាប់គេហទំព័រនេះ ដើម្បីបើកផ្ទាំង PDF / Print ដោយឡែក។');
            }}
        }})();
        </script>""",
        height=1,
        width=1,
    )


def login():
    st.markdown('<div class="doc-title">ប្រព័ន្ធកត់ត្រាលិខិតចេញ-ចូល</div>', unsafe_allow_html=True)
    st.caption("DOCUMENT REGISTER SYSTEM")
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        with st.container(border=True):
            st.subheader("ចូលប្រើប្រាស់ប្រព័ន្ធ")
            with st.form("login_form", clear_on_submit=False):
                u = st.text_input(
                    "ឈ្មោះអ្នកប្រើប្រាស់",
                    placeholder="បញ្ចូលឈ្មោះអ្នកប្រើប្រាស់",
                    key="login_user",
                ).strip()
                p = st.text_input(
                    "ពាក្យសម្ងាត់",
                    type="password",
                    placeholder="បញ្ចូលពាក្យសម្ងាត់",
                    key="login_pass",
                )
                ok = st.form_submit_button(
                    "ចូលប្រើប្រាស់",
                    type="primary",
                    use_container_width=True,
                    key="login_btn",
                )
            if ok:
                users = st.secrets.get("users", {})
                user = users.get(u)
                if user and user.get("password") == p:
                    st.session_state.user = u
                    st.session_state.role = str(user.get("role", "staff")).lower()
                    st.rerun()
                else:
                    st.error("ឈ្មោះអ្នកប្រើប្រាស់ ឬពាក្យសម្ងាត់មិនត្រឹមត្រូវ។")


def _render_edit_fields(d, is_outgoing):
    cp_label = "អ្នកទទួល / អង្គភាពទទួល" if is_outgoing else "អ្នកផ្ញើ / អង្គភាពផ្ញើ"
    if is_outgoing:
        subject_edit = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត", d.get("subject", ""), height=80, key="edit_subject")
        counterparty_edit = st.text_input(cp_label, d.get("counterparty", ""), key="edit_counterparty")
        responsible_edit = st.text_input("ឈ្មោះម្ចាស់លិខិត", d.get("responsible", ""), key="edit_responsible")
        notes_edit = st.text_input("កំណត់សម្គាល់", d.get("notes", ""), key="edit_notes")
    else:
        counterparty_edit = st.text_input(cp_label, d.get("counterparty", ""), key="edit_counterparty")
        subject_edit = st.text_area("កម្មវត្ថុ / ខ្លឹមសារលិខិត", d.get("subject", ""), height=80, key="edit_subject")
        responsible_edit = st.text_input("ឈ្មោះម្ចាស់លិខិត", d.get("responsible", ""), key="edit_responsible")
        notes_edit = st.text_input("កំណត់សម្គាល់", d.get("notes", ""), key="edit_notes")
    return subject_edit, counterparty_edit, responsible_edit, notes_edit


def staff_page():
    st.markdown('<div class="doc-title">ស្នើសុំលេខលិខិតចេញ/ចុះបញ្ជីលិខិតចូល</div>', unsafe_allow_html=True)
    if "draft" not in st.session_state:
        st.session_state.draft = None

    # លំហូរពិនិត្យ / កែប្រែ / បញ្ជាក់ សម្រាប់លិខិតចេញ (Draft)
    if st.session_state.draft:
        d = normalize_draft(st.session_state.draft)
        is_out_draft = normalize_doc_code(d.get("doc_type")) == "OUTGOING"
        st.warning("លេខនេះជាលេខព្រាង មិនទាន់ផ្លូវការទេ។ សូមពិនិត្យ និងបញ្ជាក់ដើម្បីបញ្ចូលទៅ Sheet ផ្លូវការ។")
        st.markdown(
            f"""<div class="number-box">
                <div class="num-caption">លេខលិខិតព្រាង · {doc_badge_html(d["doc_type"])}</div>
                <h2>{d["document_no"]}</h2>
                <div class="num-meta">កាលបរិច្ឆេទ៖ {d["date"]}</div>
            </div>""",
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            st.markdown("**សូមពិនិត្យព័ត៌មានទាំងអស់**")
            show_record(d)

        a, b = st.columns(2)
        with a:
            if st.button("✓ រួចរាល់ — បញ្ជាក់ជាផ្លូវការ", type="primary", use_container_width=True):
                res = api("confirmDraft", draft_id=d["draft_id"], username=st.session_state.user)
                rec = res.get("record") or res.get("data") or {}
                if not isinstance(rec, dict):
                    rec = {}
                rec.setdefault("document_no", rec.get("docNumber") or d.get("document_no", ""))
                rec.setdefault("date", format_date_display(rec.get("docDate") or d.get("date", "")))
                rec.setdefault("doc_type", d.get("doc_type", ""))
                rec.setdefault("subject", d.get("subject", ""))
                rec.setdefault("counterparty", d.get("counterparty", ""))
                rec.setdefault("responsible", d.get("responsible", ""))
                rec.setdefault("notes", d.get("notes", ""))
                rec.setdefault("created_by", d.get("created_by", st.session_state.user))
                rec["target_sheet"] = rec.get("targetSheet") or ("Outgoing" if is_out_draft else "Incoming")
                st.session_state.last_confirmed = rec
                st.session_state.draft = None
                st.session_state.editing = False
                st.rerun()
        with b:
            if st.button("✎ កែប្រែ", use_container_width=True):
                st.session_state.editing = not st.session_state.get("editing", False)
                st.rerun()

        if st.session_state.get("editing"):
            with st.container(border=True):
                st.markdown("**កែប្រែព័ត៌មានសេចក្តីព្រាង**")
                subject_edit, counterparty_edit, responsible_edit, notes_edit = _render_edit_fields(d, is_out_draft)
                if st.button("រក្សាទុកការកែប្រែ និងពិនិត្យម្ដងទៀត", type="primary", key="save_edit_btn"):
                    res = api(
                        "updateDraft",
                        draft_id=d["draft_id"],
                        username=st.session_state.user,
                        subject=subject_edit,
                        counterparty=counterparty_edit,
                        responsible=responsible_edit,
                        notes=notes_edit,
                    )
                    st.session_state.draft = normalize_draft(res.get("draft") or res.get("data") or {})
                    st.session_state.editing = False
                    st.rerun()
        return

    if st.session_state.get("last_confirmed"):
        r = st.session_state.pop("last_confirmed")
        sheet_label = r.get("target_sheet") or ("Outgoing" if normalize_doc_code(r.get("doc_type")) == "OUTGOING" else "Incoming")
        st.success(f"បានចុះបញ្ជីលេខផ្លូវការ៖ {r['document_no']} (រក្សាទុកក្នុង Sheet: {sheet_label})")
        with st.container(border=True):
            show_record(r)

    with st.container(border=True):
        doc_type = st.radio(
            "ជ្រើសរើសប្រភេទលិខិត",
            ["លិខិតចេញ", "លិខិតចូល"],
            horizontal=True,
            key="new_doc_type",
        )
        is_outgoing = doc_type == "លិខិតចេញ"

        if is_outgoing:
            subject = st.text_area(
                "កម្មវត្ថុ / ខ្លឹមសារលិខិត",
                height=80,
                placeholder="ឧ. លិខិតអញ្ជើញ..., សំណើ..., របាយការណ៍ស្តីពី...",
                key="new_subject",
            )
            counterparty = st.text_input(
                "កន្លែងទទួល",
                placeholder="ឧ. ក្រសួង / មន្ទីរ / អង្គភាពទទួល...",
                key="new_counterparty",
            )
        else:
            counterparty = st.text_input(
                "អង្គភាពផ្ញើ",
                placeholder="ឧ. ក្រសួង / មន្ទីរ / អង្គភាព..., ដែលផ្ញើលិខិតមក",
                key="new_counterparty",
            )
            subject = st.text_area(
                "កម្មវត្ថុ / ខ្លឹមសារលិខិត",
                height=80,
                placeholder="ឧ. លិខិតអញ្ជើញ..., សំណើ..., របាយការណ៍ស្តីពី...",
                key="new_subject",
            )

        c1, c2 = st.columns([1, 1.3])
        with c1:
            responsible = st.text_input(
                "ឈ្មោះម្ចាស់លិខិត",
                placeholder="ឈ្មោះអ្នកចុះហត្ថលេខាលើលិខិត",
                key="new_responsible",
            )
        with c2:
            notes = st.text_input(
                "កំណត់សម្គាល់",
                placeholder="ឧ. ជាចំនួន..., / ភ្ជាប់ឧបសម្ព័ន្ធ...",
                key="new_notes",
            )

        btn_label = "ស្នើលេខចេញ" if is_outgoing else "ចុះបញ្ជីលិខិតចូល"
        submit = st.button(btn_label, type="primary", use_container_width=True, key="new_submit_btn")

        if submit:
            cp_label = "កន្លែងទទួល" if is_outgoing else "អង្គភាពផ្ញើ"
            missing = [
                n
                for n, v in [
                    (cp_label, counterparty),
                    ("ឈ្មោះម្ចាស់លិខិត", responsible),
                    ("កម្មវត្ថុ / ខ្លឹមសារលិខិត", subject),
                ]
                if not v.strip()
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
                        notes=notes.strip(),
                    )
                    raw_draft = res.get("draft") or res.get("data") or {}
                    st.session_state.draft = normalize_draft(raw_draft)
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
                        notes=notes.strip(),
                    )
                    d_created = normalize_draft(res_draft.get("draft") or res_draft.get("data") or {})
                    res_conf = api("confirmDraft", draft_id=d_created["draft_id"], username=st.session_state.user)
                    rec = res_conf.get("record") or res_conf.get("data") or {}
                    if not isinstance(rec, dict):
                        rec = {}
                    rec.setdefault("document_no", rec.get("docNumber") or d_created.get("document_no", ""))
                    rec.setdefault("date", format_date_display(rec.get("docDate") or d_created.get("date", "")))
                    rec.setdefault("doc_type", "លិខិតចូល")
                    rec.setdefault("subject", subject.strip())
                    rec.setdefault("counterparty", counterparty.strip())
                    rec.setdefault("responsible", responsible.strip())
                    rec.setdefault("notes", notes.strip())
                    rec.setdefault("created_by", st.session_state.user)
                    rec["target_sheet"] = rec.get("targetSheet") or "Incoming"
                    st.session_state.last_confirmed = rec
                    st.rerun()


def _render_records_table(rows):
    if not rows:
        st.info("មិនមានទិន្នន័យលិខិតក្នុងប្រភេទនេះទេ។")
        return

    formatted_rows = []
    for r in rows:
        raw_date = r.get("docDate") or r.get("date") or ""
        formatted_rows.append(
            {
                "Sheet": r.get("sheetName") or ("Outgoing" if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING" else "Incoming"),
                "ប្រភេទលិខិត": to_khmer_doc_type(r.get("docType") or r.get("doc_type")),
                "លេខលិខិត": r.get("docNumber") or r.get("document_no") or "",
                "កាលបរិច្ឆេទ": format_date_display(raw_date),
                "កម្មវត្ថុ": r.get("subject") or "",
                "អង្គភាពពាក់ព័ន្ធ": r.get("senderOrReceiver") or r.get("counterparty") or "",
                "កំណត់សម្គាល់": r.get("notes") or "",
                "អ្នកបញ្ចូល": r.get("createdBy") or r.get("created_by") or "",
                "ស្ថានភាព": r.get("status") or "",
            }
        )
    st.dataframe(formatted_rows, use_container_width=True, hide_index=True)


def admin_page():
    st.markdown('<div class="doc-title">ផ្ទាំងគ្រប់គ្រង Admin</div>', unsafe_allow_html=True)
    t1, t2, t3 = st.tabs(["ការកំណត់លេខ", "បញ្ជីលិខិតផ្លូវការ (ចេញ / ចូល)", "សំណើកែតម្រូវ"])

    with t1:
        s_res = api("getSettings")
        s = s_res.get("settings") or s_res.get("data") or {}
        with st.container(border=True):
            with st.form("settings"):
                prefix = st.text_input(
                    "អក្សរកាត់សម្រាប់តែលិខិតចេញ (ORG_SUFFIX)",
                    s.get("ORG_SUFFIX") or s.get("prefix") or "ក.រ.គ./២៦",
                )
                year = st.text_input(
                    "ឆ្នាំខ្លី (CURRENT_YEAR)",
                    str(s.get("CURRENT_YEAR") or s.get("year_short") or "២៧"),
                )
                c1, c2 = st.columns(2)
                with c1:
                    out_val = s.get("OUTGOING_COUNTER") or s.get("out_next") or "0"
                    out = st.number_input("លេខរៀងបច្ចុប្បន្ន — លិខិតចេញ (OUTGOING_COUNTER)", min_value=0, value=int(float(out_val)))
                with c2:
                    in_val = s.get("INCOMING_COUNTER") or s.get("in_next") or "0"
                    inc = st.number_input("លេខរៀងបច្ចុប្បន្ន — លិខិតចូលប្រចាំឆ្នាំ (INCOMING_COUNTER)", min_value=0, value=int(float(in_val)))

                save = st.form_submit_button("រក្សាទុកការកំណត់", type="primary")
            if save:
                api(
                    "saveSettings",
                    username=st.session_state.user,
                    ORG_SUFFIX=prefix.strip(),
                    CURRENT_YEAR=str(year).strip(),
                    OUTGOING_COUNTER=int(out),
                    INCOMING_COUNTER=int(inc),
                    prefix=prefix.strip(),
                    year_short=str(year).strip(),
                    out_next=int(out),
                    in_next=int(inc),
                )
                st.success("បានរក្សាទុកការកំណត់លេខចេញ-ចូលរួចរាល់។")

    with t2:
        keyword = st.text_input(
            "ស្វែងរកតាមលេខលិខិត កម្មវត្ថុ ឬអង្គភាព",
            placeholder="វាយពាក្យគន្លឹះដើម្បីស្វែងរក...",
        )
        rec_res = api("listRecords", keyword=keyword.strip())
        records = rec_res.get("records") or rec_res.get("data") or []

        outgoing_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "OUTGOING"]
        incoming_rows = [r for r in records if normalize_doc_code(r.get("docType") or r.get("doc_type")) == "INCOMING"]

        m1, m2, m3, m_save = st.columns([1.2, 1.2, 1.2, 0.45])
        m1.metric("លិខិតចេញ (Outgoing)", len(outgoing_rows))
        m2.metric("លិខិតចូល (Incoming)", len(incoming_rows))
        m3.metric("សរុបទាំងអស់", len(records))
        with m_save:
            st.markdown('<div class="compact-save-popover" style="padding-top: 6px;">', unsafe_allow_html=True)
            with st.popover("💾", help="រក្សាទុក / នាំចេញរបាយការណ៍"):
                if st.button("📄 PDF", use_container_width=True, key="pop_export_pdf"):
                    st.session_state.trigger_pdf_once = True
                    st.rerun()

                try:
                    word_data = build_word_bytes(records, len(outgoing_rows), len(incoming_rows), keyword.strip())
                    st.download_button(
                        label="📝 Word",
                        data=word_data,
                        file_name=f"document_report_{date.today().isoformat()}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        use_container_width=True,
                        key="pop_export_word",
                    )
                except ModuleNotFoundError:
                    st.caption("ខ្វះ python-docx")

                try:
                    excel_data = build_excel_bytes(records)
                    st.download_button(
                        label="📊 Excel",
                        data=excel_data,
                        file_name=f"document_report_{date.today().isoformat()}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        key="pop_export_excel",
                    )
                except ModuleNotFoundError:
                    st.caption("ខ្វះ openpyxl")
            st.markdown("</div>", unsafe_allow_html=True)

        if st.session_state.pop("trigger_pdf_once", False):
            trigger_popup_pdf_report(
                records=records,
                outgoing_count=len(outgoing_rows),
                incoming_count=len(incoming_rows),
                keyword=keyword.strip(),
            )

        sub_out, sub_in, sub_all = st.tabs(
            [
                f"📤 លិខិតចេញ ({len(outgoing_rows)})",
                f"📥 លិខិតចូល ({len(incoming_rows)})",
            ]
        )
        import streamlit as st

# ផ្ទាំង Popup សម្រាប់កែប្រែទិន្នន័យ
@st.dialog("✏️ កែប្រែព័ត៌មានលិខិត")
def edit_dialog(row, table_type):
    with st.form(f"edit_form_{table_type}_{row['id']}"):
        doc_no = st.text_input("លេខលិខិត", value=row["doc_no"])
        doc_date = st.text_input("កាលបរិច្ឆេទ", value=str(row["doc_date"]))
        subject = st.text_input("កម្មវត្ថុ", value=row["subject"])
        unit = st.text_input("អង្គភាពពាក់ព័ន្ធ", value=row["unit"])
        note = st.text_area("កំណត់សម្គាល់", value=row["note"])

        if st.form_submit_button("💾 រក្សាទុកការកែប្រែ", type="primary"):
            # TODO: ដាក់កូដ Update ចូល Database / Google Sheet របស់អ្នកនៅទីនេះ
            # update_record(row["id"], table_type, doc_no, doc_date, subject, unit, note)
            st.success("បានកែប្រែដោយជោគជ័យ!")
            st.rerun()

# ផ្ទាំង Popup សម្រាប់បញ្ជាក់ការលុប
@st.dialog("🗑️ បញ្ជាក់ការលុប")
def delete_dialog(row, table_type):
    st.warning(f"តើអ្នកពិតជាចង់លុបលិខិតលេខ **{row['doc_no']}** មែនទេ? ការលុបមិនអាចត្រឡប់វិញបានទេ។")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ បាទ/ចាស លុប", type="primary", use_container_width=True):
            # TODO: ដាក់កូដ Delete ពី Database / Google Sheet របស់អ្នកនៅទីនេះ
            # delete_record(row["id"], table_type)
            st.success("បានលុបរួចរាល់!")
            st.rerun()
    with col2:
        if st.button("❌ បោះបង់", use_container_width=True):
            st.rerun()

# អនុគមន៍បង្ហាញតារាងជាមួយប៊ូតុង កែប្រែ និង លុប
def render_doc_table(df, table_type):
    if df.empty:
        st.info("មិនទាន់មានទិន្នន័យទេ។")
        return

    # ក្បាលតារាង
    h1, h2, h3, h4, h5, h6, h7 = st.columns([1.8, 1.3, 1.8, 1.5, 1.5, 1.0, 1.3])
    h1.markdown("**លេខលិខិត**")
    h2.markdown("**កាលបរិច្ឆេទ**")
    h3.markdown("**កម្មវត្ថុ**")
    h4.markdown("**អង្គភាពពាក់ព័ន្ធ**")
    h5.markdown("**កំណត់សម្គាល់**")
    h6.markdown("**ស្ថានភាព**")
    h7.markdown("**សកម្មភាព**")
    st.divider()

    # ទិន្នន័យតាមជួរ
    for idx, row in df.iterrows():
        c1, c2, c3, c4, c5, c6, c7 = st.columns([1.8, 1.3, 1.8, 1.5, 1.5, 1.0, 1.3])
        c1.write(row["doc_no"])
        c2.write(str(row["doc_date"]))
        c3.write(row["subject"])
        c4.write(row["unit"])
        c5.write(row["note"])
        c6.write(row["status"])

        with c7:
            btn_edit, btn_del = st.columns(2)
            with btn_edit:
                if st.button("✏️", key=f"edit_{table_type}_{row['id']}", help="កែប្រែ"):
                    edit_dialog(row, table_type)
            with btn_del:
                if st.button("🗑️", key=f"del_{table_type}_{row['id']}", help="លុប"):
                    delete_dialog(row, table_type)
        with tab_out:
    render_doc_table(df_out, table_type="outgoing")

        with tab_in:
    render_doc_table(df_in, table_type="incoming")
        with sub_out:
            _render_records_table(outgoing_rows)
        with sub_in:
            _render_records_table(incoming_rows)
        with sub_all:
            _render_records_table(records)

        with t3:
        corr_res = api("listCorrections")
        items = corr_res.get("corrections") or corr_res.get("data") or []
        pending = [x for x in items if str(x.get("status", "")).lower() == "pending"]
        if not pending:
            st.info("មិនមានសំណើកំពុងរង់ចាំ។")
        for x in pending:
            cid = str(x.get("correction_id") or x.get("requestId") or "")
            with st.expander(f'{x.get("document_no") or x.get("docNumber") or "—"} — {x.get("requested_by") or x.get("requestedBy") or "—"}'):
                st.write("ចំណុចត្រូវកែ៖", x.get("field") or "—")
                st.write("តម្លៃថ្មី៖", x.get("requested_value") or x.get("proposedChanges") or "—")
                st.write("មូលហេតុ៖", x.get("reason") or "—")
                with st.form("corr_" + cid):
                    replacement = st.text_input("តម្លៃដែល Admin អនុម័ត", x.get("requested_value") or x.get("proposedChanges") or "")
                    decision = st.radio("លទ្ធផល", ["Approved", "Rejected"], horizontal=True)
                    if st.form_submit_button("ដោះស្រាយ", type="primary"):
                        api(
                            "resolveCorrection",
                            correction_id=cid,
                            username=st.session_state.user,
                            decision=decision,
                            replacement=replacement,
                        )
                        st.rerun()


if "user" not in st.session_state:
    login()
else:
    with st.sidebar:
        st.markdown("## 📘 ប្រព័ន្ធលិខិត")
        st.write("អ្នកប្រើ៖ " + st.session_state.user)
        st.write("តួនាទី៖ " + ("Admin" if st.session_state.role == "admin" else "Staff"))
        st.divider()
        if st.button("ចាកចេញ", use_container_width=True):
            for k in ["user", "role", "draft", "editing", "last_confirmed", "trigger_pdf_once"]:
                st.session_state.pop(k, None)
            st.rerun()
    admin_page() if st.session_state.role == "admin" else staff_page()
