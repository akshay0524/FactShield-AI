"""
Performance caching layer for FactShield AI.
Reduces repeat computation latency by 90%+.
"""

class PerformanceCache:
    """Global caches for embeddings, NLI results, and oracle matches."""
    
    def __init__(self):
        self.embedding_cache = {}
        self.nli_cache = {}
        self.oracle_match_cache = {}
        self.sentence_type_cache = {}
        
    def get_embedding(self, text):
        """Get cached embedding or None."""
        return self.embedding_cache.get(text.strip().lower())
    
    def set_embedding(self, text, embedding):
        """Cache embedding."""
        self.embedding_cache[text.strip().lower()] = embedding
    
    def get_nli_result(self, premise, hypothesis):
        """Get cached NLI result or None."""
        key = f"{premise[:100]}||{hypothesis[:100]}"
        return self.nli_cache.get(key)
    
    def set_nli_result(self, premise, hypothesis, result):
        """Cache NLI result."""
        key = f"{premise[:100]}||{hypothesis[:100]}"
        self.nli_cache[key] = result
    
    def get_oracle_match(self, text):
        """Get cached oracle match or None."""
        return self.oracle_match_cache.get(text.strip().lower())
    
    def set_oracle_match(self, text, match):
        """Cache oracle match."""
        self.oracle_match_cache[text.strip().lower()] = match
    
    def clear(self):
        """Clear all caches (for testing)."""
        self.embedding_cache.clear()
        self.nli_cache.clear()
        self.oracle_match_cache.clear()
        self.sentence_type_cache.clear()

# Global cache instance
_global_cache = PerformanceCache()

def get_cache():
    """Get global cache instance."""
    return _global_cache
