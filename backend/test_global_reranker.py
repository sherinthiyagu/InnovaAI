from services.global_reranker import global_ollama_rerank


query = "crop disease detection using deep learning"


results = [
    {
        "title": "Crop Disease Detection Dataset",
        "description": "Crop leaf images for disease detection using deep learning and computer vision.",
        "source": "Kaggle"
    },
    {
        "title": "Plant Disease Detection Dataset",
        "description": "Plant and leaf disease images for disease detection research.",
        "source": "Kaggle"
    },
    {
        "title": "Potato Disease Detection Dataset",
        "description": "Images of healthy and diseased potato leaves for machine learning research.",
        "source": "Kaggle"
    },
    {
        "title": "High Quality Crop Disease Images for CNN",
        "description": "Crop disease image dataset designed for convolutional neural network training.",
        "source": "Kaggle"
    },
    {
        "title": "Cotton Leaf Disease Detection",
        "description": "Cotton leaf images containing different plant diseases for disease detection.",
        "source": "Kaggle"
    },
    {
        "title": "Rice Leaf Disease Classification",
        "description": "Rice leaf images categorized into different disease classes.",
        "source": "Kaggle"
    },
    {
        "title": "Indoor Plant Disease Dataset",
        "description": "Images of indoor plants with healthy and diseased conditions.",
        "source": "Kaggle"
    },
    {
        "title": "Deep Learning Rice Disease Dataset",
        "description": "Rice disease images and multimodal information for deep learning research.",
        "source": "Kaggle"
    },
    {
        "title": "Cashew Disease Detection Dataset",
        "description": "Cashew plant disease images for computer vision and disease detection.",
        "source": "Kaggle"
    },
    {
        "title": "Potato Leaf Disease Classification",
        "description": "Potato leaf disease images for classification using machine learning.",
        "source": "Kaggle"
    },
    {
        "title": "Crop Disease Prediction Research",
        "description": "Research data related to predicting crop diseases using machine learning.",
        "source": "Kaggle"
    },
    {
        "title": "Crop Leaf Disease Image Dataset",
        "description": "Leaf images collected from crops containing visible disease symptoms.",
        "source": "Kaggle"
    },
    {
        "title": "Alzheimer MRI Dataset",
        "description": "Brain MRI images for Alzheimer's disease analysis using deep learning.",
        "source": "Medical"
    },
    {
        "title": "Cat and Dog Image Dataset",
        "description": "Animal images for general image classification.",
        "source": "Kaggle"
    },
    {
        "title": "Stock Market Prediction Dataset",
        "description": "Historical stock market data for financial forecasting.",
        "source": "Finance"
    }
]

final_results = global_ollama_rerank(
    query=query,
    results=results,
    top_k=15
)


print("\n========== FINAL RESULTS ==========\n")

for i, result in enumerate(final_results, 1):

    print(
        f"{i}.",
        result.get("title"),
        "| Global Score:",
        result.get("global_semantic_score")
    )