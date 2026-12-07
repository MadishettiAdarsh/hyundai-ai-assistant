"""Database and storage repositories backed by Supabase PostgreSQL, pgvector, and Storage."""

from typing import Any, Dict, List, Optional
from supabase import Client

from core.logging import logger


class ProfileRepository:
    def __init__(self, client: Client):
        self.client = client

    def ensure_profile(self, user_id: str, email: str = "", full_name: str = "") -> None:
        """Ensure a profile row exists for the authenticated user."""
        existing = (
            self.client.table("profiles")
            .select("id")
            .eq("id", user_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            return
        self.client.table("profiles").insert(
            {
                "id": user_id,
                "email": email or f"{user_id}@user.local",
                "full_name": full_name or "",
            }
        ).execute()


class DocumentRepository:
    def __init__(self, client: Client, storage_bucket: str = "hyundai-brochures"):
        self.client = client
        self.storage_bucket = storage_bucket

    def find_duplicate(self, user_id: str, file_hash: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("documents")
            .select("*")
            .eq("user_id", user_id)
            .eq("file_hash", file_hash)
            .neq("processing_status", "failed")
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def create_document(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        res = self.client.table("documents").insert(payload).execute()
        if not res.data:
            raise RuntimeError("Failed to create document record.")
        return res.data[0]

    def update_document(
        self, document_id: str, user_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("documents")
            .update(updates)
            .eq("id", document_id)
            .eq("user_id", user_id)
            .execute()
        )
        return res.data[0] if res.data else None

    def list_documents(
        self,
        user_id: str,
        vehicle_model: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = (
            self.client.table("documents")
            .select("*")
            .eq("user_id", user_id)
            .order("upload_timestamp", desc=True)
        )
        if vehicle_model:
            query = query.ilike("vehicle_model", f"%{vehicle_model}%")
        if status:
            query = query.eq("processing_status", status)
        if search:
            query = query.or_(
                f"original_filename.ilike.%{search}%,vehicle_model.ilike.%{search}%"
            )
        res = query.execute()
        return res.data or []

    def get_document(self, document_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("documents")
            .select("*")
            .eq("id", document_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_document_chunks_preview(
        self, document_id: str, user_id: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        res = (
            self.client.table("document_chunks")
            .select("id, document_id, vehicle_model, page_number, chunk_number, content, metadata")
            .eq("document_id", document_id)
            .eq("user_id", user_id)
            .order("chunk_number", desc=False)
            .limit(limit)
            .execute()
        )
        return res.data or []

    def insert_chunks(self, chunks: List[Dict[str, Any]], batch_size: int = 50) -> int:
        if not chunks:
            return 0
        total = 0
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            self.client.table("document_chunks").insert(batch).execute()
            total += len(batch)
        return total

    def delete_chunks_by_document(self, document_id: str, user_id: str) -> None:
        (
            self.client.table("document_chunks")
            .delete()
            .eq("document_id", document_id)
            .eq("user_id", user_id)
            .execute()
        )

    def delete_document_record(self, document_id: str, user_id: str) -> bool:
        res = (
            self.client.table("documents")
            .delete()
            .eq("id", document_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(res.data)

    def get_user_vehicle_models(self, user_id: str) -> List[Dict[str, Any]]:
        res = self.client.rpc(
            "get_user_vehicle_models", {"target_user_id": user_id}
        ).execute()
        return res.data or []

    def upload_pdf_to_storage(self, storage_path: str, file_bytes: bytes) -> None:
        self.client.storage.from_(self.storage_bucket).upload(
            path=storage_path,
            file=file_bytes,
            file_options={"content-type": "application/pdf", "upsert": "true"},
        )

    def download_pdf_from_storage(self, storage_path: str) -> bytes:
        return self.client.storage.from_(self.storage_bucket).download(storage_path)

    def delete_pdf_from_storage(self, storage_path: str) -> None:
        try:
            self.client.storage.from_(self.storage_bucket).remove([storage_path])
        except Exception as exc:
            logger.warning("Failed to remove file from storage (%s): %s", storage_path, exc)


class VectorSearchRepository:
    def __init__(self, client: Client):
        self.client = client

    def match_chunks(
        self,
        user_id: str,
        query_embedding: List[float],
        match_threshold: float = 0.25,
        match_count: int = 10,
        vehicle_models: Optional[List[str]] = None,
        document_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "query_embedding": query_embedding,
            "match_threshold": match_threshold,
            "match_count": match_count,
            "filter_user_id": user_id,
            "filter_vehicle_models": vehicle_models or None,
            "filter_document_ids": document_ids or None,
        }
        res = self.client.rpc("match_document_chunks", params).execute()
        return res.data or []


class ConversationRepository:
    def __init__(self, client: Client):
        self.client = client

    def create_conversation(self, user_id: str, title: str) -> Dict[str, Any]:
        res = (
            self.client.table("conversations")
            .insert({"user_id": user_id, "title": title[:120]})
            .execute()
        )
        if not res.data:
            raise RuntimeError("Failed to create conversation.")
        return res.data[0]

    def list_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        res = (
            self.client.table("conversations")
            .select("*")
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []

    def get_conversation(
        self, conversation_id: str, user_id: str
    ) -> Optional[Dict[str, Any]]:
        res = (
            self.client.table("conversations")
            .select("*")
            .eq("id", conversation_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def touch_conversation(self, conversation_id: str, user_id: str) -> None:
        self.client.table("conversations").update({"updated_at": "now()"}).eq(
            "id", conversation_id
        ).eq("user_id", user_id).execute()

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        res = (
            self.client.table("conversations")
            .delete()
            .eq("id", conversation_id)
            .eq("user_id", user_id)
            .execute()
        )
        return bool(res.data)

    def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
        citations: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        res = (
            self.client.table("chat_messages")
            .insert(
                {
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "role": role,
                    "content": content,
                    "citations": citations or [],
                    "metadata": metadata or {},
                }
            )
            .execute()
        )
        if not res.data:
            raise RuntimeError("Failed to save chat message.")
        return res.data[0]

    def get_messages(
        self, conversation_id: str, user_id: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        res = (
            self.client.table("chat_messages")
            .select("*")
            .eq("conversation_id", conversation_id)
            .eq("user_id", user_id)
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        return res.data or []
