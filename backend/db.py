import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
db = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))


def create_project(data: dict) -> dict:
    return db.table("projects").insert(data).execute().data[0]


def get_project(project_id: str) -> dict:
    return db.table("projects").select("*").eq("id", project_id).single().execute().data


def update_project(project_id: str, data: dict) -> dict:
    return db.table("projects").update(data).eq("id", project_id).execute().data[0]


def list_projects() -> list:
    return (
        db.table("projects")
        .select("id, name, status, score, created_at")
        .order("created_at", desc=True)
        .execute()
        .data
    )


# Quick connection test, runs only with: python db.py
if __name__ == "__main__":
    project = create_project({"name": "Test project", "transcript": "Hello"})
    print("Created:", project["id"])
    print("All projects:", list_projects())