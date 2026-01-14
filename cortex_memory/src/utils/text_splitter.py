import tiktoken
from typing import List

class TextSplitter:
    def __init__(self, model_name="gpt-4o-mini", chunk_size=500, overlap=50):
        self.tokenizer = tiktoken.encoding_for_model(model_name)
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split_text(self, text: str) -> List[str]:
        """
        Splits text into chunks that fit within the token limit, 
        preserving semantic continuity via overlap.
        """
        if not text:
            return []

        tokens = self.tokenizer.encode(text)
        total_tokens = len(tokens)
        
        if total_tokens <= self.chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < total_tokens:
            end = min(start + self.chunk_size, total_tokens)
            chunk_tokens = tokens[start:end]
            chunk_text = self.tokenizer.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # Move forward, respecting overlap
            start += (self.chunk_size - self.overlap)
        
        return chunks