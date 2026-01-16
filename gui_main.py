#!/usr/bin/env python3
"""GUI Application Entry Point"""

import sys
from src.gui.app import App

def main():
    app = App()
    app.mainloop()

if __name__ == "__main__":
    main()
