from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_bcrypt import Bcrypt
from flask_cors import CORS
import sqlite3, os, json
from llmlingua import PromptCompressor

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = "super_secret_key"
bcrypt = Bcrypt(app)
CORS(app)  # Allow all cross-origin requests

PROMPTS_FILE = "prompts.json"

# ================= Database =================
def init_db():
    os.makedirs("instance", exist_ok=True)
    with sqlite3.connect("instance/users.db") as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            email TEXT UNIQUE NOT NULL,
                            password TEXT NOT NULL)''')
init_db()

# ================= LLMLingua =================
compressor = PromptCompressor(
    model_name="microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank",
    device_map="cpu",
    use_llmlingua2=True,
    model_config={"trust_remote_code": True, "dtype": "float32"}
)

# ================= Utility =================
def load_prompts(user_email):
    if not os.path.exists(PROMPTS_FILE): return []
    with open(PROMPTS_FILE, "r") as f: all_data = json.load(f)
    if isinstance(all_data, list): all_data = {user_email: all_data}
    if not isinstance(all_data, dict): all_data = {}
    return all_data.get(user_email, [])

def save_prompt(user_email, original, compressed, tokens, energy, water):
    if not os.path.exists(PROMPTS_FILE): all_data = {}
    else: 
        with open(PROMPTS_FILE, "r") as f: all_data = json.load(f)
    if isinstance(all_data, list): all_data = {user_email: all_data}
    if not isinstance(all_data, dict): all_data = {}
    if user_email not in all_data: all_data[user_email] = []
    all_data[user_email].append({
        "original": original,
        "compressed": compressed,
        "origin_tokens": tokens["origin"],
        "compressed_tokens": tokens["compressed"],
        "energy": energy,
        "water": water
    })
    with open(PROMPTS_FILE, "w") as f: json.dump(all_data, f, indent=2)

# ================= Routes =================
@app.route('/')
def home():
    if "user" in session: return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/signup', methods=['POST'])
def signup():
    email = request.form['email']
    password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
    try:
        with sqlite3.connect("instance/users.db") as conn:
            conn.execute("INSERT INTO users (email, password) VALUES (?, ?)", (email, password))
            conn.commit()
        session['user'] = email
        return redirect(url_for('dashboard'))
    except:
        return "⚠️ Email already exists."

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']
    with sqlite3.connect("instance/users.db") as conn:
        cur = conn.cursor()
        cur.execute("SELECT password FROM users WHERE email=?", (email,))
        row = cur.fetchone()
    if row and bcrypt.check_password_hash(row[0], password):
        session['user'] = email
        return redirect(url_for('dashboard'))
    return "❌ Invalid credentials."

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('home'))

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if "user" not in session: return redirect(url_for('home'))

    compressed = None
    if request.method == "POST":
        prompt = request.form["prompt"]
        result = compressor.compress_prompt(prompt, rate=0.5)
        compressed_prompt = result["compressed_prompt"]

        origin_tokens = len(prompt.split())
        compressed_tokens = len(compressed_prompt.split())
        energy_before = round(origin_tokens * 0.002, 3)
        energy_after = round(compressed_tokens * 0.002, 3)
        energy_saved = round(energy_before - energy_after, 3)
        water_before = round(origin_tokens * 0.001, 3)
        water_after = round(compressed_tokens * 0.001, 3)
        water_saved = round(water_before - water_after, 3)

        compressed = {
            "original": prompt,
            "compressed_prompt": compressed_prompt,
            "origin_tokens": origin_tokens,
            "compressed_tokens": compressed_tokens,
            "energy_before": energy_before,
            "energy_after": energy_after,
            "energy_saved": energy_saved,
            "water_before": water_before,
            "water_after": water_after,
            "water_saved": water_saved
        }

        save_prompt(session["user"], prompt, compressed_prompt,
                    {"origin": origin_tokens, "compressed": compressed_tokens},
                    {"before": energy_before, "after": energy_after, "saved": energy_saved},
                    {"before": water_before, "after": water_after, "saved": water_saved})

    saved_prompts = load_prompts(session["user"])
    return render_template('index.html', user=session["user"], compressed=compressed, saved_prompts=saved_prompts)

# ================= API for extension / AI tools =================
@app.route('/optimize', methods=['POST'])
def optimize():
    try:
        data = request.get_json(force=True)
        text = data.get('text', '').strip()
        if not text: return jsonify({"error": "Empty input"}), 400

        result = compressor.compress_prompt(text, rate=0.5)
        optimized = result.get('compressed_prompt', '')

        original_tokens = len(text.split())
        compressed_tokens = len(optimized.split())
        energy_saved = round((original_tokens - compressed_tokens) * 0.0002, 4)
        water_saved = round((original_tokens - compressed_tokens) * 0.0001, 4)

        return jsonify({
            "compressed_prompt": optimized,
            "origin_tokens": original_tokens,
            "compressed_tokens": compressed_tokens,
            "energy_saved": energy_saved,
            "water_saved": water_saved
        })
    except Exception as e:
        print("Error in /optimize:", e)
        return jsonify({"error": "Server error"}), 500

# ================= Run App =================
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
