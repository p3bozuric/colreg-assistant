from datetime import datetime, timezone
from loguru import logger
from src.services.supabase_client import get_supabase


def save_message(session_id: str, role: str, content: str):
    """
    Save a message to chat history in Supabase.

    Args:
        session_id: Unique session identifier
        role: Message role ('user' or 'assistant')
        content: Message content
    """
    try:
        data = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        get_supabase().table("chat_history").insert(data).execute()
        logger.info(f"Saved {role} message for session {session_id}")

    except Exception as e:
        # Don't fail the response if history saving fails
        logger.error(f"Error saving message: {e}")


def load_session_history(session_id: str, limit: int = 10) -> list[dict]:
    """
    Load chat history for a session from Supabase.

    Args:
        session_id: Unique session identifier
        limit: Maximum number of messages to load (the most recent ones)

    Returns:
        The most recent messages, oldest first
    """
    try:
        response = (
            get_supabase().table("chat_history")
            .select("role, content, timestamp")
            .eq("session_id", session_id)
            .order("timestamp", desc=True)
            .limit(limit)
            .execute()
        )

        # Newest N were fetched; hand them back in conversation order.
        messages = list(reversed(response.data))
        logger.info(f"Loaded {len(messages)} messages for session {session_id}")
        return messages

    except Exception as e:
        logger.error(f"Error loading session history: {e}")
        return []


def format_history_for_llm(messages: list[dict]) -> list[dict]:
    """
    Format chat history for LLM consumption.

    Args:
        messages: List of message dicts from Supabase

    Returns:
        List of formatted messages for LLM
    """
    return [{"role": msg["role"], "content": msg["content"]} for msg in messages]
