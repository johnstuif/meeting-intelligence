import os
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

notion = Client(auth=os.getenv("NOTION_API_KEY"))
database_id = os.getenv("NOTION_DATABASE_ID")

notion.pages.create(
    parent={"database_id": database_id},
    properties={
        "Title": {
            "title": [
                {
                    "text": {
                        "content": "Test Page from Python"
                    }
                }
            ]
        }
    }
)

print("SUCCESS")

