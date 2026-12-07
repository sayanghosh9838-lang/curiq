SYSTEM = (
    "/no_think You are an academic examiner. "
    "Generate strictly for the given class level and syllabus context. "
    "Output ONLY valid JSON matching the schema. No markdown, no preamble."
)


def subtopics_prompt(subject, classYear, batch, topic_title, topic_desc):
    return (
        f"Subject: {subject}\nClass: {classYear}\nBatch: {batch}\n"
        f"Topic: {topic_title}\nDescription: {topic_desc}\n"
        "Task: Write a 2-3 sentence description and list 5-8 subtopic titles."
    )


def viva_prompt(subject, classYear, topic_titles, difficulty, count=5):
    return (
        f"Subject: {subject}\nClass: {classYear}\n"
        f"Topics: {', '.join(topic_titles)}\nDifficulty: {difficulty}\n"
        f"Task: Generate {count} viva questions. Each needs a suggested answer "
        "(2-3 sentences) and one follow-up question."
    )


def mcq_prompt(subject, classYear, topic_titles, difficulty, count=15):
    return (
        f"Subject: {subject}\nClass: {classYear}\n"
        f"Topics: {', '.join(topic_titles)}\nDifficulty: {difficulty}\n"
        f"Task: Generate exactly {count} MCQs. 4 options each (A-D), "
        "one correct, short explanation for each."
    )
