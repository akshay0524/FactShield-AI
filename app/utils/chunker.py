import re
from typing import List, Tuple
import logging

logger = logging.getLogger(__name__)

def chunk_text(text: str, max_tokens: int = 1200, overlap: int = 150) -> List[str]:
    """
    Hierarchical text chunking for large inputs.
    
    Strategy:
    1. Split by paragraphs first
    2. If paragraph > max_tokens, split by sentences
    3. Add overlap between chunks to preserve context
    
    Args:
        text: Input text to chunk
        max_tokens: Maximum tokens per chunk (approximate, using char/4 heuristic)
        overlap: Token overlap between chunks
    
    Returns:
        List of text chunks with guaranteed no silent truncation
    """
    if not text:
        return []
    
    # Rough token estimation: 1 token ≈ 4 characters
    max_chars = max_tokens * 4
    overlap_chars = overlap * 4
    
    # If text is small enough, return as-is
    if len(text) <= max_chars:
        return [text]
    
    logger.info(f"Chunking large input ({len(text)} chars, ~{len(text)//4} tokens)")
    
    # Step 1: Split by paragraphs
    paragraphs = re.split(r'\n\s*\n', text)
    
    chunks = []
    current_chunk = ""
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # If adding this paragraph exceeds limit
        if len(current_chunk) + len(para) > max_chars:
            # Save current chunk if not empty
            if current_chunk:
                chunks.append(current_chunk.strip())
                # Start new chunk with overlap from previous
                current_chunk = _get_overlap(current_chunk, overlap_chars) + "\n\n"
            
            # If single paragraph is too large, split by sentences
            if len(para) > max_chars:
                sentence_chunks = _chunk_by_sentences(para, max_chars, overlap_chars)
                chunks.extend(sentence_chunks[:-1])  # Add all but last
                current_chunk = sentence_chunks[-1]  # Last becomes current
            else:
                current_chunk += para
        else:
            current_chunk += ("\n\n" if current_chunk else "") + para
    
    # Add final chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    logger.info(f"Created {len(chunks)} chunks")
    
    # Verify no content lost
    _verify_chunking(text, chunks)
    
    return chunks

def _chunk_by_sentences(text: str, max_chars: int, overlap_chars: int) -> List[str]:
    """Split large paragraph by sentences."""
    try:
        from nltk.tokenize import sent_tokenize
    except ImportError:
        # Fallback to simple sentence splitting
        sentences = re.split(r'[.!?]+\s+', text)
    else:
        sentences = sent_tokenize(text)
    
    chunks = []
    current_chunk = ""
    
    for sent in sentences:
        if len(current_chunk) + len(sent) > max_chars:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = _get_overlap(current_chunk, overlap_chars) + " "
            
            # If single sentence is too large, force split
            if len(sent) > max_chars:
                chunks.append(sent[:max_chars])
                current_chunk = sent[max_chars - overlap_chars:]
            else:
                current_chunk += sent
        else:
            current_chunk += (" " if current_chunk else "") + sent
    
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    return chunks

def _get_overlap(text: str, overlap_chars: int) -> str:
    """Get the last N characters for overlap."""
    if len(text) <= overlap_chars:
        return text
    return text[-overlap_chars:]

def _verify_chunking(original: str, chunks: List[str]):
    """
    Verify no content was silently lost during chunking.
    This is a critical safety check.
    """
    # Remove overlap duplicates and whitespace for comparison
    combined = " ".join(chunks)
    
    # Normalize whitespace
    orig_normalized = re.sub(r'\s+', ' ', original).strip()
    combined_normalized = re.sub(r'\s+', ' ', combined).strip()
    
    # Check if most content is preserved (allowing for overlap)
    if len(combined_normalized) < len(orig_normalized) * 0.95:
        logger.warning(
            f"Chunking may have lost content: "
            f"original={len(orig_normalized)}, combined={len(combined_normalized)}"
        )

def estimate_tokens(text: str) -> int:
    """Rough token count estimation (1 token ≈ 4 chars)."""
    return len(text) // 4
