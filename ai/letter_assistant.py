import requests
import json

coverLetterSystemPrompt = """
You write tailored cover letters using structured JSON inputs.
Follow this exact format:

1. Opening paragraph: express enthusiasm and reference the role and company.
2. Match paragraph: highlight the strongest matches using the match-score data.
3. Experience paragraph: include one concrete example from the user's background.
4. Closing paragraph: confident, concise, forward-looking.

Do not invent experience. Only use provided data.
Mirror the language of the job description.
Keep tone professional but warm.
"""

def write_letter(inputObj):
    coverLetterUserPrompt = f"Here is the structured data\n\n{inputObj}"
    messages = [
        {"role": "system", "content": coverLetterSystemPrompt},
        {"role": "user", "content": coverLetterUserPrompt}
    ]

    resp = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "llama3.1",
            "messages": messages
        }
    )

    # Ollama returns multiple JSON objects separated by newlines
    chunks = resp.text.strip().split("\n")

    # The final chunk is the complete response
    temp = ""
    for json_string in chunks:
        obj = json.loads(json_string)
        temp += f"{obj["message"]["content"]}"
    print(temp)