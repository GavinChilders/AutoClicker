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

    NUMPAD_VK_NAMES = {
        96: "NUMPAD 0",
        97: "NUMPAD 1",
        98: "NUMPAD 2",
        99: "NUMPAD 3",
        100: "NUMPAD 4",
        101: "NUMPAD 5",
        102: "NUMPAD 6",
        103: "NUMPAD 7",
        104: "NUMPAD 8",
        105: "NUMPAD 9",
        106: "NUMPAD *",
        107: "NUMPAD +",
        109: "NUMPAD -",
        110: "NUMPAD .",
        111: "NUMPAD /",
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

    @classmethod
    def _format_hotkey(cls, key) -> str:
        """Converts a pynput key object into a readable string"""
        if isinstance(key, keyboard.Key):
            return key.name.upper()

        vk = getattr(key, "vk", None)
        if vk in cls.NUMPAD_VK_NAMES:
            return cls.NUMPAD_VK_NAMES[vk]

        char = getattr(key, "char", None)
        if char:
            return char.upper()

        if vk is not None:
            return f"KEY ({vk})"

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
        """Asks background pynput listener to capture the next key press"""
        if self.engine.is_running:
            messagebox.showwarning(
                "Engine Running", "Stop the Auto-Clicker before changing the hotkey"
            )
            return

        self.hotkey_var.set("Press any key...")
        self.listener.capture_next_key(self._on_pynput_key_captured)

    def _on_pynupt_key_captured(self, key) -> None:
        """Schedules hotkey update safely on the main tkinter thread."""
        self.root.after(0, self._apply_captured_hotkey, key)

    def _apply_captured_hotkey(self, key) -> None:
        """Saves the exact captured pynput key to config and updates UI labels."""
        try:
            self.config.hotkey = key
            label = self._format_hotkey(key)
            self.hotkey_var.set(label)
            self.toggle_btn.config(
                text=f"{'Stop' if self.engine.is_running else 'Start'} ({label})"
            )
        except ValueError as exc:
            messagebox.showerror("Invalid Hotkey", str(exc))
            self._sync_ui_from_config()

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