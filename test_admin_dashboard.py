import os
import sys
import json

print("Testing Admin Dashboard Components...")
print("=" * 60)

print("\n1. Checking required files...")
required_files = [
    "admin_dashboard.py",
    "config.json",
    "data/faqs.json",
    "logs/agent_logs.txt"
]

for file in required_files:
    exists = os.path.exists(file)
    status = "✓" if exists else "✗"
    print(f"   {status} {file}")

print("\n2. Testing data loading functions...")

try:
    with open("data/faqs.json", "r") as f:
        faqs = json.load(f)
    print(f"   ✓ Loaded {len(faqs)} FAQs")
    
    functions = set([faq["function"] for faq in faqs])
    print(f"   ✓ Functions: {', '.join(functions)}")
except Exception as e:
    print(f"   ✗ Error loading FAQs: {e}")

print("\n3. Testing document stats...")
try:
    docs_path = "data/documents"
    doc_count = len([f for f in os.listdir(docs_path) if not f.startswith('.')])
    print(f"   ✓ Found {doc_count} documents")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n4. Testing cache stats...")
cache_dir = ".cache"
if os.path.exists(cache_dir):
    cache_files = os.listdir(cache_dir)
    total_size = sum(os.path.getsize(os.path.join(cache_dir, f)) for f in cache_files)
    print(f"   ✓ Cache exists: {len(cache_files)} files, {total_size / (1024*1024):.2f} MB")
else:
    print("   ✓ No cache (will be created on first document load)")

print("\n5. Testing log analysis...")
try:
    with open("logs/agent_logs.txt", "r") as f:
        log_lines = f.readlines()
    
    queries = [line for line in log_lines if "Query:" in line]
    intents_faq = len([line for line in queries if "Intent: faq" in line])
    intents_doc = len([line for line in queries if "Intent: document" in line])
    
    print(f"   ✓ Total log entries: {len(log_lines)}")
    print(f"   ✓ Total queries: {len(queries)}")
    print(f"   ✓ FAQ intents: {intents_faq}")
    print(f"   ✓ Document intents: {intents_doc}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n6. Testing config...")
try:
    with open("config.json", "r") as f:
        config = json.load(f)
    
    print(f"   ✓ Model: {config['openai']['model']}")
    print(f"   ✓ Embedding: {config['openai']['embedding_model']}")
    print(f"   ✓ FAQ threshold: {config['thresholds']['faq_similarity']}")
    print(f"   ✓ Top K docs: {config['thresholds']['top_k_docs']}")
except Exception as e:
    print(f"   ✗ Error: {e}")

print("\n" + "=" * 60)
print("✅ Admin dashboard component test complete!")
print("\nTo run the admin dashboard:")
print("   streamlit run admin_dashboard.py --server.port 8502")
