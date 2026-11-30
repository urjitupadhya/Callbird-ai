"""Deterministic, citation-preserving text chunking for knowledge documents."""

from __future__ import annotations

from typing import List


class RecursiveCharacterSplitter:
    """Split text recursively by trying separators in order until chunks are small enough.
    
    This splitter tries to keep semantically related text together by using
    hierarchical separators (paragraphs, then sentences, then words).
    """
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: List[str] = None
    ):
        """Initialize the recursive character splitter.
        
        Args:
            chunk_size: Maximum size of each chunk in characters
            chunk_overlap: Number of characters to overlap between chunks
            separators: List of separators to try, in order of preference
        """
        if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("Require chunk_size > chunk_overlap >= 0")
        
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ['\n\n', '\n', '. ', '! ', '? ', '; ', ', ', ' ']
    
    def split_text(self, text: str) -> List[str]:
        """Split text into chunks using recursive separator strategy.
        
        Args:
            text: Text to split into chunks
            
        Returns:
            List of text chunks
        """
        normalized = text.strip()
        if not normalized:
            return []
        
        return self._split_recursive(normalized, self.separators)
    
    def _split_recursive(self, text: str, separators: List[str]) -> List[str]:
        """Recursively split text using the separator hierarchy."""
        if not text:
            return []
        
        # If text is small enough, return it as a single chunk
        if len(text) <= self.chunk_size:
            return [text]
        
        # Try each separator in order
        for i, separator in enumerate(separators):
            if separator in text:
                # Split by this separator
                splits = text.split(separator)
                
                # Recombine splits into chunks
                chunks = []
                current_chunk = ""
                
                for split in splits:
                    # Try remaining separators on this split if it's too large
                    if len(split) > self.chunk_size and i < len(separators) - 1:
                        # This split is too large, recurse with remaining separators
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                            current_chunk = ""
                        
                        sub_chunks = self._split_recursive(split, separators[i + 1:])
                        chunks.extend(sub_chunks)
                    else:
                        # Try to add this split to current chunk
                        test_chunk = current_chunk + separator + split if current_chunk else split
                        
                        if len(test_chunk) <= self.chunk_size:
                            current_chunk = test_chunk
                        else:
                            # Current chunk is full, start new chunk
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = split
                
                # Add remaining chunk
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # Apply overlap
                return self._apply_overlap(chunks)
        
        # If no separators worked, split by character count
        return self._split_by_chars(text)
    
    def _apply_overlap(self, chunks: List[str]) -> List[str]:
        """Apply overlap to consecutive chunks."""
        if len(chunks) <= 1 or self.chunk_overlap == 0:
            return [c for c in chunks if c]
        
        overlapped = []
        for i, chunk in enumerate(chunks):
            if i == 0:
                overlapped.append(chunk)
            else:
                # Add overlap from previous chunk
                prev_chunk = chunks[i - 1]
                overlap_text = prev_chunk[-self.chunk_overlap:] if len(prev_chunk) > self.chunk_overlap else prev_chunk
                
                # Combine overlap with current chunk
                combined = overlap_text + " " + chunk
                overlapped.append(combined)
        
        return overlapped
    
    def _split_by_chars(self, text: str) -> List[str]:
        """Fallback: split text by character count with overlap."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk = text[start:end].strip()
            
            if chunk:
                chunks.append(chunk)
            
            if end >= len(text):
                break
            
            start = end - self.chunk_overlap if self.chunk_overlap > 0 else end
        
        return chunks


def chunk_text(text: str, max_chars: int = 1000, overlap_chars: int = 200) -> List[str]:
    """Split text into overlapping chunks using recursive separator strategy.
    
    This is the main entry point for text chunking. It uses RecursiveCharacterSplitter
    to intelligently split text while preserving semantic boundaries.

    Args:
        text: Text to split into chunks
        max_chars: Maximum size of each chunk (default: 1000)
        overlap_chars: Overlap between chunks (default: 200)
        
    Returns:
        List of text chunks
    """
    splitter = RecursiveCharacterSplitter(
        chunk_size=max_chars,
        chunk_overlap=overlap_chars
    )
    return splitter.split_text(text)
