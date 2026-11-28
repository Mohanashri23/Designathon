import os
from dotenv import load_dotenv

load_dotenv(dotenv_path="d:/AiPersona/.env", override=True)
load_dotenv(dotenv_path="d:/AiPersona/backend/.env", override=True)

key = os.getenv("XAI_API_KEY", "NOT SET")
print("KEY:", key[:20], "..." if len(key) > 20 else "")
print("PROVIDER:", os.getenv("LLM_PROVIDER"))
print("MODEL:", os.getenv("LLM_MODEL"))
print("MOCK:", os.getenv("LLM_MOCK"))
