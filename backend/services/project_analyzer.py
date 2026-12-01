
import json
import requests


def analyze_project(title: str, description: str):

    required_fields = [
        "problem_statement",
        "objectives",
        "domain",
        "core_topics",
        "related_topics",
        "technologies",
        "concepts",
        "research_phrases"
    ]

    array_fields = [
        "objectives",
        "core_topics",
        "related_topics",
        "technologies",
        "concepts",
        "research_phrases"
    ]

    prompt = f"""
Analyze this student project.

Title: {title}
Description: {description}

Return ONLY one valid JSON object.

Required structure:
{{
    "problem_statement": "string",
    "objectives": ["string"],
    "domain": "string",
    "core_topics": ["string"],
    "related_topics": ["string"],
    "technologies": ["string"],
    "concepts": ["string"],
    "research_phrases": ["string"]
}}

Rules:
- Include all 8 keys.
- Do not rename any key.
- All array fields must contain strings.
- research_phrases must contain at least 3 useful search phrases.
- Do not include markdown or explanations.
"""

    for attempt in range(2):

        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen3:4b",
                "messages": [
                    {
                        "role": "system",
                        "content": "Return only valid JSON matching the exact requested structure."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "stream": False,
                "format": "json",
                "think": False,
                "options": {
                    "temperature": 0,
                    "num_predict": 700
                }
            },
            timeout=300
        )

        response.raise_for_status()

        data = response.json()
        content = data.get("message", {}).get("content", "")

        print("\nPROJECT ANALYZER RAW CONTENT:")
        print(content)

        try:
            result = json.loads(content)

            if not isinstance(result, dict):
                raise ValueError("Response is not a JSON object")

            missing = [
                key for key in required_fields
                if key not in result
            ]

            if missing:
                raise ValueError(f"Missing fields: {missing}")

            for key in array_fields:
                if not isinstance(result[key], list):
                    raise ValueError(f"{key} must be an array")

                if not all(isinstance(x, str) for x in result[key]):
                    raise ValueError(f"{key} must contain only strings")

            if not result["research_phrases"]:
                raise ValueError("research_phrases is empty")

            if not isinstance(result["problem_statement"], str):
                raise ValueError("problem_statement must be a string")

            if not isinstance(result["domain"], str):
                raise ValueError("domain must be a string")

            return result

        except (json.JSONDecodeError, ValueError) as error:

            print(f"Analysis validation failed (attempt {attempt + 1}): {error}")

            if attempt == 0:
                prompt += f"""

Your previous response was invalid:
{error}

Generate the complete JSON again. Include all 8 required keys.
"""

    raise ValueError("Ollama failed to generate valid project analysis after retry.")
