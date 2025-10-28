import json
import os
from datetime import datetime
from typing import List, Dict, Any
import numpy as np
from PyPDF2 import PdfReader
from openai import OpenAI
import faiss
from html.parser import HTMLParser
import re
import hashlib
import pickle


class DocumentRetrievalAgent:
    def __init__(self, config_path="config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        self.log_path = self.config["paths"]["logs"]
        self.documents_path = self.config["paths"]["documents"]
        self.top_k = self.config["thresholds"]["top_k_docs"]
        self.cache_dir = ".cache"
        self.cache_index_path = os.path.join(self.cache_dir, "faiss_index.bin")
        self.cache_chunks_path = os.path.join(self.cache_dir, "chunks.pkl")
        self.cache_hash_path = os.path.join(self.cache_dir, "doc_hash.txt")
        
        api_key = os.getenv("OPENAI_API_KEY") or self.config["openai"]["api_key"]
        self.client = OpenAI(api_key=api_key)
        self.embedding_model = self.config["openai"]["embedding_model"]
        
        self.chunks = []
        self.index = None
        
        os.makedirs(self.cache_dir, exist_ok=True)
        
        if os.path.exists(self.documents_path) and os.listdir(self.documents_path):
            if self._load_from_cache():
                self._log(f"Loaded {len(self.chunks)} chunks from cache")
            else:
                self._process_documents()
                self._save_to_cache()
        else:
            self._log("No documents found in documents folder")
        
        self._log(f"DocumentRetrievalAgent initialized with {len(self.chunks)} chunks")
    
    def _log(self, message: str):
        with open(self.log_path, "a") as f:
            f.write(f"{datetime.now()} | DocumentRetrievalAgent | {message}\n")
    
    def _get_documents_hash(self) -> str:
        file_hashes = []
        for filename in sorted(os.listdir(self.documents_path)):
            file_path = os.path.join(self.documents_path, filename)
            if os.path.isfile(file_path):
                with open(file_path, 'rb') as f:
                    file_hash = hashlib.md5(f.read()).hexdigest()
                    file_hashes.append(f"{filename}:{file_hash}")
        return hashlib.md5("|".join(file_hashes).encode()).hexdigest()
    
    def _load_from_cache(self) -> bool:
        try:
            if not all([
                os.path.exists(self.cache_index_path),
                os.path.exists(self.cache_chunks_path),
                os.path.exists(self.cache_hash_path)
            ]):
                self._log("Cache not found")
                return False
            
            with open(self.cache_hash_path, 'r') as f:
                cached_hash = f.read().strip()
            
            current_hash = self._get_documents_hash()
            
            if cached_hash != current_hash:
                self._log("Documents changed, cache invalid")
                return False
            
            with open(self.cache_chunks_path, 'rb') as f:
                self.chunks = pickle.load(f)
            
            self.index = faiss.read_index(self.cache_index_path)
            
            self._log(f"Successfully loaded cache (hash: {current_hash[:8]}...)")
            return True
            
        except Exception as e:
            self._log(f"Error loading cache: {str(e)}")
            return False
    
    def _save_to_cache(self):
        try:
            faiss.write_index(self.index, self.cache_index_path)
            
            with open(self.cache_chunks_path, 'wb') as f:
                pickle.dump(self.chunks, f)
            
            doc_hash = self._get_documents_hash()
            with open(self.cache_hash_path, 'w') as f:
                f.write(doc_hash)
            
            self._log(f"Cache saved successfully (hash: {doc_hash[:8]}...)")
            
        except Exception as e:
            self._log(f"Error saving cache: {str(e)}")
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        try:
            reader = PdfReader(pdf_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            self._log(f"Error reading PDF {pdf_path}: {str(e)}")
            return ""
    
    def _extract_text_from_html(self, html_path: str) -> str:
        try:
            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'windows-1252', 'cp1252']
            html_content = None
            
            for encoding in encodings:
                try:
                    with open(html_path, 'r', encoding=encoding) as f:
                        html_content = f.read()
                    self._log(f"Successfully read {html_path} with {encoding} encoding")
                    break
                except UnicodeDecodeError:
                    continue
            
            if html_content is None:
                with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
                    html_content = f.read()
                self._log(f"Read {html_path} with utf-8 and ignored errors")
            
            text = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
            
            return text
        except Exception as e:
            self._log(f"Error reading HTML {html_path}: {str(e)}")
            return ""
    
    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            if chunk.strip():
                chunks.append(chunk)
        return chunks
    
    def _get_embedding(self, text: str) -> List[float]:
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def _process_documents(self):
        all_text_chunks = []
        
        for filename in os.listdir(self.documents_path):
            file_path = os.path.join(self.documents_path, filename)
            
            if filename.endswith(".pdf"):
                self._log(f"Processing PDF: {filename}")
                text = self._extract_text_from_pdf(file_path)
                chunks = self._chunk_text(text)
                
                for chunk in chunks:
                    all_text_chunks.append({
                        "text": chunk,
                        "source": filename
                    })
            
            elif filename.endswith((".html", ".xhtml", ".htm")):
                self._log(f"Processing HTML/XHTML: {filename}")
                text = self._extract_text_from_html(file_path)
                chunks = self._chunk_text(text)
                
                for chunk in chunks:
                    all_text_chunks.append({
                        "text": chunk,
                        "source": filename
                    })
        
        if not all_text_chunks:
            self._log("No text chunks extracted from documents")
            return
        
        self.chunks = all_text_chunks
        
        embeddings = []
        for i, chunk in enumerate(self.chunks):
            if i % 10 == 0:
                self._log(f"Embedding chunk {i+1}/{len(self.chunks)}")
            embedding = self._get_embedding(chunk["text"])
            embeddings.append(embedding)
        
        embeddings_array = np.array(embeddings).astype('float32')
        
        dimension = embeddings_array.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings_array)
        
        self._log(f"FAISS index created with {self.index.ntotal} vectors")
    
    def retrieve(self, query: str) -> List[Dict[str, Any]]:
        if not self.index or len(self.chunks) == 0:
            self._log("No documents available for retrieval")
            return []
        
        try:
            query_embedding = self._get_embedding(query)
            query_vector = np.array([query_embedding]).astype('float32')
            
            k = min(self.top_k, len(self.chunks))
            distances, indices = self.index.search(query_vector, k)
            
            results = []
            for i, idx in enumerate(indices[0]):
                results.append({
                    "text": self.chunks[idx]["text"],
                    "source": self.chunks[idx]["source"],
                    "distance": float(distances[0][i])
                })
            
            self._log(f"Retrieved {len(results)} chunks for query: '{query}'")
            return results
            
        except Exception as e:
            self._log(f"Error during retrieval: {str(e)}")
            return []