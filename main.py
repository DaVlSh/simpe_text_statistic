import sys
import re
import os
from collections import Counter
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QMessageBox, QFileDialog, QGroupBox,
    QComboBox
)
from PyQt5.QtCore import Qt

# Пытаемся импортировать chardet для точного определения кодировок
try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    CHARDET_AVAILABLE = False


class TextAnalyzer:
    """Класс для анализа текста и подсчета статистики"""
    
    @staticmethod
    def read_file_with_encoding(file_path):
        """Читает файл, автоматически определяя кодировку."""
        # Попытка определить кодировку через chardet
        if CHARDET_AVAILABLE:
            try:
                with open(file_path, 'rb') as raw_file:
                    raw_data = raw_file.read(1024 * 50)  # Читаем первые 50 КБ для анализа
                    result = chardet.detect(raw_data)
                    encoding = result['encoding']
                    confidence = result['confidence']
                
                # Если chardet уверен в кодировке, пробуем её
                if encoding and confidence > 0.5:
                    with open(file_path, 'r', encoding=encoding) as file:
                        return file.read(), encoding
            except Exception:
                pass  # Если chardet дал сбой, переходим к ручному перебору

        # Ручной перебор популярных кодировок
        encodings_to_try = ['utf-8', 'windows-1251', 'cp866', 'utf-16', 'latin-1']
        
        for enc in encodings_to_try:
            try:
                with open(file_path, 'r', encoding=enc) as file:
                    content = file.read()
                    return content, enc
            except (UnicodeDecodeError, LookupError):
                continue
                
        raise UnicodeDecodeError(
            "encoding", b"", 0, 0, 
            "Не удалось автоматически определить кодировку файла. Поддерживаются UTF-8, Windows-1251 и др."
        )

    @staticmethod
    def get_statistics(content):
        """Подсчет всех статистик"""
        char_count = len(content)
        lines = content.splitlines()
        line_count = len(lines)
        
        words = re.sub(r"[^\w\s]", "", content).lower().split()
        word_count = len(words)
        
        unique_words = set(words)
        unique_word_count = len(unique_words)
        
        word_counts = Counter(words)
        top_words = word_counts.most_common(5)
        
        return {
            "chars": char_count,
            "lines": line_count,
            "words": word_count,
            "unique": unique_word_count,
            "top": top_words
        }


class AnalyzerApp(QMainWindow):
    """Графический интерфейс программы"""
    
    def __init__(self):
        super().__init__()
        self.file_path = None
        self.current_filter = "Все статистики"
        self.stats = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("Подсчет статистики файла")
        self.resize(450, 500)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        btn_layout = QHBoxLayout()
        self.btn_open = QPushButton("📄 Выбрать файл")
        self.btn_open.setMinimumHeight(35)
        self.btn_open.clicked.connect(self.open_file)
        self.btn_save = QPushButton("💾 Сохранить отчет")
        self.btn_save.setMinimumHeight(35)
        self.btn_save.clicked.connect(self.save_report)
        self.btn_save.setEnabled(False)

        self.filter_combo = QComboBox()
        self.filter_combo.setMinimumHeight(30)
        self.filter_combo.addItems([
            "Все статистики", 
            "Количество символов", 
            "Количество слов", 
            "Количество строк", 
            "Количество уникальных слов",
            "Самые часто встречающиеся слова"
        ])
        self.filter_combo.currentTextChanged.connect(self.on_filter_changed)

        btn_layout.addWidget(self.filter_combo)
        
        btn_layout.addWidget(self.btn_open)
        btn_layout.addWidget(self.btn_save)
        main_layout.addLayout(btn_layout)
        
        self.lbl_info = QLabel("Файл не выбран")
        self.lbl_info.setStyleSheet("font-weight: bold; color: #555;")
        main_layout.addWidget(self.lbl_info)
        
        self.group_results = QGroupBox("Результаты анализа")
        group_layout = QVBoxLayout(self.group_results)
        
        self.txt_display = QTextEdit()
        self.txt_display.setReadOnly(True)
        self.txt_display.setStyleSheet("font-family: Consolas, Monaco, monospace; font-size: 12px;")
        
        group_layout.addWidget(self.txt_display)
        main_layout.addWidget(self.group_results)

    def on_filter_changed(self, filter_text):
        """Обработка изменения фильтра"""

        self.current_filter = filter_text
        if self.stats:
            self.update_display()

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите текстовый файл", "", "Текстовые файлы (*.txt);;Все файлы (*.*)"
        )
        
        if not file_path:
            return
            
        self.file_path = file_path
        try:
            # Метод возвращает кортеж: (текст, кодировка)
            content, used_encoding = TextAnalyzer.read_file_with_encoding(file_path)
            self.stats = TextAnalyzer.get_statistics(content)
            
            # Формирование вывода с указанием кодировки
            self.lbl_info.setText(f"Файл: {os.path.basename(file_path)} | Кодировка: {used_encoding.upper()}")
            self.display_results()
            self.btn_save.setEnabled(True)
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось прочитать файл:\n{str(e)}")

    def display_results(self):
        if not self.stats:
            return

        filter_val = self.current_filter
        top_words_str = "\n".join([f"  - '{word}': {count} раз(а)" for word, count in self.stats['top']])

        lines = []
        if filter_val == "Все статистики":
            lines.append("=== ОБЩАЯ СТАТИСТИКА ===")
            lines.append(f"Всего символов: {self.stats['chars']}")
            lines.append(f"Всего строк: {self.stats['lines']}")
            lines.append(f"Всего слов: {self.stats['words']}")
            lines.append(f"Уникальных слов: {self.stats['unique']}")
            lines.append("")
            lines.append("=== ТОП-5 САМЫХ ЧАСТО ВСТРЕЧАЮЩИХСЯ СЛОВ ===")
            lines.append(top_words_str if top_words_str else "Нет данных")
        elif filter_val == "Количество символов":
            lines.append(f"Количество символов: {self.stats['chars']}")
        elif filter_val == "Количество слов":
            lines.append(f"Количество слов: {self.stats['words']}")
        elif filter_val == "Количество строк":
            lines.append(f"Количество строк: {self.stats['lines']}")
        elif filter_val == "Количество уникальных слов":
            lines.append(f"Количество уникальных слов: {self.stats['unique']}")
        elif filter_val == "Самые часто встречающиеся слова":
            lines.append("=== ТОП-5 САМЫХ ЧАСТО ВСТРЕЧАЮЩИХСЯ СЛОВ ===")
            lines.append(top_words_str if top_words_str else "Нет данных")

        self.txt_display.setText("\n".join(lines))
        print(self.lbl_info.text())
        print("\n".join(lines))

    def update_display(self):
        """Обновляет текстовое поле результатов"""
        return self.display_results()

    def save_report(self):
        """Сохранение отчета в файл"""
        if not self.stats:
            return
            
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчет", "report.txt", "Текстовые файлы (*.txt)"
        )
        
        if save_path:
            try:
                with open(save_path, 'w', encoding='utf-8') as f:
                    f.write(f"Отчет по файлу: {self.file_path}\n")
                    f.write(self.txt_display.toPlainText())
                QMessageBox.information(self, "Успех", "Отчет успешно сохранен!")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AnalyzerApp()
    window.show()
    sys.exit(app.exec_() if hasattr(app, 'exec_') else app.exec_init())