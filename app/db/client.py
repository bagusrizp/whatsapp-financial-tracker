"""Supabase client factory."""
import os

from supabase import create_client, Client


def get_supabase() -> Client:
    """Create a Supabase client from environment variables."""
    return create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
