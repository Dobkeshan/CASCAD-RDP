from PyQt6.QtWidgets import QMainWindow, QLabel, QLineEdit, QMessageBox, QVBoxLayout, QWidget, QScrollArea
from PyQt6.QtGui import QIcon
import os
import socket
import json
import struct

class IPInfoWindow(QMainWindow):
    def __init__(self, host="127.0.0.1", port=10000):
        super().__init__()
        self.setWindowTitle("IP информация о сервере")
        dir_path = os.path.dirname(os.path.abspath(__file__))
        self.setWindowIcon(QIcon(os.path.join(dir_path, "icons", "ip.png")))
        # Responsive sizing
        self.setMinimumSize(500, 400)
        self.setGeometry(200, 200, 550, 450)
        
        # Create scrollable content
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)
        scroll_content.setLayout(layout)
        scroll_area.setWidget(scroll_content)
        self.setCentralWidget(scroll_area)

        labels = ["IP", "Страна", "Город", "Координаты", "Адрес", "Индекс"]
        self.fields = {}

        for label_text in labels:
            # Label with styling
            label = QLabel(label_text + ":")
            label.setStyleSheet("font-weight: bold; font-size: 11pt;")
            layout.addWidget(label)
            
            # Read-only field with minimum height
            field = QLineEdit()
            field.setMinimumHeight(40)
            field.setReadOnly(True)
            field.setPlaceholderText("Загрузка...")
            self.fields[label_text] = field
            layout.addWidget(field)

        try:
            sock = socket.socket()
            sock.settimeout(5)
            sock.connect((host, port))

            msg = json.dumps({"type": "get_ip_info"}).encode("utf-8")
            length = struct.pack(">I", len(msg))
            sock.sendall(length + msg)

            size_data = sock.recv(4)
            size = struct.unpack(">I", size_data)[0]
            data = b""
            while len(data) < size:
                data += sock.recv(size - len(data))
            ipinfo = json.loads(data.decode("utf-8"))

            self.fields["IP"].setText(ipinfo.get("query", ""))
            self.fields["Страна"].setText(ipinfo.get("country", ""))
            self.fields["Город"].setText(ipinfo.get("city", ""))
            coords = f"{ipinfo.get('lat', '')}, {ipinfo.get('lon', '')}"
            self.fields["Координаты"].setText(coords)
            self.fields["Адрес"].setText(ipinfo.get("regionName", ""))
            self.fields["Индекс"].setText(ipinfo.get("zip", ""))

            sock.close()

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось получить IP информацию: {e}")
            self.close()
