from flask import Flask, render_template, request, jsonify, session
import google.generativeai as genai
import json
import os
from datetime import datetime
import uuid

app = Flask(__name__)
app.secret_key = "studyflow_secret_2024"


GEMINI_API_KEY = "AIzaSyAv3KpfBgjj-uNgP4GCdXSY9aV80C0zs7o"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.0-flash")




@app.route("/")
def index():
    return render_template("index.html")


# ─── AI STUDY ASSISTANT ───────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_message = data.get("message", "")
    context = data.get("context", "general")  # subject context

    system_prompt = f"""
    Tu ek expert AI Study Assistant hai jiska naam 'StudyBot' hai.
    Tujhe students ki help karni hai unke studies mein.
    
    Current context: {context}
    
    Guidelines:
    - Simple, clear aur engaging language use kar
    - Examples ke saath explain kar
    - Agar koi concept poochha hai toh step-by-step batao
    - Study tips bhi deta reh
    - Encouraging aur positive tone rakh
    - Response concise rakho (200 words max unless detailed explanation needed)
    - Agar code hai toh properly format karo
    """

    try:
        full_prompt = f"{system_prompt}\n\nStudent question: {user_message}"
        response = model.generate_content(full_prompt)
        return jsonify({
            "success": True,
            "response": response.text,
            "timestamp": datetime.now().strftime("%H:%M")
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── AI QUIZ GENERATOR ────────────────────
@app.route("/api/generate-quiz", methods=["POST"])
def generate_quiz():
    data = request.json
    topic = data.get("topic", "")
    difficulty = data.get("difficulty", "medium")
    num_questions = data.get("questions", 5)

    prompt = f"""
    Generate a quiz on topic: "{topic}"
    Difficulty: {difficulty}
    Number of questions: {num_questions}
    
    Return ONLY valid JSON in this exact format (no markdown, no extra text):
    {{
        "topic": "{topic}",
        "questions": [
            {{
                "id": 1,
                "question": "Question text here?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "correct": 0,
                "explanation": "Why this answer is correct"
            }}
        ]
    }}
    
    Make questions educational and clear. correct is the index (0-3) of the right option.
    """

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Clean markdown if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()
        quiz_data = json.loads(text)
        return jsonify({"success": True, "quiz": quiz_data})
    except Exception as e:
        return jsonify({"success": False, "error": f"Quiz generation failed: {str(e)}"}), 500


# ─── AI NOTES SUMMARIZER ─────────────────
@app.route("/api/summarize", methods=["POST"])
def summarize():
    data = request.json
    notes = data.get("notes", "")
    style = data.get("style", "bullet")  # bullet, paragraph, mindmap

    style_instructions = {
        "bullet": "Bullet points mein summarize karo. Key points highlight karo. Har point short aur clear ho.",
        "paragraph": "Concise paragraphs mein summarize karo. Flow maintain karo.",
        "mindmap": "Main topic aur sub-topics identify karo. JSON format mein return karo: {main: '', branches: [{label: '', points: []}]}"
    }

    prompt = f"""
    Yeh student ke notes hain. Inhe {style} format mein summarize karo.
    
    Instructions: {style_instructions.get(style, style_instructions['bullet'])}
    
    Notes:
    {notes}
    
    {"If mindmap style, return ONLY valid JSON. Otherwise return formatted text." if style == 'mindmap' else "Return well-formatted text only."}
    """

    try:
        response = model.generate_content(prompt)
        return jsonify({
            "success": True,
            "summary": response.text,
            "style": style,
            "word_count": len(notes.split()),
            "summary_count": len(response.text.split())
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── AI STUDY PLANNER ────────────────────
@app.route("/api/study-plan", methods=["POST"])
def study_plan():
    data = request.json
    subjects = data.get("subjects", [])
    exam_date = data.get("exam_date", "")
    hours_per_day = data.get("hours_per_day", 4)
    weak_subjects = data.get("weak_subjects", [])

    prompt = f"""
    Ek personalized study plan banao is student ke liye.
    
    Details:
    - Subjects: {', '.join(subjects)}
    - Exam date: {exam_date}
    - Available hours per day: {hours_per_day} hours
    - Weak subjects (need more time): {', '.join(weak_subjects) if weak_subjects else 'None mentioned'}
    - Today's date: {datetime.now().strftime('%Y-%m-%d')}
    
    Return ONLY valid JSON in this format:
    {{
        "total_days": number,
        "daily_hours": {hours_per_day},
        "strategy": "Brief strategy explanation",
        "weekly_plan": [
            {{
                "week": 1,
                "focus": "What to focus this week",
                "daily_schedule": [
                    {{
                        "subject": "Subject name",
                        "hours": number,
                        "topics": ["topic1", "topic2"],
                        "priority": "high/medium/low"
                    }}
                ]
            }}
        ],
        "tips": ["tip1", "tip2", "tip3"]
    }}
    """

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()
        plan_data = json.loads(text)
        return jsonify({"success": True, "plan": plan_data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── POMODORO STATS ──────────────────────
@app.route("/api/pomodoro-insight", methods=["POST"])
def pomodoro_insight():
    data = request.json
    sessions_data = data.get("sessions", [])

    prompt = f"""
    Ek student ke Pomodoro session data hain. Unhe productivity insights do.
    
    Sessions data: {json.dumps(sessions_data)}
    
    Short, motivating insights do (3-4 lines max). Include:
    1. Productivity pattern
    2. Best performing time/subject
    3. One improvement tip
    
    Hinglish ya English mein likho. Encouraging tone rakho!
    """

    try:
        response = model.generate_content(prompt)
        return jsonify({"success": True, "insight": response.text})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    print("🚀 StudyFlow AI server starting...")
    print("📚 Open http://localhost:5000 in your browser")
    app.run(debug=True, port=5000)