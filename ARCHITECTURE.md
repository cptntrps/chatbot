# Architecture Documentation

## Table of Contents
- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Agent System](#agent-system)
- [Data Flow](#data-flow)
- [Storage Architecture](#storage-architecture)
- [Caching System](#caching-system)
- [FAQ Generation System](#faq-generation-system)
- [Design Decisions](#design-decisions)

## Overview

The Multi-Agent Company Chatbot is built on a modular multi-agent architecture where specialized AI agents collaborate to answer user questions. The system combines structured knowledge (FAQs) with unstructured document retrieval (PDFs, HTML) to provide accurate, contextual answers.

### Core Principles

1. **Separation of Concerns**: Each agent has a single, well-defined responsibility
2. **Modularity**: Agents can be updated independently without affecting others
3. **Observability**: Comprehensive logging at each stage for debugging and analytics
4. **Performance**: Persistent caching to minimize API calls and improve startup time
5. **Quality Control**: Multi-stage verification and confidence scoring

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface Layer                      │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────┐│
│  │  Streamlit UI    │  │   FastAPI REST   │  │   CLI Mode     ││
│  │   (app.py)       │  │     (main.py)    │  │  (main.py)     ││
│  └──────────────────┘  └──────────────────┘  └────────────────┘│
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│                   Orchestration Layer                             │
│                   ChatbotOrchestrator                             │
│              (main.py, lines 19-63)                              │
│                                                                   │
│  - Coordinates agent execution flow                              │
│  - Manages agent lifecycle                                        │
│  - Aggregates results and handles fallbacks                      │
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│                        Agent Layer                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ IntentAgent  │→ │  FAQAgent    │→ │AnswerSynthesisAgent │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│         │                                      ▲                 │
│         │          ┌──────────────────────┐   │                 │
│         └─────────→│DocumentRetrievalAgent│───┘                 │
│                    └──────────────────────┘                      │
│                                                                   │
│                    ┌──────────────────────┐                      │
│                    │VerificationAgent     │                      │
│                    └──────────────────────┘                      │
│                                                                   │
│  FAQ Generation Pipeline (Admin Only):                          │
│  ┌──────────────────┐  ┌─────────────────────┐  ┌─────────────┐│
│  │QueryAnalysisAgent│→ │CandidateGenerationA.│→ │FAQValidation││
│  │                  │  │                     │  │Agent        ││
│  └──────────────────┘  └─────────────────────┘  └─────────────┘│
└────────────────────────────┬─────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────┐
│                     Data & Storage Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  FAQs JSON   │  │  Documents   │  │  FAISS Vector Index  │  │
│  │ data/faqs.json│ │ data/documents│ │ .cache/faiss_index  │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │ Agent Logs   │  │ Pending FAQs │  │   Config JSON        │  │
│  │logs/agent_..  │  │data/pending..│  │  config.json         │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└───────────────────────────────────────────────────────────────────┘

External Dependencies:
┌────────────────────────────────────────────────┐
│  OpenAI API                                    │
│  - GPT-4o-mini (text generation)              │
│  - text-embedding-3-small (embeddings)        │
└────────────────────────────────────────────────┘
```

## Agent System

### 1. IntentAgent
**File**: `agents/intent_agent.py`

**Purpose**: Classifies user queries to determine the optimal resolution path.

**Logic**:
- **Primary classifier**: Keyword-based heuristics for common FAQ patterns
- **Fallback**: GPT-4o-mini classification for ambiguous queries
- **Output**: `"faq"` or `"document"`

**Decision Criteria**:
- Short queries (<20 words) with FAQ keywords → `faq`
- Complex, detailed queries → `document`
- Fallback behavior on errors → `document`

**Code Location**: `agents/intent_agent.py:29-63`

### 2. FAQAgent
**File**: `agents/faq_agent.py`

**Purpose**: Matches user queries to pre-defined FAQ answers using semantic search.

**Technology**:
- **Embeddings**: OpenAI `text-embedding-3-small`
- **Similarity**: Cosine similarity on embedded vectors
- **Threshold**: 0.85 (configurable in `config.json`)

**Process**:
1. Embed user query
2. Compute cosine similarity with all FAQ question embeddings
3. Return best match if similarity ≥ threshold
4. Return `None` if no match found → triggers document fallback

**Performance**: O(n) where n = number of FAQs (acceptable for <1000 FAQs)

**Code Location**: `agents/faq_agent.py:50-79`

### 3. DocumentRetrievalAgent
**File**: `agents/document_retrieval_agent.py`

**Purpose**: Retrieves relevant text chunks from company documents using vector search.

**Technology Stack**:
- **Vector Database**: FAISS (Facebook AI Similarity Search)
- **Embeddings**: OpenAI `text-embedding-3-small`
- **Indexing**: IndexFlatL2 (exhaustive L2 distance search)

**Document Processing Pipeline**:
```
Document → Text Extraction → Chunking → Embedding → FAISS Index
```

**Supported Formats**:
- PDF (PyPDF2)
- HTML/XHTML (regex-based cleaning)

**Chunking Strategy**:
- **Size**: 500 words per chunk
- **Overlap**: 50 words (prevents context loss at boundaries)

**Caching**:
- Persistent cache in `.cache/` directory
- MD5 hash verification for cache invalidation
- 30-40x speedup on subsequent runs

**Code Location**: `agents/document_retrieval_agent.py:215-240`

### 4. AnswerSynthesisAgent
**File**: `agents/answer_synthesis_agent.py`

**Purpose**: Generates natural language answers from FAQ or document sources.

**Modes**:
1. **FAQ Mode**: Direct answer retrieval with minimal modification
2. **Document Mode**: GPT-4o-mini synthesizes answer from multiple chunks

**Prompt Engineering**:
- System prompt emphasizes accuracy and conciseness
- Context window: Top-K document chunks (default: 3)
- Temperature: 0.3 (balanced creativity and consistency)

**Code Location**: `agents/answer_synthesis_agent.py`

### 5. VerificationAgent
**File**: `agents/verification_agent.py`

**Purpose**: Quality control through multi-factor verification.

**Verification Checks**:
1. **Relevance**: Does answer address the query?
2. **Completeness**: Is answer sufficiently detailed?
3. **Accuracy**: Is information factually grounded in source?
4. **Clarity**: Is answer easy to understand?

**Confidence Scoring**:
- Range: 0.0 to 1.0
- Threshold: 0.7 (configurable)
- Status: `PASSED` or `WARNING`

**Output Schema**:
```json
{
  "confidence": 0.85,
  "status": "PASSED",
  "reasoning": "Answer directly addresses query with specific details."
}
```

**Code Location**: `agents/verification_agent.py`

### 6. QueryAnalysisAgent
**File**: `agents/query_analysis_agent.py`

**Purpose**: Analyzes query logs to identify FAQ coverage gaps.

**Gap Detection Criteria**:
1. **High Frequency**: Query appears ≥3 times (configurable)
2. **FAQ Intent Miss**: Classified as "faq" but no match found
3. **Low Confidence**: Average confidence <0.85

**Analysis Window**: 30 days (configurable)

**Output**:
- Gap queries ranked by frequency and confidence
- Suggested function categorization (HR, Finance, IT, Legal, General)
- Metrics: total queries, unique queries, FAQ gaps by function

**Code Location**: `agents/query_analysis_agent.py:119-200`

### 7. CandidateGenerationAgent
**File**: `agents/candidate_generation_agent.py`

**Purpose**: Generates FAQ candidates from gap queries and documents.

**Generation Modes**:
1. **Query-Driven**: Generate FAQ from repeated user queries
2. **Document-Driven**: Extract FAQs from specific documents with custom prompts

**Document-Driven Features**:
- **User Profiles**: Target specific audiences (e.g., "New employee")
- **Custom Prompts**: Focus areas (e.g., "Remote work policies")
- **Function Targeting**: Generate for specific departments

**GPT-4 Prompting**:
- Structured output format enforced
- Context-aware generation from document chunks
- Maintains company tone and style

**Code Location**: `agents/candidate_generation_agent.py`

### 8. FAQValidationAgent
**File**: `agents/faq_validation_agent.py`

**Purpose**: Pre-filters FAQ candidates before human review.

**Validation Checks**:
1. **Quality Scoring**: Clarity, completeness, relevance (0-100)
2. **Duplicate Detection**: Semantic similarity with existing FAQs
3. **Answer Verification**: Ensures answer is grounded in source

**Thresholds**:
- **Auto-reject**: Quality score <60%
- **Duplicate threshold**: Similarity >0.90 with existing FAQ

**Output**:
```json
{
  "valid": true,
  "quality_score": 85,
  "duplicate": false,
  "validation_details": {...}
}
```

**Code Location**: `agents/faq_validation_agent.py`

## Data Flow

### Standard Query Flow

```
1. User Query
   ↓
2. IntentAgent.classify_intent(query)
   ├─→ "faq"
   │   ↓
   │   FAQAgent.find_answer(query)
   │   ├─→ Match found
   │   │   ↓
   │   │   AnswerSynthesisAgent.synthesize_from_faq(...)
   │   └─→ No match
   │       ↓
   │       DocumentRetrievalAgent.retrieve(query)
   │       ↓
   │       AnswerSynthesisAgent.synthesize_from_documents(...)
   └─→ "document"
       ↓
       DocumentRetrievalAgent.retrieve(query)
       ↓
       AnswerSynthesisAgent.synthesize_from_documents(...)

3. VerificationAgent.verify(query, answer, context)
   ↓
4. Final Response {
     query, answer, intent, source,
     verification: {confidence, status, reasoning}
   }
```

### FAQ Generation Flow

```
1. Admin triggers FAQ generation
   ↓
2. QueryAnalysisAgent.analyze_logs()
   ├─→ Parse logs (30 days)
   ├─→ Identify high-frequency queries
   ├─→ Detect FAQ intent misses
   └─→ Find low-confidence queries
   ↓
3. CandidateGenerationAgent.generate_from_queries(gap_queries)
   OR
   CandidateGenerationAgent.generate_from_documents(documents, prompt)
   ↓
4. For each candidate:
   FAQValidationAgent.validate(candidate)
   ├─→ Quality score check
   ├─→ Duplicate detection
   └─→ Answer verification
   ↓
5. Store candidates in data/pending_faqs.json
   ↓
6. Human-in-the-Loop Review (Streamlit UI)
   ├─→ Approve → Move to data/faqs.json
   ├─→ Edit → Modify and approve
   └─→ Reject → Discard
```

## Storage Architecture

### File Structure

```
chatbot_project/
├── agents/                      # Agent modules
│   ├── __init__.py
│   ├── intent_agent.py         # Intent classification
│   ├── faq_agent.py            # FAQ matching
│   ├── document_retrieval_agent.py  # Document search
│   ├── answer_synthesis_agent.py    # Answer generation
│   ├── verification_agent.py        # Quality control
│   ├── query_analysis_agent.py      # Log analysis
│   ├── candidate_generation_agent.py # FAQ generation
│   └── faq_validation_agent.py      # Candidate validation
│
├── data/
│   ├── faqs.json               # Production FAQs
│   ├── pending_faqs.json       # Candidates awaiting review
│   └── documents/              # Company documents
│       ├── *.pdf
│       ├── *.html
│       └── *.xhtml
│
├── logs/
│   ├── agent_logs.txt          # Main agent activity log
│   └── faq_generation.txt      # FAQ generation logs
│
├── .cache/                     # Persistent embeddings cache
│   ├── faiss_index.bin         # FAISS vector index
│   ├── chunks.pkl              # Document chunks metadata
│   └── doc_hash.txt            # MD5 hash for invalidation
│
├── .streamlit/                 # Streamlit configuration
│   └── config.toml
│
├── app.py                      # Streamlit UI (chat + admin)
├── main.py                     # FastAPI backend + CLI
├── admin_dashboard.py          # Admin UI components
├── config.json                 # System configuration
├── requirements.txt            # Python dependencies
└── .env                        # API keys (gitignored)
```

### Data Models

#### FAQ Schema (`data/faqs.json`)
```json
{
  "function": "HR | Finance | IT | Legal | General",
  "question": "User-facing question",
  "answer": "Detailed answer with actionable information"
}
```

#### Pending FAQ Schema (`data/pending_faqs.json`)
```json
{
  "function": "Department",
  "question": "Generated question",
  "answer": "Generated answer",
  "metadata": {
    "generated_from": "query | document",
    "source_query": "Original user query (if applicable)",
    "source_document": "Document filename (if applicable)",
    "confidence_score": 0.85,
    "generation_timestamp": "2025-11-10T12:34:56",
    "validation_score": 87,
    "duplicate_check": false
  }
}
```

#### Configuration Schema (`config.json`)
```json
{
  "openai": {
    "api_key": "sk-... (or use .env)",
    "model": "gpt-4o-mini",
    "embedding_model": "text-embedding-3-small"
  },
  "thresholds": {
    "faq_similarity": 0.85,        // Minimum cosine similarity for FAQ match
    "verification_confidence": 0.7, // Minimum confidence for PASSED status
    "top_k_docs": 3                // Number of document chunks to retrieve
  },
  "faq_generation": {
    "min_query_frequency": 3,      // Minimum query count to trigger FAQ candidate
    "analysis_window_days": 30,     // Log analysis lookback period
    "max_candidates_per_run": 20,   // Limit candidates per generation
    "min_confidence_threshold": 0.75,
    "duplicate_similarity_threshold": 0.90,
    "auto_reject_below_score": 0.60
  },
  "paths": {
    "faqs": "data/faqs.json",
    "documents": "data/documents",
    "logs": "logs/agent_logs.txt",
    "pending_faqs": "data/pending_faqs.json",
    "generation_logs": "logs/faq_generation.txt"
  }
}
```

## Caching System

### Purpose
Eliminate redundant OpenAI API calls for document embeddings, reducing startup time from ~2-3 minutes to ~3-5 seconds (30-40x speedup).

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ DocumentRetrievalAgent Initialization                        │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
         ┌─────────────────────┐
         │ Compute doc_hash    │  (MD5 of all files in data/documents/)
         │ (all documents)     │
         └──────────┬──────────┘
                    │
                    ▼
         ┌─────────────────────────┐
         │ Cache exists?           │
         │ .cache/faiss_index.bin  │
         │ .cache/chunks.pkl       │
         │ .cache/doc_hash.txt     │
         └────┬─────────────┬──────┘
              │ Yes         │ No
              ▼             ▼
     ┌────────────────┐  ┌──────────────────────┐
     │ Hash matches?  │  │ Process documents    │
     └────┬──────┬────┘  │ - Extract text       │
          │ Yes  │ No    │ - Chunk text         │
          │      │       │ - Generate embeddings│
          │      │       │ - Build FAISS index  │
          │      │       └──────────┬───────────┘
          │      │                  │
          │      │                  ▼
          │      │       ┌──────────────────────┐
          │      └──────→│ Save to cache        │
          │              │ - faiss_index.bin    │
          │              │ - chunks.pkl         │
          │              │ - doc_hash.txt       │
          │              └──────────────────────┘
          │
          ▼
┌──────────────────────┐
│ Load from cache      │
│ - Read FAISS index   │
│ - Load chunks pickle │
│ - Skip API calls     │
└──────────────────────┘
```

### Cache Invalidation

**Triggers**:
1. New document added to `data/documents/`
2. Existing document modified
3. Document deleted
4. Manual cache clear (Admin UI or `rm -rf .cache/`)

**Detection Method**:
- Compute MD5 hash of all document file contents
- Compare with stored hash in `.cache/doc_hash.txt`
- Mismatch → Invalidate cache and rebuild

**Code Location**: `agents/document_retrieval_agent.py:52-91`

## FAQ Generation System

### 3-Agent Pipeline

```
┌──────────────────────────────────────────────────────────────┐
│ 1. QueryAnalysisAgent                                        │
│    - Parse agent logs (30-day window)                        │
│    - Identify gap queries:                                   │
│      • High frequency (≥3 occurrences)                       │
│      • FAQ intent but no match                               │
│      • Low confidence (<0.85)                                │
│    - Suggest function categorization                         │
│    - Rank by (frequency, confidence)                         │
└────────────────────┬─────────────────────────────────────────┘
                     │ gap_queries[]
                     ▼
┌──────────────────────────────────────────────────────────────┐
│ 2. CandidateGenerationAgent                                  │
│    Query-Driven Mode:                                        │
│      - Generate FAQ from gap query                           │
│      - Use document context if available                     │
│    Document-Driven Mode:                                     │
│      - User provides document + custom prompt                │
│      - Extract relevant FAQs with GPT-4                      │
│      - Support user profiles (e.g., "New employee")          │
└────────────────────┬─────────────────────────────────────────┘
                     │ candidates[]
                     ▼
┌──────────────────────────────────────────────────────────────┐
│ 3. FAQValidationAgent                                        │
│    For each candidate:                                       │
│      - Quality score (0-100): clarity, completeness, tone    │
│      - Duplicate detection: cosine similarity with existing  │
│      - Answer verification: grounded in source?              │
│    Outcomes:                                                 │
│      • Auto-reject: score <60                                │
│      • Flag duplicates: similarity >0.90                     │
│      • Pass to human review: all others                      │
└────────────────────┬─────────────────────────────────────────┘
                     │ validated_candidates[]
                     ▼
┌──────────────────────────────────────────────────────────────┐
│ 4. Human-in-the-Loop (Streamlit UI)                         │
│    Review Interface:                                         │
│      - View candidate Q&A pair                               │
│      - See validation scores and metadata                    │
│      - Actions: Approve | Edit | Reject                      │
│    Workflow:                                                 │
│      • Approve → Move to data/faqs.json (production)        │
│      • Edit → Modify text, then approve                      │
│      • Reject → Remove from pending queue                    │
│    Batch Operations:                                         │
│      - Approve all high-quality (score >85)                  │
│      - Reject all duplicates                                 │
└──────────────────────────────────────────────────────────────┘
```

### Document-Driven Generation

**Use Case**: Proactively generate FAQs from new policy documents.

**Workflow**:
1. Admin selects document(s) from `data/documents/`
2. Provides optional context:
   - **User Profile**: "New employee", "Manager", "Remote worker"
   - **Custom Prompt**: "Focus on eligibility requirements"
   - **Target Function**: HR, Finance, IT, Legal, General
3. System retrieves relevant chunks from selected documents
4. GPT-4 generates FAQ candidates with context awareness
5. Validation and HITL review as usual

**Benefits**:
- Ensures new documents are immediately reflected in FAQ coverage
- Tailored FAQs for specific user personas
- Reduces time-to-coverage for new policies

**Code Location**: `agents/candidate_generation_agent.py:generate_from_documents()`

## Design Decisions

### Why Multi-Agent Architecture?

**Advantages**:
1. **Modularity**: Each agent can be updated/replaced independently
2. **Testability**: Agents can be unit tested in isolation
3. **Observability**: Each agent logs its decisions separately
4. **Scalability**: Easy to add new agents (e.g., translation, sentiment analysis)
5. **Specialization**: Agents use optimal models for their task (embeddings vs. generation)

**Tradeoffs**:
- Additional orchestration complexity
- More network calls (mitigated by caching)
- Higher token usage (acceptable for quality gains)

### Why FAISS over Other Vector DBs?

**Chosen**: FAISS (Facebook AI Similarity Search)

**Alternatives Considered**: Pinecone, Weaviate, Chroma

**Reasons**:
1. **Local-first**: No external service dependencies
2. **Fast**: Optimized C++ implementation
3. **Lightweight**: Single `.bin` file, easy to cache
4. **Free**: No usage limits or API costs
5. **Good enough**: Handles <10K documents with ease

**Tradeoffs**:
- No distributed scaling (acceptable for single-company use)
- Manual index management (handled by caching system)

### Why Cosine Similarity Threshold = 0.85?

**Empirical Testing Results**:
- **0.80**: Too lenient, false positives (unrelated FAQs matched)
- **0.85**: Balanced, catches variations while avoiding mismatches
- **0.90**: Too strict, misses paraphrased questions

**Configurable**: Can be adjusted per-company in `config.json`

### Why GPT-4o-mini instead of GPT-4?

**Use Cases**:
- **IntentAgent**: GPT-4o-mini (simple classification)
- **AnswerSynthesisAgent**: GPT-4o-mini (good enough for synthesis)
- **CandidateGenerationAgent**: GPT-4 (complex generation task)

**Rationale**:
- **Cost**: 60x cheaper ($0.15/1M tokens vs $9/1M tokens)
- **Speed**: ~2x faster response time
- **Quality**: GPT-4o-mini sufficient for most company Q&A

**Cost Example** (1000 queries/day):
- GPT-4: ~$270/month
- GPT-4o-mini: ~$4.50/month

### Why Persistent Cache?

**Problem**: Original startup took 2-3 minutes embedding 452 document chunks.

**Solution**: Cache embeddings and FAISS index to disk.

**Benefits**:
1. **30-40x speedup**: 2-3 minutes → 3-5 seconds
2. **Cost savings**: Eliminates repeated API calls for same documents
3. **Better UX**: Streamlit UI loads instantly

**Tradeoffs**:
- Disk space (~5-10MB per 500 chunks, negligible)
- Cache invalidation complexity (solved with MD5 hashing)

### Why Human-in-the-Loop for FAQ Generation?

**AI-Generated FAQs Quality Issues**:
- Hallucinations (incorrect information)
- Awkward phrasing
- Duplicate or overlapping questions
- Missing company-specific context

**HITL Benefits**:
1. **Quality control**: Human review catches errors
2. **Domain expertise**: Employees know company nuances
3. **Trust**: Humans approve content that represents the company
4. **Continuous improvement**: Review feedback improves generation prompts

**Workflow Efficiency**:
- Pre-validation filters ~40% of low-quality candidates
- Human reviews only high-potential candidates
- Batch approval for obvious good candidates

## Performance Characteristics

### Query Response Times

| Scenario | Time | Bottleneck |
|----------|------|------------|
| FAQ match (cached embeddings) | 1-2s | OpenAI embedding API |
| Document retrieval (cached index) | 2-3s | OpenAI embedding + FAISS search + GPT-4o-mini synthesis |
| FAQ miss → Document fallback | 2-3s | Same as document retrieval |
| Verification | +0.5s | GPT-4o-mini confidence check |

**Total**: 2-4 seconds end-to-end for typical queries

### Startup Times

| Scenario | Time | Notes |
|----------|------|-------|
| First run (no cache) | 2-3 min | Embeds all documents |
| Cached startup | 3-5s | Loads FAISS index from disk |
| FAQ-only mode (no docs) | <1s | Only loads FAQ embeddings |

### Scalability Limits

| Resource | Limit | Notes |
|----------|-------|-------|
| FAQs | ~1,000 | Linear search acceptable, O(n) |
| Documents | ~10,000 chunks | FAISS handles efficiently |
| Concurrent users | ~100 | FastAPI async + OpenAI rate limits |
| Queries/day | ~10,000 | Depends on OpenAI rate limits |

**Scaling Strategies**:
- FAQ caching (deduplicate repeated queries)
- Rate limiting per user
- Switch to FAISS IVF index for >50K documents
- Add load balancer for >1000 concurrent users

## Security Considerations

### API Key Management
- **Storage**: `.env` file (gitignored)
- **Access**: Only loaded at startup, not logged
- **Rotation**: Update `.env` and restart

### Data Privacy
- **Logs**: Contains user queries (PII risk)
- **Mitigation**: Implement log rotation and retention policies
- **Documents**: May contain confidential information
- **Mitigation**: Restrict access to admin dashboard

### Input Validation
- **Query sanitization**: Prevents injection attacks
- **File upload validation**: Only PDF, HTML allowed
- **Rate limiting**: Prevents abuse (TODO in production)

## Extensibility Points

### Adding New Agents
1. Create new file in `agents/` directory
2. Follow naming convention: `{purpose}_agent.py`
3. Implement standard methods: `__init__()`, `_log()`, main action method
4. Update `main.py` orchestrator to integrate agent
5. Add configuration to `config.json` if needed

### Adding New Document Types
1. Add extraction method to `DocumentRetrievalAgent`
2. Follow pattern: `_extract_text_from_{format}()`
3. Update `_process_documents()` to handle new extension
4. Test with sample files

### Custom Agents Examples
- **TranslationAgent**: Multi-language support
- **SentimentAgent**: Detect user frustration
- **RoutingAgent**: Escalate to human support
- **AnalyticsAgent**: Real-time usage dashboards
- **FeedbackAgent**: Collect user ratings

## Monitoring and Observability

### Logging Strategy

**Agent Logs** (`logs/agent_logs.txt`):
```
2025-11-10 12:34:56 | IntentAgent | Query: 'How do I apply for leave?' | Intent: faq
2025-11-10 12:34:57 | FAQAgent | Query: 'How do I apply for leave?' | Best match similarity: 0.967
2025-11-10 12:34:58 | AnswerSynthesisAgent | Synthesized answer from FAQ
2025-11-10 12:34:59 | VerificationAgent | Verification PASSED | Confidence: 0.92
```

**FAQ Generation Logs** (`logs/faq_generation.txt`):
```
2025-11-10 15:00:00 | QueryAnalysisAgent | Parsed 157 queries from last 30 days
2025-11-10 15:00:05 | QueryAnalysisAgent | Analysis complete: 12 gap queries identified
2025-11-10 15:00:10 | CandidateGenerationAgent | Generated 12 candidates
2025-11-10 15:00:15 | FAQValidationAgent | Validated 12 candidates, 9 passed
```

### Metrics to Track (Future)
- Query volume by function
- Average confidence score
- FAQ hit rate
- Document fallback rate
- Response time percentiles (p50, p95, p99)
- User satisfaction scores
- FAQ generation acceptance rate

### Debugging Workflow
1. Check `logs/agent_logs.txt` for query trace
2. Identify which agent produced unexpected result
3. Reproduce with CLI mode for testing
4. Adjust agent logic or configuration
5. Validate with integration test

## Testing Strategy

### Current Test Coverage
- **Integration tests**: `test_admin_dashboard.py`
- **Cache tests**: `test_cache.py`
- **Document tests**: `test_financial_report.py`

### Unit Testing Approach
```python
# Example: Test IntentAgent classification
def test_intent_agent_faq_classification():
    agent = IntentAgent()
    assert agent.classify_intent("How do I reset my password?") == "faq"
    assert agent.classify_intent("Explain the detailed remote work policy") == "document"
```

### Integration Testing
```python
# Example: Test full query flow
def test_end_to_end_query():
    bot = ChatbotOrchestrator()
    result = bot.run("How do I apply for leave?")
    assert result["intent"] == "faq"
    assert result["verification"]["status"] == "PASSED"
    assert "Workday" in result["answer"]
```

## Future Improvements

### Short-term (1-2 months)
- [ ] Add authentication for API and admin UI
- [ ] Implement query caching (Redis or in-memory)
- [ ] Add user feedback collection (thumbs up/down)
- [ ] Query response time metrics dashboard
- [ ] FAQ categorization by function in UI

### Medium-term (3-6 months)
- [ ] Multi-language support (TranslationAgent)
- [ ] Conversation history and context tracking
- [ ] Advanced analytics (query trends, coverage gaps)
- [ ] A/B testing for FAQ generation prompts
- [ ] Webhook integrations (Slack, Teams)

### Long-term (6-12 months)
- [ ] Fine-tuned embedding model on company data
- [ ] Automatic FAQ updates from document changes
- [ ] User personalization (role-based answers)
- [ ] Integration with HRIS, ticketing systems
- [ ] Voice interface support
- [ ] Mobile app

## Conclusion

This architecture prioritizes **modularity**, **observability**, and **quality** through a multi-agent design. The system balances cost and performance using smart caching, efficient models, and human-in-the-loop validation. The design is extensible for future features while remaining simple enough for a small team to maintain.

**Key Strengths**:
- Separation of concerns across specialized agents
- Persistent caching for fast startup and cost savings
- Human-in-the-loop for high-quality FAQ generation
- Comprehensive logging for debugging and analytics

**Key Tradeoffs**:
- Higher complexity than monolithic design (acceptable for benefits)
- Requires OpenAI API (could be replaced with open-source models)
- Local FAISS index (acceptable for single-company deployment)

For questions or contributions, see `DEVELOPER_GUIDE.md`.
