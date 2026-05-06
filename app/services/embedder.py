from sentence_transformers import SentenceTransformer
from typing import List, Optional

class EmbedderService:
    _instance: Optional['EmbedderService'] = None
    _model: Optional[SentenceTransformer] = None

    @classmethod
    def get_instance(cls) -> 'EmbedderService':
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._model = SentenceTransformer('all-MiniLM-L6-v2')
        return cls._instance

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not self._model: return []
        embeddings = self._model.encode(texts, batch_size=32, show_progress_bar=False)
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        if not self._model: return []
        return self._model.encode([query])[0].tolist()

# USAGE EXAMPLE:
# embedder = EmbedderService.get_instance()
# vectors = embedder.embed_texts(["some text"])
