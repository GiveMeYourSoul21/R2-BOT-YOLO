import cv2
import numpy as np
from screen_capture import ScreenCapture
from vision import Vision
from config import MONITOR, HP_BAR_REGION, MOB_TEMPLATES, CONFIDENCE_THRESHOLD

def main():
    print("="*45)
    print("      УТИЛИТА НАСТРОЙКИ ХП БАРА     ")
    print("="*45)
    print(f"Текущие координаты из config.py: {HP_BAR_REGION}")
    print("Откройте окно игры. Нажмите английскую 'Q' на окне с камерой для выхода.")
    print("="*45)
    
    screen = ScreenCapture(MONITOR)
    vision = Vision(MOB_TEMPLATES, CONFIDENCE_THRESHOLD)
    
    while True:
        img = screen.get_screenshot()
        x1, y1, x2, y2 = HP_BAR_REGION
        hp_img = img[y1:y2, x1:x2]
        
        if hp_img.size == 0:
            print("Ошибка: координаты HP_BAR_REGION выходят за пределы экрана!")
            break
            
        # Получаем процент ХП
        hp_percent = vision.check_hp(img, HP_BAR_REGION)
        
        # Визуализируем прямоугольник на основном скрине
        cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(img, f"HP: {hp_percent:.1f}%", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Показываем нижнюю часть экрана
        h, w = img.shape[:2]
        bottom_half = img[int(h*0.7):h, :]
        
        # Увеличиваем вырезанный прямоугольник в 4 раза
        hp_zoomed = cv2.resize(hp_img, (hp_img.shape[1]*4, hp_img.shape[0]*4))
        
        cv2.imshow("Bottom Screen (Press Q)", bottom_half)
        cv2.imshow("Red HP Bar Zoomed", hp_zoomed)
        
        if cv2.waitKey(100) & 0xFF == ord('q'):
            break
            
    screen.close()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
