# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Gavin Childers

"""Entry point for the AutoClicker v2.0 application."""
import tkinter as tk
from src.config import ClickerConfig
from src.engine import ClickerEngine
from src.listener import HotkeyListener
from src.gui import AutoClickerGUI


def main() -> None:
    root = tk.Tk()
    config = ClickerConfig()

    # Create engine and listener before wiring the GUI status callback
    engine = ClickerEngine(config=config)
    listener = HotkeyListener(config=config, on_trigger=engine.toggle)
    gui = AutoClickerGUI(root=root, config=config, engine=engine, listener=listener)

    # Route engine state changes safely back to the GUI
    engine._on_state_change = gui.update_status

    listener.start()
    root.mainloop()


if __name__ == "__main__":
    main()