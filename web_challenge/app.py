from flask import Flask, render_template, request, redirect, url_for, session, abort, render_template_string
import sqlite3
import os
import time
from functools import wraps
from jinja2 import Template
from datetime import timedelta


app = Flask(__name__)
app.secret_key = os.urandom(32)
app.config['DATABASE'] = 'database.db'

app.config.update(
    SECRET_KEY='sup3r_s3cr3t_k3y_n0_p33k1ng!!!',
    PERMANENT_SESSION_LIFETIME=timedelta(days=1),
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax'
)



def init_db():
    with sqlite3.connect(app.config['DATABASE']) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Add some initial data
        try:
            cursor.execute("INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
                         ('00xtrkh', '00xtrkh@@@!!!!!A', 1))
            cursor.execute("INSERT INTO posts (title, content, user_id) VALUES (?, ?, ?)",
                         ('Welcome to the Platform', 'This is the first post on the system. Enjoy exploring!', 1))
        except sqlite3.IntegrityError:
            pass
        conn.commit()

init_db()

def get_db_connection():
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('q', '')
    results = []
    if query:
        conn = get_db_connection()
        try:
            sql = f"SELECT * FROM posts WHERE title LIKE '%{query}%' OR content LIKE '%{query}%'"
            cursor = conn.execute(sql)
            results = cursor.fetchall()
        except Exception as e:
            print(f"Search error: {str(e)}")
            return str(e), 500
        finally:
            conn.close()
    return render_template('search.html', query=query, results=results)

@app.route('/preview', methods=['GET', 'POST'])
def preview():
    if not session.get('is_admin'):
        abort(403)

    if request.method == 'POST':
        template = request.form.get('template', '')
        if template:
            try:
                rendered = render_template_string(template)
                return render_template('preview.html', 
                                    template=template, 
                                    rendered=rendered)
            except Exception as e:
                error = f"Error rendering template: {str(e)}"
                return render_template('preview.html', 
                                    template=template, 
                                    error=error)
    
    return render_template('preview.html', template='')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        
        conn = get_db_connection()
        try:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ? AND password = ?",
                (username, password)
            ).fetchone()
            
            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['is_admin'] = bool(user['is_admin'])
                return redirect(url_for('index'))
        except Exception as e:
            print(f"Login error: {str(e)}")
        finally:
            conn.close()
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
