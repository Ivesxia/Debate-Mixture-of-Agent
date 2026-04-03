import argparse
import tkinter as tk
from tkinter import ttk

from .ui.main_window import MoARunWindow


def main(argv=None):
    """Application entrypoint."""
    parser = argparse.ArgumentParser(description="Run DMoA GUI")
    parser.add_argument("--lang", choices=["en", "zh"], default="en", help="UI language")
    args = parser.parse_args(argv)

    root = tk.Tk()
    style = ttk.Style()
    style.theme_use('clam')
    app = MoARunWindow(root, lang=args.lang)
    root.mainloop()


if __name__ == "__main__":
    main()
