import tkinter as tk
from tkinter import ttk, messagebox


class AuthFrame(tk.Frame):
    def __init__(self, master, db, on_login_success):
        super().__init__(master, bg="#f4f6f9")
        self.db = db
        self.on_login_success = on_login_success
        self._build_ui()

    def _build_ui(self):
        card = tk.Frame(self, bg="white", padx=40, pady=30, relief="ridge", bd=1)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="Typing Tutor", font=("Segoe UI", 22, "bold"), bg="white", fg="#1f2937").pack(pady=(0, 5))
        tk.Label(card, text="Sign in or create an account to save your progress",
                 font=("Segoe UI", 10), bg="white", fg="#6b7280").pack(pady=(0, 20))

        tk.Label(card, text="Username", font=("Segoe UI", 10, "bold"), bg="white", anchor="w").pack(fill="x")
        self.username_entry = ttk.Entry(card, width=30, font=("Segoe UI", 11))
        self.username_entry.pack(pady=(4, 12))

        tk.Label(card, text="Password", font=("Segoe UI", 10, "bold"), bg="white", anchor="w").pack(fill="x")
        self.password_entry = ttk.Entry(card, width=30, show="*", font=("Segoe UI", 11))
        self.password_entry.pack(pady=(4, 18))

        btn_frame = tk.Frame(card, bg="white")
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="Login", command=self.handle_login).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ttk.Button(btn_frame, text="Register", command=self.handle_register).pack(side="right", expand=True, fill="x", padx=(5, 0))

    def handle_login(self):
        user = self.db.login_user(self.username_entry.get(), self.password_entry.get())
        if user:
            self.on_login_success(user)
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")

    def handle_register(self):
        ok, msg = self.db.register_user(self.username_entry.get(), self.password_entry.get())
        if ok:
            messagebox.showinfo("Success", msg)
            self.handle_login()
        else:
            messagebox.showerror("Registration Failed", msg)


class DashboardFrame(tk.Frame):
    def __init__(self, master, db, user):
        super().__init__(master, bg="#f4f6f9")
        self.db = db
        self.user = user
        self._build_ui()

    def _build_ui(self):
        tk.Label(self, text=f"Welcome, {self.user['username']}!", font=("Segoe UI", 18, "bold"),
                 bg="#f4f6f9", fg="#1f2937").pack(anchor="w", padx=20, pady=(15, 5))

        summary = self.db.get_user_summary(self.user["id"])
        stats_frame = tk.Frame(self, bg="#f4f6f9")
        stats_frame.pack(fill="x", padx=20, pady=10)

        cards = [
            ("Best WPM", f"{summary['best_wpm']:.1f}"),
            ("Avg Accuracy", f"{summary['avg_accuracy']:.1f}%"),
            ("Practice Sessions", str(summary["sessions"])),
            ("Lessons Completed", str(summary["lessons_completed"])),
        ]
        for title, value in cards:
            c = tk.Frame(stats_frame, bg="white", padx=18, pady=12, relief="ridge", bd=1)
            c.pack(side="left", expand=True, fill="x", padx=5)
            tk.Label(c, text=title, font=("Segoe UI", 9), bg="white", fg="#6b7280").pack()
            tk.Label(c, text=value, font=("Segoe UI", 18, "bold"), bg="white", fg="#2563eb").pack()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=20, pady=10)

        # Recent Practice History Tab
        hist_tab = tk.Frame(notebook, bg="white")
        notebook.add(hist_tab, text="Recent Practice History")
        hist_cols = ("Mode", "WPM", "Accuracy %", "Errors", "Time (s)", "Date")
        hist_tree = ttk.Treeview(hist_tab, columns=hist_cols, show="headings", height=10)
        for col in hist_cols:
            hist_tree.heading(col, text=col)
            hist_tree.column(col, width=110, anchor="center")
        for row in self.db.get_user_history(self.user["id"]):
            hist_tree.insert("", "end", values=(
                row["mode"], row["wpm"], row["accuracy"], row["errors"], row["time_taken"], row["created_at"]
            ))
        hist_tree.pack(fill="both", expand=True, padx=10, pady=10)

        # Top 20 Leaderboard Tab
        lb_tab = tk.Frame(notebook, bg="white")
        notebook.add(lb_tab, text="Top 20 Leaderboard")
        lb_cols = ("Rank", "Username", "Best WPM", "Avg Accuracy %")
        lb_tree = ttk.Treeview(lb_tab, columns=lb_cols, show="headings", height=10)
        for col in lb_cols:
            lb_tree.heading(col, text=col)
            lb_tree.column(col, width=140, anchor="center")
        for idx, row in enumerate(self.db.get_leaderboard(20), start=1):
            lb_tree.insert("", "end", values=(idx, row["username"], row["best_wpm"], row["avg_accuracy"]))
        lb_tree.pack(fill="both", expand=True, padx=10, pady=10)