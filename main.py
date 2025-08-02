import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.utils.media_group import MediaGroupBuilder
from aiogram.enums import ParseMode
import re

# Настройки
BOT_TOKEN = ""
ADMIN_IDS = []

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Стейты для анкеты
class Form(StatesGroup):
    category = State()
    services = State()
    marketplaces = State()
    quantity = State()
    get_contacts = State()
    phone = State()
    waiting_for_category_details = State()
    

# Функции для построения клавиатур с чекбоксами
def build_services_keyboard(selected_services: list):
    builder = InlineKeyboardBuilder()
    services = [
        "Упаковка",
        "Маркировка",
        "Доставка",
        "Проверка на брак",
        "Хранение",
        "Комплекс под ключ"
    ]
    for service in services:
        if service in selected_services:
            text = f"✅ {service}"
        else:
            text = f"☐ {service}"
        builder.add(types.InlineKeyboardButton(
            text=text,
            callback_data=f"service_toggle::{service}"
        ))
    if selected_services:
        builder.add(types.InlineKeyboardButton(
            text="Далее ➡️",
            callback_data="services_next"
        ))
    builder.adjust(1)
    return builder.as_markup()

def build_marketplaces_keyboard(selected_marketplaces: list):
    builder = InlineKeyboardBuilder()
    marketplaces = [
        "WB", 
        "Ozon", 
        "Яндекс.Маркет", 
        "Мега Маркет", 
        "AliExpress"
    ]
    for mp in marketplaces:
        if mp in selected_marketplaces:
            text = f"✅ {mp}"
        else:
            text = f"☐ {mp}"
        builder.add(types.InlineKeyboardButton(
            text=text,
            callback_data=f"marketplace_toggle::{mp}"
        ))
    if selected_marketplaces:
        builder.add(types.InlineKeyboardButton(
            text="Далее ➡️",
            callback_data="marketplaces_next"
        ))
    builder.adjust(1)
    return builder.as_markup()

# Стартовое сообщение с приветствием
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    welcome_text = (
'''👋Привет! Я — бот фулфилмент-сервиса  LinEm.
Мы помогаем бизнесу с хранением, упаковкой и доставкой товаров для маркетплейсов по всей России.

Давайте я задам пару вопросов, чтобы понять, чем мы можем быть вам полезны.'''
    )
    
    media = MediaGroupBuilder()
    media.add_photo(media=types.FSInputFile("pic1.jpg"))
    media.add_photo(media=types.FSInputFile("pic2.jpg"))
    
    await message.answer_media_group(media=media.build())

    builder = InlineKeyboardBuilder()
    builder.add(types.InlineKeyboardButton(
        text="НАЧАТЬ",
        callback_data="begin_questionnaire"
    ))
    await message.answer(
        welcome_text,
        reply_markup=builder.as_markup(),
        disable_web_page_preview=True
    )

# Начало анкеты
@dp.callback_query(F.data == "begin_questionnaire")
async def start_questionnaire(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(Form.category)
    builder = InlineKeyboardBuilder()
    categories = [
        "Товары для дома", 
        "Одежда", 
        "Химия", 
        "Электроника", 
        "Другие товары"
    ]
    for category in categories:
        builder.add(types.InlineKeyboardButton(
            text=category,
            callback_data=f"category_{category}"
        ))
    builder.adjust(2)
    await callback.message.edit_text(
        "️📦Какая у вас категория товаров?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

# Обработка категории товаров
@dp.callback_query(F.data.startswith("category_"))
async def process_category(callback: types.CallbackQuery, state: FSMContext):
    category = callback.data.split("_", 1)[1]
    
    if category == "Другие товары":
        await state.set_state(Form.waiting_for_category_details)
        await callback.message.answer(
            "📦Пожалуйста, уточните какая именно у вас категория товаров:"
        )
    else:
        await state.update_data(category=category, services=[])
        await state.set_state(Form.services)
        await callback.message.answer(
            "📋Какие услуги Вам нужны? (отметьте нужные)",
            reply_markup=build_services_keyboard([])
        )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)

# Обработка уточнения категории
@dp.message(Form.waiting_for_category_details)
async def process_category_details(message: types.Message, state: FSMContext):
    await state.update_data(category=message.text, services=[])
    await state.set_state(Form.services)
    await message.answer(
        "📋Какие услуги Вам нужны? (отметьте нужные)",
        reply_markup=build_services_keyboard([])
    )

# Обработка выбора услуг
@dp.callback_query(F.data.startswith("service_toggle::"), Form.services)
async def toggle_service(callback: types.CallbackQuery, state: FSMContext):
    service = callback.data.split("::", 1)[1]
    data = await state.get_data()
    selected_services = data.get("services", []).copy()
    
    if service in selected_services:
        selected_services.remove(service)
    else:
        selected_services.append(service)
    
    await state.update_data(services=selected_services)
    await callback.message.edit_reply_markup(
        reply_markup=build_services_keyboard(selected_services)
    )
    await callback.answer()
    

# Переход от услуг к маркетплейсам
@dp.callback_query(F.data == "services_next", Form.services)
async def to_marketplaces(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(Form.marketplaces)
    data = await state.get_data()
    await callback.message.answer(
        "🚘На какие маркетплейсы требуется отгрузка? (отметьте нужные)",
        reply_markup=build_marketplaces_keyboard(data.get("marketplaces", []))
    )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)

# Обработка выбора маркетплейсов
@dp.callback_query(F.data.startswith("marketplace_toggle::"), Form.marketplaces)
async def toggle_marketplace(callback: types.CallbackQuery, state: FSMContext):
    marketplace = callback.data.split("::", 1)[1]
    data = await state.get_data()
    selected_marketplaces = data.get("marketplaces", []).copy()
    
    if marketplace in selected_marketplaces:
        selected_marketplaces.remove(marketplace)
    else:
        selected_marketplaces.append(marketplace)
    
    await state.update_data(marketplaces=selected_marketplaces)
    await callback.answer()
    await callback.message.edit_reply_markup(
        reply_markup=build_marketplaces_keyboard(selected_marketplaces)
    )

# Переход от маркетплейсов к количеству
@dp.callback_query(F.data == "marketplaces_next", Form.marketplaces)
async def to_quantity(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(Form.quantity)
    builder = InlineKeyboardBuilder()
    quantities = [
        "От 200 шт", 
        "От 500 шт", 
        "От 1000 шт",
        "От 2000 шт",
    ]
    for qty in quantities:
        builder.add(types.InlineKeyboardButton(
            text=qty,
            callback_data=f"quantity_{qty}"
        ))
    builder.adjust(2)
    await callback.message.answer(
        "✌️Какое количество товара?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)


@dp.callback_query(F.data.startswith("quantity_"))
async def process_quantity(callback: types.CallbackQuery, state: FSMContext):
    quantity = callback.data.split("_", 1)[1]
    await state.update_data(quantity=quantity)
    await state.set_state(Form.phone)
    
    # Убираем Reply клавиатуру если была
    remove_keyboard = types.ReplyKeyboardRemove()
    
    await callback.message.answer(
        "📞 Введите ваш номер телефона для связи в формате:\n"
        "+7XXXYYYYYYY или 8XXXYYYYYYY\n\n"
        "Пример: +79161234567 или 89161234567",
        reply_markup=remove_keyboard
    )
    await callback.answer()
    await callback.message.edit_reply_markup(reply_markup=None)

def validate_phone(phone: str) -> str:
    """Проверяет и нормализует номер телефона"""
    phone = ''.join(filter(str.isdigit, phone))  # Оставляем только цифры
    
    if len(phone) == 11 and phone.startswith('8'):
        return '+7' + phone[1:]
    elif len(phone) == 11 and phone.startswith('7'):
        return '+' + phone
    elif len(phone) == 10:
        return '+7' + phone
    elif len(phone) == 12 and phone.startswith('+7'):
        return phone
    
    raise ValueError("Неверный формат номера")

@dp.message(Form.phone)
async def process_phone_input(message: types.Message, state: FSMContext):
    try:
        phone = validate_phone(message.text)
    except ValueError as e:
        await message.answer(
            "❌ Неверный формат номера. Пожалуйста, введите номер в формате:\n"
            "+7XXXYYYYYYY или 8XXXYYYYYYY\n\n"
            "Пример: +79161234567 или 89161234567"
        )
        return
    
    await state.update_data(phone=phone)
    
    # Получаем все данные из state
    data = await state.get_data()
    user = message.from_user
    
    # Формируем сообщение для админов
    admin_text = (
        "📝 <b>НОВАЯ АНКЕТА ОТ КЛИЕНТА</b>\n\n"
        f"<b>👤 Пользователь:</b> @{user.username} | {user.full_name}\n"
        f"<b>🆔 ID:</b> <code>{user.id}</code>\n\n"
        f"<b>📦 Категория товаров:</b> {data.get('category', 'N/A')}\n"
        f"<b>🔧 Услуги:</b> {', '.join(data.get('services', []))}\n"
        f"<b>🛒 Маркетплейсы:</b> {', '.join(data.get('marketplaces', []))}\n"
        f"<b>🔢 Количество товара:</b> {data.get('quantity', 'N/A')}\n"
        f"<b>📞 Телефон:</b> {phone}"
    )
    
    # Отправляем админам
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, admin_text, parse_mode=ParseMode.HTML)
        except Exception as e:
            logging.error(f"Ошибка отправки админу {admin_id}: {e}")
    
    # Отправляем подтверждение пользователю
    builder = InlineKeyboardBuilder()
    builder.add(types.InlineKeyboardButton(
        text="🔄 Заполнить заново",
        callback_data="begin_questionnaire"
    ))
    
    await message.answer(
        "✅ Спасибо! Наш менеджер скоро свяжется с вами.",
        reply_markup=builder.as_markup()
    )
    await state.clear()

# Запуск бота
async def main():
    # logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())