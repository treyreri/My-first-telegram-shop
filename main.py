import asyncio
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton, 
    InlineKeyboardMarkup, InlineKeyboardButton
)

from states import AddProductState, SearchProductState, CheckoutState
import database as db

TOKEN = "8845893624:AAH-8NETNNm2pMWZQJjwtOyL0jDS--v5J60"
admin_id = 7821266157

bot = Bot(token=TOKEN)
dp = Dispatcher()


# главное меню (кнопки под полем ввода)
def get_main_keyboard(user_id):
    buttons = [
        [KeyboardButton(text="КАТАЛОГ НАШИХ ТОВАРОВ"), KeyboardButton(text="ПОИСК ПО КОДУ")],
        [KeyboardButton(text="КОРЗИНА"), KeyboardButton(text="МОИ ЗАКАЗЫ")]
    ]
    if user_id == admin_id:
        buttons.append([KeyboardButton(text="АДМИН-ПАНЕЛЬ")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# МЕНЮ АДМИНА 
def get_admin_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="ДОБАВИТЬ ТОВАР"), KeyboardButton(text="ВСЕ ЗАКАЗЫ")],
            [KeyboardButton(text="ПОЛЬЗОВАТЕЛИ"), KeyboardButton(text="СТАТИСТИКА")],
            [KeyboardButton(text="ГЛАВНОЕ МЕНЮ")]
        ],
        resize_keyboard=True
    )

# Inline КЛАВИАТУРА ДЛЯ КОРЗИНЫ
def get_cart_inline(cart_items):
    keyboard = []
    for item in cart_items:
        keyboard.append([InlineKeyboardButton(text=f"УДАЛИТЬ {item[1]}", callback_data=f"delcart_{item[0]}")])
    keyboard.append([
        InlineKeyboardButton(text="ОЧИСТИТЬ", callback_data="clear_cart"),
        InlineKeyboardButton(text="ОФОРМИТЬ ЗАКАЗ", callback_data="checkout")
    ])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# ОБРАБОТЧИКИ СТАРТА И ПАНЕЛЬ АДМИНА
@dp.message(CommandStart())
async def start_cmd(message: types.Message):
    db.add_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    await message.answer(
        f"ДОБРО ПОЖАЛОВАТЬ В МАГАЗИН, {message.from_user.first_name}!",
        reply_markup=get_main_keyboard(message.from_user.id)
    )

@dp.message(F.text == "АДМИН-ПАНЕЛЬ", lambda m: m.from_user.id == admin_id)
async def admin_panel(message: types.Message):
    await message.answer("ПАНЕЛЬ АДМИНИСТРАТОРА : ", reply_markup=get_admin_keyboard())

@dp.message(F.text == "ГЛАВНОЕ МЕНЮ")
async def back_to_main(message: types.Message):
    await message.answer("ГЛАВНОЕ МЕНЮ :", reply_markup=get_main_keyboard(message.from_user.id))


# ДОБАВЛЕНИЕ ТОВАРА
@dp.message(F.text == "ДОБАВИТЬ ТОВАР", lambda m: m.from_user.id == admin_id)
async def add_prod_start(message: types.Message, state: FSMContext):
    await message.answer("ВВЕДИТЕ НАЗВАНИЕ ТОВАРА : ")
    await state.set_state(AddProductState.title)

@dp.message(AddProductState.title)
async def add_prod_title(message: types.Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("ВВЕДИТЕ ОПИСАНИЕ ТОВАРА : ")
    await state.set_state(AddProductState.description)

@dp.message(AddProductState.description)
async def add_prod_desc(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("ВВЕДИТЕ ЦЕНУ ТОВАРА : ")
    await state.set_state(AddProductState.price)

@dp.message(AddProductState.price)
async def add_prod_price(message: types.Message, state: FSMContext):
    try:
        price = int(message.text)
        await state.update_data(price=price)
        await message.answer("ВВЕДИТЕ УНИКАЛЬНЫЙ КОД ТОВАРА АРТИКУЛ : ")
        await state.set_state(AddProductState.code)
    except ValueError:
        await message.answer("ВВЕДИТЕ ЧИСЛО ДЛЯ ЦЕНЫ : ")

@dp.message(AddProductState.code)
async def add_prod_code(message: types.Message, state: FSMContext):
    await state.update_data(code=message.text)
    await message.answer("ОТПРАВЬТЕ ФОТО ТОВАРА")
    await state.set_state(AddProductState.photo)

@dp.message(AddProductState.photo, F.photo)
async def add_prod_photo(message: types.Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    data = await state.get_data()
    
    db.add_product(
        title=data['title'], 
        description=data['description'], 
        price=data['price'], 
        code=data['code'], 
        photo=photo_id
    )
    await state.clear()
    await message.answer("ТОВАР УСПЕШНО ДОБАВЛЕН !!", reply_markup=get_admin_keyboard())


# ПРОСМОТР КАТАЛОГА ПОИСК И КОРЗИНА
@dp.message(F.text == "КАТАЛОГ НАШИХ ТОВАРОВ")
async def show_catalog(message: types.Message):
    products = db.get_all_products()
    if not products:
        await message.answer("КАТАЛОГ ТОВАРОВ ПУСТ")
        return
    
    for p in products:
        p_id, title, desc, price, code, photo = p
        text = f"{title}\n\n{desc}\n\nЦЕНА : {price} TJS\nКОД : {code}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="В КОРЗИНУ", callback_data=f"addcart_{p_id}")]
        ])
        if message.from_user.id == admin_id:
            kb.inline_keyboard.append([InlineKeyboardButton(text="УДАЛИТЬ ТОВАР", callback_data=f"delprod_{p_id}")])
            
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb)

@dp.message(F.text == "ПОИСК ПО КОДУ")
async def search_start(message: types.Message, state: FSMContext):
    await message.answer("ВВЕДИТЕ КОД ТОВАРА")
    await state.set_state(SearchProductState.code)

@dp.message(SearchProductState.code)
async def search_process(message: types.Message, state: FSMContext):
    product = db.get_product_by_code(message.text.strip())
    await state.clear()
    if product:
        p_id, title, desc, price, code, photo = product
        text = f"НАЙДЕН ТОВАР :\n\n{title}\n{desc}\n\nЦЕНА : {price} TJS\nКОД : {code}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="В КОРЗИНУ", callback_data=f"addcart_{p_id}")]
        ])
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb)
    else:
        await message.answer("ТОВАР НЕ НАЙДЕН")

@dp.callback_query(F.data.startswith("addcart_"))
async def add_to_cart_cb(callback: types.CallbackQuery):
    p_id = int(callback.data.split("_")[1])
    db.add_to_cart(callback.from_user.id, p_id)
    await callback.answer("ТОВАР ДОБАВЛЕН В КОРЗИНУ")

@dp.message(F.text == "КОРЗИНА")
async def show_cart(message: types.Message):
    cart_items = db.get_cart(message.from_user.id)
    if not cart_items:
        await message.answer("ВАША КОРЗИНА ПУСТА")
        return
    
    text = "ВАША КОРЗИНА :\n\n"
    total_sum = 0
    for item in cart_items:
        text += f"- {item[1]} x{item[3]} = {item[4]} TJS\n"
        total_sum += item[4]
    text += f"\nИТОГО К ОПЛАТЕ : {total_sum} TJS"
    
    await message.answer(text, reply_markup=get_cart_inline(cart_items))

@dp.callback_query(F.data.startswith("delcart_"))
async def delete_cart_item_cb(callback: types.CallbackQuery):
    c_id = int(callback.data.split("_")[1])
    db.delete_cart_item(c_id)
    await callback.answer("ТОВАР УДАЛЕН ИЗ КОРЗИНЫ")
    await show_cart(callback.message)

@dp.callback_query(F.data == "clear_cart")
async def clear_cart_cb(callback: types.CallbackQuery):
    db.clear_cart(callback.from_user.id)
    await callback.message.edit_text("КОРЗИНА ОЧИЩЕНА :")
    await callback.answer()


# ОФОРМЛЕНИЕ ЗАКАЗА И РАБОТА АДМИНИСТРАТОРА
@dp.callback_query(F.data == "checkout")
async def checkout_start(callback: types.CallbackQuery, state: FSMContext):
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="ДОСТАВКА"), KeyboardButton(text="САМОВЫЗОВ")]
        ],
        resize_keyboard=True, one_time_keyboard=True
    )
    await callback.message.answer("ВЫБЕРИТЕ СПОСОБ ПОЛУЧЕНИЯ : ", reply_markup=kb)
    await state.set_state(CheckoutState.delivery_type)
    await callback.answer()

@dp.message(CheckoutState.delivery_type, F.text.in_(["ДОСТАВКА", "САМОВЫЗОВ"]))
async def checkout_delivery(message: types.Message, state: FSMContext):
    if message.text == "ДОСТАВКА":
        await message.answer("ВВЕДИТЕ ВАШ АДРЕС ДОСТАВКИ : ")
        await state.set_state(CheckoutState.address)
    else:
        await finish_checkout(message, state, address="САМОВЫЗОВ ИЗ МАГАЗИНА")

@dp.message(CheckoutState.address)
async def checkout_address(message: types.Message, state: FSMContext):
    await finish_checkout(message, state, address=message.text)

async def finish_checkout(message: types.Message, state: FSMContext, address: str):
    cart_items = db.get_cart(message.from_user.id)
    if not cart_items:
        await message.answer("КОРЗИНА ПУСТА !", reply_markup=get_main_keyboard(message.from_user.id))
        await state.clear()
        return

    summary = ", ".join([f"{i[1]} (x{i[3]})" for i in cart_items])
    total = sum([i[4] for i in cart_items])

    order_id = db.create_order(message.from_user.id, summary, total, address)
    db.clear_cart(message.from_user.id)
    await state.clear()

    await message.answer(
        f"ЗАКАЗ N {order_id} ОФОРМЛЕН\nСУММА : {total} TJS\nАДРЕС : {address}",
        reply_markup=get_main_keyboard(message.from_user.id)
    )

@dp.message(F.text == "ВСЕ ЗАКАЗЫ", lambda m: m.from_user.id == admin_id)
async def admin_orders(message: types.Message):
    orders = db.get_all_orders()
    if not orders:
        await message.answer("Заказов пока нет.")
        return
    for o in orders:
        o_id, u_id, items, total, status, addr = o
        text = f"ЗАКАЗ N {o_id}\nСОСТАВ : {items}\nСУММА : {total} TJS\nСТАТУС : {status}\nАДРЕС : {addr}"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="ПРИНЯТЬ", callback_data=f"st_confirmed_{o_id}"),
                InlineKeyboardButton(text="В ПУТИ", callback_data=f"st_indelivery_{o_id}"),
                InlineKeyboardButton(text="ДОСТАВЛЕНО", callback_data=f"st_delivered_{o_id}")
            ]
        ])
        await message.answer(text, reply_markup=kb)

@dp.callback_query(F.data.startswith("st_"))
async def change_status_cb(callback: types.CallbackQuery):
    _, status, o_id = callback.data.split("_")
    db.update_order_status(o_id, status)
    await callback.message.edit_text(callback.message.text + f"\n\nСТАТУС ИЗМЕНЕН НА : {status}")
    await callback.answer()

@dp.message(F.text == "ПОЛЬЗОВАТЕЛИ", lambda m: m.from_user.id == admin_id)
async def admin_users(message: types.Message):
    users = db.get_all_users()
    text = "ЗАРЕГИСТРИРОВАННЫЕ ПОЛЬЗОВАТЕЛИ :\n\n"
    for u in users:
        text += f"ID : {u[0]} | USERNAME : @{u[1]} | ЗАКАЗОВ : {u[3]}\n"
    await message.answer(text)

@dp.message(F.text == "СТАТИСТИКА", lambda m: m.from_user.id == admin_id)
async def admin_stats(message: types.Message):
    orders, users, prods = db.get_stats()
    await message.answer(f"СТАТИСТИКА МАГАЗИНА :\n\nПОЛЬЗОВАТЕЛЕЙ : {users}\nТОВАРОВ : {prods}\nВСЕГО ЗАКАЗОВ : {orders}")

@dp.message(F.text == "МОИ ЗАКАЗЫ")
async def user_orders(message: types.Message):
    orders = db.get_user_orders(message.from_user.id)
    if not orders:
        await message.answer("У ВАС НЕТ ЗАКАЗОВ : ")
        return
    text = "ВАША ИСТОРИЯ ЗАКАЗОВ :\n\n"
    for o in orders:
        text += f"ЗАКАЗ N{o[0]} | {o[2]} TJS\nТОВАРЫ : {o[1]}\nСТАТУС : {o[3]}\n\n"
    await message.answer(text)

@dp.callback_query(F.data.startswith("delprod_"))
async def delete_product_cb(callback: types.CallbackQuery):
    p_id = int(callback.data.split("_")[1])
    db.delete_product(p_id)
    await callback.message.answer("ТОВАР УДАЛЕН ИЗ СИСТЕМЫ")
    await callback.answer()




# ЗАПУСКАЕМ БОТ
async def main():
    db.create_tables() # Таблицы создаются один раз при запуске файла main.py
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())