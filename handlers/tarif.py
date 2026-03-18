from aiogram import Router, types, F
from keyboards.keyboard import *

router = Router()

@router.message(F.text == '1 месяц - 75 RUB')
async def payment_handler(message: types.Message):
    await message.answer(
        '✅ Вы выбрали тариф:\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '📌 Тариф: 1 месяц\n'
        '💰 Сумма: 75 RUB\n'
        '⏳ Срок: 30 дней\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '👇 Нажмите кнопку ниже для оплаты',
        reply_markup=payment_keyboard("1_месяц", "75", "30")
    )

@router.message(F.text == '3 месяца - 150 RUB')
async def payment_handler(message: types.Message):
    await message.answer(
        '✅ Вы выбрали тариф:\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '📌 Тариф: 3 месяца\n'
        '💰 Сумма: 150 RUB\n'
        '⏳ Срок: 90 дней\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '👇 Нажмите кнопку ниже для оплаты',
        reply_markup=payment_keyboard("3_месяца", "150", "90")
    )

@router.message(F.text == '6 месяцев - 250 RUB')
async def payment_handler(message: types.Message):
    await message.answer(
        '✅ Вы выбрали тариф:\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '📌 Тариф: 6 месяцев\n'
        '💰 Сумма: 250 RUB\n'
        '⏳ Срок: 180 дней\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '👇 Нажмите кнопку ниже для оплаты',
        reply_markup=payment_keyboard("6_месяцев", "250", "180")
    )

@router.message(F.text == '1 год - 400 RUB')
async def payment_handler(message: types.Message):
    await message.answer(
        '✅ Вы выбрали тариф:\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '📌 Тариф: 1 год\n'
        '💰 Сумма: 400 RUB\n'
        '⏳ Срок: 365 дней\n'
        '━━━━━━━━━━━━━━━━━━━━━\n'
        '👇 Нажмите кнопку ниже для оплаты',
        reply_markup=payment_keyboard("1_год", "400", "365")
    )