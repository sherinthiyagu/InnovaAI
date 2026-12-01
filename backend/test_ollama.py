from services.ollama_client import ollama_generate
import time

prompt = """
Classify this title as relevant to "crop disease detection using deep learning".

Title:
Crop Disease Detection Using Deep Learning Models

Return ONLY this JSON:
{"relevant": true, "score": 95}
"""

t = time.time()

result = ollama_generate(
    prompt,
    temperature=0
)

print("TIME:", round(time.time() - t, 2))
print("RESULT:", result)