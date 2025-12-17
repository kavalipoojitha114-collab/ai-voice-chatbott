from flask import Flask, render_template, request, jsonify
import json, random, sqlite3
import nltk
import wikipedia
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from duckduckgo_search import DDGS

app = Flask(__name__, template_folder="templates", static_folder="static")

# ------------------ DB ------------------
def init_db():
    conn = sqlite3.connect("chat.db")
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS memory (key TEXT PRIMARY KEY, value TEXT)")
    conn.commit()
    conn.close()

def save_memory(key, value):
    conn = sqlite3.connect("chat.db")
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO memory VALUES (?,?)", (key, value))
    conn.commit()
    conn.close()

def get_memory(key):
    conn = sqlite3.connect("chat.db")
    c = conn.cursor()
    c.execute("SELECT value FROM memory WHERE key=?", (key,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

# ------------------ NLP ------------------
stop_words = set(stopwords.words("english"))

def preprocess(text):
    tokens = word_tokenize(text.lower())
    return " ".join(w for w in tokens if w.isalnum() and w not in stop_words)

with open("data/intents.json") as f:
    intents = json.load(f)

patterns, responses = [], []

for intent in intents["intents"]:
    for p in intent["patterns"]:
        patterns.append(preprocess(p))
        responses.append(intent["responses"])

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(patterns)

# ------------------ HELPERS ------------------
def extract_name(text):
    text = text.lower()
    if "my name is" in text:
        return text.split("my name is")[-1].strip().split()[0].capitalize()
    return None

def wiki_answer(q):
    try:
        return wikipedia.summary(q, sentences=2)
    except:
        return None

def web_answer(q):
    try:
        with DDGS() as d:
            for r in d.text(q, max_results=1):
                return r["body"]
    except:
        return None

# ------------------ ROUTES ------------------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_msg = request.json["message"]
    processed = preprocess(user_msg)

    # ---- NAME MEMORY ----
    name = extract_name(user_msg)
    if name:
        save_memory("username", name)
        return jsonify({"reply": f"Nice to meet you, {name} 😊"})

    if "what is my name" in user_msg.lower():
        name = get_memory("username")
        return jsonify({"reply": f"Your name is {name} 😊" if name else "I don't know yet 🤔"})

    # ---- NLP MATCH ----
    vec = vectorizer.transform([processed])
    similarity = cosine_similarity(vec, X)[0]
    idx = similarity.argmax()

    if similarity[idx] > 0.35:
        reply = random.choice(responses[idx])
        return jsonify({"reply": reply})

    # ---- WIKIPEDIA ----
    wiki = wiki_answer(user_msg)
    if wiki:
        return jsonify({"reply": wiki})

    # ---- WEB SEARCH ----
    web = web_answer(user_msg)
    if web:
        return jsonify({"reply": web})

    return jsonify({"reply": "I'm still learning 🤔"})

# ------------------ MAIN ------------------
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=10000)
