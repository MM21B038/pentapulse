"""
LLM based provided schema based parser
"""

from typing import Union, List, Optional
import numpy as np
from langchain_core.documents import Document
from composer.embedmodel import EmbedModel

def reduce_dim_1d(vector: np.ndarray, dim: int, dtype=np.dtype) -> np.ndarray:
    """
    vector reducing dimension
    """
    arr = np.array(vector, dtype=dtype)
    truncated = arr[:dim]
    norm = np.linalg.norm(truncated)
    return truncated / norm if norm > 0 else truncated

def reduce_dim_2d(vector: np.ndarray, dim: int, dtype=np.dtype) -> np.ndarray:
    """
    2d array reducing dimension of each vector
    """
    arr = np.array(vector, dtype=dtype)
    truncated = arr[:, :dim]
    norms = np.linalg.norm(truncated, axis=1, keepdims=True)
    return np.where(norms > 0, truncated / norms, truncated)

class Vector:
    """
    Embedding Generator
    """
    def __init__(self,
        model: EmbedModel, 
        dim: Optional[int] = None,
        dtype: np.dtype = np.float32,
    ):
        self.model = model.connect()
        self.dim = dim
        self.dtype = dtype

    async def aembed(self, doc: Union[Document, List[Document]]):
        """
        async invoke function
        """

        if isinstance(doc, Document):
            vector = np.array(await self.model.aembed_query(doc.page_content), dtype=self.dtype)
            if self.dim is not None:
                return reduce_dim_1d(vector, self.dim, self.dtype)
            return vector
        vector = np.array(
            await self.model.aembed_documents([d.page_content for d in doc]),
            dtype=self.dtype
        )
        if self.dim is not None:
            return reduce_dim_2d(vector, self.dim, self.dtype)
        return vector

    async def embed(self, doc: Union[Document, List[Document]]):
        """
        sync invoke function
        """

        if isinstance(doc, Document):
            vector = np.array(self.model.embed_query(doc.page_content), dtype=self.dtype)
            if self.dim is not None:
                return reduce_dim_1d(vector, self.dim, self.dtype)
            return vector
        vector = np.array(
            self.model.embed_documents([d.page_content for d in doc]),
            dtype=self.dtype
        )
        if self.dim is not None:
            return reduce_dim_2d(vector, self.dim, self.dtype)
        return vector
