import sys
import os
import json
import subprocess
import platform
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QFileDialog,
    QLineEdit, QTabWidget, QTextEdit, QHBoxLayout, QMessageBox, QScrollArea, 
    QFrame, QInputDialog 
)
from PyQt6.QtCore import Qt

PROJECTS_FILE = 'projects.json'

# ---------------- Funções ----------------
def load_projects():
    if os.path.exists(PROJECTS_FILE):
        with open(PROJECTS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_projects(projects):
    with open(PROJECTS_FILE, 'w') as f:
        json.dump(projects, f, indent=2)

def run_project(project):
    try:
        if platform.system() == "Windows":
            subprocess.Popen(f'start cmd /k "{project["command"]}"', cwd=project['path'], shell=True)
        else:
            subprocess.Popen([project['command']], cwd=project['path'], shell=True)
        subprocess.Popen(f'code "{project["path"]}"', shell=True)
    except Exception as e:
        QMessageBox.critical(None, "Erro", str(e))

def list_ports(text_widget):
    """Lista portas abertas e seus processos"""
    try:
        if platform.system() == "Windows":
            result = subprocess.check_output("netstat -aon", shell=True, text=True)
        else:
            result = subprocess.check_output("lsof -i -P -n", shell=True, text=True)
        text_widget.setPlainText(result)
    except Exception as e:
        text_widget.setPlainText(str(e))

def kill_port(port):
    """Encerra o processo que está usando a porta informada"""
    try:
        if platform.system() == "Windows":
            output = subprocess.check_output(f'netstat -aon | findstr :{port}', shell=True, text=True)
            pids = set(line.strip().split()[-1] for line in output.splitlines())
            for pid in pids:
                subprocess.run(f'taskkill /PID {pid} /F', shell=True)
        else:
            output = subprocess.check_output(f'lsof -i :{port} -t', shell=True, text=True)
            for pid in output.splitlines():
                subprocess.run(f'kill -9 {pid}', shell=True)
        QMessageBox.information(None, "Sucesso", f"Porta {port} fechada!")
    except subprocess.CalledProcessError:
        QMessageBox.warning(None, "Aviso", f"Nenhum processo encontrado na porta {port}")
    except Exception as e:
        QMessageBox.critical(None, "Erro", str(e))

# ---------------- GUI ----------------
class Launcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Project Launcher")
        self.setGeometry(100, 100, 900, 600)
        self.projects = load_projects()

        layout = QVBoxLayout()
        self.setLayout(layout)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Aba Projetos
        self.tab_projects = QWidget()
        self.tabs.addTab(self.tab_projects, "Projetos")
        self.projects_layout = QVBoxLayout(self.tab_projects)
        self.projects_layout.setContentsMargins(10,10,10,10)

        btn_add = QPushButton("Adicionar Projeto")
        btn_add.setStyleSheet("background-color:#5a5aff; color:white; font-weight:bold; font-size:14px")
        btn_add.clicked.connect(self.add_project)
        self.projects_layout.addWidget(btn_add)

        # Scroll area para os cards
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.frame_projects = QWidget()
        self.scroll_area.setWidget(self.frame_projects)
        self.cards_layout = QVBoxLayout(self.frame_projects)
        self.projects_layout.addWidget(self.scroll_area)

        self.update_project_cards()

        # Aba Portas
        self.tab_ports = QWidget()
        self.tabs.addTab(self.tab_ports, "Portas")
        self.ports_layout = QVBoxLayout(self.tab_ports)
        self.ports_text = QTextEdit()
        self.ports_text.setStyleSheet("background-color:#2e2e3f; color:white; font-family:Courier;")
        self.ports_layout.addWidget(self.ports_text)

        buttons_layout = QHBoxLayout()
        self.ports_layout.addLayout(buttons_layout)

        btn_refresh = QPushButton("Atualizar")
        btn_refresh.setStyleSheet("background-color:#5a5aff; color:white; font-weight:bold; font-size:14px")
        btn_refresh.clicked.connect(lambda: list_ports(self.ports_text))
        buttons_layout.addWidget(btn_refresh)

        btn_kill = QPushButton("Fechar Porta")
        btn_kill.setStyleSheet("background-color:#ff9900; color:white; font-weight:bold; font-size:14px")
        btn_kill.clicked.connect(self.ask_kill_port)
        buttons_layout.addWidget(btn_kill)

        btn_close = QPushButton("Fechar")
        btn_close.setStyleSheet("background-color:#ff5a5a; color:white; font-weight:bold; font-size:14px")
        btn_close.clicked.connect(self.close)
        buttons_layout.addWidget(btn_close)

        # Lista inicial de portas
        list_ports(self.ports_text)

    def add_project(self):
        folder = QFileDialog.getExistingDirectory(self, "Selecione a pasta do projeto")
        if not folder:
            return
        name, ok = QInputDialog.getText(self, "Nome do projeto", "Digite o nome do projeto:")
        if not ok or not name:
            return
        command, ok = QInputDialog.getText(self, "Comando", "Digite o comando de inicialização (ex: npm run dev):")
        if not ok or not command:
            return
        project = {"name": name, "path": folder, "command": command}
        self.projects.append(project)
        save_projects(self.projects)
        self.update_project_cards()

    def update_project_cards(self):
        for i in reversed(range(self.cards_layout.count())):
            widget = self.cards_layout.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
        for proj in self.projects:
            card = QFrame()
            card.setFrameShape(QFrame.Shape.Box)
            card.setStyleSheet("background-color:#2e2e3f; color:white;")
            card_layout = QVBoxLayout()
            card.setLayout(card_layout)

            lbl_name = QLabel(proj["name"])
            lbl_name.setStyleSheet("font-weight:bold; font-size:16px;")
            card_layout.addWidget(lbl_name)

            lbl_command = QLabel(proj["command"])
            lbl_command.setStyleSheet("color:#ccc; font-size:12px;")
            card_layout.addWidget(lbl_command)

            btn_run = QPushButton("Rodar")
            btn_run.setStyleSheet("background-color:#5a5aff; color:white; font-weight:bold;")
            btn_run.clicked.connect(lambda _, p=proj: run_project(p))
            card_layout.addWidget(btn_run, alignment=Qt.AlignmentFlag.AlignRight)

            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch()

    def ask_kill_port(self):
        port, ok = QInputDialog.getText(self, "Fechar Porta", "Digite o número da porta:")
        if ok and port.isdigit():
            kill_port(port)
            list_ports(self.ports_text)

# ---------------- Main ----------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Launcher()
    window.show()
    sys.exit(app.exec())
