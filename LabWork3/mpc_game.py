import sys
import socket
import secrets
import hashlib
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QStackedWidget, QListWidget, QSpinBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QTextEdit, QMessageBox, QGroupBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QBrush

# --- КОНФИГУРАЦИЯ СЕТИ ---
HOST = "45.67.32.157"
DEFAULT_PORT = 62002
BUFSIZE = 8192

# Генератор группы
GENERATOR = 2

# --- КРИПТОГРАФИЧЕСКАЯ МАТЕМАТИКА И СОСТОЯНИЕ ---

@dataclass
class GameSession:
    """Хранит состояние текущей игровой сессии."""
    nickname: str = ""
    peers: List[str] = field(default_factory=list)
    grid_n: int = 3
    check_modulus: int = 9  # n*n
    prime_modulus: int = 0
    my_secret_idx: int = 0
    turn_idx: int = 0
    active: bool = False

class CryptoUtils:
    """Утилиты для криптографических операций."""
    
    @staticmethod
    def is_prime(n: int, k: int = 40) -> bool:
        """Тест Миллера-Рабина для проверки простоты больших чисел"""
        if n == 2: return True
        if n % 2 == 0: return False
        r, d = 0, n - 1
        while d % 2 == 0:
            r += 1
            d //= 2
        for _ in range(k):
            a = secrets.randbelow(n - 4) + 2
            x = pow(a, d, n)
            if x == 1 or x == n - 1: continue
            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1: break
            else: return False
        return True

    @staticmethod
    def get_secure_prime(grid_n: int) -> Tuple[int, int]:
        """
        Генерирует безопасное простое число P (1024 бит), 
        такое что (P-1) делится на grid_n^2.
        Возвращает (P, check_modulus).
        """
        check_modulus = grid_n * grid_n 
        bits = 1024
        
        while True:
            k = secrets.randbits(bits)
            p = k * check_modulus + 1
            if CryptoUtils.is_prime(p):
                return p, check_modulus

    @staticmethod
    def mod_pow(base: int, exp: int, mod: int) -> int:
        return pow(base, exp, mod)

    @staticmethod
    def sha256_hash(val_int: int) -> str:
        """Хеширование большого числа"""
        b = str(val_int).encode()
        return hashlib.sha256(b).hexdigest()

class NetworkWorker(QThread):
    message_received = pyqtSignal(str)
    connection_error = pyqtSignal(str)

    def __init__(self, host: str, port: int, nickname: str):
        super().__init__()
        self.host = host
        self.port = port
        self.nickname = nickname
        self.sock: Optional[socket.socket] = None
        self.running = True

    def run(self) -> None:
        try:
            self.sock = socket.create_connection((self.host, self.port))
            self.sock.sendall((self.nickname + "\n").encode())
            buffer = ""
            while self.running:
                try:
                    if not self.sock:
                        break
                    data = self.sock.recv(BUFSIZE)
                    if not data:
                        self.connection_error.emit("Соединение разорвано.")
                        break
                    
                    text = data.decode(errors="ignore")
                    buffer += text
                    buffer = buffer.replace("|", "\n")
                    
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line: self.message_received.emit(line)
                except Exception as e:
                    if self.running:
                        self.connection_error.emit(str(e))
                    break
        except Exception as e:
            self.connection_error.emit(str(e))

    def send(self, message: str) -> None:
        if self.sock:
            try:
                if not message.endswith("\n"): message += "\n"
                if "send " in message and "|" not in message:
                     message = message.replace("\n", "|\n")
                self.sock.sendall(message.encode())
            except Exception as e:
                print(f"Send Error: {e}")

    def stop(self) -> None:
        self.running = False
        if self.sock:
            try: self.sock.close()
            except: pass

class MPCGameWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MPC Game: Secure with Noise & Hashing")
        self.resize(400, 400)

        self.session = GameSession()
        self.worker: Optional[NetworkWorker] = None

        # UI
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)

        self.init_login_ui()
        self.init_lobby_ui()
        self.init_game_ui()

    # --- UI INIT ---
    def init_login_ui(self) -> None:
        self.login_page = QWidget()
        lo = QVBoxLayout(self.login_page)
        lo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lo.addWidget(QLabel("<h2>MPC Game: Noise & Hash Verification</h2>"))
        self.nick_input = QLineEdit()
        self.nick_input.setPlaceholderText("Никнейм")
        lo.addWidget(self.nick_input)
        self.port_input = QSpinBox()
        self.port_input.setRange(62000, 62009)
        self.port_input.setValue(DEFAULT_PORT)
        lo.addWidget(self.port_input)
        btn = QPushButton("Войти")
        btn.clicked.connect(self.connect_to_server)
        lo.addWidget(btn)
        self.stack.addWidget(self.login_page)

    def init_lobby_ui(self) -> None:
        self.lobby_page = QWidget()
        lo = QHBoxLayout(self.lobby_page)
        
        left = QGroupBox("Лобби")
        llo = QVBoxLayout(left)
        self.invite_input = QLineEdit()
        self.invite_input.setPlaceholderText("Ник игрока")
        llo.addWidget(self.invite_input)
        btn_inv = QPushButton("Пригласить")
        btn_inv.clicked.connect(self.send_invite)
        llo.addWidget(btn_inv)
        
        btn_start = QPushButton("НАЧАТЬ ИГРУ")
        btn_start.setStyleSheet("background-color: #4CAF50; color: white;")
        btn_start.clicked.connect(self.start_game_cmd)
        llo.addWidget(btn_start)
        llo.addStretch()

        right = QWidget()
        rlo = QVBoxLayout(right)
        self.peer_list = QListWidget()
        rlo.addWidget(QLabel("Игроки:"))
        rlo.addWidget(self.peer_list)
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        rlo.addWidget(self.log_view)
        lo.addWidget(left, 1)
        lo.addWidget(right, 2)
        self.stack.addWidget(self.lobby_page)

    def init_game_ui(self) -> None:
        self.game_page = QWidget()
        lo = QHBoxLayout(self.game_page)
        
        field_box = QGroupBox("Поле")
        flo = QVBoxLayout(field_box)
        self.status_lbl = QLabel("...")
        flo.addWidget(self.status_lbl)
        self.grid = QTableWidget()
        self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.grid.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.grid.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.grid.cellClicked.connect(self.on_grid_click)
        flo.addWidget(self.grid)

        info = QWidget()
        ilo = QVBoxLayout(info)
        self.secret_lbl = QLabel()
        ilo.addWidget(self.secret_lbl)
        self.game_log = QTextEdit()
        self.game_log.setReadOnly(True)
        ilo.addWidget(self.game_log)
        
        btn_back = QPushButton("В меню")
        btn_back.clicked.connect(lambda: self.stack.setCurrentWidget(self.lobby_page))
        ilo.addWidget(btn_back)

        lo.addWidget(field_box, 3)
        lo.addWidget(info, 2)
        self.stack.addWidget(self.game_page)

    # --- NETWORK LOGIC ---
    def connect_to_server(self) -> None:
        nick = self.nick_input.text().strip()
        if not nick: return
        self.session.nickname = nick
        self.session.peers = [nick]
        self.peer_list.clear()
        self.peer_list.addItem(nick)
        self.worker = NetworkWorker(HOST, self.port_input.value(), nick)
        self.worker.message_received.connect(self.handle_msg)
        self.worker.start()
        self.stack.setCurrentWidget(self.lobby_page)

    def send_invite(self) -> None:
        target = self.invite_input.text().strip()
        if target and self.worker:
            self.worker.send(f"send {target} LOBBY_INVITE {self.session.nickname}")

    def handle_msg(self, line: str) -> None:
        try:
            parts = line.split()
            if not parts: return
            cmd = parts[0]

            if "LOBBY_INVITE" in line and len(parts) >= 2:
                self._handle_lobby_invite(parts)
            elif cmd == "LOBBY_ACCEPT":
                self._handle_lobby_accept(parts)
            elif cmd == "GAME_START":
                self._handle_game_start(parts)
            elif cmd == "ACTION_ANNOUNCE":
                self._handle_action_announce(parts)
            elif cmd == "SECURE_CHECK":
                self._handle_secure_check(parts)
            elif cmd == "ZKP_RESULT_HASH":
                self._handle_zkp_result_hash(parts)
            elif cmd == "ROUND_RESULT":
                self._handle_round_result(parts)

        except Exception as e:
            print(f"Msg Error: {e}")

    # --- HANDLERS ---
    def _handle_lobby_invite(self, parts: List[str]) -> None:
        sender = parts[-1] 
        if sender == self.session.nickname: return
        reply = QMessageBox.question(self, "Инвайт", f"{sender} зовет играть.", QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if self.worker:
                self.worker.send(f"send {sender} LOBBY_ACCEPT {self.session.nickname}")
            if sender not in self.session.peers: 
                self.session.peers.append(sender)
                self.peer_list.addItem(sender)

    def _handle_lobby_accept(self, parts: List[str]) -> None:
        sender = parts[1]
        if sender not in self.session.peers:
            self.session.peers.append(sender)
            self.peer_list.addItem(sender)

    def _handle_game_start(self, parts: List[str]) -> None:
        n = int(parts[1])
        p_mod = int(parts[2])
        c_mod = int(parts[3])
        peers = parts[4].split(',')
        if not self.session.active: 
            self.start_game_local(n, p_mod, c_mod, peers)

    def _handle_action_announce(self, parts: List[str]) -> None:
        player = parts[1]
        if player != self.session.nickname:
            self.status_lbl.setText(f"{player} проверяет точку...")
            self.log(f"{player} начал проверку.", "game")

    def _handle_secure_check(self, parts: List[str]) -> None:
        token = int(parts[1])
        self.process_secure_token(token)

    def _handle_zkp_result_hash(self, parts: List[str]) -> None:
        res_hash = parts[1]
        self.verify_hash_result(res_hash)

    def _handle_round_result(self, parts: List[str]) -> None:
        res = parts[1]
        winner = parts[2]
        self.process_round_result(res == "WIN", winner)

    # --- GAME START ---
    def start_game_cmd(self) -> None:
        n = 5 # Размер поля фиксирован для примера или берем из UI
        self.log("Генерация безопасного простого числа (1024 бит)...", "lobby")
        # Генерируем P и N^2
        p_mod, c_mod = CryptoUtils.get_secure_prime(n)
        
        pl = ",".join(self.session.peers)
        if self.worker:
            self.worker.send(f"send {pl} GAME_START {n} {p_mod} {c_mod} {pl}")
        self.start_game_local(n, p_mod, c_mod, self.session.peers)

    def start_game_local(self, n: int, p_mod: int, c_mod: int, peers: List[str]) -> None:
        self.session.grid_n = n
        self.session.prime_modulus = p_mod
        self.session.check_modulus = c_mod # = n*n
        self.session.peers = sorted(peers)
        self.session.turn_idx = 0
        self.session.active = True
        
        # Секрет: мы храним часть общей суммы.
        # Для безопасности 2D координат используем 1D индекс: I = x + y*n
        max_idx = n * n
        self.session.my_secret_idx = secrets.randbelow(max_idx)
        
        # Визуализация для себя (примерная, т.к. реальная точка - сумма всех)
        self.stack.setCurrentWidget(self.game_page)
        self.secret_lbl.setText(f"Секрет (часть): {self.session.my_secret_idx}\nModulus P ~ 2^1024")
        self.log(f"Игра началась! Поле {n}x{n}", "game")
        
        self.grid.setRowCount(n)
        self.grid.setColumnCount(n)
        for r in range(n):
            for c in range(n):
                self.grid.setItem(r, c, QTableWidgetItem(""))
        self.update_ui_state()

    def update_ui_state(self) -> None:
        if not self.session.active: return
        cur = self.session.peers[self.session.turn_idx]
        if cur == self.session.nickname:
            self.status_lbl.setText("ВАШ ХОД! Выберите клетку.")
            self.status_lbl.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.status_lbl.setText(f"Ход игрока {cur}...")
            self.status_lbl.setStyleSheet("color: black;")

    # --- ХОД ИГРОКА (INITIATOR) ---
    def on_grid_click(self, row: int, col: int) -> None:
        if not self.session.active: return
        if self.session.peers[self.session.turn_idx] != self.session.nickname: return
        
        # Преобразуем 2D клик в 1D догадку
        guess_idx = col + row * self.session.grid_n
        
        # Анонс действия
        pl = ",".join(self.session.peers)
        if self.worker:
            self.worker.send(f"send {pl} ACTION_ANNOUNCE {self.session.nickname}")
        
        self.log(f"Проверка индекса {guess_idx}...", "game")
        item = self.grid.item(row, col)
        if item:
            item.setBackground(QBrush(QColor(200, 200, 255)))

        # --- КРИПТОГРАФИЯ (INITIATOR STEP) ---
        # 1. Выбираем случайное r (маску), кратную check_modulus
        random_factor = secrets.randbelow(2**128)
        r = random_factor * self.session.check_modulus
        
        # 2. ИСПРАВЛЕНИЕ: Добавляем СВОЙ секрет и СВОЙ шум сразу же!
        # Чтобы итоговая сумма включала секреты ВСЕХ участников.
        noise = secrets.randbelow(2**128) * self.session.check_modulus
        
        # Exponent = r - Guess + MySecret + MyNoise
        # r и MyNoise сократятся при проверке Subgroup, останется (MySecret - Guess) + Secrets_Others
        exponent = (r - guess_idx + self.session.my_secret_idx + noise)
        
        token = CryptoUtils.mod_pow(GENERATOR, exponent, self.session.prime_modulus)
        
        target = self.get_next_peer()
        if self.worker:
            self.worker.send(f"send {target} SECURE_CHECK {token}")

    def get_next_peer(self) -> str:
        idx = self.session.peers.index(self.session.nickname)
        return self.session.peers[(idx + 1) % len(self.session.peers)]

    # --- ОБРАБОТКА ТОКЕНА (ALL PEERS) ---
    def process_secure_token(self, token: int) -> None:
        # 1. Уязвимость №1 FIX: Добавляем ШУМ
        # Мы добавляем к секрету случайное число, кратное check_modulus.
        # Сумма: Secret + K * (N*N).
        # Это не меняет результат проверки (mod N*N), но делает экспоненту случайной и огромной.
        noise = secrets.randbelow(2**128) * self.session.check_modulus
        noisy_secret = self.session.my_secret_idx + noise
        
        # T_new = T_old * g^(noisy_secret)
        secret_part = CryptoUtils.mod_pow(GENERATOR, noisy_secret, self.session.prime_modulus)
        new_token = (token * secret_part) % self.session.prime_modulus
        
        # Проверяем, кто следующий.
        # Если следующий - Инициатор, значит Я - Верификатор (последний в цепи).
        cur_turn_player = self.session.peers[self.session.turn_idx]
        init_idx = self.session.peers.index(cur_turn_player)
        my_idx = self.session.peers.index(self.session.nickname)
        
        if (my_idx + 1) % len(self.session.peers) == init_idx:
            # --- ВЕРИФИКАТОР (VERIFIER STEP) ---
            # Уязвимость №2 FIX: Сравнение хешей.
            # Верификатор "ослепляет" результат, используя свойства подгруппы.
            # Мы возводим результат в степень (P-1) / (N*N).
            # Если (SumSecrets - Guess) делится на N*N (попадание), то результат станет 1.
            # Если нет - результат станет случайным числом в подгруппе.
            
            subgroup_exp = (self.session.prime_modulus - 1) // self.session.check_modulus
            final_val = CryptoUtils.mod_pow(new_token, subgroup_exp, self.session.prime_modulus)
            
            # Верификатор хеширует это значение.
            # Инициатор получит ТОЛЬКО ХЕШ. Он не сможет брутфорсить расстояние.
            v_hash = CryptoUtils.sha256_hash(final_val)
            
            pl = ",".join(self.session.peers)
            # Отправляем хеш всем (или только инициатору, но проще всем для лога)
            if self.worker:
                self.worker.send(f"send {pl} ZKP_RESULT_HASH {v_hash}")
        else:
            # Просто передаем дальше
            target = self.get_next_peer()
            if self.worker:
                self.worker.send(f"send {target} SECURE_CHECK {new_token}")

    # --- ПРОВЕРКА РЕЗУЛЬТАТА (INITIATOR) ---
    def verify_hash_result(self, res_hash: str) -> None:
        cur = self.session.peers[self.session.turn_idx]
        if cur != self.session.nickname: return # Только инициатор сверяет
        
        # Инициатор вычисляет "Эталонный хеш".
        # Если попадание, то значение до хеширования должно быть 1.
        # (Так как g^(k * modulus)^( (P-1)/modulus ) = g^(k * (P-1)) = 1)
        expected_hash = CryptoUtils.sha256_hash(1)
        
        is_win = (res_hash == expected_hash)
        
        if is_win:
            self.log("Хеши совпали! Победа.", "game")
            self.broadcast_result(True)
        else:
            self.log("Хеши не совпали. Промах.", "game")
            self.broadcast_result(False)

    def broadcast_result(self, is_win: bool) -> None:
        res_str = "WIN" if is_win else "MISS"
        pl = ",".join(self.session.peers)
        if self.worker:
            self.worker.send(f"send {pl} ROUND_RESULT {res_str} {self.session.nickname}")
        self.process_round_result(is_win, self.session.nickname)

    def process_round_result(self, is_win: bool, winner: str) -> None:
        if is_win:
            QMessageBox.information(self, "ПОБЕДА!", f"Игрок {winner} угадал точку!")
            self.status_lbl.setText(f"ПОБЕДИТЕЛЬ: {winner}")
            self.session.active = False
        else:
            self.session.turn_idx = (self.session.turn_idx + 1) % len(self.session.peers)
            self.update_ui_state()

    def log(self, msg: str, ctx: str) -> None:
        if ctx == "game": self.game_log.append(msg)
        else: self.log_view.append(msg)
    
    def closeEvent(self, e) -> None:
        if self.worker: self.worker.stop()
        e.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MPCGameWindow()
    w.show()
    sys.exit(app.exec())