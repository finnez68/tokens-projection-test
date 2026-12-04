from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="not-needed-for-local-test",
)

stream = client.chat.completions.create(
    model="local-model",
    messages=[{"role": "user", "content": "Write a short greeting."}],
    stream=True,
)

for chunk in stream:
    text = chunk.choices[0].delta.content
    if text:
        print(text, end="", flush=True)

print()
