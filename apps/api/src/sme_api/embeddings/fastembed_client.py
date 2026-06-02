"""Optional fastembed embedder — real ONNX semantic vectors, no torch.

bge-small-en-v1.5 is 384-dim (matches our fixed dim). fastembed downloads a small
ONNX model on first use and runs on CPU, so it's deployable without a GPU.
"""

from __future__ import annotations

from .base import Embedder


class FastEmbedEmbedder(Embedder):
    name = "fastembed"

    def __init__(self, model: str = "BAAI/bge-small-en-v1.5", dim: int = 384) -> None:
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "fastembed not installed. Run: pip install -e './apps/api[fastembed]'"
            ) from exc
        self.dim = dim
        self._model = TextEmbedding(model_name=model)

    def embed(self, texts: list[str]) -> list[list[float]]:
        # fastembed returns numpy arrays (already normalised for bge); to plain lists.
        return [v.tolist() for v in self._model.embed(texts)]
