SUBTOPICS_SCHEMA = {
    "type": "object",
    "properties": {
        "description": {"type": "string"},
        "subtitles": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["description", "subtitles"]
}

VIVA_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "suggestedAnswer": {"type": "string"},
                    "followUp": {"type": "string"}
                },
                "required": ["question", "suggestedAnswer", "followUp"]
            }
        }
    },
    "required": ["questions"]
}

MCQ_SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "body": {"type": "string"},
                    "optionA": {"type": "string"},
                    "optionB": {"type": "string"},
                    "optionC": {"type": "string"},
                    "optionD": {"type": "string"},
                    "correctOption": {"type": "string", "enum": ["A", "B", "C", "D"]},
                    "explanation": {"type": "string"}
                },
                "required": [
                    "body", "optionA", "optionB", "optionC",
                    "optionD", "correctOption", "explanation"
                ]
            }
        }
    },
    "required": ["questions"]
}
