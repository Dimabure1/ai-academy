import os
import sqlite3
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
from google import genai
import stripe

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "super-secret-key-change-me")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY")
STRIPE_PRICE_ID = os.environ.get("STRIPE_PRICE_ID")

ai_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
stripe.api_key = STRIPE_SECRET_KEY

def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY, email TEXT UNIQUE, is_pro INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

init_db()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="uk">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Academy — Онлайн-освіта</title>
    <style>
        body { font-family: system-ui, sans-serif; margin: 0; background: #f4f6f8; color: #333; }
        header { background: #1e293b; color: white; padding: 15px 30px; display: flex; justify-content: space-between; align-items: center; }
        .container { max-width: 1100px; margin: 30px auto; display: grid; grid-template-columns: 2fr 1fr; gap: 20px; padding: 0 15px; }
        .card { background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }
        .btn { background: #2563eb; color: white; border: none; padding: 10px 18px; border-radius: 8px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; }
        .btn-pro { background: #10b981; }
        .chat-box { height: 350px; overflow-y: auto; border: 1px solid #e2e8f0; padding: 15px; border-radius: 8px; margin-bottom: 15px; background: #fafafa; }
        .msg { margin-bottom: 12px; padding: 10px; border-radius: 8px; max-width: 85%; }
        .user-msg { background: #dbeafe; margin-left: auto; }
        .ai-msg { background: #e2e8f0; }
        .paywall { text-align: center; padding: 40px 20px; background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; }
        input[type="text"], input[type="email"] { width: 70%; padding: 10px; border: 1px solid #cbd5e1; border-radius: 6px; }
    </style>
</head>
<body>

<header>
    <div><strong>🎓 AI Academy</strong></div>
    <div>
        {% if user_email %}
            <span>{{ user_email }} ({{ 'PRO Підписка' if is_pro else 'Базовий' }})</span>
            <a href="/logout" style="color: #94a3b8; margin-left: 15px;">Вийти</a>
        {% else %}
            <form action="/login" method="POST" style="display:inline;">
                <input type="email" name="email" placeholder="Ваш Email для входу" required style="width: 180px; padding: 6px;">
                <button type="submit" class="btn" style="padding: 6px 12px;">Увійти</button>
            </form>
        {% endif %}
    </div>
</header>

<div class="container">
    <div class="card">
        <h2>Урок 1: Основи створення продукту з ШІ</h2>
        <p>Ласкаво просимо на курс! Сьогодні ми розберемо, як поєднувати класичні вебтехнології з великими мовними моделями (LLM).</p>
        <p><strong>Ключові тези уроку:</strong></p>
        <ul>
            <li>Модель отримує контекст вашого запиту та системну інструкцію.</li>
            <li>Для освітніх платформ важливо налаштувати ШІ так, щоб він не просто давав відповідь, а допомагав учню думати.</li>
            <li>Монетизація через підписку (SaaS) дозволяє окупати витрати на API-запити.</li>
        </ul>
        <hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">
        <h3>Практичне завдання</h3>
        <p>Спробуйте попросити ШІ-тьютора праворуч скласти для вас 3 тестові питання за цим уроком.</p>
    </div>

    <div class="card">
        <h3>🤖 Персональний ШІ-тьютор</h3>
        
        {% if not user_email %}
            <div class="paywall">
                <p>Увійдіть у свій акаунт зверху, щоб отримати доступ до ШІ-викладача.</p>
            </div>
        {% elif not is_pro %}
            <div class="paywall">
                <h4>Доступно лише за підпискою PRO</h4>
                <p>Отримайте безлімітного ШІ-репетитора, перевірку домашніх завдань та генерацію тестів за $9/міс.</p>
                <form action="/create-checkout-session" method="POST">
                    <button type="submit" class="btn btn-pro">Оформити PRO підписку</button>
                </form>
                <p style="margin-top: 15px; font-size: 12px;"><a href="/demo-activate-pro">Тест: Активувати PRO безкоштовно</a></p>
            </div>
        {% else %}
            <div class="chat-box" id="chatBox">
                <div class="msg ai-msg">Привіт! Я твій ШІ-тьютор. Запитай мене будь-що за темою першого уроку!</div>
            </div>
            <div style="display: flex; gap: 8px;">
                <input type="text" id="userInput" placeholder="Запитайте щось..." onkeypress="if(event.key==='Enter') sendMessage()">
                <button class="btn" onclick="sendMessage()">Надіслати</button>
            </div>
        {% endif %}
    </div>
</div>

<script>
async function sendMessage() {
    const input = document.getElementById('userInput');
    const chatBox = document.getElementById('chatBox');
    const text = input.value.trim();
    if (!text) return;

    chatBox.innerHTML += `<div class="msg user-msg">${text}</div>`;
    input.value = '';
    chatBox.scrollTop = chatBox.scrollHeight;

    const response = await fetch('/ask-ai', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
    });
    const data = await response.json();
    
    chatBox.innerHTML += `<div class="msg ai-msg">${data.reply}</div>`;
    chatBox.scrollTop = chatBox.scrollHeight;
}
</script>
</body>
</html>
"""

@app.route('/')
def index():
    user_email = session.get('email')
    is_pro = False
    if user_email:
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT is_pro FROM users WHERE email=?", (user_email,))
        row = c.fetchone()
        if row and row[0] == 1:
            is_pro = True
        conn.close()
    return render_template_string(HTML_TEMPLATE, user_email=user_email, is_pro=is_pro)

@app.route('/login', methods=['POST'])
def login():
    email = request.form.get('email')
    if email:
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT OR IGNORE INTO users (email) VALUES (?)", (email,))
        conn.commit()
        conn.close()
        session['email'] = email
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.pop('email', None)
    return redirect(url_for('index'))

@app.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    if not STRIPE_SECRET_KEY or not STRIPE_PRICE_ID:
        return "Помилка: Не налаштовані ключі Stripe на сервері.", 400
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{'price': STRIPE_PRICE_ID, 'quantity': 1}],
            mode='subscription',
            success_url=request.host_url + 'payment-success',
            cancel_url=request.host_url,
            customer_email=session.get('email')
        )
        return redirect(checkout_session.url, code=303)
    except Exception as e:
        return str(e), 400

@app.route('/payment-success')
def payment_success():
    email = session.get('email')
    if email:
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("UPDATE users SET is_pro = 1 WHERE email = ?", (email,))
        conn.commit()
        conn.close()
    return redirect(url_for('index'))

@app.route('/demo-activate-pro')
def demo_activate():
    return redirect(url_for('payment_success'))

@app.route('/ask-ai', methods=['POST'])
def ask_ai():
    email = session.get('email')
    if not email:
        return jsonify({"reply": "Помилка авторизації."}), 401
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT is_pro FROM users WHERE email=?", (email,))
    row = c.fetchone()
    conn.close()
    
    if not row or row[0] != 1:
        return jsonify({"reply": "Оформіть PRO підписку, щоб користуватися ШІ."}), 403

    user_message = request.json.get('message')
    if not ai_client:
        return jsonify({"reply": "API ключ Gemini ще не додано в налаштування сервера."})

    try:
        prompt = f"Ти дружній та професійний викладач онлайн-академії. Відповідай українською мовою, коротко і зрозуміло. Запитання учня: {user_message}"
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        return jsonify({"reply": f"Виникла помилка ШІ: {str(e)}"})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
