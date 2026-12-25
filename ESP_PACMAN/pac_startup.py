"""PACMAN startup helpers for the optional PyInstaller splash."""
import sys


def close_splash():
    """Close PyInstaller's bootloader splash, if available; source runs are safe."""
    if not getattr(sys, "frozen", False):
        return
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        # Splash is optional, or already closed; the app is still usable.
        pass


def run_main_window(root, app_factory):
    """Build the real GUI while hidden to avoid an empty Tk root flashing."""
    try:
        root.withdraw()
        app = app_factory(root)
        root.update_idletasks()
        root.deiconify()
        root.update_idletasks()
        close_splash()
        root.mainloop()
        return app
    finally:
        close_splash()
