from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()          # reads your key from .env
client = OpenAI()      # finds OPENAI_API_KEY automatically

response = client.responses.create(
    model="gpt-6-luna",
    input="Say hello to Alvin in one short sentence.",
)
print(response.output_text)
