from aiogram import Router, types, F
from aiogram.filters.command import Command

from keyboards.keyboard import *

router = Router()

@router.message(Command('start'))
async def start(message: types.Message, db, run_sync):
    await message.answer(
        f'👋 <b>Привет, {message.from_user.full_name}!</b>\n\n'
        f'🤖 Я VPN бот. Я помогу тебе получить безопасный и быстрый доступ к интернету.\n\n'
        f'📋 Используй /help для списка команд.',
        parse_mode='HTML',
        reply_markup=get_menu_keyboard()
    )
    
    # Добавление в бд
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name

    exists = await run_sync(db.user_exists, user_id)

    if not exists:
        await run_sync(db.add_user, user_id, username, full_name)

@router.message(F.text == 'Мой ключ')
async def my_key_handler(message: types.Message, db, run_sync):
    user_id = message.from_user.id
    key_data = await run_sync(db.get_active_key, user_id)
    
    if key_data:
        await message.answer(
            f'🔑 <b>ТВОЙ VPN КЛЮЧ</b>\n\n'
            f'━━━━━━━━━━━━━━━━━━━━━\n'
            f'📌 <b>Тариф:</b> {key_data["tariff"]}\n'
            f'⏳ <b>Осталось дней:</b> {key_data["days_left"]}\n'
            f'📅 <b>Действует до:</b> {key_data["end_date"]}\n'
            f'━━━━━━━━━━━━━━━━━━━━━\n\n'
            f'<code>{key_data["vpn_key"]}</code>\n\n'
            f'📱 <i>Скопируй ключ и вставь в приложение WireGuard</i>',
            parse_mode='HTML'
        )
    else:
        await message.answer(
            '❌ <b>У тебя ещё нет активного ключа!</b>\n\n'
            '👉 Нажми "Купить VPN" чтобы приобрести подписку',
            parse_mode='HTML'
        )

@router.message(F.text == 'Профиль')
async def profile_handler(message: types.Message, db, run_sync):
    user_id = message.from_user.id
    stats = await run_sync(db.get_user_stats, user_id)
    key_data = await run_sync(db.get_active_key, user_id)
    
    profile_text = (
        f'👤 <b>ТВОЙ ПРОФИЛЬ</b>\n\n'
        f'━━━━━━━━━━━━━━━━━━━━━\n'
        f'🆔 <b>ID:</b> {message.from_user.id}\n'
        f'👋 <b>Имя:</b> {message.from_user.full_name}\n'
        f'📱 <b>Username:</b> @{message.from_user.username}\n'
        f'━━━━━━━━━━━━━━━━━━━━━\n\n'
        f'📊 <b>СТАТИСТИКА</b>\n'
        f'• Всего ключей: {stats["total_keys"]}\n'
        f'• Активных ключей: {stats["active_keys"]}\n'
    )
    
    if key_data:
        profile_text += (
            f'\n🔑 <b>ТЕКУЩАЯ ПОДПИСКА</b>\n'
            f'• Тариф: {key_data["tariff"]}\n'
            f'• Осталось дней: {key_data["days_left"]}\n'
            f'• Действует до: {key_data["end_date"]}'
        )
    else:
        profile_text += '\n\n❌ <i>Нет активной подписки</i>'
    
    await message.answer(profile_text, parse_mode='HTML')

@router.message(F.text == 'Поддержка')
async def support_handler(message: types.Message):
    await message.answer(
        '📞 <b>ПОДДЕРЖКА</b>\n\n'
        f'━━━━━━━━━━━━━━━━━━━━━\n'
        f'👨‍💻 <b>По всем вопросам:</b>\n'
        f'👉 @skilovyiher\n\n'
        f'⏰ <b>Время ответа:</b>\n'
        f'• Обычно в течение часа\n'
        f'• В рабочее время (10:00-22:00)\n'
        f'━━━━━━━━━━━━━━━━━━━━━\n\n'
        f'📝 <i>Опиши свою проблему — мы поможем!</i>',
        parse_mode='HTML'
    )

@router.message(Command('my_payments'))
async def show_payments(message: types.Message, db, run_sync):
    """Показать историю платежей пользователя"""
    user_id = message.from_user.id
    
    payments = await run_sync(db.get_user_payments, user_id)
    
    if payments:
        text = "💰 <b>ИСТОРИЯ ПЛАТЕЖЕЙ</b>\n\n"
        text += "━━━━━━━━━━━━━━━━━━━━━\n"
        for p in payments:
            status_emoji = "✅" if p['status'] == 'completed' else "⏳"
            text += f"{status_emoji} {p['date']} | {p['tariff']} | {p['amount']} RUB\n"
        text += "━━━━━━━━━━━━━━━━━━━━━"
        await message.answer(text, parse_mode='HTML')
    else:
        await message.answer(
            '📭 <b>У вас пока нет платежей</b>\n\n'
            '👉 Нажми "Купить VPN" чтобы оформить подписку',
            parse_mode='HTML'
        )