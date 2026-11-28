import os
from dotenv import load_dotenv
import openai

load_dotenv(dotenv_path="d:/AiPersona/backend/.env", override=True)

key = os.getenv("GROQ_API_KEY")
c = openai.OpenAI(base_url="https://api.groq.com/openai/v1", api_key=key)
models = c.models.list()
for m in sorted(models.data, key=lambda x: x.id):
    print(m.id)
