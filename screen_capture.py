import mss
import numpy as np
import cv2

class ScreenCapture:
    def __init__(self, monitor):
        """
        Инициализируем mss для быстрого захвата экрана.
        monitor: словарь с ключами top, left, width, height ИЛИ просто номер монитора (1 = главный)
        """
        self.mss = mss.mss()
        if isinstance(monitor, int):
            if monitor < len(self.mss.monitors):
                self.monitor = self.mss.monitors[monitor]
            else:
                self.monitor = self.mss.monitors[1]
        else:
            self.monitor = monitor

    def get_screenshot(self):
        """
        Делает скриншот и возвращает его в формате BGR для работы с OpenCV.
        Работать с mss значительно быстрее, чем с PIL: ImageGrab.
        """
        # Захват экрана
        screenshot = self.mss.grab(self.monitor)
        
        # Конвертация в numpy array (BGRA)
        img = np.array(screenshot)
        
        # Конвертация из BGRA в BGR для OpenCV
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    def close(self):
        """Освобождение ресурсов"""
        self.mss.close()
