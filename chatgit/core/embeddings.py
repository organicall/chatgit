"""Lightweight API-based embedding loader for ChatGIT (no PyTorch dependency)."""

import math
import os
from typing import List, Optional

import requests
from langchain_core.embeddings import Embeddings


def _l2_normalize(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0.0:
        return vec
    return [x / norm for x in vec]


def _pool_embedding(raw) -> List[float]:
    """Handle both 1D sentence vectors and 2D token-level matrices (mean pool)."""
    if not raw:
        return []
    if isinstance(raw[0], (int, float)):
        return _l2_normalize([float(x) for x in raw])
    num_tokens = len(raw)
    dim = len(raw[0])
    pooled = [0.0] * dim
    for tok in raw:
        for i, val in enumerate(tok):
            pooled[i] += float(val)
    return _l2_normalize([v / num_tokens for v in pooled])


class HFInferenceAPIEmbeddings(Embeddings):
    """Calls Hugging Face Inference API via HTTP (requests) with no PyTorch dependency."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
        api_token: Optional[str] = None,
        batch_size: int = 16,
        timeout: int = 60,
    ):
        self.model_name = model_name
        self.api_token = (
            api_token
            or os.getenv("HF_TOKEN")
            or os.getenv("HUGGINGFACEHUB_API_TOKEN")
        )
        if not self.api_token:
            raise ValueError(
                "HF_TOKEN environment variable is required for API-based embeddings. "
                "Create a free read-only token at https://huggingface.co/settings/tokens "
                "and add it as HF_TOKEN in your environment."
            )
        self.batch_size = batch_size
        self.timeout = timeout
        self.api_url = (
            f"https://router.huggingface.co/hf-inference/models/"
            f"{self.model_name}/pipeline/feature-extraction"
        )
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    def _request_batch(self, texts: List[str]) -> List[List[float]]:
        resp = requests.post(
            self.api_url,
            headers=self.headers,
            json={"inputs": texts, "options": {"wait_for_model": True}},
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"Hugging Face embedding API error ({resp.status_code}): {resp.text[:300]}"
            )
        data = resp.json()
        if not isinstance(data, list) or not data:
            raise RuntimeError(
                f"Unexpected Hugging Face embedding response: {str(data)[:300]}"
            )
        if isinstance(data[0], (int, float)):
            return [_pool_embedding(data)]
        return [_pool_embedding(item) for item in data]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        results: List[List[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = [
                t if t and t.strip() else " " for t in texts[i : i + self.batch_size]
            ]
            results.extend(self._request_batch(batch))
        return results

    def embed_query(self, text: str) -> List[float]:
        return self.embed_documents([text])[0]


def load_embedding_model(
    model_name: Optional[str] = None, device: str = "cpu"
) -> HFInferenceAPIEmbeddings:
    """Load lightweight API-based embedding model for vector search.

    The `device` argument is kept for backward compatibility and ignored.
    """
    _ = device
    if model_name is None:
        model_name = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    return HFInferenceAPIEmbeddings(model_name=model_name)
