import os

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

URL: str | None = os.getenv("SUPABASE_URL")
KEY: str | None = os.getenv("SUPABASE_KEY")

if not URL or not KEY:
    raise ValueError("Supabase key or url is missing") 

supabase:Client = create_client(URL, KEY)