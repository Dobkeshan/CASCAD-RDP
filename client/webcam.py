from PyQt6.QtWidgets import QMainWindow, QLabel, QMessageBox, QVBoxLayout, QWidget
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QPixmap, QIcon
import os
import socket

class WebcamWindow(QMainWindow):
    def __init__(self, ip="127.0.0.1", port=9998):
        super().__init__()
        self.setWindowTitle("Вебкамера")
        dir_path = os.path.dirname(os.path.abspath(__file__))
        self.setWindowIcon(QIcon(os.path.join(dir_path, "icons", "webcam.png")))
        # Responsive window sizing
        self.setMinimumSize(480, 360)
        self.setGeometry(100, 100, 640, 480)
        
        # Central widget with layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        central_widget.setLayout(layout)

        # Video label with scaling
        self.label = QLabel(self)
        self.label.setScaledContents(True)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.label)

        try:
            self.sock = socket.socket()
            self.sock.settimeout(5)
            self.sock.connect((ip, port))
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Камера: {e}")
            self.close()
            return

        self.timer = QTimer()
        self.timer.timeout.connect(self.receive_frame)
        self.timer.start(30)

    def receive_frame(self):
        try:
            header = self.sock.recv(4)
            if not header:
                return
            size = int.from_bytes(header, 'big')
            data = b''
            while len(data) < size:
                data += self.sock.recv(size - len(data))
            pixmap = QPixmap()
            pixmap.loadFromData(data, 'JPEG')
            self.label.setPixmap(pixmap)
        except:
            pass

    def closeEvent(self, event):
        self.timer.stop()
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        event.accept()