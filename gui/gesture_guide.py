"""Readable gesture reference used by the in-app guide tab."""
import tkinter as tk
from tkinter import ttk


class GestureGuide(ttk.Frame):
    ITEMS = [
        ("☝", "Index finger", "Move cursor across the screen"),
        ("👌", "Index + thumb pinch", "Tap to click · hold to drag"),
        ("✌", "Two fingers", "Tap to right-click · move to scroll"),
        ("✊", "Closed fist", "Pause gesture control"),
        ("✋", "Open palm", "Resume gesture control"),
        ("🤟", "Three fingers", "Switch apps with Alt + Tab"),
        ("🖐", "Four fingers", "Show desktop with Win + D"),
        ("👍", "Thumb only", "Custom shortcut (optional)"),
    ]

    def __init__(self, master, **kwargs):
        super().__init__(master, padding=20, **kwargs)
        ttk.Label(self, text="Gesture guide", style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(self, text="Hold a pose briefly so the controller can confirm it.", style="Muted.TLabel").pack(anchor="w", pady=(4, 16))
        grid = ttk.Frame(self)
        grid.pack(fill="both", expand=True)
        for index, (icon, name, action) in enumerate(self.ITEMS):
            card = ttk.Frame(grid, style="Card.TFrame", padding=16)
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=6, pady=6)
            ttk.Label(card, text=icon, font=("Segoe UI Emoji", 26), style="Card.TLabel").pack(anchor="w")
            ttk.Label(card, text=name, style="CardTitle.TLabel").pack(anchor="w", pady=(8, 3))
            ttk.Label(card, text=action, style="Card.TLabel", wraplength=300).pack(anchor="w")
        for column in range(2):
            grid.columnconfigure(column, weight=1)
        for row in range(4):
            grid.rowconfigure(row, weight=1)
