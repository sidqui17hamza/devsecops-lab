from flask import Flask, request, jsonify
import sqlite3
import subprocess
import bcrypt
import os
import re

app = Flask(__name__)

# Clé stockée dans variable d'environnement (sécurisé)
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")

# Initialisation base de données
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users
                      (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT)''')
    # Ajouter utilisateur test avec mot de passe hashé
    password_hash = bcrypt.hashpw("admin123".encode(), bcrypt.gensalt())
    cursor.execute("INSERT OR IGNORE INTO users (id, username, password_hash) VALUES (1, 'admin', ?)", (password_hash,))
    conn.commit()
    conn.close()

init_db()

@app.route("/login", methods=["POST"])
def login():
    username = request.json.get("username")
    password = request.json.get("password")
    
    # Validation des entrées
    if not username or not password:
        return {"status": "error", "message": "Missing fields"}, 400
    
    # Requête paramétrée (SANS injection SQL)
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE username = ?"
    cursor.execute(query, (username,))
    result = cursor.fetchone()
    conn.close()
    
    # Vérification du mot de passe avec bcrypt
    if result and bcrypt.checkpw(password.encode(), result[2]):
        return {"status": "success", "user": username}
    return {"status": "error", "message": "Invalid credentials"}, 401

@app.route("/ping", methods=["POST"])
def ping():
    host = request.json.get("host", "")
    
    # Validation stricte (évite injection commande)
    if not re.match(r'^[a-zA-Z0-9.-]+$', host):
        return {"error": "Invalid host format"}, 400
    
    try:
        result = subprocess.check_output(
            ["ping", "-c", "1", host],
            text=True,
            timeout=5
        )
        return {"output": result}
    except subprocess.TimeoutExpired:
        return {"error": "Timeout"}, 408
    except subprocess.CalledProcessError:
        return {"error": "Ping failed"}, 500

@app.route("/compute", methods=["POST"])
def compute():
    expression = request.json.get("expression", "1+1")
    
    # Au lieu de eval, utiliser une approche sécurisée
    try:
        # Autorise uniquement nombres et opérateurs simples
        if not re.match(r'^[0-9+\-*/() ]+$', expression):
            return {"error": "Invalid expression"}, 400
        result = eval(expression, {"__builtins__": {}}, {})
        return {"result": result}
    except Exception:
        return {"error": "Computation error"}, 400

@app.route("/hash", methods=["POST"])
def hash_password():
    pwd = request.json.get("password", "admin")
    # Utiliser bcrypt au lieu de MD5
    hashed = bcrypt.hashpw(pwd.encode(), bcrypt.gensalt())
    return {"bcrypt_hash": hashed.decode()}

@app.route("/readfile", methods=["POST"])
def readfile():
    filename = request.json.get("filename", "test.txt")
    
    # Éviter directory traversal
    if ".." in filename or filename.startswith("/"):
        return {"error": "Invalid filename"}, 400
    
    try:
        with open(filename, "r") as f:
            content = f.read()
        return {"content": content}
    except FileNotFoundError:
        return {"error": "File not found"}, 404

@app.route("/debug", methods=["GET"])
def debug():
    # Ne plus exposer d'informations sensibles
    return {"debug": False, "status": "healthy"}

@app.route("/hello", methods=["GET"])
def hello():
    return {"message": "Welcome to the SECURE DevSecOps API"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
