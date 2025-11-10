# Developer Guide

## Table of Contents
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Extending the System](#extending-the-system)
- [Testing](#testing)
- [Debugging](#debugging)
- [Best Practices](#best-practices)
- [Deployment](#deployment)
- [Contributing](#contributing)

## Getting Started

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- OpenAI API key
- Git (for version control)

### Quick Setup

```bash
# Clone repository
git clone <repository-url>
cd chatbot_project

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run the application
streamlit run app.py
```

### Environment Variables

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=sk-your-api-key-here
```

**Alternative**: Set `api_key` in `config.json` (not recommended for production).

---

## Development Setup

### IDE Configuration

#### VS Code
Recommended extensions:
- Python (Microsoft)
- Pylance
- Python Docstring Generator
- GitLens

`.vscode/settings.json`:
```json
{
  "python.defaultInterpreterPath": "./venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "python.testing.pytestEnabled": true,
  "files.exclude": {
    "**/__pycache__": true,
    "**/*.pyc": true,
    ".cache": true
  }
}
```

#### PyCharm
1. Set interpreter to `./venv/bin/python`
2. Mark `agents/` as source root
3. Enable pytest as test runner

### Code Style

The project follows PEP 8 with these conventions:

```python
# Good: Descriptive names, type hints
def find_answer(self, query: str) -> Optional[Dict[str, Any]]:
    """
    Finds the best matching FAQ for a query.

    Args:
        query: User's question

    Returns:
        Dict with answer details if match found, None otherwise
    """
    pass

# Bad: No type hints, unclear names
def fa(q):
    pass
```

### Dependencies

#### Core Dependencies
```
openai==1.3.0           # OpenAI API client
fastapi==0.104.1        # REST API framework
uvicorn==0.24.0         # ASGI server
streamlit==1.28.1       # Web UI framework
python-dotenv==1.0.0    # Environment variable management
pydantic==2.5.0         # Data validation
```

#### Data Processing
```
numpy==1.24.3           # Numerical computing
pandas==2.0.3           # Data manipulation
scikit-learn==1.3.0     # ML utilities (cosine similarity)
faiss-cpu==1.7.4        # Vector similarity search
```

#### Document Processing
```
PyPDF2==3.0.1           # PDF text extraction
```

### Installing Development Tools

```bash
pip install pytest pytest-cov black pylint mypy
```

- **pytest**: Testing framework
- **pytest-cov**: Code coverage
- **black**: Code formatter
- **pylint**: Linter
- **mypy**: Static type checker

---

## Project Structure

```
chatbot_project/
│
├── agents/                          # Agent modules
│   ├── __init__.py
│   ├── intent_agent.py             # Intent classification
│   ├── faq_agent.py                # FAQ matching
│   ├── document_retrieval_agent.py # Document search
│   ├── answer_synthesis_agent.py   # Answer generation
│   ├── verification_agent.py       # Quality control
│   ├── query_analysis_agent.py     # Log analysis
│   ├── candidate_generation_agent.py # FAQ generation
│   └── faq_validation_agent.py     # Candidate validation
│
├── data/                            # Data files
│   ├── faqs.json                   # Production FAQs
│   ├── pending_faqs.json           # Pending candidates
│   └── documents/                  # Company documents
│
├── logs/                            # Log files
│   ├── agent_logs.txt              # Agent activity
│   └── faq_generation.txt          # FAQ gen logs
│
├── .cache/                          # Persistent cache (gitignored)
│   ├── faiss_index.bin
│   ├── chunks.pkl
│   └── doc_hash.txt
│
├── .streamlit/                      # Streamlit config
│   └── config.toml
│
├── tests/                           # Test files (create this)
│   ├── __init__.py
│   ├── test_intent_agent.py
│   ├── test_faq_agent.py
│   └── test_integration.py
│
├── app.py                           # Streamlit UI
├── main.py                          # FastAPI + CLI
├── admin_dashboard.py               # Admin components
├── config.json                      # Configuration
├── requirements.txt                 # Dependencies
├── .env                             # Environment (gitignored)
├── .env.example                     # Example environment
├── .gitignore                       # Git ignore rules
│
├── README.md                        # User-facing docs
├── ARCHITECTURE.md                  # Architecture docs
├── API_REFERENCE.md                 # API docs
├── DEVELOPER_GUIDE.md              # This file
├── USAGE_GUIDE.md                  # Usage instructions
├── CACHE_INFO.md                   # Cache system docs
└── TEST_RESULTS.md                 # Test reports
```

### Key Files

| File | Purpose |
|------|---------|
| `app.py` | Streamlit web interface (chat + admin) |
| `main.py` | FastAPI REST API + CLI orchestrator |
| `admin_dashboard.py` | Admin UI components (FAQ management, analytics) |
| `config.json` | System configuration (models, thresholds, paths) |
| `.env` | API keys and secrets (never commit!) |

---

## Extending the System

### Adding a New Agent

#### 1. Create Agent File

Create `agents/my_new_agent.py`:

```python
import json
import os
from datetime import datetime
from typing import Any, Dict
from openai import OpenAI


class MyNewAgent:
    """
    Brief description of what this agent does.
    """

    def __init__(self, config_path="config.json"):
        """Initialize the agent with configuration."""
        # Load config
        with open(config_path, "r") as f:
            self.config = json.load(f)

        # Setup logging
        self.log_path = self.config["paths"]["logs"]

        # Initialize OpenAI client (if needed)
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["openai"]["model"]

        self._log("MyNewAgent initialized")

    def _log(self, message: str):
        """Log agent activity."""
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | MyNewAgent | {message}\n")

    def process(self, input_data: str) -> Dict[str, Any]:
        """
        Main processing method.

        Args:
            input_data: Input to process

        Returns:
            Dict with processing results
        """
        try:
            # Your processing logic here
            result = {"status": "success", "data": input_data}

            self._log(f"Processed: {input_data}")
            return result

        except Exception as e:
            self._log(f"Error processing: {str(e)}")
            return {"status": "error", "message": str(e)}
```

#### 2. Update Configuration

Add agent-specific config to `config.json`:

```json
{
  "my_new_agent": {
    "enabled": true,
    "custom_parameter": 0.75
  }
}
```

#### 3. Integrate into Orchestrator

Update `main.py`:

```python
from agents.my_new_agent import MyNewAgent

class ChatbotOrchestrator:
    def __init__(self, config_path="config.json"):
        # ... existing agents ...
        self.my_new_agent = MyNewAgent(config_path)

    def run(self, query: str) -> Dict[str, Any]:
        # ... existing logic ...

        # Add your agent to the pipeline
        if self.config.get("my_new_agent", {}).get("enabled", False):
            new_result = self.my_new_agent.process(query)
            # Use the result as needed
```

#### 4. Write Tests

Create `tests/test_my_new_agent.py`:

```python
import pytest
from agents.my_new_agent import MyNewAgent


def test_agent_initialization():
    """Test agent initializes correctly."""
    agent = MyNewAgent()
    assert agent is not None
    assert agent.model is not None


def test_process_success():
    """Test successful processing."""
    agent = MyNewAgent()
    result = agent.process("test input")
    assert result["status"] == "success"
    assert result["data"] == "test input"


def test_process_error():
    """Test error handling."""
    agent = MyNewAgent()
    # Test error case
    pass
```

---

### Adding New Document Types

#### Support a New Format (e.g., .docx)

Update `agents/document_retrieval_agent.py`:

```python
from docx import Document  # Add to requirements.txt

class DocumentRetrievalAgent:
    # ... existing code ...

    def _extract_text_from_docx(self, docx_path: str) -> str:
        """
        Extracts text from DOCX files.

        Args:
            docx_path: Path to DOCX file

        Returns:
            Extracted text
        """
        try:
            doc = Document(docx_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except Exception as e:
            self._log(f"Error reading DOCX {docx_path}: {str(e)}")
            return ""

    def _process_documents(self):
        """Process all documents in documents folder."""
        # ... existing code ...

        for filename in os.listdir(self.documents_path):
            file_path = os.path.join(self.documents_path, filename)

            # Add new format handler
            if filename.endswith(".docx"):
                self._log(f"Processing DOCX: {filename}")
                text = self._extract_text_from_docx(file_path)
                chunks = self._chunk_text(text)

                for chunk in chunks:
                    all_text_chunks.append({
                        "text": chunk,
                        "source": filename
                    })

        # ... rest of existing code ...
```

---

### Adding Custom API Endpoints

#### Add Endpoint to `main.py`

```python
@app.get("/analytics/query-stats")
async def get_query_stats():
    """
    Returns analytics on query patterns.
    """
    try:
        # Read logs and compute stats
        with open("logs/agent_logs.txt", "r") as f:
            lines = f.readlines()

        total_queries = len([l for l in lines if "IntentAgent" in l and "Query:" in l])
        faq_queries = len([l for l in lines if "Intent: faq" in l])
        doc_queries = len([l for l in lines if "Intent: document" in l])

        return {
            "total_queries": total_queries,
            "faq_queries": faq_queries,
            "document_queries": doc_queries,
            "faq_percentage": (faq_queries / total_queries * 100) if total_queries > 0 else 0
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

Test with:
```bash
curl http://localhost:8000/analytics/query-stats
```

---

### Customizing the UI

#### Add Custom Streamlit Component

In `app.py`:

```python
def render_custom_feature():
    """Custom UI feature."""
    st.header("Custom Feature")

    user_input = st.text_input("Enter something")

    if st.button("Process"):
        # Your custom logic
        result = some_processing_function(user_input)
        st.success(f"Result: {result}")

# Add to main app
def main():
    # ... existing code ...

    if mode == "Custom":
        render_custom_feature()
```

---

## Testing

### Unit Testing

#### Test Structure

```python
# tests/test_intent_agent.py
import pytest
from agents.intent_agent import IntentAgent


@pytest.fixture
def agent():
    """Create agent instance for testing."""
    return IntentAgent()


def test_faq_keywords(agent):
    """Test FAQ keyword detection."""
    assert agent.classify_intent("How do I reset password?") == "faq"
    assert agent.classify_intent("How to apply for leave?") == "faq"


def test_document_intent(agent):
    """Test document classification."""
    query = "Explain in detail the company's remote work policy including eligibility"
    assert agent.classify_intent(query) == "document"


def test_empty_query(agent):
    """Test empty query handling."""
    result = agent.classify_intent("")
    # Should not crash, returns fallback
    assert result in ["faq", "document"]
```

#### Run Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=agents --cov-report=html

# Run specific test file
pytest tests/test_intent_agent.py

# Run specific test
pytest tests/test_intent_agent.py::test_faq_keywords
```

### Integration Testing

```python
# tests/test_integration.py
from main import ChatbotOrchestrator


def test_end_to_end_faq():
    """Test complete FAQ query flow."""
    bot = ChatbotOrchestrator()
    result = bot.run("How do I apply for leave?")

    assert result["intent"] == "faq"
    assert result["source"] == "FAQ"
    assert result["verification"]["status"] == "PASSED"
    assert len(result["answer"]) > 0


def test_end_to_end_document():
    """Test complete document query flow."""
    bot = ChatbotOrchestrator()
    result = bot.run("What is the detailed remote work policy?")

    assert result["intent"] == "document"
    assert len(result["answer"]) > 0
```

### Test Data

Create test fixtures in `tests/fixtures/`:

```
tests/fixtures/
├── test_faqs.json
├── test_config.json
└── test_documents/
    └── sample_policy.pdf
```

Use in tests:

```python
@pytest.fixture
def test_config():
    """Load test configuration."""
    return "tests/fixtures/test_config.json"


def test_with_fixture(test_config):
    agent = IntentAgent(config_path=test_config)
    # Test with isolated config
```

---

## Debugging

### Logging Best Practices

#### Agent Logging

All agents should log:
1. Initialization
2. Input received
3. Key decisions
4. Output produced
5. Errors with context

```python
def _log(self, message: str):
    """Log with timestamp and agent name."""
    with open(self.log_path, "a") as f:
        f.write(f"{datetime.now()} | {self.__class__.__name__} | {message}\n")
```

#### Viewing Logs

```bash
# Tail logs in real-time
tail -f logs/agent_logs.txt

# Search for errors
grep "Error" logs/agent_logs.txt

# Search for specific query
grep "How do I apply" logs/agent_logs.txt
```

### Debugging Agents

#### CLI Debug Mode

```python
# main.py - Add debug mode
def cli_mode(debug=False):
    bot = ChatbotOrchestrator()

    while True:
        query = input("You: ").strip()

        if debug:
            # Print intermediate results
            intent = bot.intent_agent.classify_intent(query)
            print(f"[DEBUG] Intent: {intent}")

            if intent == "faq":
                faq_result = bot.faq_agent.find_answer(query)
                print(f"[DEBUG] FAQ match: {faq_result is not None}")
                if faq_result:
                    print(f"[DEBUG] Similarity: {faq_result['similarity']:.3f}")

        result = bot.run(query)
        print(f"\nBot: {result['answer']}")
```

Run with:
```bash
python main.py cli --debug
```

#### Jupyter Notebook Debugging

Create `notebooks/debug.ipynb`:

```python
# Cell 1: Setup
from agents.intent_agent import IntentAgent
from agents.faq_agent import FAQAgent

intent_agent = IntentAgent()
faq_agent = FAQAgent()

# Cell 2: Test query
query = "How do I apply for leave?"

# Cell 3: Check intent
intent = intent_agent.classify_intent(query)
print(f"Intent: {intent}")

# Cell 4: Check FAQ match
result = faq_agent.find_answer(query)
if result:
    print(f"Match: {result['matched_question']}")
    print(f"Similarity: {result['similarity']:.3f}")
else:
    print("No match")

# Cell 5: Inspect embeddings
import numpy as np
query_emb = faq_agent._get_embedding(query)
print(f"Embedding shape: {len(query_emb)}")
print(f"First 5 values: {query_emb[:5]}")
```

### Common Issues

#### Issue: FAQ Not Matching

**Debug Steps**:
1. Check similarity threshold in `config.json`
2. Compute similarity manually:
   ```python
   from sklearn.metrics.pairwise import cosine_similarity
   import numpy as np

   query_emb = faq_agent._get_embedding("user query")
   faq_emb = faq_agent._get_embedding("faq question")
   sim = cosine_similarity([query_emb], [faq_emb])[0][0]
   print(f"Similarity: {sim:.3f}")
   ```
3. Lower threshold temporarily to test
4. Rephrase FAQ question to be more generic

#### Issue: Cache Not Loading

**Debug Steps**:
1. Check if cache files exist:
   ```bash
   ls -lh .cache/
   ```
2. Verify hash matches:
   ```bash
   cat .cache/doc_hash.txt
   ```
3. Clear cache and rebuild:
   ```bash
   rm -rf .cache/
   python main.py cli  # Rebuilds cache
   ```

#### Issue: OpenAI Rate Limit

**Debug Steps**:
1. Check current usage: https://platform.openai.com/usage
2. Add retry logic:
   ```python
   from openai import RateLimitError
   import time

   def get_embedding_with_retry(self, text: str, max_retries=3):
       for attempt in range(max_retries):
           try:
               return self._get_embedding(text)
           except RateLimitError:
               if attempt < max_retries - 1:
                   time.sleep(2 ** attempt)  # Exponential backoff
               else:
                   raise
   ```

---

## Best Practices

### Code Organization

#### Agent Design Principles

1. **Single Responsibility**: Each agent does one thing well
2. **Consistent Interface**: All agents have similar constructor and methods
3. **Configuration-Driven**: Use `config.json` for tunable parameters
4. **Comprehensive Logging**: Log inputs, decisions, and outputs

#### Good Agent Structure

```python
class MyAgent:
    def __init__(self, config_path="config.json"):
        # 1. Load config
        # 2. Initialize dependencies
        # 3. Log initialization
        pass

    def _log(self, message: str):
        # Standardized logging
        pass

    def _private_helper(self):
        # Internal helper methods (prefixed with _)
        pass

    def public_action(self, input_data):
        # Public API method
        try:
            # Process
            # Log
            # Return
            pass
        except Exception as e:
            # Log error
            # Return graceful fallback
            pass
```

### Error Handling

#### Fail Gracefully

```python
# Good: Graceful fallback
def find_answer(self, query: str) -> Optional[Dict]:
    try:
        result = self._search(query)
        return result
    except Exception as e:
        self._log(f"Error: {str(e)}")
        return None  # Caller can handle None

# Bad: Crash
def find_answer(self, query: str) -> Dict:
    result = self._search(query)  # May crash
    return result  # Never reached if error
```

#### Context in Errors

```python
# Good: Detailed error context
try:
    embedding = self._get_embedding(text)
except Exception as e:
    self._log(f"Error embedding text (length={len(text)}): {str(e)}")
    return None

# Bad: Generic error
except Exception as e:
    print("Error")
    return None
```

### Performance Optimization

#### Cache Aggressively

```python
# Cache frequently accessed data
class FAQAgent:
    def __init__(self):
        self.faq_embeddings = self._embed_faqs()  # Cache at init
        self._embedding_cache = {}  # Runtime cache

    def _get_embedding(self, text: str):
        if text in self._embedding_cache:
            return self._embedding_cache[text]

        embedding = self.client.embeddings.create(...)
        self._embedding_cache[text] = embedding
        return embedding
```

#### Batch API Calls

```python
# Good: Batch embeddings
def _embed_faqs(self, faqs: List[str]):
    # OpenAI supports batching up to 2048 texts
    batch_size = 100
    all_embeddings = []

    for i in range(0, len(faqs), batch_size):
        batch = faqs[i:i + batch_size]
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=batch  # Batch request
        )
        all_embeddings.extend([r.embedding for r in response.data])

    return all_embeddings

# Bad: Individual calls
def _embed_faqs(self, faqs: List[str]):
    return [self._get_embedding(faq) for faq in faqs]  # N API calls
```

### Security

#### Never Log Sensitive Data

```python
# Good: Redact sensitive info
self._log(f"Processing query (length={len(query)})")

# Bad: Logs PII
self._log(f"Query from user John Doe: {query}")
```

#### Validate Inputs

```python
def process(self, query: str) -> Dict:
    # Validate
    if not query or not query.strip():
        return {"error": "Empty query"}

    if len(query) > 1000:
        return {"error": "Query too long"}

    # Process
    ...
```

---

## Deployment

### Production Checklist

- [ ] Set `OPENAI_API_KEY` in environment variables (not code)
- [ ] Configure logging to file (not console)
- [ ] Add API authentication (API keys, OAuth)
- [ ] Implement rate limiting
- [ ] Set up monitoring and alerting
- [ ] Configure HTTPS/TLS
- [ ] Set up database for query history (optional)
- [ ] Configure CORS for web API
- [ ] Add health check endpoints
- [ ] Set up log rotation
- [ ] Configure backup for FAQ data
- [ ] Test cache invalidation

### Docker Deployment

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create data directories
RUN mkdir -p data/documents logs .cache

# Expose ports
EXPOSE 8000 8501

# Run application
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  chatbot:
    build: .
    ports:
      - "8501:8501"  # Streamlit
      - "8000:8000"  # FastAPI
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./.cache:/app/.cache
    restart: unless-stopped
```

Deploy:

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Cloud Deployment

#### AWS EC2

```bash
# SSH into EC2 instance
ssh -i key.pem ubuntu@<instance-ip>

# Clone repo
git clone <repo-url>
cd chatbot_project

# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
echo "OPENAI_API_KEY=sk-..." > .env

# Run with screen (keeps running after logout)
screen -S chatbot
streamlit run app.py
# Ctrl+A, D to detach
```

#### Heroku

```bash
# Install Heroku CLI
brew install heroku/brew/heroku

# Login
heroku login

# Create app
heroku create my-chatbot

# Add buildpack
heroku buildpacks:set heroku/python

# Set environment
heroku config:set OPENAI_API_KEY=sk-...

# Deploy
git push heroku main

# Open
heroku open
```

Create `Procfile`:

```
web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0
```

---

## Contributing

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/my-new-feature

# Make changes
# Edit files...

# Stage and commit
git add .
git commit -m "Add my new feature"

# Push to remote
git push origin feature/my-new-feature

# Create pull request on GitHub
```

### Commit Message Convention

```
type(scope): short description

Longer description if needed.

Fixes #123
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `refactor`: Code refactoring
- `test`: Add tests
- `chore`: Maintenance

**Examples**:
```
feat(agents): add sentiment analysis agent
fix(cache): handle corrupted cache files gracefully
docs(api): update endpoint documentation
refactor(faq): improve similarity calculation
test(integration): add end-to-end tests
chore(deps): update dependencies
```

### Code Review Checklist

- [ ] Code follows PEP 8 style guide
- [ ] Functions have docstrings
- [ ] Type hints added where applicable
- [ ] Error handling implemented
- [ ] Logging added for key operations
- [ ] Tests written and passing
- [ ] Documentation updated
- [ ] No sensitive data in code or logs
- [ ] Configuration uses `config.json` not hardcoded

### Pull Request Template

```markdown
## Description
Brief description of changes.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
How did you test this?

## Checklist
- [ ] Code follows style guidelines
- [ ] Tests pass
- [ ] Documentation updated
- [ ] No new warnings
```

---

## Troubleshooting

### Common Development Issues

#### Import Errors

```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt

# Check Python path
python -c "import sys; print(sys.path)"
```

#### Port Already in Use

```bash
# Find process using port 8501
lsof -i :8501

# Kill process
kill -9 <PID>

# Or use different port
streamlit run app.py --server.port=8502
```

#### Streamlit Caching Issues

```bash
# Clear Streamlit cache
streamlit cache clear

# Or restart with --server.runOnSave=false
streamlit run app.py --server.runOnSave=false
```

---

## Resources

### Documentation
- [OpenAI API Docs](https://platform.openai.com/docs)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Streamlit Docs](https://docs.streamlit.io/)
- [FAISS Wiki](https://github.com/facebookresearch/faiss/wiki)

### Learning Resources
- [Multi-Agent Systems](https://www.deeplearning.ai/short-courses/ai-agents-in-langgraph/)
- [RAG Techniques](https://www.pinecone.io/learn/retrieval-augmented-generation/)
- [Prompt Engineering](https://platform.openai.com/docs/guides/prompt-engineering)

### Tools
- [OpenAI Playground](https://platform.openai.com/playground) - Test prompts
- [Postman](https://www.postman.com/) - API testing
- [DB Browser for SQLite](https://sqlitebrowser.org/) - If adding database

---

## FAQ

### How do I add a new FAQ?

Edit `data/faqs.json`:
```json
{
  "function": "HR",
  "question": "Your question?",
  "answer": "Your answer."
}
```

Restart the application.

### How do I adjust the FAQ matching threshold?

Edit `config.json`:
```json
{
  "thresholds": {
    "faq_similarity": 0.80
  }
}
```

Lower = more lenient, Higher = more strict.

### How do I clear the cache?

```bash
rm -rf .cache/
```

Application will rebuild on next startup.

### How do I see what queries users are asking?

```bash
grep "Query:" logs/agent_logs.txt
```

Or use the Admin dashboard → Analytics section.

### How do I backup my data?

```bash
# Backup FAQs
cp data/faqs.json data/faqs_backup_$(date +%Y%m%d).json

# Backup documents
tar -czf documents_backup_$(date +%Y%m%d).tar.gz data/documents/

# Backup logs
tar -czf logs_backup_$(date +%Y%m%d).tar.gz logs/
```

---

## Getting Help

- **Documentation**: Check `ARCHITECTURE.md` and `API_REFERENCE.md`
- **Issues**: Create an issue on GitHub with logs and error details
- **Logs**: Always check `logs/agent_logs.txt` first
- **Community**: [Link to community forum or Slack]

---

For architecture details, see `ARCHITECTURE.md`. For API reference, see `API_REFERENCE.md`.
