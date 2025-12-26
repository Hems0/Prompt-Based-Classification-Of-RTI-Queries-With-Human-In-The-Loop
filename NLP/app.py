from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import pickle
from database import get_db_connection

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Change this for production

# Load AI Model
try:
    with open("model.pkl", "rb") as f:
        model_pipeline = pickle.load(f)
    print("AI Model loaded successfully.")
except FileNotFoundError:
    print("Error: model.pkl not found. Run train_model.py first.")
    model_pipeline = None

# --- Routes ---

import json

# Load Knowledge Base
try:
    with open("knowledge_base.json", "r") as f:
        knowledge_base = json.load(f)
    print("Knowledge base loaded successfully.")
except FileNotFoundError:
    print("Error: knowledge_base.json not found.")
    knowledge_base = {}

# --- Routes ---

@app.route('/')
def index():
    if 'user_id' in session:
        if session['role'] == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('chat'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        role = request.form.get('role', 'user') # Default to user if not specified, but UI should handle it
        
        # Simple registration/login logic for prototype
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        
        if user:
            # Login
            if user['password'] == password: # In real app, hash passwords!
                session['user_id'] = user['user_id']
                session['username'] = user['username']
                session['role'] = user['role']
                conn.close()
                if user['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('chat'))
            else:
                conn.close()
                return render_template('login.html', error="Invalid password")
        else:
            # Register
            try:
                conn.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)',
                             (username, password, role))
                conn.commit()
                user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                session['user_id'] = user_id
                session['username'] = username
                session['role'] = role
                conn.close()
                if role == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('chat'))
            except sqlite3.IntegrityError:
                conn.close()
                return render_template('login.html', error="Username already exists")
                
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- User Chat Routes ---

@app.route('/chat')
def chat():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect(url_for('login'))
    return render_template('chat.html', username=session['username'])

@app.route('/api/messages', methods=['GET'])
def get_messages():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db_connection()
    messages = conn.execute('SELECT * FROM messages WHERE user_id = ? ORDER BY timestamp ASC', 
                            (session['user_id'],)).fetchall()
    conn.close()
    
    return jsonify([dict(m) for m in messages])

@app.route('/api/send_message', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.json
    user_msg = data.get('message')
    
    if not user_msg:
        return jsonify({'error': 'Empty message'}), 400
        
    conn = get_db_connection()
    
    # 1. Save User Message
    conn.execute('INSERT INTO messages (user_id, message_text, sender_type) VALUES (?, ?, ?)',
                 (session['user_id'], user_msg, 'user'))
    
    # 2. AI Classification
    category = "Unclassified"
    if model_pipeline:
        category = model_pipeline.predict([user_msg])[0]
    
    # 3. Save to Queries (for Admin)
    conn.execute('INSERT INTO queries (user_id, original_text, ai_category, final_category, status) VALUES (?, ?, ?, ?, ?)',
                 (session['user_id'], user_msg, category, category, 'pending'))
    
    # 4. Generate AI Response (Improved)
    informational_response = ""
    
    if category in knowledge_base:
        sector_data = knowledge_base[category]
        topics = sector_data.get("topics", [])
        fallback = sector_data.get("fallback", "")
        
        # Check for keyword matches
        found_response = None
        user_msg_lower = user_msg.lower()
        
        for topic in topics:
            for keyword in topic["keywords"]:
                if keyword in user_msg_lower:
                    found_response = topic["response"]
                    break
            if found_response:
                break
        
        if found_response:
            informational_response = found_response
        else:
            informational_response = fallback
    else:
        # Default if category not in KB (e.g., Unclassified)
        informational_response = "We have received your query."

    ai_reply = f"{informational_response}\n\nI have classified your query under **{category}**.\nPlease wait for a real human to reply."
    
    conn.execute('INSERT INTO messages (user_id, message_text, sender_type) VALUES (?, ?, ?)',
                 (session['user_id'], ai_reply, 'ai'))
    
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success', 'ai_reply': ai_reply})

# --- Admin Routes ---

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
    return render_template('admin_dashboard.html', username=session['username'])

@app.route('/api/admin/stats', methods=['GET'])
def admin_stats():
    if 'user_id' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
        
    conn = get_db_connection()
    # Count pending queries by sector
    stats = conn.execute('''
        SELECT final_category, COUNT(*) as count 
        FROM queries 
        WHERE status = 'pending' 
        GROUP BY final_category
    ''').fetchall()
    conn.close()
    
    result = {row['final_category']: row['count'] for row in stats}
    # Ensure all sectors are present
    for sector in ['Education', 'Healthcare', 'Infrastructure']:
        if sector not in result:
            result[sector] = 0
            
    return jsonify(result)

@app.route('/api/admin/queries/<sector>', methods=['GET'])
def get_queries_by_sector(sector):
    if 'user_id' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
        
    conn = get_db_connection()
    queries = conn.execute('''
        SELECT q.*, u.username 
        FROM queries q 
        JOIN users u ON q.user_id = u.user_id 
        WHERE q.final_category = ? AND q.status = 'pending'
    ''', (sector,)).fetchall()
    conn.close()
    
    return jsonify([dict(q) for q in queries])

@app.route('/api/admin/reply', methods=['POST'])
def admin_reply():
    if 'user_id' not in session or session['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
        
    data = request.json
    query_id = data.get('query_id')
    reply_text = data.get('reply_text')
    new_category = data.get('new_category')
    
    conn = get_db_connection()
    
    # Get query details
    query = conn.execute('SELECT * FROM queries WHERE query_id = ?', (query_id,)).fetchone()
    if not query:
        conn.close()
        return jsonify({'error': 'Query not found'}), 404
        
    # Update category if changed
    if new_category and new_category != query['final_category']:
        conn.execute('UPDATE queries SET final_category = ? WHERE query_id = ?', (new_category, query_id))
        
    if reply_text:
        # Send message to user
        conn.execute('INSERT INTO messages (user_id, message_text, sender_type) VALUES (?, ?, ?)',
                     (query['user_id'], reply_text, 'admin'))
        
        # Mark query as answered
        conn.execute('UPDATE queries SET status = "answered" WHERE query_id = ?', (query_id,))
        
    conn.commit()
    conn.close()
    
    return jsonify({'status': 'success'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
