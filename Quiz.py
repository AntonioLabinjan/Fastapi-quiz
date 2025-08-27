from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import random, json

app = FastAPI(title="Quiz API")

class Question(BaseModel):
    question: str
    options: list[str]
    answer: int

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
quiz_sessions = {}

@app.get("/", response_class=HTMLResponse)
def home():
    html_content = """
    <!DOCTYPE html>
    <html lang="hr">
    <head>
        <meta charset="UTF-8">
        <title>Quiz App</title>
    </head>
    <body>
        <h1>Dobrodošao u Quiz! 🎉</h1>
        <div id="quiz"></div>
        <div id="result"></div>

        <script>
            let quizId = null;
            let questions = [];
            let currentIndex = 0;

            async function startQuiz() {
                let res = await fetch('/quiz/start', {   // <-- MORA BIT POST
                    method: 'POST'
                });
                let data = await res.json();
                quizId = data.quiz_id;
                questions = data.questions;
                currentIndex = 0;
                showQuestion();
            }

            function showQuestion() {
                if (currentIndex >= questions.length) {
                    showResult();
                    return;
                }
                let q = questions[currentIndex];
                let html = `<h2>${q.question}</h2>`;
                q.options.forEach((opt, idx) => {
                    html += `<button onclick="submitAnswer(${q.id}, ${idx})">${opt}</button><br>`;
                });
                document.getElementById('quiz').innerHTML = html;
            }

            async function submitAnswer(qid, selected) {
                let res = await fetch(`/quiz/${quizId}/answer`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question_id: qid, selected: selected})
                });
                let data = await res.json();
                if (data.correct) {
                    alert("Točno! ✅");
                } else {
                    alert("Netočno ❌");
                }
                currentIndex++;
                showQuestion();
            }

            async function showResult() {
                let res = await fetch(`/quiz/${quizId}/result`);
                let data = await res.json();
                document.getElementById('quiz').innerHTML = "";
                document.getElementById('result').innerHTML =
                    `<h2>Kviz završen!</h2><p>Bodovi: ${data.score} / ${data.total}</p>`;
            }

            startQuiz();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/quiz/start")
def start_quiz(num_questions: int = 5):
    selected = random.sample(range(len(questions)), min(num_questions, len(questions)))
    quiz_id = str(random.randint(1000, 9999))
    quiz_sessions[quiz_id] = {"questions": selected, "score": 0, "answers": []}
    return {
        "quiz_id": quiz_id,
        "questions": [
            {"id": i, "question": questions[i].question, "options": questions[i].options}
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
    return {"score": session["score"], "total": len(session["questions"]), "answers": session["answers"]}
