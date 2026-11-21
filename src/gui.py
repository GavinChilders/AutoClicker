# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Gavin Childers

"""Tkinter graphical user interface for the AutoClicker Application"""
import tkinter as tk
from tkinter import ttk, messagebox
from pynput.mouse import Button
from pynput import keyboard
from src.config import ClickerConfig
from src.engine import ClickerEngine
from src.listener import HotkeyListener

class AutoClickerGUI:
    """Main Application Window"""

    BUTTON_MAP = {
        "Left": Button.left,
        "Right": Button.right,
        "Middle": Button.unknown,
    }

    def __init__(
            self,
            root: tk.Tk,
            config: ClickerConfig,
            engine: ClickerEngine,
            listener: HotkeyListener,
    ):
        self.root = root
        self.config = config
        self.engine = engine
        self.listener = listener

        self._capturing_hotkey = False

        self.root.title("AutoClicker v2.0")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_widgets()
        self._sync_ui_from_config()

    def _build_widgets(self) -> None:
        """Creates and arranges all ttk widgets inside the main window."""
        main_frame = ttk.Frame(self.root, padding="16")
        main_frame.grid(row=0, column=0, sticky="nsew")

        # === Status Header ===
        self.status_var = tk.StringVar(value="Status: STOPPED")
        self.status_label = ttk.Label(
            main_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 11, "bold")
        )

        # === Click Interval Input ===
        ttk.Label(main_frame, text="Click Interval (sec):").grid(
            row=1, column=0, sticky="w", pady=4
        )
        self.interval_var = tk.StringVar()
        self.interval_entry = ttk.Entry(
            main_frame, textvariable=self.interval_var, width=15
        )
        self.interval_entry.grid(row=1,column=1,sticky="ew",padx=(8,0), pady=4)

        # === Mouse Button Dropdown ===
        ttk.Label(main_frame, text="Mouse Button:").grid(
            row=2,column=0,sticky="w",pady=4
        )
        self.button_var = tk.StringVar()
        self.button_combo = ttk.Combobox(
            main_frame,
            textvariable=self.button_var,
            values=list(self.BUTTON_MAP.keys()),
            state="readonly",
            width=13
        )
        self.button_combo.grid(row=2,column=1,sticky="ew",padx=(8,0),pady=4)

        # === Hotkey Selector ===
        ttk.Label(main_frame, text="Toggle Hotkey:").grid(
            row=3, column=0, sticky="w",padx=4
        )
        self.hotkey_var = tk.StringVar()
        self.hotkey_btn = ttk.Button(
            main_frame,
            textvariable=self.hotkey_var,
            command=self._start_hotkey_capture,
        )
        self.hotkey_btn.grid(row=3,column=1,sticky="ew",padx=(8,0), pady=4)

        # === Action Buttons ===
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=(14,0), sticky="ew")
        btn_frame.columnconfigure(0,weight=1)
        btn_frame.columnconfigure(1,weight=1)

        self.apply_btn = ttk.Button(
            btn_frame, text="Apply Settings", command=self._apply_settings
        )
        self.apply_btn.grid(row=0, column=0, sticky="ew", padx=(0,4))

        self.toggle_btn = ttk.Button(
            btn_frame, text="Start (Numpad 1)", command=self._on_toggle_clicked
        )
        self.toggle_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _sync_ui_from_config(self) -> None:
        """Populates widget values from current configuration"""
        self.interval_var.set(str(self.config.interval))
        for label, btn in self.BUTTON_MAP.items():
            if btn == self.config.button:
                self.button_var.set(label)
                break
        self.hotkey_var.set(self._format_hotkey(self.config.hotkey))

    @staticmethod
    def _format_hotkey(key) -> str:
        """Converts a pynput key object into a readable string"""
        if isinstance(key, keyboard.Key):
            return key.name.upper()
        if getattr(key, "vk", None) == 97: #TODO: Fix This section to include all numpad keys
            return "NUMPAD 1"
        if getattr(key, 'char', None):
            return key.char.upper()
        return str(key)

    def _apply_settings(self) -> bool:
        """Validates user inputs and updates ClickerConfig"""
        if self.engine.is_running:
            messagebox.showwarning(
                "Engine Running", "Stop Auto-Clicker before changing settings."
            )
            return False

        try:
            new_interval = float(self.interval_var.get())
            self.config.interval = new_interval
            self.config.button = self.BUTTON_MAP[self.BUTTON_MAP.get()]
            return True
        except ValueError as exc:
            messagebox.showerror("Invalid Setting", str(exc))
            self._sync_ui_from_config()
            return False

    def _on_toggle_clicked(self) -> None:
        """Applies settings when starting, then toggles engine"""
        if not self.engine.is_running:
            if not self._apply_settings():
                return
        self.engine.toggle()

    def _start_hotkey_capture(self) -> None:
        """Temporarily binds the next key press in the window as new hotkey"""
        if self.engine.is_running:
            messagebox.showwarning(
                "Engine Running", "Stop the Auto-Clicker before changing the hotkey"
            )
            return

        self._capturing_hotkey = True
        self.hotkey_var.set("Press Any Key...")
        self.root.bind("<KeyPress>", self._on_key_captured)

    def _on_key_captured(self, event: tk.Event) -> None:
        """Captures a tkinter key event, and converts into pynput hotkey"""
        if not self._capturing_hotkey:
            return

        self._capturing_hotkey = False
        self.root.unbind("<KeyPress>")

        # Map Special Keys (F1-F12, etc.) or Standard Characters to Pynput
        keysym = event.keysym.lower()
        if hasattr(keyboard.Key, keysym):
            new_key = getattr(keyboard.Key, keysym)
        elif event.keycode == 97 and keysym in ("kp_1","end","1"):
            new_key = keyboard.KeyCode.from_char(event.char.lower())
        else:
            self._sync_ui_from_config()
            return

        self.config.hotkey = new_key
        label = self._format_hotkey(new_key)
        self.hotkey_var(label)
        self.toggle_btn.config(text=f"{'Stop' if self.engine.is_running else 'Start'} ({label})")

    def update_status(self, running: bool) -> None:
        """Thread-safe callback invoked by engine when state changes"""
        self.root.after(0,self._apply_status_ui, running)

    def _apply_status_ui(self, running: bool) -> None:
        """Updates labels and buttons safeley on the main thread"""
        hotkey_text = self._format_hotkey(self.config.hotkey)
        if running:
            self.status_var.set("Status: RUNNING")
            self.toggle_btn.config(text=f"Stop ({hotkey_text})")
            self.interval_entry.config(state="disabled")
            self.button_combo.config(state="disabled")
            self.hotkey_btn.config(state="disabled")
        else:
            self.status_var.set("Status: STOPPED")
            self.toggle_btn.config(text=f"Start ({hotkey_text})")
            self.interval_entry.config(state="normal")
            self.button_combo.config(state="readonly")
            self.hotkey_btn.config(state="normal")

    def _on_close(self) -> None:
        """Cleanly stops background threads before destroying the window."""
        self.listener.stop()
        self.engine.stop()
        self.root.destroy()