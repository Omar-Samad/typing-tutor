import tkinter as tk
from tkinter import ttk
from database import Database
from auth_ui import AuthFrame, DashboardFrame
from learning_ui import LearningFrame
from practice_ui import PracticeFrame


class TypingTutorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Typing Tutor")
        self.geometry("980x660")
        self.minsize(900, 600)
        self.configure(bg="#f4f6f9")

        self.db = Database()
        self.current_user = None
        self.nav_bar = None
        self.content_frame = None

        self.show_auth()

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    def show_auth(self):
        self.current_user = None
        self.clear_window()
        AuthFrame(self, self.db, self.on_login_success).pack(fill="both", expand=True)

    def on_login_success(self, user: dict):
        self.current_user = user
        self.clear_window()

        self.nav_bar = tk.Frame(self, bg="#1f2937", height=48)
        self.nav_bar.pack(fill="x", side="top")

        tk.Label(self.nav_bar, text="Typing Tutor", font=("Segoe UI", 12, "bold"),
                 bg="#1f2937", fg="white").pack(side="left", padx=15)

        ttk.Button(self.nav_bar, text="Dashboard", command=self.show_dashboard).pack(side="left", padx=5, pady=8)
        ttk.Button(self.nav_bar, text="Learning", command=self.show_learning).pack(side="left", padx=5, pady=8)
        ttk.Button(self.nav_bar, text="Practice", command=self.show_practice).pack(side="left", padx=5, pady=8)

        ttk.Button(self.nav_bar, text="Logout", command=self.show_auth).pack(side="right", padx=15, pady=8)
        tk.Label(self.nav_bar, text=f"User: {user['username']}", font=("Segoe UI", 9),
                 bg="#1f2937", fg="#d1d5db").pack(side="right", padx=10)

        self.content_frame = tk.Frame(self, bg="#f4f6f9")
        self.content_frame.pack(fill="both", expand=True)
        self.show_dashboard()

    def _switch_content(self, frame_cls):
        for w in self.content_frame.winfo_children():
            w.destroy()
        frame = frame_cls(self.content_frame, self.db, self.current_user)
        frame.pack(fill="both", expand=True)

    def show_dashboard(self):
        self._switch_content(DashboardFrame)

    def show_learning(self):
        self._switch_content(LearningFrame)

    def show_practice(self):
        self._switch_content(PracticeFrame)


if __name__ == "__main__":
    app = TypingTutorApp()
    app.mainloop()