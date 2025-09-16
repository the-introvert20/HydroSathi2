import os
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from typing import List, Dict, Tuple
import pickle
import re

class RAGSystem:
    """RAG system for unstructured text queries using embeddings and vector search"""
    
    def __init__(self, data_dir: str = ".", model_name: str = "all-MiniLM-L6-v2"):
        self.data_dir = data_dir
        self.model = SentenceTransformer(model_name)
        self.index = None
        self.chunks = []
        self.chunk_metadata = []
        self.index_file = os.path.join(data_dir, "faiss_index.bin")
        self.chunks_file = os.path.join(data_dir, "chunks.pkl")
        
        # Load or create index
        if os.path.exists(self.index_file) and os.path.exists(self.chunks_file):
            self.load_index()
        else:
            self.build_index()
    
    def chunk_text(self, text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
        """Split text into overlapping chunks"""
        sentences = re.split(r'[.!?]+', text)
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # If adding this sentence would exceed chunk size, save current chunk
            if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                # Keep some overlap
                words = current_chunk.split()
                if len(words) > overlap:
                    current_chunk = " ".join(words[-overlap:]) + " " + sentence
                else:
                    current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
            
        return chunks
    
    def build_index(self):
        """Build FAISS index from text data"""
        print("Building RAG index...")
        
        # Load text data
        text_file = os.path.join(self.data_dir, "single_comprehensive_water_dataset.txt")
        if not os.path.exists(text_file):
            print(f"Text file not found: {text_file}")
            return
            
        with open(text_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Split into chunks
        self.chunks = self.chunk_text(content)
        print(f"Created {len(self.chunks)} text chunks")
        
        # Create metadata for each chunk
        self.chunk_metadata = []
        for i, chunk in enumerate(self.chunks):
            # Extract topic/section if available
            topic = "General"
            if "TOPIC:" in chunk:
                topic_match = re.search(r'TOPIC:\s*([^\n]+)', chunk)
                if topic_match:
                    topic = topic_match.group(1).strip()
            elif "SECTION" in chunk:
                section_match = re.search(r'SECTION\s*\d+:\s*([^\n]+)', chunk)
                if section_match:
                    topic = section_match.group(1).strip()
            
            self.chunk_metadata.append({
                'chunk_id': i,
                'topic': topic,
                'length': len(chunk)
            })
        
        # Generate embeddings
        print("Generating embeddings...")
        embeddings = self.model.encode(self.chunks, show_progress_bar=True)
        
        # Build FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings.astype('float32'))
        
        # Save index and chunks
        self.save_index()
        print("RAG index built and saved successfully!")
    
    def save_index(self):
        """Save FAISS index and chunks to disk"""
        if self.index is not None:
            faiss.write_index(self.index, self.index_file)
        
        with open(self.chunks_file, 'wb') as f:
            pickle.dump({
                'chunks': self.chunks,
                'metadata': self.chunk_metadata
            }, f)
    
    def load_index(self):
        """Load FAISS index and chunks from disk"""
        try:
            self.index = faiss.read_index(self.index_file)
            
            with open(self.chunks_file, 'rb') as f:
                data = pickle.load(f)
                self.chunks = data['chunks']
                self.chunk_metadata = data['metadata']
            
            print(f"Loaded RAG index with {len(self.chunks)} chunks")
        except Exception as e:
            print(f"Error loading index: {e}")
            self.build_index()
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """Search for relevant chunks"""
        if self.index is None or not self.chunks:
            return []
        
        # Generate query embedding
        query_embedding = self.model.encode([query])
        faiss.normalize_L2(query_embedding)
        
        # Search
        scores, indices = self.index.search(query_embedding.astype('float32'), top_k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.chunks):
                results.append({
                    'chunk': self.chunks[idx],
                    'score': float(score),
                    'metadata': self.chunk_metadata[idx]
                })
        
        return results
    
    def get_context(self, query: str, max_context_length: int = 2000) -> str:
        """Get relevant context for a query"""
        results = self.search(query, top_k=10)
        
        context_parts = []
        current_length = 0
        
        for result in results:
            chunk = result['chunk']
            if current_length + len(chunk) <= max_context_length:
                context_parts.append(chunk)
                current_length += len(chunk)
            else:
                # Add partial chunk if there's space
                remaining_space = max_context_length - current_length
                if remaining_space > 100:  # Only add if significant space remains
                    context_parts.append(chunk[:remaining_space] + "...")
                break
        
        return "\n\n".join(context_parts)

class LanguageDetector:
    """Simple language detection for Hindi/English"""
    
    def __init__(self):
        # Hindi Unicode ranges
        self.hindi_ranges = [
            (0x0900, 0x097F),  # Devanagari
            (0xA8E0, 0xA8FF),  # Devanagari Extended
        ]
    
    def detect_language(self, text: str) -> str:
        """Detect if text is primarily Hindi or English"""
        hindi_chars = 0
        total_chars = 0
        
        for char in text:
            if char.isalpha():
                total_chars += 1
                char_code = ord(char)
                for start, end in self.hindi_ranges:
                    if start <= char_code <= end:
                        hindi_chars += 1
                        break
        
        if total_chars == 0:
            return "english"
        
        hindi_ratio = hindi_chars / total_chars
        return "hindi" if hindi_ratio > 0.3 else "english"
    
    def translate_to_english(self, text: str) -> str:
        """Translate Hindi text to English (placeholder)"""
        # In a real implementation, you would use Google Translate API
        # For now, return as-is
        return text
    
    def translate_to_hindi(self, text: str) -> str:
        """Translate English text to Hindi (placeholder)"""
        # In a real implementation, you would use Google Translate API
        # For now, return as-is
        return text
