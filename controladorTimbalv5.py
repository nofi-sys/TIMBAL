import sys
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QGridLayout, QPushButton, QStackedWidget, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt, QTimer
import serial
import json

class NoteSelectorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Seleccionar Nota")
        self.setGeometry(100, 100, 300, 150)
        layout = QVBoxLayout()
        self.comboBox = QComboBox()
        self.comboBox.addItems([f"{note}{octave}" for octave in range(0, 9) for note in "C C# D D# E F F# G G# A A# B".split()])
        layout.addWidget(self.comboBox)
        self.buttonBox = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttonBox.accepted.connect(self.accept)
        self.buttonBox.rejected.connect(self.reject)
        layout.addWidget(self.buttonBox)
        self.setLayout(layout)

    def getSelectedNote(self):
        return self.comboBox.currentText()

class VuMeter(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setMinimumWidth(50)
        self.setMaximumWidth(50)
        self.setStyleSheet("background-color: #F5F5F5;")
        self.bars = [QLabel(self) for _ in range(10)]
        layout = QVBoxLayout()
        for bar in self.bars:
            bar.setStyleSheet("background-color: #DDDDDD;")
            bar.setFixedHeight(10)
            layout.addWidget(bar)
        self.setLayout(layout)

    def updateBars(self, velocity):
        for i in range(10):
            if i < (velocity // 13):
                if i >= 8:
                    color = "#FF0000"  # Red
                elif i >= 5:
                    color = "#FFFF00"  # Yellow
                else:
                    color = "#4CAF50"  # Green
                self.bars[9 - i].setStyleSheet(f"background-color: {color};")
            else:
                self.bars[9 - i].setStyleSheet("background-color: #DDDDDD;")
            self.bars[i].setFixedHeight(10)

class DrumPadController(QWidget):
    def __init__(self):
        super().__init__()
        self.arduino_port = self.detect_arduino_port()
        if self.arduino_port:
            self.arduino = serial.Serial(self.arduino_port, 9600)
            self.arduino.timeout = 1  # Timeout de 1 segundo para leer desde el puerto serial
        else:
            print("Error: No se pudo encontrar el Arduino Leonardo.")
            self.arduino = None

        self.active_config = 0  # Configuración activa (0, 1, 2, 3, 4)
        self.selected_button = None
        self.initUI()
        self.setupVuMeterUpdate()

    def detect_arduino_port(self):
        import serial.tools.list_ports
        ports = serial.tools.list_ports.comports()
        for port, desc, hwid in ports:
            print(f"Detectado: {desc} en {port}")
            if "Arduino Leonardo" in desc:
                return port
        return None

    def initUI(self):
        self.setWindowTitle("Control de Timbal Electrónico")
        self.setStyleSheet("background-color: #2C3E50;")
        mainLayout = QHBoxLayout()
        arrowLayout = QVBoxLayout()
        self.upButton = QPushButton("▲")
        self.upButton.setFixedSize(40, 100)
        self.upButton.setStyleSheet(self.button_style())
        self.upButton.clicked.connect(self.moveUp)
        arrowLayout.addWidget(self.upButton)
        self.downButton = QPushButton("▼")
        self.downButton.setFixedSize(40, 100)
        self.downButton.setStyleSheet(self.button_style())
        self.downButton.clicked.connect(self.moveDown)
        arrowLayout.addWidget(self.downButton)
        mainVerticalLayout = QVBoxLayout()
        self.stackedWidget = QStackedWidget()
        self.mainWidget = QWidget()
        self.stackedWidget.addWidget(self.mainWidget)
        gridLayout = QGridLayout()
        self.vuMeters = [VuMeter() for _ in range(5)]
        for col, vuMeter in enumerate(self.vuMeters):
            gridLayout.addWidget(vuMeter, 0, col + 1)
        self.labels = []
        for col in range(5):
            label_widget = QLabel(f"#{col+1}")
            label_widget.setStyleSheet("color: #FFFFFF; font-weight: bold; text-align: center;")
            gridLayout.addWidget(label_widget, 1, col + 1)
            self.labels.append(label_widget)
        self.parches = []
        default_notes = [
            ["A2", "E3", "A3", "C4", "E4"],  # La
            ["E2", "B2", "E3", "G#3", "B3"],  # Mi
            ["D2", "A2", "D3", "F#3", "A3"],  # Re
            ["C2", "G2", "C3", "E3", "G3"],   # Do
            ["G2", "D3", "G3", "B3", "D4"]    # Sol
        ]
        for config in range(5):
            parches_config = []
            for col in range(5):
                button = QPushButton(default_notes[config][col])
                button.clicked.connect(self.handleButton)
                button.setStyleSheet(self.button_style())
                parches_config.append(button)
                gridLayout.addWidget(button, config + 2, col + 1)
            self.parches.append(parches_config)
        self.set_buttons_color()
        self.updateLabels()
        self.mainWidget.setLayout(gridLayout)
        mainVerticalLayout.addWidget(self.stackedWidget)
        mainLayout.addLayout(arrowLayout)
        mainLayout.addLayout(mainVerticalLayout)
        self.setLayout(mainLayout)

    def button_style(self):
        return """
            QPushButton {
                background-color: #ECF0F1;
                border: 2px solid #2980B9;
                border-radius: 10px;
                padding: 10px;
                color: #2980B9;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #3498DB;
                color: white;
            }
        """

    def handleButton(self):
        button = self.sender()
        index = None
        for i, config in enumerate(self.parches):
            if button in config:
                index = (i, config.index(button))
                break
        if index:
            self.selected_button = button
            self.showNoteSelector(index)

    def set_buttons_color(self):
        for i, config in enumerate(self.parches):
            for button in config:
                if i == self.active_config:
                    button.setStyleSheet("""
                        background-color: #3498DB;
                        color: white;
                        border: 2px solid #2980B9;
                        border-radius: 10px;
                        padding: 10px;
                    """)
                else:
                    button.setStyleSheet("""
                        background-color: #ECF0F1;
                        border: 2px solid #2980B9;
                        border-radius: 10px;
                        padding: 10px;
                        color: #2980B9;
                        font-weight: bold;
                    """)

    def updateLabels(self):
        for col, label in enumerate(self.labels):
            note = self.parches[self.active_config][col].text()
            label.setText(f"{note}")
            label.setAlignment(Qt.AlignCenter)

    def showNoteSelector(self, index):
        dialog = NoteSelectorDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            selected_note = dialog.getSelectedNote()
            self.updateButtonLabel(index, selected_note)
            self.updateLabels()

    def updateButtonLabel(self, index, note):
        row, col = index
        button = self.parches[row][col]
        button.setText(note)
        if row == self.active_config:
            self.sendNoteToArduino(note, col)

    def sendNoteToArduino(self, note, col):
        if self.arduino and self.arduino.is_open:
            midi_note = self.note_to_midi(note)
            # Se añade "\n" al final del mensaje para completarlo
            message = json.dumps({"note": midi_note, "col": col}) + "\n"
            self.arduino.write(message.encode())

    def note_to_midi(self, note):
        note_names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        octave = int(note[-1])
        note_name = note[:-1]
        midi_number = note_names.index(note_name) + 12 * (octave + 1)
        return midi_number

    def moveUp(self):
        self.active_config = (self.active_config - 1) % 5
        self.set_buttons_color()
        self.updateLabels()
        self.sendConfigToArduino()

    def moveDown(self):
        self.active_config = (self.active_config + 1) % 5
        self.set_buttons_color()
        self.updateLabels()
        self.sendConfigToArduino()

    def sendConfigToArduino(self):
        if self.arduino and self.arduino.is_open:
            notes = [self.note_to_midi(button.text()) for button in self.parches[self.active_config]]
            # Agregar "\n" para que el Arduino detecte el final del mensaje
            message = json.dumps({"notes": notes}) + "\n"
            self.arduino.write(message.encode())
            print(f"Configuración enviada: {message}")

    def setupVuMeterUpdate(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.updateVuMeter)
        self.timer.start(100)

    def updateVuMeter(self):
        if self.arduino and self.arduino.is_open:
            try:
                if self.arduino.in_waiting > 0:
                    data = self.arduino.readline().decode('utf-8').strip()
                    print(f"Datos recibidos: {data}")
                    sensor_data = json.loads(data)
                    self.vuMeters[0].updateBars(sensor_data.get("A4", 0) // 8)
                    self.vuMeters[1].updateBars(sensor_data.get("A2", 0) // 8)
                    for i in range(2, len(self.vuMeters)):
                        self.vuMeters[i].updateBars(0)
            except (ValueError, KeyError, serial.SerialException) as e:
                print(f"Error al leer el puerto serial: {e}")
        else:
            for vuMeter in self.vuMeters:
                vuMeter.updateBars(0)

if __name__ == '__main__':
    app = QApplication(sys.argv)

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#4E342E"))
    palette.setColor(QPalette.WindowText, Qt.white)
    palette.setColor(QPalette.Base, QColor("#795548"))
    palette.setColor(QPalette.AlternateBase, QColor("#D7CCC8"))
    palette.setColor(QPalette.ToolTipBase, Qt.black)
    palette.setColor(QPalette.ToolTipText, Qt.white)
    palette.setColor(QPalette.Text, Qt.white)
    palette.setColor(QPalette.Button, QColor("#8D6E63"))
    palette.setColor(QPalette.ButtonText, Qt.white)
    palette.setColor(QPalette.BrightText, Qt.red)
    palette.setColor(QPalette.Highlight, QColor("#A1887F"))
    palette.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(palette)

    controller = DrumPadController()
    controller.show()
    sys.exit(app.exec_())
