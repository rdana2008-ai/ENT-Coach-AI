import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

if __name__ == "__main__":
    response = supabase.table("results").select("*").limit(1).execute()
    print("Supabase connection OK!")
    print(response.data)