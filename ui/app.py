import os
import streamlit as st
import requests
import uuid

# FastAPI URL (will be "api" in Docker, or "localhost" locally)
API_URL = os.getenv("API_URL", "http://localhost:8000/ask") 

st.set_page_config(page_title="Portfolio AI", page_icon="🤖")
st.title("🤖 Portfolio AI Assistant")

# Initialize session state for chat history and session ID
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Handle user input
if prompt := st.chat_input("Ask me about my projects, skills, or experience!"):
    # Display user message
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Call FastAPI backend
    with st.spinner("Thinking..."):
        try:
            response = requests.post(
                API_URL, 
                json={"question": prompt, "session_id": st.session_state.session_id}
            )
            
            if response.status_code == 400:
                detail = response.json().get("detail", "Your message was blocked by security filters.")
                with st.chat_message("assistant"):
                    st.warning(f"⚠️ {detail}")
                st.session_state.messages.append({"role": "assistant", "content": f"⚠️ {detail}"})
            else:
                response.raise_for_status()
                data = response.json()
                
                # Format bot response
                bot_answer = data["answer"]
                
                # Display bot response
                with st.chat_message("assistant"):
                    st.markdown(bot_answer)
                    with st.expander("🔍 View Sources & Rewritten Query"):
                        st.caption(f"**Rewritten Query:** {data['rewritten_question']}")
                        for i, src in enumerate(data["sources"], 1):
                            st.write(f"**[{i}]** `{src['source']}`")
                            st.caption(src["content"][:200] + "...") # Preview first 200 chars

                st.session_state.messages.append({"role": "assistant", "content": bot_answer})
            
        except Exception as e:
            st.error(f"Error connecting to API: {e}")