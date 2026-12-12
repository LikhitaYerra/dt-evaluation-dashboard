"""Streamlit dashboard matching dt_assessment_framework.html, plus LLM guidance."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"), override=True)
load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)

import streamlit as st
import streamlit.components.v1 as components

from framework import (
    AUTO_OPTIONS,
    DIR_OPTIONS,
    EVIDENCE_NONE,
    EVIDENCE_OPTIONS,
    EVIDENCE_REPORTED,
    EVIDENCE_SHORT,
    EVIDENCE_VERIFIED,
    FREQ_OPTIONS,
    SRC_OPTIONS,
    STATUS_LABEL,
    Assessment,
    case_to_assessment,
    evaluate,
    load_data,
    maturity,
    normalize_evidence,
    profile_text,
    tier_status,
    trust_score,
)
from llm_guidance import available_backends, generate_guidance

st.set_page_config(
    page_title="Healthcare digital twin assessment",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

TIER_HUES = {
    "T1": "#4F5BD5",
    "T2": "#0F9D8A",
    "T3": "#8E44C9",
    "T4": "#E2574C",
    "T5": "#E89B12",
}
TRUST_HUES = {"V": "#4F5BD5", "R": "#0F9D8A", "E": "#8E44C9"}

LEVEL_LABELS = {
    "Patient": "Patient: one individual’s physiology or disease",
    "System": "System: an organisation, its resources or flows",
    "Coupled": "Coupled: patient and system twins exchanging state",
}

TEMPLATE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500;600&family=Public+Sans:wght@400;500;600;700&display=swap');

/* Force the HTML framework light palette (ignore OS / Streamlit dark). */
:root, html, body, [data-testid="stAppViewContainer"], .stApp {
  --ink:#1B2A41 !important;
  --text:#24303f !important;
  --muted:#5b6878 !important;
  --paper:#F4F6F7 !important;
  --surface:#ffffff !important;
  --line:#D5DCE2 !important;
  --met:#0F7B6C !important;
  --met-bg:#E3F2EF !important;
  --part:#B07812 !important;
  --part-bg:#FBF0DA !important;
  --not:#A9414F !important;
  --not-bg:#F7E4E7 !important;
  --accent:#2D5B8A !important;
  --focus:#2D5B8A !important;
  --t1:#4F5BD5 !important;
  --t2:#0F9D8A !important;
  --t3:#8E44C9 !important;
  --t4:#E2574C !important;
  --t5:#E89B12 !important;
  color-scheme: light !important;
}

html, body, [data-testid="stAppViewContainer"], .stApp,
[data-testid="stAppViewContainer"] > .main,
.main .block-container,
section.main {
  background:
    radial-gradient(1200px 500px at 10% -10%, #e8eef6 0%, transparent 55%),
    radial-gradient(900px 420px at 100% 0%, #e7f3ef 0%, transparent 50%),
    #F4F6F7 !important;
  color: #24303f !important;
  font-family: "Public Sans", system-ui, -apple-system, "Segoe UI", sans-serif !important;
}
[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stToolbar"] { visibility: hidden; height: 0; }
[data-testid="stDecoration"] { display: none !important; }
.block-container {
  max-width: 1180px !important;
  padding: 1.4rem 1.4rem 3.5rem !important;
}
div[data-testid="stHorizontalBlock"] { align-items: flex-start !important; }
div[data-testid="column"] { overflow: visible; }

h1, h2, h3, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
  font-family: "Newsreader", Georgia, "Times New Roman", serif !important;
  color: #1B2A41 !important;
  font-weight: 600 !important;
  letter-spacing: -0.01em;
}
p, label, .stMarkdown, .stCaption, [data-testid="stWidgetLabel"] p,
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] {
  color: #24303f !important;
}
.stCaption, [data-testid="stCaptionContainer"] { color: #5b6878 !important; }

section[data-testid="stSidebar"] {
  background: #ffffff !important;
  border-right: 1px solid #D5DCE2 !important;
}
section[data-testid="stSidebar"] { color: #24303f !important; }
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 { color: #1B2A41 !important; }
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] .stMarkdown { color: #24303f !important; }
section[data-testid="stSidebar"] button[kind="primary"],
section[data-testid="stSidebar"] button[kind="primary"] * {
  color: #FFFFFF !important;
}

/* Inputs / selects / checkboxes */
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-baseweb="select"] > div,
div[data-baseweb="input"] {
  background-color: #F4F6F7 !important;
  color: #24303f !important;
  border-color: #D5DCE2 !important;
  caret-color: #1B2A41 !important;
}
div[data-baseweb="select"] span, div[data-baseweb="select"] div {
  color: #24303f !important;
}
div[data-testid="stCheckbox"] label p { color: #24303f !important; }
input[type="checkbox"] { accent-color: #0F7B6C !important; }

.dt-header {
  display:block;
  border-bottom:1px solid #D5DCE2; padding-bottom:22px; margin-bottom:14px;
  width: 100%;
}
.dt-header > div { width: 100%; max-width: none; }
.dt-header h1 {
  font-size: clamp(28px, 3.6vw, 40px) !important;
  line-height: 1.08 !important;
  margin: 0 !important;
}
.dt-header .lede {
  margin: 10px 0 0;
  color: #5b6878 !important;
  max-width: none !important;
  width: 100%;
  font-size: 16px;
  line-height: 1.55;
}
.spectrum {
  display:flex; height:7px; border-radius:999px; overflow:hidden;
  margin-top:16px; width: 100%; max-width: none;
  box-shadow: inset 0 0 0 1px rgba(27,42,65,.06);
}
.spectrum span { flex:1; }
.spectrum span:nth-child(1){background:#4F5BD5}
.spectrum span:nth-child(2){background:#0F9D8A}
.spectrum span:nth-child(3){background:#8E44C9}
.spectrum span:nth-child(4){background:#E2574C}
.spectrum span:nth-child(5){background:#E89B12}

.section-card {
  background: #ffffff;
  border: 1px solid #D5DCE2;
  border-radius: 14px;
  padding: 20px 22px 14px;
  margin-bottom: 16px;
  box-shadow: 0 8px 24px rgba(27, 42, 65, 0.04);
}
.section-card h2 {
  font-size: 24px !important;
  margin: 0 0 6px !important;
  color: #1B2A41 !important;
}
.hint { color: #5b6878 !important; font-size: 14px; margin: 0 0 12px; line-height: 1.45; }

.profile-shell {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 20px;
}
.profile-shell h2 { font-size: 22px !important; margin: 0 !important; }
.profile-shell .name { color: var(--muted); font-size: 14px; margin: 2px 0 14px; }
.ring-wrap { display:flex; align-items:center; gap:16px; margin:4px 0 16px; }
.ring-caption { font-size:14px; color:var(--muted); }
.ring-caption strong { display:block; color:var(--ink); font-size:15px; }
.track-label { font-size:13px; color:var(--muted); margin-bottom:4px; }
.track { display:grid; grid-template-columns:repeat(3,1fr); gap:4px; margin:4px 0 16px; }
.track span {
  font-size:12px; font-weight:600; text-align:center; padding:7px 4px; border-radius:7px;
  background:var(--paper); color:var(--muted); border:1px solid var(--line);
}
.track span.on {
  background:#E3F2EF !important; color:#0F7B6C !important; border:2px solid #0F7B6C !important;
}
.kv { display:grid; grid-template-columns:auto 1fr; gap:6px 12px; font-size:14px; margin-bottom:16px; }
.kv dt { color:var(--muted); } .kv dd { margin:0; font-weight:600; color:var(--ink); }
.ladder { display:flex; flex-direction:column-reverse; gap:6px; margin:6px 0 14px; }
.rung {
  display:grid; grid-template-columns:34px 1fr auto; align-items:center; gap:8px 10px;
  padding:9px 12px; border-radius:8px; border:1px solid var(--line); font-size:14px;
  border-left:4px solid var(--hue); background: var(--surface);
}
.rung strong { font-family:"Newsreader",Georgia,serif; font-size:17px; color:var(--hue); }
.rung .st { font-weight:700; font-size:13px; }
.rung.met { background: color-mix(in srgb, var(--hue) 13%, var(--surface)); border-color: transparent; border-left-color: var(--hue); }
.rung.part { background: color-mix(in srgb, var(--hue) 6%, var(--surface)); }
.rung.met .st { color: var(--met); }
.rung.part .st { color: var(--part); }
.rung.not .st { color: var(--not); }
.rung .bar { grid-column:1/-1; height:5px; border-radius:5px; background:var(--line); overflow:hidden; }
.rung .bar i { display:block; height:100%; background:var(--hue); border-radius:5px; }
.meters { display:flex; flex-direction:column; gap:8px; margin-bottom:14px; }
.meter {
  display:grid; grid-template-columns:28px 1fr auto; gap:10px; align-items:center;
  padding:8px 10px; border:1px solid var(--line); border-radius:8px; border-left:4px solid var(--hue);
}
.meter .mid { font-size:13px; color:var(--muted); }
.meter strong { color: var(--hue); font-family:"Newsreader",Georgia,serif; font-size:16px; }
.meter .score { font-weight:700; font-size:13px; color:var(--ink); }
.badge {
  font-size:13px; font-weight:600; padding:3px 10px; border-radius:999px; white-space:nowrap;
}
.b-met{background:var(--met-bg);color:var(--met)}
.b-part{background:var(--part-bg);color:var(--part)}
.b-not{background:var(--not-bg);color:var(--not)}
.tier-head {
  display:flex; align-items:baseline; justify-content:space-between; gap:10px;
  margin: 4px 0 2px;
}
.tier-head h3 { font-size:18px !important; margin:0 !important; }
.tier-head .tid { color: var(--hue); }
.core-tag { font-size:12px; font-weight:700; color:var(--accent); margin-left:6px; }

.cases-table { width:100%; border-collapse:collapse; font-size:14px; }
.cases-table th, .cases-table td {
  padding:12px 14px; text-align:left; border-bottom:1px solid var(--line); vertical-align:middle;
}
.cases-table th {
  font-weight:600; color:var(--muted); font-size:13px; background:var(--paper);
}
.cases-table td.case { font-weight:600; color:var(--ink); }
.cases-table tr.grp td {
  background: var(--paper); color: var(--muted); font-weight:600; font-size:13px;
}
.strip { display:flex; gap:4px; }
.cell {
  width:30px; height:24px; border-radius:5px; display:grid; place-items:center;
  font-size:11px; font-weight:700;
}
.cell.met { background:var(--hue); color:#fff; }
.cell.part {
  background: color-mix(in srgb, var(--hue) 16%, transparent);
  color: var(--hue); border:1.5px solid var(--hue);
}
.cell.not { background:transparent; color:var(--muted); border:1.5px dashed var(--line); }
.vre { display:flex; gap:6px; flex-wrap:wrap; }
.vre-chip {
  font-size:12px; font-weight:600; padding:3px 8px; border-radius:999px;
  background: color-mix(in srgb, var(--hue) 14%, var(--surface)); color: var(--hue);
}
.keyrow { display:flex; flex-wrap:wrap; gap:14px; font-size:13px; color:var(--muted); margin-top:12px; align-items:center; }
.note { color:var(--muted); font-size:14px; max-width:80ch; margin:14px 0 0; }
.site-foot {
  margin-top: 28px; padding-top: 16px; border-top: 1px solid var(--line);
  color: var(--muted); font-size: 13px; line-height: 1.45;
}
.site-foot strong { color: var(--ink); }
.guide-wrap { margin-top: 4px; }
.guide-kicker {
  display:inline-block; font-size:12px; font-weight:700; letter-spacing:.06em;
  text-transform:uppercase; color:#0F7B6C; margin-bottom:6px;
}
.guide-section-title {
  font-family:"Newsreader",Georgia,serif !important;
  font-size:22px !important; color:#1B2A41 !important; margin:0 0 12px !important; font-weight:600 !important;
}
.guide-meta {
  display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin: 0 0 18px;
}
.guide-pill {
  display:inline-flex; align-items:center; gap:6px;
  font-size:12px; font-weight:600; color:#2D5B8A;
  background:#eef3f8; border:1px solid #d5dde8; border-radius:999px;
  padding:5px 11px;
}
.summary-hero {
  position:relative; overflow:hidden;
  background: linear-gradient(145deg, #ffffff 0%, #f3f7fb 55%, #eef6f3 100%);
  border: 1px solid #D5DCE2;
  border-radius: 16px;
  padding: 22px 24px 20px;
  margin-bottom: 22px;
  box-shadow: 0 10px 28px rgba(27,42,65,.06);
  color: #24303f !important;
}
.summary-hero::before {
  content:""; position:absolute; left:0; top:0; bottom:0; width:6px;
  background: linear-gradient(#4F5BD5, #0F9D8A, #8E44C9, #E2574C, #E89B12);
}
.summary-hero .lead {
  font-family:"Newsreader",Georgia,serif;
  font-size:18px; line-height:1.55; color:#1B2A41 !important; margin:0;
}
.score-grid {
  display:grid; grid-template-columns:1fr; gap:10px; margin-bottom:22px;
}
@media (min-width:900px) {
  .score-grid { grid-template-columns:1fr 1fr; }
}
.score-card {
  background:#fff; border:1px solid #D5DCE2; border-radius:12px;
  padding:14px 16px 14px 14px; border-left:5px solid var(--hue);
  box-shadow: 0 4px 14px rgba(27,42,65,.03);
  color:#24303f !important;
}
.score-card .top {
  display:flex; align-items:baseline; justify-content:space-between; gap:10px; margin-bottom:6px;
}
.score-card .code {
  font-family:"Newsreader",Georgia,serif; font-size:18px; font-weight:600; color:var(--hue) !important;
}
.score-card .name { font-size:13px; font-weight:600; color:#5b6878 !important; }
.score-card .body { font-size:14px; line-height:1.5; margin:0; color:#24303f !important; }
.steps-list { display:flex; flex-direction:column; gap:10px; margin-bottom:8px; }
.step-card {
  display:grid; grid-template-columns:40px 1fr; gap:12px; align-items:start;
  background:#fff; border:1px solid #D5DCE2; border-radius:12px;
  padding:14px 16px; box-shadow: 0 4px 14px rgba(27,42,65,.03);
  color:#24303f !important;
}
.step-num {
  display:inline-flex; width:2rem; height:2rem; align-items:center; justify-content:center;
  border-radius:50%; background:#1B2A41; color:#FFFFFF !important; font-weight:700;
  font-size:0.85rem; flex:none;
}
.step-card .action { font-weight:700; color:#1B2A41 !important; margin:0 0 4px; font-size:15px; }
.step-card .why { margin:0; font-size:14px; line-height:1.45; color:#5b6878 !important; }
.step-card .check {
  display:inline-block; margin-top:8px; font-size:12px; font-weight:700;
  color:#2D5B8A; background:#eef3f8; border-radius:6px; padding:3px 8px;
}
.guidance-card {
  background: #ffffff;
  border: 1px solid #D5DCE2;
  border-radius: 12px;
  padding: 16px 18px;
  margin-bottom: 10px;
  color: #24303f !important;
}
.guidance-card strong { color: #1B2A41 !important; }

/* View switcher (radio) styled like the HTML pill tabs */
div[role="radiogroup"] {
  gap: 8px !important;
  margin-bottom: 16px !important;
}
div[role="radiogroup"] label {
  border: 1px solid #D5DCE2 !important;
  background: #ffffff !important;
  border-radius: 999px !important;
  padding: 8px 16px !important;
  font-weight: 600 !important;
}
div[role="radiogroup"] label[data-checked="true"],
div[role="radiogroup"] label:has(input:checked) {
  background: #E3F2EF !important;
  border: 2px solid #0F7B6C !important;
  color: #0F7B6C !important;
}
div[role="radiogroup"] label p {
  color: #24303f !important;
  font-weight: 600 !important;
}
div[role="radiogroup"] label:has(input:checked) p {
  color: #0F7B6C !important;
  font-weight: 700 !important;
}
button[kind="primary"], .stButton > button[kind="primary"] {
  background-color: #1B2A41 !important;
  border-color: #1B2A41 !important;
  color: #FFFFFF !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}
button[kind="primary"] p,
button[kind="primary"] span,
.stButton > button[kind="primary"] p,
.stButton > button[kind="primary"] span {
  color: #FFFFFF !important;
  background: transparent !important;
}
button[kind="secondary"], .stButton > button:not([kind="primary"]) {
  border: 1px solid #D5DCE2 !important;
  background: #F4F6F7 !important;
  color: #24303f !important;
  border-radius: 8px !important;
  font-weight: 600 !important;
}
div[data-testid="stAlert"] { color: #24303f !important; }
.site-foot { color: #5b6878 !important; }
.site-foot strong { color: #1B2A41 !important; }
</style>
"""


@st.cache_data
def get_framework_data():
    return load_data()


def init_state():
    if "assessment" not in st.session_state:
        st.session_state.assessment = Assessment()
    if "guidance" not in st.session_state:
        st.session_state.guidance = None
    if "checks" not in st.session_state:
        st.session_state.checks = set()
    if "evidence" not in st.session_state:
        st.session_state.evidence = {}


def queue_assessment(a: Assessment):
    """Store a case/reset to apply on the *next* run, before widgets exist."""
    st.session_state["_pending_assessment"] = a
    st.session_state.guidance = None


def apply_assessment(a: Assessment):
    """Write assessment into session + widget keys. Call only before widgets render."""
    evidence = normalize_evidence(getattr(a, "evidence", {}), getattr(a, "checks", set()))
    a = Assessment(
        name=a.name,
        physical_entity=a.physical_entity,
        virtual_entity=a.virtual_entity,
        twin_data=a.twin_data,
        services=a.services,
        level=a.level,
        direction=a.direction,
        automation=a.automation,
        frequency=a.frequency,
        entity_source=a.entity_source,
        standards=a.standards,
        evidence=evidence,
        checks=set(evidence),
    )
    st.session_state.assessment = a
    st.session_state.checks = set(a.checks)
    st.session_state.evidence = dict(a.evidence)
    st.session_state.guidance = None
    st.session_state["f_name"] = a.name
    st.session_state["f_pe"] = a.physical_entity
    st.session_state["f_ve"] = a.virtual_entity
    st.session_state["f_dd"] = a.twin_data
    st.session_state["f_ss"] = a.services
    st.session_state["f_level"] = a.level
    st.session_state["c_dir"] = a.direction
    st.session_state["c_auto"] = a.automation
    st.session_state["c_freq"] = a.frequency
    st.session_state["c_src"] = a.entity_source
    st.session_state["c_std"] = a.standards
    data = get_framework_data()
    for tier in data["tiers"]:
        for c in tier["checks"]:
            st.session_state[f"ev_{c[0]}"] = a.evidence.get(c[0], EVIDENCE_NONE)
    for group in data["trust"]:
        for c in group["checks"]:
            st.session_state[f"ev_{c[0]}"] = a.evidence.get(c[0], EVIDENCE_NONE)


def flush_pending_assessment():
    pending = st.session_state.pop("_pending_assessment", None)
    if pending is not None:
        apply_assessment(pending)
    pending_view = st.session_state.pop("_pending_view", None)
    if pending_view is not None:
        st.session_state["main_view"] = pending_view


def queue_view(view: str):
    st.session_state["_pending_view"] = view


def _read_evidence_from_widgets() -> dict[str, str]:
    data = get_framework_data()
    evidence: dict[str, str] = {}
    for tier in data["tiers"]:
        for c in tier["checks"]:
            src = st.session_state.get(f"ev_{c[0]}", EVIDENCE_NONE)
            if src in (EVIDENCE_REPORTED, EVIDENCE_VERIFIED):
                evidence[c[0]] = src
    for group in data["trust"]:
        for c in group["checks"]:
            src = st.session_state.get(f"ev_{c[0]}", EVIDENCE_NONE)
            if src in (EVIDENCE_REPORTED, EVIDENCE_VERIFIED):
                evidence[c[0]] = src
    return evidence


def read_assessment_from_widgets() -> Assessment:
    evidence = _read_evidence_from_widgets()
    return Assessment(
        name=st.session_state.get("f_name", ""),
        physical_entity=st.session_state.get("f_pe", ""),
        virtual_entity=st.session_state.get("f_ve", ""),
        twin_data=st.session_state.get("f_dd", ""),
        services=st.session_state.get("f_ss", ""),
        level=st.session_state.get("f_level", "Patient"),
        direction=st.session_state.get("c_dir", "none"),
        automation=st.session_state.get("c_auto", "manual"),
        frequency=st.session_state.get("c_freq", "Offline"),
        entity_source=st.session_state.get("c_src", "real"),
        standards=bool(st.session_state.get("c_std", False)),
        evidence=evidence,
        checks=set(evidence),
    )


def maturity_track_key(mat: str) -> str:
    low = mat.lower()
    if "twin" in low and "shadow" not in low and "model" not in low:
        return "twin"
    if "shadow" in low:
        return "shadow"
    return "model"


def badge_html(status: str) -> str:
    return f'<span class="badge b-{status}">{STATUS_LABEL[status]}</span>'


def render_header():
    st.markdown(
        """
        <div class="dt-header">
          <div>
            <h1>Healthcare digital twin assessment</h1>
            <p class="lede">Answer five questions about a digital twin prototype: what it is made of,
            the level it works at, how closely it is connected to the real world, how well it has been
            tested, and whether it can be trusted and used responsibly. An LLM then explains the scores
            and suggests next steps.</p>
            <div class="spectrum" aria-hidden="true">
              <span></span><span></span><span></span><span></span><span></span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar():
    """Tools live in the sidebar so the main pane matches the HTML assess layout."""
    st.sidebar.markdown(
        '<div style="margin:4px 0 14px">'
        '<div style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#0F7B6C">Workspace</div>'
        '<div style="font-family:Newsreader,Georgia,serif;font-size:26px;font-weight:600;color:#1B2A41;line-height:1.15;margin-top:2px">Controls</div>'
        '<div style="font-size:13px;color:#5b6878;margin-top:4px">Choose a backend and load a coded case.</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    backends = available_backends()
    labels = [b["label"] for b in backends]
    ids = [b["id"] for b in backends]
    choice = st.sidebar.selectbox("LLM backend", labels, key="llm_backend_label")
    st.session_state.backend_id = ids[labels.index(choice)]

    case_names = ["— Custom assessment —"] + [c["name"] for c in get_framework_data()["cases"]]
    st.sidebar.selectbox("Example case", case_names, key="case_pick")
    if st.sidebar.button("Load case", use_container_width=True, type="primary"):
        pick = st.session_state.get("case_pick", case_names[0])
        if pick != case_names[0]:
            case = next(c for c in get_framework_data()["cases"] if c["name"] == pick)
            queue_assessment(case_to_assessment(case))
            st.rerun()
    if st.sidebar.button("Clear assessment", use_container_width=True):
        queue_assessment(Assessment())
        st.rerun()
    st.sidebar.markdown(
        '<p style="font-size:12px;color:#5b6878;margin-top:14px;line-height:1.4">'
        "Layout mirrors the HTML assessment framework (§§4.1–4.2).</p>",
        unsafe_allow_html=True,
    )


def section_title(title: str, hint: str):
    st.markdown(
        f'<div class="section-card"><h2>{title}</h2>'
        f'<p class="hint">{hint}</p></div>',
        unsafe_allow_html=True,
    )


def render_identity():
    section_title(
        "About the twin",
        "Name the prototype and describe it using Tao’s five dimensions.",
    )
    st.text_input("Twin name", key="f_name", placeholder="e.g. My cardiac twin")
    # Match HTML .row2: two separate rows (avoids Streamlit nested-column bleed)
    r1a, r1b = st.columns(2)
    with r1a:
        st.text_input("Physical entity", key="f_pe", placeholder="What is represented?")
    with r1b:
        st.text_input("Virtual entity", key="f_ve", placeholder="Which models represent it?")
    r2a, r2b = st.columns(2)
    with r2a:
        st.text_input("Twin data", key="f_dd", placeholder="What data goes in and out?")
    with r2b:
        st.text_input("Services", key="f_ss", placeholder="What does it offer users?")
    st.selectbox(
        "Twin level",
        list(LEVEL_LABELS.keys()),
        format_func=lambda k: LEVEL_LABELS[k],
        key="f_level",
    )


def render_connection():
    section_title(
        "Connection to the real world",
        "These answers determine the integration maturity shown in the profile.",
    )
    r1a, r1b = st.columns(2)
    with r1a:
        st.selectbox(
            "Direction of data flow",
            list(DIR_OPTIONS.keys()),
            format_func=lambda k: DIR_OPTIONS[k],
            key="c_dir",
        )
    with r1b:
        st.selectbox(
            "How data arrives",
            list(AUTO_OPTIONS.keys()),
            format_func=lambda k: AUTO_OPTIONS[k],
            key="c_auto",
        )
    r2a, r2b = st.columns(2)
    with r2a:
        st.selectbox("Update frequency", FREQ_OPTIONS, key="c_freq")
    with r2b:
        st.selectbox(
            "Physical entity is",
            list(SRC_OPTIONS.keys()),
            format_func=lambda k: SRC_OPTIONS[k],
            key="c_src",
        )
    st.checkbox("Uses an interoperability standard (e.g. FHIR)", key="c_std")


def _evidence_select(cid: str, label: str, core: bool = False):
    core_mark = " · core" if core else ""
    st.selectbox(
        f"{cid} — {label}{core_mark}",
        options=[EVIDENCE_NONE, EVIDENCE_REPORTED, EVIDENCE_VERIFIED],
        format_func=lambda v: EVIDENCE_SHORT[v],
        key=f"ev_{cid}",
    )


def render_tiers(data: dict, result: dict):
    section_title(
        "How well has it been tested?",
        "For each check, choose whether evidence is absent, reported by the developers, "
        "or independently verified. A tier is met when all core checks are at least reported; "
        "partly met when at least one check is reported or verified.",
    )
    status_by_id = {t["id"]: t["status"] for t in result["tiers"]}
    for tier in data["tiers"]:
        hue = TIER_HUES[tier["id"]]
        st.markdown(
            f'<div class="tier-head" style="--hue:{hue}">'
            f'<h3><span class="tid">{tier["id"]}</span> {tier["name"]}</h3>'
            f'{badge_html(status_by_id[tier["id"]])}'
            f"</div>",
            unsafe_allow_html=True,
        )
        for cid, label, core in tier["checks"]:
            _evidence_select(cid, label, bool(core))


def render_trust(data: dict, result: dict):
    section_title(
        "Can it be trusted and used responsibly?",
        "Same evidence scale as above (— / Reported / Verified). These groups are not a ladder: "
        "each is reported as the number of checks satisfied.",
    )
    score_by = {g["id"]: g for g in result["trust"]}
    for group in data["trust"]:
        hue = TRUST_HUES[group["id"]]
        g = score_by[group["id"]]
        st.markdown(
            f'<div class="tier-head" style="--hue:{hue}">'
            f'<h3><span class="tid">{group["name"]}</span></h3>'
            f'<span class="badge" style="background:color-mix(in srgb,{hue} 14%,white);color:{hue}">'
            f'{g["score"]}/{g["total"]}</span></div>'
            f'<p class="hint" style="margin-top:-2px">{group["q"]}</p>',
            unsafe_allow_html=True,
        )
        for cid, label in group["checks"]:
            _evidence_select(cid, label, False)


def profile_panel_html(result: dict) -> str:
    a = result["assessment"]
    name = a["name"].strip() or "Unnamed twin"
    done, total = result["evidence_done"], result["evidence_total"]
    pct = done / max(total, 1)
    circ = 251.3
    offset = circ * (1 - pct)
    track = maturity_track_key(result["maturity"])
    updates = a["frequency"] + (", standards-based" if a["standards"] else "")

    rungs = []
    for t in result["tiers"]:
        hue = TIER_HUES[t["id"]]
        width = 100 * t["n_satisfied"] / max(t["n_total"], 1)
        rungs.append(
            f'<div class="rung {t["status"]}" style="--hue:{hue}">'
            f'<strong>{t["id"]}</strong><span>{t["name"]}</span>'
            f'<span class="st">{t["status_label"]}</span>'
            f'<div class="bar"><i style="width:{width:.0f}%"></i></div></div>'
        )

    meters = []
    for g in result["trust"]:
        hue = TRUST_HUES[g["id"]]
        meters.append(
            f'<div class="meter" style="--hue:{hue}">'
            f'<strong>{g["id"]}</strong>'
            f'<span class="mid">{g["name"]} — {g["question"]}</span>'
            f'<span class="score">{g["score"]}/{g["total"]}</span></div>'
        )

    return f"""
    <div class="profile-shell">
      <h2>Profile</h2>
      <p class="name">{name}</p>
      <div class="ring-wrap">
        <svg class="ring" viewBox="0 0 100 100" width="92" height="92" aria-hidden="true">
          <defs>
            <linearGradient id="ringgrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0" stop-color="#4F5BD5"/>
              <stop offset=".5" stop-color="#8E44C9"/>
              <stop offset="1" stop-color="#E89B12"/>
            </linearGradient>
          </defs>
          <circle cx="50" cy="50" r="40" fill="none" stroke="#D5DCE2" stroke-width="10"/>
          <circle cx="50" cy="50" r="40" fill="none" stroke="url(#ringgrad)" stroke-width="10"
            stroke-linecap="round" transform="rotate(-90 50 50)"
            stroke-dasharray="{circ}" stroke-dashoffset="{offset:.2f}"/>
          <text x="50" y="58" text-anchor="middle"
            font-family="Newsreader, Georgia, serif" font-size="24" font-weight="600"
            fill="#1B2A41">{done}</text>
        </svg>
        <div class="ring-caption">
          <strong>{done} of {total} checks</strong>
          Evidence across T1–T5 · {result.get('n_reported', 0)} reported · {result.get('n_verified', 0)} verified
        </div>
      </div>
      <div class="track-label">Integration maturity</div>
      <div class="track">
        <span class="{"on" if track=="model" else ""}" style="{"background:#E3F2EF;color:#0F7B6C;border:2px solid #0F7B6C;font-weight:700;" if track=="model" else ""}">Model</span>
        <span class="{"on" if track=="shadow" else ""}" style="{"background:#E3F2EF;color:#0F7B6C;border:2px solid #0F7B6C;font-weight:700;" if track=="shadow" else ""}">Shadow</span>
        <span class="{"on" if track=="twin" else ""}" style="{"background:#E3F2EF;color:#0F7B6C;border:2px solid #0F7B6C;font-weight:700;" if track=="twin" else ""}">Twin</span>
      </div>
      <dl class="kv">
        <dt>Twin level</dt><dd>{a["level"]}</dd>
        <dt>Maturity</dt><dd>{result["maturity"]}</dd>
        <dt>Updates</dt><dd>{updates}</dd>
      </dl>
      <div class="ladder">{''.join(rungs)}</div>
      <div class="track-label">Trust and responsibility</div>
      <div class="meters">{''.join(meters)}</div>
      <p class="hint" style="margin:0">Your answers stay in this session. Use Copy profile or Generate guidance below.</p>
    </div>
    """


def render_profile_panel(result: dict):
    """Render profile in an iframe so Streamlit columns cannot steal form widgets."""
    css = """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,600&family=Public+Sans:wght@400;600;700&display=swap');
      :root {
        --ink:#1B2A41; --text:#24303f; --muted:#5b6878; --paper:#F4F6F7; --surface:#ffffff;
        --line:#D5DCE2; --met:#0F7B6C; --part:#B07812; --not:#A9414F;
      }
      html, body { margin:0; background:transparent; color:var(--text);
        font-family:"Public Sans",system-ui,sans-serif; font-size:14px; }
      h2 { font-family:"Newsreader",Georgia,serif; color:var(--ink); font-size:22px; margin:0; font-weight:600; }
      .profile-shell { background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:18px; }
      .name { color:var(--muted); font-size:14px; margin:2px 0 14px; }
      .ring-wrap { display:flex; align-items:center; gap:14px; margin:4px 0 14px; }
      .ring-caption { font-size:13px; color:var(--muted); }
      .ring-caption strong { display:block; color:var(--ink); font-size:15px; }
      .track-label { font-size:13px; color:var(--muted); margin-bottom:4px; }
      .track { display:grid; grid-template-columns:repeat(3,1fr); gap:4px; margin:4px 0 14px; }
      .track span { font-size:12px; font-weight:600; text-align:center; padding:7px 4px; border-radius:7px;
        background:var(--paper); color:var(--muted); border:1px solid var(--line); }
      .track span.on {
        background:#E3F2EF !important; color:#0F7B6C !important;
        border:2px solid #0F7B6C !important; font-weight:700 !important;
      }
      .kv { display:grid; grid-template-columns:auto 1fr; gap:6px 12px; font-size:14px; margin-bottom:14px; }
      .kv dt { color:var(--muted); } .kv dd { margin:0; font-weight:600; color:var(--ink); }
      .ladder { display:flex; flex-direction:column-reverse; gap:6px; margin:6px 0 12px; }
      .rung { display:grid; grid-template-columns:34px 1fr auto; align-items:center; gap:8px 10px;
        padding:9px 12px; border-radius:8px; border:1px solid var(--line); border-left:4px solid var(--hue); }
      .rung strong { font-family:"Newsreader",Georgia,serif; font-size:17px; color:var(--hue); }
      .rung .st { font-weight:700; font-size:13px; }
      .rung.met .st { color:var(--met); } .rung.part .st { color:var(--part); } .rung.not .st { color:var(--not); }
      .rung .bar { grid-column:1/-1; height:5px; border-radius:5px; background:var(--line); overflow:hidden; }
      .rung .bar i { display:block; height:100%; background:var(--hue); }
      .meters { display:flex; flex-direction:column; gap:8px; margin-bottom:10px; }
      .meter { display:grid; grid-template-columns:28px 1fr auto; gap:10px; align-items:center;
        padding:8px 10px; border:1px solid var(--line); border-radius:8px; border-left:4px solid var(--hue); }
      .meter strong { color:var(--hue); font-family:"Newsreader",Georgia,serif; font-size:16px; }
      .meter .mid { font-size:12px; color:var(--muted); }
      .meter .score { font-weight:700; font-size:13px; color:var(--ink); }
      .hint { color:var(--muted); font-size:13px; margin:0; }
    </style>
    """
    components.html(css + profile_panel_html(result), height=780, scrolling=True)


def render_cases(data: dict):
    rows = []
    for i, c in enumerate(data["cases"]):
        if i == 0:
            rows.append('<tr class="grp"><td colspan="7">Student prototypes (C1–C5)</td></tr>')
        elif c.get("group") == "pub" and data["cases"][i - 1].get("group") != "pub":
            rows.append('<tr class="grp"><td colspan="7">Published digital twins (P1–P5)</td></tr>')
        elif i == 5 and "P1" in c["name"]:
            rows.append('<tr class="grp"><td colspan="7">Published digital twins (P1–P5)</td></tr>')

        aset = set(c.get("checks", []))
        strip = []
        for k, t in enumerate(data["tiers"]):
            stt = tier_status(t, aset)
            hue = TIER_HUES[t["id"]]
            strip.append(
                f'<span class="cell {stt}" style="--hue:{hue}" title="{t["id"]}: {STATUS_LABEL[stt]}">{t["id"]}</span>'
            )
        chips = []
        for g in data["trust"]:
            n = trust_score(g, aset)
            hue = TRUST_HUES[g["id"]]
            chips.append(
                f'<span class="vre-chip" style="--hue:{hue}">{g["id"]} {n}/{len(g["checks"])}</span>'
            )
        mat = maturity(c.get("dir", "none"), c.get("auto", "manual"), c.get("src", "real"))
        rows.append(
            f'<tr><td class="case">{c["name"]}</td><td>{c.get("level","")}</td>'
            f'<td>{mat}</td><td>{c.get("freq","")}</td>'
            f'<td><div class="strip">{"".join(strip)}</div></td>'
            f'<td><div class="vre">{"".join(chips)}</div></td>'
            f"<td></td></tr>"
        )

    html = f"""
    <div style="overflow-x:auto;border:1px solid #D5DCE2;border-radius:10px;background:#fff">
      <table class="cases-table">
        <thead>
          <tr>
            <th>Case</th><th>Twin level</th><th>Maturity</th><th>Updates</th>
            <th>Evidence T1–T5</th><th>Trust (V, R, E)</th><th></th>
          </tr>
        </thead>
        <tbody>{''.join(rows)}</tbody>
      </table>
    </div>
    <div class="keyrow">
      <span class="cell met" style="--hue:var(--t2)"> </span> Met
      <span class="cell part" style="--hue:var(--t2)"> </span> Partly met
      <span class="cell not"> </span> Not met
    </div>
    <p class="note">Profiles of the five student prototypes, coded from their reports and repositories,
    and of five recently published digital twins, coded from the papers. Load any case from the toolbar
    above to see the checks behind its profile, then compare it with your own twin.</p>
    """
    st.markdown(html, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-card" style="margin-top:18px">'
        "<h2>Load a case into the assessment</h2>"
        '<p class="hint">Pick a coded prototype, then load it into the Assess form.</p></div>',
        unsafe_allow_html=True,
    )
    case_names = [c["name"] for c in data["cases"]]
    pick = st.selectbox("Case to load", case_names, key="cases_tab_pick")
    if st.button("Load selected case", type="primary", key="cases_tab_load", use_container_width=True):
        case = next(c for c in data["cases"] if c["name"] == pick)
        queue_assessment(case_to_assessment(case))
        queue_view("Assess a twin")
        st.rerun()

    st.caption("Or jump with a one-click load:")
    for i in range(0, len(data["cases"]), 2):
        left_c, right_c = st.columns(2)
        with left_c:
            c = data["cases"][i]
            if st.button(c["name"], key=f"load_{i}", use_container_width=True):
                queue_assessment(case_to_assessment(c))
                queue_view("Assess a twin")
                st.rerun()
        if i + 1 < len(data["cases"]):
            with right_c:
                c = data["cases"][i + 1]
                if st.button(c["name"], key=f"load_{i+1}", use_container_width=True):
                    queue_assessment(case_to_assessment(c))
                    queue_view("Assess a twin")
                    st.rerun()


def _esc(value: object) -> str:
    return (
        str(value or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_guidance(guidance: dict):
    backend = guidance.get("backend", "?")
    model = guidance.get("model", "")
    if guidance.get("warning"):
        st.warning(guidance["warning"])

    labels = {
        "T1": "Software verification",
        "T2": "Synthetic and internal validity",
        "T3": "Calibration and uncertainty",
        "T4": "Real-data validation",
        "T5": "Operational or clinical impact",
        "V": "Validity",
        "R": "Reliability",
        "E": "Ethics and governance",
    }
    summary = _esc(guidance.get("profile_summary", ""))
    explanations = guidance.get("score_explanations") or {}
    steps = guidance.get("next_steps") or []

    score_cards = []
    for key in ["T1", "T2", "T3", "T4", "T5", "V", "R", "E"]:
        text = _esc(explanations.get(key) or "")
        if not text:
            continue
        hue = TIER_HUES.get(key) or TRUST_HUES.get(key, "#2D5B8A")
        score_cards.append(
            f'<div class="score-card" style="--hue:{hue}">'
            f'<div class="top"><span class="code">{key}</span>'
            f'<span class="name">{_esc(labels.get(key, key))}</span></div>'
            f'<p class="body">{text}</p></div>'
        )

    step_cards = []
    for step in steps:
        check = _esc(step.get("check_id") or "")
        step_cards.append(
            f'<div class="step-card">'
            f'<span class="step-num">{_esc(step.get("rank", ""))}</span>'
            f"<div>"
            f'<p class="action">{_esc(step.get("action", ""))}</p>'
            f'<p class="why">{_esc(step.get("rationale", ""))}</p>'
            + (f'<span class="check">Satisfies {check}</span>' if check else "")
            + "</div></div>"
        )

    steps_html = (
        '<div class="steps-list">' + "".join(step_cards) + "</div>"
        if step_cards
        else '<div class="guidance-card">No open checks — nothing left to prioritize.</div>'
    )

    html = f"""
    <div class="guide-wrap">
      <div class="guide-meta">
        <span class="guide-pill">Backend · {backend}{" · " + model if model else ""}</span>
        <span class="guide-pill">3 outputs · summary · scores · next steps</span>
      </div>

      <div class="guide-kicker">Output 01</div>
      <h3 class="guide-section-title">DT profile summary</h3>
      <div class="summary-hero"><p class="lead">{summary}</p></div>

      <div class="guide-kicker">Output 02</div>
      <h3 class="guide-section-title">Explanation of each score</h3>
      <div class="score-grid">{''.join(score_cards)}</div>

      <div class="guide-kicker">Output 03</div>
      <h3 class="guide-section-title">Prioritized next steps</h3>
      {steps_html}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_footer():
    st.markdown(
        """
        <footer class="site-foot">
          <p><strong>Healthcare Digital Twin Assessment Framework</strong> · version 1.0</p>
          <p>Research and educational tool. It assesses digital twin prototypes and gives no clinical advice.
          Session answers are not sent anywhere except the LLM backend you select for guidance.</p>
        </footer>
        """,
        unsafe_allow_html=True,
    )


def main():
    init_state()
    # Must run before any widget with keys f_* / c_* / chk_* is created.
    flush_pending_assessment()
    data = get_framework_data()
    st.markdown(TEMPLATE_CSS, unsafe_allow_html=True)

    a0 = st.session_state.assessment
    defaults = {
        "f_name": a0.name,
        "f_pe": a0.physical_entity,
        "f_ve": a0.virtual_entity,
        "f_dd": a0.twin_data,
        "f_ss": a0.services,
        "f_level": a0.level,
        "c_dir": a0.direction,
        "c_auto": a0.automation,
        "c_freq": a0.frequency,
        "c_src": a0.entity_source,
        "c_std": a0.standards,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    evidence0 = normalize_evidence(
        getattr(st.session_state, "evidence", None) or st.session_state.get("evidence", {}),
        st.session_state.checks,
    )
    st.session_state.evidence = evidence0
    for tier in data["tiers"]:
        for c in tier["checks"]:
            st.session_state.setdefault(f"ev_{c[0]}", evidence0.get(c[0], EVIDENCE_NONE))
    for group in data["trust"]:
        for c in group["checks"]:
            st.session_state.setdefault(f"ev_{c[0]}", evidence0.get(c[0], EVIDENCE_NONE))

    render_sidebar()
    render_header()

    # Only render the active view. st.tabs keeps inactive panels (and the tall
    # profile iframe) in the DOM, which blocks clicks on Assessed twins buttons.
    views = ["Assess a twin", "Assessed twins", "LLM guidance"]
    st.session_state.setdefault("main_view", views[0])
    view = st.radio(
        "View",
        views,
        key="main_view",
        horizontal=True,
        label_visibility="collapsed",
    )

    if view == "Assess a twin":
        result = evaluate(read_assessment_from_widgets(), data)
        left, right = st.columns([1.55, 1], gap="large")
        with left:
            with st.container():
                render_identity()
                render_connection()
                render_tiers(data, result)
                render_trust(data, result)
        with right:
            with st.container():
                assessment = read_assessment_from_widgets()
                st.session_state.assessment = assessment
                st.session_state.checks = set(assessment.checks)
                st.session_state.evidence = dict(assessment.evidence)
                result = evaluate(assessment, data)
                render_profile_panel(result)
                st.download_button(
                    "Copy profile",
                    data=profile_text(result),
                    file_name="dt_profile.txt",
                    mime="text/plain",
                    use_container_width=True,
                )
                if st.button("Generate LLM guidance", type="primary", use_container_width=True):
                    with st.spinner("Generating structured guidance…"):
                        st.session_state.guidance = generate_guidance(
                            result, backend_id=st.session_state.get("backend_id", "local")
                        )
                    queue_view("LLM guidance")
                    st.rerun()

    elif view == "Assessed twins":
        render_cases(data)

    else:
        assessment = read_assessment_from_widgets()
        result = evaluate(assessment, data)
        st.markdown(
            '<div class="section-card">'
            '<div class="guide-kicker">Guidance</div>'
            "<h2>LLM structured guidance</h2>"
            '<p class="hint">A plain-language profile, score-by-score explanation, and the highest-value next checks — grounded in your T1–T5 and V/R/E ticks.</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        if st.session_state.guidance is None:
            st.info("Complete the assessment, then click **Generate LLM guidance** on Assess a twin.")
            if st.button("Generate now", type="primary"):
                with st.spinner("Generating structured guidance…"):
                    st.session_state.guidance = generate_guidance(
                        result, backend_id=st.session_state.get("backend_id", "local")
                    )
                st.rerun()
        else:
            render_guidance(st.session_state.guidance)
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            if st.button("Regenerate guidance", use_container_width=False):
                with st.spinner("Regenerating…"):
                    st.session_state.guidance = generate_guidance(
                        result, backend_id=st.session_state.get("backend_id", "local")
                    )
                st.rerun()

    render_footer()


if __name__ == "__main__":
    main()
