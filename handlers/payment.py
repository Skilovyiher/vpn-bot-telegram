from aiogram import Router, types, F
import asyncio
from datetime import datetime
import logging 

from keyboards.keyboard import *
from generation_vpn_key import create_vpn_key_for_user, WireGuardError

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()

# Хранилище статусов оплаты
payment_status = {}

async def issue_vpn_key(
    message: types.Message, 
    user_id: int, 
    username: str, 
    tariff: str, 
    days: int,
    amount: str,  # Добавили сумму
    db,
    run_sync
):
    """
    Функция выдачи реального VPN ключа пользователю
    """
    
    try:
        # СОЗДАЁМ РЕАЛЬНЫЙ VPN КЛЮЧ
        key_info = await create_vpn_key_for_user(
            server_ip="", # ДЛЯ ГЕНЕРАЦИИ КЛЮЧА НЕОБХОДИМ ПУБЛИЧНЫЙ АДРЕС СЕРВЕРА!!!
            user_id=user_id,
            username=username,
            days=days
        )
        
        # Сохраняем ключ в БД
        key_success = await run_sync(
            db.add_vpn_key, 
            user_id, 
            key_info['config'], 
            tariff, 
            days
        )
        
        # Сохраняем платёж в БД
        payment_success = await run_sync(
            db.add_payment,
            user_id,
            int(amount),
            tariff,
            'completed'
        )
        
        if key_success and payment_success:
            
            # Отправляем конфиг
            await message.answer(
                f"✅ **VPN КЛЮЧ УСПЕШНО СОЗДАН!**\n\n"
                f"🔑 **ТВОЙ КОНФИГ:**\n"
                f"```\n{key_info['config']}\n```\n\n"
                f"📊 **ДЕТАЛИ:**\n"
                f"• Тариф: {tariff}\n"
                f"• Сумма: {amount} RUB\n"
                f"• Срок действия: {days} дней\n"
                f"• Твой IP в VPN: `{key_info['client_ip']}`\n"
                f"• Дата создания: {datetime.now().strftime('%Y-%m-%d')}\n\n"
                f"📁 **Файл сохранён:** `{key_info['file_path']}`\n\n"
                f"🔍 Проверить ключ: /mykey",
                parse_mode='Markdown'
            )
            
            # Отправляем ключ одной строкой для копирования
            await message.answer(
                f"🔑 **КОНФИГ (скопируй целиком):**\n"
                f"`{key_info['config']}`",
                parse_mode='Markdown'
            )
        else:
            await message.answer("❌ Ошибка при сохранении данных в БД")
            
    except WireGuardError as e:
        await message.answer(f"❌ Ошибка WireGuard: {e}")
    except Exception as e:
        await message.answer(f"❌ Неожиданная ошибка: {e}")
        logger.error(f"Ошибка создания VPN ключа: {e}", exc_info=True)

@router.callback_query(F.data.startswith('process_payment_'))
async def process_payment(callback: types.CallbackQuery, db, run_sync):
    parts = callback.data.split('_')
    
    # Формат: ['process', 'payment', '1', 'месяц', '75', '30']
    if len(parts) >= 6:
        _, _, tariff_part1, tariff_part2, amount, days = parts[:6]
        tariff = f"{tariff_part1} {tariff_part2}"
        days = int(days)
        amount = int(amount)
        
        user_id = callback.from_user.id
        username = callback.from_user.username or f"user_{user_id}"
        
        await callback.message.edit_text(
            '⏳ **ОБРАБОТКА ПЛАТЕЖА...**\n'
            'Пожалуйста, подождите.',
            parse_mode='Markdown'
        )
        
        await asyncio.sleep(3)
        
        # Передаём сумму в функцию
        await issue_vpn_key(
            callback.message,
            user_id,
            username,
            tariff,
            days,
            amount,  # добавили сумму
            db,
            run_sync
        )
    
    await callback.answer()
    parts = callback.data.split('_')
    
    # Формат: ['process', 'payment', '1', 'месяц', '75', '30']
    if len(parts) >= 6:
        _, _, tariff_part1, tariff_part2, amount, days = parts[:6]
        tariff = f"{tariff_part1} {tariff_part2}"  # Собираем "1 месяц"
        days = int(days)
        
        user_id = callback.from_user.id
        username = callback.from_user.username or f"user_{user_id}"
        
        await callback.message.edit_text(
            '⏳ **ОБРАБОТКА ПЛАТЕЖА...**\n'
            'Пожалуйста, подождите.',
            parse_mode='Markdown'
        )
        
        await asyncio.sleep(3)
        
        await issue_vpn_key(
            callback.message,
            user_id,
            username,
            tariff,
            days,
            db,
            run_sync
        )
    
    await callback.answer()

# Твои старые обработчики (не трогаем)
@router.message(F.text == 'Купить VPN')
async def payment_handler(message: types.Message):
    await message.answer('Выбери тариф:', reply_markup=get_pay_keyboard())

@router.message(F.text == 'Назад')
async def back_to_menu_keyboard(message: types.Message):
    await message.answer('Главное меню: ', reply_markup=get_menu_keyboard())