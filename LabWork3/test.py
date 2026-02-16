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
        if n == 2:
            return True
        if n % 2 == 0:
            return False
        r, d = 0, n - 1
        while d % 2 == 0:
            r += 1
            d //= 2
        for _ in range(k):
            a = secrets.randbelow(n - 4) + 2
            x = pow(a, d, n)
            if x == 1 or x == n - 1:
                continue
            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False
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
    users_updated = pyqtSignal(list)
    
    def __init__(self, host: str, port: int, nickname: str):
        super().__init__()
        self.host = host
        self.port = port
        self.nickname = nickname
        self.sock: Optional[socket.socket] = None
        self.running = True
        self.expecting_users_list = False
        self.users_list = []
        self.users_count = 0
    
    def run(self) -> None:
        try:
            self.sock = socket.create_connection((self.host, self.port))
            self.sock.settimeout(5)
            
            # Ожидаем приглашение от сервера
            data = self.sock.recv(BUFSIZE).decode()
            if "Pick nickname" in data:
                # Отправляем никнейм
                self.sock.sendall((self.nickname + "\n").encode())
            else:
                # Если сервер не прислал приглашение, все равно отправляем никнейм
                self.sock.sendall((self.nickname + "\n").encode())
            
            buffer = ""
            while self.running:
                try:
                    data = self.sock.recv(BUFSIZE)
                    if not data:
                        self.connection_error.emit("Соединение разорвано.")
                        break
                    
                    text = data.decode(errors="ignore")
                    buffer += text
                    
                    # Обрабатываем строки
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line:
                            self.process_line(line)
                            
                except socket.timeout:
                    continue
                except Exception as e:
                    if self.running:
                        self.connection_error.emit(f"Ошибка: {str(e)}")
                    break
                    
        except Exception as e:
            self.connection_error.emit(f"Ошибка подключения: {str(e)}")
    
    def process_line(self, line: str):
        """Обработка входящих сообщений"""
        # Если ожидаем список пользователей
        if self.expecting_users_list:
            if "available connections" in line:
                # Извлекаем количество подключений
                try:
                    import re
                    match = re.search(r'(\d+)\s+available connections', line)
                    if match:
                        self.users_count = int(match.group(1))
                        self.users_list = []
                except:
                    pass
            elif line and not line.startswith("Error:"):
                # Это пользователь
                self.users_list.append(line)
                if len(self.users_list) >= self.users_count:
                    self.users_updated.emit(self.users_list)
                    self.expecting_users_list = False
            return
        
        # Проверяем, начало ли списка пользователей
        if "available connections" in line:
            self.expecting_users_list = True
            try:
                import re
                match = re.search(r'(\d+)\s+available connections', line)
                if match:
                    self.users_count = int(match.group(1))
                    self.users_list = []
            except:
                pass
        elif line.startswith("Error:"):
            self.connection_error.emit(line[6:].strip())
        else:
            # Обычное сообщение
            self.message_received.emit(line)
    
    def send(self, message: str) -> None:
        if self.sock and self.running:
            try:
                if not message.endswith("\n"):
                    message += "\n"
                self.sock.sendall(message.encode())
            except Exception as e:
                print(f"Send Error: {e}")
    
    def request_users(self):
        """Запрос списка пользователей"""
        self.send("print")
    
    def stop(self) -> None:
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass

class MPCGameWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MPC Game: Secure with Noise & Hashing")
        self.resize(500, 500)
        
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
        
        lo.addWidget(QLabel("<h2>MPC Game: Secure with Noise & Hashing</h2>"))
        
        # Информация о сервере
        server_label = QLabel(f"Сервер: {HOST}:{DEFAULT_PORT}")
        lo.addWidget(server_label)
        
        self.nick_input = QLineEdit()
        self.nick_input.setPlaceholderText("Никнейм (только буквы, цифры и _)")
        lo.addWidget(self.nick_input)
        
        self.port_input = QSpinBox()
        self.port_input.setRange(62000, 62009)
        self.port_input.setValue(DEFAULT_PORT)
        lo.addWidget(self.port_input)
        
        btn = QPushButton("Войти")
        btn.clicked.connect(self.connect_to_server)
        lo.addWidget(btn)
        
        self.login_status = QLabel("")
        lo.addWidget(self.login_status)
        
        self.stack.addWidget(self.login_page)
    
    def init_lobby_ui(self) -> None:
        self.lobby_page = QWidget()
        lo = QHBoxLayout(self.lobby_page)
        
        left = QGroupBox("Лобби")
        llo = QVBoxLayout(left)
        
        self.lobby_status = QLabel("Не подключено")
        llo.addWidget(self.lobby_status)
        
        self.invite_input = QLineEdit()
        self.invite_input.setPlaceholderText("Ник игрока для приглашения")
        llo.addWidget(self.invite_input)
        
        btn_inv = QPushButton("Пригласить")
        btn_inv.clicked.connect(self.send_invite)
        llo.addWidget(btn_inv)
        
        btn_refresh = QPushButton("Обновить список")
        btn_refresh.clicked.connect(self.refresh_users)
        llo.addWidget(btn_refresh)
        
        self.selected_peers_list = QListWidget()
        self.selected_peers_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        llo.addWidget(QLabel("Выберите игроков для игры:"))
        llo.addWidget(self.selected_peers_list)
        
        btn_start = QPushButton("НАЧАТЬ ИГРУ")
        btn_start.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        btn_start.clicked.connect(self.start_game_cmd)
        llo.addWidget(btn_start)
        
        llo.addStretch()
        
        right = QWidget()
        rlo = QVBoxLayout(right)
        
        self.peer_list = QListWidget()
        rlo.addWidget(QLabel("Игроки онлайн:"))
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
        
        btn_back = QPushButton("Вернуться в лобби")
        btn_back.clicked.connect(self.return_to_lobby)
        ilo.addWidget(btn_back)
        
        lo.addWidget(field_box, 3)
        lo.addWidget(info, 2)
        self.stack.addWidget(self.game_page)
    
    # --- NETWORK LOGIC ---
    def connect_to_server(self) -> None:
        nick = self.nick_input.text().strip()
        if not nick:
            QMessageBox.warning(self, "Ошибка", "Введите никнейм!")
            return
        
        # Проверка формата ника (как на сервере)
        import re
        if not re.fullmatch(r"[a-z0-9_]+", nick, re.IGNORECASE):
            QMessageBox.warning(self, "Ошибка", "Никнейм должен содержать только буквы, цифры и _")
            return
            
        self.login_status.setText("Подключаемся...")
        QApplication.processEvents()
        
        self.session.nickname = nick
        self.session.peers = [nick]
        
        self.worker = NetworkWorker(HOST, self.port_input.value(), nick)
        self.worker.message_received.connect(self.handle_msg)
        self.worker.connection_error.connect(self.handle_connection_error)
        self.worker.users_updated.connect(self.update_users_list)
        self.worker.start()
    
    def handle_connection_error(self, error_msg):
        """Обработка ошибок подключения"""
        QMessageBox.critical(self, "Ошибка подключения", error_msg)
        if self.stack.currentWidget() == self.lobby_page:
            self.stack.setCurrentWidget(self.login_page)
        self.login_status.setText(f"Ошибка: {error_msg}")
    
    def refresh_users(self):
        """Обновление списка пользователей"""
        if self.worker:
            self.worker.request_users()
            self.log("Запрашиваю список игроков...", "lobby")
    
    def update_users_list(self, users):
        """Обновление списка пользователей в UI"""
        self.peer_list.clear()
        self.selected_peers_list.clear()
        
        # Добавляем себя в список выбранных
        self.selected_peers_list.addItem(self.session.nickname)
        
        for user in users:
            if user != self.session.nickname:  # Не показываем себя
                self.peer_list.addItem(user)
                self.selected_peers_list.addItem(user)
        
        self.lobby_status.setText(f"Подключен как: {self.session.nickname}")
        self.log(f"Список игроков обновлен ({len(users)} онлайн)", "lobby")
    
    def send_invite(self) -> None:
        target = self.invite_input.text().strip()
        if not target:
            QMessageBox.warning(self, "Ошибка", "Введите ник игрока!")
            return
        
        if target == self.session.nickname:
            QMessageBox.warning(self, "Ошибка", "Нельзя пригласить самого себя!")
            return
        
        # Отправляем приглашение
        if self.worker:
            self.worker.send(f"send {target} LOBBY_INVITE {self.session.nickname}")
            self.log(f"Отправлено приглашение игроку: {target}", "lobby")
            self.invite_input.clear()
    
    def handle_msg(self, line: str) -> None:
        try:
            self.log(f"Сервер: {line}", "lobby")
            
            if "LOBBY_INVITE" in line:
                parts = line.split()
                if len(parts) >= 2:
                    # Ищем отправителя
                    sender = None
                    for part in parts:
                        if part != "LOBBY_INVITE" and not part.startswith("send"):
                            sender = part
                            break
                    
                    if sender and sender != self.session.nickname:
                        reply = QMessageBox.question(
                            self, 
                            "Приглашение в игру", 
                            f"Игрок {sender} приглашает вас в игру. Принять?", 
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                        )
                        
                        if reply == QMessageBox.StandardButton.Yes:
                            if self.worker:
                                self.worker.send(f"send {sender} LOBBY_ACCEPT {self.session.nickname}")
                            if sender not in self.session.peers:
                                self.session.peers.append(sender)
                                self.log(f"Вы приняли приглашение от {sender}", "lobby")

            elif "LOBBY_ACCEPT" in line:
                parts = line.split()
                if len(parts) >= 2:
                    sender = parts[-1]
                    if sender not in self.session.peers:
                        self.session.peers.append(sender)
                        self.log(f"Игрок {sender} принял ваше приглашение", "lobby")

            elif "GAME_START" in line:
                parts = line.split()
                if len(parts) >= 5:
                    n = int(parts[1])
                    p_mod = int(parts[2])
                    c_mod = int(parts[3])
                    peers_str = parts[4]
                    peers = peers_str.split(',') if peers_str else []
                    
                    if not self.session.active:
                        self.start_game_local(n, p_mod, c_mod, peers)

            elif "ACTION_ANNOUNCE" in line:
                parts = line.split()
                if len(parts) >= 2:
                    player = parts[1]
                    if player != self.session.nickname:
                        self.status_lbl.setText(f"{player} проверяет точку...")
                        self.log(f"{player} начал проверку.", "game")

            elif "SECURE_CHECK" in line:
                parts = line.split()
                if len(parts) >= 2:
                    token = int(parts[1])
                    self.process_secure_token(token)

            elif "ZKP_RESULT_HASH" in line:
                parts = line.split()
                if len(parts) >= 2:
                    res_hash = parts[1]
                    self.verify_hash_result(res_hash)

            elif "ROUND_RESULT" in line:
                parts = line.split()
                if len(parts) >= 3:
                    res = parts[1]
                    winner = parts[2]
                    self.process_round_result(res == "WIN", winner)

        except Exception as e:
            print(f"Ошибка обработки сообщения: {e}")
            self.log(f"Ошибка: {str(e)}", "lobby")
    
    # --- GAME START ---
    def start_game_cmd(self) -> None:
        # Получаем выбранных игроков
        selected_items = self.selected_peers_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Ошибка", "Выберите хотя бы одного игрока для игры!")
            return
        
        selected_peers = [item.text() for item in selected_items]
        
        # Добавляем себя в список игроков
        game_peers = list(set([self.session.nickname] + selected_peers))
        self.session.peers = game_peers
        
        # Генерируем игровые параметры
        n = 3  # Размер поля
        self.log("Генерация безопасного простого числа...", "lobby")
        
        # Генерируем простое число
        p_mod, c_mod = CryptoUtils.get_secure_prime(n)
        
        # Отправляем всем игрокам команду начала игры
        pl = ",".join(game_peers)
        for peer in game_peers:
            if peer != self.session.nickname:
                if self.worker:
                    self.worker.send(f"send {peer} GAME_START {n} {p_mod} {c_mod} {pl}")
        
        # Запускаем игру локально
        self.start_game_local(n, p_mod, c_mod, game_peers)
    
    def start_game_local(self, n: int, p_mod: int, c_mod: int, peers: List[str]) -> None:
        self.session.grid_n = n
        self.session.prime_modulus = p_mod
        self.session.check_modulus = c_mod
        self.session.peers = sorted(peers)
        self.session.turn_idx = 0
        self.session.active = True
        
        # Генерируем случайный секрет
        max_idx = n * n
        self.session.my_secret_idx = secrets.randbelow(max_idx)
        
        # Обновляем UI
        self.stack.setCurrentWidget(self.game_page)
        self.secret_lbl.setText(f"Секрет (часть): {self.session.my_secret_idx}\nРазмер поля: {n}x{n}\nИгроки: {', '.join(peers)}")
        self.log(f"Игра началась! Поле: {n}x{n}, Игроки: {', '.join(peers)}", "game")
        
        # Инициализируем поле
        self.grid.setRowCount(n)
        self.grid.setColumnCount(n)
        for r in range(n):
            for c in range(n):
                item = QTableWidgetItem(f"[{r},{c}]")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.grid.setItem(r, c, item)
                
        self.update_ui_state()
    
    def update_ui_state(self) -> None:
        if not self.session.active:
            return
            
        current_player = self.session.peers[self.session.turn_idx]
        if current_player == self.session.nickname:
            self.status_lbl.setText("ВАШ ХОД! Выберите клетку.")
            self.status_lbl.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.status_lbl.setText(f"Ход игрока: {current_player}")
            self.status_lbl.setStyleSheet("color: blue;")
    
    # --- ХОД ИГРОКА (INITIATOR) ---
    def on_grid_click(self, row: int, col: int) -> None:
        if not self.session.active:
            return
            
        if self.session.peers[self.session.turn_idx] != self.session.nickname:
            QMessageBox.warning(self, "Не ваш ход", f"Сейчас ходит {self.session.peers[self.session.turn_idx]}")
            return
        
        guess_idx = col + row * self.session.grid_n
        
        # Анонсируем действие
        pl = ",".join(self.session.peers)
        if self.worker:
            self.worker.send(f"send {pl} ACTION_ANNOUNCE {self.session.nickname}")
        
        self.log(f"Проверка клетки [{row},{col}] (индекс {guess_idx})...", "game")
        item = self.grid.item(row, col)
        if item:
            item.setBackground(QBrush(QColor(200, 200, 255)))
        
        # Криптографическая часть
        random_factor = secrets.randbelow(2**128)
        r = random_factor * self.session.check_modulus
        noise = secrets.randbelow(2**128) * self.session.check_modulus
        
        exponent = (r - guess_idx + self.session.my_secret_idx + noise)
        token = CryptoUtils.mod_pow(GENERATOR, exponent, self.session.prime_modulus)
        
        # Отправляем следующему игроку
        target = self.get_next_peer()
        if self.worker:
            self.worker.send(f"send {target} SECURE_CHECK {token}")
    
    def get_next_peer(self) -> str:
        idx = self.session.peers.index(self.session.nickname)
        return self.session.peers[(idx + 1) % len(self.session.peers)]
    
    # --- ОБРАБОТКА ТОКЕНА (ALL PEERS) ---
    def process_secure_token(self, token: int) -> None:
        # Добавляем шум и наш секрет
        noise = secrets.randbelow(2**128) * self.session.check_modulus
        noisy_secret = self.session.my_secret_idx + noise
        
        secret_part = CryptoUtils.mod_pow(GENERATOR, noisy_secret, self.session.prime_modulus)
        new_token = (token * secret_part) % self.session.prime_modulus
        
        # Определяем, кто следующий
        cur_turn_player = self.session.peers[self.session.turn_idx]
        init_idx = self.session.peers.index(cur_turn_player)
        my_idx = self.session.peers.index(self.session.nickname)
        
        if (my_idx + 1) % len(self.session.peers) == init_idx:
            # Мы последний в цепочке - верификатор
            subgroup_exp = (self.session.prime_modulus - 1) // self.session.check_modulus
            final_val = CryptoUtils.mod_pow(new_token, subgroup_exp, self.session.prime_modulus)
            
            v_hash = CryptoUtils.sha256_hash(final_val)
            
            pl = ",".join(self.session.peers)
            if self.worker:
                self.worker.send(f"send {pl} ZKP_RESULT_HASH {v_hash}")
        else:
            # Передаем дальше
            target = self.get_next_peer()
            if self.worker:
                self.worker.send(f"send {target} SECURE_CHECK {new_token}")
    
    def verify_hash_result(self, res_hash: str) -> None:
        current_player = self.session.peers[self.session.turn_idx]
        if current_player != self.session.nickname:
            return
            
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
            self.status_lbl.setStyleSheet("color: red; font-weight: bold;")
            self.session.active = False
        else:
            self.session.turn_idx = (self.session.turn_idx + 1) % len(self.session.peers)
            self.update_ui_state()
    
    def return_to_lobby(self):
        self.session.active = False
        self.stack.setCurrentWidget(self.lobby_page)
        if self.worker:
            self.worker.request_users()
    
    def log(self, msg: str, ctx: str) -> None:
        if ctx == "game":
            self.game_log.append(f"[ИГРА] {msg}")
        else:
            self.log_view.append(f"[ЛОББИ] {msg}")
    
    def closeEvent(self, e) -> None:
        if self.worker:
            self.worker.stop()
        e.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MPCGameWindow()
    window.show()
    sys.exit(app.exec())