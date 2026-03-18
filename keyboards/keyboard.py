from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_menu_keyboard():

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text='Купить VPN'),
                KeyboardButton(text='Мой ключ')
            ],
            [
                KeyboardButton(text='Поддержка'),
                KeyboardButton(text='Профиль')
            ]
        ],
        resize_keyboard=True, 
        row_width=2
    )
    
    return keyboard

def get_pay_keyboard():

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text='1 месяц - 75 RUB'),
                KeyboardButton(text='3 месяца - 150 RUB')
            ],
            [
                KeyboardButton(text='6 месяцев - 250 RUB'),
                KeyboardButton(text='1 год - 400 RUB')
            ],
            [
                KeyboardButton(text='Назад')
            ]
        ],
        resize_keyboard=True, 
        row_width=2
    )

    return keyboard

def payment_keyboard(tariff: str, amount: str, days: str):
    """
    Клавиатура для оплаты с данными о тарифе
    """
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text='💳 Оплатить', 
                    callback_data=f'process_payment_{tariff}_{amount}_{days}'
                )
            ]
        ]
    )
    return keyboard
