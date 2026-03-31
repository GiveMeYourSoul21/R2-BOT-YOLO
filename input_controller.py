import pydirectinput
import time
import random

# pydirectinput использует DirectInput, что критически важно для корректной 
# работы во многих 3D играх на DirectX (обычный pyautogui там часто не работает)
pydirectinput.FAILSAFE = True # Защита (сдвиньте мышь в угол, чтобы пресечь движения)
pydirectinput.PAUSE = 0.01 # Отключаем скрытую системную задержку библиотеки в 0.1с!

class InputController:
    def __init__(self):
        pass
        
    def random_delay(self, min_time=0.1, max_time=0.3):
        """
        Остановка потока на случайное время.
        Необходимо для избежания "идеальных" механических таймингов бота,
        за которые легко отхватить бан.
        """
        time.sleep(random.uniform(min_time, max_time))

    def move_to(self, x, y):
        """Просто перемещение мыши к координатам (без клика)"""
        offset_x = random.randint(-5, 5)
        offset_y = random.randint(-5, 5)
        pydirectinput.moveTo(int(x + offset_x), int(y + offset_y))
        self.random_delay(0.05, 0.15)

    def move_and_click(self, x, y):
        """
        Перемещение мыши к координатам и клик (со случайным отклонением)
        """
        self.move_to(x, y)
        pydirectinput.click()
        self.random_delay(0.1, 0.2)

    def press_key(self, key):
        """
        Нажатие клавиши клавиатуры или комбинации через знак '+' (например 'shift+e')
        Увеличили время удержания клавиши (0.1 - 0.2 сек), т.к. некоторые игры
        игнорируют слишком быстрые нажатия. Дублируем через две библиотеки для надежности.
        """
        import keyboard
        
        # Разбиваем строку ключа, если там есть плюсы (например 'shift+e')
        keys = [k.strip().lower() for k in key.split('+')]
        
        # Зажимаем все клавиши
        for k in keys:
            try: keyboard.press(k)
            except Exception: pass
            
            try: pydirectinput.keyDown(k)
            except Exception: pass
            
        self.random_delay(0.1, 0.2) # Более долгое удержание (важно для старых MMORPG)
        
        # Отпускаем все клавиши в обратном порядке
        for k in reversed(keys):
            try: keyboard.release(k)
            except Exception: pass
            
            try: pydirectinput.keyUp(k)
            except Exception: pass
            
        self.random_delay(0.1, 0.2)

    def rotate_camera(self):
        """
        Плавный поворот камеры по горизонтали (зажатая ПКМ). Ускорено!
        """
        pydirectinput.mouseDown(button='right')
        self.random_delay(0.05, 0.1)
        
        # Общее смещение по X (иногда крутим влево, иногда вправо)
        total_pixels = random.randint(150, 400)
        if random.choice([True, False]):
            total_pixels = -total_pixels
            
        steps = 8 # Уменьшили кол-во шагов для скорости
        step_x = total_pixels // steps
        
        # Плавно двигаем мышь только по горизонтали (Y = 0)
        for _ in range(steps):
            pydirectinput.move(step_x, 0)
            time.sleep(0.01) # Ускоренная пауза
            
        self.random_delay(0.05, 0.1)
        pydirectinput.mouseUp(button='right')
        self.random_delay(0.1, 0.2)
