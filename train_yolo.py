import os
from ultralytics import YOLO

if __name__ == '__main__':
    print("====================================")
    print("ЗАПУСК ОБУЧЕНИЯ НЕЙРОСЕТИ YOLOv8")
    print("====================================")
    
    # Загрузка легковесной пред-обученной модели
    model = YOLO("yolov8n.pt")  
    
    # Запуск тренировки
    # Можете поменять epochs, если 100 долго или не хватает качества
    results = model.train(
        data=r"d:\R2-BOT\DATABESE\data.yaml", 
        epochs=100, 
        imgsz=640,
        plots=True, # генерирует графики качества
        workers=2 # для защиты от ошибок многопоточности в Windows
    )
    
    print("\n[ОТЛИЧНО] Обучение завершено!")
    print("Лучшая модель сохранена в: runs/detect/train/weights/best.pt")
    print("Бот автоматически найдет ее там при старте!")
