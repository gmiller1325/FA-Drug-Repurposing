import streamlit as st
import requests
import json
import uuid

# --- Page Configuration ---
st.set_page_config(
    page_title="Drug Repurposing For Friedreich's Ataxia (FA)",
    page_icon="🧬",
    layout="wide"
)

# --- Session State ---
if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = ""

# --- Dify API Function (Streaming) ---
def stream_dify_response(query):
    try:
        api_key = st.secrets["DIFY_API_KEY"]
        base_url = st.secrets["DIFY_BASE_URL"]
    except Exception:
        st.error("Missing keys in .streamlit/secrets.toml")
        return

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "inputs": {}, 
        "query": query,
        "response_mode": "streaming",
        "conversation_id": st.session_state.conversation_id,
        "user": st.session_state.user_id,
    }

    try:
        endpoint = f"{base_url.rstrip('/')}/chat-messages"
        response = requests.post(endpoint, headers=headers, json=payload, stream=True)
        
        if response.status_code != 200:
            st.error(f"⚠️ API Error: {response.status_code}")
            st.write(response.text)
            return

        # --- Process the Stream ---
        full_answer = ""
        placeholder = st.empty()
        
        for line in response.iter_lines():
            if line:
                decoded_line = line.decode('utf-8')
                if decoded_line.startswith("data: "):
                    json_str = decoded_line[6:]
                    try:
                        data = json.loads(json_str)
                        if "conversation_id" in data:
                            st.session_state.conversation_id = data["conversation_id"]
                        
                        chunk = data.get("answer", "")
                        full_answer += chunk
                        placeholder.markdown(full_answer + "▌")
                        
                    except json.JSONDecodeError:
                        continue
        
        placeholder.markdown(full_answer)
        
    except requests.exceptions.RequestException as e:
        st.error(f"Connection Error: {e}")

# --- Main App Interface ---

with st.sidebar:
    st.header("🧬 FA Repurposing Agent")
    st.info(
        """**Target:** Ferroptosis & Omaveloxolone Combinations.
        
This agent helps identify drugs that may synergize with omaveloxolone to further reduce ferroptosis in Friedreich's Ataxia."""
    )
    st.markdown("---")
    if st.button("Reset / New Search", type="primary"):
        st.session_state.conversation_id = ""
        st.rerun()

st.title("Drug Repurposing For Friedreich's Ataxia (FA)")
st.markdown("Generates hypotheses for combination therapies targeting the ferroptosis pathway.")
st.markdown("These are not clinical recommendations. Experimental Validation required.")

# --- Search Interface ---
with st.form("research_form"):
    # Updated label and placeholder to match your specific goal
    user_query = st.text_area(
        "Enter Research Query:", 
        height=100, 
        placeholder="e.g., Identify repurposable drugs that target the ferroptosis pathway and could be combined with omaveloxolone."
    )
    submitted = st.form_submit_button("Run Analysis")

if submitted and user_query:
    st.subheader("Agent Analysis")
    st.markdown("---")
    with st.spinner("Agent is retrieving pathways and analyzing drug candidates..."):
        stream_dify_response(user_query)
    st.success("Search Complete")