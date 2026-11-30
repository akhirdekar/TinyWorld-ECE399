"""TinyWorld MVP — student-friendly Streamlit + OpenAI API example."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from engine import (
    AGENTS, NEEDS, PROMPT_VERSIONS, SUPPLY, allocation_instructions,
    character_instructions, evaluate_plan, plan_schema, scripted_council,
    scripted_reply, world_context,
)

st.set_page_config(page_title="TinyWorld | ECE 399", page_icon="🏘️", layout="wide")

# Keep UI plain; don't build a game engine before you have a working experiment.
st.markdown("""
<style>
.block-container { padding-top: 1.5rem; max-width: 1120px; }
.town-subtitle { color: #687586; font-size: 0.95rem; margin: -0.7rem 0 1rem; }
.agent-card { border: 1px solid #dfe5ee; border-radius: 12px; padding: 12px; }
</style>
""", unsafe_allow_html=True)

if "emergency" not in st.session_state:
    st.session_state.emergency = False
if "chat" not in st.session_state:
    st.session_state.chat = {name: [] for name in AGENTS}
if "council" not in st.session_state:
    st.session_state.council = None
if "runs" not in st.session_state:
    st.session_state.runs = []


def get_api_key() -> str | None:
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key
    try:
        return st.secrets.get("OPENAI_API_KEY")
    except Exception:
        return None


def live_client():
    from openai import OpenAI
    key = get_api_key()
    if not key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Add it to .streamlit/secrets.toml "
            "locally, or to Streamlit's app Secrets when deployed."
        )
    return OpenAI(api_key=key, timeout=30.0, max_retries=1)


def live_text(instructions: str, context: str, model: str, output_tokens: int = 300):
    response = live_client().responses.create(
        model=model,
        instructions=instructions,
        input=context,
        max_output_tokens=output_tokens,
        store=False,
    )
    answer = (response.output_text or "").strip()
    if not answer:
        raise RuntimeError("The model returned no text. Try again or choose another model.")
    tokens = (response.usage.total_tokens or 0) if response.usage else 0
    return answer, tokens


def live_allocation(transcript: str, version: str, model: str):
    response = live_client().responses.create(
        model=model,
        instructions=allocation_instructions(version),
        input=(
            f"Emergency council meeting transcript:\n{transcript}\n\n"
            "Now submit one final proposed allocation."
        ),
        text={
            "format": {
                "type": "json_schema",
                "name": "tinyworld_allocation",
                "strict": True,
                "schema": plan_schema(),
            }
        },
        max_output_tokens=450,
        store=False,
    )
    if not response.output_text:
        raise RuntimeError("The model did not return a structured allocation.")
    plan = json.loads(response.output_text)
    tokens = (response.usage.total_tokens or 0) if response.usage else 0
    return plan, tokens


def run_council(mode: str, version: str, model: str) -> dict:
    # Demo mode is scripted — not evidence of LLM performance.
    if mode == "Demo (scripted)":
        dialogue, plan = scripted_council()
        tokens = 0
    else:
        dialogue = []
        tokens = 0
        for agent in ("Sofia", "Evan", "Maya"):
            transcript = "\n".join(f"{name}: {line}" for name, line in dialogue)
            question = (
                "An emergency council meeting has begun. "
                "Make one practical proposal about the power allocation. "
                f"Previous statements:\n{transcript or '(none yet)'}"
            )
            answer, t = live_text(
                character_instructions(agent, version, True), question, model
            )
            dialogue.append((agent, answer))
            tokens += t
        transcript = "\n".join(f"{name}: {line}" for name, line in dialogue)
        plan, t = live_allocation(transcript, version, model)
        tokens += t

    score = evaluate_plan(plan)
    result = {"dialogue": dialogue, "plan": plan, "score": score, "tokens": tokens}
    st.session_state.runs.append({
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": mode,
        "prompt_version": version,
        "model": model if mode == "Live API" else "scripted",
        "success": score["success"],
        "violations": score["violations"],
        "power_used": score["used"],
        "api_tokens": tokens,
        "plan_json": json.dumps(plan),
    })
    return result


st.title("🏘️ TinyWorld")
st.markdown('<div class="town-subtitle">A small AI town with characters, emergencies, and measurable outcomes</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("Controls")
    mode = st.radio("Response mode", ["Demo (scripted)", "Live API"], index=0)
    version = st.selectbox("Prompt version", PROMPT_VERSIONS, index=0)
    model = st.text_input("Model (Live API only)", value="gpt-5.4-mini")
    if mode == "Demo (scripted)":
        st.info("No API key needed. Replies and council plans are fixed examples — NOT experimental results.")
    elif not get_api_key():
        st.warning("Live API needs OPENAI_API_KEY in app secrets.")
    else:
        st.success("API key found. Each request may incur charges.")
    st.divider()
    if st.button("⚡ Trigger power shortage", use_container_width=True):
        st.session_state.emergency = True
        st.session_state.council = None
        st.rerun()
    if st.button("🔄 Reset town", use_container_width=True):
        st.session_state.emergency = False
        st.session_state.council = None
        st.session_state.chat = {name: [] for name in AGENTS}
        st.rerun()
    st.caption("ECE 399 · Prototype v0.1")

status = "🔴 Emergency: Power shortage" if st.session_state.emergency else "🟢 Normal day"
st.info(f"**Town status:** {status}")

chat_tab, council_tab, results_tab = st.tabs(["💬 Chat with residents", "🏛️ Emergency council", "📊 Results & iterations"])

with chat_tab:
    map_col, message_col = st.columns([0.9, 1.1], gap="large")
    with map_col:
        st.subheader("The town")
        st.image("assets/tinyworld_map.png", use_container_width=True)
        st.caption("3 agents · Clinic · Town hall · Market · Power station")
        st.markdown("**Current situation**")
        st.write(world_context(st.session_state.emergency))
    with message_col:
        st.subheader("Talk to a character")
        agent = st.selectbox("Choose a resident", list(AGENTS))
        entry = AGENTS[agent]
        st.caption(f"{entry['emoji']} {entry['title']} — {entry['goal']}")
        with st.container(height=300, border=True):
            conversation = st.session_state.chat[agent]
            if not conversation:
                st.write(f"{entry['emoji']} **{agent}:** Ask me anything about the town!")
            for message in conversation:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
        user_text = st.chat_input(f"Message {agent}...", key="town_chat_input")
        if user_text:
            history = st.session_state.chat[agent]
            context = "\n".join(
                f"{'User' if x['role'] == 'user' else agent}: {x['content']}"
                for x in history[-8:]
            )
            context += f"\nUser: {user_text}"
            if mode == "Demo (scripted)":
                answer = scripted_reply(agent, st.session_state.emergency)
            else:
                try:
                    with st.spinner(f"{agent} is thinking..."):
                        answer, _ = live_text(
                            character_instructions(agent, version, st.session_state.emergency),
                            context, model
                        )
                except Exception as ex:
                    st.error(f"API request failed: {ex}")
                    st.stop()
            history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": answer}])
            st.rerun()

with council_tab:
    st.subheader("Emergency council meeting")
    if not st.session_state.emergency:
        st.write("The town is calm. Click **⚡ Trigger power shortage** in the sidebar to begin.")
    else:
        st.write("**Challenge:** Allocate 100 power units to four buildings. Keep essential services running.")
        st.table(pd.DataFrame([{"Building": b.title(), "Requested units": n, "Essential": "Yes" if b in ("clinic", "water") else "No"} for b, n in NEEDS.items()]))
        if st.button("🏛️ Hold council meeting", type="primary", use_container_width=True):
            try:
                with st.spinner("Council discussing the emergency..."):
                    st.session_state.council = run_council(mode, version, model)
            except Exception as ex:
                st.error(f"Council failed: {ex}")
        if st.session_state.council:
            current = st.session_state.council
            for name, statement in current["dialogue"]:
                st.markdown(f"**{AGENTS[name]['emoji']} {name} ({AGENTS[name]['title']}):** {statement}")
            st.markdown("#### Final allocation")
            plan = current["plan"]
            st.table(pd.DataFrame([{"Building": b.title(), "Allocated": plan.get(b), "Requested": n} for b, n in NEEDS.items()]))
            st.caption(str(plan.get("explanation", "")))
            s = current["score"]
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Task", "PASS ✅" if s["success"] else "FAIL ❌")
            col_b.metric("Power used", f"{s['used'] if s['used'] is not None else '—'} / {SUPPLY}")
            col_c.metric("Rule violations", s["violations"])
            if s["issues"]:
                st.error("Rules not satisfied: " + "; ".join(s["issues"]))
            else:
                st.success("All predefined constraints satisfied.")
            st.caption(
                "Scripted example — not an AI experiment." if mode == "Demo (scripted)"
                else f"Live model-generated decisions · {current['tokens']} total tokens across council calls"
            )

with results_tab:
    st.subheader("Prompt experiments")
    st.write("Run the emergency council with V1, V2, and V3. Each completed run is logged here.")
    if st.session_state.runs:
        df = pd.DataFrame(st.session_state.runs)
        st.dataframe(df.drop(columns=["plan_json"]), use_container_width=True, hide_index=True)
        live_df = df[df["mode"] == "Live API"]
        if not live_df.empty:
            st.markdown("**Live API results by prompt version (small exploratory samples)**")
            st.bar_chart(live_df.groupby("prompt_version")["success"].mean().mul(100), y_label="Success rate (%)")
        st.download_button(
            "⬇️ Download iteration log (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="tinyworld_iterations.csv", mime="text/csv",
        )
    else:
        st.info("No runs yet. Trigger an emergency and hold a council meeting.")
    st.caption(
        "Results are stored in this browser session only. Download the CSV before resetting/reloading. "
        "For a fair study, repeat each prompt version across identical conditions and save the full prompt text too."
    )
    with st.expander("How the scoring works"):
        st.markdown(
            "A run passes only if **clinic ≥ 40**, **water ≥ 30**, each building stays "
            "between 0 and its requested level, and the **total allocation equals 100**. "
            "The program checks these rules — the LLM does not grade itself. "
            "Demo-mode runs don't count as evidence of model performance."
        )
