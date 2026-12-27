"""Single shared Supabase client."""

from supabase import create_client, Client
from src.config import get_settings


_client: Client | None = None


def get_supabase() -> Client:
    """Get or create the Supabase client (lazy, so serverless cold starts stay cheap)."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = create_client(settings.supabase_url, settings.supabase_key)
    return _client
