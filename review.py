import json
from datetime import datetime
from pathlib import Path

import streamlit as st

REVIEW_FILE = Path(__file__).parent / "reviews.jsonl"


def show_review(data):
    resolution = data.get("resolution")
    if not resolution:
        return

    history = st.session_state.history
    complaint = history[-1]["complaint"] if history else ""

    # Text areas don't render markdown, so drop the ** bold markers.
    shown = resolution["answer"].replace("**", "")

    st.markdown("#### 🧑‍💼 Agent Review")
    final = st.text_area(
        "Edit the resolution if needed",
        value=shown,
        key=f"review_{hash(complaint + shown)}",
    )
    if st.button("✅ Approve and save"):
        record = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "complaint": complaint,
            "ai_answer": shown,
            "final_answer": final,
            "edited": final != shown,
        }
        with REVIEW_FILE.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record) + "\n")
        st.success("Review saved.")