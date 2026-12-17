import streamlit as st
from html import escape

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
.stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp h1, .stApp h2, .stApp h3 {
    font-family: 'Inter', sans-serif;
}
.stApp { background: linear-gradient(180deg, #eef2ff 0%, #f8fafc 320px); }

.aegis-header {
    background: linear-gradient(120deg, #0b1020, #1e1b4b, #4338ca);
    border-radius: 24px; padding: 38px 40px;
    box-shadow: 0 20px 40px rgba(49, 46, 129, .25);
}
.aegis-header h1 { font-weight: 800; letter-spacing: -.02em; }

.metric-card, .trace-step, .history-item {
    border-radius: 16px; border-color: #e0e7ff;
    box-shadow: 0 4px 18px rgba(30, 27, 75, .06);
}
.metric-card { border-top: 4px solid #6366f1; }

.stButton button[kind="primary"] {
    background: linear-gradient(90deg, #4f46e5, #7c3aed) !important;
    min-height: 3rem;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 6px; background: #e0e7ff; padding: 6px; border-radius: 14px;
}
.stTabs [data-baseweb="tab"] { border-radius: 10px; padding: 6px 16px; }
.stTabs [aria-selected="true"] { background: #fff; }
.stTabs [data-baseweb="tab-highlight"] { display: none; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def show_resolution(data):
    st.markdown("#### 📖 Suggested Resolution")
    resolution = data.get("resolution")
    if not resolution:
        st.info("No suggestion available. Review manually.")
        return

    with st.container(border=True):
        if "NEEDS HUMAN REVIEW" in resolution["answer"]:
            st.warning("No matching policy. Send this to a human agent.")
        else:
            st.markdown(resolution["answer"])
            with st.expander("Policies retrieved"):
                for source in resolution["sources"]:
                    st.markdown(f"**{source['title']}** · score {source['score']}")
                    st.caption(source["text"])
        
def show_summary(category, priority, next_tool):
    colors = {"P0": "#dc2626", "P1": "#d97706", "P2": "#16a34a"}
    items = [
        ("Priority", priority, colors.get(priority, "#64748b")),
        ("Category", category, "#4f46e5"),
        ("Action", (next_tool or "none").replace("_", " ").title(), "#0f766e"),
    ]
    cards = "".join(
        f'<div style="flex:1;min-width:180px;background:#fff;border-radius:16px;'
        f'padding:18px 22px;border-left:6px solid {color};'
        f'box-shadow:0 4px 18px rgba(30,27,75,.08)">'
        f'<div style="font-size:.8rem;color:#64748b">{label}</div>'
        f'<div style="font-size:1.25rem;font-weight:800;color:{color}">{escape(str(value))}</div>'
        f'</div>'
        for label, value, color in items
    )
    st.markdown(
        f'<div style="display:flex;gap:14px;flex-wrap:wrap;margin-bottom:18px">{cards}</div>',
        unsafe_allow_html=True,
    )                    