import time
import winsound
import threading
import random
# cv2 нужен здесь, только если вы хотите включить вывод изображения в окне (визуализация)
import cv2 

from screen_capture import ScreenCapture
from vision import Vision
from input_controller import InputController
from config import *
import config

class BotLogic:
    def __init__(self):
        self.screen = None
        self.vision = Vision()
        self.inputs = InputController()
        
        # Настройки, управляемые из GUI
        self.enable_yolo = False
        self.enable_motion = False
        self.enable_loot = True
        self.enable_hp_check = True
        self.tp_key = TP_KEY
        self.heal_key = HEAL_KEY
        self.enable_auto_screenshot = False
        self.buffs = []
        self.last_buff_times = [0.0, 0.0, 0.0, 0.0]
        self.is_running = False
        self.search_attempts = 0
        self.last_heal_time = 0.0
        self.last_screenshot_time = 0.0

    def start(self):
        self.screen = ScreenCapture(MONITOR)
        self.is_running = True
        self.last_screenshot_time = time.time()
        print("[БОТ] Работа запущена. Ожидание целей...")
        self.loop()

    def stop(self):
        self.is_running = False
        import pydirectinput
        try: pydirectinput.mouseUp(button='left') # На всякий случай отжимаем ЛКМ
        except: pass
        print("[БОТ] Работа остановлена.")


    def emergency_exit(self, reason="Низкое HP"):
        """Экстренный телепорт и остановка бота"""
        print(f"[АХТУНГ] Экстренный выход! Причина: {reason}")
        # Нажатие кнопки
        print(f"[БОТ] Пытаюсь нажать кнопку: {self.tp_key}")
        self.inputs.press_key(self.tp_key)
        self.inputs.random_delay(0.2, 0.4)
        
        # Звуковая сигнализация (3 гудка)
        for _ in range(3):
            winsound.Beep(1000, 300) # Частота 1000Hz, длительность 300мс
            time.sleep(0.1)
            
        self.stop()

    def handle_health(self, screen_img):
        """Проверяет ХП и пьет банку/делает ТП с учетом кулдаунов"""
        t_hp = time.time()
        hp_percent = self.vision.check_hp(screen_img, config.HP_BAR_REGION)
        
        # Экстренный ТП (приоритет 1)
        if hp_percent < HP_THRESHOLD_PERCENT:
            print(f"!!! КРИТИЧЕСКОЕ ХП ({hp_percent:.1f}%). ЭКСТРЕННЫЙ ВЫХОД (Нажимаем {self.tp_key}) !!!")
            self.inputs.press_key(self.tp_key)
            self.inputs.random_delay(0.5, 1.0)
            print("[БОТ] Остановка бота после экстренного ТП.")
            self.stop()
            return
            
        # Обычное лечение (приоритет 2)
        if hp_percent < HP_POTION_THRESHOLD:
            if time.time() - self.last_heal_time >= POTION_COOLDOWN:
                t_pot = time.time()
                self.inputs.press_key(self.heal_key)
                print(f"[БОТ] Здоровье {hp_percent:.1f}% (<{HP_POTION_THRESHOLD}%). Выпил банку ({self.heal_key}) за {round(time.time() - t_pot, 3)}с. (Скан: {round(t_pot - t_hp, 3)}с)")
                self.last_heal_time = time.time()

    def use_buffs(self):
        """Регулярное использование баффов по таймерам"""
        current_time = time.time()
        for i, buff in enumerate(self.buffs):
            if buff['enabled']:
                if current_time - self.last_buff_times[i] >= buff['cooldown']:
                    print(f"[БОТ] Скилл {i+1}! Нажимаю кнопку: {buff['key']}")
                    self.inputs.press_key(buff['key'])
                    
                    # Задержка на анимацию "каста" заклинания
                    self.inputs.random_delay(1.5, 2.0)
                    self.last_buff_times[i] = time.time()
                    
                    # За раз кидаем только 1 бафф, прерывая цикл.
                    # Если нужно обновить сразу несколько, следующий применится на следующей миллисекунде,
                    # зато бот успеет перепроверить здоровье (HP) между кастами!
                    return

    def loot(self):
        """Подбирает лут после убийства моба"""
        import pydirectinput
        print(f"[БОТ] Собираю лут (кнопка {LOOT_KEY})...")
        # Супер-быстрый лут через keyDown минуя системные задержки pydirectinput
        for _ in range(4):
            pydirectinput.keyDown(LOOT_KEY)
            time.sleep(0.01)
            pydirectinput.keyUp(LOOT_KEY)
            time.sleep(0.05)

    def loop(self):
        """
        Основной цикл (State Machine): 
        Скриншот -> Скан ХП -> Поиск -> Атака -> Скиллы -> Лут
        """
        while self.is_running:
            # Проверка на наличие модели перед поиском
            if self.enable_yolo and getattr(self.vision, 'yolo_model', None) is None:
                print("\n[!!! КРИТИЧЕСКАЯ ОШИБКА !!!]")
                print("Файл нейросети 'best.pt' НЕ НАЙДЕН в папке с ботом!")
                print("Пожалуйста, скопируйте 'best.pt' в папку рядом с файлом main.py")
                print("Работа бота остановлена.")
                self.stop()
                break
                
            # 1. Захват кадра
            img = self.screen.get_screenshot()

            # --- Блок визуализации (замедляет работу, использовать для дебага!) ---
            # debug_img = img.copy()
            # cv2.rectangle(debug_img, (SEARCH_REGION[0], SEARCH_REGION[1]), (SEARCH_REGION[2], SEARCH_REGION[3]), (255, 0, 0), 2)
            # cv2.imshow("Bot Vision (Press Q to quit debug)", cv2.resize(debug_img, (1280, 720)))
            # if cv2.waitKey(1) == ord('q'):
            #     pass
            # ----------------------------------------------------------------------

            # 2. Жизненно важное - Проверка ХП и Хил
            if self.enable_hp_check:
                self.handle_health(img)
                if not self.is_running:
                    break # Если был экстренный выход, останавливаем цикл
                    
            # 2.5 Авто-Скриншот каждые 15 секунд
            if self.enable_auto_screenshot:
                if time.time() - self.last_screenshot_time >= 15.0:
                    import os
                    if not os.path.exists('screenshots'): os.makedirs('screenshots')
                    filename = f"screenshots/auto_shot_{int(time.time())}.png"
                    cv2.imwrite(filename, img)
                    print(f"[БОТ] Сделан авто-скриншот: {filename}")
                    self.last_screenshot_time = time.time()
                    
            # 2.6 Авто-Баффы
            self.use_buffs()

            # 3. Поиск моба
            if self.enable_yolo or self.enable_motion:
                t_search = time.time()
                if self.enable_yolo:
                    target = self.vision.find_yolo_target(img, SEARCH_REGION)
                else:
                    target = self.vision.find_moving_target(img, SEARCH_REGION)
                
                if target:
                    print(f"[БОТ] Цель найдена за {round(time.time() - t_search, 3)}с! Корды: {target}. Запуск атаки...")
                    self.search_attempts = 0 # Сбрасываем счетчик неудач
                    
                    # 4. Умное Наведение (с проверкой ХП бара моба)
                    import pydirectinput
                    
                    # Применяем смещение из конфига (целимся чуть ниже макушки)
                    t_x, t_y = target[0], target[1] + MOB_Y_OFFSET
                    
                    # Функция микро-поиска (крестом), чтобы точно "нащупать" хитбокс
                    t_hover = time.time()
                    found_hover = False
                    final_x, final_y = t_x, t_y
                    
                    for ox, oy in [(0,0), (0, 20), (0, -20), (-20, 0), (20, 0)]:
                        cx, cy = t_x + ox, t_y + oy
                        self.inputs.move_to(cx, cy)
                        time.sleep(0.1) # Ждем прорисовки интерфейса игры
                        
                        img = self.screen.get_screenshot()
                        if self.vision.is_mob_hovered(img, cx, cy):
                            found_hover = True
                            final_x, final_y = cx, cy
                            break
                            
                    if found_hover:
                        print(f"[БОТ] Хитбокс нащупан за {round(time.time() - t_hover, 3)}с! Атакую цель: {final_x}, {final_y}")
                        
                        # 4.1 Зажимаем ЛКМ + ПКМ на мобе
                        pydirectinput.mouseDown(button='left')
                        pydirectinput.mouseDown(button='right')
                        time.sleep(0.05)
                        # Пользователь просил отпустить ЛКМ (мы отпустим обе на всякий случай для избежания багов)
                        pydirectinput.mouseUp(button='left')
                        pydirectinput.mouseUp(button='right') 
                        self.inputs.random_delay(0.1, 0.2)

                        # 4.2 Динамическое ожидание смерти моба (до 10 секунд)
                        print("[БОТ] Бью... Жду исчезновения зеленой полоски ХП/Таргета.")
                        wait_start = time.time()
                        misses = 0
                        
                        # Захват эталонного изображения окна таргета (если область задана)
                        time.sleep(0.2) # Даем игре время отрисовать менюшку
                        initial_combat_img = self.screen.get_screenshot()
                        self.vision.lock_target_ui(initial_combat_img, config.TARGET_WINDOW_REGION)
                        
                        while time.time() - wait_start < MOB_KILL_TIMEOUT:
                            if not self.is_running: break
                            
                            time.sleep(0.1) # Ждем всего 0.1с между проверками
                            img = self.screen.get_screenshot()
                            
                            # Параллельное лечение в бою
                            if self.enable_hp_check:
                                self.handle_health(img)
                            
                            # Параллельный каст скиллов прямо в бою
                            self.use_buffs()
                            
                            # Проверяем, жива ли еще цель (по новому методу окна таргета, или старым если не настроено)
                            if config.TARGET_WINDOW_REGION == (1000, 100, 1200, 150) or config.TARGET_WINDOW_REGION == (0, 0, 100, 100):
                                is_alive = self.vision.is_mob_hovered(img, final_x, final_y) # Старый метод (по курсору)
                            else:
                                is_alive = self.vision.is_target_window_open(img, config.TARGET_WINDOW_REGION) # Новый метод (окно)

                            if not is_alive:
                                misses += 1
                                if misses >= 2: # 0.2 секунды без таргета = моб убит
                                    print(f"[БОТ] Моб убит (или потерян) за {round(time.time() - wait_start, 1)} сек!")
                                    break
                            else:
                                misses = 0
                    else:
                        print("[БОТ] Не смог нащупать моба (зеленая полоска не появилась).")
                        self.search_attempts += 1
                        continue # Пропускаем лут и скиллы, ищем следующего
                    
                    # 6. Сбор лута после убийства
                    if self.enable_loot:
                        t_loot = time.time()
                        self.loot()
                        print(f"[БОТ] Суммарный сбор лута занял: {round(time.time() - t_loot, 3)}с")
                        
                    # Камера могла дернуться во время лута/атаки (игрок двигался), поэтому сбрасываем кадр движения!
                    self.vision.prev_frame = None
                    
                else:
                    self.search_attempts += 1
                    self.inputs.random_delay(0.3, 0.8)
                    
                    # Защита от зависания. Если 5 раз подряд мобы не найдены — повернуть камеру
                    if self.search_attempts >= 5:
                        t_rot = time.time()
                        print("[БОТ] Мобы не найдены 5 раз подряд. Выполняю плавный поворот камеры...")
                        self.inputs.rotate_camera()
                        print(f"[БОТ] Поворот камеры занял: {round(time.time() - t_rot, 3)}с")
                        self.search_attempts = 0
            else:
                # Если автоатака отключена, просто ждем
                self.inputs.random_delay(0.5, 1.0)

        # Очистка ресурсов при остановке
        if self.screen:
            self.screen.close()
            self.screen = None
        cv2.destroyAllWindows()
