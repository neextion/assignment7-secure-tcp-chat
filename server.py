#!/usr/bin/env python3
import socket
import threading
import datetime
import csv
import hashlib
import time

HOST = "0.0.0.0"
PORT = 5000
USERS_FILE = "/home/neel/assignment7/users.csv"
CHAT_HISTORY = "/home/neel/assignment7/chat_history.csv"
SECURITY_LOG = "/home/neel/assignment7/security_log.txt"
SESSION_TIMEOUT = 300  # 5 minutes

clients = {}
clients_lock = threading.Lock()
failed_attempts = {}
blocked_users = {}
stats = {"total_messages": 0, "broadcast_messages": 0, "private_messages": 0}

def load_users():
    users = {}
    try:
        with open(USERS_FILE, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                users[row["username"]] = row["password_hash"]
    except:
        pass
    return users

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def security_log(event, username, ip, details=""):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(SECURITY_LOG, "a") as f:
        f.write(f"{timestamp},{event},{username},{ip},{details}\n")

def log_chat(sender, receiver, msg_type, message):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    with open(CHAT_HISTORY, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, sender, receiver, msg_type, message])

def broadcast(message, sender_conn=None):
    with clients_lock:
        for conn, info in list(clients.items()):
            if conn != sender_conn:
                try:
                    conn.sendall(message.encode())
                except:
                    pass

def get_online_users():
    with clients_lock:
        return [info["username"] for info in clients.values()]

def check_session_timeout():
    while True:
        time.sleep(30)
        now = time.time()
        with clients_lock:
            for conn, info in list(clients.items()):
                if now - info["last_active"] > SESSION_TIMEOUT:
                    try:
                        conn.sendall("[SERVER] Session timed out due to inactivity.\n".encode())
                        conn.close()
                    except:
                        pass

def handle_client(conn, addr):
    username = None
    try:
        users = load_users()

        # Authentication
        conn.sendall("USERNAME: ".encode())
        username_input = conn.recv(1024).decode().strip()

        # Validate username
        if not username_input or len(username_input) < 3 or len(username_input) > 20:
            conn.sendall("[ERROR] Invalid username. Must be 3-20 characters.\n".encode())
            conn.close()
            return

        # Check if blocked
        if username_input in blocked_users:
            if time.time() - blocked_users[username_input] < 60:
                conn.sendall("[ERROR] Account temporarily blocked. Try after 60 seconds.\n".encode())
                security_log("BLOCKED", username_input, addr[0])
                conn.close()
                return
            else:
                del blocked_users[username_input]

        # Check if user exists
        if username_input not in users:
            conn.sendall("[ERROR] Username not found.\n".encode())
            conn.close()
            return

        # Check duplicate login
        with clients_lock:
            for info in clients.values():
                if info["username"] == username_input:
                    conn.sendall("[ERROR] User already logged in.\n".encode())
                    security_log("DUPLICATE_LOGIN", username_input, addr[0])
                    conn.close()
                    return

        conn.sendall("PASSWORD: ".encode())
        password_input = conn.recv(1024).decode().strip()

        # Validate password
        if not password_input or len(password_input) < 4:
            conn.sendall("[ERROR] Invalid password.\n".encode())
            conn.close()
            return

        # Check password
        if hash_password(password_input) != users[username_input]:
            failed_attempts[username_input] = failed_attempts.get(username_input, 0) + 1
            security_log("FAILED_LOGIN", username_input, addr[0], f"attempt={failed_attempts[username_input]}")
            if failed_attempts[username_input] >= 5:
                blocked_users[username_input] = time.time()
                conn.sendall("[ERROR] Too many failed attempts. Blocked for 60 seconds.\n".encode())
            else:
                remaining = 5 - failed_attempts[username_input]
                conn.sendall(f"[ERROR] Wrong password. {remaining} attempts remaining.\n".encode())
            conn.close()
            return

        # Login successful
        failed_attempts[username_input] = 0
        username = username_input
        login_time = datetime.datetime.now().strftime("%H:%M:%S")

        with clients_lock:
            clients[conn] = {
                "username": username,
                "ip": addr[0],
                "port": addr[1],
                "login_time": login_time,
                "last_active": time.time(),
                "status": "online"
            }

        security_log("LOGIN", username, addr[0])
        broadcast(f"[SERVER] {username} joined the chat.\n", conn)
        conn.sendall(f"[AUTH_SUCCESS] Welcome {username}!\n".encode())
        print(f"[SERVER] {username} authenticated from {addr[0]}")

        while True:
            data = conn.recv(4096)
            if not data:
                break
            message = data.decode().strip()

            if not message:
                continue

            # Update last active
            with clients_lock:
                if conn in clients:
                    clients[conn]["last_active"] = time.time()

            # Validate message size
            if len(message) > 500:
                conn.sendall("[ERROR] Message too long. Max 500 characters.\n".encode())
                continue

            if message.lower() == "exit" or message.lower() == "/logout":
                security_log("LOGOUT", username, addr[0])
                break

            elif message == "/list":
                users_online = get_online_users()
                conn.sendall(f"[Online Users]: {', '.join(users_online)}\n".encode())

            elif message.startswith("/msg "):
                parts = message.split(" ", 2)
                if len(parts) < 3:
                    conn.sendall("[ERROR] Format: /msg <username> <message>\n".encode())
                else:
                    target_name = parts[1]
                    private_msg = parts[2]
                    if len(private_msg) > 500:
                        conn.sendall("[ERROR] Message too long.\n".encode())
                        continue
                    target_conn = None
                    with clients_lock:
                        for c, info in clients.items():
                            if info["username"] == target_name:
                                target_conn = c
                                break
                    if target_conn:
                        target_conn.sendall(f"[PM from {username}] {private_msg}\n".encode())
                        conn.sendall(f"[PM to {target_name}] {private_msg}\n".encode())
                        log_chat(username, target_name, "private", private_msg)
                        stats["private_messages"] += 1
                    else:
                        conn.sendall(f"[ERROR] User '{target_name}' not found.\n".encode())

            elif message.startswith("/"):
                conn.sendall("[ERROR] Unknown command.\n".encode())

            else:
                formatted = f"[{username}] {message}\n"
                broadcast(formatted, conn)
                conn.sendall(formatted.encode())
                log_chat(username, "ALL", "broadcast", message)
                stats["broadcast_messages"] += 1
                stats["total_messages"] += 1

    except:
        pass
    finally:
        with clients_lock:
            if conn in clients:
                del clients[conn]
        if username:
            broadcast(f"[SERVER] {username} left the chat.\n", conn)
        conn.close()

def run_server():
    with open(SECURITY_LOG, "w") as f:
        f.write("timestamp,event,username,ip,details\n")
    with open(CHAT_HISTORY, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "sender", "receiver", "message_type", "message"])

    t = threading.Thread(target=check_session_timeout, daemon=True)
    t.start()

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, PORT))
    sock.listen(10)
    print(f"[SERVER] Secure server listening on port {PORT}...")

    while True:
        conn, addr = sock.accept()
        t = threading.Thread(target=handle_client, args=(conn, addr))
        t.daemon = True
        t.start()

if __name__ == "__main__":
    run_server()
