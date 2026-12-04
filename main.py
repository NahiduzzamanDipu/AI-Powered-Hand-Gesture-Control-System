"""Launch the AI Vision-Based Hand Gesture Laptop Controller."""
import tkinter as tk
from gui.dashboard import Dashboard


def main():
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()


if __name__ == "__main__":
    main()
