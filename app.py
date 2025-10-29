import streamlit as st
from main import ChatbotOrchestrator
import json
import os
import pandas as pd
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="Company Chatbot",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

@st.cache_resource
def load_chatbot():
    return ChatbotOrchestrator()

def load_faqs():
    with open("data/faqs.json", "r") as f:
        return json.load(f)

def load_logs():
    log_entries = []
    try:
        with open("logs/agent_logs.txt", "r") as f:
            for line in f:
                if "|" in line:
                    parts = line.strip().split("|")
                    if len(parts) >= 3:
                        log_entries.append({
                            "timestamp": parts[0].strip(),
                            "agent": parts[1].strip(),
                            "message": parts[2].strip()
                        })
    except:
        pass
    return pd.DataFrame(log_entries)

def get_cache_stats():
    cache_dir = ".cache"
    if not os.path.exists(cache_dir):
        return {"status": "No cache", "size": 0, "files": 0}
    
    total_size = 0
    file_count = 0
    for f in os.listdir(cache_dir):
        file_path = os.path.join(cache_dir, f)
        if os.path.isfile(file_path):
            total_size += os.path.getsize(file_path)
            file_count += 1
    
    return {
        "status": "Active",
        "size": total_size / (1024 * 1024),
        "files": file_count
    }

def get_document_stats():
    docs_path = "data/documents"
    if not os.path.exists(docs_path):
        return []
    
    docs = []
    for filename in os.listdir(docs_path):
        if filename.startswith('.'):
            continue
        file_path = os.path.join(docs_path, filename)
        if os.path.isfile(file_path):
            size = os.path.getsize(file_path) / 1024
            ext = os.path.splitext(filename)[1]
            docs.append({
                "Filename": filename,
                "Type": ext,
                "Size (KB)": round(size, 2),
                "Modified": datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M")
            })
    return docs

def init_session_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "chatbot" not in st.session_state:
        with st.spinner("Initializing chatbot..."):
            st.session_state.chatbot = load_chatbot()

def chat_mode():
    st.title("💬 Company Chatbot")
    st.markdown("Ask me anything about company policies, procedures, and information!")
    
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
                
                status_icon = "✅" if result['verification']['status'] == 'PASSED' else "⚠️"
                metadata = f"""
                <div style='background-color: #f0f2f6; padding: 10px; border-radius: 5px; margin-top: 10px;'>
                <small>
                <b>Metadata:</b><br>
                Intent: {result['intent']}<br>
                Source: {result['source']}<br>
                Confidence: {result['verification']['confidence']:.0%}<br>
                Status: {status_icon} {result['verification']['status']}<br>
                </small>
                </div>
                """
                
                st.markdown(answer)
                st.markdown(metadata, unsafe_allow_html=True)
                
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "metadata": metadata
                })

def admin_mode():
    page = st.sidebar.selectbox(
        "Admin Section",
        ["📊 Overview", "📚 Knowledge Base", "📈 Analytics", "🔧 System Health", "⚙️ Settings"]
    )
    
    if page == "📊 Overview":
        st.title("📊 Dashboard Overview")
        
        col1, col2, col3, col4 = st.columns(4)
        
        faqs = load_faqs()
        docs = get_document_stats()
        cache = get_cache_stats()
        logs = load_logs()
        
        with col1:
            st.metric("Total FAQs", len(faqs))
        with col2:
            st.metric("Documents", len(docs))
        with col3:
            st.metric("Cache Status", cache["status"])
        with col4:
            st.metric("Log Entries", len(logs))
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("FAQ Distribution")
            faq_counts = {}
            for faq in faqs:
                func = faq["function"]
                faq_counts[func] = faq_counts.get(func, 0) + 1
            
            fig = px.pie(
                values=list(faq_counts.values()),
                names=list(faq_counts.keys()),
                color_discrete_sequence=px.colors.sequential.Blues_r
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Document Types")
            if docs:
                df_docs = pd.DataFrame(docs)
                type_counts = df_docs['Type'].value_counts()
                
                fig = go.Figure(data=[
                    go.Bar(x=type_counts.index, y=type_counts.values, marker_color='#0071CE')
                ])
                fig.update_layout(xaxis_title="File Type", yaxis_title="Count")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No documents")
        
        st.markdown("---")
        st.subheader("Recent Activity")
        if len(logs) > 0:
            recent_logs = logs.tail(10).sort_values("timestamp", ascending=False)
            st.dataframe(recent_logs, use_container_width=True, hide_index=True)
    
    elif page == "📚 Knowledge Base":
        st.title("📚 Knowledge Base")
        
        tab1, tab2 = st.tabs(["FAQs", "Documents"])
        
        with tab1:
            faqs = load_faqs()
            search = st.text_input("🔍 Search FAQs")
            filter_func = st.selectbox("Filter", ["All"] + list(set([f["function"] for f in faqs])))
            
            filtered = faqs
            if search:
                filtered = [f for f in filtered if search.lower() in f["question"].lower() or search.lower() in f["answer"].lower()]
            if filter_func != "All":
                filtered = [f for f in filtered if f["function"] == filter_func]
            
            st.markdown(f"**{len(filtered)} of {len(faqs)} FAQs**")
            
            for faq in filtered:
                with st.expander(f"**{faq['function']}** - {faq['question']}"):
                    st.markdown(f"**Q:** {faq['question']}")
                    st.markdown(f"**A:** {faq['answer']}")
        
        with tab2:
            docs = get_document_stats()
            if docs:
                st.dataframe(pd.DataFrame(docs), use_container_width=True, hide_index=True)
            else:
                st.info("No documents")
    
    elif page == "📈 Analytics":
        st.title("📈 Analytics")
        
        logs = load_logs()
        
        if len(logs) > 0:
            queries = logs[logs['message'].str.contains('Query:', na=False)]
            st.metric("Total Queries", len(queries))
            
            intent_faq = len(queries[queries['message'].str.contains('Intent: faq', na=False)])
            intent_doc = len(queries[queries['message'].str.contains('Intent: document', na=False)])
            
            col1, col2 = st.columns(2)
            with col1:
                st.metric("FAQ Intent", intent_faq)
            with col2:
                st.metric("Document Intent", intent_doc)
        else:
            st.info("No analytics data")
    
    elif page == "🔧 System Health":
        st.title("🔧 System Health")
        
        cache = get_cache_stats()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Cache Status", cache["status"])
        with col2:
            st.metric("Cache Size", f"{cache['size']:.2f} MB")
        with col3:
            st.metric("Cache Files", cache["files"])
        
        st.markdown("---")
        
        with open("config.json", "r") as f:
            config = json.load(f)
        
        st.subheader("Configuration")
        st.json(config)
        
        if st.button("🔄 Clear Cache"):
            if os.path.exists(".cache"):
                import shutil
                shutil.rmtree(".cache")
                st.success("✅ Cache cleared! Restart to rebuild.")
    
    elif page == "⚙️ Settings":
        st.title("⚙️ Settings")
        
        with open("config.json", "r") as f:
            config = json.load(f)
        
        model = st.selectbox("GPT Model", ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo"], index=0)
        faq_threshold = st.slider("FAQ Threshold", 0.0, 1.0, config["thresholds"]["faq_similarity"], 0.05)
        top_k = st.number_input("Top K Documents", 1, 10, config["thresholds"]["top_k_docs"])
        
        if st.button("💾 Save Settings"):
            config["openai"]["model"] = model
            config["thresholds"]["faq_similarity"] = faq_threshold
            config["thresholds"]["top_k_docs"] = top_k
            
            with open("config.json", "w") as f:
                json.dump(config, f, indent=2)
            
            st.success("✅ Settings saved!")

def main():
    init_session_state()
    
    mode = st.sidebar.radio("Mode", ["💬 Chat", "⚙️ Admin"], index=0)
    
    if mode == "💬 Chat":
        faqs = load_faqs()
        
        with st.sidebar:
            st.markdown("---")
            st.subheader("Stats")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("FAQs", len(faqs))
            with col2:
                st.metric("Chats", len(st.session_state.messages) // 2)
            
            if st.button("Clear Chat"):
                st.session_state.messages = []
                st.rerun()
        
        chat_mode()
    else:
        admin_mode()

if __name__ == "__main__":
    main()
