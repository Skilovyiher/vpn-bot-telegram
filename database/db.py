import sqlite3
import os
from datetime import datetime, timedelta

class Database:
    def __init__(self, db_name='database/vpn_bot.db'):
        # Создаем папку, если нужно
        db_dir = os.path.dirname(db_name)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        
        self.db_name = db_name
        # Создаем таблицы при инициализации
        self._init_tables()
    
    def _get_connection(self):
        """Создаёт НОВОЕ соединение для каждого вызова"""
        conn = sqlite3.connect(self.db_name)
        return conn
    
    def _init_tables(self):
        """Создание таблиц (вызывается один раз при инициализации)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Таблица пользователей
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                registered_date TEXT,
                is_active INTEGER DEFAULT 1
            )
        """)
        
        # Таблица ключей
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                vpn_key TEXT UNIQUE,
                tariff TEXT,
                start_date TEXT,
                end_date TEXT,
                is_active INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        """)
        
        # Таблица платежей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER,
                tariff TEXT,
                payment_date TEXT,
                status TEXT DEFAULT 'pending',
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        print("✅ Таблицы созданы/проверены")
    
    def add_user(self, user_id, username, full_name):
        """Добавление нового пользователя"""
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO users
                (user_id, username, full_name, registered_date)
                VALUES (?, ?, ?, ?)
            """, (user_id, username, full_name, now))
            
            conn.commit()
            print(f"✅ Пользователь {full_name} добавлен в БД")
            return True
        
        except Exception as e:
            print(f"❌ Ошибка при добавлении пользователя: {e}")
            return False
        finally:
            conn.close()
    
    def user_exists(self, user_id):
        """Проверка существует ли пользователь"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT COUNT(*) FROM users
            WHERE user_id = ?
        """, (user_id,))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count > 0
    
    def add_vpn_key(self, user_id, vpn_key, tariff, days):
        """Добавление нового VPN ключа пользователю"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)
        
        start_date_str = start_date.strftime('%Y-%m-%d %H:%M:%S')
        end_date_str = end_date.strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute('''
                INSERT INTO keys 
                (user_id, vpn_key, tariff, start_date, end_date, is_active) 
                VALUES (?, ?, ?, ?, ?, 1)
            ''', (user_id, vpn_key, tariff, start_date_str, end_date_str))
            
            conn.commit()
            print(f"✅ Ключ добавлен для пользователя {user_id}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка при добавлении ключа: {e}")
            return False
        finally:
            conn.close()
    
    def get_active_key(self, user_id):
        """Получение активного ключа пользователя"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute('''
            SELECT vpn_key, tariff, start_date, end_date 
            FROM keys 
            WHERE user_id = ? 
            AND is_active = 1 
            AND end_date > ?
            ORDER BY end_date DESC 
            LIMIT 1
        ''', (user_id, now))
        
        key = cursor.fetchone()
        conn.close()
        
        if key:
            expiry = datetime.strptime(key[3], '%Y-%m-%d %H:%M:%S')
            now = datetime.now()
            days_left = (expiry - now).days
            
            return {
                'vpn_key': key[0],
                'tariff': key[1],
                'start_date': key[2],
                'end_date': key[3],
                'days_left': days_left
            }
        return None
    
    def get_user_stats(self, user_id):
        """Получение статистики пользователя"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Все ключи пользователя
        cursor.execute('''
            SELECT COUNT(*) FROM keys 
            WHERE user_id = ?
        ''', (user_id,))
        total_keys = cursor.fetchone()[0]
        
        # Активные ключи
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute('''
            SELECT COUNT(*) FROM keys 
            WHERE user_id = ? 
            AND is_active = 1 
            AND end_date > ?
        ''', (user_id, now))
        active_keys = cursor.fetchone()[0]
        
        # Детальная информация о ключах
        cursor.execute('''
            SELECT vpn_key, tariff, start_date, end_date, is_active 
            FROM keys 
            WHERE user_id = ?
            ORDER BY start_date DESC
        ''', (user_id,))
        
        keys_data = cursor.fetchall()
        keys_list = []
        
        for key in keys_data:
            expiry = datetime.strptime(key[3], '%Y-%m-%d %H:%M:%S')
            now = datetime.now()
            
            if expiry < now:
                status = "истек"
            elif key[4] == 1:
                status = "активен"
            else:
                status = "неактивен"
            
            keys_list.append({
                'key': key[0],
                'tariff': key[1],
                'start_date': key[2],
                'end_date': key[3],
                'status': status
            })
        
        conn.close()
        
        return {
            'total_keys': total_keys,
            'active_keys': active_keys,
            'keys': keys_list
        }
    
    def deactivate_expired_keys(self):
        """Деактивация просроченных ключей"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute('''
            UPDATE keys 
            SET is_active = 0 
            WHERE end_date < ?
        ''', (now,))
        
        updated = cursor.rowcount
        conn.commit()
        conn.close()
        
        if updated > 0:
            print(f"⏰ Деактивировано {updated} просроченных ключей")
        return updated
    
    def close(self):
        """Закрытие соединения с БД (теперь не нужно, но оставим для совместимости)"""
        print("🔒 Соединения с БД закрываются автоматически")

    def add_payment(self, user_id, amount, tariff, status='completed'):
        """Добавление записи о платеже"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        try:
            cursor.execute('''
                INSERT INTO payments 
                (user_id, amount, tariff, payment_date, status) 
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, amount, tariff, now, status))
            
            conn.commit()
            print(f"💰 Платёж пользователя {user_id} на сумму {amount} RUB записан")
            return True
        except Exception as e:
            print(f"❌ Ошибка записи платежа: {e}")
            return False
        finally:
            conn.close()

    def get_user_payments(self, user_id):
        """Получение истории платежей пользователя"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT payment_date, tariff, amount, status 
            FROM payments 
            WHERE user_id = ?
            ORDER BY payment_date DESC
        ''', (user_id,))
        
        payments_data = cursor.fetchall()
        conn.close()
        
        payments = []
        for p in payments_data:
            payments.append({
                'date': p[0],
                'tariff': p[1],
                'amount': p[2],
                'status': p[3]
            })
        
        return payments