"""Ephemeral OCR: no screenshots are written or sent over the network."""
import io
import os
from PySide6.QtCore import QObject, Signal, QRunnable, QBuffer, QIODevice
from PIL import Image
import pytesseract
from .core import classify

class Result(QObject):
    done = Signal(object, str)

class Scan(QRunnable):
    def __init__(self, pixmap, origin):
        super().__init__()
        self.result = Result()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, 'PNG')
        self.data = bytes(buffer.data())
        self.origin = origin
        self.scale = pixmap.devicePixelRatio()

    def run(self):
        try:
            data = pytesseract.image_to_data(Image.open(io.BytesIO(self.data)),
                output_type=pytesseract.Output.DICT, config='--psm 11', timeout=4)
            words = []
            for i, text in enumerate(data['text']):
                if not text.strip():
                    continue
                word = {k: data[k][i] for k in ('text', 'conf', 'block_num', 'par_num', 'line_num', 'left', 'top', 'width', 'height')}
                for k in ('left', 'top', 'width', 'height'):
                    word[k] = int(word[k] / self.scale)
                word['left'] += self.origin[0]
                word['top'] += self.origin[1]
                words.append(word)
            self.result.done.emit(classify(words), '')
        except Exception as e:
            self.result.done.emit(None, str(e))

def click(point):
    if os.environ.get('XDG_SESSION_TYPE') == 'wayland':
        raise RuntimeError('Automatic clicking needs an X11 session on Linux; Wayland is not supported yet.')
    import pyautogui
    pyautogui.click(*point)
