import time
from main import ChatbotOrchestrator

print("Testing cache performance...")
print("=" * 60)

# First run - creates cache
print("\n1. FIRST RUN (will create cache):")
print("   Starting timer...")
start = time.time()
bot1 = ChatbotOrchestrator()
end = time.time()
print(f"   Time taken: {end - start:.2f} seconds")
print(f"   Chunks loaded: {len(bot1.doc_agent.chunks)}")

# Second run - loads from cache
print("\n2. SECOND RUN (should load from cache):")
print("   Starting timer...")
start = time.time()
bot2 = ChatbotOrchestrator()
end = time.time()
print(f"   Time taken: {end - start:.2f} seconds")
print(f"   Chunks loaded: {len(bot2.doc_agent.chunks)}")

print("\n" + "=" * 60)
print("✅ Cache test complete\!")
print("\nCheck logs/agent_logs.txt for cache messages")
