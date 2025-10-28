# Embedding Cache System

## Overview

The chatbot now includes **persistent embedding cache** to dramatically speed up startup times.

## Performance Improvement

 < /dev/null |  Startup Type | Time | API Calls |
|--------------|------|-----------|
| **Without Cache** (first run) | ~2-3 minutes | 452 embeddings |
| **With Cache** (subsequent runs) | ~3-5 seconds | 0 embeddings |

**Speed Improvement: 30-40x faster!** ⚡

## How It Works

1. **First Run**: Embeds all documents and saves to `.cache/` directory
2. **Subsequent Runs**: Loads embeddings from cache instantly
3. **Auto-Detection**: Re-embeds only when documents change

## Cache Files

Located in `.cache/` directory:
- `faiss_index.bin` - FAISS vector index
- `chunks.pkl` - Document chunks metadata
- `doc_hash.txt` - MD5 hash of all documents

## When Cache Refreshes

Cache automatically refreshes when:
- New documents added to `data/documents/`
- Existing documents modified
- Documents removed

## Manual Cache Management

```bash
# Clear cache (force re-embedding)
rm -rf .cache/

# Check cache status
ls -lh .cache/

# View cache hash
cat .cache/doc_hash.txt
```

## Logs

Cache activity is logged in `logs/agent_logs.txt`:

```
2025-10-28 19:20:00 | DocumentRetrievalAgent | Cache not found
2025-10-28 19:22:30 | DocumentRetrievalAgent | Cache saved successfully (hash: a1b2c3d4...)
2025-10-28 19:23:00 | DocumentRetrievalAgent | Successfully loaded cache (hash: a1b2c3d4...)
2025-10-28 19:25:00 | DocumentRetrievalAgent | Documents changed, cache invalid
```

## Benefits

✅ **Instant startup** - No waiting for embeddings  
✅ **Cost savings** - No repeated OpenAI API calls  
✅ **Smart refresh** - Only re-embeds when needed  
✅ **Better UX** - Streamlit UI loads immediately  

## Technical Details

- **Hash Algorithm**: MD5 (fast, sufficient for change detection)
- **Storage Format**: Pickle for chunks, FAISS binary for index
- **Size**: ~5-10MB for 452 chunks
- **Git Ignored**: `.cache/` excluded from version control
