import telebot
from telebot import types
import json
import time
import random
from datetime import datetime, timedelta
import threading
import sqlite3
import os

# Конфигурация
TOKEN = 'YOUR_BOT_TOKEN'  # Замените на ваш токен
ADMIN_ID = YOUR_ADMIN_ID  # Замените на ваш ID

bot = telebot.TeleBot(TOKEN, parse_mode='HTML')

# Удаляем старую базу данных для пересоздания (только для разработки!)
if os.path.exists('economy_bot.db'):
    os.remove('economy_bot.db')
    print("⚠️ Старая база данных удалена для обновления структуры")

# База данных
conn = sqlite3.connect('economy_bot.db', check_same_thread=False)
cursor = conn.cursor()

# Функция инициализации базы данных с проверкой и добавлением колонок
def initialize_database():
    tables = [
        '''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance REAL DEFAULT 1000.0,
            deposit REAL DEFAULT 0.0,
            level INTEGER DEFAULT 1,
            experience INTEGER DEFAULT 0,
            tax_rate REAL DEFAULT 0.05,
            last_work INTEGER DEFAULT 0,
            work_cooldown INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_earned REAL DEFAULT 0.0,
            total_spent REAL DEFAULT 0.0,
            vip_status BOOLEAN DEFAULT 0
        )''',
        
        '''CREATE TABLE IF NOT EXISTS businesses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            business_type INTEGER,
            business_name TEXT,
            level INTEGER DEFAULT 1,
            income REAL DEFAULT 0.0,
            last_collect INTEGER DEFAULT 0,
            is_public BOOLEAN DEFAULT 0,
            shares_available INTEGER DEFAULT 0,
            share_price REAL DEFAULT 0.0,
            total_shares INTEGER DEFAULT 100,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )''',
        
        '''CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            property_type INTEGER,
            acquired_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )''',
        
        '''CREATE TABLE IF NOT EXISTS miner (
            user_id INTEGER PRIMARY KEY,
            level INTEGER DEFAULT 1,
            hashrate REAL DEFAULT 10.0,
            last_mine INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )''',
        
        '''CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            admin_level INTEGER DEFAULT 1
        )''',
        
        '''CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            multiplier REAL DEFAULT 1.0,
            active BOOLEAN DEFAULT 0,
            started_at TIMESTAMP,
            ends_at TIMESTAMP,
            created_by INTEGER
        )''',
        
        '''CREATE TABLE IF NOT EXISTS shares (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id INTEGER,
            seller_id INTEGER,
            buyer_id INTEGER,
            shares_count INTEGER,
            price_per_share REAL,
            transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (business_id) REFERENCES businesses (id),
            FOREIGN KEY (seller_id) REFERENCES users (user_id),
            FOREIGN KEY (buyer_id) REFERENCES users (user_id)
        )''',
        
        '''CREATE TABLE IF NOT EXISTS work_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            job_type INTEGER,
            earnings REAL,
            work_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )''',
        
        '''CREATE TABLE IF NOT EXISTS casino_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            game_type TEXT,
            bet REAL,
            result REAL,
            win BOOLEAN,
            game_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )'''
    ]
    
    for table_sql in tables:
        try:
            cursor.execute(table_sql)
        except Exception as e:
            print(f"Ошибка при создании таблицы: {e}")
    
    # Проверяем и добавляем отсутствующие колонки
    check_and_add_columns()
    
    conn.commit()

# Функция для проверки и добавления отсутствующих колонок
def check_and_add_columns():
    try:
        # Проверяем таблицу users
        cursor.execute("PRAGMA table_info(users)")
        users_columns = [column[1] for column in cursor.fetchall()]
        
        missing_columns = {
            'users': ['total_earned', 'total_spent', 'vip_status', 'work_cooldown'],
            'admins': ['admin_level'],
            'businesses': ['business_name', 'is_public', 'shares_available', 'share_price', 'total_shares'],
            'events': ['created_by'],
        }
        
        # Добавляем недостающие колонки в users
        for column in missing_columns['users']:
            if column not in users_columns:
                try:
                    if column in ['total_earned', 'total_spent']:
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {column} REAL DEFAULT 0.0")
                    elif column == 'vip_status':
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {column} BOOLEAN DEFAULT 0")
                    elif column == 'work_cooldown':
                        cursor.execute(f"ALTER TABLE users ADD COLUMN {column} INTEGER DEFAULT 0")
                    print(f"✅ Добавлена колонка {column} в таблицу users")
                except Exception as e:
                    print(f"❌ Ошибка добавления колонки {column} в users: {e}")
        
        # Проверяем таблицу admins
        cursor.execute("PRAGMA table_info(admins)")
        admins_columns = [column[1] for column in cursor.fetchall()]
        
        if 'admin_level' not in admins_columns:
            try:
                cursor.execute("ALTER TABLE admins ADD COLUMN admin_level INTEGER DEFAULT 1")
                print("✅ Добавлена колонка admin_level в таблицу admins")
            except Exception as e:
                print(f"❌ Ошибка добавления колонки admin_level в admins: {e}")
        
        # Проверяем таблицу businesses
        cursor.execute("PRAGMA table_info(businesses)")
        businesses_columns = [column[1] for column in cursor.fetchall()]
        
        for column in missing_columns['businesses']:
            if column not in businesses_columns:
                try:
                    if column == 'business_name':
                        cursor.execute(f"ALTER TABLE businesses ADD COLUMN {column} TEXT")
                    elif column == 'is_public':
                        cursor.execute(f"ALTER TABLE businesses ADD COLUMN {column} BOOLEAN DEFAULT 0")
                    elif column in ['shares_available', 'total_shares']:
                        cursor.execute(f"ALTER TABLE businesses ADD COLUMN {column} INTEGER DEFAULT 0")
                    elif column == 'share_price':
                        cursor.execute(f"ALTER TABLE businesses ADD COLUMN {column} REAL DEFAULT 0.0")
                    print(f"✅ Добавлена колонка {column} в таблицу businesses")
                except Exception as e:
                    print(f"❌ Ошибка добавления колонки {column} в businesses: {e}")
        
        # Проверяем таблицу events
        cursor.execute("PRAGMA table_info(events)")
        events_columns = [column[1] for column in cursor.fetchall()]
        
        if 'created_by' not in events_columns:
            try:
                cursor.execute("ALTER TABLE events ADD COLUMN created_by INTEGER")
                print("✅ Добавлена колонка created_by в таблицу events")
            except Exception as e:
                print(f"❌ Ошибка добавления колонки created_by в events: {e}")
                
    except Exception as e:
        print(f"❌ Ошибка при проверке колонок: {e}")

# Инициализируем базу данных
initialize_database()

# Константы (остаются без изменений)
BUSINESS_TYPES = {
    1: {"name": "Нефтяная компания", "base_income": 100, "cost": 5000, "min_level": 1},
    2: {"name": "IT корпорация", "base_income": 150, "cost": 7500, "min_level": 3},
    3: {"name": "Банк", "base_income": 200, "cost": 10000, "min_level": 5},
    4: {"name": "Сеть ресторанов", "base_income": 80, "cost": 4000, "min_level": 1},
    5: {"name": "Строительная фирма", "base_income": 120, "cost": 6000, "min_level": 2},
    6: {"name": "Авиакомпания", "base_income": 250, "cost": 15000, "min_level": 7},
    7: {"name": "Сеть отелей", "base_income": 180, "cost": 9000, "min_level": 4},
    8: {"name": "Фармацевтика", "base_income": 220, "cost": 12000, "min_level": 6},
    9: {"name": "Сеть магазинов", "base_income": 90, "cost": 4500, "min_level": 2},
    10: {"name": "Медиа холдинг", "base_income": 170, "cost": 8500, "min_level": 4},
    # Добавляем 30 новых бизнесов
    11: {"name": "Автозавод", "base_income": 300, "cost": 20000, "min_level": 8},
    12: {"name": "Сеть АЗС", "base_income": 130, "cost": 7000, "min_level": 3},
    13: {"name": "Страховая компания", "base_income": 190, "cost": 11000, "min_level": 5},
    14: {"name": "Такси служба", "base_income": 70, "cost": 3500, "min_level": 1},
    15: {"name": "Киностудия", "base_income": 210, "cost": 13000, "min_level": 6},
    16: {"name": "Спортклуб сеть", "base_income": 140, "cost": 8000, "min_level": 3},
    17: {"name": "Логистическая компания", "base_income": 160, "cost": 9500, "min_level": 4},
    18: {"name": "Турагентство", "base_income": 110, "cost": 5500, "min_level": 2},
    19: {"name": "Юридическая фирма", "base_income": 180, "cost": 10000, "min_level": 5},
    20: {"name": "Салон красоты", "base_income": 95, "cost": 4800, "min_level": 2},
    21: {"name": "IT-аутсорсинг", "base_income": 240, "cost": 14000, "min_level": 7},
    22: {"name": "Производство продуктов", "base_income": 125, "cost": 6500, "min_level": 3},
    23: {"name": "Образовательный центр", "base_income": 155, "cost": 8500, "min_level": 4},
    24: {"name": "Клининговая служба", "base_income": 65, "cost": 3000, "min_level": 1},
    25: {"name": "Рекламное агентство", "base_income": 175, "cost": 9800, "min_level": 5},
    26: {"name": "Строительные материалы", "base_income": 145, "cost": 7800, "min_level": 3},
    27: {"name": "Медицинский центр", "base_income": 230, "cost": 13500, "min_level": 6},
    28: {"name": "Кадровое агентство", "base_income": 135, "cost": 7200, "min_level": 3},
    29: {"name": "Производство одежды", "base_income": 115, "cost": 5800, "min_level": 2},
    30: {"name": "IT-стартап", "base_income": 500, "cost": 50000, "min_level": 10},
    31: {"name": "Сеть кофеен", "base_income": 85, "cost": 4200, "min_level": 2},
    32: {"name": "Стройподрядчик", "base_income": 165, "cost": 9200, "min_level": 4},
    33: {"name": "Автосервис сеть", "base_income": 105, "cost": 5200, "min_level": 2},
    34: {"name": "Фитнес приложение", "base_income": 195, "cost": 11500, "min_level": 5},
    35: {"name": "Доставка еды", "base_income": 75, "cost": 3800, "min_level": 1},
    36: {"name": "Сеть аптек", "base_income": 185, "cost": 10500, "min_level": 5},
    37: {"name": "IT-консалтинг", "base_income": 275, "cost": 18000, "min_level": 8},
    38: {"name": "Сельское хозяйство", "base_income": 90, "cost": 4400, "min_level": 2},
    39: {"name": "Недвижимость агентство", "base_income": 225, "cost": 12500, "min_level": 6},
    40: {"name": "Космический туризм", "base_income": 1000, "cost": 100000, "min_level": 15}
}

PROPERTIES = {
    1: {"name": "Маленький офис", "bonus": 1.05, "cost": 1000, "business_bonus": 1.02},
    2: {"name": "Склад", "bonus": 1.03, "cost": 800, "business_bonus": 1.01},
    3: {"name": "Фабрика", "bonus": 1.10, "cost": 5000, "business_bonus": 1.05},
    4: {"name": "Торговый центр", "bonus": 1.15, "cost": 15000, "business_bonus": 1.08},
    5: {"name": "Небоскреб", "bonus": 1.20, "cost": 30000, "business_bonus": 1.10},
    6: {"name": "Завод", "bonus": 1.12, "cost": 8000, "business_bonus": 1.06},
    7: {"name": "Ферма", "bonus": 1.06, "cost": 3000, "business_bonus": 1.03},
    8: {"name": "Шахта", "bonus": 1.08, "cost": 4000, "business_bonus": 1.04},
    9: {"name": "Порт", "bonus": 1.14, "cost": 12000, "business_bonus": 1.07},
    10: {"name": "Аэропорт", "bonus": 1.18, "cost": 25000, "business_bonus": 1.09},
    11: {"name": "Железная дорога", "bonus": 1.13, "cost": 10000, "business_bonus": 1.06},
    12: {"name": "Электростанция", "bonus": 1.16, "cost": 18000, "business_bonus": 1.08},
    13: {"name": "Водоочистная станция", "bonus": 1.07, "cost": 6000, "business_bonus": 1.04},
    14: {"name": "Исследовательский центр", "bonus": 1.17, "cost": 20000, "business_bonus": 1.09},
    15: {"name": "Университет", "bonus": 1.19, "cost": 28000, "business_bonus": 1.10},
    16: {"name": "Больница", "bonus": 1.11, "cost": 9000, "business_bonus": 1.05},
    17: {"name": "Стадион", "bonus": 1.09, "cost": 7000, "business_bonus": 1.04},
    18: {"name": "Театр", "bonus": 1.04, "cost": 2000, "business_bonus": 1.02},
    19: {"name": "Музей", "bonus": 1.03, "cost": 1500, "business_bonus": 1.01},
    20: {"name": "Библиотека", "bonus": 1.02, "cost": 1200, "business_bonus": 1.01},
    21: {"name": "Курортный отель", "bonus": 1.22, "cost": 35000, "business_bonus": 1.12},
    22: {"name": "Гольф-клуб", "bonus": 1.21, "cost": 32000, "business_bonus": 1.11},
    23: {"name": "Яхт-клуб", "bonus": 1.23, "cost": 38000, "business_bonus": 1.13},
    24: {"name": "Вертолетная площадка", "bonus": 1.24, "cost": 42000, "business_bonus": 1.14},
    25: {"name": "Подземный бункер", "bonus": 1.25, "cost": 50000, "business_bonus": 1.15},
    26: {"name": "Остров", "bonus": 1.50, "cost": 100000, "business_bonus": 1.25},
    27: {"name": "Нефтяная вышка", "bonus": 1.35, "cost": 75000, "business_bonus": 1.20},
    28: {"name": "Космодром", "bonus": 1.75, "cost": 500000, "business_bonus": 1.35},
    29: {"name": "Подводная лаборатория", "bonus": 1.65, "cost": 300000, "business_bonus": 1.30},
    30: {"name": "Космическая станция", "bonus": 2.0, "cost": 1000000, "business_bonus": 1.50}
}

JOBS = {
    1: {"name": "Курьер", "income": 50, "min_level": 1, "cooldown": 300},
    2: {"name": "Продавец", "income": 70, "min_level": 2, "cooldown": 300},
    3: {"name": "Официант", "income": 60, "min_level": 1, "cooldown": 300},
    4: {"name": "Водитель", "income": 80, "min_level": 2, "cooldown": 300},
    5: {"name": "Программист", "income": 200, "min_level": 5, "cooldown": 300},
    6: {"name": "Менеджер", "income": 150, "min_level": 4, "cooldown": 300},
    7: {"name": "Бухгалтер", "income": 120, "min_level": 3, "cooldown": 300},
    8: {"name": "Дизайнер", "income": 100, "min_level": 3, "cooldown": 300},
    9: {"name": "Маркетолог", "income": 130, "min_level": 4, "cooldown": 300},
    10: {"name": "Директор", "income": 300, "min_level": 6, "cooldown": 300}
}

EVENTS = {
    "economic_crash": {"name": "Крах экономики", "multiplier": 0.5, "duration": 3600},
    "inflation": {"name": "Инфляция", "multiplier": 0.8, "duration": 1800},
    "hyperinflation": {"name": "Гиперинфляция", "multiplier": 0.3, "duration": 900},
    "war": {"name": "Война", "multiplier": 0.4, "duration": 7200},
    "crisis": {"name": "Мировой кризис", "multiplier": 0.6, "duration": 5400},
    "competition": {"name": "Конкуренция", "multiplier": 0.9, "duration": 2700},
    "economic_boom": {"name": "Экономический рост", "multiplier": 1.5, "duration": 3600},
    "technological_breakthrough": {"name": "Технологический прорыв", "multiplier": 1.3, "duration": 2700}
}

CASINO_GAMES = {
    "evenodd": {"name": "Чет-Нечет", "multiplier": 1.8},
    "highlow": {"name": "Больше/Меньше 5", "multiplier": 1.9},
    "roulette": {"name": "Рулетка", "multiplier": 36},
    "dice": {"name": "Кости", "multiplier": 6}
}

class EconomyBot:
    def __init__(self):
        self.active_events = {}
        self.user_cooldowns = {}
        self.load_admins()
        self.load_active_events()
        
    def load_admins(self):
        try:
            cursor.execute("SELECT user_id, admin_level FROM admins")
            rows = cursor.fetchall()
            self.admins = {}
            for row in rows:
                self.admins[row[0]] = row[1]
            
            # Добавляем основного админа, если его нет
            if ADMIN_ID not in self.admins:
                cursor.execute("INSERT OR IGNORE INTO admins (user_id, admin_level) VALUES (?, ?)", 
                             (ADMIN_ID, 10))  # Максимальный уровень админа
                conn.commit()
                self.admins[ADMIN_ID] = 10
                print(f"✅ Главный админ добавлен: {ADMIN_ID}")
        except Exception as e:
            print(f"❌ Ошибка при загрузке админов: {e}")
            self.admins = {ADMIN_ID: 10}
    
    def load_active_events(self):
        try:
            cursor.execute("SELECT event_type, multiplier, ends_at FROM events WHERE active = 1")
            for event_type, multiplier, ends_at in cursor.fetchall():
                self.active_events[event_type] = {
                    'multiplier': multiplier,
                    'ends_at': datetime.strptime(ends_at, '%Y-%m-%d %H:%M:%S') if isinstance(ends_at, str) else ends_at
                }
        except Exception as e:
            print(f"❌ Ошибка при загрузке событий: {e}")
    
    def is_admin(self, user_id):
        return user_id in self.admins
    
    def get_admin_level(self, user_id):
        return self.admins.get(user_id, 0)
    
    def check_cooldown(self, user_id, action_type):
        current_time = int(time.time())
        if user_id not in self.user_cooldowns:
            self.user_cooldowns[user_id] = {}
        
        if action_type not in self.user_cooldowns[user_id]:
            return True
        
        cooldown_end = self.user_cooldowns[user_id][action_type]
        return current_time >= cooldown_end
    
    def set_cooldown(self, user_id, action_type, cooldown_seconds):
        current_time = int(time.time())
        self.user_cooldowns[user_id][action_type] = current_time + cooldown_seconds
    
    def get_available_jobs(self, user_level):
        available = {}
        for job_id, job in JOBS.items():
            if user_level >= job['min_level']:
                available[job_id] = job
        return available

bot_instance = EconomyBot()

# ========== КОМАНДЫ ==========
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (user_id, username) VALUES (?, ?)", (user_id, username))
        cursor.execute("INSERT OR IGNORE INTO miner (user_id) VALUES (?)", (user_id,))
        conn.commit()
        print(f"✅ Новый пользователь: {user_id} ({username})")
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    markup.add(
        types.KeyboardButton('👤 Профиль'),
        types.KeyboardButton('🏢 Бизнес'),
        types.KeyboardButton('⛏️ Майнер'),
        types.KeyboardButton('🎰 Казино'),
        types.KeyboardButton('💼 Работа'),
        types.KeyboardButton('🏘️ Имущество'),
        types.KeyboardButton('📊 Статистика'),
        types.KeyboardButton('📈 Биржа')
    )
    
    if bot_instance.is_admin(user_id):
        markup.add(types.KeyboardButton('👑 Админ'))
    
    bot.send_message(message.chat.id, 
                    "💰 <b>Добро пожаловать в экономическую игру!</b>\n\n"
                    "🎯 <i>Возможности:</i>\n"
                    "• 40 видов бизнеса\n"
                    "• Майнинг криптовалюты\n"
                    "• Казино с 4 играми\n"
                    "• 10 профессий\n"
                    "• 30 видов имущества\n"
                    "• Биржа акций\n"
                    "• Система уровней\n\n"
                    "📈 <b>Начни строить свою империю!</b>",
                    reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == '👤 Профиль')
def profile(message):
    user_id = message.from_user.id
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = cursor.fetchone()
    
    if not user:
        bot.send_message(message.chat.id, "❌ Пользователь не найден!")
        return
    
    cursor.execute("SELECT COUNT(*) FROM businesses WHERE user_id = ?", (user_id,))
    business_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM properties WHERE user_id = ?", (user_id,))
    property_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT level, hashrate FROM miner WHERE user_id = ?", (user_id,))
    miner_data = cursor.fetchone()
    miner_level = miner_data[0] if miner_data else 1
    hashrate = miner_data[1] if miner_data else 10.0
    
    # Рассчитываем следующий уровень
    exp_needed = user[5]
    next_level_exp = 1000 * (user[4] ** 1.5)
    
    text = (
        f"👤 <b>ПРОФИЛЬ ИГРОКА</b>\n"
        f"├ ID: {user_id}\n"
        f"├ Имя: {user[1] or 'Без имени'}\n"
        f"├ Баланс: <code>${user[2]:,.2f}</code>\n"
        f"├ Депозит: <code>${user[3]:,.2f}</code>\n"
        f"├ Уровень: <b>{user[4]}</b>\n"
        f"├ Опыт: {user[5]}/{int(next_level_exp):,}\n"
        f"├ Налог: {user[6]*100}%\n"
        f"├ Всего заработано: <code>${user[10] if len(user) > 10 else 0:,.2f}</code>\n"
        f"├ Бизнесы: {business_count}\n"
        f"├ Имущество: {property_count}\n"
        f"├ Майнер: уровень {miner_level}\n"
        f"└ Хешрейт: {hashrate:.2f} TH/s\n\n"
        f"💵 <b>Ежедневный доход:</b>\n"
        f"└ <code>${calculate_daily_income(user_id):,.2f}</code>"
    )
    
    bot.send_message(message.chat.id, text, parse_mode='HTML')

@bot.message_handler(func=lambda message: message.text == '🏢 Бизнес')
def business_menu(message):
    user_id = message.from_user.id
    cursor.execute("SELECT level FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    user_level = result[0] if result else 1
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Создаем кнопки для бизнесов
    for i in range(1, 41):  # 40 бизнесов
        if i in BUSINESS_TYPES:
            business = BUSINESS_TYPES[i]
            if user_level >= business['min_level']:
                btn_text = f"{business['name']} - ${business['cost']:,}"
                callback = f"business_info_{i}"
                markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback))
    
    # Добавляем кнопки для управления бизнесами
    markup.add(
        types.InlineKeyboardButton("📊 Мои бизнесы", callback_data="my_businesses"),
        types.InlineKeyboardButton("💰 Собрать доход", callback_data="collect_all"),
        types.InlineKeyboardButton("🏪 Продать бизнес", callback_data="sell_business_menu"),
        types.InlineKeyboardButton("📈 Выставить акции", callback_data="list_shares_menu")
    )
    
    bot.send_message(message.chat.id, 
                    "🏢 <b>ВЫБОР БИЗНЕСА</b>\n\n"
                    "Доступные бизнесы (отсортированы по минимальному уровню):",
                    reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('business_info_'))
def business_info(call):
    try:
        business_id = int(call.data.split('_')[2])
        user_id = call.from_user.id
        
        business = BUSINESS_TYPES[business_id]
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(f"💰 Купить за ${business['cost']:,}", 
                                             callback_data=f"business_buy_{business_id}"))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_business"))
        
        text = (
            f"🏢 <b>{business['name']}</b>\n\n"
            f"📊 <i>Характеристики:</i>\n"
            f"├ Базовый доход: <code>${business['base_income']:,}/час</code>\n"
            f"├ Стоимость: <code>${business['cost']:,}</code>\n"
            f"├ Минимальный уровень: <b>{business['min_level']}</b>\n"
            f"└ Макс. уровень: <b>БЕСКОНЕЧНО</b>\n\n"
            f"💡 <i>Примечание:</i> Можно дать своё название бизнесу после покупки!"
        )
        
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, 
                             parse_mode='HTML', reply_markup=markup)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('business_buy_'))
def buy_business(call):
    try:
        business_id = int(call.data.split('_')[2])
        user_id = call.from_user.id
        
        cursor.execute("SELECT balance, level FROM users WHERE user_id = ?", (user_id,))
        user_data = cursor.fetchone()
        if not user_data:
            bot.answer_callback_query(call.id, "❌ Пользователь не найден!")
            return
            
        balance = user_data[0]
        user_level = user_data[1]
        
        business = BUSINESS_TYPES[business_id]
        
        if user_level < business['min_level']:
            bot.answer_callback_query(call.id, f"❌ Нужен уровень {business['min_level']}!")
            return
        
        if balance >= business['cost']:
            # Применяем налог
            tax = business['cost'] * get_tax_rate(user_id)
            final_cost = business['cost'] + tax
            
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", 
                          (final_cost, user_id))
            
            # Создаем бизнес без имени (пользователь сможет задать позже)
            cursor.execute("INSERT INTO businesses (user_id, business_type, level, business_name) VALUES (?, ?, 1, ?)",
                          (user_id, business_id, business['name']))
            conn.commit()
            
            new_business_id = cursor.lastrowid
            
            bot.answer_callback_query(call.id, 
                                     f"✅ Бизнес '{business['name']}' куплен!\n"
                                     f"Налог: ${tax:,.2f}")
            
            # Предлагаем дать имя бизнесу
            msg = bot.send_message(call.message.chat.id, 
                                  f"💡 Хотите дать своё название бизнесу?\n"
                                  f"Отправьте новое имя или 'нет' для пропуска:")
            
            bot.register_next_step_handler(msg, lambda m: name_business(m, new_business_id))
        else:
            bot.answer_callback_query(call.id, "❌ Недостаточно средств!")
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

def name_business(message, business_id):
    try:
        user_id = message.from_user.id
        new_name = message.text.strip()
        
        if new_name.lower() != 'нет' and len(new_name) > 0:
            cursor.execute("UPDATE businesses SET business_name = ? WHERE id = ? AND user_id = ?",
                          (new_name, business_id, user_id))
            conn.commit()
            bot.send_message(message.chat.id, f"✅ Бизнес переименован в '{new_name}'!")
        else:
            bot.send_message(message.chat.id, "✅ Бизнес сохранен с оригинальным названием.")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == 'my_businesses')
def my_businesses(call):
    try:
        user_id = call.from_user.id
        
        cursor.execute("""
            SELECT id, business_name, business_type, level, income, 
                   last_collect, shares_available, share_price
            FROM businesses 
            WHERE user_id = ?
        """, (user_id,))
        
        businesses = cursor.fetchall()
        
        if not businesses:
            bot.answer_callback_query(call.id, "❌ У вас нет бизнесов!")
            return
        
        text = "🏢 <b>ВАШИ БИЗНЕСЫ</b>\n\n"
        total_income = 0
        
        for biz in businesses:
            biz_id, biz_name, biz_type, level, income, last_collect, shares, share_price = biz
            if biz_type in BUSINESS_TYPES:
                business_info = BUSINESS_TYPES[biz_type]
                
                # Рассчитываем доход
                base_income = business_info['base_income'] * level
                property_bonus = get_property_bonus(user_id)
                event_multiplier = get_event_multiplier()
                total_income_biz = base_income * property_bonus * event_multiplier
                
                text += (
                    f"📊 <b>{biz_name or business_info['name']}</b>\n"
                    f"├ Тип: {business_info['name']}\n"
                    f"├ Уровень: {level}\n"
                    f"├ Доход/час: <code>${total_income_biz:,.2f}</code>\n"
                )
                
                if shares > 0:
                    text += f"├ Акций в продаже: {shares}\n"
                    text += f"└ Цена акции: <code>${share_price or 0:,.2f}</code>\n\n"
                else:
                    text += f"└ Акций в продаже: нет\n\n"
                
                total_income += total_income_biz
        
        text += f"💰 <b>Общий доход в час:</b> <code>${total_income:,.2f}</code>"
        
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("🔼 Улучшить бизнес", callback_data="upgrade_business_menu"),
            types.InlineKeyboardButton("💸 Собрать доход", callback_data="collect_all"),
            types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_business")
        )
        
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                             parse_mode='HTML', reply_markup=markup)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(func=lambda message: message.text == '⛏️ Майнер')
def miner_menu(message):
    user_id = message.from_user.id
    cursor.execute("SELECT * FROM miner WHERE user_id = ?", (user_id,))
    miner = cursor.fetchone()
    
    if not miner:
        cursor.execute("INSERT INTO miner (user_id) VALUES (?)", (user_id,))
        conn.commit()
        miner = (user_id, 1, 10.0, 0)
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔼 Улучшить майнер", callback_data="upgrade_miner"))
    markup.add(types.InlineKeyboardButton("💰 Собрать криптовалюту", callback_data="collect_miner"))
    markup.add(types.InlineKeyboardButton("📊 Статистика майнинга", callback_data="miner_stats"))
    
    text = (
        f"⛏️ <b>КРИПТО-МАЙНЕР</b>\n\n"
        f"📊 <i>Характеристики:</i>\n"
        f"├ Уровень: <b>{miner[1]}</b>\n"
        f"├ Хешрейт: <code>{miner[2]:,.2f} TH/s</code>\n"
        f"├ Доход в час: <code>${miner[2] * 10:,.2f}</code>\n"
        f"└ Доход в день: <code>${miner[2] * 10 * 24:,.2f}</code>\n\n"
        f"💡 <i>Особенности:</i>\n"
        f"• Неограниченная прокачка\n"
        f"• Каждый уровень ×1.5 к хешрейте\n"
        f"• Автоматический доход каждые 10 минут"
    )
    
    bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'upgrade_miner')
def upgrade_miner(call):
    try:
        user_id = call.from_user.id
        cursor.execute("SELECT level, hashrate FROM miner WHERE user_id = ?", (user_id,))
        miner = cursor.fetchone()
        
        if not miner:
            bot.answer_callback_query(call.id, "❌ Ошибка майнера!")
            return
        
        level = miner[0]
        upgrade_cost = 500 * (1.5 ** level)
        
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        balance = cursor.fetchone()[0]
        
        if balance >= upgrade_cost:
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?",
                          (upgrade_cost, user_id))
            cursor.execute("UPDATE miner SET level = level + 1, hashrate = hashrate * 1.5 WHERE user_id = ?",
                          (user_id,))
            conn.commit()
            
            bot.answer_callback_query(call.id, f"✅ Майнер улучшен до уровня {level + 1}!")
            
            # Обновляем сообщение
            bot.delete_message(call.message.chat.id, call.message.message_id)
            miner_menu(call.message)
        else:
            bot.answer_callback_query(call.id, f"❌ Нужно <code>${upgrade_cost:,.2f}</code>!")
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(func=lambda message: message.text == '🎰 Казино')
def casino_menu(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    games = [
        ("🎲 Чет-Нечет", "casino_evenodd"),
        ("🔢 Больше/Меньше 5", "casino_highlow"),
        ("🎯 Рулетка (1-36)", "casino_roulette"),
        ("🎲 Кости (2-12)", "casino_dice")
    ]
    
    for game_name, callback in games:
        markup.add(types.InlineKeyboardButton(game_name, callback_data=callback))
    
    markup.add(types.InlineKeyboardButton("📊 История игр", callback_data="casino_history"))
    
    bot.send_message(message.chat.id, 
                    "🎰 <b>КАЗИНО</b>\n\n"
                    "Выберите игру:\n"
                    "• <b>Чет-Нечет</b> - 1.8x\n"
                    "• <b>Больше/Меньше 5</b> - 1.9x\n"
                    "• <b>Рулетка</b> - 36x\n"
                    "• <b>Кости</b> - 6x\n\n"
                    "💰 <i>Ставки неограниченны!</i>",
                    reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'casino_evenodd')
def casino_evenodd(call):
    msg = bot.send_message(call.message.chat.id, 
                          "🎲 <b>ЧЕТ-НЕЧЕТ</b>\n\n"
                          "Введите ставку и вариант через пробел:\n"
                          "• <code>100 чет</code>\n"
                          "• <code>500 нечет</code>\n\n"
                          "Выигрыш: 1.8x",
                          parse_mode='HTML')
    bot.register_next_step_handler(msg, process_evenodd)

def process_evenodd(message):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError
        
        bet = float(parts[0])
        choice = parts[1].lower()
        
        if choice not in ['чет', 'нечет']:
            raise ValueError
        
        user_id = message.from_user.id
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        balance_result = cursor.fetchone()
        balance = balance_result[0] if balance_result else 0
        
        if bet <= 0:
            bot.send_message(message.chat.id, "❌ Ставка должна быть больше 0!")
            return
        
        if bet > balance:
            bot.send_message(message.chat.id, f"❌ Недостаточно средств! Ваш баланс: <code>${balance:,.2f}</code>")
            return
        
        # Проверяем КД
        if not bot_instance.check_cooldown(user_id, 'casino'):
            bot.send_message(message.chat.id, "⏳ Подождите перед следующей игрой!")
            return
        
        bot_instance.set_cooldown(user_id, 'casino', 5)  # 5 секунд КД
        
        number = random.randint(1, 6)
        is_even = number % 2 == 0
        win_condition = (choice == 'чет' and is_even) or (choice == 'нечет' and not is_even)
        
        if win_condition:
            winnings = bet * 1.8
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                          (winnings - bet, user_id))
            
            # Записываем в историю
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'evenodd', bet, winnings, 1))
            except:
                pass  # Если таблицы нет, пропускаем
            
            result = (
                f"✅ <b>ВЫИГРЫШ!</b>\n"
                f"Выпало: <b>{number}</b> ({'чет' if is_even else 'нечет'})\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Выигрыш: <code>${winnings:,.2f}</code>\n"
                f"Прибыль: <code>${winnings - bet:,.2f}</code>"
            )
        else:
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?",
                          (bet, user_id))
            
            # Записываем в историю
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'evenodd', bet, 0, 0))
            except:
                pass
            
            result = (
                f"❌ <b>ПРОИГРЫШ</b>\n"
                f"Выпало: <b>{number}</b> ({'чет' if is_even else 'нечет'})\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Потеряно: <code>${bet:,.2f}</code>"
            )
        
        conn.commit()
        bot.send_message(message.chat.id, result, parse_mode='HTML')
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка формата! Используйте: <code>сумма чет/нечет</code>")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == 'casino_highlow')
def casino_highlow(call):
    msg = bot.send_message(call.message.chat.id,
                          "🔢 <b>БОЛЬШЕ/МЕНЬШЕ 5</b>\n\n"
                          "Введите ставку и вариант через пробел:\n"
                          "• <code>100 больше</code> (выигрыш если 6)\n"
                          "• <code>100 меньше</code> (выигрыш если 1-4)\n\n"
                          "Выигрыш: 1.9x (проигрыш если выпадет 5)",
                          parse_mode='HTML')
    bot.register_next_step_handler(msg, process_highlow)

def process_highlow(message):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError
        
        bet = float(parts[0])
        choice = parts[1].lower()
        
        if choice not in ['больше', 'меньше']:
            raise ValueError
        
        user_id = message.from_user.id
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        balance_result = cursor.fetchone()
        balance = balance_result[0] if balance_result else 0
        
        if bet <= 0:
            bot.send_message(message.chat.id, "❌ Ставка должна быть больше 0!")
            return
        
        if bet > balance:
            bot.send_message(message.chat.id, f"❌ Недостаточно средств! Ваш баланс: <code>${balance:,.2f}</code>")
            return
        
        # Проверяем КД
        if not bot_instance.check_cooldown(user_id, 'casino'):
            bot.send_message(message.chat.id, "⏳ Подождите перед следующей игрой!")
            return
        
        bot_instance.set_cooldown(user_id, 'casino', 5)
        
        number = random.randint(1, 6)
        
        if number == 5:
            # Проигрыш
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (bet, user_id))
            
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'highlow', bet, 0, 0))
            except:
                pass
            
            result = (
                f"❌ <b>ПРОИГРЫШ</b>\n"
                f"Выпало: <b>5</b> (проигрышная цифра!)\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Потеряно: <code>${bet:,.2f}</code>"
            )
        elif (choice == 'больше' and number == 6) or (choice == 'меньше' and number < 5):
            # Выигрыш
            winnings = bet * 1.9
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                          (winnings - bet, user_id))
            
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'highlow', bet, winnings, 1))
            except:
                pass
            
            result = (
                f"✅ <b>ВЫИГРЫШ!</b>\n"
                f"Выпало: <b>{number}</b>\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Выигрыш: <code>${winnings:,.2f}</code>\n"
                f"Прибыль: <code>${winnings - bet:,.2f}</code>"
            )
        else:
            # Проигрыш
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (bet, user_id))
            
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'highlow', bet, 0, 0))
            except:
                pass
            
            result = (
                f"❌ <b>ПРОИГРЫШ</b>\n"
                f"Выпало: <b>{number}</b>\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Потеряно: <code>${bet:,.2f}</code>"
            )
        
        conn.commit()
        bot.send_message(message.chat.id, result, parse_mode='HTML')
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка формата! Используйте: <code>сумма больше/меньше</code>")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == 'casino_roulette')
def casino_roulette(call):
    msg = bot.send_message(call.message.chat.id,
                          "🎯 <b>РУЛЕТКА (1-36)</b>\n\n"
                          "Введите ставку и число от 1 до 36:\n"
                          "• <code>100 17</code>\n"
                          "• <code>500 7</code>\n\n"
                          "Выигрыш: 36x",
                          parse_mode='HTML')
    bot.register_next_step_handler(msg, process_roulette)

def process_roulette(message):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError
        
        bet = float(parts[0])
        number_choice = int(parts[1])
        
        if number_choice < 1 or number_choice > 36:
            raise ValueError
        
        user_id = message.from_user.id
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        balance_result = cursor.fetchone()
        balance = balance_result[0] if balance_result else 0
        
        if bet <= 0:
            bot.send_message(message.chat.id, "❌ Ставка должна быть больше 0!")
            return
        
        if bet > balance:
            bot.send_message(message.chat.id, f"❌ Недостаточно средств! Ваш баланс: <code>${balance:,.2f}</code>")
            return
        
        # Проверяем КД
        if not bot_instance.check_cooldown(user_id, 'casino'):
            bot.send_message(message.chat.id, "⏳ Подождите перед следующей игрой!")
            return
        
        bot_instance.set_cooldown(user_id, 'casino', 5)
        
        number = random.randint(1, 36)
        
        if number == number_choice:
            winnings = bet * 36
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                          (winnings - bet, user_id))
            
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'roulette', bet, winnings, 1))
            except:
                pass
            
            result = (
                f"🎯 <b>ДЖЕКПОТ!</b>\n"
                f"Выпало: <b>{number}</b>\n"
                f"Ваша ставка: <b>{number_choice}</b>\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Выигрыш: <code>${winnings:,.2f}</code>\n"
                f"Прибыль: <code>${winnings - bet:,.2f}</code>"
            )
        else:
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (bet, user_id))
            
            try:
                cursor.execute("INSERT INTO casino_history (user_id, game_type, bet, result, win) VALUES (?, ?, ?, ?, ?)",
                              (user_id, 'roulette', bet, 0, 0))
            except:
                pass
            
            result = (
                f"❌ <b>ПРОИГРЫШ</b>\n"
                f"Выпало: <b>{number}</b>\n"
                f"Ваша ставка: <b>{number_choice}</b>\n"
                f"Ставка: <code>${bet:,.2f}</code>\n"
                f"Потеряно: <code>${bet:,.2f}</code>"
            )
        
        conn.commit()
        bot.send_message(message.chat.id, result, parse_mode='HTML')
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка формата! Используйте: <code>сумма число(1-36)</code>")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(func=lambda message: message.text == '💼 Работа')
def work_menu(message):
    user_id = message.from_user.id
    
    # Проверяем КД работы из базы данных
    cursor.execute("SELECT work_cooldown, level FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    
    if not result:
        bot.send_message(message.chat.id, "❌ Пользователь не найден!")
        return
    
    work_cooldown, user_level = result
    current_time = int(time.time())
    
    if work_cooldown and work_cooldown > current_time:
        remaining = work_cooldown - current_time
        minutes = remaining // 60
        seconds = remaining % 60
        
        bot.send_message(message.chat.id,
                        f"⏳ <b>Работа пока недоступна!</b>\n"
                        f"Осталось ждать: {minutes} мин {seconds} сек")
        return
    
    # Получаем доступные работы
    available_jobs = bot_instance.get_available_jobs(user_level)
    
    if not available_jobs:
        bot.send_message(message.chat.id, "❌ Нет доступных работ! Повысьте уровень.")
        return
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    for job_id, job in available_jobs.items():
        btn_text = f"{job['name']} - ${job['income']}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"work_{job_id}"))
    
    markup.add(types.InlineKeyboardButton("📊 История работ", callback_data="work_history"))
    
    bot.send_message(message.chat.id,
                    "💼 <b>ДОСТУПНЫЕ РАБОТЫ</b>\n\n"
                    f"Ваш уровень: <b>{user_level}</b>\n"
                    "Выберите работу (КД 5 минут):",
                    reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('work_'))
def do_work(call):
    if call.data == 'work_history':
        show_work_history(call)
        return
    
    try:
        job_id = int(call.data.split('_')[1])
        user_id = call.from_user.id
        
        # Проверяем доступность работы
        cursor.execute("SELECT level, work_cooldown FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        
        if not result:
            bot.answer_callback_query(call.id, "❌ Пользователь не найден!")
            return
        
        user_level, work_cooldown = result
        
        if job_id not in JOBS or user_level < JOBS[job_id]['min_level']:
            bot.answer_callback_query(call.id, "❌ Эта работа вам недоступна!")
            return
        
        job = JOBS[job_id]
        
        # Проверяем КД
        current_time = int(time.time())
        
        if work_cooldown and work_cooldown > current_time:
            remaining = work_cooldown - current_time
            bot.answer_callback_query(call.id, f"⏳ Ждите {remaining} секунд!")
            return
        
        # Начисляем зарплату
        event_multiplier = get_event_multiplier()
        final_income = job['income'] * event_multiplier
        
        # Вычитаем налог
        tax_rate = get_tax_rate(user_id)
        tax = final_income * tax_rate
        net_income = final_income - tax
        
        # Обновляем данные
        cursor.execute("""
            UPDATE users 
            SET balance = balance + ?, 
                total_earned = total_earned + ?,
                work_cooldown = ? 
            WHERE user_id = ?
        """, (net_income, net_income, current_time + 300, user_id))
        
        # Добавляем опыт
        exp_gain = job['income'] // 10
        cursor.execute("UPDATE users SET experience = experience + ? WHERE user_id = ?",
                      (exp_gain, user_id))
        
        # Записываем в историю
        try:
            cursor.execute("INSERT INTO work_history (user_id, job_type, earnings) VALUES (?, ?, ?)",
                          (user_id, job_id, net_income))
        except:
            pass  # Если таблицы нет, пропускаем
        
        conn.commit()
        
        # Проверяем повышение уровня
        check_level_up(user_id)
        
        text = (
            f"💼 <b>РАБОТА ВЫПОЛНЕНА!</b>\n\n"
            f"Профессия: <b>{job['name']}</b>\n"
            f"Заработано: <code>${final_income:,.2f}</code>\n"
            f"Налог ({tax_rate*100}%): <code>-${tax:,.2f}</code>\n"
            f"Чистый доход: <code>${net_income:,.2f}</code>\n"
            f"Опыт: +{exp_gain}\n"
            f"Следующая работа через: <b>5 минут</b>"
        )
        
        if event_multiplier != 1.0:
            text += f"\n\n📊 <i>Модификатор события: {event_multiplier}x</i>"
        
        bot.send_message(call.message.chat.id, text, parse_mode='HTML')
        
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

def show_work_history(call):
    try:
        user_id = call.from_user.id
        
        cursor.execute("""
            SELECT job_type, earnings, work_time 
            FROM work_history 
            WHERE user_id = ? 
            ORDER BY work_time DESC 
            LIMIT 10
        """, (user_id,))
        
        history = cursor.fetchall()
        
        if not history:
            bot.answer_callback_query(call.id, "📭 История работ пуста!")
            return
        
        text = "📊 <b>ИСТОРИЯ РАБОТ</b>\n\n"
        total = 0
        
        for job_type, earnings, work_time in history:
            job_name = JOBS[job_type]['name'] if job_type in JOBS else "Неизвестно"
            time_str = str(work_time)[:16] if work_time else "Неизвестно"
            text += f"• {job_name}: <code>${earnings:,.2f}</code> ({time_str})\n"
            total += earnings
        
        text += f"\n💰 <b>Всего заработано:</b> <code>${total:,.2f}</code>"
        
        bot.send_message(call.message.chat.id, text, parse_mode='HTML')
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(func=lambda message: message.text == '🏘️ Имущество')
def property_menu(message):
    user_id = message.from_user.id
    
    # Получаем имущество пользователя
    cursor.execute("""
        SELECT property_type, COUNT(*) as count 
        FROM properties 
        WHERE user_id = ? 
        GROUP BY property_type
    """, (user_id,))
    
    user_properties = cursor.fetchall()
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Создаем кнопки для имущества (показываем первые 10)
    for i in range(1, 11):
        if i in PROPERTIES:
            prop = PROPERTIES[i]
            owned = 0
            
            # Проверяем, есть ли у пользователя это имущество
            for prop_type, count in user_properties:
                if prop_type == i:
                    owned = count
                    break
            
            btn_text = f"{prop['name']} - ${prop['cost']:,}"
            if owned > 0:
                btn_text += f" ({owned} шт)"
            
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"property_info_{i}"))
    
    markup.add(
        types.InlineKeyboardButton("➡️ Следующие 10", callback_data="property_page_2"),
        types.InlineKeyboardButton("📊 Моё имущество", callback_data="my_properties"),
        types.InlineKeyboardButton("💎 Бонусы", callback_data="property_bonuses")
    )
    
    text = (
        "🏘️ <b>ИМУЩЕСТВО</b>\n\n"
        "💡 <i>Особенности:</i>\n"
        "• Увеличивает доход от бизнеса\n"
        "• Дает общие бонусы\n"
        "• Можно владеть несколькими одинаковыми объектами\n\n"
        "Выберите имущество для покупки:"
    )
    
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('property_info_'))
def property_info(call):
    try:
        property_id = int(call.data.split('_')[2])
        user_id = call.from_user.id
        
        if property_id not in PROPERTIES:
            bot.answer_callback_query(call.id, "❌ Имущество не найдено!")
            return
        
        prop = PROPERTIES[property_id]
        
        # Проверяем, сколько уже есть
        cursor.execute("SELECT COUNT(*) FROM properties WHERE user_id = ? AND property_type = ?",
                      (user_id, property_id))
        result = cursor.fetchone()
        owned_count = result[0] if result else 0
        
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton(f"💰 Купить за ${prop['cost']:,}", 
                                             callback_data=f"property_buy_{property_id}"))
        markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_property"))
        
        text = (
            f"🏘️ <b>{prop['name']}</b>\n\n"
            f"📊 <i>Характеристики:</i>\n"
            f"├ Общий бонус: +{(prop['bonus'] - 1) * 100}%\n"
            f"├ Бонус к бизнесу: +{(prop['business_bonus'] - 1) * 100}%\n"
            f"├ Стоимость: <code>${prop['cost']:,}</code>\n"
            f"└ У вас есть: <b>{owned_count} шт</b>\n\n"
            f"💡 <i>Примечание:</i> Эффекты имущества складываются!"
        )
        
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                             parse_mode='HTML', reply_markup=markup)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('property_buy_'))
def buy_property(call):
    try:
        property_id = int(call.data.split('_')[2])
        user_id = call.from_user.id
        
        if property_id not in PROPERTIES:
            bot.answer_callback_query(call.id, "❌ Имущество не найдено!")
            return
        
        prop = PROPERTIES[property_id]
        
        cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        result = cursor.fetchone()
        balance = result[0] if result else 0
        
        if balance >= prop['cost']:
            # Применяем налог
            tax = prop['cost'] * get_tax_rate(user_id)
            final_cost = prop['cost'] + tax
            
            cursor.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", 
                          (final_cost, user_id))
            
            cursor.execute("INSERT INTO properties (user_id, property_type) VALUES (?, ?)",
                          (user_id, property_id))
            conn.commit()
            
            bot.answer_callback_query(call.id, 
                                     f"✅ Имущество '{prop['name']}' куплено!\n"
                                     f"Налог: <code>${tax:,.2f}</code>")
            
            # Обновляем сообщение
            property_info(call)
        else:
            bot.answer_callback_query(call.id, "❌ Недостаточно средств!")
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ Ошибка: {str(e)}")

@bot.message_handler(func=lambda message: message.text == '📊 Статистика')
def statistics(message):
    user_id = message.from_user.id
    
    # Глобальная статистика
    cursor.execute("SELECT COUNT(*) FROM users")
    total_players_result = cursor.fetchone()
    total_players = total_players_result[0] if total_players_result else 0
    
    cursor.execute("SELECT SUM(balance) FROM users")
    total_money_result = cursor.fetchone()
    total_money = total_money_result[0] if total_money_result else 0
    
    cursor.execute("SELECT COUNT(*) FROM businesses")
    total_businesses_result = cursor.fetchone()
    total_businesses = total_businesses_result[0] if total_businesses_result else 0
    
    cursor.execute("SELECT COUNT(*) FROM properties")
    total_properties_result = cursor.fetchone()
    total_properties = total_properties_result[0] if total_properties_result else 0
    
    # Активные события
    active_events_text = ""
    for event_name, event_data in bot_instance.active_events.items():
        time_left = (event_data['ends_at'] - datetime.now()).seconds
        minutes = time_left // 60
        active_events_text += f"\n• {event_name}: {event_data['multiplier']}x ({minutes} мин)"
    
    if not active_events_text:
        active_events_text = "\n• Нет активных событий"
    
    # Топ игроков
    cursor.execute("SELECT username, balance, level FROM users ORDER BY balance DESC LIMIT 10")
    top_players = cursor.fetchall()
    
    text = (
        f"📊 <b>ГЛОБАЛЬНАЯ СТАТИСТИКА</b>\n\n"
        f"👥 <i>Игроки:</i>\n"
        f"├ Всего игроков: <b>{total_players}</b>\n"
        f"├ Всего денег: <code>${total_money:,.2f}</code>\n"
        f"├ Всего бизнесов: <b>{total_businesses}</b>\n"
        f"└ Всего имущества: <b>{total_properties}</b>\n\n"
        f"🎲 <i>Активные события:</i>{active_events_text}\n\n"
        f"🏆 <b>ТОП-10 ИГРОКОВ:</b>\n"
    )
    
    for i, (username, balance, level) in enumerate(top_players, 1):
        name = username or f"Игрок #{i}"
        text += f"{i}. {name} - <code>${balance:,.2f}</code> (ур. {level})\n"
    
    # Личная статистика
    cursor.execute("SELECT COUNT(*), SUM(earnings) FROM work_history WHERE user_id = ?", (user_id,))
    work_stats = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(DISTINCT business_type) FROM businesses WHERE user_id = ?", (user_id,))
    business_types = cursor.fetchone()
    
    text += f"\n👤 <b>ВАША СТАТИСТИКА:</b>\n"
    text += f"• Профессий освоено: {work_stats[0] or 0}\n"
    text += f"• Заработано работой: <code>${work_stats[1] or 0:,.2f}</code>\n"
    text += f"• Видов бизнеса: {business_types[0] or 0}"
    
    bot.send_message(message.chat.id, text, parse_mode='HTML')

@bot.message_handler(func=lambda message: message.text == '📈 Биржа')
def stock_market(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    markup.add(
        types.InlineKeyboardButton("📊 Акции в продаже", callback_data="stocks_for_sale"),
        types.InlineKeyboardButton("🏢 Мои акции", callback_data="my_stocks"),
        types.InlineKeyboardButton("💰 Выставить акции", callback_data="list_stocks"),
        types.InlineKeyboardButton("💸 Купить акции", callback_data="buy_stocks_menu")
    )
    
    text = (
        "📈 <b>БИРЖА АКЦИЙ</b>\n\n"
        "💡 <i>Как это работает:</i>\n"
        "• Владельцы бизнесов могут выставить акции на продажу\n"
        "• Покупатели получают % от дохода бизнеса\n"
        "• Можно продавать свои акции другим игрокам\n"
        "• Цена акций определяется владельцем\n\n"
        "📊 <b>Доходность:</b> Зависит от прибыльности бизнеса"
    )
    
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.message_handler(func=lambda message: message.text == '👑 Админ')
def admin_panel(message):
    user_id = message.from_user.id
    
    if not bot_instance.is_admin(user_id):
        bot.send_message(message.chat.id, "❌ Доступ запрещен!")
        return
    
    admin_level = bot_instance.get_admin_level(user_id)
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Базовые функции для всех админов
    buttons = [
        ("📊 Статистика", "admin_stats"),
        ("👥 Пользователи", "admin_users"),
        ("🎲 Ивенты", "admin_events"),
        ("💰 Экономика", "admin_economy")
    ]
    
    for text, callback in buttons:
        markup.add(types.InlineKeyboardButton(text, callback_data=callback))
    
    # Расширенные функции для админов высокого уровня
    if admin_level >= 5:
        markup.add(
            types.InlineKeyboardButton("⚙️ Настройки", callback_data="admin_settings"),
            types.InlineKeyboardButton("🔧 Тех. операции", callback_data="admin_tech")
        )
    
    # Функции только для главного админа
    if admin_level >= 10:
        markup.add(
            types.InlineKeyboardButton("👑 Управление админами", callback_data="admin_manage_admins"),
            types.InlineKeyboardButton("⚠️ Экстренные меры", callback_data="admin_emergency")
        )
    
    text = (
        f"👑 <b>АДМИН-ПАНЕЛЬ</b>\n\n"
        f"Ваш уровень: <b>{admin_level}</b>\n"
        f"Доступные функции:"
    )
    
    bot.send_message(message.chat.id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_stats')
def admin_stats(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    # Расширенная статистика
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users_result = cursor.fetchone()
    total_users = total_users_result[0] if total_users_result else 0
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE vip_status = 1")
    vip_users_result = cursor.fetchone()
    vip_users = vip_users_result[0] if vip_users_result else 0
    
    cursor.execute("SELECT SUM(balance) FROM users")
    total_balance_result = cursor.fetchone()
    total_balance = total_balance_result[0] if total_balance_result else 0
    
    cursor.execute("SELECT SUM(total_earned) FROM users")
    total_earned_result = cursor.fetchone()
    total_earned = total_earned_result[0] if total_earned_result else 0
    
    cursor.execute("SELECT COUNT(*) FROM businesses")
    total_businesses_result = cursor.fetchone()
    total_businesses = total_businesses_result[0] if total_businesses_result else 0
    
    text = (
        f"📊 <b>АДМИН СТАТИСТИКА</b>\n\n"
        f"👥 <i>Пользователи:</i>\n"
        f"├ Всего: {total_users}\n"
        f"├ VIP: {vip_users}\n"
        f"├ Обычных: {total_users - vip_users}\n"
        f"├ Общий баланс: <code>${total_balance:,.2f}</code>\n"
        f"└ Всего заработано: <code>${total_earned:,.2f}</code>\n\n"
        f"🏢 <i>Бизнесы:</i>\n"
        f"├ Всего: {total_businesses}\n"
        f"└ Активных событий: {len(bot_instance.active_events)}\n\n"
        f"🕒 <i>Время работы:</i> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📋 Экспорт данных", callback_data="admin_export"))
    markup.add(types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_admin"))
    
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                         parse_mode='HTML', reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_users')
def admin_users_menu(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    markup.add(
        types.InlineKeyboardButton("🔍 Найти пользователя", callback_data="admin_find_user"),
        types.InlineKeyboardButton("📊 Топ игроков", callback_data="admin_top_users"),
        types.InlineKeyboardButton("💰 Выдать деньги", callback_data="admin_give_money"),
        types.InlineKeyboardButton("📉 Забрать деньги", callback_data="admin_take_money"),
        types.InlineKeyboardButton("📈 Изменить уровень", callback_data="admin_set_level"),
        types.InlineKeyboardButton("🎫 VIP статус", callback_data="admin_vip")
    )
    
    bot.edit_message_text("👥 <b>УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ</b>",
                         call.message.chat.id, call.message.message_id,
                         reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_give_money')
def admin_give_money_start(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    msg = bot.send_message(call.message.chat.id,
                          "💰 <b>ВЫДАЧА ДЕНЕГ</b>\n\n"
                          "Введите ID пользователя и сумму через пробел:\n"
                          "<code>123456789 1000</code>\n\n"
                          "Или 'всем сумма' для выдачи всем:\n"
                          "<code>всем 500</code>")
    
    bot.register_next_step_handler(msg, process_give_money)

def process_give_money(message):
    try:
        admin_id = message.from_user.id
        if not bot_instance.is_admin(admin_id):
            return
        
        parts = message.text.split()
        
        if len(parts) != 2:
            raise ValueError
        
        target = parts[0]
        amount = float(parts[1])
        
        if amount <= 0:
            bot.send_message(message.chat.id, "❌ Сумма должна быть больше 0!")
            return
        
        if target == 'всем':
            # Выдаем всем пользователям
            cursor.execute("UPDATE users SET balance = balance + ?", (amount,))
            conn.commit()
            
            bot.send_message(message.chat.id,
                            f"✅ <b>Деньги выданы всем игрокам!</b>\n"
                            f"Сумма: <code>${amount:,.2f}</code> на человека")
        else:
            # Выдаем конкретному пользователю
            user_id = int(target)
            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", 
                          (amount, user_id))
            conn.commit()
            
            # Получаем имя пользователя
            cursor.execute("SELECT username FROM users WHERE user_id = ?", (user_id,))
            username = cursor.fetchone()
            name = username[0] if username else f"ID {user_id}"
            
            bot.send_message(message.chat.id,
                            f"✅ <b>Деньги выданы!</b>\n"
                            f"Получатель: {name}\n"
                            f"Сумма: <code>${amount:,.2f}</code>")
            
    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка формата! Используйте: <code>ID сумма</code>")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == 'admin_events')
def admin_events_menu(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Кнопки для управления ивентами
    for event_id, event in EVENTS.items():
        btn_text = f"{event['name']}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"admin_start_event_{event_id}"))
    
    markup.add(
        types.InlineKeyboardButton("📋 Активные ивенты", callback_data="admin_active_events"),
        types.InlineKeyboardButton("🚫 Остановить все", callback_data="admin_stop_all_events"),
        types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_admin")
    )
    
    bot.edit_message_text("🎲 <b>УПРАВЛЕНИЕ ИВЕНТАМИ</b>\n\nВыберите ивент для запуска:",
                         call.message.chat.id, call.message.message_id,
                         reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('admin_start_event_'))
def admin_start_event(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    event_id = call.data.split('_')[3]
    event = EVENTS[event_id]
    
    # Проверяем, не активен ли уже ивент
    if event_id in bot_instance.active_events:
        bot.answer_callback_query(call.id, "❌ Этот ивент уже активен!")
        return
    
    # Запускаем ивент
    event_end = datetime.now() + timedelta(seconds=event['duration'])
    cursor.execute("INSERT INTO events (event_type, multiplier, active, started_at, ends_at, created_by) VALUES (?, ?, 1, ?, ?, ?)",
                  (event['name'], event['multiplier'], datetime.now(), event_end, call.from_user.id))
    conn.commit()
    
    bot_instance.active_events[event_id] = {
        'multiplier': event['multiplier'],
        'ends_at': event_end
    }
    
    # Оповещаем всех пользователей
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    
    notification_text = (
        f"📢 <b>НОВЫЙ ИВЕНТ: {event['name']}!</b>\n\n"
        f"Модификатор доходов: <b>{event['multiplier']}x</b>\n"
        f"Длительность: <b>{event['duration']//60} минут</b>\n\n"
        f"💡 Влияет на все виды доходов!"
    )
    
    for user in users:
        try:
            bot.send_message(user[0], notification_text)
        except:
            pass  # Пропускаем ошибки отправки
    
    bot.answer_callback_query(call.id, f"✅ Ивент '{event['name']}' запущен!")

@bot.callback_query_handler(func=lambda call: call.data == 'admin_manage_admins')
def admin_manage_admins(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    admin_level = bot_instance.get_admin_level(call.from_user.id)
    
    if admin_level < 10:
        bot.answer_callback_query(call.id, "❌ Недостаточно прав!")
        return
    
    markup = types.InlineKeyboardMarkup()
    
    # Показываем список админов
    cursor.execute("SELECT a.user_id, u.username, a.admin_level FROM admins a LEFT JOIN users u ON a.user_id = u.user_id")
    admins = cursor.fetchall()
    
    text = "👑 <b>СПИСОК АДМИНОВ</b>\n\n"
    
    for user_id, username, level in admins:
        name = username or f"ID {user_id}"
        text += f"• {name} - уровень {level}\n"
    
    markup.add(
        types.InlineKeyboardButton("➕ Добавить админа", callback_data="admin_add_admin"),
        types.InlineKeyboardButton("➖ Удалить админа", callback_data="admin_remove_admin"),
        types.InlineKeyboardButton("📊 Изменить уровень", callback_data="admin_change_admin_level"),
        types.InlineKeyboardButton("🔙 Назад", callback_data="back_to_admin")
    )
    
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                         reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_add_admin')
def admin_add_admin_start(call):
    if not bot_instance.is_admin(call.from_user.id):
        return
    
    admin_level = bot_instance.get_admin_level(call.from_user.id)
    
    if admin_level < 10:
        bot.answer_callback_query(call.id, "❌ Недостаточно прав!")
        return
    
    msg = bot.send_message(call.message.chat.id,
                          "👑 <b>ДОБАВЛЕНИЕ АДМИНА</b>\n\n"
                          "Введите ID пользователя и уровень через пробел:\n"
                          "<code>123456789 3</code>\n\n"
                          "<i>Уровни админов:</i>\n"
                          "1 - Модератор (базовые функции)\n"
                          "5 - Администратор (расширенные функции)\n"
                          "10 - Главный администратор (все функции)")
    
    bot.register_next_step_handler(msg, process_add_admin)

def process_add_admin(message):
    try:
        admin_id = message.from_user.id
        if not bot_instance.is_admin(admin_id):
            return
        
        if bot_instance.get_admin_level(admin_id) < 10:
            bot.send_message(message.chat.id, "❌ Недостаточно прав!")
            return
        
        parts = message.text.split()
        
        if len(parts) != 2:
            raise ValueError
        
        new_admin_id = int(parts[0])
        admin_level = int(parts[1])
        
        if admin_level < 1 or admin_level > 10:
            bot.send_message(message.chat.id, "❌ Уровень должен быть от 1 до 10!")
            return
        
        # Проверяем, есть ли уже такой админ
        cursor.execute("SELECT 1 FROM admins WHERE user_id = ?", (new_admin_id,))
        if cursor.fetchone():
            bot.send_message(message.chat.id, "❌ Этот пользователь уже админ!")
            return
        
        # Добавляем нового админа
        cursor.execute("INSERT INTO admins (user_id, admin_level) VALUES (?, ?)", 
                      (new_admin_id, admin_level))
        conn.commit()
        
        bot_instance.admins[new_admin_id] = admin_level
        
        # Получаем имя пользователя
        cursor.execute("SELECT username FROM users WHERE user_id = ?", (new_admin_id,))
        username = cursor.fetchone()
        name = username[0] if username else f"ID {new_admin_id}"
        
        bot.send_message(message.chat.id,
                        f"✅ <b>Админ добавлен!</b>\n"
                        f"Пользователь: {name}\n"
                        f"Уровень админа: {admin_level}")
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ Ошибка формата! Используйте: <code>ID уровень</code>")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {str(e)}")

@bot.callback_query_handler(func=lambda call: call.data == 'back_to_admin')
def back_to_admin(call):
    admin_panel(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'back_to_business')
def back_to_business(call):
    business_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'back_to_property')
def back_to_property(call):
    property_menu(call.message)

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
def calculate_daily_income(user_id):
    total = 0
    
    # Доход от бизнесов
    cursor.execute("SELECT business_type, level FROM businesses WHERE user_id = ?", (user_id,))
    businesses = cursor.fetchall()
    
    for business_type, level in businesses:
        if business_type in BUSINESS_TYPES:
            base_income = BUSINESS_TYPES[business_type]['base_income']
            property_bonus = get_property_bonus(user_id)
            total += base_income * level * property_bonus * 24
    
    # Доход от майнера
    cursor.execute("SELECT hashrate FROM miner WHERE user_id = ?", (user_id,))
    hashrate_data = cursor.fetchone()
    if hashrate_data:
        hashrate = hashrate_data[0]
        total += hashrate * 10 * 24
    
    # Применяем модификаторы событий
    event_multiplier = get_event_multiplier()
    total *= event_multiplier
    
    return total

def get_tax_rate(user_id):
    cursor.execute("SELECT tax_rate FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    return result[0] if result else 0.05

def get_event_multiplier():
    multiplier = 1.0
    for event in bot_instance.active_events.values():
        multiplier *= event['multiplier']
    return multiplier

def get_property_bonus(user_id):
    bonus = 1.0
    cursor.execute("SELECT property_type FROM properties WHERE user_id = ?", (user_id,))
    properties = cursor.fetchall()
    
    for prop in properties:
        prop_type = prop[0]
        if prop_type in PROPERTIES:
            bonus *= PROPERTIES[prop_type]['business_bonus']
    
    return bonus

def check_level_up(user_id):
    cursor.execute("SELECT level, experience FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    
    if not result:
        return
    
    level, experience = result
    next_level_exp = 1000 * (level ** 1.5)
    
    if experience >= next_level_exp:
        new_level = level + 1
        cursor.execute("UPDATE users SET level = ?, experience = experience - ? WHERE user_id = ?",
                      (new_level, next_level_exp, user_id))
        conn.commit()
        
        try:
            bot.send_message(user_id,
                            f"🎉 <b>ПОВЫШЕНИЕ УРОВНЯ!</b>\n\n"
                            f"Новый уровень: <b>{new_level}</b>\n"
                            f"Открыты новые возможности!\n\n"
                            f"💡 <i>Теперь доступны:</i>\n"
                            f"• Новые виды бизнеса\n"
                            f"• Высокооплачиваемые работы\n"
                            f"• Улучшенные предметы")
        except:
            pass  # Если не удалось отправить сообщение

# ========== ФОНОВЫЕ ЗАДАЧИ ==========
def auto_collect_income():
    while True:
        try:
            # Собираем доход со всех бизнесов
            cursor.execute("""
                SELECT b.id, b.user_id, b.business_type, b.level, b.last_collect
                FROM businesses b
            """)
            
            businesses = cursor.fetchall()
            
            current_time = int(time.time())
            
            for biz in businesses:
                biz_id, user_id, biz_type, level, last_collect = biz
                if current_time - last_collect >= 600:  # 10 минут
                    if biz_type in BUSINESS_TYPES:
                        base_income = BUSINESS_TYPES[biz_type]['base_income']
                        property_bonus = get_property_bonus(user_id)
                        event_multiplier = get_event_multiplier()
                        
                        income = base_income * level * property_bonus * event_multiplier * (1/6)  # 10 минут = 1/6 часа
                        
                        # Проверяем наличие колонки total_earned
                        try:
                            cursor.execute("""
                                UPDATE users 
                                SET balance = balance + ?, 
                                    total_earned = total_earned + ? 
                                WHERE user_id = ?
                            """, (income, income, user_id))
                        except:
                            # Если колонки нет, просто обновляем баланс
                            cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                                          (income, user_id))
                        
                        cursor.execute("UPDATE businesses SET last_collect = ? WHERE id = ?",
                                      (current_time, biz_id))
            
            # Собираем доход с майнеров
            cursor.execute("SELECT user_id, hashrate, last_mine FROM miner")
            miners = cursor.fetchall()
            
            for miner_data in miners:
                user_id, hashrate, last_mine = miner_data
                if current_time - last_mine >= 600:  # 10 минут
                    income = hashrate * 10 * (1/6)  # 10 минут = 1/6 часа
                    
                    try:
                        cursor.execute("""
                            UPDATE users 
                            SET balance = balance + ?, 
                                total_earned = total_earned + ? 
                            WHERE user_id = ?
                        """, (income, income, user_id))
                    except:
                        cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?",
                                      (income, user_id))
                    
                    cursor.execute("UPDATE miner SET last_mine = ? WHERE user_id = ?",
                                  (current_time, user_id))
            
            conn.commit()
            
        except Exception as e:
            print(f"❌ Ошибка в auto_collect_income: {e}")
        
        time.sleep(600)  # Каждые 10 минут

def check_events_expiry():
    while True:
        try:
            current_time = datetime.now()
            to_remove = []
            
            for event_id, event in bot_instance.active_events.items():
                if current_time >= event['ends_at']:
                    to_remove.append(event_id)
                    cursor.execute("UPDATE events SET active = 0 WHERE event_type = ?", 
                                 (EVENTS[event_id]['name'],))
            
            for event_id in to_remove:
                del bot_instance.active_events[event_id]
            
            conn.commit()
            
        except Exception as e:
            print(f"❌ Ошибка в check_events_expiry: {e}")
        
        time.sleep(60)  # Каждую минуту

# Запуск фоновых задач
threading.Thread(target=auto_collect_income, daemon=True).start()
threading.Thread(target=check_events_expiry, daemon=True).start()

# Запуск бота
if __name__ == '__main__':
    print("=" * 50)
    print("💰 ЭКОНОМИЧЕСКИЙ БОТ ЗАПУЩЕН")
    print("=" * 50)
    print(f"• 40 видов бизнеса")
    print(f"• 30 видов имущества") 
    print(f"• 10 профессий с системой уровней")
    print(f"• 4 игры в казино")
    print(f"• Биржа акций")
    print(f"• Расширенная админ-панель")
    print("=" * 50)
    
    try:
        bot.polling(none_stop=True, skip_pending=True)
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        import traceback
        traceback.print_exc()
