"""
frontend.py — Karnataka Land Document Analyzer
Exotic brutalist/glitch aesthetic.
Run: streamlit run frontend.py
"""

import streamlit as st
import requests
import json
from datetime import datetime
import pandas as pd

st.set_page_config(
    page_title="LAND//VERIFY",
    page_icon="▣",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://localhost:8000"

KARNATAKA_DOCS = {
    "required": [
        "Sale Deed",
        "RTC / Pahani",
        "Encumbrance Certificate (EC)",
        "Property Tax Receipts"
    ],
    "situational": [
        "Land Conversion / NA Order",
        "Building Approval",
        "Occupancy Certificate",
        "Mutation Certificate"
    ]
}

KARNATAKA_DISTRICTS = [
    "Bengaluru Urban", "Bengaluru Rural", "Kolar", "Chikballapur",
    "Tumkur", "Ramanagara", "Chikmagalur", "Hassan", "Kodagu",
    "Dakshina Kannada", "Udupi", "Uttara Kannada", "Shimoga",
    "Davanagere", "Belgaum", "Bijapur", "Bagalkot", "Kalaburagi",
    "Raichur", "Koppal", "Chitradurga", "Mandya", "Mysuru",
    "Chamrajnagar", "Krishnarajnagar", "Yadgir", "Vijayapura",
    "Haveri", "Belagavi", "Gadag", "Ballari"
]

EXAMPLE_QUERIES = [
    "Which properties in Bengaluru Urban have a critical risk level?",
    "Show properties with active mortgages and their lenders.",
    "Find properties with pending court cases.",
    "Which properties have forged documents suspected?",
    "List properties where stamp duty was incorrectly paid.",
    "Show agricultural land used without conversion orders.",
    "How many properties have EC marked as clear?",
    "Which districts have the most land records?",
    "Show recent property transfers in the past year.",
    "Which properties are at high risk but proceed with caution?"
]

# ── FULL CSS INJECTION ────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Bebas+Neue&family=Syne:wght@400;700;800&display=swap');

/* ── ROOT VARIABLES ── */
:root {
    --black:    #050507;
    --void:     #0a0a0f;
    --panel:    #0f0f18;
    --border:   #1e1e2e;
    --acid:     #c8ff00;
    --plasma:   #ff2d6b;
    --ice:      #00e5ff;
    --gold:     #ffb300;
    --muted:    #4a4a6a;
    --text:     #d0d0e8;
    --white:    #f0f0ff;
}

/* ── GLOBAL RESET ── */
html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--black) !important;
    color: var(--text) !important;
    font-family: 'Space Mono', monospace !important;
}

[data-testid="stHeader"] { background: transparent !important; }

/* ── SCROLLBAR ── */
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-track { background: var(--void); }
::-webkit-scrollbar-thumb { background: var(--acid); }

/* ── SIDEBAR ── */
[data-testid="stSidebar"] {
    background: var(--void) !important;
    border-right: 2px solid var(--border) !important;
}
[data-testid="stSidebar"] * { font-family: 'Space Mono', monospace !important; }
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    font-family: 'Bebas Neue', sans-serif !important;
    letter-spacing: 0.12em;
    color: var(--acid) !important;
}

/* ── MAIN PADDING ── */
[data-testid="stMainBlockContainer"] { padding: 0 2rem 2rem 2rem !important; }

/* ── TABS ── */
[data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 2px solid var(--border) !important;
    gap: 0 !important;
}
[data-baseweb="tab"] {
    font-family: 'Bebas Neue', sans-serif !important;
    font-size: 1.3rem !important;
    letter-spacing: 0.15em !important;
    color: var(--muted) !important;
    border-radius: 0 !important;
    padding: 0.8rem 2rem !important;
    background: transparent !important;
    border: none !important;
    border-top: 3px solid transparent !important;
    transition: all 0.2s ease !important;
}
[data-baseweb="tab"]:hover { color: var(--white) !important; }
[aria-selected="true"][data-baseweb="tab"] {
    color: var(--acid) !important;
    border-top: 3px solid var(--acid) !important;
    background: rgba(200,255,0,0.04) !important;
}
[data-testid="stTabPanel"] { padding-top: 2rem !important; }

/* ── BUTTONS ── */
.stButton > button {
    font-family: 'Bebas Neue', sans-serif !important;
    font-size: 1.2rem !important;
    letter-spacing: 0.2em !important;
    background: transparent !important;
    border: 2px solid var(--acid) !important;
    color: var(--acid) !important;
    border-radius: 0 !important;
    padding: 0.6rem 2rem !important;
    transition: all 0.15s ease !important;
    text-transform: uppercase;
    clip-path: polygon(0 0, calc(100% - 12px) 0, 100% 12px, 100% 100%, 12px 100%, 0 calc(100% - 12px));
}
.stButton > button:hover {
    background: var(--acid) !important;
    color: var(--black) !important;
    box-shadow: 0 0 30px rgba(200,255,0,0.4) !important;
}
.stButton > button[kind="primary"] {
    border-color: var(--plasma) !important;
    color: var(--plasma) !important;
}
.stButton > button[kind="primary"]:hover {
    background: var(--plasma) !important;
    color: var(--white) !important;
    box-shadow: 0 0 30px rgba(255,45,107,0.4) !important;
}

/* ── FILE UPLOADER ── */
[data-testid="stFileUploader"] {
    background: var(--panel) !important;
    border: 1px solid var(--border) !important;
    border-radius: 0 !important;
    border-left: 3px solid var(--ice) !important;
    padding: 0.5rem !important;
}
[data-testid="stFileUploader"] label {
    font-family: 'Space Mono', monospace !important;
    font-size: 0.72rem !important;
    color: var(--ice) !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}
[data-testid="stFileUploaderDropzone"] {
    background: rgba(0,229,255,0.03) !important;
    border: 1px dashed var(--muted) !important;
    border-radius: 0 !important;
}
[data-testid="stFileUploaderDropzone"]:hover {
    border-color: var(--ice) !important;
    background: rgba(0,229,255,0.07) !important;
}

/* ── TEXT AREA ── */
.stTextArea textarea {
    background: var(--panel) !important;
    border: 1px solid var(--border) !important;
    border-radius: 0 !important;
    color: var(--text) !important;
    font-family: 'Space Mono', monospace !important;
    font-size: 0.85rem !important;
    border-left: 3px solid var(--plasma) !important;
}
.stTextArea textarea:focus {
    border-color: var(--plasma) !important;
    box-shadow: 0 0 20px rgba(255,45,107,0.15) !important;
}

/* ── METRICS ── */
[data-testid="stMetric"] {
    background: var(--panel) !important;
    border: 1px solid var(--border) !important;
    border-top: 3px solid var(--gold) !important;
    padding: 1rem !important;
}
[data-testid="stMetricLabel"] {
    font-family: 'Space Mono', monospace !important;
    font-size: 0.65rem !important;
    letter-spacing: 0.15em !important;
    text-transform: uppercase !important;
    color: var(--muted) !important;
}
[data-testid="stMetricValue"] {
    font-family: 'Bebas Neue', sans-serif !important;
    font-size: 2rem !important;
    color: var(--gold) !important;
    letter-spacing: 0.05em !important;
}

/* ── EXPANDER ── */
[data-testid="stExpander"] {
    background: var(--panel) !important;
    border: 1px solid var(--border) !important;
    border-radius: 0 !important;
    border-left: 3px solid var(--muted) !important;
}
[data-testid="stExpander"]:hover { border-left-color: var(--acid) !important; }
[data-testid="stExpanderToggleIcon"] { color: var(--acid) !important; }

/* ── ALERTS ── */
[data-testid="stAlert"] {
    border-radius: 0 !important;
    font-family: 'Space Mono', monospace !important;
    font-size: 0.8rem !important;
}
.stSuccess {
    background: rgba(200,255,0,0.06) !important;
    border: 1px solid var(--acid) !important;
    border-left: 4px solid var(--acid) !important;
    color: var(--acid) !important;
}
.stWarning {
    background: rgba(255,179,0,0.06) !important;
    border: 1px solid var(--gold) !important;
    border-left: 4px solid var(--gold) !important;
    color: var(--gold) !important;
}
.stError {
    background: rgba(255,45,107,0.06) !important;
    border: 1px solid var(--plasma) !important;
    border-left: 4px solid var(--plasma) !important;
    color: var(--plasma) !important;
}
.stInfo {
    background: rgba(0,229,255,0.06) !important;
    border: 1px solid var(--ice) !important;
    border-left: 4px solid var(--ice) !important;
    color: var(--ice) !important;
}

/* ── DIVIDER ── */
hr {
    border: none !important;
    border-top: 1px solid var(--border) !important;
    margin: 1.5rem 0 !important;
}

/* ── SPINNER ── */
[data-testid="stSpinner"] { color: var(--acid) !important; }

/* ── CUSTOM HTML COMPONENTS ── */
.hero-block {
    background: var(--void);
    border-bottom: 2px solid var(--border);
    padding: 3rem 0 2rem 0;
    margin-bottom: 0;
    position: relative;
    overflow: hidden;
}
.hero-block::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    background:
        repeating-linear-gradient(
            0deg,
            transparent,
            transparent 39px,
            rgba(30,30,46,0.6) 39px,
            rgba(30,30,46,0.6) 40px
        ),
        repeating-linear-gradient(
            90deg,
            transparent,
            transparent 79px,
            rgba(30,30,46,0.4) 79px,
            rgba(30,30,46,0.4) 80px
        );
    pointer-events: none;
}
.hero-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: clamp(3.5rem, 8vw, 7rem);
    letter-spacing: 0.08em;
    line-height: 0.9;
    color: var(--white);
    margin: 0;
    position: relative;
    z-index: 1;
}
.hero-title span.acid  { color: var(--acid); }
.hero-title span.slash { color: var(--plasma); }
.hero-subtitle {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    letter-spacing: 0.3em;
    text-transform: uppercase;
    color: var(--muted);
    margin-top: 0.8rem;
    position: relative;
    z-index: 1;
}
.hero-subtitle span { color: var(--ice); }
.hero-tag {
    display: inline-block;
    font-family: 'Space Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--black);
    background: var(--acid);
    padding: 0.2rem 0.6rem;
    margin-right: 0.5rem;
    margin-top: 1rem;
}
.hero-tag.red { background: var(--plasma); }
.hero-tag.blue { background: var(--ice); }

.section-label {
    font-family: 'Space Mono', monospace;
    font-size: 0.6rem;
    letter-spacing: 0.35em;
    text-transform: uppercase;
    color: var(--muted);
    border-left: 2px solid var(--plasma);
    padding-left: 0.8rem;
    margin-bottom: 1.2rem;
    display: block;
}
.section-title {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 2.2rem;
    letter-spacing: 0.1em;
    color: var(--white);
    margin: 0 0 0.3rem 0;
}

.doc-card {
    background: var(--panel);
    border: 1px solid var(--border);
    border-top: 3px solid var(--acid);
    padding: 1rem 1.2rem;
    margin-bottom: 0.5rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.75rem;
    color: var(--text);
    letter-spacing: 0.05em;
    position: relative;
}
.doc-card::after {
    content: 'REQ';
    position: absolute;
    top: 0.4rem; right: 0.6rem;
    font-size: 0.55rem;
    letter-spacing: 0.2em;
    color: var(--acid);
    opacity: 0.6;
}
.doc-card.situational { border-top-color: var(--gold); }
.doc-card.situational::after { content: 'SIT'; color: var(--gold); }

.stat-bar {
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.5rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
    padding-bottom: 0.4rem;
}
.stat-bar span.val { color: var(--white); font-weight: 700; }

.risk-badge {
    display: inline-block;
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.1rem;
    letter-spacing: 0.2em;
    padding: 0.3rem 1.2rem;
    clip-path: polygon(0 0, calc(100% - 8px) 0, 100% 8px, 100% 100%, 8px 100%, 0 calc(100% - 8px));
}
.risk-badge.critical { background: var(--plasma); color: var(--white); }
.risk-badge.high     { background: #ff6b00; color: var(--white); }
.risk-badge.medium   { background: var(--gold); color: var(--black); }
.risk-badge.low      { background: var(--acid); color: var(--black); }

.analysis-panel {
    background: var(--panel);
    border: 1px solid var(--border);
    border-left: 4px solid var(--ice);
    padding: 1.5rem;
    margin-top: 1rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.8rem;
    line-height: 1.8;
    color: var(--text);
    white-space: pre-wrap;
    word-break: break-word;
}

.terminal-line {
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    color: var(--acid);
    letter-spacing: 0.1em;
    margin-bottom: 0.2rem;
}
.terminal-line::before { content: '> '; color: var(--plasma); }

.noise-overlay {
    position: fixed;
    top: 0; left: 0;
    width: 100%; height: 100%;
    pointer-events: none;
    z-index: 9999;
    opacity: 0.018;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
    background-size: 150px 150px;
}

.sys-status {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    padding: 0.5rem 0.8rem;
    border: 1px solid var(--border);
    background: var(--panel);
    margin-bottom: 0.8rem;
}
.sys-status .dot {
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--plasma);
    animation: pulse 1.5s ease-in-out infinite;
}
.sys-status .dot.online { background: var(--acid); animation: none; }

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.2; }
}

.upload-status {
    font-family: 'Space Mono', monospace;
    font-size: 0.65rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    padding: 0.3rem 0.6rem;
    border: 1px solid var(--acid);
    color: var(--acid);
    display: inline-block;
    margin-top: 0.2rem;
}
.upload-status.missing {
    border-color: var(--plasma);
    color: var(--plasma);
}

.answer-block {
    background: var(--void);
    border: 1px solid var(--border);
    border-top: 3px solid var(--ice);
    padding: 1.5rem;
    margin-top: 1rem;
}
.answer-label {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 0.9rem;
    letter-spacing: 0.3em;
    color: var(--ice);
    margin-bottom: 0.8rem;
    border-bottom: 1px solid var(--border);
    padding-bottom: 0.5rem;
}

.record-block {
    background: var(--void);
    border-left: 2px solid var(--muted);
    padding: 0.8rem 1rem;
    margin-bottom: 0.5rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.7rem;
    color: var(--muted);
    line-height: 1.6;
    transition: border-color 0.2s;
}
.record-block:hover { border-left-color: var(--acid); color: var(--text); }

.step-number {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 5rem;
    color: var(--border);
    line-height: 1;
    float: left;
    margin-right: 1rem;
    margin-top: -0.5rem;
    user-select: none;
}

/* Fix Streamlit text elements */
.stMarkdown p, .stMarkdown li, .stMarkdown span {
    font-family: 'Space Mono', monospace !important;
    font-size: 0.82rem !important;
    line-height: 1.8 !important;
}
h1, h2, h3 {
    font-family: 'Bebas Neue', sans-serif !important;
    letter-spacing: 0.08em !important;
}
label, .stTextArea label, .stSelectbox label {
    font-family: 'Space Mono', monospace !important;
    font-size: 0.7rem !important;
    letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
    color: var(--muted) !important;
}
</style>

<div class="noise-overlay"></div>
""", unsafe_allow_html=True)

# ── INIT STATE ────────────────────────────────────────────────────────────────
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = {}
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "query_result" not in st.session_state:
    st.session_state.query_result = None
if "doc_texts_cache" not in st.session_state:
    st.session_state.doc_texts_cache = {}
if "timeline_cache" not in st.session_state:
    st.session_state.timeline_cache = []

# ── BACKEND CHECK ─────────────────────────────────────────────────────────────
def check_backend():
    try:
        r = requests.get(f"{API_URL}/health", timeout=2)
        return r.status_code == 200
    except:
        return False

backend_online = check_backend()

# ── HERO HEADER ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-block">
  <div class="hero-title">
    LAND<span class="slash">//</span><span class="acid">VERIFY</span>
  </div>
  <div class="hero-subtitle">
    Karnataka Land Document Analyzer &mdash;
    <span>LLaMA 3 · Semantic Search · RAG Pipeline</span>
  </div>
  <div>
    <span class="hero-tag">LOCAL</span>
    <span class="hero-tag red">PRIVATE</span>
    <span class="hero-tag blue">1001 RECORDS</span>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding: 1rem 0 0.5rem 0;">
        <div style="font-family:'Bebas Neue',sans-serif;font-size:1.6rem;letter-spacing:0.15em;color:#c8ff00;">
            SYS//STATUS
        </div>
    </div>
    """, unsafe_allow_html=True)

    dot_class = "dot online" if backend_online else "dot"
    status_text = "BACKEND ONLINE" if backend_online else "BACKEND OFFLINE"
    status_color = "#c8ff00" if backend_online else "#ff2d6b"
    st.markdown(f"""
    <div class="sys-status">
        <div class="{dot_class}"></div>
        <span style="color:{status_color}">{status_text}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="terminal-line">API at localhost:8000</div>
    <div class="terminal-line">Model: LLaMA3 via Ollama</div>
    <div class="terminal-line">Embeddings: MiniLM-L6-v2</div>
    <div class="terminal-line">VectorDB: ChromaDB</div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.3rem;letter-spacing:0.12em;color:#c8ff00;">
        MANDATORY DOCS
    </div>
    """, unsafe_allow_html=True)

    for doc in KARNATAKA_DOCS["required"]:
        st.markdown(f'<div class="doc-card">{doc}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.3rem;letter-spacing:0.12em;color:#ffb300;">
        SITUATIONAL DOCS
    </div>
    """, unsafe_allow_html=True)

    for doc in KARNATAKA_DOCS["situational"]:
        st.markdown(f'<div class="doc-card situational">{doc}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.3rem;letter-spacing:0.12em;color:#c8ff00;">
        DISTRICTS COVERED
    </div>
    """, unsafe_allow_html=True)
    st.markdown(f"""
    <div class="stat-bar">
        <span>Karnataka Districts</span>
        <span class="val">{len(KARNATAKA_DISTRICTS)}</span>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("View all districts"):
        for d in KARNATAKA_DISTRICTS:
            st.markdown(f"""
            <div style="font-family:'Space Mono',monospace;font-size:0.65rem;
                        color:#4a4a6a;padding:0.15rem 0;letter-spacing:0.05em;">
                {d}
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="font-family:'Space Mono',monospace;font-size:0.6rem;
                letter-spacing:0.12em;color:#2a2a3a;
                border-top:1px solid #1e1e2e;padding-top:0.8rem;">
        ALL PROCESSING LOCAL<br>NO DATA LEAVES YOUR MACHINE
    </div>
    """, unsafe_allow_html=True)

# ── MAIN TABS ─────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["ANALYZE DOCUMENTS", "OWNERSHIP TIMELINE", "QUERY DATASET"])

# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — DOCUMENT ANALYZER
# ════════════════════════════════════════════════════════════════════════════
with tab1:

    st.markdown("""
    <span class="section-label">Document Verification Pipeline</span>
    <div class="section-title">UPLOAD + ANALYZE</div>
    <p style="font-family:'Space Mono',monospace;font-size:0.78rem;color:#4a4a6a;margin-bottom:2rem;">
    Feed in your land documents. The system OCR-extracts text, matches against
    1001 verified land records via semantic search, and runs a full legal
    analysis using a locally-hosted LLaMA 3 model.
    </p>
    """, unsafe_allow_html=True)

    # ── STEP 1 ──
    st.markdown("""
    <div style="display:flex;align-items:flex-start;margin-bottom:1rem;">
        <div class="step-number">01</div>
        <div>
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.5rem;
                        letter-spacing:0.12em;color:#d0d0e8;margin-bottom:0.3rem;">
                UPLOAD DOCUMENTS
            </div>
            <div style="font-family:'Space Mono',monospace;font-size:0.68rem;
                        color:#4a4a6a;letter-spacing:0.08em;">
                ACCEPTED FORMATS: PDF · JPG · PNG · TIFF
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    all_docs = KARNATAKA_DOCS["required"] + KARNATAKA_DOCS["situational"]
    cols = st.columns(2)
    for idx, doc in enumerate(all_docs):
        with cols[idx % 2]:
            uploaded_file = st.file_uploader(
                doc,
                type=["pdf", "jpg", "jpeg", "png", "tiff", "tif"],
                key=f"file_{idx}_{doc}"
            )
            if uploaded_file:
                st.session_state.uploaded_files[doc] = uploaded_file
                st.markdown(f'<div class="upload-status">{uploaded_file.name} — LOADED</div>',
                            unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── STEP 2 ──
    st.markdown("""
    <div style="display:flex;align-items:flex-start;margin-bottom:1rem;">
        <div class="step-number">02</div>
        <div>
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.5rem;
                        letter-spacing:0.12em;color:#d0d0e8;margin-bottom:0.3rem;">
                DOCUMENT STATUS
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    uploaded_mandatory = [d for d in KARNATAKA_DOCS["required"] if d in st.session_state.uploaded_files]
    missing_mandatory  = [d for d in KARNATAKA_DOCS["required"] if d not in st.session_state.uploaded_files]

    status_cols = st.columns(4)
    for i, doc in enumerate(KARNATAKA_DOCS["required"]):
        with status_cols[i]:
            if doc in st.session_state.uploaded_files:
                st.markdown(f"""
                <div style="background:rgba(200,255,0,0.06);border:1px solid #c8ff00;
                            border-top:3px solid #c8ff00;padding:0.7rem;
                            font-family:'Space Mono',monospace;font-size:0.6rem;
                            color:#c8ff00;letter-spacing:0.05em;">
                    LOADED<br>
                    <span style="font-size:0.55rem;color:#4a4a6a;">{doc}</span>
                </div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background:rgba(255,45,107,0.04);border:1px solid #ff2d6b;
                            border-top:3px solid #ff2d6b;padding:0.7rem;
                            font-family:'Space Mono',monospace;font-size:0.6rem;
                            color:#ff2d6b;letter-spacing:0.05em;">
                    MISSING<br>
                    <span style="font-size:0.55rem;color:#4a4a6a;">{doc}</span>
                </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if missing_mandatory:
        st.warning(f"Missing mandatory documents: {', '.join(missing_mandatory)}")
    else:
        st.success(f"All {len(uploaded_mandatory)} mandatory documents loaded — ready for analysis")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── STEP 3 ──
    st.markdown("""
    <div style="display:flex;align-items:flex-start;margin-bottom:1rem;">
        <div class="step-number">03</div>
        <div>
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.5rem;
                        letter-spacing:0.12em;color:#d0d0e8;margin-bottom:0.3rem;">
                RUN ANALYSIS
            </div>
            <div style="font-family:'Space Mono',monospace;font-size:0.68rem;
                        color:#4a4a6a;letter-spacing:0.08em;">
                OCR EXTRACTION · SEMANTIC RETRIEVAL · LLAMA 3 INFERENCE
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("EXECUTE ANALYSIS", type="primary", use_container_width=True):
        if not st.session_state.uploaded_files:
            st.error("No documents uploaded. Load at least one document.")
        elif missing_mandatory:
            st.error(f"Upload all mandatory documents first: {', '.join(missing_mandatory)}")
        elif not backend_online:
            st.error("Backend offline. Run: uvicorn api:app --host 0.0.0.0 --port 8000")
        else:
            with st.spinner("Pipeline running — OCR · Embed · Retrieve · Infer"):
                try:
                    files = []
                    for doc_label, uf in st.session_state.uploaded_files.items():
                        files.append(
                            ("documents", (uf.name, uf.getvalue(), uf.type))
                        )
                    response = requests.post(
                        f"{API_URL}/api/analyze",
                        files=files,
                        data={"state": "Karnataka"},
                        timeout=1200
                    )
                    if response.status_code == 200:
                        result = response.json()
                        st.session_state.analysis_result = result
                        # Cache file bytes for timeline tab
                        doc_cache = {}
                        for doc_label, uf in st.session_state.uploaded_files.items():
                            doc_cache[doc_label] = uf.name
                        st.session_state.doc_texts_cache = doc_cache
                        st.session_state.timeline_cache = []
                    else:
                        st.error(f"Backend error {response.status_code}: {response.text}")
                except requests.exceptions.Timeout:
                    st.error("Request timed out. LLaMA inference may be slow — try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot reach backend at localhost:8000")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

    # ── RESULTS ──
    if st.session_state.analysis_result:
        result = st.session_state.analysis_result
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-family:'Bebas Neue',sans-serif;font-size:1.8rem;
                    letter-spacing:0.15em;color:#00e5ff;border-bottom:2px solid #1e1e2e;
                    padding-bottom:0.5rem;margin-bottom:1.5rem;">
            ANALYSIS RESULTS
        </div>
        """, unsafe_allow_html=True)

        m1, m2, m3 = st.columns(3)
        risk_level = result.get("risk_level", "Unknown")
        risk_class = risk_level.lower() if risk_level in ["Critical","High","Medium","Low"] else "medium"
        confidence = result.get("confidence_score", 0)
        recommendation = result.get("recommendation", "—")

        with m1:
            st.markdown(f"""
            <div style="background:#0f0f18;border:1px solid #1e1e2e;border-top:3px solid #ff2d6b;padding:1rem;">
                <div style="font-family:'Space Mono',monospace;font-size:0.6rem;
                            letter-spacing:0.2em;color:#4a4a6a;text-transform:uppercase;">
                    RISK LEVEL
                </div>
                <div class="risk-badge {risk_class}" style="margin-top:0.5rem;">
                    {risk_level.upper()}
                </div>
            </div>""", unsafe_allow_html=True)

        with m2:
            bar_color = "#c8ff00" if confidence >= 70 else "#ffb300" if confidence >= 40 else "#ff2d6b"
            st.markdown(f"""
            <div style="background:#0f0f18;border:1px solid #1e1e2e;border-top:3px solid #ffb300;padding:1rem;">
                <div style="font-family:'Space Mono',monospace;font-size:0.6rem;
                            letter-spacing:0.2em;color:#4a4a6a;text-transform:uppercase;">
                    CONFIDENCE
                </div>
                <div style="font-family:'Bebas Neue',sans-serif;font-size:2.5rem;
                            color:{bar_color};letter-spacing:0.05em;line-height:1.1;">
                    {confidence}<span style="font-size:1rem;color:#4a4a6a;">%</span>
                </div>
                <div style="background:#1e1e2e;height:4px;margin-top:0.3rem;">
                    <div style="background:{bar_color};height:4px;width:{confidence}%;"></div>
                </div>
            </div>""", unsafe_allow_html=True)

        with m3:
            proc_color = "#c8ff00" if "Proceed" in recommendation and "Caution" not in recommendation else "#ff2d6b"
            st.markdown(f"""
            <div style="background:#0f0f18;border:1px solid #1e1e2e;border-top:3px solid #c8ff00;padding:1rem;">
                <div style="font-family:'Space Mono',monospace;font-size:0.6rem;
                            letter-spacing:0.2em;color:#4a4a6a;text-transform:uppercase;">
                    VERDICT
                </div>
                <div style="font-family:'Bebas Neue',sans-serif;font-size:1.1rem;
                            color:{proc_color};letter-spacing:0.08em;margin-top:0.5rem;
                            line-height:1.3;">
                    {recommendation.upper()[:60]}
                </div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        summary = result.get("summary", "")
        if summary:
            st.markdown("""
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.1rem;
                        letter-spacing:0.2em;color:#4a4a6a;margin-bottom:0.5rem;">
                DOCUMENT SUMMARY
            </div>
            """, unsafe_allow_html=True)
            st.markdown(f'<div class="analysis-panel">{summary}</div>', unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

        issues = result.get("issues", {})
        if any(issues.values()):
            st.markdown("""
            <div style="font-family:'Bebas Neue',sans-serif;font-size:1.1rem;
                        letter-spacing:0.2em;color:#4a4a6a;margin-bottom:0.5rem;">
                ISSUES + RED FLAGS
            </div>
            """, unsafe_allow_html=True)
            icol1, icol2, icol3 = st.columns(3)
            with icol1:
                hard = issues.get("hard_red_flags", [])
                items_html = "".join(f'<div style="font-family:Space Mono,monospace;font-size:0.65rem;color:#d0d0e8;margin-bottom:0.3rem;border-left:2px solid #ff2d6b;padding-left:0.5rem;">{f}</div>' for f in hard) or '<div style="font-size:0.65rem;color:#4a4a6a;font-family:Space Mono,monospace;">None detected</div>'
                st.markdown(f"""
                <div style="background:rgba(255,45,107,0.05);border:1px solid #ff2d6b;padding:1rem;min-height:120px;">
                    <div style="font-family:'Bebas Neue',sans-serif;font-size:0.9rem;letter-spacing:0.2em;color:#ff2d6b;margin-bottom:0.7rem;">HARD RED FLAGS ({len(hard)})</div>
                    {items_html}
                </div>""", unsafe_allow_html=True)
            with icol2:
                soft = issues.get("soft_warnings", [])
                items_html = "".join(f'<div style="font-family:Space Mono,monospace;font-size:0.65rem;color:#d0d0e8;margin-bottom:0.3rem;border-left:2px solid #ffb300;padding-left:0.5rem;">{w}</div>' for w in soft) or '<div style="font-size:0.65rem;color:#4a4a6a;font-family:Space Mono,monospace;">None detected</div>'
                st.markdown(f"""
                <div style="background:rgba(255,179,0,0.05);border:1px solid #ffb300;padding:1rem;min-height:120px;">
                    <div style="font-family:'Bebas Neue',sans-serif;font-size:0.9rem;letter-spacing:0.2em;color:#ffb300;margin-bottom:0.7rem;">SOFT WARNINGS ({len(soft)})</div>
                    {items_html}
                </div>""", unsafe_allow_html=True)
            with icol3:
                minor = issues.get("minor_discrepancies", [])
                items_html = "".join(f'<div style="font-family:Space Mono,monospace;font-size:0.65rem;color:#d0d0e8;margin-bottom:0.3rem;border-left:2px solid #00e5ff;padding-left:0.5rem;">{m}</div>' for m in minor) or '<div style="font-size:0.65rem;color:#4a4a6a;font-family:Space Mono,monospace;">None detected</div>'
                st.markdown(f"""
                <div style="background:rgba(0,229,255,0.04);border:1px solid #00e5ff;padding:1rem;min-height:120px;">
                    <div style="font-family:'Bebas Neue',sans-serif;font-size:0.9rem;letter-spacing:0.2em;color:#00e5ff;margin-bottom:0.7rem;">MINOR ({len(minor)})</div>
                    {items_html}
                </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        raw = result.get("raw_analysis", "")
        if raw:
            with st.expander("VIEW FULL ANALYSIS OUTPUT"):
                st.markdown(f'<div class="analysis-panel">{raw}</div>', unsafe_allow_html=True)

        similar = result.get("similar_records", [])
        if similar:
            with st.expander(f"REFERENCE RECORDS USED ({len(similar)})"):
                for i, rec in enumerate(similar, 1):
                    st.markdown(f"""
                    <div class="record-block">
                        <span style="color:#4a4a6a;font-size:0.6rem;letter-spacing:0.2em;">REC #{i:02d}</span><br>{rec}
                    </div>""", unsafe_allow_html=True)




# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — OWNERSHIP MUTATION TIMELINE
# ════════════════════════════════════════════════════════════════════════════
with tab2:

    st.markdown("""
    <span class="section-label">Ownership Chain · Mutation History · Title Verification</span>
    <div class="section-title">OWNERSHIP TIMELINE</div>
    <p style="font-family:'Space Mono',monospace;font-size:0.78rem;color:#4a4a6a;margin-bottom:2rem;">
    Visual chain of all ownership transfers extracted from your uploaded documents.
    Analyze the mutation history, detect chain gaps, and verify title continuity.
    </p>
    """, unsafe_allow_html=True)

    # Timeline CSS (injected here for the brutalist theme)
    st.markdown("""
    <style>
    .tl-wrap { position:relative; padding:1rem 0; }
    .tl-wrap::before {
        content:''; position:absolute; left:110px; top:0; bottom:0;
        width:3px; background:linear-gradient(to bottom,#1e1e2e,#c8ff00,#1e1e2e);
    }
    .tl-entry { display:flex; align-items:flex-start; margin-bottom:0; position:relative; }
    .tl-year {
        width:90px; text-align:right; padding-right:16px;
        font-family:'Bebas Neue',sans-serif; font-size:1.4rem;
        color:#c8ff00; padding-top:14px; flex-shrink:0; letter-spacing:0.08em;
    }
    .tl-dot {
        width:20px; height:20px; border-radius:50%; background:#c8ff00;
        border:3px solid #050507; box-shadow:0 0 0 3px #c8ff00;
        flex-shrink:0; margin-top:18px; z-index:1;
    }
    .tl-dot.flagged { background:#ff2d6b; box-shadow:0 0 0 3px #ff2d6b; }
    .tl-dot.current { background:#00e5ff; box-shadow:0 0 0 3px #00e5ff; width:24px; height:24px; margin-top:16px; }
    .tl-card {
        margin-left:20px; margin-bottom:16px;
        background:#0f0f18; border:1px solid #1e1e2e;
        border-left:4px solid #c8ff00;
        padding:14px 18px; flex:1;
    }
    .tl-card.flagged { border-left-color:#ff2d6b; background:rgba(255,45,107,0.04); }
    .tl-card.current { border-left-color:#00e5ff; background:rgba(0,229,255,0.04); }
    .tl-transfer {
        font-family:'Bebas Neue',sans-serif; font-size:1.15rem;
        letter-spacing:0.08em; color:#d0d0e8; margin-bottom:4px;
    }
    .tl-transfer .arrow { color:#c8ff00; margin:0 8px; }
    .tl-transfer.current-owner { color:#00e5ff; }
    .tl-meta {
        font-family:'Space Mono',monospace; font-size:0.68rem;
        color:#4a4a6a; margin-top:6px; display:flex; flex-wrap:wrap; gap:14px;
    }
    .tl-price { color:#c8ff00; font-weight:700; }
    .tl-reg { color:#a78bfa; }
    .tl-doctype {
        display:inline-block; background:rgba(200,255,0,0.1);
        color:#c8ff00; font-family:'Space Mono',monospace;
        font-size:0.6rem; padding:2px 8px; letter-spacing:0.15em;
        text-transform:uppercase; margin-bottom:6px;
    }
    .tl-flag {
        margin-top:8px; padding:5px 10px;
        background:rgba(255,45,107,0.08); border-left:3px solid #ff2d6b;
        color:#ff2d6b; font-family:'Space Mono',monospace; font-size:0.72rem;
    }
    .tl-current-badge {
        display:inline-block; background:#00e5ff; color:#050507;
        font-family:'Bebas Neue',sans-serif; font-size:0.7rem;
        padding:2px 10px; letter-spacing:0.15em; margin-left:10px;
        vertical-align:middle;
    }
    .tl-summary {
        background:#0a0a0f; border:1px solid #1e1e2e;
        border-top:3px solid #c8ff00;
        padding:16px 24px; margin-bottom:24px;
        display:flex; gap:40px; flex-wrap:wrap;
    }
    .tl-summary-item .val {
        font-family:'Bebas Neue',sans-serif; font-size:1.8rem;
        color:#c8ff00; letter-spacing:0.05em; line-height:1.1;
    }
    .tl-summary-item .val.bad { color:#ff2d6b; }
    .tl-summary-item .lbl {
        font-family:'Space Mono',monospace; font-size:0.58rem;
        color:#4a4a6a; text-transform:uppercase; letter-spacing:0.15em;
    }
    .chain-ok {
        display:inline-flex; align-items:center; gap:8px;
        background:rgba(200,255,0,0.08); color:#c8ff00;
        border:1px solid #c8ff00; padding:6px 16px;
        font-family:'Space Mono',monospace; font-size:0.72rem;
        letter-spacing:0.1em; text-transform:uppercase; margin-bottom:20px;
    }
    .chain-broken {
        display:inline-flex; align-items:center; gap:8px;
        background:rgba(255,45,107,0.08); color:#ff2d6b;
        border:1px solid #ff2d6b; padding:6px 16px;
        font-family:'Space Mono',monospace; font-size:0.72rem;
        letter-spacing:0.1em; text-transform:uppercase; margin-bottom:20px;
    }
    </style>
    """, unsafe_allow_html=True)

    if not st.session_state.doc_texts_cache:
        st.markdown("""
        <div style="background:#0f0f18;border:1px solid #1e1e2e;border-left:4px solid #4a4a6a;
                    padding:1.5rem;font-family:'Space Mono',monospace;font-size:0.8rem;color:#4a4a6a;">
            Upload and analyze documents in the ANALYZE DOCUMENTS tab first,
            then return here to see the ownership timeline.
        </div>
        """, unsafe_allow_html=True)
    else:
        doc_texts = st.session_state.doc_texts_cache
        src_docs = list(st.session_state.uploaded_files.keys()) if st.session_state.uploaded_files else list(doc_texts.keys())
        st.markdown(f"""
        <div style="font-family:'Space Mono',monospace;font-size:0.62rem;color:#4a4a6a;
                    letter-spacing:0.1em;text-transform:uppercase;margin-bottom:1rem;">
            Source documents: {" · ".join(src_docs)}
        </div>
        """, unsafe_allow_html=True)

        if not st.session_state.timeline_cache:
            with st.spinner("Extracting ownership timeline from documents..."):
                try:
                    files = []
                    for doc_label, uf in st.session_state.uploaded_files.items():
                        files.append(("documents", (uf.name, uf.getvalue(), uf.type)))
                    tl_resp = requests.post(
                        f"{API_URL}/api/timeline",
                        files=files,
                        timeout=1200
                    )
                    if tl_resp.status_code == 200:
                        timeline = tl_resp.json().get("timeline", [])
                        st.session_state.timeline_cache = timeline
                    else:
                        st.error(f"Timeline API error: {tl_resp.text}")
                        timeline = []
                except Exception as e:
                    st.error(f"Timeline extraction failed: {e}")
                    timeline = []
        else:
            timeline = st.session_state.timeline_cache

        if not timeline:
            st.warning("Could not extract timeline. Ensure Sale Deed and/or Encumbrance Certificate are uploaded.")
        else:
            # Summary stats
            years = [e.get("year","") for e in timeline if e.get("year","").isdigit()]
            years_span = f"{min(years)} – {max(years)}" if years else "—"
            total_value = sum(
                int(e.get("price","0").replace(",","").replace("₹","").strip() or "0")
                for e in timeline
                if (e.get("price","").replace(",","").replace("₹","").strip() or "0").isdigit()
            )
            flagged_count = sum(1 for e in timeline if e.get("flag",""))

            val_color = "bad" if flagged_count else ""
            st.markdown(f"""
            <div class="tl-summary">
                <div class="tl-summary-item">
                    <div class="val">{len(timeline)}</div>
                    <div class="lbl">Total Transfers</div>
                </div>
                <div class="tl-summary-item">
                    <div class="val">{years_span}</div>
                    <div class="lbl">Period Covered</div>
                </div>
                <div class="tl-summary-item">
                    <div class="val">{"&#8377;{:,}".format(total_value) if total_value else "—"}</div>
                    <div class="lbl">Total Transaction Value</div>
                </div>
                <div class="tl-summary-item">
                    <div class="val {val_color}">{flagged_count}</div>
                    <div class="lbl">Flagged Entries</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Chain check
            chain_ok = True
            for i in range(1, len(timeline)):
                prev_to   = timeline[i-1].get("to_owner","").strip().lower()
                curr_from = timeline[i].get("from_owner","").strip().lower()
                if prev_to and curr_from and prev_to != curr_from:
                    chain_ok = False

            if chain_ok:
                st.markdown('<div class="chain-ok">&#10004; Ownership chain is continuous — no gaps detected</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="chain-broken">&#10008; Chain has gaps — seller/buyer names do not match across transfers</div>', unsafe_allow_html=True)

            # Visual timeline
            st.markdown('<div class="tl-wrap">', unsafe_allow_html=True)
            for i, entry in enumerate(timeline):
                is_last    = (i == len(timeline) - 1)
                is_flagged = bool(entry.get("flag",""))
                dot_cls    = "current" if is_last else ("flagged" if is_flagged else "")
                card_cls   = "current" if is_last else ("flagged" if is_flagged else "")

                year     = entry.get("year","?")
                date_str = entry.get("date","")
                from_own = entry.get("from_owner","—")
                to_own   = entry.get("to_owner","—")
                price    = entry.get("price","")
                reg      = entry.get("reg_number","")
                doc_type = entry.get("doc_type","")
                flag     = entry.get("flag","")

                badge    = '<span class="tl-current-badge">CURRENT OWNER</span>' if is_last else ""
                doctype  = f'<div class="tl-doctype">{doc_type}</div>' if doc_type else ""
                price_h  = f'<span class="tl-price">&#8377;{price}</span>' if price else ""
                reg_h    = f'<span class="tl-reg">{reg}</span>' if reg else ""
                date_h   = f'<span>{date_str}</span>' if date_str else ""
                flag_h   = f'<div class="tl-flag">&#9888; {flag}</div>' if flag else ""
                meta     = "".join(x for x in [date_h, price_h, reg_h] if x)
                txn_cls  = "tl-transfer current-owner" if is_last else "tl-transfer"

                st.markdown(f"""
                <div class="tl-entry">
                    <div class="tl-year">{year}</div>
                    <div class="tl-dot {dot_cls}"></div>
                    <div class="tl-card {card_cls}">
                        {doctype}
                        <div class="{txn_cls}">{from_own}<span class="arrow">&#8594;</span>{to_own}{badge}</div>
                        <div class="tl-meta">{meta}</div>
                        {flag_h}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)

            with st.expander("VIEW RAW TIMELINE DATA"):
                import json
                st.code(json.dumps(timeline, indent=2), language="json")

            if st.button("RE-EXTRACT TIMELINE", use_container_width=True):
                st.session_state.timeline_cache = []
                st.rerun()

# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — DATASET QUERY
# ════════════════════════════════════════════════════════════════════════════
with tab3:

    st.markdown("""
    <span class="section-label">Natural Language · Semantic Search · RAG</span>
    <div class="section-title">QUERY THE DATASET</div>
    <p style="font-family:'Space Mono',monospace;font-size:0.78rem;color:#4a4a6a;margin-bottom:2rem;">
    Ask anything about 1001 verified Karnataka land records. Queries are embedded,
    matched via cosine similarity against ChromaDB, then answered by LLaMA 3.
    </p>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.1rem;
                letter-spacing:0.15em;color:#4a4a6a;margin-bottom:0.8rem;">
        EXAMPLE QUERIES
    </div>
    """, unsafe_allow_html=True)

    with st.expander("EXPAND QUERY EXAMPLES"):
        for i, q in enumerate(EXAMPLE_QUERIES, 1):
            if st.button(f"{i:02d}  {q}", key=f"eq_{i}"):
                st.session_state["preset_query"] = q

    st.markdown("<br>", unsafe_allow_html=True)

    preset = st.session_state.get("preset_query", "")
    query_text = st.text_area(
        "Enter Query",
        value=preset,
        height=100,
        placeholder="e.g. Which properties have active mortgages in Bengaluru Urban?",
        key="query_input"
    )

    qcol1, qcol2 = st.columns([3, 1])
    with qcol2:
        if st.button("CLEAR", use_container_width=True):
            st.session_state.query_result = None
            st.session_state["preset_query"] = ""
    with qcol1:
        run_query = st.button("SEARCH DATASET", type="primary", use_container_width=True)

    if run_query:
        if not query_text.strip():
            st.error("Query cannot be empty.")
        elif not backend_online:
            st.error("Backend offline. Run: uvicorn api:app --host 0.0.0.0 --port 8000")
        else:
            with st.spinner("Embedding · Retrieval · Inference"):
                try:
                    response = requests.post(
                        f"{API_URL}/api/query",
                        json={"query": query_text},
                        timeout=1200
                    )
                    if response.status_code == 200:
                        st.session_state.query_result = response.json()
                    else:
                        st.error(f"Backend error {response.status_code}: {response.text}")
                except requests.exceptions.Timeout:
                    st.error("Request timed out. Try again.")
                except requests.exceptions.ConnectionError:
                    st.error("Cannot reach backend at localhost:8000")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

    if st.session_state.query_result:
        res = st.session_state.query_result
        answer  = res.get("answer", "")
        records = res.get("records", [])
        count   = res.get("records_count", len(records))

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <div style="font-family:'Bebas Neue',sans-serif;font-size:1.8rem;
                    letter-spacing:0.15em;color:#00e5ff;border-bottom:2px solid #1e1e2e;
                    padding-bottom:0.5rem;margin-bottom:1.5rem;">
            QUERY RESULTS
        </div>
        """, unsafe_allow_html=True)

        st.markdown(f"""
        <div class="answer-block">
            <div class="answer-label">LLAMA 3 RESPONSE</div>
            <div style="font-family:'Space Mono',monospace;font-size:0.8rem;
                        line-height:1.9;color:#d0d0e8;white-space:pre-wrap;">{answer}</div>
        </div>
        """, unsafe_allow_html=True)

        if records:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.expander(f"SOURCE RECORDS RETRIEVED ({count})"):
                for i, rec in enumerate(records, 1):
                    st.markdown(f"""
                    <div class="record-block">
                        <span style="color:#4a4a6a;font-size:0.6rem;letter-spacing:0.2em;">REC #{i:02d}</span><br>{rec}
                    </div>""", unsafe_allow_html=True)

# ── FOOTER ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style="margin-top:4rem;padding-top:1.5rem;border-top:1px solid #1e1e2e;
            display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:1rem;">
    <div style="font-family:'Bebas Neue',sans-serif;font-size:1.2rem;letter-spacing:0.2em;color:#2a2a3a;">
        LAND//VERIFY &mdash; KARNATAKA
    </div>
    <div style="font-family:'Space Mono',monospace;font-size:0.6rem;letter-spacing:0.15em;color:#2a2a3a;text-transform:uppercase;">
        All processing local &nbsp;|&nbsp; No data leaves your machine &nbsp;|&nbsp; LLaMA 3
    </div>
</div>
""", unsafe_allow_html=True)