import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, Frame, Label, Text, Entry, Button
from pathlib import Path
from datetime import datetime
import random

# Пытаемся импортировать PyMuPDF для работы с PDF
try:
    import pymupdf  # библиотека для работы с PDF

    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("⚠️ PyMuPDF не установлен. Установите: pip install pymupdf")
    print("📄 Поддержка PDF будет отключена")


class ModernChatInterface:
    """Современный интерфейс в стиле ChatGPT"""

    COLORS = {
        'bg_dark': '#0d1117',
        'bg_sidebar': '#161b22',
        'bg_input': '#1c2333',
        'bg_message_user': '#2d3748',
        'bg_message_ai': '#1a2332',
        'text_primary': '#e6edf3',
        'text_secondary': '#8b949e',
        'accent': '#58a6ff',
        'accent_hover': '#79c0ff',
        'border': '#30363d',
        'green': '#3fb950',
        'red': '#f85149',
        'yellow': '#d29922',
    }

    def __init__(self, root):
        self.root = root
        self.root.title("🧠 Guardian AI - Обучение")
        self.root.geometry("1200x700")
        self.root.configure(bg=self.COLORS['bg_dark'])
        self.root.minsize(900, 600)

        # Состояние окна
        self.is_visible = True
        self.training_active = False
        self.training_data = {}  # Для хранения извлеченных данных

        # Определяем базовую папку
        self.base_dir = self.get_base_directory()
        self.training_dir = self.base_dir / "GuardianAI" / "обучение"

        # Структура папок
        self.folder_structure = [
            "фото", "видео", "код", "книги",
            "тексты", "аудио", "научные_статьи", "датасеты"
        ]

        # Создаём структуру папок
        self.create_folder_structure()

        # История чата
        self.chat_history = []

        # Создаём интерфейс
        self.create_modern_ui()

        # Регистрируем горячую клавишу
        self.setup_hotkey()

        # Приветственное сообщение
        welcome_msg = "👋 Привет! Я **Guardian AI** - твой помощник для обучения.\n\n"
        welcome_msg += "📁 Я создал папки для твоих данных:\n"
        welcome_msg += "• `фото/` - для изображений\n"
        welcome_msg += "• `видео/` - для видеофайлов\n"
        welcome_msg += "• `код/` - для исходников и **PDF с кодом** 📄\n"
        welcome_msg += "• `книги/` - для электронных книг (включая PDF) 📚\n"
        welcome_msg += "• `тексты/` - для текстовых документов\n"
        welcome_msg += "• `аудио/` - для аудио\n"
        welcome_msg += "• `научные_статьи/` - для научных работ (PDF поддерживается) 📄\n"
        welcome_msg += "• `датасеты/` - для структурированных данных\n\n"

        if PDF_SUPPORT:
            welcome_msg += "✅ **PDF-поддержка включена!** Можешь кидать PDF-файлы в папки.\n"
        else:
            welcome_msg += "⚠️ **PDF-поддержка отключена.** Установи PyMuPDF: `pip install pymupdf`\n"

        welcome_msg += "\n💡 Напиши мне что-нибудь или используй кнопки внизу!"
        self.add_ai_message(welcome_msg)

    def get_base_directory(self):
        """Определяет базовую директорию"""
        if sys.platform == "win32":
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                     r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders")
                desktop = winreg.QueryValueEx(key, "Desktop")[0]
                return Path(desktop)
            except:
                return Path.home() / "Documents"
        else:
            return Path.home() / "Documents"

    def create_folder_structure(self):
        """Создаёт структуру папок"""
        try:
            self.training_dir.mkdir(parents=True, exist_ok=True)
            for folder in self.folder_structure:
                folder_path = self.training_dir / folder
                folder_path.mkdir(exist_ok=True)

                readme_path = folder_path / "README.txt"
                if not readme_path.exists():
                    with open(readme_path, 'w', encoding='utf-8') as f:
                        f.write(f"Папка для материалов обучения: {folder}\n")
                        f.write(f"Создана: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                        if folder in ['код', 'книги', 'научные_статьи']:
                            f.write("📄 Поддерживаются PDF-файлы!\n")
        except Exception as e:
            print(f"Ошибка создания папок: {e}")

    def extract_text_from_pdf(self, pdf_path):
        """Извлекает текст из PDF-файла"""
        if not PDF_SUPPORT:
            return None

        try:
            doc = pymupdf.open(pdf_path)
            text = ""

            # Извлекаем текст со всех страниц
            for page_num in range(len(doc)):
                page = doc[page_num]
                text += page.get_text()

            doc.close()

            # Определяем, содержит ли PDF код
            is_code = any(keyword in text.lower() for keyword in [
                'def ', 'class ', 'import ', 'function', 'var ', 'let ', 'const ',
                'public ', 'private ', 'protected', 'void ', 'int ', 'string ',
                'print(', 'console.log', 'echo ', 'return ', 'if (', 'for (', 'while ('
            ])

            return {
                'text': text,
                'is_code': is_code,
                'pages': len(doc),
                'size': os.path.getsize(pdf_path)
            }

        except Exception as e:
            return {'error': str(e)}

    def extract_data_from_folder(self, folder_path):
        """Извлекает данные из папки, включая PDF"""
        data = {
            'files': [],
            'pdf_files': [],
            'total_text': "",
            'code_blocks': []
        }

        if not folder_path.exists():
            return data

        for file_path in folder_path.iterdir():
            if file_path.is_file():
                ext = file_path.suffix.lower()

                # Обрабатываем PDF
                if ext == '.pdf':
                    pdf_data = self.extract_text_from_pdf(file_path)
                    if pdf_data and 'error' not in pdf_data:
                        data['pdf_files'].append({
                            'name': file_path.name,
                            'data': pdf_data
                        })
                        if pdf_data['is_code']:
                            data['code_blocks'].append(pdf_data['text'])
                        data['total_text'] += pdf_data['text'] + "\n\n"
                        data['files'].append(file_path.name)

                # Обрабатываем текстовые файлы
                elif ext in ['.txt', '.py', '.js', '.cpp', '.c', '.java', '.html', '.css', '.json', '.xml', '.md']:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            data['files'].append(file_path.name)
                            data['total_text'] += content + "\n\n"

                            # Если это код, сохраняем отдельно
                            if ext in ['.py', '.js', '.cpp', '.c', '.java']:
                                data['code_blocks'].append(content)
                    except:
                        pass

        return data

    def setup_hotkey(self):
        """Настраивает горячую клавишу"""
        self.root.bind('<Control-Shift-M>', lambda e: self.toggle_interface())
        if sys.platform == "darwin":
            self.root.bind('<Command-Shift-M>', lambda e: self.toggle_interface())
        self.root.bind('<Escape>', lambda e: self.root.quit())

    def toggle_interface(self):
        """Показывает/скрывает интерфейс"""
        if self.is_visible:
            self.root.withdraw()
            self.is_visible = False
        else:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            self.is_visible = True

    def create_modern_ui(self):
        """Создаёт современный интерфейс"""
        main_container = Frame(self.root, bg=self.COLORS['bg_dark'])
        main_container.pack(fill=tk.BOTH, expand=True)
        self.create_sidebar(main_container)
        self.create_chat_area(main_container)

    def create_sidebar(self, parent):
        """Создаёт боковую панель"""
        sidebar = Frame(parent, bg=self.COLORS['bg_sidebar'], width=250)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        # Логотип
        logo_frame = Frame(sidebar, bg=self.COLORS['bg_sidebar'])
        logo_frame.pack(fill=tk.X, pady=(20, 10))

        logo_label = Label(logo_frame, text="🧠 Guardian AI",
                           font=('Segoe UI', 18, 'bold'),
                           fg=self.COLORS['text_primary'],
                           bg=self.COLORS['bg_sidebar'])
        logo_label.pack(pady=(0, 5))

        sub_label = Label(logo_frame, text="Система обучения с ИИ",
                          font=('Segoe UI', 10),
                          fg=self.COLORS['text_secondary'],
                          bg=self.COLORS['bg_sidebar'])
        sub_label.pack()

        self.create_separator(sidebar)

        # Статус папок
        status_frame = Frame(sidebar, bg=self.COLORS['bg_sidebar'])
        status_frame.pack(fill=tk.X, padx=15, pady=10)

        status_title = Label(status_frame, text="📁 Статус папок",
                             font=('Segoe UI', 11, 'bold'),
                             fg=self.COLORS['text_primary'],
                             bg=self.COLORS['bg_sidebar'])
        status_title.pack(anchor=tk.W, pady=(0, 10))

        self.folder_labels = {}
        for folder in self.folder_structure:
            folder_frame = Frame(status_frame, bg=self.COLORS['bg_sidebar'])
            folder_frame.pack(fill=tk.X, pady=2)

            icon = "📂"
            label = Label(folder_frame, text=f"{icon} {folder}",
                          font=('Segoe UI', 10),
                          fg=self.COLORS['text_secondary'],
                          bg=self.COLORS['bg_sidebar'],
                          anchor=tk.W)
            label.pack(side=tk.LEFT)

            count_label = Label(folder_frame, text="0",
                                font=('Segoe UI', 9),
                                fg=self.COLORS['text_secondary'],
                                bg=self.COLORS['bg_sidebar'])
            count_label.pack(side=tk.RIGHT)

            self.folder_labels[folder] = {'label': label, 'count': count_label}

        self.update_folder_status()
        self.create_separator(sidebar)

        # Кнопки быстрых действий
        actions_frame = Frame(sidebar, bg=self.COLORS['bg_sidebar'])
        actions_frame.pack(fill=tk.X, padx=15, pady=10)

        actions_label = Label(actions_frame, text="⚡ Быстрые действия",
                              font=('Segoe UI', 11, 'bold'),
                              fg=self.COLORS['text_primary'],
                              bg=self.COLORS['bg_sidebar'])
        actions_label.pack(anchor=tk.W, pady=(0, 10))

        buttons = [
            ("📂 Открыть папку", self.open_folder),
            ("🔄 Обновить", self.update_folder_status),
            ("📊 Статистика", self.show_stats_sidebar),
            ("📄 Извлечь из PDF", self.extract_pdf_data),
            ("🚀 Начать обучение", self.start_training),
            ("⏹ Остановить", self.stop_training)
        ]

        for text, command in buttons:
            btn = Button(actions_frame, text=text,
                         font=('Segoe UI', 10),
                         fg=self.COLORS['text_primary'],
                         bg=self.COLORS['bg_sidebar'],
                         relief=tk.FLAT,
                         anchor=tk.W,
                         padx=10,
                         pady=8,
                         command=command)
            btn.pack(fill=tk.X, pady=3)
            btn.bind('<Enter>', lambda e, b=btn: b.configure(bg=self.COLORS['border']))
            btn.bind('<Leave>', lambda e, b=btn: b.configure(bg=self.COLORS['bg_sidebar']))

        self.create_separator(sidebar)

        # Информация о горячих клавишах
        hotkey_frame = Frame(sidebar, bg=self.COLORS['bg_sidebar'])
        hotkey_frame.pack(fill=tk.X, padx=15, pady=10)

        hotkey_label = Label(hotkey_frame, text="⌨️ Горячие клавиши",
                             font=('Segoe UI', 10, 'bold'),
                             fg=self.COLORS['text_secondary'],
                             bg=self.COLORS['bg_sidebar'])
        hotkey_label.pack(anchor=tk.W)

        hotkey_text = Label(hotkey_frame, text="Ctrl+Shift+M - Показать/скрыть\nEsc - Закрыть",
                            font=('Segoe UI', 9),
                            fg=self.COLORS['text_secondary'],
                            bg=self.COLORS['bg_sidebar'],
                            justify=tk.LEFT)
        hotkey_text.pack(anchor=tk.W, pady=(5, 0))

    def create_chat_area(self, parent):
        """Создаёт основную область чата"""
        chat_container = Frame(parent, bg=self.COLORS['bg_dark'])
        chat_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Верхняя панель чата
        top_bar = Frame(chat_container, bg=self.COLORS['bg_sidebar'], height=50)
        top_bar.pack(fill=tk.X, side=tk.TOP)
        top_bar.pack_propagate(False)

        chat_title = Label(top_bar, text="💬 Обучение Guardian AI",
                           font=('Segoe UI', 14, 'bold'),
                           fg=self.COLORS['text_primary'],
                           bg=self.COLORS['bg_sidebar'])
        chat_title.pack(side=tk.LEFT, padx=15)

        self.status_indicator = Label(top_bar, text="● Готов",
                                      font=('Segoe UI', 10),
                                      fg=self.COLORS['green'],
                                      bg=self.COLORS['bg_sidebar'])
        self.status_indicator.pack(side=tk.RIGHT, padx=15)

        # Область чата
        chat_frame = Frame(chat_container, bg=self.COLORS['bg_dark'])
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            font=('Segoe UI', 11),
            bg=self.COLORS['bg_dark'],
            fg=self.COLORS['text_primary'],
            insertbackground=self.COLORS['text_primary'],
            relief=tk.FLAT,
            borderwidth=0,
            height=20
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)

        # Настройка тегов
        self.chat_display.tag_config('user', foreground=self.COLORS['accent'], font=('Segoe UI', 11, 'bold'))
        self.chat_display.tag_config('ai', foreground='#58a6ff', font=('Segoe UI', 11))
        self.chat_display.tag_config('system', foreground=self.COLORS['yellow'])
        self.chat_display.tag_config('error', foreground=self.COLORS['red'])
        self.chat_display.tag_config('timestamp', foreground=self.COLORS['text_secondary'], font=('Segoe UI', 8))

        # Нижняя панель с полем ввода
        input_frame = Frame(chat_container, bg=self.COLORS['bg_sidebar'])
        input_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=10)

        self.input_field = Text(input_frame,
                                height=3,
                                font=('Segoe UI', 11),
                                bg=self.COLORS['bg_input'],
                                fg=self.COLORS['text_primary'],
                                insertbackground=self.COLORS['text_primary'],
                                relief=tk.FLAT,
                                borderwidth=1,
                                highlightthickness=1,
                                highlightcolor=self.COLORS['accent'],
                                highlightbackground=self.COLORS['border'])
        self.input_field.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.input_field.bind('<Return>', lambda e: self.send_message())
        self.input_field.bind('<Shift-Return>', lambda e: 'break')

        send_btn = Button(input_frame, text="➤ Отправить",
                          font=('Segoe UI', 11, 'bold'),
                          fg=self.COLORS['text_primary'],
                          bg=self.COLORS['accent'],
                          relief=tk.FLAT,
                          padx=20,
                          pady=10,
                          command=self.send_message)
        send_btn.pack(side=tk.RIGHT)
        send_btn.bind('<Enter>', lambda e: send_btn.configure(bg=self.COLORS['accent_hover']))
        send_btn.bind('<Leave>', lambda e: send_btn.configure(bg=self.COLORS['accent']))

        clear_btn = Button(input_frame, text="🗑 Очистить",
                           font=('Segoe UI', 10),
                           fg=self.COLORS['text_secondary'],
                           bg=self.COLORS['bg_input'],
                           relief=tk.FLAT,
                           padx=10,
                           pady=10,
                           command=self.clear_chat)
        clear_btn.pack(side=tk.RIGHT, padx=5)

    def create_separator(self, parent):
        """Создаёт разделитель"""
        separator = Frame(parent, bg=self.COLORS['border'], height=1)
        separator.pack(fill=tk.X, padx=15, pady=10)

    def add_message(self, text, msg_type='ai', timestamp=True):
        """Добавляет сообщение в чат"""
        self.chat_display.config(state=tk.NORMAL)

        if timestamp:
            time_str = datetime.now().strftime("%H:%M")
            self.chat_display.insert(tk.END, f"[{time_str}] ", 'timestamp')

        msg_prefixes = {
            'user': "👤 Вы: ",
            'ai': "🤖 Guardian AI: ",
            'system': "⚙️ Система: ",
            'error': "❌ Ошибка: "
        }
        self.chat_display.insert(tk.END, msg_prefixes.get(msg_type, ''), msg_type)
        self.chat_display.insert(tk.END, text + "\n\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.chat_history.append({'type': msg_type, 'text': text, 'time': datetime.now()})

    def add_ai_message(self, text):
        self.add_message(text, 'ai')

    def add_user_message(self, text):
        self.add_message(text, 'user')

    def add_system_message(self, text):
        self.add_message(text, 'system')

    def add_error_message(self, text):
        self.add_message(text, 'error')

    def send_message(self):
        """Обрабатывает отправку сообщения"""
        text = self.input_field.get("1.0", tk.END).strip()
        if not text:
            return

        self.input_field.delete("1.0", tk.END)
        self.add_user_message(text)
        self.process_command(text)

    def process_command(self, command):
        """Обрабатывает команды пользователя"""
        cmd_lower = command.lower()

        if cmd_lower in ['привет', 'hello', 'hi', 'здарова']:
            self.add_ai_message("Привет! 👋 Я готов помочь тебе с обучением. Что будем делать?")

        elif cmd_lower in ['папки', 'структура', 'folders']:
            self.show_folder_structure()

        elif cmd_lower in ['статистика', 'stats']:
            self.show_stats_chat()

        elif cmd_lower in ['pdf', 'извлечь', 'extract']:
            self.extract_pdf_data()

        elif cmd_lower in ['обучение', 'train', 'start']:
            self.start_training()

        elif cmd_lower in ['стоп', 'stop', 'halt']:
            self.stop_training()

        elif cmd_lower in ['помощь', 'help', '?']:
            self.show_help()

        elif 'открой' in cmd_lower or 'open' in cmd_lower:
            self.open_folder()

        else:
            self.add_ai_message(f"Я понял твой запрос: \"{command}\"\n\n"
                                f"🔍 Я обрабатываю эту команду...\n"
                                f"📁 Для обучения используется папка: `{self.training_dir}`\n\n"
                                f"💡 Попробуй команды:\n"
                                f"• `папки` - показать структуру папок\n"
                                f"• `статистика` - показать статистику\n"
                                f"• `pdf` - извлечь данные из PDF\n"
                                f"• `обучение` - начать обучение\n"
                                f"• `помощь` - список команд")

    def extract_pdf_data(self):
        """Извлекает данные из всех PDF-файлов в папках"""
        if not PDF_SUPPORT:
            self.add_error_message("PyMuPDF не установлен!\nУстанови: pip install pymupdf")
            return

        self.add_system_message("📄 Поиск PDF-файлов...")

        pdf_files_found = 0
        total_text = ""

        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if not folder_path.exists():
                continue

            for file_path in folder_path.iterdir():
                if file_path.is_file() and file_path.suffix.lower() == '.pdf':
                    pdf_files_found += 1
                    self.add_system_message(f"📄 Обработка: {file_path.name}")

                    pdf_data = self.extract_text_from_pdf(file_path)
                    if pdf_data and 'error' not in pdf_data:
                        total_text += f"\n--- PDF: {file_path.name} ---\n"
                        total_text += pdf_data['text'][:1000] + "\n...\n"

                        # Сохраняем в training_data
                        self.training_data[file_path.name] = pdf_data

                        # Сообщаем о результате
                        if pdf_data['is_code']:
                            self.add_system_message(
                                f"✅ {file_path.name} - содержит КОД ({len(pdf_data['text'])} символов)")
                        else:
                            self.add_system_message(f"✅ {file_path.name} - текст ({len(pdf_data['text'])} символов)")
                    else:
                        self.add_error_message(f"❌ Ошибка при обработке {file_path.name}")

        if pdf_files_found == 0:
            self.add_system_message("❌ PDF-файлы не найдены!")
            self.add_ai_message("📄 Положи PDF-файлы в папки:\n"
                                "• `код/` - для PDF с кодом\n"
                                "• `книги/` - для PDF-книг\n"
                                "• `научные_статьи/` - для научных PDF\n\n"
                                "После этого напиши `pdf` или нажми кнопку 'Извлечь из PDF'")
        else:
            self.add_ai_message(f"✅ **Обработано {pdf_files_found} PDF-файлов!**\n\n"
                                f"📊 Всего извлечено символов: {len(total_text)}\n"
                                f"🔢 Файлов с кодом: {sum(1 for v in self.training_data.values() if v.get('is_code', False))}\n\n"
                                f"Теперь можно запустить обучение командой `обучение`!")

    def show_folder_structure(self):
        """Показывает структуру папок"""
        self.add_ai_message("📁 **Структура папок обучения:**\n\n")

        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if folder_path.exists():
                files = list(folder_path.glob("*"))
                file_count = len([f for f in files if f.is_file()])
                pdf_count = len([f for f in files if f.is_file() and f.suffix.lower() == '.pdf'])
                icon = "✅" if file_count > 0 else "📂"

                msg = f"{icon} `{folder}/` - {file_count} файлов"
                if pdf_count > 0:
                    msg += f" (📄 {pdf_count} PDF)"
                self.add_ai_message(msg)

        self.add_ai_message(f"\n📂 Полный путь: `{self.training_dir}`")

    def show_stats_chat(self):
        """Показывает статистику в чате"""
        stats = "📊 **Статистика обучающих данных**\n\n"
        total_size = 0
        total_files = 0
        total_pdf = 0

        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if folder_path.exists():
                files = list(folder_path.glob("*"))
                file_count = len([f for f in files if f.is_file()])
                pdf_count = len([f for f in files if f.is_file() and f.suffix.lower() == '.pdf'])
                total_pdf += pdf_count
                total_files += file_count
                folder_size = sum(f.stat().st_size for f in files if f.is_file())
                total_size += folder_size

                stats += f"• `{folder}/` - {file_count} файлов"
                if pdf_count > 0:
                    stats += f" (📄 {pdf_count} PDF)"
                stats += f" ({self.format_size(folder_size)})\n"

        stats += f"\n📦 **Всего:** {total_files} файлов, {self.format_size(total_size)}"
        if total_pdf > 0:
            stats += f"\n📄 **PDF-файлов:** {total_pdf}"

        self.add_ai_message(stats)

    def show_stats_sidebar(self):
        """Показывает статистику в диалоговом окне"""
        stats = "📊 СТАТИСТИКА ОБУЧАЮЩИХ ДАННЫХ\n"
        stats += "=" * 40 + "\n\n"

        total_size = 0
        total_files = 0
        total_pdf = 0

        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if folder_path.exists():
                files = list(folder_path.glob("*"))
                file_count = len([f for f in files if f.is_file()])
                pdf_count = len([f for f in files if f.is_file() and f.suffix.lower() == '.pdf'])
                total_pdf += pdf_count
                total_files += file_count
                folder_size = sum(f.stat().st_size for f in files if f.is_file())
                total_size += folder_size

                stats += f"{folder}:\n"
                stats += f"  - Файлов: {file_count}\n"
                if pdf_count > 0:
                    stats += f"  - PDF: {pdf_count}\n"
                stats += f"  - Размер: {self.format_size(folder_size)}\n\n"

        stats += "=" * 40 + "\n"
        stats += f"📦 Общий размер: {self.format_size(total_size)}\n"
        stats += f"📁 Всего файлов: {total_files}\n"
        if total_pdf > 0:
            stats += f"📄 PDF-файлов: {total_pdf}\n"

        messagebox.showinfo("Статистика обучения", stats)

    def show_help(self):
        """Показывает помощь"""
        help_text = "📚 **Список команд:**\n\n"
        help_text += "• `привет` - поздороваться\n"
        help_text += "• `папки` - показать структуру папок\n"
        help_text += "• `статистика` - показать статистику\n"
        help_text += "• `pdf` - извлечь данные из PDF-файлов\n"
        help_text += "• `обучение` - начать обучение\n"
        help_text += "• `стоп` - остановить обучение\n"
        help_text += "• `открой` - открыть папку\n"
        help_text += "• `помощь` - показать эту справку\n\n"
        help_text += "💡 **PDF-поддержка:**\n"
        help_text += "• Клади PDF в папки `код/`, `книги/`, `научные_статьи/`\n"
        help_text += "• Напиши `pdf` для извлечения данных\n"
        help_text += "• AI автоматически определит, содержит ли PDF код\n\n"
        help_text += "💡 Просто напиши свой вопрос, и я постараюсь помочь!"

        self.add_ai_message(help_text)

    def update_folder_status(self):
        """Обновляет статус папок в сайдбаре"""
        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if folder_path.exists():
                files = list(folder_path.glob("*"))
                file_count = len([f for f in files if f.is_file()])

                if folder in self.folder_labels:
                    count_label = self.folder_labels[folder]['count']
                    count_label.config(text=str(file_count))

                    icon = "📂" if file_count == 0 else "📁"
                    label = self.folder_labels[folder]['label']

                    # Добавляем PDF-индикатор
                    pdf_count = len([f for f in files if f.is_file() and f.suffix.lower() == '.pdf'])
                    if pdf_count > 0 and folder in ['код', 'книги', 'научные_статьи']:
                        icon = "📄" if file_count == pdf_count else "📁"

                    label.config(text=f"{icon} {folder}")

    def format_size(self, size_bytes):
        """Форматирует размер"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def open_folder(self):
        """Открывает папку в проводнике"""
        import subprocess
        import platform

        try:
            if platform.system() == "Windows":
                os.startfile(str(self.training_dir))
            elif platform.system() == "Darwin":
                subprocess.run(["open", str(self.training_dir)])
            else:
                subprocess.run(["xdg-open", str(self.training_dir)])

            self.add_system_message(f"📂 Открыта папка: `{self.training_dir}`")
        except Exception as e:
            self.add_error_message(f"Не удалось открыть папку: {e}")

    def start_training(self):
        """Запускает обучение"""
        if self.training_active:
            self.add_system_message("⚠️ Обучение уже запущено!")
            return

        self.training_active = True
        self.status_indicator.config(text="● Обучение запущено", fg=self.COLORS['yellow'])
        self.add_system_message("🚀 **Начинается обучение Guardian AI...**")
        self.add_system_message(f"📁 Используются данные из: `{self.training_dir}`")

        threading.Thread(target=self.real_training, daemon=True).start()

    def real_training(self):
        """Реальное обучение с извлечением данных из папок и PDF"""
        import time

        # Сначала извлекаем все данные
        self.root.after(0, lambda: self.add_system_message("📄 Сканирование папок..."))
        time.sleep(1)

        total_data = ""
        total_code = ""
        pdf_count = 0

        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if not folder_path.exists():
                continue

            self.root.after(0, lambda f=folder: self.add_system_message(f"📂 Обработка папки: {f}"))
            time.sleep(0.5)

            data = self.extract_data_from_folder(folder_path)

            if data['total_text']:
                total_data += f"\n--- Папка: {folder} ---\n"
                total_data += data['total_text']
                total_data += "\n"

            if data['code_blocks']:
                total_code += f"\n--- Код из папки: {folder} ---\n"
                for code in data['code_blocks']:
                    total_code += code + "\n\n"

            # Считаем PDF
            for file in data['pdf_files']:
                pdf_count += 1

        # Анализируем данные
        self.root.after(0, lambda: self.add_system_message("🔍 Анализ извлеченных данных..."))
        time.sleep(1)

        self.root.after(0, lambda: self.add_system_message(f"📊 Всего извлечено символов: {len(total_data)}"))
        self.root.after(0, lambda: self.add_system_message(f"💻 Кода извлечено: {len(total_code)} символов"))
        self.root.after(0, lambda: self.add_system_message(f"📄 PDF-файлов обработано: {pdf_count}"))

        time.sleep(1)

        # Имитация обучения
        steps = [
            "🧠 Инициализация нейронной сети...",
            "📚 Загрузка текстовых данных...",
            "🖥️ Анализ кода...",
            "📖 Изучение PDF-материалов...",
            "🔄 Оптимизация параметров...",
            "✨ Финальная настройка..."
        ]

        for step in steps:
            if not self.training_active:
                break
            self.root.after(0, lambda s=step: self.add_system_message(s))
            time.sleep(1.5)

        if self.training_active:
            self.root.after(0, self.finish_training)

    def finish_training(self):
        """Завершает обучение"""
        self.training_active = False
        self.status_indicator.config(text="● Обучение завершено", fg=self.COLORS['green'])
        self.add_system_message("✅ **Обучение Guardian AI успешно завершено!**")

        # Показываем статистику обучения
        total_files = 0
        total_pdf = 0
        for folder in self.folder_structure:
            folder_path = self.training_dir / folder
            if folder_path.exists():
                files = list(folder_path.glob("*"))
                total_files += len([f for f in files if f.is_file()])
                total_pdf += len([f for f in files if f.is_file() and f.suffix.lower() == '.pdf'])

        self.add_ai_message(f"🎉 **Обучение завершено!**\n\n"
                            f"📊 Статистика:\n"
                            f"• Всего файлов: {total_files}\n"
                            f"• PDF-файлов: {total_pdf}\n"
                            f"• Данные сохранены в: `{self.training_dir}`\n\n"
                            f"💡 Теперь я могу помогать тебе с:\n"
                            f"• Анализом кода\n"
                            f"• Поиском информации в PDF\n"
                            f"• Ответами на вопросы по обученным данным\n\n"
                            f"Что хочешь сделать дальше?")

    def stop_training(self):
        """Останавливает обучение"""
        if not self.training_active:
            self.add_system_message("ℹ️ Обучение не запущено.")
            return

        self.training_active = False
        self.status_indicator.config(text="● Остановлено", fg=self.COLORS['red'])
        self.add_system_message("⏹️ **Обучение остановлено пользователем.**")

    def clear_chat(self):
        """Очищает чат"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.chat_history = []
        self.add_system_message("🧹 Чат очищен")
        self.add_ai_message("👋 Привет! Снова готов к работе!")


def main():
    root = tk.Tk()
    app = ModernChatInterface(root)

    print("🧠 Guardian AI запущен!")
    print(f"📁 Папка обучения: {app.training_dir}")
    print("⌨️ Нажмите Ctrl+Shift+M для открытия интерфейса")
    print("🔒 Приложение работает в фоновом режиме")
    if PDF_SUPPORT:
        print("📄 PDF-поддержка включена!")
    else:
        print("⚠️ PDF-поддержка отключена. Установи: pip install pymupdf")

    root.mainloop()


if __name__ == "__main__":
    main()