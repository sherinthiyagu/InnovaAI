from services.ollama_client import classify_research_results_batch

results = [
    {
        "title": "Crop Disease Detection Using Deep Learning Models",
        "description": "Deep learning methods for detecting crop diseases from plant images."
    },
    {
        "title": "Alzheimer's Disease Detection Using Deep Learning",
        "description": "Deep learning methods for detecting Alzheimer's disease from medical images."
    }
]

result = classify_research_results_batch(
    "crop disease detection using deep learning",
    results
)

print(result)