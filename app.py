import streamlit as st
from main import ChatbotOrchestrator
import json
import os
import pandas as pd
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
from agents.query_analysis_agent import QueryAnalysisAgent
from agents.candidate_generation_agent import CandidateGenerationAgent
from agents.faq_validation_agent import FAQValidationAgent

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
        ["📊 Overview", "📚 Knowledge Base", "📈 Analytics", "🔧 System Health", "⚙️ Settings", "📝 FAQ Generator"]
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
    
    elif page == "📝 FAQ Generator":
        faq_generator_page()

def load_pending_faqs():
    try:
        with open("data/pending_faqs.json", "r") as f:
            return json.load(f)
    except:
        return []

def save_pending_faqs(pending):
    with open("data/pending_faqs.json", "w") as f:
        json.dump(pending, f, indent=2)

def save_faq_to_production(faq_data):
    faqs = load_faqs()
    new_faq = {
        "function": faq_data["function"],
        "question": faq_data["question"],
        "answer": faq_data["answer"]
    }
    faqs.append(new_faq)
    
    with open("data/faqs.json", "w") as f:
        json.dump(faqs, f, indent=2)

def faq_generator_page():
    st.title("📝 FAQ Generator")
    st.markdown("Generate FAQ candidates from query analytics and documents with human-in-the-loop validation")
    
    if "generation_status" not in st.session_state:
        st.session_state.generation_status = None
    if "analysis_results" not in st.session_state:
        st.session_state.analysis_results = None
    
    st.markdown("---")
    st.subheader("🎛️ Generation Control Panel")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔍 Analyze Queries", type="primary", use_container_width=True):
            with st.spinner("Analyzing query logs..."):
                try:
                    agent = QueryAnalysisAgent()
                    results = agent.analyze_logs()
                    st.session_state.analysis_results = results
                    st.session_state.generation_status = f"✅ Found {results['metrics']['faq_gaps']} gap queries"
                    st.success(f"Analysis complete! Found {results['metrics']['faq_gaps']} potential FAQ gaps")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with col2:
        if st.button("✨ Generate Candidates", type="primary", use_container_width=True):
            if st.session_state.analysis_results is None:
                st.warning("Please run query analysis first!")
            else:
                with st.spinner("Generating FAQ candidates..."):
                    try:
                        chatbot = st.session_state.get("chatbot")
                        if not chatbot:
                            chatbot = load_chatbot()
                        
                        gen_agent = CandidateGenerationAgent()
                        gap_queries = st.session_state.analysis_results["gap_queries"]
                        candidates = gen_agent.generate_from_gaps(gap_queries, chatbot.doc_agent)
                        
                        existing_pending = load_pending_faqs()
                        existing_pending.extend(candidates)
                        save_pending_faqs(existing_pending)
                        
                        st.session_state.generation_status = f"✅ Generated {len(candidates)} candidates"
                        st.success(f"Generated {len(candidates)} candidates!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
    
    with col3:
        if st.button("✅ Validate Candidates", type="primary", use_container_width=True):
            pending = load_pending_faqs()
            if not pending:
                st.warning("No pending candidates to validate!")
            else:
                with st.spinner("Validating candidates..."):
                    try:
                        val_agent = FAQValidationAgent()
                        results = val_agent.validate_batch(pending)
                        
                        save_pending_faqs(results["validated_candidates"])
                        
                        st.session_state.generation_status = f"✅ Validated: {results['summary']['approved_for_review']} approved, {results['summary']['auto_rejected']} rejected"
                        st.success(f"Validation complete! {results['summary']['approved_for_review']} candidates ready for review")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
    
    if st.session_state.generation_status:
        st.info(st.session_state.generation_status)
    
    st.markdown("---")
    st.subheader("📄 Document-Driven Generation")
    st.markdown("Select documents and provide a custom prompt to generate targeted FAQs")
    
    docs = get_document_stats()
    
    if docs:
        doc_col1, doc_col2 = st.columns([1, 1])
        
        with doc_col1:
            available_docs = [d["Filename"] for d in docs]
            selected_docs = st.multiselect(
                "Select Documents",
                available_docs,
                help="Choose one or more documents to analyze"
            )
        
        with doc_col2:
            user_profile = st.text_input(
                "User Profile",
                placeholder="e.g., New employee, Manager, Finance team member",
                help="Who would be asking these questions?"
            )
        
        custom_prompt = st.text_area(
            "Custom Prompt (optional)",
            placeholder="e.g., Focus on information related to remote work policies and equipment requests",
            help="Provide specific guidance on what topics or information to extract",
            height=80
        )
        
        target_function = st.selectbox(
            "Target Function Category",
            ["Auto-detect", "HR", "Finance", "IT", "Legal", "General"]
        )
        
        num_faqs = st.slider("Number of FAQs to generate", 1, 10, 3)
        
        if st.button("🎯 Generate from Documents", type="primary", use_container_width=True):
            if not selected_docs:
                st.warning("Please select at least one document!")
            else:
                with st.spinner(f"Analyzing {len(selected_docs)} document(s) and generating FAQs..."):
                    try:
                        chatbot = st.session_state.get("chatbot")
                        if not chatbot:
                            chatbot = load_chatbot()
                        
                        doc_chunks = []
                        for doc_name in selected_docs:
                            matching_chunks = [c for c in chatbot.doc_agent.chunks if c["source"] == doc_name]
                            doc_chunks.extend(matching_chunks)
                        
                        if not doc_chunks:
                            st.error("No content found in selected documents")
                        else:
                            combined_text = "\n\n".join([c["text"] for c in doc_chunks[:20]])
                            
                            system_prompt = f"""You are an FAQ generator for a company knowledge base.

Generate {num_faqs} high-quality FAQ question-answer pairs from the provided document content.

Requirements:
- Questions: Natural, clear, actionable (start with How/What/When/Where/Can)
- Answers: Concise (1-3 sentences), specific, actionable
- {f"Target audience: {user_profile}" if user_profile else "General employee audience"}
- {f"Focus: {custom_prompt}" if custom_prompt else "Cover the most important information"}
- Function category: {target_function if target_function != "Auto-detect" else "Auto-determine"}

Output JSON array format:
[
  {{
    "question": "How do I...",
    "answer": "To... you should...",
    "confidence": 0.85,
    "category": "HR/Finance/IT/Legal/General"
  }}
]"""
                            
                            from openai import OpenAI
                            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
                            
                            response = client.chat.completions.create(
                                model="gpt-4o-mini",
                                messages=[
                                    {"role": "system", "content": system_prompt},
                                    {"role": "user", "content": f"Document content:\n{combined_text}"}
                                ],
                                temperature=0.4,
                                max_tokens=1000
                            )
                            
                            result_text = response.choices[0].message.content.strip()
                            
                            if result_text.startswith("```json"):
                                result_text = result_text.split("```json")[1].split("```")[0].strip()
                            elif result_text.startswith("```"):
                                result_text = result_text.split("```")[1].split("```")[0].strip()
                            
                            faqs_generated = json.loads(result_text)
                            
                            import uuid
                            candidates = []
                            for faq in faqs_generated:
                                candidate = {
                                    "id": f"cand_{uuid.uuid4().hex[:8]}",
                                    "question": faq["question"],
                                    "answer": faq["answer"],
                                    "confidence_score": faq.get("confidence", 0.8),
                                    "source_documents": selected_docs,
                                    "suggested_function": faq.get("category", target_function) if target_function != "Auto-detect" else faq.get("category", "General"),
                                    "generation_method": "document_driven_custom",
                                    "source_query": None,
                                    "query_frequency": 0,
                                    "user_profile": user_profile or "General",
                                    "custom_prompt": custom_prompt or "",
                                    "created_at": datetime.now().isoformat()
                                }
                                candidates.append(candidate)
                            
                            existing_pending = load_pending_faqs()
                            existing_pending.extend(candidates)
                            save_pending_faqs(existing_pending)
                            
                            st.success(f"✅ Generated {len(candidates)} FAQs from documents!")
                            st.session_state.generation_status = f"✅ Generated {len(candidates)} FAQs from selected documents"
                            st.rerun()
                    
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
    else:
        st.info("No documents available. Upload documents in the Knowledge Base section.")
    
    st.markdown("---")
    
    if st.session_state.analysis_results:
        st.subheader("📊 Query Analysis Results")
        metrics = st.session_state.analysis_results["metrics"]
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Queries", metrics["total_queries"])
        with col2:
            st.metric("Unique Queries", metrics["unique_queries"])
        with col3:
            st.metric("FAQ Gaps", metrics["faq_gaps"])
        with col4:
            st.metric("FAQ Fallbacks", metrics.get("faq_fallbacks", 0))
        
        if metrics.get("by_function"):
            st.markdown("**Gaps by Function:**")
            gap_df = pd.DataFrame([
                {"Function": k, "Gap Count": v} 
                for k, v in metrics["by_function"].items()
            ])
            st.dataframe(gap_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.subheader("📋 Review Queue")
    
    pending = load_pending_faqs()
    
    if not pending:
        st.info("No candidates in review queue. Generate some candidates to get started!")
        return
    
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    
    with filter_col1:
        functions = list(set([c.get("suggested_function", "General") for c in pending]))
        filter_function = st.selectbox("Filter by Function", ["All"] + functions)
    
    with filter_col2:
        sort_by = st.selectbox("Sort by", ["Priority", "Confidence", "Frequency", "Recent"])
    
    with filter_col3:
        st.metric("Pending Review", len(pending))
    
    filtered_pending = pending
    if filter_function != "All":
        filtered_pending = [c for c in filtered_pending if c.get("suggested_function") == filter_function]
    
    if sort_by == "Priority":
        filtered_pending.sort(key=lambda x: x.get("priority_score", 0), reverse=True)
    elif sort_by == "Confidence":
        filtered_pending.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    elif sort_by == "Frequency":
        filtered_pending.sort(key=lambda x: x.get("query_frequency", 0), reverse=True)
    elif sort_by == "Recent":
        filtered_pending.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    st.markdown(f"**Showing {len(filtered_pending)} of {len(pending)} candidates**")
    
    for i, candidate in enumerate(filtered_pending):
        with st.expander(
            f"{'⭐' * min(int(candidate.get('priority_score', 0)), 5)} **{candidate.get('suggested_function', 'General')}** - {candidate['question'][:80]}...",
            expanded=i == 0
        ):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                edited_question = st.text_input(
                    "Question",
                    value=candidate["question"],
                    key=f"q_{candidate['id']}"
                )
                
                edited_answer = st.text_area(
                    "Answer",
                    value=candidate["answer"],
                    height=100,
                    key=f"a_{candidate['id']}"
                )
                
                edited_function = st.selectbox(
                    "Function",
                    ["HR", "Finance", "IT", "Legal", "General"],
                    index=["HR", "Finance", "IT", "Legal", "General"].index(candidate.get("suggested_function", "General")),
                    key=f"f_{candidate['id']}"
                )
            
            with col2:
                st.markdown("**Metadata:**")
                st.markdown(f"- **Method:** {candidate.get('generation_method', 'N/A')}")
                st.markdown(f"- **Confidence:** {candidate.get('confidence_score', 0):.0%}")
                st.markdown(f"- **Priority:** {candidate.get('priority_score', 0):.1f}/10")
                st.markdown(f"- **Frequency:** {candidate.get('query_frequency', 0)} queries")
                
                if candidate.get("source_query"):
                    st.markdown(f"- **Source Query:** _{candidate['source_query']}_")
                
                if candidate.get("user_profile"):
                    st.markdown(f"- **User Profile:** {candidate['user_profile']}")
                
                if candidate.get("custom_prompt"):
                    st.markdown(f"- **Custom Prompt:** _{candidate['custom_prompt']}_")
                
                if candidate.get("source_documents"):
                    st.markdown(f"- **Sources:** {', '.join(candidate['source_documents'][:2])}")
                
                quality_score = candidate.get("quality_score", 0)
                if quality_score:
                    st.markdown(f"- **Quality:** {quality_score:.0%}")
                
                if candidate.get("validation_notes"):
                    with st.expander("Validation Notes"):
                        for note in candidate["validation_notes"]:
                            st.markdown(f"- {note}")
            
            st.markdown("---")
            
            btn_col1, btn_col2, btn_col3, btn_col4 = st.columns(4)
            
            with btn_col1:
                if st.button("✅ Approve", key=f"approve_{candidate['id']}", use_container_width=True):
                    try:
                        save_faq_to_production({
                            "question": edited_question,
                            "answer": edited_answer,
                            "function": edited_function
                        })
                        
                        pending = [c for c in pending if c["id"] != candidate["id"]]
                        save_pending_faqs(pending)
                        
                        st.success(f"✅ Approved and added to FAQs!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
            
            with btn_col2:
                if st.button("❌ Reject", key=f"reject_{candidate['id']}", use_container_width=True):
                    pending = [c for c in pending if c["id"] != candidate["id"]]
                    save_pending_faqs(pending)
                    st.warning("Rejected and removed from queue")
                    st.rerun()
            
            with btn_col3:
                if st.button("⏭️ Skip", key=f"skip_{candidate['id']}", use_container_width=True):
                    st.info("Skipped")
            
            with btn_col4:
                pass
    
    st.markdown("---")
    st.subheader("📊 Generation Metrics")
    
    faqs = load_faqs()
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Current FAQs", len(faqs))
    with col2:
        st.metric("Candidates Pending", len(pending))
    with col3:
        improvement = len(pending) / max(len(faqs), 1) * 100
        st.metric("Potential Improvement", f"+{improvement:.0f}%")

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
