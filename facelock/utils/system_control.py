import ctypes
import os
import time
import logging
from threading import Thread

try:
    import pyautogui
except Exception:
    pyautogui = None

# Windows LockWorkStation
user32 = ctypes.windll.user32 if os.name == 'nt' else None

log = logging.getLogger(__name__)


def lock_system():
    """Lock the current Windows session (cross-platform no-op on other OSes).

    This function calls the Windows API `LockWorkStation`. On non-Windows
    it logs a message.
    """
    if user32:
        try:
            user32.LockWorkStation()
            log.info("System locked")
        except Exception as e:
            log.exception("Failed to lock system: %s", e)
    else:
        log.info("Lock not supported on this OS via this API")


def _type_password_and_enter(password, delay_between_keys=0.1):
    """Attempt to type a password using pyautogui and press Enter.

    WARNING: Typing into the secure desktop (lock screen) will usually fail because
    of session isolation and security policies. This method is insecure and not recommended.
    """
    if not pyautogui:
        raise RuntimeError("pyautogui not available")
    pyautogui.sleep(1)
    for ch in password:
        pyautogui.typewrite(ch)
        pyautogui.sleep(delay_between_keys)
    pyautogui.press('enter')


def insecure_os_unlock(password: str, background=True):
    """Try to unlock by typing the provided password. This is not reliable.

    Only use as an experimental or last-resort option. Running this requires
    the script to have desktop focus and may not work on modern Windows lock screens.
    """
    if background:
        t = Thread(target=_type_password_and_enter, args=(password,))
        t.daemon = True
        t.start()
    else:
        _type_password_and_enter(password)


class OverlayUnlock:
    """Fallback unlock: show a local overlay window to allow access to user session.

    This does not unlock at OS level but unlocks the application / workstation UI.
    It's the safest cross-platform alternative.
    """

    def __init__(self):
        self._unlocked = False

    def unlock(self):
        self._unlocked = True
        log.info("Overlay unlocked")

    def lock(self):
        self._unlocked = False
        log.info("Overlay locked")

    def is_unlocked(self):
        return self._unlocked


# Convenience API used by facelock
_overlay = OverlayUnlock()

def try_unlock(password=None, mode='overlay'):
    if mode == 'overlay':
        _overlay.unlock()
        return True
    elif mode == 'insecure-typed-password' and password:
        try:
            insecure_os_unlock(password)
            return True
        except Exception:
            log.exception('Insecure unlock attempt failed')
            return False
    else:
        log.warning('Unknown unlock mode or missing password')
        return False


def try_lock():
    # Lock OS if possible
    lock_system()
    _overlay.lock()
