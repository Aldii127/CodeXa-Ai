from openai import OpenAI

# Ganti dengan API Key OpenRouter kamu
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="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",
)

completion = client.chat.completions.create(
    model="cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
    messages=[
        {
            "role": "user",
            "content": "Halo, jelaskan teori relativitas dengan bahasa sederhana."
        }
    ],
    extra_headers={
        "HTTP-Referer": "https://contohwebsite.com",  # Opsional
        "X-Title": "Chatbot AI Aldi"                 # Opsional
    }
)

print(completion.choices[0].message.content)
