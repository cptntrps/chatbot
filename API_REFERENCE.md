# API Reference

## Table of Contents
- [REST API](#rest-api)
- [Agent Classes](#agent-classes)
- [Data Models](#data-models)
- [Configuration](#configuration)
- [Error Handling](#error-handling)

## REST API

The chatbot provides a FastAPI-based REST API for programmatic access.

### Base URL
```
http://localhost:8000
```

### Authentication
Currently no authentication is required. For production deployment, implement API key or OAuth authentication.

---

### Endpoints

#### `GET /`
Root endpoint with API information.

**Response**
```json
{
  "message": "Multi-Agent Company Chatbot API",
  "endpoints": {
    "/ask": "POST - Ask a question",
    "/health": "GET - Health check"
  }
}
```

---

#### `GET /health`
Health check endpoint to verify the system is running.

**Response**
```json
{
  "status": "healthy",
  "agents_loaded": true
}
```

**Status Codes**
- `200 OK`: System is healthy

---

#### `POST /ask`
Ask a question to the chatbot and receive an AI-generated answer.

**Request Body**
```json
{
  "question": "How do I apply for leave?"
}
```

**Request Schema**
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| question | string | Yes | The user's question (non-empty) |

**Response**
```json
{
  "query": "How do I apply for leave?",
  "answer": "To apply for leave, log into Workday and navigate to the 'Time Off' section...",
  "intent": "faq",
  "source": "FAQ",
  "confidence": 0.95,
  "verification_status": "PASSED",
  "details": {
    "query": "How do I apply for leave?",
    "answer": "To apply for leave, log into Workday...",
    "intent": "faq",
    "source": "FAQ",
    "verification": {
      "confidence": 0.95,
      "status": "PASSED",
      "reasoning": "Answer directly addresses the query with specific action steps."
    },
    "function": "HR",
    "matched_question": "How do I apply for leave?",
    "similarity": 0.999
  }
}
```

**Response Schema**
| Field | Type | Description |
|-------|------|-------------|
| query | string | Echo of the user's question |
| answer | string | Generated answer |
| intent | string | Classification: `"faq"` or `"document"` |
| source | string | Source of answer: `"FAQ"` or `"Documents"` |
| confidence | float | Confidence score (0.0 - 1.0) |
| verification_status | string | `"PASSED"` or `"WARNING"` |
| details | object | Full details including verification reasoning |

**Status Codes**
- `200 OK`: Question processed successfully
- `400 Bad Request`: Invalid request (empty question)
- `500 Internal Server Error`: Processing error

**cURL Example**
```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I reset my password?"}'
```

**Python Example**
```python
import requests

response = requests.post(
    "http://localhost:8000/ask",
    json={"question": "How do I reset my password?"}
)

data = response.json()
print(f"Answer: {data['answer']}")
print(f"Confidence: {data['confidence']}")
```

**JavaScript Example**
```javascript
fetch('http://localhost:8000/ask', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ question: 'How do I reset my password?' })
})
  .then(res => res.json())
  .then(data => {
    console.log('Answer:', data.answer);
    console.log('Confidence:', data.confidence);
  });
```

---

## Agent Classes

All agents follow a consistent interface pattern with initialization, logging, and main action methods.

### IntentAgent

**File**: `agents/intent_agent.py`

**Purpose**: Classifies user queries as either FAQ or document-retrieval queries.

#### Constructor
```python
IntentAgent(config_path="config.json", log_path="logs/agent_logs.txt")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`
- `log_path` (str, optional): Path to log file. Default: `"logs/agent_logs.txt"`

**Attributes**:
- `config` (dict): Loaded configuration
- `client` (OpenAI): OpenAI API client
- `model` (str): LLM model name for classification
- `faq_keywords` (list): Keywords indicating FAQ intent

#### Methods

##### `classify_intent(query: str) -> Literal["faq", "document"]`

Classifies the intent of a user query.

**Parameters**:
- `query` (str): User's question

**Returns**:
- `str`: Either `"faq"` or `"document"`

**Logic**:
1. Check for FAQ keywords and short length (<20 words) → `"faq"`
2. If ambiguous, use GPT classification
3. On error, default to `"document"`

**Example**:
```python
from agents.intent_agent import IntentAgent

agent = IntentAgent()
intent = agent.classify_intent("How do I reset my password?")
print(intent)  # Output: "faq"
```

---

### FAQAgent

**File**: `agents/faq_agent.py`

**Purpose**: Matches user queries to pre-defined FAQs using semantic similarity.

#### Constructor
```python
FAQAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `faqs` (list): List of FAQ dictionaries
- `faq_embeddings` (np.ndarray): Embedding vectors for all FAQ questions
- `similarity_threshold` (float): Minimum similarity for match (default: 0.85)
- `client` (OpenAI): OpenAI API client
- `embedding_model` (str): Embedding model name

#### Methods

##### `find_answer(query: str) -> Optional[Dict[str, Any]]`

Finds the best matching FAQ for a query.

**Parameters**:
- `query` (str): User's question

**Returns**:
- `dict` if match found:
  ```python
  {
      "answer": "The FAQ answer",
      "function": "HR",
      "matched_question": "How do I apply for leave?",
      "similarity": 0.967,
      "source": "FAQ"
  }
  ```
- `None` if no match above threshold

**Example**:
```python
from agents.faq_agent import FAQAgent

agent = FAQAgent()
result = agent.find_answer("How do I submit expense reports?")

if result:
    print(f"Answer: {result['answer']}")
    print(f"Similarity: {result['similarity']:.3f}")
else:
    print("No FAQ match found")
```

---

### DocumentRetrievalAgent

**File**: `agents/document_retrieval_agent.py`

**Purpose**: Retrieves relevant document chunks using FAISS vector search.

#### Constructor
```python
DocumentRetrievalAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `chunks` (list): List of document chunk dictionaries
- `index` (faiss.Index): FAISS vector index
- `top_k` (int): Number of chunks to retrieve (default: 3)
- `client` (OpenAI): OpenAI API client
- `embedding_model` (str): Embedding model name
- `cache_dir` (str): Cache directory path

#### Methods

##### `retrieve(query: str) -> List[Dict[str, Any]]`

Retrieves the top-K most relevant document chunks.

**Parameters**:
- `query` (str): User's question

**Returns**:
- `list` of chunk dictionaries:
  ```python
  [
      {
          "text": "Chunk text content...",
          "source": "policy_handbook.pdf",
          "distance": 0.42
      },
      ...
  ]
  ```

**Example**:
```python
from agents.document_retrieval_agent import DocumentRetrievalAgent

agent = DocumentRetrievalAgent()
chunks = agent.retrieve("What is the remote work policy?")

for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1} from {chunk['source']}:")
    print(chunk['text'][:200])
    print()
```

##### Internal Methods

###### `_extract_text_from_pdf(pdf_path: str) -> str`
Extracts text from PDF using PyPDF2.

###### `_extract_text_from_html(html_path: str) -> str`
Extracts text from HTML/XHTML files with encoding handling.

###### `_chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]`
Splits text into overlapping chunks.

###### `_process_documents()`
Processes all documents in `data/documents/` and builds FAISS index.

###### `_load_from_cache() -> bool`
Loads embeddings from cache if valid.

###### `_save_to_cache()`
Saves embeddings and index to cache.

---

### AnswerSynthesisAgent

**File**: `agents/answer_synthesis_agent.py`

**Purpose**: Generates natural language answers from FAQ or document sources.

#### Constructor
```python
AnswerSynthesisAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `client` (OpenAI): OpenAI API client
- `model` (str): LLM model name for generation

#### Methods

##### `synthesize_from_faq(query: str, faq_result: Dict) -> Dict[str, Any]`

Synthesizes an answer from a matched FAQ.

**Parameters**:
- `query` (str): User's question
- `faq_result` (dict): Result from FAQAgent.find_answer()

**Returns**:
```python
{
    "answer": "Natural language answer",
    "source": "FAQ",
    "function": "HR",
    "matched_question": "How do I apply for leave?",
    "similarity": 0.967
}
```

**Example**:
```python
from agents.faq_agent import FAQAgent
from agents.answer_synthesis_agent import AnswerSynthesisAgent

faq_agent = FAQAgent()
synthesis_agent = AnswerSynthesisAgent()

query = "How do I apply for leave?"
faq_result = faq_agent.find_answer(query)

if faq_result:
    answer = synthesis_agent.synthesize_from_faq(query, faq_result)
    print(answer['answer'])
```

##### `synthesize_from_documents(query: str, doc_results: List[Dict]) -> Dict[str, Any]`

Synthesizes an answer from document chunks using GPT.

**Parameters**:
- `query` (str): User's question
- `doc_results` (list): Results from DocumentRetrievalAgent.retrieve()

**Returns**:
```python
{
    "answer": "GPT-generated answer from documents",
    "source": "Documents",
    "sources": ["policy_handbook.pdf", "hr_guide.pdf"]
}
```

**Example**:
```python
from agents.document_retrieval_agent import DocumentRetrievalAgent
from agents.answer_synthesis_agent import AnswerSynthesisAgent

doc_agent = DocumentRetrievalAgent()
synthesis_agent = AnswerSynthesisAgent()

query = "What is the remote work policy?"
chunks = doc_agent.retrieve(query)
answer = synthesis_agent.synthesize_from_documents(query, chunks)

print(answer['answer'])
```

---

### VerificationAgent

**File**: `agents/verification_agent.py`

**Purpose**: Verifies answer quality and assigns confidence scores.

#### Constructor
```python
VerificationAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `client` (OpenAI): OpenAI API client
- `model` (str): LLM model name for verification
- `confidence_threshold` (float): Minimum confidence for "PASSED" (default: 0.7)

#### Methods

##### `verify(query: str, answer: str, context: str) -> Dict[str, Any]`

Verifies answer quality and computes confidence.

**Parameters**:
- `query` (str): User's question
- `answer` (str): Generated answer
- `context` (str): Source context (FAQ or document info)

**Returns**:
```python
{
    "confidence": 0.92,
    "status": "PASSED",  # or "WARNING"
    "reasoning": "Answer directly addresses query with specific details."
}
```

**Example**:
```python
from agents.verification_agent import VerificationAgent

agent = VerificationAgent()
verification = agent.verify(
    query="How do I reset my password?",
    answer="Visit password.company.com and follow the reset instructions.",
    context="FAQ: IT Support"
)

print(f"Confidence: {verification['confidence']}")
print(f"Status: {verification['status']}")
```

---

### QueryAnalysisAgent

**File**: `agents/query_analysis_agent.py`

**Purpose**: Analyzes query logs to identify FAQ coverage gaps.

#### Constructor
```python
QueryAnalysisAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `min_frequency` (int): Minimum query frequency to flag as gap (default: 3)
- `analysis_window_days` (int): Log analysis lookback period (default: 30)
- `client` (OpenAI): OpenAI API client
- `embedding_model` (str): Embedding model name

#### Methods

##### `analyze_logs(days: int = None) -> Dict[str, Any]`

Analyzes query logs to find gaps in FAQ coverage.

**Parameters**:
- `days` (int, optional): Analysis window in days. Default: from config (30)

**Returns**:
```python
{
    "gap_queries": [
        {
            "query": "What is the parental leave policy?",
            "frequency": 5,
            "avg_confidence": 0.72,
            "suggested_function": "HR",
            "first_seen": "2025-11-01",
            "last_seen": "2025-11-10",
            "intent_classification": "faq",
            "gap_reasons": ["high_frequency_5", "faq_intent_no_match"],
            "current_source": "document_fallback"
        },
        ...
    ],
    "metrics": {
        "total_queries": 157,
        "unique_queries": 42,
        "faq_gaps": 12,
        "faq_fallbacks": 8,
        "low_confidence_queries": 4,
        "by_function": {
            "HR": 6,
            "Finance": 3,
            "IT": 2,
            "General": 1
        },
        "analysis_period_days": 30
    }
}
```

**Example**:
```python
from agents.query_analysis_agent import QueryAnalysisAgent

agent = QueryAnalysisAgent()
analysis = agent.analyze_logs(days=30)

print(f"Found {analysis['metrics']['faq_gaps']} gap queries")

for gap in analysis['gap_queries'][:5]:
    print(f"- {gap['query']} (frequency: {gap['frequency']})")
```

##### `get_query_clusters(queries: List[str], threshold: float = 0.85) -> List[List[str]]`

Clusters similar queries together.

**Parameters**:
- `queries` (list): List of query strings
- `threshold` (float, optional): Similarity threshold for clustering. Default: 0.85

**Returns**:
- `list` of query clusters: `[["query1", "query2"], ["query3"], ...]`

---

### CandidateGenerationAgent

**File**: `agents/candidate_generation_agent.py`

**Purpose**: Generates FAQ candidates from gap queries or documents.

#### Constructor
```python
CandidateGenerationAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `client` (OpenAI): OpenAI API client
- `model` (str): LLM model name (usually GPT-4 for quality)
- `doc_agent` (DocumentRetrievalAgent): For document retrieval

#### Methods

##### `generate_from_queries(gap_queries: List[Dict]) -> List[Dict]`

Generates FAQ candidates from gap queries.

**Parameters**:
- `gap_queries` (list): Gap queries from QueryAnalysisAgent.analyze_logs()

**Returns**:
- `list` of candidate dictionaries:
  ```python
  [
      {
          "function": "HR",
          "question": "What is the parental leave policy?",
          "answer": "The company offers...",
          "metadata": {
              "generated_from": "query",
              "source_query": "parental leave policy",
              "confidence_score": 0.85,
              "generation_timestamp": "2025-11-10T12:34:56"
          }
      },
      ...
  ]
  ```

**Example**:
```python
from agents.query_analysis_agent import QueryAnalysisAgent
from agents.candidate_generation_agent import CandidateGenerationAgent

analysis_agent = QueryAnalysisAgent()
generation_agent = CandidateGenerationAgent()

analysis = analysis_agent.analyze_logs()
candidates = generation_agent.generate_from_queries(analysis['gap_queries'])

print(f"Generated {len(candidates)} FAQ candidates")
```

##### `generate_from_documents(documents: List[str], user_profile: str = None, custom_prompt: str = None, target_function: str = "General") -> List[Dict]`

Generates FAQ candidates from specific documents with custom prompts.

**Parameters**:
- `documents` (list): List of document filenames in `data/documents/`
- `user_profile` (str, optional): Target audience (e.g., "New employee", "Manager")
- `custom_prompt` (str, optional): Additional context (e.g., "Focus on eligibility")
- `target_function` (str, optional): Department category. Default: "General"

**Returns**:
- `list` of candidate dictionaries (same schema as `generate_from_queries`)

**Example**:
```python
from agents.candidate_generation_agent import CandidateGenerationAgent

agent = CandidateGenerationAgent()

candidates = agent.generate_from_documents(
    documents=["hr_policy_2025.pdf"],
    user_profile="New employee",
    custom_prompt="Focus on onboarding process",
    target_function="HR"
)

for candidate in candidates:
    print(f"Q: {candidate['question']}")
    print(f"A: {candidate['answer']}")
    print()
```

---

### FAQValidationAgent

**File**: `agents/faq_validation_agent.py`

**Purpose**: Validates FAQ candidates before human review.

#### Constructor
```python
FAQValidationAgent(config_path="config.json")
```

**Parameters**:
- `config_path` (str, optional): Path to configuration file. Default: `"config.json"`

**Attributes**:
- `config` (dict): Loaded configuration
- `client` (OpenAI): OpenAI API client
- `model` (str): LLM model name
- `embedding_model` (str): Embedding model name
- `existing_faqs` (list): Loaded from `data/faqs.json`
- `min_quality_threshold` (float): Auto-reject below this score (default: 0.60)
- `duplicate_threshold` (float): Flag duplicates above this similarity (default: 0.90)

#### Methods

##### `validate(candidate: Dict) -> Dict[str, Any]`

Validates a single FAQ candidate.

**Parameters**:
- `candidate` (dict): FAQ candidate with `question` and `answer` fields

**Returns**:
```python
{
    "valid": True,
    "quality_score": 87,
    "duplicate": False,
    "duplicate_question": None,
    "duplicate_similarity": None,
    "validation_details": {
        "clarity_score": 90,
        "completeness_score": 85,
        "tone_score": 86,
        "reasoning": "Well-structured answer with clear action steps."
    },
    "recommendations": []
}
```

**Example**:
```python
from agents.faq_validation_agent import FAQValidationAgent

agent = FAQValidationAgent()

candidate = {
    "function": "HR",
    "question": "What is the parental leave policy?",
    "answer": "The company offers 12 weeks of paid parental leave..."
}

validation = agent.validate(candidate)

if validation['valid']:
    print(f"Quality score: {validation['quality_score']}")
    if validation['duplicate']:
        print(f"WARNING: Duplicate of '{validation['duplicate_question']}'")
else:
    print(f"Rejected: {validation['validation_details']['reasoning']}")
```

##### `validate_batch(candidates: List[Dict]) -> List[Dict]`

Validates multiple candidates in batch.

**Parameters**:
- `candidates` (list): List of FAQ candidates

**Returns**:
- `list` of validation results (same schema as `validate()`)

---

## Data Models

### FAQ Schema

**Location**: `data/faqs.json`

```json
[
  {
    "function": "HR",
    "question": "How do I apply for leave?",
    "answer": "To apply for leave, log into Workday and navigate to the 'Time Off' section. Select the dates and type of leave, then submit for approval."
  }
]
```

**Fields**:
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| function | string | Yes | Department: HR, Finance, IT, Legal, General |
| question | string | Yes | User-facing question |
| answer | string | Yes | Detailed answer |

---

### Pending FAQ Schema

**Location**: `data/pending_faqs.json`

```json
[
  {
    "function": "HR",
    "question": "What is the parental leave policy?",
    "answer": "The company offers 12 weeks of paid parental leave...",
    "metadata": {
      "generated_from": "query",
      "source_query": "parental leave policy",
      "source_document": null,
      "confidence_score": 0.85,
      "generation_timestamp": "2025-11-10T12:34:56",
      "validation_score": 87,
      "duplicate_check": false,
      "user_profile": null,
      "custom_prompt": null
    }
  }
]
```

**Additional Fields**:
| Field | Type | Description |
|-------|------|-------------|
| metadata.generated_from | string | "query" or "document" |
| metadata.source_query | string | Original query (if query-driven) |
| metadata.source_document | string | Document filename (if document-driven) |
| metadata.confidence_score | float | Generation confidence |
| metadata.generation_timestamp | string | ISO 8601 timestamp |
| metadata.validation_score | int | Quality score (0-100) |
| metadata.duplicate_check | boolean | Is duplicate? |
| metadata.user_profile | string | Target audience (optional) |
| metadata.custom_prompt | string | Custom generation prompt (optional) |

---

### Configuration Schema

**Location**: `config.json`

```json
{
  "openai": {
    "api_key": "",
    "model": "gpt-4o-mini",
    "embedding_model": "text-embedding-3-small"
  },
  "thresholds": {
    "faq_similarity": 0.85,
    "verification_confidence": 0.7,
    "top_k_docs": 3
  },
  "faq_generation": {
    "min_query_frequency": 3,
    "analysis_window_days": 30,
    "max_candidates_per_run": 20,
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

**Configuration Reference**:

| Path | Type | Default | Description |
|------|------|---------|-------------|
| `openai.api_key` | string | "" | OpenAI API key (or use .env) |
| `openai.model` | string | "gpt-4o-mini" | LLM model for generation |
| `openai.embedding_model` | string | "text-embedding-3-small" | Embedding model |
| `thresholds.faq_similarity` | float | 0.85 | Minimum cosine similarity for FAQ match |
| `thresholds.verification_confidence` | float | 0.7 | Minimum confidence for PASSED status |
| `thresholds.top_k_docs` | int | 3 | Number of document chunks to retrieve |
| `faq_generation.min_query_frequency` | int | 3 | Minimum occurrences to flag gap |
| `faq_generation.analysis_window_days` | int | 30 | Log analysis lookback period |
| `faq_generation.max_candidates_per_run` | int | 20 | Limit per generation run |
| `faq_generation.min_confidence_threshold` | float | 0.75 | Minimum candidate confidence |
| `faq_generation.duplicate_similarity_threshold` | float | 0.90 | Duplicate detection threshold |
| `faq_generation.auto_reject_below_score` | int | 60 | Auto-reject quality score |

---

## Error Handling

### Common Errors

#### API Errors

**OpenAI API Key Missing**
```
Error: No OpenAI API key found
```

**Solution**:
1. Create `.env` file: `OPENAI_API_KEY=sk-...`
2. Or set in `config.json`: `"api_key": "sk-..."`

**OpenAI Rate Limit**
```
Error: Rate limit exceeded
```

**Solution**:
- Implement request throttling
- Upgrade OpenAI plan
- Use caching to reduce API calls

#### Document Processing Errors

**No Documents Found**
```
Log: No documents found in documents folder
```

**Solution**:
- Add PDF or HTML files to `data/documents/`
- System will work in FAQ-only mode until documents added

**PDF Extraction Failed**
```
Log: Error reading PDF {path}: {error}
```

**Solution**:
- Verify PDF is not encrypted
- Check PDF is not corrupted
- Try converting to different PDF version

#### Cache Errors

**Cache Loading Failed**
```
Log: Error loading cache: {error}
```

**Solution**:
- Clear cache: `rm -rf .cache/`
- Restart application to rebuild cache

### HTTP Status Codes

| Code | Status | Meaning |
|------|--------|---------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid input (e.g., empty question) |
| 500 | Internal Server Error | Processing error (check logs) |

### Logging

All errors are logged to `logs/agent_logs.txt` with timestamps and agent names:

```
2025-11-10 12:34:56 | IntentAgent | Error in GPT classification: Rate limit exceeded
2025-11-10 12:35:00 | DocumentRetrievalAgent | Error reading PDF policy.pdf: file not found
```

**Log Levels**:
- **INFO**: Normal operations (query processing, cache loads)
- **ERROR**: Failures with fallback (GPT errors, PDF read failures)
- **CRITICAL**: System failures (missing config, agent initialization errors)

---

## Code Examples

### Python Client

```python
import requests

class ChatbotClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url

    def ask(self, question: str) -> dict:
        """Ask a question to the chatbot."""
        response = requests.post(
            f"{self.base_url}/ask",
            json={"question": question}
        )
        response.raise_for_status()
        return response.json()

    def health_check(self) -> dict:
        """Check if the API is healthy."""
        response = requests.get(f"{self.base_url}/health")
        return response.json()

# Usage
client = ChatbotClient()

# Health check
status = client.health_check()
print(f"Status: {status['status']}")

# Ask question
result = client.ask("How do I submit expense reports?")
print(f"Answer: {result['answer']}")
print(f"Confidence: {result['confidence']:.2f}")
print(f"Source: {result['source']}")
```

### Direct Agent Usage

```python
from agents.intent_agent import IntentAgent
from agents.faq_agent import FAQAgent
from agents.document_retrieval_agent import DocumentRetrievalAgent
from agents.answer_synthesis_agent import AnswerSynthesisAgent
from agents.verification_agent import VerificationAgent

# Initialize agents
intent_agent = IntentAgent()
faq_agent = FAQAgent()
doc_agent = DocumentRetrievalAgent()
synthesis_agent = AnswerSynthesisAgent()
verification_agent = VerificationAgent()

# Process query
query = "How do I apply for leave?"

# Step 1: Classify intent
intent = intent_agent.classify_intent(query)
print(f"Intent: {intent}")

# Step 2: Try FAQ
if intent == "faq":
    faq_result = faq_agent.find_answer(query)
    if faq_result:
        answer = synthesis_agent.synthesize_from_faq(query, faq_result)
    else:
        # Fallback to documents
        chunks = doc_agent.retrieve(query)
        answer = synthesis_agent.synthesize_from_documents(query, chunks)
else:
    # Document retrieval
    chunks = doc_agent.retrieve(query)
    answer = synthesis_agent.synthesize_from_documents(query, chunks)

# Step 3: Verify
verification = verification_agent.verify(
    query,
    answer['answer'],
    answer.get('source', 'Unknown')
)

print(f"\nAnswer: {answer['answer']}")
print(f"Confidence: {verification['confidence']:.2f}")
print(f"Status: {verification['status']}")
```

### FAQ Generation Script

```python
from agents.query_analysis_agent import QueryAnalysisAgent
from agents.candidate_generation_agent import CandidateGenerationAgent
from agents.faq_validation_agent import FAQValidationAgent
import json

# Initialize agents
analysis_agent = QueryAnalysisAgent()
generation_agent = CandidateGenerationAgent()
validation_agent = FAQValidationAgent()

# Step 1: Analyze logs
print("Analyzing query logs...")
analysis = analysis_agent.analyze_logs(days=30)
print(f"Found {len(analysis['gap_queries'])} gap queries")

# Step 2: Generate candidates
print("\nGenerating FAQ candidates...")
candidates = generation_agent.generate_from_queries(
    analysis['gap_queries'][:10]  # Limit to top 10
)
print(f"Generated {len(candidates)} candidates")

# Step 3: Validate candidates
print("\nValidating candidates...")
validated = []
for candidate in candidates:
    validation = validation_agent.validate(candidate)
    candidate['metadata']['validation_score'] = validation['quality_score']
    candidate['metadata']['duplicate_check'] = validation['duplicate']

    if validation['valid'] and not validation['duplicate']:
        validated.append(candidate)
        print(f"✓ {candidate['question']} (score: {validation['quality_score']})")
    else:
        print(f"✗ {candidate['question']} (rejected)")

# Step 4: Save to pending
print(f"\nSaving {len(validated)} candidates to pending_faqs.json")
with open('data/pending_faqs.json', 'w') as f:
    json.dump(validated, f, indent=2)

print("Done! Review candidates in the admin UI.")
```

---

## Rate Limits and Performance

### OpenAI API Limits

**Free Tier**:
- 3 requests per minute
- 200 requests per day

**Pay-as-you-go (Tier 1)**:
- 500 requests per minute
- 10,000 requests per day

**Recommendations**:
- Implement request queuing for high-volume scenarios
- Use caching aggressively (FAQs, common queries)
- Consider fine-tuned models for production

### Performance Benchmarks

| Operation | Time | OpenAI Calls |
|-----------|------|--------------|
| FAQ match | 1-2s | 1 embedding |
| Document retrieval | 2-3s | 1 embedding + 1 completion |
| FAQ generation (10 candidates) | 30-60s | 10 completions + 20 embeddings |
| Cache rebuild (500 chunks) | 2-3 min | 500 embeddings |

---

For architecture details, see `ARCHITECTURE.md`. For development, see `DEVELOPER_GUIDE.md`.
