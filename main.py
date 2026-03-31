import customtkinter as ctk
import threading
import sys
import os
import keyboard

from bot_logic import BotLogic
import config

# Настраиваем современный интерфейс
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

def create_templates_folder():
    """Создает папку шаблонов если она не существует"""
    if not os.path.exists('templates'):
        os.makedirs('templates')

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("R2-BOT Dashboard")
        self.geometry("450x650") # Окно стало компактнее за счет прокрутки
        self.resizable(False, False)
        
        self.bot = BotLogic()
        self.bot_thread = None
        
        # Перехват глобального хоткея
        keyboard.add_hotkey(config.START_STOP_HOTKEY, self.toggle_bot)
        

        # === ДИЗАЙН UI ===
        self.label_title = ctk.CTkLabel(self, text="R2-BOT PANEL", font=ctk.CTkFont(size=24, weight="bold"))
        self.label_title.pack(pady=15)
        
        self.status_label = ctk.CTkLabel(self, text="Статус: Остановлен", text_color="gray", font=ctk.CTkFont(size=14))
        self.status_label.pack(pady=5)
        
        # Кнопки
        self.btn_start = ctk.CTkButton(self, text=f"СТАРТ ({config.START_STOP_HOTKEY.upper()})", 
                                       fg_color="green", hover_color="darkgreen", height=40, font=ctk.CTkFont(weight="bold"), 
                                       command=self.start_bot_gui)
        self.btn_start.pack(pady=10)
        

        
        self.btn_stop = ctk.CTkButton(self, text=f"СТОП ({config.START_STOP_HOTKEY.upper()})", 
                                      fg_color="red", hover_color="darkred", height=40, font=ctk.CTkFont(weight="bold"), 
                                      state="disabled", command=self.stop_bot_gui)
        self.btn_stop.pack(pady=10)
        
        # Фрейм с настройками
        self.frame_settings = ctk.CTkScrollableFrame(self)
        self.frame_settings.pack(pady=15, padx=20, fill="both", expand=True)
        
        # Переключатели

        
        self.switch_motion = ctk.CTkSwitch(self.frame_settings, text="Атаковать по движению", command=self.update_settings)
        self.switch_motion.pack(pady=10, padx=15, anchor="w")
        self.switch_motion.deselect()

        self.switch_auto_attack = ctk.CTkSwitch(self.frame_settings, text="Автоатака (Нейросеть YOLO)", command=self.update_settings)
        self.switch_auto_attack.pack(pady=10, padx=15, anchor="w")
        self.switch_auto_attack.select()

        self.switch_loot = ctk.CTkSwitch(self.frame_settings, text="Подбирать лут", command=self.update_settings)
        self.switch_loot.pack(pady=10, padx=15, anchor="w")
        self.switch_loot.select() # По умолчанию включено
        
        self.switch_hp = ctk.CTkSwitch(self.frame_settings, text="Следить за ХП", command=self.update_settings)
        self.switch_hp.pack(pady=10, padx=15, anchor="w")
        self.switch_hp.select()
        
        # Настройка кнопки ТП
        self.frame_tp = ctk.CTkFrame(self.frame_settings, fg_color="transparent")
        self.frame_tp.pack(pady=5, padx=15, fill="x")
        
        self.label_tp = ctk.CTkLabel(self.frame_tp, text="Кнопка ТП (при лоу ХП):")
        self.label_tp.pack(side="left")
        
        self.combo_tp = ctk.CTkComboBox(self.frame_tp, width=70, values=['f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11','f12','1','2','3','4','5','6','7','8','9','0','q','e','r','t'])
        self.combo_tp.pack(side="right")
        self.combo_tp.set(config.TP_KEY)
        
        # Настройка кнопки Хила
        self.frame_heal = ctk.CTkFrame(self.frame_settings, fg_color="transparent")
        self.frame_heal.pack(pady=5, padx=15, fill="x")
        
        self.label_heal = ctk.CTkLabel(self.frame_heal, text=f"Кнопка Банки ХП (<{config.HP_POTION_THRESHOLD}%):")
        self.label_heal.pack(side="left")
        
        self.combo_heal = ctk.CTkComboBox(self.frame_heal, width=70, values=['1','2','3','4','5','6','7','8','9','0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11','f12','q','e','r','t'])
        self.combo_heal.pack(side="right")
        self.combo_heal.set(config.HEAL_KEY)

        # Скиллы (8 слотов)
        self.buff_switches = []
        self.buff_combos = []
        self.buff_entries = []
        
        for i in range(8):
            frame_buff = ctk.CTkFrame(self.frame_settings, fg_color="transparent")
            frame_buff.pack(pady=2, padx=15, fill="x")
            
            switch = ctk.CTkSwitch(frame_buff, text=f"Скилл {i+1}", command=self.update_settings, width=80)
            switch.pack(side="left")
            switch.deselect()
            self.buff_switches.append(switch)
            
            combo = ctk.CTkComboBox(frame_buff, width=50, values=['1','2','3','4','5','6','7','8','9','0','f1','f2','f3','f4','f5','f6','f7','f8','f9','f10','f11','f12','q','e','r','t'])
            combo.pack(side="right", padx=5)
            default_keys = ["1", "2", "3", "4", "5", "6", "7", "8"]
            combo.set(default_keys[i])
            self.buff_combos.append(combo)
            
            entry = ctk.CTkEntry(frame_buff, width=40)
            entry.pack(side="right")
            entry.insert(0, "60")
            self.buff_entries.append(entry)
            
            label_sec = ctk.CTkLabel(frame_buff, text="сек:")
            label_sec.pack(side="right", padx=2)

        # Авто-Скриншот
        self.switch_auto_screenshot = ctk.CTkSwitch(self.frame_settings, text="Авто-скриншоты (раз в 15 сек)", command=self.update_settings)
        self.switch_auto_screenshot.pack(pady=10, padx=15, anchor="w")
        self.switch_auto_screenshot.deselect()

        # Кнопка выделения области HP
        self.btn_hp_area = ctk.CTkButton(self.frame_settings, text="Выбрать область HP", fg_color="orange", hover_color="darkorange", text_color="black", command=self.select_hp_region)
        self.btn_hp_area.pack(pady=5)
        
        # Кнопка выделения области Окна Таргета
        self.btn_target_area = ctk.CTkButton(self.frame_settings, text="Выбрать окно Таргета", fg_color="#8B4513", hover_color="#A0522D", text_color="white", command=self.select_target_region)
        self.btn_target_area.pack(pady=5)
        
        # Сначала загружаем настройки (если есть), затем применяем их
        self.load_ui_settings()
        self.update_settings()
        
        # Запускаем проверку статуса бота (чтобы меню обновлялось, если бот сам остановился из-за ХП)
        self.check_bot_status()
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)


    def check_bot_status(self):
        """Регулярно (каждые 500мс) проверяет, не остановился ли бот сам по себе."""
        if not self.bot.is_running and self.btn_stop.cget("state") == "normal":
            # Бот остановился (внутренняя команда is_running = False), а кнопка всё еще горит как "РАБОТАЕТ"
            self.stop_bot_gui()
            
        # Если бот остановлен, дождемся пока поток действительно умрет, прежде чем включать кнопку "СТАРТ"
        if not self.bot.is_running and self.btn_start.cget("state") == "disabled":
            if self.bot_thread is None or not self.bot_thread.is_alive():
                self.status_label.configure(text="Статус: Остановлен", text_color="gray")
                self.btn_start.configure(state="normal")
            
        # Запланировать следующую проверку
        self.after(500, self.check_bot_status)

    def update_settings(self):
        """Передает состояние галочек из UI в класс бота"""
        self.bot.enable_yolo = bool(self.switch_auto_attack.get())
        if self.bot.enable_yolo and (not hasattr(self.bot.vision, 'yolo_model') or self.bot.vision.yolo_model is None):
            self.bot.vision.load_yolo_model()
            
        self.bot.enable_motion = bool(self.switch_motion.get())
        self.bot.enable_loot = bool(self.switch_loot.get())
        self.bot.enable_hp_check = bool(self.switch_hp.get())
        self.bot.enable_auto_screenshot = bool(self.switch_auto_screenshot.get())
        self.bot.buffs = []
        for i in range(8):
            try:
                cooldown = float(self.buff_entries[i].get())
            except ValueError:
                cooldown = 60.0
                
            self.bot.buffs.append({
                'enabled': bool(self.buff_switches[i].get()),
                'key': self.buff_combos[i].get().strip().lower(),
                'cooldown': cooldown
            })
        
        # Читаем заданную кнопку из UI и передаем в бота (приводим к нижнему регистру для pydirectinput)
        custom_tp_key = self.combo_tp.get().strip().lower()
        if custom_tp_key:
            self.bot.tp_key = custom_tp_key
            
        custom_heal_key = self.combo_heal.get().strip().lower()
        if custom_heal_key:
            self.bot.heal_key = custom_heal_key

    def toggle_bot(self):
        """Хэндлер для глобального Hotkey"""
        if self.bot.is_running:
            self.stop_bot_gui()
        else:
            self.start_bot_gui()

    def start_bot_gui(self):
        """Нажали кнопку Старт"""
        if not self.bot.is_running:
            # Обязательно применяем настройки из UI (например, кнопку ТП) перед каждым стартом
            self.update_settings()
            
            self.status_label.configure(text="Статус: РАБОТАЕТ", text_color="green")
            self.btn_start.configure(state="disabled")
            self.btn_stop.configure(state="normal")
            
            self.bot_thread = threading.Thread(target=self.bot.start)
            self.bot_thread.daemon = True
            self.bot_thread.start()

    def stop_bot_gui(self):
        """Нажали кнопку Стоп или бот остановился сам"""
        if self.bot.is_running:
            self.bot.stop()
            
        self.status_label.configure(text="Статус: Остановка потока...", text_color="orange")
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="disabled")

    def select_hp_region(self):
        """Открывает прозрачное окно поверх всего экрана для выделения области ХП"""
        self._open_selection_window(is_hp=True)
        
    def select_target_region(self):
        """Открывает прозрачное окно поверх всего экрана для выделения окна Таргета моба"""
        self._open_selection_window(is_hp=False)

    def _open_selection_window(self, is_hp=True):
        self.withdraw()
        
        selection_window = ctk.CTkToplevel()
        selection_window.attributes('-fullscreen', True)
        selection_window.attributes('-alpha', 0.4)
        selection_window.configure(cursor="cross")

        canvas = ctk.CTkCanvas(selection_window, width=self.winfo_screenwidth(), height=self.winfo_screenheight(), highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        rect = None
        start_x = None
        start_y = None

        def on_press(event):
            nonlocal start_x, start_y, rect
            start_x = event.x
            start_y = event.y
            rect = canvas.create_rectangle(start_x, start_y, start_x, start_y, outline='red' if is_hp else 'blue', width=3)

        def on_drag(event):
            nonlocal rect, start_x, start_y
            if rect:
                canvas.coords(rect, start_x, start_y, event.x, event.y)

        def on_release(event):
            nonlocal start_x, start_y
            end_x, end_y = event.x, event.y
            
            x1, y1 = min(start_x, end_x), min(start_y, end_y)
            x2, y2 = max(start_x, end_x), max(start_y, end_y)
            
            # Защита от случайного клика без выделения области
            if x2 - x1 < 5 or y2 - y1 < 5:
                x2, y2 = x1 + 10, y1 + 10
            
            if is_hp:
                config.HP_BAR_REGION = (x1, y1, x2, y2)
                self.save_config_to_file("HP_BAR_REGION", x1, y1, x2, y2)
                print(f"[UI] Координаты HP_BAR сохранены навсегда: ({x1}, {y1}, {x2}, {y2})")
            else:
                config.TARGET_WINDOW_REGION = (x1, y1, x2, y2)
                self.save_config_to_file("TARGET_WINDOW_REGION", x1, y1, x2, y2)
                print(f"[UI] Координаты Окна Таргета сохранены навсегда: ({x1}, {y1}, {x2}, {y2})")
            
            selection_window.destroy()
            self.deiconify() 

        canvas.bind("<ButtonPress-1>", on_press)
        canvas.bind("<B1-Motion>", on_drag)
        canvas.bind("<ButtonRelease-1>", on_release)
        
        selection_window.bind("<Escape>", lambda e: [selection_window.destroy(), self.deiconify()])

    def save_config_to_file(self, var_name, x1, y1, x2, y2):
        """Функция автоматического редактирования config.py для сохранения координат"""
        import re
        try:
            with open('config.py', 'r', encoding='utf-8') as f:
                content = f.read()
            
            new_content = re.sub(
                fr'{var_name}\s*=\s*\([^)]+\)', 
                f'{var_name} = ({x1}, {y1}, {x2}, {y2})', 
                content
            )
            
            with open('config.py', 'w', encoding='utf-8') as f:
                f.write(new_content)
        except Exception as e:
            print(f"[ОШИБКА] Не удалось сохранить {var_name} в файл: {e}")

    def save_ui_settings(self):
        import json
        settings = {
            'switch_auto_attack': bool(self.switch_auto_attack.get()),
            'switch_motion': bool(self.switch_motion.get()),
            'switch_loot': bool(self.switch_loot.get()),
            'switch_hp': bool(self.switch_hp.get()),
            'switch_auto_screenshot': bool(self.switch_auto_screenshot.get()),
            'combo_tp': self.combo_tp.get(),
            'combo_heal': self.combo_heal.get(),
            'buffs': []
        }
        for i in range(8):
            settings['buffs'].append({
                'enabled': bool(self.buff_switches[i].get()),
                'key': self.buff_combos[i].get(),
                'time': self.buff_entries[i].get()
            })
            
        try:
            with open('settings.json', 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4)
        except Exception as e:
            print(f"Ошибка сохранения настроек: {e}")

    def load_ui_settings(self):
        import json
        import os
        if not os.path.exists('settings.json'):
            return
            
        try:
            with open('settings.json', 'r', encoding='utf-8') as f:
                settings = json.load(f)
                
            if settings.get('switch_auto_attack'): self.switch_auto_attack.select()
            else: self.switch_auto_attack.deselect()
            
            if settings.get('switch_motion'): self.switch_motion.select()
            else: self.switch_motion.deselect()
            
            if settings.get('switch_loot'): self.switch_loot.select()
            else: self.switch_loot.deselect()
            
            if settings.get('switch_hp'): self.switch_hp.select()
            else: self.switch_hp.deselect()
            
            if settings.get('switch_auto_screenshot'): self.switch_auto_screenshot.select()
            else: self.switch_auto_screenshot.deselect()
            
            if 'combo_tp' in settings: self.combo_tp.set(settings['combo_tp'])
            if 'combo_heal' in settings: self.combo_heal.set(settings['combo_heal'])
            
            if 'buffs' in settings:
                for i in range(min(8, len(settings['buffs']))):
                    b = settings['buffs'][i]
                    if b.get('enabled'): self.buff_switches[i].select()
                    else: self.buff_switches[i].deselect()
                    
                    if 'key' in b: self.buff_combos[i].set(b['key'])
                    
                    if 'time' in b:
                        self.buff_entries[i].delete(0, 'end')
                        self.buff_entries[i].insert(0, str(b['time']))
                        
        except Exception as e:
            print(f"Ошибка загрузки настроек: {e}")

    def on_closing(self):
        self.save_ui_settings()
        if self.bot.is_running:
            self.bot.stop()
            if self.bot_thread is not None:
                self.bot_thread.join(timeout=1)
        self.destroy()
        os._exit(0)

if __name__ == "__main__":
    create_templates_folder()
    app = App()
    app.mainloop()
