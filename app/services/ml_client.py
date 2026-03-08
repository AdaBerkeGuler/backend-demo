from __future__ import annotations

from typing import List, Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import settings


class MLServiceClient:
    def __init__(self) -> None:
        self.base_url = settings.ML_SERVICE_URL
        self.timeout = 30.0

    async def extract_embedding(self, image_bytes: bytes) -> Optional[List[float]]:
        """
        Send image to ML service, receive face embedding vector.
        Returns None if no face detected.
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/embed",
                    files={"image": ("capture.jpg", image_bytes, "image/jpeg")},
                )
                if response.status_code == 200:
                    return response.json().get("embedding")
                if response.status_code == 422:
                    return None
                response.raise_for_status()
                return None
        except httpx.TimeoutException:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Face recognition service timed out",
            )
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Face recognition service unavailable",
            )

    async def compare_embeddings(
        self,
        query_embedding: List[float],
        reference_embeddings: List[List[float]],
    ) -> float:
        """
        Compute max cosine similarity between query and reference embeddings.
        Returns similarity score in [0, 1].
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/compare",
                    json={"query": query_embedding, "references": reference_embeddings},
                )
                response.raise_for_status()
                return float(response.json()["similarity"])
        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Face recognition service unavailable",
            )

    async def check_liveness(self, image_bytes: bytes) -> bool:
        """Anti-spoofing liveness check. Returns True if face appears live."""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/liveness",
                    files={"image": ("capture.jpg", image_bytes, "image/jpeg")},
                )
                if response.status_code == 200:
                    return bool(response.json().get("is_live", False))
                return False
        except httpx.RequestError:
            return True  # fail open — liveness is best-effort


ml_client = MLServiceClient()
