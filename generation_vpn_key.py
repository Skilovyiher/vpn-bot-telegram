import subprocess
import re
from typing import Optional, Tuple, Dict, List, Union
from pathlib import Path
import ipaddress
import logging
import asyncio
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import json
import random
import string

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WireGuardError(Exception):
    """Специфичное исключение для WireGuard"""
    pass


@dataclass
class ClientInfo:
    """Информация о клиенте"""
    client_name: str
    client_private_key: str
    client_public_key: str
    client_ip: str
    client_config: str
    config_file: str
    created_at: str
    expires_at: Optional[str] = None
    
    def to_dict(self) -> dict:
        return asdict(self)


class WireGuardManager:
    """
    Класс для управления WireGuard
    """
    
    def __init__(
        self,
        server_public_ip: str,
        server_private_key: Optional[str] = None,
        interface: str = "wg0",
        server_ip: str = "10.0.0.1",
        server_port: int = 51820,
        dns_servers: Optional[List[str]] = None,
        config_dir: Union[str, Path] = "/etc/wireguard",
        clients_dir: Union[str, Path] = "clients_configs",
        network: str = "10.0.0.0/24",
        allowed_ips: str = "0.0.0.0/0",
        persistent_keepalive: int = 25
    ):
        """
        Инициализация менеджера WireGuard
        """
        self.server_public_ip = server_public_ip
        self.interface = interface
        self.server_ip = server_ip
        self.server_port = server_port
        self.dns_servers = dns_servers or ["8.8.8.8", "8.8.4.4"]
        self.network = ipaddress.ip_network(network)
        self.allowed_ips = allowed_ips
        self.persistent_keepalive = persistent_keepalive
        
        # Пути
        self.config_dir = Path(config_dir)
        self.clients_dir = Path(clients_dir)
        self.server_config_file = self.config_dir / f"{interface}.conf"
        self.clients_db_file = self.clients_dir / "clients.json"
        
        # Создаём директории
        self._ensure_directories()
        
        # Инициализация ключей сервера
        self.server_private_key = server_private_key
        self.server_public_key = None
        self._init_server_keys()
        
        # Загружаем данные о клиентах
        self.clients_data = self._load_clients_data()
        self.used_ips = self._get_used_ips()
        
        logger.info(f"WireGuardManager инициализирован. Интерфейс: {interface}")
    
    def _ensure_directories(self):
        """Создание директорий"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.clients_dir.mkdir(parents=True, exist_ok=True)
    
    def _init_server_keys(self):
        """Инициализация ключей сервера"""
        if not self.server_private_key:
            # Пытаемся загрузить из существующего конфига
            if self.server_config_file.exists():
                self._load_keys_from_config()
            else:
                # Генерируем новые ключи
                self.server_private_key, self.server_public_key = self.generate_keypair()
                self._save_server_config()
                logger.info("Сгенерированы новые ключи сервера")
        else:
            # Генерируем публичный ключ из приватного
            self.server_public_key = self._derive_public_key(self.server_private_key)
    
    def _load_keys_from_config(self):
        """Загрузка ключей из конфига"""
        try:
            with open(self.server_config_file, 'r') as f:
                content = f.read()
            
            private_match = re.search(r'PrivateKey\s*=\s*(\S+)', content)
            if private_match:
                self.server_private_key = private_match.group(1)
                self.server_public_key = self._derive_public_key(self.server_private_key)
                logger.info("Ключи загружены из конфига")
        except Exception as e:
            logger.error(f"Ошибка загрузки ключей: {e}")
    
    def _derive_public_key(self, private_key: str) -> str:
        """Получение публичного ключа из приватного"""
        try:
            result = subprocess.run(
                ["wg", "pubkey"],
                input=private_key,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            logger.error(f"Ошибка получения публичного ключа: {e.stderr}")
            raise WireGuardError("Не удалось получить публичный ключ")
    
    def _save_server_config(self):
        """Сохранение конфига сервера"""
        config = f"""[Interface]
PrivateKey = {self.server_private_key}
Address = {self.server_ip}/{self.network.prefixlen}
ListenPort = {self.server_port}
SaveConfig = false

# Настройки форвардинга
PostUp = iptables -A FORWARD -i {self.interface} -j ACCEPT; iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
PostDown = iptables -D FORWARD -i {self.interface} -j ACCEPT; iptables -t nat -D POSTROUTING -o eth0 -j MASQUERADE
"""
        self.server_config_file.write_text(config)
        logger.info(f"Конфиг сервера сохранён: {self.server_config_file}")
    
    def _load_clients_data(self) -> Dict[str, dict]:
        """Загрузка данных о клиентах"""
        if self.clients_db_file.exists():
            try:
                return json.loads(self.clients_db_file.read_text(encoding='utf-8'))
            except Exception as e:
                logger.error(f"Ошибка загрузки clients.json: {e}")
        return {}
    
    def _save_clients_data(self):
        """Сохранение данных о клиентах"""
        try:
            self.clients_db_file.write_text(
                json.dumps(self.clients_data, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )
        except Exception as e:
            logger.error(f"Ошибка сохранения clients.json: {e}")
    
    def _get_used_ips(self) -> set:
        """Получение списка занятых IP"""
        used = {self.server_ip}
        
        for client_data in self.clients_data.values():
            if 'client_ip' in client_data:
                used.add(client_data['client_ip'])
        
        return used
    
    @staticmethod
    def check_wireguard_installed() -> bool:
        """Проверка установки WireGuard"""
        try:
            result = subprocess.run(["wg", "--version"], capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    @staticmethod
    def generate_keypair() -> Tuple[str, str]:
        """Генерация пары ключей"""
        if not WireGuardManager.check_wireguard_installed():
            # Если WireGuard не установлен - возвращаем тестовые ключи
            logger.warning("WireGuard не установлен, используются тестовые ключи")
            private = "".join(random.choices(string.ascii_letters + string.digits, k=44))
            public = "".join(random.choices(string.ascii_letters + string.digits, k=44))
            return private, public
        
        try:
            private_key = subprocess.run(
                ["wg", "genkey"],
                capture_output=True,
                text=True,
                check=True
            ).stdout.strip()
            
            public_key = subprocess.run(
                ["wg", "pubkey"],
                input=private_key,
                capture_output=True,
                text=True,
                check=True
            ).stdout.strip()
            
            return private_key, public_key
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Ошибка генерации ключей: {e.stderr}")
            # Возвращаем тестовые ключи при ошибке
            private = "".join(random.choices(string.ascii_letters + string.digits, k=44))
            public = "".join(random.choices(string.ascii_letters + string.digits, k=44))
            return private, public
    
    def get_next_available_ip(self) -> str:
        """Находит следующий свободный IP"""
        for ip in self.network.hosts():
            ip_str = str(ip)
            if ip_str not in self.used_ips and ip_str != self.server_ip:
                self.used_ips.add(ip_str)
                logger.info(f"Назначен свободный IP: {ip_str}")
                return ip_str
        
        raise WireGuardError("Нет свободных IP адресов")
    
    async def create_client_config(
        self,
        client_name: str,
        client_ip: Optional[str] = None,
        days_valid: Optional[int] = None
    ) -> ClientInfo:
        """Создание конфигурации для клиента"""
        # Генерация ключей
        loop = asyncio.get_event_loop()
        client_private, client_public = await loop.run_in_executor(
            None, self.generate_keypair
        )
        
        # Определяем IP
        if client_ip is None:
            client_ip = self.get_next_available_ip()
        elif client_ip in self.used_ips:
            raise WireGuardError(f"IP {client_ip} уже занят")
        else:
            self.used_ips.add(client_ip)
        
        # Даты
        created_at = datetime.now().isoformat()
        expires_at = None
        if days_valid:
            expires_at = (datetime.now() + timedelta(days=days_valid)).isoformat()
        
        # Создаём клиентский конфиг
        client_config = f"""[Interface]
# Клиент: {client_name}
PrivateKey = {client_private}
Address = {client_ip}/{self.network.prefixlen}
DNS = {', '.join(self.dns_servers)}

[Peer]
# Сервер
PublicKey = {self.server_public_key}
Endpoint = {self.server_public_ip}:{self.server_port}
AllowedIPs = {self.allowed_ips}
PersistentKeepalive = {self.persistent_keepalive}
"""
        
        # Сохраняем файл
        client_file = self.clients_dir / f"{client_name}.conf"
        counter = 1
        while client_file.exists():
            client_file = self.clients_dir / f"{client_name}_{counter}.conf"
            counter += 1
        
        client_file.write_text(client_config)
        
        # Создаём объект клиента
        client_info = ClientInfo(
            client_name=client_name,
            client_private_key=client_private,
            client_public_key=client_public,
            client_ip=client_ip,
            client_config=client_config,
            config_file=str(client_file),
            created_at=created_at,
            expires_at=expires_at
        )
        
        # Сохраняем в базу
        self.clients_data[client_name] = client_info.to_dict()
        self._save_clients_data()
        
        return client_info
    
    async def add_client_to_server(self, client_public_key: str, client_ip: str) -> bool:
        """Добавление клиента на сервер"""
        # Читаем текущий конфиг
        current_config = ""
        if self.server_config_file.exists():
            current_config = self.server_config_file.read_text()
        
        # Проверяем, есть ли уже
        if client_public_key in current_config:
            return True
        
        # Добавляем пира
        peer_config = f"""

# Клиент добавлен: {datetime.now().isoformat()}
[Peer]
PublicKey = {client_public_key}
AllowedIPs = {client_ip}/32
"""
        
        self.server_config_file.write_text(current_config + peer_config)
        logger.info(f"Клиент {client_ip} добавлен в конфиг сервера")
        
        # Пытаемся перезагрузить WireGuard
        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    ["wg", "syncconf", self.interface, str(self.server_config_file)],
                    capture_output=True,
                    text=True,
                    check=False
                )
            )
            return True
        except Exception as e:
            logger.error(f"Ошибка обновления WireGuard: {e}")
            return False
    
    async def create_client_full(
        self,
        client_name: str,
        days_valid: Optional[int] = None,
        add_to_server: bool = True
    ) -> ClientInfo:
        """Полный цикл создания клиента"""
        client_info = await self.create_client_config(
            client_name=client_name,
            days_valid=days_valid
        )
        
        if add_to_server:
            await self.add_client_to_server(
                client_public_key=client_info.client_public_key,
                client_ip=client_info.client_ip
            )
        
        return client_info


# Функция для быстрого создания ключа
async def create_vpn_key_for_user(
    server_ip: str,
    user_id: int,
    username: str,
    days: int = 30
) -> Dict:
    """
    Создание VPN ключа для пользователя бота
    """
    client_name = f"tg_{user_id}_{username}"
    
    # Создаём менеджер
    wg = WireGuardManager(
        server_public_ip=server_ip,
        clients_dir=f"clients_configs/{user_id}"
    )
    
    # Создаём клиента
    client_info = await wg.create_client_full(
        client_name=client_name,
        days_valid=days,
        add_to_server=True
    )
    
    return {
        'config': client_info.client_config,
        'file_path': client_info.config_file,
        'client_ip': client_info.client_ip,
        'expires_at': client_info.expires_at,
        'client_name': client_name
    }