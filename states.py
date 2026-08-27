from aiogram.fsm.state import State, StatesGroup

# Шаги для добавления товара (админ добавляет)
# Каждая переменная State() - это отдельный шаг, на котором бот ждет конкретный ответ
class AddProductState(StatesGroup):
    title = State() # название товара
    description = State()
    price = State() # цена 
    code = State()
    photo = State() # фотография

# Шаг для поиска своего товара пользователем
class SearchProductState(StatesGroup):
    code = State() # Ожидание ввода кода товара

# Шаги для оформления заказа
class CheckoutState(StatesGroup):
    delivery_type = State() # выбор доставка или самовызов
    address = State() # Ввод адреса (если выбрала доставка)