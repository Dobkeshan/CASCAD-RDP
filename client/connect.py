from PyQt6.QtWidgets import QDialog, QLineEdit, QPushButton, QVBoxLayout, QMessageBox, QLabel
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import pyqtSignal
import socket
import os

dir_path = os.path.dirname(os.path.abspath(__file__))

class ConnectWindow(QDialog):
    connected_signal = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Подключение к серверу")
        # Make window responsive with minimum size
        self.setMinimumSize(400, 200)
        
        # Main layout with spacing
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title label
        title_label = QLabel("Введите IP адрес сервера:")
        title_label.setStyleSheet("font-weight: bold; font-size: 12pt;")
        layout.addWidget(title_label)
        
        # IP input field
        self.ip_input = QLineEdit(self)
        self.ip_input.setPlaceholderText("Например: 192.168.1.100 или 127.0.0.1")
        self.ip_input.setMinimumHeight(40)
        layout.addWidget(self.ip_input)
        
        # Connect button
        self.connect_btn = QPushButton("Подключиться", self)
        self.connect_btn.setIcon(QIcon(os.path.join(dir_path, "icons", "connect.png")))
        self.connect_btn.setMinimumHeight(45)
        self.connect_btn.clicked.connect(self.try_connect)
        layout.addWidget(self.connect_btn)
        
        self.setLayout(layout)

    def try_connect(self):
        ip = self.ip_input.text().strip()
        if not ip:
            self.msgbox = QMessageBox(QMessageBox.Icon.Warning, "Ошибка", "Пожалуйста, введите IP адрес", QMessageBox.StandardButton.Ok, self)
            self.msgbox.show()
            return
        try:
            sock = socket.socket()
            sock.settimeout(5)
            sock.connect((ip, 9999))
            self.connected_signal.emit(sock)
            self.close()
        except ConnectionRefusedError:
            self.msgbox = QMessageBox(QMessageBox.Icon.Critical, "Ошибка сокета", "Не удалось подключиться к серверу, так как порт закрыт и/или введён неверный IP адрес", QMessageBox.StandardButton.Ok, self)
            self.msgbox.setWindowIcon(QIcon(dir_path + r"/icons/connect.png"))
            self.msgbox.show()
        except socket.gaierror:
            self.msgbox = QMessageBox(QMessageBox.Icon.Critical, "Ошибка сокета", "Не удалось подключиться к серверу, скорее всего IP адрес введён в неверном формате или его не существует", QMessageBox.StandardButton.Ok, self)
            self.msgbox.setWindowIcon(QIcon(dir_path + r"/icons/connect.png"))
            self.msgbox.show()
        except socket.timeout:
            self.msgbox = QMessageBox(QMessageBox.Icon.Critical, "Тайм-аут", "Превышено время ожидания подключения к серверу", QMessageBox.StandardButton.Ok, self)
            self.msgbox.setWindowIcon(QIcon(dir_path + r"/icons/connect.png"))
            self.msgbox.show()