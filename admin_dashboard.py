import streamlit as st
import json
import os
import pandas as pd
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="Admin Dashboard - Company Chatbot",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

def load_faqs():
    with open("data/faqs.json", "r") as f:
        return json.load(f)

def load_logs():
    log_entries = []
    try:
        with open("logs/agent_logs.txt", "r") as f:
            for line in f:
                if " < /dev/null | " in line:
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

def main():
    st.sidebar.title("⚙️ Admin Dashboard")
    st.sidebar.markdown("---")
    
    page = st.sidebar.radio(
        "Navigation",
        ["📊 Overview", "📚 Knowledge Base", "📈 Analytics", "🔧 System Health", "⚙️ Settings"]
    )
    
    if page == "📊 Overview":
        st.title("📊 Admin Dashboard Overview")
        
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
            st.subheader("FAQ Distribution by Function")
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
                    go.Bar(
                        x=type_counts.index,
                        y=type_counts.values,
                        marker_color='#0071CE'
                    )
                ])
                fig.update_layout(
                    xaxis_title="File Type",
                    yaxis_title="Count"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No documents uploaded yet")
        
        st.markdown("---")
        st.subheader("Recent Activity")
        if len(logs) > 0:
            recent_logs = logs.tail(10).sort_values("timestamp", ascending=False)
            st.dataframe(recent_logs, use_container_width=True, hide_index=True)
        else:
            st.info("No activity logs yet")
    
    elif page == "📚 Knowledge Base":
        st.title("📚 Knowledge Base Management")
        
        tab1, tab2 = st.tabs(["FAQs", "Documents"])
        
        with tab1:
            st.subheader("FAQ Management")
            
            faqs = load_faqs()
            
            col1, col2 = st.columns([2, 1])
            with col1:
                search = st.text_input("🔍 Search FAQs", placeholder="Search by question or answer...")
            with col2:
                filter_func = st.selectbox("Filter by Function", ["All"] + list(set([f["function"] for f in faqs])))
            
            filtered_faqs = faqs
            if search:
                filtered_faqs = [f for f in filtered_faqs if search.lower() in f["question"].lower() or search.lower() in f["answer"].lower()]
            if filter_func != "All":
                filtered_faqs = [f for f in filtered_faqs if f["function"] == filter_func]
            
            st.markdown(f"**Showing {len(filtered_faqs)} of {len(faqs)} FAQs**")
            
            for i, faq in enumerate(filtered_faqs):
                with st.expander(f"**{faq['function']}** - {faq['question']}", expanded=False):
                    st.markdown(f"**Question:** {faq['question']}")
                    st.markdown(f"**Answer:** {faq['answer']}")
                    st.markdown(f"**Function:** {faq['function']}")
                    
                    col1, col2, col3 = st.columns([1, 1, 3])
                    with col1:
                        if st.button("✏️ Edit", key=f"edit_{i}"):
                            st.info("Edit functionality would go here")
                    with col2:
                        if st.button("🗑️ Delete", key=f"del_{i}"):
                            st.warning("Delete functionality would go here")
            
            st.markdown("---")
            if st.button("➕ Add New FAQ"):
                st.info("Add new FAQ form would appear here")
        
        with tab2:
            st.subheader("Document Management")
            
            docs = get_document_stats()
            
            if docs:
                df_docs = pd.DataFrame(docs)
                st.dataframe(df_docs, use_container_width=True, hide_index=True)
                
                total_size = df_docs['Size (KB)'].sum()
                st.metric("Total Storage", f"{total_size:.2f} KB")
            else:
                st.info("No documents found")
            
            st.markdown("---")
            st.subheader("Upload New Document")
            uploaded_file = st.file_uploader(
                "Choose a file (PDF, HTML, XHTML)",
                type=['pdf', 'html', 'xhtml', 'htm']
            )
            
            if uploaded_file:
                if st.button("Upload Document"):
                    save_path = os.path.join("data/documents", uploaded_file.name)
                    with open(save_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    st.success(f"✅ Uploaded {uploaded_file.name}")
                    st.info("⚠️ Cache will be refreshed on next startup")
                    st.rerun()
    
    elif page == "📈 Analytics":
        st.title("📈 Analytics & Insights")
        
        logs = load_logs()
        
        if len(logs) > 0:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Agent Activity")
                agent_counts = logs['agent'].value_counts()
                fig = px.bar(
                    x=agent_counts.index,
                    y=agent_counts.values,
                    labels={'x': 'Agent', 'y': 'Count'},
                    color=agent_counts.values,
                    color_continuous_scale='Blues'
                )
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.subheader("Activity Over Time")
                if 'timestamp' in logs.columns:
                    logs['date'] = pd.to_datetime(logs['timestamp']).dt.date
                    daily_counts = logs.groupby('date').size()
                    
                    fig = px.line(
                        x=daily_counts.index,
                        y=daily_counts.values,
                        labels={'x': 'Date', 'y': 'Events'},
                        markers=True
                    )
                    fig.update_traces(line_color='#0071CE')
                    st.plotly_chart(fig, use_container_width=True)
            
            st.markdown("---")
            st.subheader("Query Analysis")
            
            queries = logs[logs['message'].str.contains('Query:', na=False)]
            if len(queries) > 0:
                st.metric("Total Queries", len(queries))
                
                intent_faq = len(queries[queries['message'].str.contains('Intent: faq', na=False)])
                intent_doc = len(queries[queries['message'].str.contains('Intent: document', na=False)])
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("FAQ Intent", intent_faq)
                with col2:
                    st.metric("Document Intent", intent_doc)
                
                st.subheader("Recent Queries")
                query_list = []
                for _, row in queries.tail(20).iterrows():
                    msg = row['message']
                    if 'Query:' in msg:
                        query = msg.split('Query:')[1].split('|')[0].strip().strip("'\"")
                        intent = msg.split('Intent:')[1].strip() if 'Intent:' in msg else 'Unknown'
                        query_list.append({"Query": query, "Intent": intent, "Time": row['timestamp']})
                
                if query_list:
                    st.dataframe(pd.DataFrame(query_list), use_container_width=True, hide_index=True)
        else:
            st.info("No analytics data available yet")
    
    elif page == "🔧 System Health":
        st.title("🔧 System Health")
        
        col1, col2, col3 = st.columns(3)
        
        cache = get_cache_stats()
        faqs = load_faqs()
        docs = get_document_stats()
        
        with col1:
            st.metric("Cache Status", cache["status"], "✅ Healthy" if cache["status"] == "Active" else "⚠️ No Cache")
        with col2:
            st.metric("Cache Size", f"{cache['size']:.2f} MB")
        with col3:
            st.metric("Cache Files", cache["files"])
        
        st.markdown("---")
        
        st.subheader("System Configuration")
        
        try:
            with open("config.json", "r") as f:
                config = json.load(f)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Model Configuration**")
                st.code(f"""
Model: {config['openai']['model']}
Embedding Model: {config['openai']['embedding_model']}
                """)
            
            with col2:
                st.markdown("**Thresholds**")
                st.code(f"""
FAQ Similarity: {config['thresholds']['faq_similarity']}
Verification Confidence: {config['thresholds']['verification_confidence']}
Top K Documents: {config['thresholds']['top_k_docs']}
                """)
        except:
            st.error("Could not load configuration")
        
        st.markdown("---")
        st.subheader("Cache Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🔄 Clear Cache", type="secondary"):
                if os.path.exists(".cache"):
                    import shutil
                    shutil.rmtree(".cache")
                    st.success("✅ Cache cleared! Restart to rebuild.")
                else:
                    st.info("No cache to clear")
        
        with col2:
            if st.button("📊 View Cache Details"):
                if os.path.exists(".cache"):
                    cache_files = []
                    for f in os.listdir(".cache"):
                        fpath = os.path.join(".cache", f)
                        cache_files.append({
                            "File": f,
                            "Size (KB)": round(os.path.getsize(fpath) / 1024, 2)
                        })
                    st.dataframe(pd.DataFrame(cache_files), use_container_width=True)
                else:
                    st.info("No cache directory")
    
    elif page == "⚙️ Settings":
        st.title("⚙️ Settings")
        
        st.subheader("Model Configuration")
        
        with open("config.json", "r") as f:
            config = json.load(f)
        
        col1, col2 = st.columns(2)
        
        with col1:
            model = st.selectbox(
                "GPT Model",
                ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo"],
                index=0 if config["openai"]["model"] == "gpt-4o-mini" else 0
            )
            
            embedding_model = st.selectbox(
                "Embedding Model",
                ["text-embedding-3-small", "text-embedding-3-large", "text-embedding-ada-002"],
                index=0 if config["openai"]["embedding_model"] == "text-embedding-3-small" else 0
            )
        
        with col2:
            faq_threshold = st.slider(
                "FAQ Similarity Threshold",
                min_value=0.0,
                max_value=1.0,
                value=config["thresholds"]["faq_similarity"],
                step=0.05
            )
            
            verification_threshold = st.slider(
                "Verification Confidence Threshold",
                min_value=0.0,
                max_value=1.0,
                value=config["thresholds"]["verification_confidence"],
                step=0.05
            )
            
            top_k = st.number_input(
                "Top K Documents",
                min_value=1,
                max_value=10,
                value=config["thresholds"]["top_k_docs"]
            )
        
        if st.button("💾 Save Settings"):
            config["openai"]["model"] = model
            config["openai"]["embedding_model"] = embedding_model
            config["thresholds"]["faq_similarity"] = faq_threshold
            config["thresholds"]["verification_confidence"] = verification_threshold
            config["thresholds"]["top_k_docs"] = top_k
            
            with open("config.json", "w") as f:
                json.dump(config, f, indent=2)
            
            st.success("✅ Settings saved! Restart the app to apply changes.")
        
        st.markdown("---")
        st.subheader("API Configuration")
        
        api_key_status = "✅ Configured" if os.getenv("OPENAI_API_KEY") else "⚠️ Not Set"
        st.info(f"OpenAI API Key: {api_key_status}")
        
        st.markdown("---")
        st.subheader("Export Data")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📥 Export FAQs"):
                faqs = load_faqs()
                st.download_button(
                    "Download FAQs (JSON)",
                    data=json.dumps(faqs, indent=2),
                    file_name="faqs_export.json",
                    mime="application/json"
                )
        
        with col2:
            if st.button("📥 Export Logs"):
                if os.path.exists("logs/agent_logs.txt"):
                    with open("logs/agent_logs.txt", "r") as f:
                        logs_data = f.read()
                    st.download_button(
                        "Download Logs (TXT)",
                        data=logs_data,
                        file_name=f"logs_export_{datetime.now().strftime('%Y%m%d')}.txt",
                        mime="text/plain"
                    )
        
        with col3:
            if st.button("📥 Export Config"):
                with open("config.json", "r") as f:
                    config_data = f.read()
                st.download_button(
                    "Download Config (JSON)",
                    data=config_data,
                    file_name="config_export.json",
                    mime="application/json"
                )

if __name__ == "__main__":
    main()
