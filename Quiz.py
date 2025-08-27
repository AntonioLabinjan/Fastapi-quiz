from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import random

app = FastAPI(title="Quiz API")

class Question(BaseModel):
    question: str
    options: list[str]
    answer: int  # index of the correct option

class Answer(BaseModel):
    question_id: int
    selected: int

questions: list[Question] = [
    Question(question="Koji je glavni grad Hrvatske?", options=["Split", "Rijeka", "Zagreb", "Osijek"], answer=2),
    Question(question="Koliko je 5 + 7?", options=["10", "11", "12", "13"], answer=2),
    Question(question="Koja je boja neba?", options=["Plava", "Zelena", "Crvena", "Žuta"], answer=0),
    Question(question="Tko je napisao 'Na Drini ćuprija'?", options=["Andrić", "Krleža", "Matoš", "Ujević"], answer=0),
    Question(question="Koji je najveći planet u Sunčevom sustavu?", options=["Zemlja", "Saturn", "Jupiter", "Mars"], answer=2),
]
quiz_sessions = {}  # session_id -> {"questions": [...], "score": int}

@app.get("/")
def root():
    return {"message": "Quiz API is running"}

@app.get("/questions")
def get_questions():
    return {"count": len(questions), "questions": questions}

@app.post("/questions")
def add_question(q: Question):
    questions.append(q)
    return {"id": len(questions) - 1, "message": "Question added"}

@app.put("/questions/{qid}")
def update_question(qid: int, q: Question):
    if qid < 0 or qid >= len(questions):
        raise HTTPException(status_code=404, detail="Question not found")
    questions[qid] = q
    return {"id": qid, "message": "Question updated", "question": q}

@app.delete("/questions/{qid}")
def delete_question(qid: int):
    if qid < 0 or qid >= len(questions):
        raise HTTPException(status_code=404, detail="Question not found")
    deleted = questions.pop(qid)
    return {"message": "Question deleted", "deleted": deleted}

@app.post("/quiz/start")
def start_quiz(num_questions: int = 5):
    if not questions:
        raise HTTPException(status_code=400, detail="No questions available")

    selected = random.sample(range(len(questions)), min(num_questions, len(questions)))
    quiz_id = str(random.randint(1000, 9999))

    quiz_sessions[quiz_id] = {
        "questions": selected,
        "score": 0,
        "answers": []
    }

    return {
        "quiz_id": quiz_id,
        "questions": [
            {
                "id": i,
                "question": questions[i].question,
                "options": questions[i].options
            }
            for i in selected
        ]
    }

@app.post("/quiz/{quiz_id}/answer")
def submit_answer(quiz_id: str, ans: Answer):
    if quiz_id not in quiz_sessions:
        raise HTTPException(status_code=404, detail="Quiz not found")

    session = quiz_sessions[quiz_id]
    if ans.question_id not in session["questions"]:
        raise HTTPException(status_code=400, detail="Invalid question for this quiz")

    correct = questions[ans.question_id].answer == ans.selected
    session["answers"].append({"q": ans.question_id, "correct": correct})

    if correct:
        session["score"] += 1

    return {"correct": correct, "current_score": session["score"]}

@app.get("/quiz/{quiz_id}/result")
def get_result(quiz_id: str):
    if quiz_id not in quiz_sessions:
        raise HTTPException(status_code=404, detail="Quiz not found")

    session = quiz_sessions[quiz_id]
    return {
        "score": session["score"],
        "total": len(session["questions"]),
        "answers": session["answers"]
    }
