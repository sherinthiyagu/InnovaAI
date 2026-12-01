from services.ollama_client import ollama_generate

response = ollama_generate(
    'Return exactly this JSON: {"status":"working"}',
    temperature=0.0
)

print("\nFINAL RESPONSE:")
print(response)