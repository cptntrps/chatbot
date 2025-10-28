import streamlit as st
import json
import os
from datetime import datetime
from main import ChatbotOrchestrator
import pandas as pd

st.set_page_config(
    page_title="Company Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_resource
def load_chatbot():
    return ChatbotOrchestrator()

@st.cache_data
def load_faqs():
    with open("data/faqs.json", "r") as f:
        return json.load(f)

def init_session_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "chatbot" not in st.session_state:
        with st.spinner("Initializing chatbot... This may take a moment to embed documents."):
            st.session_state.chatbot = load_chatbot()

def display_metrics(chatbot):
    faqs = load_faqs()
    doc_count = len(chatbot.doc_agent.chunks)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("FAQs Loaded", len(faqs))
    with col2:
        st.metric("Document Chunks", doc_count)
    with col3:
        st.metric("Conversations", len(st.session_state.messages) // 2)

def display_sidebar():
    with st.sidebar:
        st.title("Company Chatbot")
        st.markdown("---")
        
        st.subheader("Stats")
        if "chatbot" in st.session_state:
            display_metrics(st.session_state.chatbot)
        
        st.markdown("---")
        st.subheader("FAQs by Function")
        faqs = load_faqs()
        
        functions = {}
        for faq in faqs:
            func = faq["function"]
            if func not in functions:
                functions[func] = []
            functions[func].append(faq)
        
        for func, items in functions.items():
            with st.expander(f"{func} ({len(items)} FAQs)"):
                for item in items:
                    st.markdown(f"**Q:** {item['question']}")
                    st.markdown(f"*A:* {item['answer']}")
                    st.markdown("---")
        
        st.markdown("---")
        st.subheader("About")
        st.markdown("""
        Multi-agent chatbot powered by:
        - Intent Classification
        - FAQ Matching (Embeddings)
        - Document Retrieval (FAISS)
        - Answer Synthesis (GPT-4o-mini)
        - Verification & Quality Control
        """)
        
        if st.button("Clear Chat History"):
            st.session_state.messages = []
            st.rerun()

def format_response_metadata(result):
    status_icon = "✅" if result['verification']['status'] == 'PASSED' else "⚠️"
    
    metadata = f"""
    <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px; margin-top: 10px;'>
    <small>
    <b>Metadata:</b><br>
    Intent: {result['intent']}<br>
    Source: {result['source']}<br>
    Confidence: {result['verification']['confidence']:.0%}<br>
    Status: {status_icon} {result['verification']['status']}<br>
    """
    
    if 'source_files' in result:
        metadata += f"Files: {', '.join(result['source_files'])}<br>"
    
    if 'matched_question' in result:
        metadata += f"Matched FAQ: {result['matched_question']}<br>"
    
    metadata += """
    </small>
    </div>
    """
    return metadata

def main():
    init_session_state()
    display_sidebar()
    
    st.title("Company Knowledge Assistant")
    st.markdown("Ask me anything about company policies, financials, or operations\!")
    
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if "metadata" in message:
                st.markdown(message["metadata"], unsafe_allow_html=True)
    
    if prompt := st.chat_input("What would you like to know?"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = st.session_state.chatbot.run(prompt)
                answer = result["answer"]
                metadata = format_response_metadata(result)
                
                st.markdown(answer)
                st.markdown(metadata, unsafe_allow_html=True)
                
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "metadata": metadata
                })
    
    with st.expander("View Chat Log"):
        if st.session_state.messages:
            chat_data = []
            for msg in st.session_state.messages:
                chat_data.append({
                    "Role": msg["role"].title(),
                    "Message": msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
                })
            st.dataframe(pd.DataFrame(chat_data), use_container_width=True)
        else:
            st.info("No messages yet. Start chatting\!")

if __name__ == "__main__":
    main()
