# src/main.py
import os
import sys

# Ensure project root is in path so 'src' can be imported
current_dir = os.path.dirname(os.path.abspath(__file__)) # .../src
project_root = os.path.dirname(current_dir) # .../File Converter

if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.gui import OmniConvertApp

if __name__ == "__main__":
    app = OmniConvertApp()
    app.mainloop()
