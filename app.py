from __future__ import annotations

import os
import queue
import random
import threading
import time
import traceback
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from blog_reader import DEFAULT_BLOG, BlogPost, fetch_all_posts, load_post_url
from comments import generate_comment, generate_ollama_comment
from media import build_video, find_ffmpeg
from speech import list_voices, save_speech, speak_now

APP_NAME = "AI-ML-HoneyVig Desktop Studio"
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT = BASE_DIR / "output"


class DesktopStudio:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1390x900")
        self.root.minsize(1120, 740)
        self.root.configure(bg="#edf1f7")
        self.posts: list[BlogPost] = []
        self.current_post: BlogPost | None = None
        self.image_path = ""
        self.existing_audio_path = ""
        self.output_dir = str(DEFAULT_OUTPUT)
        self.busy = False
        self.voice_map: dict[str, str] = {"System default": ""}
        self._configure_style()
        self._build_ui()
        self._load_voices()
        DEFAULT_OUTPUT.mkdir(parents=True, exist_ok=True)
        self._log("Ready. Fetch posts from the AI-ML-HoneyVig blog or paste an article URL.")

    def _configure_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background="#edf1f7")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("TLabel", background="#edf1f7", foreground="#162237", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), foreground="#10213d")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 9), foreground="#64748b")
        style.configure("PanelTitle.TLabel", background="#ffffff", font=("Segoe UI", 11, "bold"), foreground="#162237")
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 7))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9))
        style.map("Accent.TButton", background=[("active", "#174a8b"), ("!disabled", "#2167b5")], foreground=[("!disabled", "white")])
        style.configure("Treeview", font=("Segoe UI", 9), rowheight=27)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        style.configure("TNotebook", background="#edf1f7", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(15, 9), font=("Segoe UI", 9, "bold"))

    def _build_ui(self):
        header = ttk.Frame(self.root, padding=(18, 14, 18, 8))
        header.pack(fill="x")
        title_col = ttk.Frame(header)
        title_col.pack(side="left", fill="x", expand=True)
        ttk.Label(title_col, text="AI-ML-HoneyVig Desktop Studio", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_col, text="Browse Blogger posts • speak articles • create randomized videos • draft relevant comments", style="Subtitle.TLabel").pack(anchor="w", pady=(3, 0))
        self.status_var = tk.StringVar(value="Ready")
        self.status_label = ttk.Label(header, textvariable=self.status_var, style="Subtitle.TLabel")
        self.status_label.pack(side="right", padx=10)

        blog_panel = ttk.Frame(self.root, style="Panel.TFrame", padding=10)
        blog_panel.pack(fill="x", padx=18, pady=(0, 10))
        ttk.Label(blog_panel, text="Blogger source", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.blog_url_var = tk.StringVar(value=DEFAULT_BLOG)
        ttk.Entry(blog_panel, textvariable=self.blog_url_var).grid(row=0, column=1, sticky="ew", padx=4)
        self.fetch_btn = ttk.Button(blog_panel, text="Fetch all posts", style="Accent.TButton", command=self.fetch_posts)
        self.fetch_btn.grid(row=0, column=2, padx=(8, 3))
        blog_panel.columnconfigure(1, weight=1)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        self.library_tab = ttk.Frame(self.notebook, padding=12)
        self.media_tab = ttk.Frame(self.notebook, padding=12)
        self.comments_tab = ttk.Frame(self.notebook, padding=12)
        self.settings_tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(self.library_tab, text="Posts & Article")
        self.notebook.add(self.media_tab, text="Speak & Create Video")
        self.notebook.add(self.comments_tab, text="Comment Studio")
        self.notebook.add(self.settings_tab, text="Settings & Activity")
        self._build_library_tab()
        self._build_media_tab()
        self._build_comments_tab()
        self._build_settings_tab()

    def _build_library_tab(self):
        self.library_tab.columnconfigure(0, weight=1, minsize=370)
        self.library_tab.columnconfigure(1, weight=3)
        self.library_tab.rowconfigure(0, weight=1)
        left = ttk.Frame(self.library_tab, style="Panel.TFrame", padding=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(left, text="Blog posts", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 6))
        columns = ("date", "title")
        self.posts_tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse")
        self.posts_tree.heading("date", text="Date")
        self.posts_tree.heading("title", text="Post title")
        self.posts_tree.column("date", width=85, minwidth=75, stretch=False)
        self.posts_tree.column("title", width=250, minwidth=160, stretch=True)
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.posts_tree.yview)
        self.posts_tree.configure(yscrollcommand=scroll.set)
        self.posts_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.posts_tree.bind("<<TreeviewSelect>>", self.on_post_selected)
        self.posts_tree.bind("<Double-1>", lambda _event: self.load_selected_post())
        right = ttk.Frame(self.library_tab, style="Panel.TFrame", padding=10)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(4, weight=1)
        ttk.Label(right, text="Load a specific article", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w")
        url_row = ttk.Frame(right, style="Panel.TFrame")
        url_row.grid(row=1, column=0, sticky="ew", pady=7)
        url_row.columnconfigure(0, weight=1)
        self.article_url_var = tk.StringVar()
        ttk.Entry(url_row, textvariable=self.article_url_var).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(url_row, text="Load URL", command=self.load_url).grid(row=0, column=1)
        controls = ttk.Frame(right, style="Panel.TFrame")
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 7))
        ttk.Button(controls, text="Load selected post", command=self.load_selected_post).pack(side="left")
        ttk.Button(controls, text="Save article text…", command=self.save_article_text).pack(side="left", padx=6)
        ttk.Button(controls, text="Clear editor", command=self.clear_article).pack(side="left")
        ttk.Label(right, text="Article text / narration script (editable)", style="PanelTitle.TLabel").grid(row=3, column=0, sticky="nw")
        editor_frame = ttk.Frame(right, style="Panel.TFrame")
        editor_frame.grid(row=4, column=0, sticky="nsew", pady=(5, 0))
        editor_frame.columnconfigure(0, weight=1)
        editor_frame.rowconfigure(0, weight=1)
        self.article_text = tk.Text(editor_frame, wrap="word", undo=True, font=("Segoe UI", 10), padx=10, pady=10, height=20, relief="solid", bd=1)
        editor_scroll = ttk.Scrollbar(editor_frame, orient="vertical", command=self.article_text.yview)
        self.article_text.configure(yscrollcommand=editor_scroll.set)
        self.article_text.grid(row=0, column=0, sticky="nsew")
        editor_scroll.grid(row=0, column=1, sticky="ns")
        self.article_title_var = tk.StringVar(value="")
        ttk.Label(right, textvariable=self.article_title_var, style="Subtitle.TLabel").grid(row=5, column=0, sticky="w", pady=(6, 0))

    def _build_media_tab(self):
        self.media_tab.columnconfigure(0, weight=1)
        self.media_tab.columnconfigure(1, weight=1)
        left = ttk.Frame(self.media_tab, style="Panel.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        right = ttk.Frame(self.media_tab, style="Panel.TFrame", padding=14)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(left, text="Audio / text-to-speech", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(left, text="Uses the current article editor text. You can edit it in Posts & Article.", style="Subtitle.TLabel", wraplength=500).pack(anchor="w", pady=(4, 12))
        ttk.Label(left, text="Windows voice").pack(anchor="w")
        self.voice_var = tk.StringVar(value="System default")
        self.voice_combo = ttk.Combobox(left, textvariable=self.voice_var, state="readonly")
        self.voice_combo.pack(fill="x", pady=(3, 10))
        rate_row = ttk.Frame(left, style="Panel.TFrame")
        rate_row.pack(fill="x", pady=5)
        ttk.Label(rate_row, text="Speaking rate").pack(side="left")
        self.rate_var = tk.IntVar(value=175)
        ttk.Spinbox(rate_row, from_=100, to=250, increment=5, textvariable=self.rate_var, width=8).pack(side="left", padx=10)
        audio_btns = ttk.Frame(left, style="Panel.TFrame")
        audio_btns.pack(fill="x", pady=(12, 8))
        ttk.Button(audio_btns, text="Speak now", style="Accent.TButton", command=self.speak_article).pack(side="left")
        ttk.Button(audio_btns, text="Save audio WAV…", command=self.save_audio).pack(side="left", padx=8)
        ttk.Button(left, text="Choose existing audio…", command=self.choose_existing_audio).pack(anchor="w", pady=(8, 2))
        self.existing_audio_label = ttk.Label(left, text="No imported audio selected", style="Subtitle.TLabel", wraplength=500)
        self.existing_audio_label.pack(anchor="w", pady=(2, 0))

        ttk.Label(right, text="Random tutorial video", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(right, text="Creates a themed slideshow video from the current article text. Add a PNG/JPG image or generate without an image.", style="Subtitle.TLabel", wraplength=520).pack(anchor="w", pady=(4, 12))
        image_row = ttk.Frame(right, style="Panel.TFrame")
        image_row.pack(fill="x")
        self.use_image_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(image_row, text="Use a selected PNG/JPG image", variable=self.use_image_var).pack(side="left")
        ttk.Button(image_row, text="Choose image…", command=self.choose_image).pack(side="right")
        self.image_label = ttk.Label(right, text="No image selected — video will be generated without an image.", style="Subtitle.TLabel", wraplength=520)
        self.image_label.pack(anchor="w", pady=(5, 10))
        aspect_row = ttk.Frame(right, style="Panel.TFrame")
        aspect_row.pack(fill="x", pady=4)
        ttk.Label(aspect_row, text="Video format").pack(side="left")
        self.aspect_var = tk.StringVar(value="Landscape 16:9")
        ttk.Combobox(aspect_row, textvariable=self.aspect_var, values=["Landscape 16:9", "Vertical 9:16"], state="readonly", width=20).pack(side="left", padx=10)
        self.include_voice_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(right, text="Include narration audio (generate from Windows voice if no audio selected)", variable=self.include_voice_var, wraplength=520).pack(anchor="w", pady=(10, 7))
        self.random_video_btn = ttk.Button(right, text="Generate random video MP4…", style="Accent.TButton", command=self.generate_video)
        self.random_video_btn.pack(anchor="w", pady=(5, 5))
        ttk.Label(right, text="The random part changes the visual theme and card styling. The article's extracted points remain in original reading order.", style="Subtitle.TLabel", wraplength=520).pack(anchor="w", pady=(7, 0))

    def _build_comments_tab(self):
        self.comments_tab.columnconfigure(0, weight=1)
        self.comments_tab.columnconfigure(1, weight=1)
        left = ttk.Frame(self.comments_tab, style="Panel.TFrame", padding=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        right = ttk.Frame(self.comments_tab, style="Panel.TFrame", padding=14)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(left, text="Comment for selected post", style="PanelTitle.TLabel").pack(anchor="w")
        self.comment_post_var = tk.StringVar(value="No post selected")
        ttk.Label(left, textvariable=self.comment_post_var, wraplength=500, style="Subtitle.TLabel").pack(anchor="w", pady=(5, 12))
        ttk.Label(left, text="Your points / supplied text to include").pack(anchor="w")
        self.comment_context = tk.Text(left, height=9, wrap="word", font=("Segoe UI", 10), padx=8, pady=8)
        self.comment_context.pack(fill="both", expand=True, pady=(4, 10))
        style_row = ttk.Frame(left, style="Panel.TFrame")
        style_row.pack(fill="x", pady=4)
        ttk.Label(style_row, text="Comment style").pack(side="left")
        self.comment_style_var = tk.StringVar(value="Random")
        ttk.Combobox(style_row, textvariable=self.comment_style_var, values=["Random", "Thoughtful", "Question", "Appreciative", "Practical", "Technical"], state="readonly", width=18).pack(side="left", padx=8)
        self.use_ollama_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(left, text="Use local Ollama AI (optional)", variable=self.use_ollama_var).pack(anchor="w", pady=(8, 2))
        self.ollama_model_var = tk.StringVar(value="llama3.2")
        model_row = ttk.Frame(left, style="Panel.TFrame")
        model_row.pack(fill="x", pady=(2, 8))
        ttk.Label(model_row, text="Ollama model").pack(side="left")
        ttk.Entry(model_row, textvariable=self.ollama_model_var, width=22).pack(side="left", padx=8)
        ttk.Button(left, text="Generate comment from selected post", style="Accent.TButton", command=self.make_comment).pack(anchor="w", pady=(5, 4))
        ttk.Label(left, text="Draft only: the app does not publish comments to Blogger.", style="Subtitle.TLabel", wraplength=500).pack(anchor="w", pady=(5, 0))
        ttk.Label(right, text="Editable comment draft", style="PanelTitle.TLabel").pack(anchor="w")
        self.comment_text = tk.Text(right, wrap="word", height=21, font=("Segoe UI", 10), padx=10, pady=10)
        self.comment_text.pack(fill="both", expand=True, pady=(8, 10))
        btns = ttk.Frame(right, style="Panel.TFrame")
        btns.pack(fill="x")
        ttk.Button(btns, text="Copy comment", command=self.copy_comment).pack(side="left")
        ttk.Button(btns, text="Save comment…", command=self.save_comment).pack(side="left", padx=8)
        ttk.Button(btns, text="Clear", command=lambda: self.comment_text.delete("1.0", "end")).pack(side="left")

    def _build_settings_tab(self):
        panel = ttk.Frame(self.settings_tab, style="Panel.TFrame", padding=14)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Settings", style="PanelTitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Output folder", style="PanelTitle.TLabel").pack(anchor="w", pady=(14, 4))
        row = ttk.Frame(panel, style="Panel.TFrame")
        row.pack(fill="x")
        self.output_var = tk.StringVar(value=str(DEFAULT_OUTPUT))
        ttk.Entry(row, textvariable=self.output_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Browse…", command=self.choose_output_dir).pack(side="left", padx=7)
        ttk.Label(panel, text="Activity log", style="PanelTitle.TLabel").pack(anchor="w", pady=(15, 5))
        self.log_text = tk.Text(panel, height=22, wrap="word", font=("Consolas", 9), bg="#101827", fg="#d7e2f0", insertbackground="white", padx=10, pady=10)
        self.log_text.pack(fill="both", expand=True)
        ttk.Label(panel, text="Video export uses FFmpeg. If not on PATH, the app can use the imageio-ffmpeg package installed by requirements.txt.", style="Subtitle.TLabel", wraplength=900).pack(anchor="w", pady=(8, 0))

    def _load_voices(self):
        def worker():
            voices = list_voices()
            self.root.after(0, lambda: self._set_voices(voices))
        threading.Thread(target=worker, daemon=True).start()

    def _set_voices(self, voices):
        values = ["System default"]
        self.voice_map = {"System default": ""}
        for name, voice_id in voices:
            label = name.strip() or f"Voice {len(values)}"
            if label in self.voice_map:
                label = f"{label} ({len(values)})"
            values.append(label)
            self.voice_map[label] = voice_id
        self.voice_combo["values"] = values
        self.voice_var.set(values[0])
        self._log(f"Detected {len(voices)} Windows speech voice(s)." if voices else "No speech voices detected yet. Check Windows speech settings / pyttsx3.")

    def _log(self, message: str):
        timestamp = time.strftime("%H:%M:%S")
        if hasattr(self, "log_text"):
            self.log_text.insert("end", f"[{timestamp}] {message}\n")
            self.log_text.see("end")
        self.status_var.set(message[:115])

    def _run_worker(self, label: str, fn, on_success=None):
        if self.busy:
            messagebox.showinfo(APP_NAME, "Another operation is running. Please wait for it to finish.")
            return
        self.busy = True
        self._log(label + "…")

        def worker():
            try:
                result = fn()
                self.root.after(0, lambda: self._job_done(label, result, on_success))
            except Exception as exc:
                details = str(exc)
                self.root.after(0, lambda: self._job_failed(label, details))
        threading.Thread(target=worker, daemon=True).start()

    def _job_done(self, label, result, callback):
        self.busy = False
        self._log(label + " completed.")
        if callback:
            callback(result)

    def _job_failed(self, label, details):
        self.busy = False
        if hasattr(self, "random_video_btn"):
            self.random_video_btn.configure(state="normal")
        self._log(f"{label} failed: {details}")
        messagebox.showerror(APP_NAME, f"{label} failed:\n\n{details}")

    def fetch_posts(self):
        blog = self.blog_url_var.get().strip()
        self._run_worker("Fetching Blogger posts", lambda: fetch_all_posts(blog), self._on_posts_fetched)

    def _on_posts_fetched(self, posts):
        self.posts = posts
        self.posts_tree.delete(*self.posts_tree.get_children())
        for i, post in enumerate(posts):
            self.posts_tree.insert("", "end", iid=str(i), values=(post.published, post.title))
        self._log(f"Loaded {len(posts)} post(s) from {self.blog_url_var.get().strip()}.")
        if not posts:
            messagebox.showinfo(APP_NAME, "No posts were returned. Check the blog URL and public Blogger feed settings.")

    def on_post_selected(self, _event=None):
        selected = self.posts_tree.selection()
        if not selected:
            return
        try:
            post = self.posts[int(selected[0])]
        except (ValueError, IndexError):
            return
        self.current_post = post
        self.article_url_var.set(post.url)
        self.article_title_var.set(post.title)
        self.comment_post_var.set(post.title)

    def load_selected_post(self):
        selected = self.posts_tree.selection()
        if not selected:
            messagebox.showinfo(APP_NAME, "Select a post in the list first.")
            return
        post = self.posts[int(selected[0])]
        self.current_post = post
        self.article_text.delete("1.0", "end")
        self.article_text.insert("1.0", post.content)
        self.article_title_var.set(post.title)
        self.article_url_var.set(post.url)
        self.comment_post_var.set(post.title)
        self._log(f"Loaded selected post: {post.title}")
        self.notebook.select(self.library_tab)

    def load_url(self):
        url = self.article_url_var.get().strip()
        self._run_worker("Loading article URL", lambda: load_post_url(url), self._on_url_loaded)

    def _on_url_loaded(self, post):
        self.current_post = post
        self.article_text.delete("1.0", "end")
        self.article_text.insert("1.0", post.content)
        self.article_title_var.set(post.title)
        self.article_url_var.set(post.url)
        self.comment_post_var.set(post.title)
        self._log(f"Loaded article URL: {post.title}")

    def clear_article(self):
        self.current_post = None
        self.article_text.delete("1.0", "end")
        self.article_title_var.set("Typed text / custom narration")
        self.comment_post_var.set("Custom text (no blog post selected)")

    def article_content(self):
        return self.article_text.get("1.0", "end").strip()

    def article_title(self):
        title = self.article_title_var.get().strip()
        return title or (self.current_post.title if self.current_post else "AI-ML-HoneyVig Tutorial")

    def save_article_text(self):
        text = self.article_content()
        if not text:
            messagebox.showinfo(APP_NAME, "There is no text to save.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text file", "*.txt")], initialdir=self.output_var.get())
        if path:
            Path(path).write_text(text, encoding="utf-8")
            self._log(f"Saved article text: {path}")

    def selected_voice_id(self):
        return self.voice_map.get(self.voice_var.get(), "")

    def speak_article(self):
        text = self.article_content()
        if not text:
            messagebox.showinfo(APP_NAME, "Load a post or type text first.")
            return
        self._run_worker("Speaking article", lambda: speak_now(text, self.selected_voice_id(), self.rate_var.get()), lambda _: self._log("Speech playback finished."))

    def save_audio(self):
        text = self.article_content()
        if not text:
            messagebox.showinfo(APP_NAME, "Load a post or type text first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".wav", filetypes=[("WAV audio", "*.wav")], initialdir=self.output_var.get(), initialfile="ai_ml_honeyvig_narration.wav")
        if not path:
            return
        self._run_worker("Creating WAV narration", lambda: save_speech(text, path, self.selected_voice_id(), self.rate_var.get()), lambda result: messagebox.showinfo(APP_NAME, f"Audio saved:\n{result}"))

    def choose_existing_audio(self):
        path = filedialog.askopenfilename(filetypes=[("Audio files", "*.wav *.mp3 *.m4a *.aac *.ogg"), ("All files", "*.*")])
        if path:
            self.existing_audio_path = path
            self.existing_audio_label.configure(text=path)
            self._log(f"Selected narration audio: {path}")

    def choose_image(self):
        path = filedialog.askopenfilename(filetypes=[("PNG / JPEG images", "*.png *.jpg *.jpeg *.webp"), ("All files", "*.*")])
        if path:
            self.image_path = path
            self.image_label.configure(text=path)
            self.use_image_var.set(True)

    def generate_video(self):
        text = self.article_content()
        if not text:
            messagebox.showinfo(APP_NAME, "Load a blog post or type text before generating a video.")
            return
        if self.use_image_var.get() and not self.image_path:
            messagebox.showinfo(APP_NAME, "Choose a PNG/JPG image or uncheck the image option to make a video without an image.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4 video", "*.mp4")], initialdir=self.output_var.get(), initialfile="ai_ml_honeyvig_random_video.mp4")
        if not path:
            return
        title = self.article_title()
        include_voice = self.include_voice_var.get()
        audio_path = self.existing_audio_path
        if not include_voice:
            audio_path = ""
        self.random_video_btn.configure(state="disabled")

        def task():
            nonlocal audio_path
            if include_voice and not audio_path:
                audio_path = str(Path(path).with_name(Path(path).stem + "_narration.wav"))
                save_speech(text, audio_path, self.selected_voice_id(), self.rate_var.get())
            return build_video(
                title=title,
                text=text,
                output_path=path,
                image_path=self.image_path,
                include_image=self.use_image_var.get(),
                audio_path=audio_path,
                vertical=self.aspect_var.get().startswith("Vertical"),
            )

        self._run_worker("Generating random MP4 video", task, self._video_done)

    def _video_done(self, result):
        self.random_video_btn.configure(state="normal")
        video, srt, assets = result
        self._log(f"Video exported: {video}")
        messagebox.showinfo(APP_NAME, f"Video created successfully.\n\nMP4: {video}\n\nSubtitles: {srt}\n\nScene images: {assets}")

    def make_comment(self):
        title = self.current_post.title if self.current_post else self.article_title()
        content = self.current_post.content if self.current_post else self.article_content()
        if not content:
            messagebox.showinfo(APP_NAME, "Select a blog post or enter article text first.")
            return
        context = self.comment_context.get("1.0", "end").strip()
        style = self.comment_style_var.get()
        if self.use_ollama_var.get():
            model = self.ollama_model_var.get().strip() or "llama3.2"
            self._run_worker("Generating comment with Ollama", lambda: generate_ollama_comment(title, content, context, model), self._set_comment)
        else:
            try:
                comment = generate_comment(title, content, context, style)
                self._set_comment(comment)
            except Exception as exc:
                messagebox.showerror(APP_NAME, str(exc))

    def _set_comment(self, comment):
        self.comment_text.delete("1.0", "end")
        self.comment_text.insert("1.0", comment)
        self._log("Comment draft generated. Review and edit before using it.")

    def copy_comment(self):
        text = self.comment_text.get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(APP_NAME, "There is no comment to copy.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._log("Comment copied to clipboard.")

    def save_comment(self):
        text = self.comment_text.get("1.0", "end").strip()
        if not text:
            messagebox.showinfo(APP_NAME, "There is no comment to save.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text file", "*.txt")], initialdir=self.output_var.get(), initialfile="blog_comment_draft.txt")
        if path:
            Path(path).write_text(text, encoding="utf-8")
            self._log(f"Saved comment draft: {path}")

    def choose_output_dir(self):
        path = filedialog.askdirectory(initialdir=self.output_var.get())
        if path:
            self.output_var.set(path)
            self._log(f"Output folder set: {path}")


def main():
    root = tk.Tk()
    app = DesktopStudio(root)
    root.mainloop()


if __name__ == "__main__":
    main()
