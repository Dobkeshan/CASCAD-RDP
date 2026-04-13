from PyQt6.QtWidgets import QMainWindow, QMessageBox, QLabel, QVBoxLayout, QWidget
from PyQt6.QtCore import QTimer
import socket
import pyaudio

class MicrophoneWindow(QMainWindow):
    def __init__(self, ip="127.0.0.1", port=9996):
        super().__init__()
        self.setWindowTitle("Микрофон")
        # Responsive window sizing
        self.setMinimumSize(400, 200)
        self.setGeometry(100, 100, 500, 300)
        
        # Central widget with layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        central_widget.setLayout(layout)
        
        # Status label
        self.status_label = QLabel("Подключение к микрофону...")
        self.status_label.setStyleSheet("font-size: 14pt; font-weight: bold;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        try:
            self.sock = socket.socket()
            self.sock.settimeout(5)
            self.sock.connect((ip, port))
            self.status_label.setText("Микрофон подключён")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Микрофон: {e}")
            self.close()
            return

        self.audio = pyaudio.PyAudio()
        self.stream = self.audio.open(format=pyaudio.paInt16,
                                      channels=1,
                                      rate=44100,
                                      output=True,
                                      frames_per_buffer=1024)

        self.timer = QTimer()
        self.timer.timeout.connect(self.receive_audio)
        self.timer.start(30)

    def receive_audio(self):
        try:
            data = self.sock.recv(4096)
            if data:
                self.stream.write(data)
        except:
            pass

    def closeEvent(self, event):
        self.timer.stop()
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        if self.audio:
            self.audio.terminate()
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        event.accept()