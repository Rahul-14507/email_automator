"""GUI Application - Main Window with Tabbed Interface"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from pathlib import Path

from ..config_loader import ConfigLoader
from .adapter import BulkMailerAdapter
from .monitor import MonitorService
from ..utils.state_manager import StateManager


ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AutoMailer Pro")
        self.geometry("950x750")
        self.minsize(800, 600)

        # Load initial config
        self.config_loader = ConfigLoader()
        try:
            self.config = self.config_loader.load()
        except Exception:
            self.config = {}

        self.adapter = BulkMailerAdapter()
        self.monitor = MonitorService(self._on_monitor_trigger)
        self.state_manager = StateManager()

        self._init_layout()

    def _init_layout(self):
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Main TabView
        self.tabview = ctk.CTkTabview(self, corner_radius=10)
        self.tabview.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        # Add tabs
        self.tab_dashboard = self.tabview.add("📧 Dashboard")
        self.tab_history = self.tabview.add("📋 History")
        self.tab_settings = self.tabview.add("⚙️ Settings")

        # Build each tab
        self._build_dashboard_tab()
        self._build_history_tab()
        self._build_settings_tab()

    # ===================== DASHBOARD TAB =====================
    def _build_dashboard_tab(self):
        tab = self.tab_dashboard
        tab.grid_columnconfigure(0, weight=1)

        # Header
        header = ctk.CTkLabel(tab, text="Send Personalized Emails", font=ctk.CTkFont(size=24, weight="bold"))
        header.grid(row=0, column=0, pady=(10, 20), sticky="w")

        # Input Frame
        input_frame = ctk.CTkFrame(tab)
        input_frame.grid(row=1, column=0, sticky="ew", pady=10)
        input_frame.grid_columnconfigure(1, weight=1)

        # Recipient File
        ctk.CTkLabel(input_frame, text="Recipients:", width=120, anchor="w").grid(row=0, column=0, padx=10, pady=8)
        self.file_entry = ctk.CTkEntry(input_frame, placeholder_text="Excel, CSV, or Google Sheet URL")
        self.file_entry.grid(row=0, column=1, padx=5, pady=8, sticky="ew")
        ctk.CTkButton(input_frame, text="Browse", width=80, command=self._browse_recipients).grid(row=0, column=2, padx=10, pady=8)

        # Template File
        ctk.CTkLabel(input_frame, text="Template:", width=120, anchor="w").grid(row=1, column=0, padx=10, pady=8)
        default_template = self.config.get('pdf', {}).get('template_path', 'certificate_template.docx')
        self.template_entry = ctk.CTkEntry(input_frame, placeholder_text="DOCX file or Google Doc URL")
        self.template_entry.grid(row=1, column=1, padx=5, pady=8, sticky="ew")
        if default_template:
            self.template_entry.insert(0, default_template)
        ctk.CTkButton(input_frame, text="Browse", width=80, command=self._browse_template).grid(row=1, column=2, padx=10, pady=8)

        # Credentials Frame
        creds_frame = ctk.CTkFrame(tab)
        creds_frame.grid(row=2, column=0, sticky="ew", pady=10)
        creds_frame.grid_columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(creds_frame, text="Gmail:", width=60, anchor="w").grid(row=0, column=0, padx=10, pady=8)
        self.email_entry = ctk.CTkEntry(creds_frame, placeholder_text="your.email@gmail.com")
        self.email_entry.grid(row=0, column=1, padx=5, pady=8, sticky="ew")
        env_user = os.environ.get('SMTP_USERNAME', '')
        if env_user:
            self.email_entry.insert(0, env_user)

        ctk.CTkLabel(creds_frame, text="Password:", width=80, anchor="w").grid(row=0, column=2, padx=10, pady=8)
        self.pass_entry = ctk.CTkEntry(creds_frame, placeholder_text="App Password", show="*")
        self.pass_entry.grid(row=0, column=3, padx=5, pady=8, sticky="ew")
        env_pass = os.environ.get('SMTP_PASSWORD', '')
        if env_pass:
            self.pass_entry.insert(0, env_pass)

        # Action Button
        self.start_btn = ctk.CTkButton(
            tab,
            text="🚀 Start Sending",
            command=self.start_process,
            height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#28a745",
            hover_color="#218838"
        )
        self.start_btn.grid(row=3, column=0, pady=20, sticky="ew")

        # Progress
        self.progress_bar = ctk.CTkProgressBar(tab, height=15)
        self.progress_bar.grid(row=4, column=0, sticky="ew", pady=(0, 5))
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(tab, text="Ready", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=5, column=0, sticky="w")

        # Logs
        log_label = ctk.CTkLabel(tab, text="Activity Log", font=ctk.CTkFont(size=14, weight="bold"))
        log_label.grid(row=6, column=0, sticky="w", pady=(15, 5))

        self.log_textbox = ctk.CTkTextbox(tab, height=180, font=ctk.CTkFont(size=11))
        self.log_textbox.grid(row=7, column=0, sticky="nsew", pady=(0, 10))
        self.log_textbox.configure(state="disabled")
        tab.grid_rowconfigure(7, weight=1)

    # ===================== HISTORY TAB =====================
    def _build_history_tab(self):
        tab = self.tab_history
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(tab, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=10)
        header_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header_frame, text="Processed Emails", font=ctk.CTkFont(size=20, weight="bold")).grid(row=0, column=0, sticky="w")

        btn_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        btn_frame.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(btn_frame, text="🔄 Refresh", width=100, command=self._refresh_history).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑️ Clear All", width=100, fg_color="#dc3545", hover_color="#c82333", command=self._clear_history).pack(side="left", padx=5)

        # Email List
        self.history_frame = ctk.CTkScrollableFrame(tab)
        self.history_frame.grid(row=1, column=0, sticky="nsew", pady=10)
        self.history_frame.grid_columnconfigure(0, weight=1)

        # Count label
        self.history_count_label = ctk.CTkLabel(tab, text="", font=ctk.CTkFont(size=12))
        self.history_count_label.grid(row=2, column=0, sticky="w", pady=5)

        self._refresh_history()

    def _refresh_history(self):
        # Clear existing
        for widget in self.history_frame.winfo_children():
            widget.destroy()

        self.state_manager.load_state()
        emails = sorted(self.state_manager.processed_emails)

        if not emails:
            ctk.CTkLabel(self.history_frame, text="No emails processed yet.", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=20)
            self.history_count_label.configure(text="Total: 0 emails")
            return

        for i, email in enumerate(emails):
            row_frame = ctk.CTkFrame(self.history_frame)
            row_frame.grid(row=i, column=0, sticky="ew", pady=2, padx=5)
            row_frame.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(row_frame, text=f"{i+1}.", width=40).grid(row=0, column=0, padx=5)
            ctk.CTkLabel(row_frame, text=email, anchor="w").grid(row=0, column=1, sticky="ew", padx=5)

        self.history_count_label.configure(text=f"Total: {len(emails)} emails")

    def _clear_history(self):
        if messagebox.askyesno("Confirm Clear", "Are you sure you want to clear all processed email history?\n\nThis cannot be undone."):
            self.state_manager.clear_state()
            self._refresh_history()
            self.log("History cleared.\n")

    # ===================== SETTINGS TAB =====================
    def _build_settings_tab(self):
        tab = self.tab_settings
        tab.grid_columnconfigure(0, weight=1)

        # Header
        header = ctk.CTkLabel(tab, text="Settings", font=ctk.CTkFont(size=20, weight="bold"))
        header.grid(row=0, column=0, pady=(10, 20), sticky="w")

        # Monitoring Section
        monitor_frame = ctk.CTkFrame(tab)
        monitor_frame.grid(row=1, column=0, sticky="ew", pady=10)
        monitor_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(monitor_frame, text="🔄 Smart Monitoring", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(10, 5))

        self.monitor_var = ctk.BooleanVar(value=False)
        self.monitor_switch = ctk.CTkSwitch(monitor_frame, text="Enable Monitoring", command=self.toggle_monitoring, variable=self.monitor_var)
        self.monitor_switch.grid(row=1, column=0, padx=10, pady=10, sticky="w")

        ctk.CTkLabel(monitor_frame, text="Interval (mins):").grid(row=1, column=1, padx=5, sticky="e")
        self.interval_entry = ctk.CTkEntry(monitor_frame, width=60)
        self.interval_entry.grid(row=1, column=2, padx=10, pady=10)
        self.interval_entry.insert(0, "15")

        # PDF Settings
        pdf_frame = ctk.CTkFrame(tab)
        pdf_frame.grid(row=2, column=0, sticky="ew", pady=10)

        ctk.CTkLabel(pdf_frame, text="📄 PDF Settings", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))

        self.keep_pdf_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(pdf_frame, text="Keep generated PDFs after sending", variable=self.keep_pdf_var).grid(row=1, column=0, padx=10, pady=10, sticky="w")

        # Info Section
        info_frame = ctk.CTkFrame(tab)
        info_frame.grid(row=3, column=0, sticky="ew", pady=10)

        ctk.CTkLabel(info_frame, text="ℹ️ Information", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))
        ctk.CTkLabel(info_frame, text="Downloaded sheets are saved to: ./downloads/", anchor="w").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        ctk.CTkLabel(info_frame, text="Processed emails list: ./processed_emails.json", anchor="w").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        ctk.CTkLabel(info_frame, text="Generated PDFs: ./output/pdfs/", anchor="w").grid(row=3, column=0, sticky="w", padx=10, pady=(5, 10))

    # ===================== HELPER METHODS =====================
    def _browse_recipients(self):
        filename = filedialog.askopenfilename(filetypes=[("Data Files", "*.xlsx *.csv *.json")])
        if filename:
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, filename)

    def _browse_template(self):
        filename = filedialog.askopenfilename(filetypes=[("Word Documents", "*.docx")])
        if filename:
            self.template_entry.delete(0, "end")
            self.template_entry.insert(0, filename)

    def toggle_monitoring(self):
        if self.monitor_var.get():
            try:
                interval = int(self.interval_entry.get())
                self.monitor.start(interval)
                self.status_label.configure(text=f"Monitoring active (Every {interval} mins)...")
                self.start_btn.configure(state="disabled")
                self.log(f"Started monitoring (Interval: {interval}m)\n")
            except ValueError:
                messagebox.showerror("Invalid Input", "Interval must be a number (minutes)")
                self.monitor_var.set(False)
        else:
            self.monitor.stop()
            self.status_label.configure(text="Monitoring stopped")
            self.start_btn.configure(state="normal")
            self.log("Stopped monitoring.\n")

    def _on_monitor_trigger(self):
        self.after(0, lambda: self.start_process(is_auto=True))

    def log(self, message):
        self.log_textbox.configure(state="normal")
        self.log_textbox.insert("end", message)
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    def update_progress(self, percentage, status_text):
        self.progress_bar.set(percentage)
        self.status_label.configure(text=status_text)

    def on_complete(self, result):
        # Refresh history
        self._refresh_history()

        if self.monitor_var.get():
            self.status_label.configure(text="Monitoring active... Waiting for next cycle")
            if result:
                self.log(f"Batch Complete. Sent: {result.sent_successfully}, Skipped: {result.skipped}\n")
            else:
                self.log("Batch Failed.\n")
        else:
            self.start_btn.configure(state="normal")
            if result:
                msg = f"Completed!\nSent: {result.sent_successfully}\nFailed: {result.failed}\nSkipped: {result.skipped}"
                messagebox.showinfo("Done", msg)
                self.status_label.configure(text="Ready")
            else:
                messagebox.showerror("Error", "Process failed. Check logs.")
                self.status_label.configure(text="Error")

    def start_process(self, is_auto=False):
        if self.adapter.is_running:
            self.log("Process already running, skipping...\n")
            return

        input_file = self.file_entry.get()
        template = self.template_entry.get()
        username = self.email_entry.get()
        password = self.pass_entry.get()

        if not all([input_file, template, username, password]):
            if not is_auto:
                messagebox.showwarning("Missing inputs", "Please fill all fields")
            else:
                self.log("Error: Missing inputs for auto-process\n")
            return

        if not input_file.startswith(('http://', 'https://')) and not os.path.exists(input_file):
            if not is_auto:
                messagebox.showerror("Error", f"Input file not found: {input_file}")
            else:
                self.log(f"Error: Input file missing: {input_file}\n")
            return

        if not is_auto:
            self.start_btn.configure(state="disabled")

        self.log_textbox.configure(state="normal")
        if not is_auto:
            self.log_textbox.delete("1.0", "end")
        self.log_textbox.configure(state="disabled")

        self.config['pdf']['delete_after_send'] = not self.keep_pdf_var.get()

        # Always send (no dry run)
        self.adapter.run_bulk_mail(
            config=self.config,
            input_file=input_file,
            template_path=template,
            email_creds={'username': username, 'password': password},
            dry_run=False,  # Dry Run removed as per user request
            progress_callback=lambda p, s: self.after(0, self.update_progress, p, s),
            log_callback=lambda m: self.after(0, self.log, m),
            completion_callback=lambda r: self.after(0, self.on_complete, r)
        )
