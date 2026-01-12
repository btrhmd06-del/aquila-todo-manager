import json
import sys
import threading
import time
import requests
import re

from datetime import datetime

from PyQt5.QtCore import QTimer, QDateTime, QDate
from PyQt5.QtWidgets import QLabel
from PyQt5.QtWidgets import (
    QApplication, QFileDialog, QWidget, QMainWindow,
    QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QTextEdit, QComboBox, QMessageBox, QStackedLayout
)
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDateEdit

from api_client import ApiClient


# created_at -> okunur tarih/saat 
def fmt_ts(ts) -> str:
    try:
        if ts is None:
            return "-"

        # str geldiyse temizle
        if isinstance(ts, str):
            ts = ts.strip()

            # ISO gibi geldiyse (2025-12-29T10:30:00 vb.)
            # basit deneme: parse etmeye çalış
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                return dt.strftime("%d.%m.%Y %H:%M")
            except:
                pass

        ts = int(ts)

        # milisaniye ise saniyeye çevir
        if ts > 10**12:
            ts = ts // 1000

        return datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")

    except Exception as e:
        print("fmt_ts hata ❌", e)
        return "-"





def is_valid_email(email: str) -> bool:
    e = (email or "").strip()
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", e) is not None


# GİRİŞ / KAYIT PENCERESİ
class LoginWindow(QWidget):
    def __init__(self, api_client: ApiClient):
        super().__init__()
        self.api = api_client
        self.todo_window = None

        self.setWindowTitle("Aquila ToDo")
        self.resize(420, 260)

        self.stack = QStackedLayout()
        self.setLayout(self.stack)

        self.page_login = QWidget()
        self.page_register = QWidget()

        self._build_login_page()
        self._build_register_page()

        self.stack.addWidget(self.page_login)
        self.stack.addWidget(self.page_register)

        self.stack.setCurrentWidget(self.page_login)

    def show_message(self, title, text, icon=QMessageBox.Information):
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(text)
        msg.setIcon(icon)
        msg.exec_()

    # GİRİŞ SAYFASI
    def _build_login_page(self):
        self.login_username = QLineEdit()
        self.login_password = QLineEdit()
        self.login_password.setEchoMode(QLineEdit.Password)

        btn_login = QPushButton("Giriş Yap")
        btn_go_register = QPushButton("Kayıt Ol")

        btn_login.clicked.connect(self.handle_login)
        btn_go_register.clicked.connect(lambda: self.stack.setCurrentWidget(self.page_register))

        form = QFormLayout()
        form.addRow("Kullanıcı adı:", self.login_username)
        form.addRow("Parola:", self.login_password)

        buttons = QHBoxLayout()
        buttons.addWidget(btn_login)
        buttons.addWidget(btn_go_register)

        main = QVBoxLayout()
        main.addLayout(form)
        main.addLayout(buttons)

        self.page_login.setLayout(main)

    # KAYIT SAYFASI
    def _build_register_page(self):
        self.reg_first = QLineEdit()
        self.reg_last = QLineEdit()

        # ✅ DOĞUM TARİHİ: TAKVİMLİ
        self.reg_birth = QDateEdit()
        self.reg_birth.setCalendarPopup(True)
        self.reg_birth.setDisplayFormat("yyyy-MM-dd")
        self.reg_birth.setDate(QDate.currentDate())

        self.reg_email = QLineEdit()
        self.reg_username = QLineEdit()
        self.reg_pass1 = QLineEdit()
        self.reg_pass2 = QLineEdit()
        self.reg_pass1.setEchoMode(QLineEdit.Password)
        self.reg_pass2.setEchoMode(QLineEdit.Password)

        btn_register = QPushButton("Kaydı Tamamla")
        btn_back = QPushButton("Geri (Giriş)")

        btn_register.clicked.connect(self.handle_register)
        btn_back.clicked.connect(lambda: self.stack.setCurrentWidget(self.page_login))

        form = QFormLayout()
        form.addRow("Adı:", self.reg_first)
        form.addRow("Soyadı:", self.reg_last)
        form.addRow("Doğum Tarihi:", self.reg_birth)
        form.addRow("Mail adresi:", self.reg_email)
        form.addRow("Kullanıcı adı:", self.reg_username)
        form.addRow("Parola:", self.reg_pass1)
        form.addRow("Parola tekrarı:", self.reg_pass2)

        buttons = QHBoxLayout()
        buttons.addWidget(btn_back)
        buttons.addWidget(btn_register)

        main = QVBoxLayout()
        main.addLayout(form)
        main.addLayout(buttons)

        self.page_register.setLayout(main)

    # KAYIT OLMA
    def handle_register(self):
        first_name = self.reg_first.text().strip()
        last_name = self.reg_last.text().strip()
        email = self.reg_email.text().strip()
        username = self.reg_username.text().strip()
        pass1 = self.reg_pass1.text().strip()
        pass2 = self.reg_pass2.text().strip()

        # ✅ takvimden gelen doğum tarihi
        birth_date = self.reg_birth.date().toString("yyyy-MM-dd")

        if not all([first_name, last_name, birth_date, email, username, pass1, pass2]):
            self.show_message("Hata", "Tüm alanlar zorunlu.", QMessageBox.Warning)
            return

        if not is_valid_email(email):
            self.show_message("Hata", "Mail adresi formatı hatalı.", QMessageBox.Warning)
            return

        if pass1 != pass2:
            self.show_message("Hata", "Parolalar aynı değil.", QMessageBox.Warning)
            return

        status, data = self.api.register(first_name, last_name, birth_date, email, username, pass1)

        if status == 201:
            self.show_message("Başarılı", data.get("message", "Kayıt başarılı."))
            self.login_username.setText(username)
            self.login_password.setText("")
            self.stack.setCurrentWidget(self.page_login)
        else:
            self.show_message("Hata", data.get("message", "Kayıt başarısız."), QMessageBox.Warning)

    # GİRİŞ
    def handle_login(self):
        username = self.login_username.text().strip()
        password = self.login_password.text().strip()

        if not username or not password:
            self.show_message("Hata", "Kullanıcı adı ve parola zorunlu.", QMessageBox.Warning)
            return

        status, data = self.api.login(username, password)

        if status == 200:
            self.show_message("Başarılı", data.get("message", "Giriş başarılı."))
            self.open_todo_window()
        else:
            self.show_message("Hata", data.get("message", "Giriş başarısız."), QMessageBox.Warning)

    def open_todo_window(self):
        self.todo_window = TodoWindow(self.api)
        self.todo_window.show()
        self.close()


# TODO PENCERESİ
class TodoWindow(QMainWindow):
    def __init__(self, api_client: ApiClient):
        super().__init__()
        self.api = api_client

        self.setWindowTitle("Aquila ToDo - Görevlerim")
        self.resize(900, 450)

        central = QWidget()
        self.setCentralWidget(central)

        # SOL: TODO LİSTESİ
        self.todo_list = QListWidget()
        self.todo_list.currentItemChanged.connect(self.on_todo_selected)

        # SAĞ: FORM
        self.title_edit = QLineEdit()
        self.desc_edit = QTextEdit()

        # ✅ START / END: TAKVİMLİ
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.start_date.setDate(QDate.currentDate())

        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date.setDate(QDate.currentDate())

        self.status_combo = QComboBox()
        self.status_combo.addItems(["pending", "in_progress", "done"])

        # BUTONLAR
        add_btn = QPushButton("Yeni Görev Ekle")
        refresh_btn = QPushButton("Listeyi Yenile")
        update_btn = QPushButton("Seçileni Güncelle")
        delete_btn = QPushButton("Seçileni Sil")
        export_btn = QPushButton("Export JSON")

        add_btn.clicked.connect(self.handle_add_todo)
        refresh_btn.clicked.connect(self.load_todos)
        update_btn.clicked.connect(self.handle_update_todo)
        delete_btn.clicked.connect(self.handle_delete_todo)
        export_btn.clicked.connect(self.handle_export_json)

        form = QFormLayout()
        form.addRow("Başlık:", self.title_edit)
        form.addRow("Açıklama:", self.desc_edit)
        form.addRow("Başlangıç:", self.start_date)
        form.addRow("Bitiş:", self.end_date)
        form.addRow("Durum:", self.status_combo)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(add_btn)
        buttons_layout.addWidget(refresh_btn)
        buttons_layout.addWidget(update_btn)
        buttons_layout.addWidget(delete_btn)
        buttons_layout.addWidget(export_btn)

        right_layout = QVBoxLayout()

        self.clock_label = QLabel()
        self.clock_label.setAlignment(Qt.AlignRight)
        right_layout.insertWidget(0, self.clock_label)

        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)
        self._update_clock()

        right_layout.addLayout(form)
        right_layout.addLayout(buttons_layout)

        main_layout = QHBoxLayout()
        main_layout.addWidget(self.todo_list, 2)
        main_layout.addLayout(right_layout, 3)

        central.setLayout(main_layout)

        self.load_todos()

    def _update_clock(self):
        now = QDateTime.currentDateTime()
        self.clock_label.setText(now.toString("dd.MM.yyyy HH:mm:ss"))

    def show_message(self, title, text, icon=QMessageBox.Information):
        msg = QMessageBox(self)
        msg.setWindowTitle(title)
        msg.setText(text)
        msg.setIcon(icon)
        msg.exec_()

    # TODO LİSTELEME
    def load_todos(self):
        self.todo_list.clear()
        print("LOAD_TODOS ÇALIŞTI ✅")

        status, data = self.api.list_todos()
        if status != 200:
            self.show_message("Hata", data.get("message", "Liste alınamadı."), QMessageBox.Warning)
            return

        todos = data.get("todos", [])

        for todo in todos:
            created_text = fmt_ts(todo.get("created_at"))

            text = (
                f"[{todo.get('status','').upper()}] {todo.get('title','')} | "
                f"{todo.get('start_date','')} -> {todo.get('end_date','')} | "
                f"Oluşturma: {created_text}"
            )

            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, todo)
            self.todo_list.addItem(item)

    def _selected_todo(self):
        item = self.todo_list.currentItem()
        if item is None:
            return None
        return item.data(Qt.UserRole)

    def on_todo_selected(self, current, previous):
        if current is None:
            return

        todo = current.data(Qt.UserRole)

        self.title_edit.setText(todo.get("title", ""))
        self.desc_edit.setPlainText(todo.get("description", ""))

        # ✅ listeden gelen tarihleri takvime bas
        s = todo.get("start_date", "")
        e = todo.get("end_date", "")

        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            self.start_date.setDate(QDate.fromString(s, "yyyy-MM-dd"))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", e):
            self.end_date.setDate(QDate.fromString(e, "yyyy-MM-dd"))

        self.status_combo.setCurrentText(todo.get("status", "pending"))

    # YENİ TODO EKLEME
    def handle_add_todo(self):
        title = self.title_edit.text().strip()
        description = self.desc_edit.toPlainText().strip()

        start_date = self.start_date.date().toString("yyyy-MM-dd")
        end_date = self.end_date.date().toString("yyyy-MM-dd")

        status = self.status_combo.currentText()

        if not title or not start_date or not end_date:
            self.show_message("Hata", "Başlık, başlangıç ve bitiş tarihleri zorunlu.", QMessageBox.Warning)
            return
        self.api.user_id = 1  # Sunum için geçici olarak 1 numaralı kullanıcı yapıyoruz
        code, data = self.api.create_todo(title, description, start_date, end_date, status)

        if code == 201:
            self.show_message("Başarılı", data.get("message", "Görev eklendi."))
            self.title_edit.clear()
            self.desc_edit.clear()
            self.status_combo.setCurrentIndex(0)
            self.start_date.setDate(QDate.currentDate())
            self.end_date.setDate(QDate.currentDate())
            self.load_todos()
        else:
            self.show_message("Hata", data.get("message", "Görev eklenemedi."), QMessageBox.Warning)

    # TODO GÜNCELLEME
    def handle_update_todo(self):
        todo = self._selected_todo()
        if todo is None:
            self.show_message("Hata", "Güncellemek için listeden görev seç.", QMessageBox.Warning)
            return

        todo_id = todo["id"]

        title = self.title_edit.text().strip()
        description = self.desc_edit.toPlainText().strip()

        start_date = self.start_date.date().toString("yyyy-MM-dd")
        end_date = self.end_date.date().toString("yyyy-MM-dd")

        status = self.status_combo.currentText()

        if not title or not start_date or not end_date:
            self.show_message("Hata", "Başlık, başlangıç ve bitiş zorunlu.", QMessageBox.Warning)
            return

        code, data = self.api.update_todo(todo_id, title, description, start_date, end_date, status)

        if code == 200:
            self.show_message("Başarılı", data.get("message", "Görev güncellendi."))
            self.load_todos()
        else:
            self.show_message("Hata", data.get("message", "Güncelleme başarısız."), QMessageBox.Warning)

    # TODO SİLME
    def handle_delete_todo(self):
        todo = self._selected_todo()
        if todo is None:
            self.show_message("Hata", "Silmek için listeden görev seç.", QMessageBox.Warning)
            return

        reply = QMessageBox.question(
            self,
            "Onay",
            "Seçili görevi silmek istiyor musunuz?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        todo_id = todo["id"]
        code, data = self.api.delete_todo(todo_id)

        if code == 200:
            self.show_message("Başarılı", data.get("message", "Görev silindi."))
            self.load_todos()
        else:
            self.show_message("Hata", data.get("message", "Silme başarısız."), QMessageBox.Warning)

    # JSON EXPORT
    def handle_export_json(self):
        status, data = self.api.export_todos()

        if status != 200:
            self.show_message("Hata", data.get("message", "Export alınamadı."), QMessageBox.Warning)
            return

        todos = data.get("todos", [])

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "JSON Kaydet",
            "todos_YYYYMMDD.json",
            "JSON Files (*.json)"
        )

        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(todos, f, ensure_ascii=False, indent=2)

            self.show_message("Başarılı", f"JSON kaydedildi:\n{file_path}")

        except Exception as e:
            self.show_message("Hata", f"Dosya yazılamadı:\n{e}", QMessageBox.Warning)


# UYGULAMAYI BAŞLAT
def main():
    app = QApplication(sys.argv)


    api_client = ApiClient()

    login_win = LoginWindow(api_client)
    login_win.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()