#!/usr/bin/env python3
import socket
import threading
import tkinter as tk
from tkinter import simpledialog, messagebox, scrolledtext

SERVER_IP = "127.0.0.1"   # change to server's Mininet IP e.g. 10.0.0.1
SERVER_PORT = 5000

class ChatClient:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure Chat Client")
        self.sock = None
        self.connected = False

        self.chat_area = scrolledtext.ScrolledText(root, state="disabled", width=70, height=25)
        self.chat_area.pack(padx=10, pady=10)

        frame = tk.Frame(root)
        frame.pack(fill="x", padx=10, pady=5)

        self.msg_entry = tk.Entry(frame, width=55)
        self.msg_entry.pack(side="left", padx=(0, 5))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        tk.Button(frame, text="Send", command=self.send_message).pack(side="left")
        tk.Button(frame, text="List Users", command=lambda: self.send_raw("/list")).pack(side="left", padx=5)
        tk.Button(frame, text="Logout", command=self.logout).pack(side="left")

        self.login()

    def login(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((SERVER_IP, SERVER_PORT))
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            self.root.destroy()
            return

        prompt = self.sock.recv(1024).decode()  # "USERNAME: "
        username = simpledialog.askstring("Login", prompt.strip())
        self.sock.sendall((username or "").encode())

        prompt = self.sock.recv(1024).decode()
        if prompt.startswith("[ERROR]"):
            messagebox.showerror("Login Failed", prompt)
            self.root.destroy()
            return

        password = simpledialog.askstring("Login", prompt.strip(), show="*")
        self.sock.sendall((password or "").encode())

        result = self.sock.recv(1024).decode()
        if not result.startswith("[AUTH_SUCCESS]"):
            messagebox.showerror("Login Failed", result)
            self.root.destroy()
            return

        self.append_chat(result)
        self.connected = True
        threading.Thread(target=self.receive_loop, daemon=True).start()

    def receive_loop(self):
        while self.connected:
            try:
                data = self.sock.recv(4096)
                if not data:
                    break
                self.append_chat(data.decode())
            except:
                break
        self.connected = False
        self.append_chat("[SERVER] Disconnected.\n")

    def append_chat(self, text):
        self.chat_area.configure(state="normal")
        self.chat_area.insert(tk.END, text)
        self.chat_area.configure(state="disabled")
        self.chat_area.see(tk.END)

    def send_raw(self, text):
        if self.connected:
            try:
                self.sock.sendall(text.encode())
            except:
                pass

    def send_message(self):
        msg = self.msg_entry.get().strip()
        if not msg:
            return
        self.send_raw(msg)
        self.msg_entry.delete(0, tk.END)

    def logout(self):
        self.send_raw("/logout")
        self.connected = False
        try:
            self.sock.close()
        except:
            pass
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClient(root)
    root.mainloop()
