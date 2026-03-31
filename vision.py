import cv2
import numpy as np
import os

class Vision:
    def __init__(self, confidence=0.7):
        """
        Инициализация модуля компьютерного зрения.
        """
        self.confidence = confidence
        self.prev_frame = None
        self.load_yolo_model() # Пытаемся подгрузить YOLO при старте, если она уже обучена

    def load_yolo_model(self, model_path="best.pt"):
        import os
        # Обратная совместимость: если в корне нет, но файл остался в папке сохранения от YOLO — берем оттуда
        if not os.path.exists(model_path) and os.path.exists("runs/detect/train/weights/best.pt"):
            model_path = "runs/detect/train/weights/best.pt"
            
        if os.path.exists(model_path):
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO(model_path)
                print(f"[VISION] YOLO модель успешно загружена из {model_path}!")
                return True
            except Exception as e:
                print(f"[ОШИБКА] Не удалось загрузить YOLO модель: {e}")
                self.yolo_model = None
                return False
        else:
            self.yolo_model = None
            return False

    def find_yolo_target(self, screen_img, search_region):
        """Поиск моба через обученную нейросеть YOLO"""
        if not hasattr(self, 'yolo_model') or self.yolo_model is None:
            return None
            
        x1, y1, x2, y2 = search_region
        region_img = screen_img[y1:y2, x1:x2]
        
        try:
            from config import YOLO_CONFIDENCE
            yolo_conf = YOLO_CONFIDENCE
        except:
            yolo_conf = 0.4
        
        # Запускаем Inference
        results = self.yolo_model(region_img, verbose=False, conf=yolo_conf)
        
        best_target = None
        highest_conf = 0.0
        
        # Перебираем все найденные объекты (результаты)
        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf > highest_conf:
                    highest_conf = conf
                    # Координаты прямоугольника
                    bx1, by1, bx2, by2 = box.xyxy[0].tolist()
                    # Центр моба
                    cx = int((bx1 + bx2) / 2)
                    cy = int((by1 + by2) / 2)
                    
                    best_target = (x1 + cx, y1 + cy)
                    
        return best_target


    def find_moving_target(self, screen_img, search_region, exclusion_radius=150):
        """
        Обнаружение мобов по движению (сравнивает текущий кадр с предыдущим).
        exclusion_radius - игнорирует зону в центре экрана (анимацию самого персонажа).
        """
        x1, y1, x2, y2 = search_region
        h_screen, w_screen = screen_img.shape[:2]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w_screen, x2), min(h_screen, y2)
        
        region_img = screen_img[y1:y2, x1:x2]
        
        # Перевод в ЧБ и размытие для устранения шума
        gray = cv2.cvtColor(region_img, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)
        
        # Если это первый кадр (или после сброса), просто сохраняем
        if self.prev_frame is None:
            self.prev_frame = gray
            return None
            
        # Разница между текущим и прошлым кадром
        frame_delta = cv2.absdiff(self.prev_frame, gray)
        thresh = cv2.threshold(frame_delta, 25, 255, cv2.THRESH_BINARY)[1]
        
        # Расширение пикселей, чтобы закрыть "дыры" в движущихся объектах
        thresh = cv2.dilate(thresh, None, iterations=2)
        
        # Поиск контуров (границ объектов движения)
        contours, _ = cv2.findContours(thresh.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        self.prev_frame = gray # Обновляем кадр для следующего раза
        
        best_target = None
        max_area = 0
        
        # Определение абсолютного центра области поиска
        center_x_local = (x2 - x1) // 2
        center_y_local = (y2 - y1) // 2
        
        for c in contours:
            area = cv2.contourArea(c)
            # Игнорируем слишком мелкие или огромные (например, движение всей камеры) движения
            if area < 300 or area > 15000:
                continue
                
            (x, y, w, h) = cv2.boundingRect(c)
            cx, cy = x + w // 2, y + h // 2
            
            # Игнорируем движение анимации самого игрока в центре экрана
            dist_to_center = np.sqrt((cx - center_x_local)**2 + (cy - center_y_local)**2)
            if dist_to_center < exclusion_radius:
                continue
                
            if area > max_area:
                max_area = area
                best_target = (x1 + cx, y1 + cy) # Абсолютные координаты
                
        return best_target

    def is_mob_hovered(self, screen_img, mouse_x, mouse_y):
        """
        Проверка, навелся ли курсор на моба (ищет зеленые квадратики ХП над мобом).
        Ищем в квадрате над текущим положением мыши для устранения ложных срабатываний.
        """
        h, w = screen_img.shape[:2]
        
        # Область вокруг мышки (чуть выше нее)
        x1 = max(0, mouse_x - 150)
        x2 = min(w, mouse_x + 150)
        y1 = max(0, mouse_y - 250)
        y2 = min(h, mouse_y + 100)
        
        region = screen_img[y1:y2, x1:x2]
        if region.size == 0:
            return False
            
        hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
        
        # Настройка ярко-зеленого цвета ХП бара моба
        lower_green = np.array([45, 100, 100])
        upper_green = np.array([75, 255, 255])
        mask = cv2.inRange(hsv, lower_green, upper_green)
        
        # Если найдено достаточно зеленых пикселей, значит полоска ХП высветилась
        return cv2.countNonZero(mask) > 15

    def lock_target_ui(self, screen_img, target_region):
        """
        [NEW] Сохраняет снимок окна таргета в момент начала атаки.
        """
        x1, y1, x2, y2 = target_region
        if (x1, y1, x2, y2) == (0, 0, 100, 100) or x2 <= x1 or y2 <= y1:
            self.target_snapshot = None
            return
            
        region = screen_img[y1:y2, x1:x2]
        if region.size == 0:
            self.target_snapshot = None
            return
            
        self.target_snapshot = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        
    def is_target_window_open(self, screen_img, target_region):
        """
        [NEW] Сравнивает текущее окно таргета со снимком начала атаки.
        Если разница слишком велика — значит окно исчезло (моб убит или таргет сброшен).
        """
        if not hasattr(self, 'target_snapshot') or self.target_snapshot is None:
            return False 
            
        x1, y1, x2, y2 = target_region
        region = screen_img[y1:y2, x1:x2]
        if region.size == 0:
            return False
            
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        
        try:
            diff = cv2.absdiff(self.target_snapshot, gray)
            mse = np.mean(diff ** 2)
            
            # Если MSE > 800 - фон кардинально изменился (окно пропало, видна земля)
            if mse > 800:
                return False
            return True
        except ValueError:
            return False
            
    def check_hp(self, screen_img, hp_region):
        """
        Улучшенный алгоритм анализа полосы HP. 
        Не считает количество красных пикселей, а измеряет длину красной заливки слева направо.
        Это позволяет игнорировать белый текст (например "1403/1703") поверх ХП бара.
        """
        x1, y1, x2, y2 = hp_region
        bar = screen_img[y1:y2, x1:x2]
        
        # Защита от пустого изображения
        if bar.size == 0:
            return 100.0
            
        # Переводим в HSV для лучшего выделения красного цвета
        hsv_bar = cv2.cvtColor(bar, cv2.COLOR_BGR2HSV)
        
        # Диапазон красного цвета (может потребоваться корректировка под вашу игру)
        lower_red1 = np.array([0, 70, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([160, 70, 50])
        upper_red2 = np.array([180, 255, 255])
        
        # Создаем маски для фильтрации цвета
        mask1 = cv2.inRange(hsv_bar, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv_bar, lower_red2, upper_red2)
        full_mask = mask1 | mask2
        
        # Проверяем вертикальные колонки. Если в колонке есть хотя бы 1 красный пиксель, она "считается"
        cols = np.any(full_mask, axis=0)
        true_indices = np.where(cols)[0]
        
        if len(true_indices) == 0:
            return 0.0 # Красного нет вообще
            
        # Самая правая координата с красным пикселем
        red_width = true_indices[-1] + 1
        total_width = bar.shape[1]
        
        hp_percent = (red_width / total_width) * 100
        return hp_percent
