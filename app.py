"""
app.py — Streamlit UI for Prompt Doctor.
"""

import html
import streamlit as st
import json
from dotenv import load_dotenv

load_dotenv()

from levels import LEVELS, DOMAINS, get_level
from runner import execute_prompt
from examiner import evaluate_prompt

st.set_page_config(
    page_title="Prompt Doctor",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Session state ──────────────────────────────────────────────────────────
for key, default in {
    "domain": DOMAINS[0],
    "current_level": 1,
    "completed_levels": set(),
    "verdict": None,
    "feedback_principles": [],
    "llm_output": None,
    "raw_feedback": None,
    "processing": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# Bug fix: on_change fires before the new value is saved, so we must NOT
# read st.session_state.domain inside the callback — just reset progress fields.
def _reset_progress() -> None:
    st.session_state.current_level = 1
    st.session_state.completed_levels = set()
    st.session_state.verdict = None
    st.session_state.feedback_principles = []
    st.session_state.llm_output = None
    st.session_state.raw_feedback = None
    st.session_state.processing = False


# ── Styles ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, .stApp {
    font-family: 'Inter', sans-serif;
    background: #f4f6fd;
}
div.block-container {
    padding: 3rem 2rem 2rem;
    max-width: 1380px;
}
header[data-testid="stHeader"] {
    background: transparent;
}

/* ── Scrollable right panel ── */
section.main > div { overflow-x: hidden; }

/* ── Inputs ── */
.stTextArea textarea {
    border-radius: 10px !important;
    border: 1.5px solid #dde1f0 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.9rem !important;
    background: #fafbff !important;
    transition: border-color 0.18s, box-shadow 0.18s !important;
}
.stTextArea textarea:focus {
    border-color: #5b6cf9 !important;
    box-shadow: 0 0 0 3px rgba(91,108,249,0.13) !important;
    background: #fff !important;
}
.stSelectbox > div > div {
    border-radius: 10px !important;
    border: 1.5px solid #dde1f0 !important;
    background: #fafbff !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #5b6cf9 0%, #7c3aed 100%) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 0.92rem !important;
    letter-spacing: 0.2px !important;
    padding: 0.6rem 1.2rem !important;
    transition: opacity 0.15s, transform 0.15s !important;
    box-shadow: 0 4px 14px rgba(91,108,249,0.35) !important;
}
.stButton > button[kind="primary"]:hover:not(:disabled) {
    opacity: 0.9 !important;
    transform: translateY(-1px) !important;
}
.stButton > button:disabled { opacity: 0.5 !important; }

/* ── Cards ── */
.card {
    background: #fff;
    border-radius: 14px;
    padding: 1.1rem 1.3rem;
    border: 1px solid #e8eaf6;
    box-shadow: 0 2px 10px rgba(91,108,249,0.06);
    margin-bottom: 0.85rem;
}

/* ── Level hero ── */
.level-hero {
    background: linear-gradient(135deg, #5b6cf9 0%, #7c3aed 100%);
    color: #fff;
    border-radius: 14px;
    padding: 1.15rem 1.4rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 6px 22px rgba(91,108,249,0.35);
    position: relative;
    overflow: hidden;
}
.level-hero::before {
    content: '';
    position: absolute;
    width: 160px; height: 160px;
    background: rgba(255,255,255,0.06);
    border-radius: 50%;
    top: -50px; right: -40px;
    pointer-events: none;
}

/* ── Verdicts ── */
.verdict-pass {
    background: linear-gradient(135deg, #ecfdf5, #d1fae5);
    color: #065f46;
    border: 1px solid #6ee7b7;
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    font-weight: 700;
    font-size: 1rem;
    margin-bottom: 0.9rem;
    display: flex; align-items: center; gap: 0.5rem;
}
.verdict-revise {
    background: linear-gradient(135deg, #fffbeb, #fef3c7);
    color: #78350f;
    border: 1px solid #fcd34d;
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    font-weight: 700;
    font-size: 1rem;
    margin-bottom: 0.9rem;
    display: flex; align-items: center; gap: 0.5rem;
}

/* ── Feedback cards ── */
.feedback-card {
    border-radius: 10px;
    padding: 0.75rem 1rem;
    margin: 0.35rem 0;
    border: 1px solid #e8eaf6;
    border-left: 4px solid #5b6cf9;
    background: #fff;
}
.feedback-card.pass { border-left-color: #10b981; background: #f0fdf4; border-color: #d1fae5; }
.feedback-card.fail { border-left-color: #ef4444; background: #fff5f5; border-color: #fecaca; }
.weakness-text { color: #dc2626; font-size: 0.84rem; margin: 0.2rem 0 0.1rem 1.5rem; line-height: 1.5; }
.coaching-text { color: #2563eb; font-size: 0.84rem; margin: 0.1rem 0 0.2rem 1.5rem; line-height: 1.5; }

/* ── Terminal output ── */
.output-box {
    background: #16162a;
    color: #cdd6f4;
    border-radius: 10px;
    padding: 0.9rem 1rem;
    font-family: 'Fira Code', 'Courier New', monospace;
    font-size: 0.82rem;
    line-height: 1.65;
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 260px;
    overflow-y: auto;
    border: 1px solid #2a2a45;
    box-shadow: inset 0 2px 6px rgba(0,0,0,0.25);
}
.output-box::-webkit-scrollbar { width: 5px; }
.output-box::-webkit-scrollbar-track { background: #16162a; }
.output-box::-webkit-scrollbar-thumb { background: #3d3d60; border-radius: 3px; }

/* ── Progress ── */
.progress-track {
    background: #e2e8f0;
    border-radius: 8px;
    height: 7px;
    overflow: hidden;
    margin: 0.4rem 0 1rem;
}
.progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #5b6cf9, #7c3aed);
    border-radius: 8px;
    transition: width 0.5s ease;
}

/* ── Level badges ── */
.badge {
    display: flex; align-items: center; justify-content: center;
    padding: 0.32rem 0.5rem;
    border-radius: 20px;
    font-size: 0.71rem;
    font-weight: 700;
    width: 100%;
    letter-spacing: 0.3px;
}
.badge-completed { background: linear-gradient(135deg,#10b981,#059669); color:#fff; box-shadow:0 2px 6px rgba(16,185,129,0.3); }
.badge-current   { background: linear-gradient(135deg,#5b6cf9,#7c3aed); color:#fff; box-shadow:0 2px 8px rgba(91,108,249,0.4); }
.badge-locked    { background: #f1f5f9; color: #94a3b8; border: 1px solid #e2e8f0; }

/* ── Misc ── */
.section-label {
    font-size: 0.7rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.55px;
    color: #64748b; margin-bottom: 0.45rem;
}
.checklist-item {
    font-size: 0.87rem; padding: 0.38rem 0;
    border-bottom: 1px solid #f1f5f9;
    display: flex; gap: 0.55rem; align-items: flex-start;
}
.checklist-item:last-child { border-bottom: none; }
.empty-state {
    background: linear-gradient(135deg, #f8faff, #f1f4ff);
    border: 1.5px dashed #c7d2fe;
    border-radius: 12px;
    padding: 2rem 1rem;
    text-align: center;
    color: #6b7280;
}
hr { border-color: #e8eaf6 !important; margin: 0.9rem 0 !important; }
</style>
""", unsafe_allow_html=True)

# ── Layout ─────────────────────────────────────────────────────────────────
left, right = st.columns([1, 1], gap="large")

# ═══════════════════════════════════════════
# LEFT PANEL
# ═══════════════════════════════════════════
with left:
    # Header
    st.markdown("""
    <div style="display:flex;align-items:center;gap:0.7rem;margin-bottom:1.1rem;">
        <div style="background:linear-gradient(135deg,#5b6cf9,#7c3aed);border-radius:12px;
                    padding:0.4rem 0.5rem;box-shadow:0 4px 12px rgba(91,108,249,0.35);line-height:1;">
            <span style="font-size:1.45rem;">🏥</span>
        </div>
        <div>
            <div style="font-size:1.45rem;font-weight:800;color:#1e1b4b;line-height:1.1;">Prompt Doctor</div>
            <div style="font-size:0.67rem;font-weight:700;letter-spacing:0.9px;
                        text-transform:uppercase;color:#7c3aed;margin-top:1px;">Prompt Engineering Lab</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Domain selector — locked once user has progressed past level 1 or completed any level
    domain_locked = st.session_state.current_level > 1 or bool(st.session_state.completed_levels)
    st.markdown('<p class="section-label">🌐 Select Domain</p>', unsafe_allow_html=True)
    if domain_locked:
        st.selectbox(
            "Domain", options=DOMAINS,
            index=DOMAINS.index(st.session_state.domain),
            disabled=True,
            label_visibility="collapsed",
        )
        if st.button("🔄 Reset & Change Domain", use_container_width=True):
            _reset_progress()
            st.rerun()
    else:
        selected_domain = st.selectbox(
            "Domain", options=DOMAINS,
            index=DOMAINS.index(st.session_state.domain),
            on_change=_reset_progress,
            label_visibility="collapsed",
        )
        st.session_state.domain = selected_domain

    level = get_level(st.session_state.current_level, st.session_state.domain)

    # Level hero card
    st.markdown(f"""
    <div class="level-hero">
        <div style="font-size:0.67rem;opacity:0.72;text-transform:uppercase;letter-spacing:0.7px;">
            Current Challenge · {st.session_state.domain}
        </div>
        <div style="margin-top:0.3rem;">
            <span style="font-size:1.65rem;font-weight:800;">Level {level['id']}</span>
            <span style="font-size:0.92rem;opacity:0.82;font-weight:400;margin-left:0.5rem;">— {level['title']}</span>
        </div>
        <div style="font-size:0.8rem;opacity:0.75;margin-top:0.4rem;line-height:1.5;">{level['description']}</div>
    </div>
    """, unsafe_allow_html=True)

    # Challenge card
    st.markdown(f"""
    <div class="card">
        <div class="section-label">📋 Your Task</div>
        <p style="color:#334155;line-height:1.6;margin:0;font-size:0.88rem;">{level['sample_task']}</p>
    </div>
    """, unsafe_allow_html=True)

    # Sample input (collapsible)
    with st.expander("📄 Sample Input to test against", expanded=False):
        st.code(level["sample_input"], language="text")

    # Evaluation criteria card
    criteria_rows = "".join(
        f'<div class="checklist-item">'
        f'<span style="color:#5b6cf9;margin-top:1px;">◻</span>'
        f'<span><strong style="color:#1e1b4b;">{p["name"]}:</strong>'
        f' <span style="color:#475569;">{p["description"]}</span></span></div>'
        for p in level["principles"]
    )
    st.markdown(f"""
    <div class="card">
        <div class="section-label">📌 Evaluation Criteria</div>
        {criteria_rows}
    </div>
    """, unsafe_allow_html=True)

    # Prompt editor
    st.markdown('<div class="section-label">✍️ Write Your Prompt</div>', unsafe_allow_html=True)
    user_prompt = st.text_area(
        label="prompt", height=155,
        placeholder="E.g. You are a helpful customer support agent. When given a customer message...",
        label_visibility="collapsed",
        key="prompt_editor",
    )

    submitted = st.button(
        "🚀  Submit for Evaluation",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.processing,
    )

# ═══════════════════════════════════════════
# RIGHT PANEL
# ═══════════════════════════════════════════
with right:
    st.markdown("""
    <div style="font-size:1rem;font-weight:800;color:#1e1b4b;
                padding-bottom:0.65rem;border-bottom:2px solid #e8eaf6;margin-bottom:1rem;
                display:flex;align-items:center;gap:0.5rem;">
        📊 Results &amp; Feedback
    </div>
    """, unsafe_allow_html=True)

    # ── Handle submission ──
    if submitted and not st.session_state.processing:
        if not user_prompt.strip():
            st.warning("Please write a prompt before submitting.")
        else:
            st.session_state.processing = True
            st.session_state.verdict = None
            st.session_state.feedback_principles = []
            st.session_state.llm_output = None
            st.session_state.raw_feedback = None

            with st.spinner("⚡ Running your prompt against the model..."):
                try:
                    st.session_state.llm_output = execute_prompt(
                        user_prompt=user_prompt,
                        sample_input=level["sample_input"],
                    )
                except RuntimeError as e:
                    st.error(f"**Execution failed:** {e}")
                    st.session_state.processing = False

            if st.session_state.llm_output is not None:
                with st.spinner("🔍 AI Examiner is grading your prompt..."):
                    try:
                        feedback = evaluate_prompt(
                            student_prompt=user_prompt,
                            model_output=st.session_state.llm_output,
                            level_id=level["id"],
                            level_title=level["title"],
                            objective=level["objective"],
                            principles=level["principles"],
                        )
                        st.session_state.verdict = feedback.get("verdict", "revise")
                        st.session_state.feedback_principles = feedback.get("principles", [])
                        st.session_state.raw_feedback = feedback
                    except RuntimeError as e:
                        st.error(f"**Evaluation failed:** {e}")

            st.session_state.processing = False

    # ── Verdict ──
    st.markdown('<div class="section-label">🔍 Verdict</div>', unsafe_allow_html=True)

    if st.session_state.verdict is None:
        st.markdown("""
        <div class="empty-state">
            <div style="font-size:2.2rem;margin-bottom:0.5rem;">💡</div>
            <div style="font-weight:600;color:#374151;margin-bottom:0.3rem;">No evaluation yet</div>
            <div style="font-size:0.83rem;color:#9ca3af;">Write your prompt on the left and click Submit</div>
        </div>
        """, unsafe_allow_html=True)

    elif st.session_state.verdict == "pass":
        st.markdown('<div class="verdict-pass"><span style="font-size:1.2rem;">✅</span> PASS — Excellent work!</div>',
                    unsafe_allow_html=True)
        current_id = level["id"]
        if current_id not in st.session_state.completed_levels:
            st.session_state.completed_levels.add(current_id)
            if current_id < len(LEVELS):
                st.session_state.current_level = current_id + 1
                st.session_state.verdict = None
                st.session_state.feedback_principles = []
                st.session_state.llm_output = None
                st.session_state.raw_feedback = None
                st.success(f"🎉 Level {current_id} complete! Level {current_id + 1} unlocked.")
                st.rerun()
            else:
                st.balloons()
                st.success("🏆 You've completed all 5 levels. Congratulations!")

    elif st.session_state.verdict == "revise":
        st.markdown('<div class="verdict-revise"><span style="font-size:1.2rem;">🔄</span> REVISE — Review the feedback below</div>',
                    unsafe_allow_html=True)

    # ── Principle feedback ──
    if st.session_state.feedback_principles:
        st.markdown('<div class="section-label" style="margin-top:0.8rem;">📋 Principle-by-Principle Feedback</div>',
                    unsafe_allow_html=True)
        for p in st.session_state.feedback_principles:
            name     = html.escape(p.get("name", "Unknown"))
            passed   = p.get("pass", False)
            weakness = html.escape(p.get("weakness", ""))
            question = html.escape(p.get("question", ""))
            css  = "feedback-card pass" if passed else "feedback-card fail"
            icon = "✅" if passed else "❌"
            status = '<span style="color:#10b981;font-size:0.77rem;font-weight:600;">Passed</span>' if passed \
                     else '<span style="color:#ef4444;font-size:0.77rem;font-weight:600;">Needs work</span>'
            st.markdown(f"""
            <div class="{css}">
                <div style="display:flex;align-items:center;gap:0.5rem;">
                    <span>{icon}</span>
                    <span style="font-weight:700;color:#1e1b4b;">{name}</span>
                    <span style="margin-left:auto;">{status}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            if not passed:
                if weakness:
                    st.markdown(f'<div class="weakness-text">💬 <em>Weakness:</em> {weakness}</div>',
                                unsafe_allow_html=True)
                if question:
                    st.markdown(f'<div class="coaching-text">❓ <em>Hint:</em> {question}</div>',
                                unsafe_allow_html=True)

    # ── Model output ──
    st.markdown('<div class="section-label" style="margin-top:0.9rem;">🤖 Model Output</div>',
                unsafe_allow_html=True)
    if st.session_state.llm_output:
        # Bug fix: escape HTML to prevent XSS from model-generated content
        safe_output = html.escape(st.session_state.llm_output)
        st.markdown(f'<div class="output-box">{safe_output}</div>', unsafe_allow_html=True)
        if st.session_state.raw_feedback:
            with st.expander("📄 Raw Examiner JSON", expanded=False):
                st.code(json.dumps(st.session_state.raw_feedback, indent=2), language="json")
    else:
        st.caption("Model output will appear here after submission.")

    # ── Progress ──
    st.markdown("---")
    completed_count = len(st.session_state.completed_levels)
    total_count = len(LEVELS)
    pct = completed_count / total_count * 100

    st.markdown(f"""
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.1rem;">
        <span style="font-size:0.82rem;color:#64748b;font-weight:500;">
            📈 Progress — {completed_count} of {total_count} levels
        </span>
        <span style="font-size:0.82rem;color:#5b6cf9;font-weight:700;">{int(pct)}%</span>
    </div>
    <div class="progress-track"><div class="progress-fill" style="width:{pct}%;"></div></div>
    """, unsafe_allow_html=True)

    badge_cols = st.columns(len(LEVELS))
    for i, lvl in enumerate(LEVELS):
        lid = lvl["id"]
        with badge_cols[i]:
            if lid in st.session_state.completed_levels:
                cls, label = "badge-completed", f"✅ L{lid}"
            elif lid == st.session_state.current_level:
                cls, label = "badge-current", f"▶ L{lid}"
            else:
                cls, label = "badge-locked", f"🔒 L{lid}"
            st.markdown(f'<div class="badge {cls}">{label}</div>', unsafe_allow_html=True)
