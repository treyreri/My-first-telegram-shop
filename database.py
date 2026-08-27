# В этом файле мы создаем таблицы и пишем функцию для работы с PostgreSQL
import psycopg

# подключение к базе данных PostgreSQL
connection = psycopg.connect(
    host = 'localhost',
    dbname = "my_bot_db",
    user = 'postgres',
    password = 'Krakozyabra2009!', 
    port = 5432
)

cursor = connection.cursor()

def create_tables():
    cursor.execute('''
-- ТАБЛИЦА ПОЛЬЗОВАТЕЛЕЙ
create table if not exists users (
id serial primary key,
tg_id varchar(30) unique,
username varchar(50),
full_name varchar(50),
created_at timestamp default current_timestamp
);

-- ТАБЛИЦА ТОВАРОВ
create table if not exists products(
id serial primary key,
title varchar(50),
description text, 
price int,
code varchar(60) unique,
photo varchar(60)
);

-- ТАБЛИЦА КОРЗИНЫ  
create table if not exists cart(
id serial primary key,
user_tg_id varchar(60),
product_id int references products(id) on delete cascade,
quantity int default 1
);

-- ТАБЛИЦА ЗАКАЗОВ
create table if not exists orders(
id serial primary key,
user_tg_id varchar(30),
items_summary text,
total_price int,
status varchar(50) default 'new',
address text,
created_at timestamp default current_timestamp
);
''')
    connection.commit()


# ФУНКЦИИ ДЛЯ РАБОТЫ С ПОЛЬЗОВАТЕЛЯМИ И ТОВАРАМИ

# добавление или обновление пользователя 
def add_user(tg_id, username, full_name):
    cursor.execute('select 1 from users where tg_id = %s', (str(tg_id),))
    user_exists = cursor.fetchone()

    if user_exists:
        # Если есть обновляем логин и имя
        cursor.execute('''
update users set username = %s, full_name = %s where tg_id = %s''', 
(username, full_name, str(tg_id)))
    else:
        # Если нету то создаем нового
        cursor.execute('''
insert into users (tg_id, username, full_name) values (%s, %s, %s)''',
(str(tg_id), username, full_name))
    connection.commit()

# Получение списка всех пользователей с количеством заказов (для админа)
def get_all_users():
    cursor.execute('''
select users.tg_id, users.username, users.full_name, count(orders.id) as orders_count
from users left join orders on users.tg_id = orders.user_tg_id
group by users.tg_id, users.username, users.full_name
''')
    return cursor.fetchall()

# Добавление товара
def add_product(title, description, price, code, photo):
    cursor.execute('''
insert into products (title, description, price, code, photo) values(%s, %s, %s, %s, %s)''',
(title, description, price, code, photo)
)
    connection.commit()


# Получение всех товаров
def get_all_products():
    cursor.execute('select id, title, description, price, code, photo from products order by id desc')
    return cursor.fetchall()


# ПОИСК ТОВАРА по коду
def get_product_by_code(code):
    cursor.execute('select id, title, description, price, code, photo from products where code = %s', (code,))
    return cursor.fetchone()

# Удаление товара
def delete_product(product_id):
    cursor.execute('delete from products where id = %s', (product_id,))
    connection.commit()


# ФУНКЦИИ КОРЗИНЫ, ЗАКАЗОВ И СТАТИСТИКИ

# добавление в корзину (если товар уже есть то увеличиваем количество)
def add_to_cart(tg_id, product_id):
    cursor.execute('select id, quantity from cart where user_tg_id = %s and product_id = %s', (str(tg_id), product_id))
    item = cursor.fetchone()
    if item:
        cursor.execute('update cart set quantity = quantity + 1 where id = %s', (item[0],))
    else:
        cursor.execute('insert into cart (user_tg_id, product_id, quantity) values (%s, %s, 1)', (str(tg_id), product_id))
    connection.commit()

# уменьшение количества товаров в корзине, Удаляет если ноль
def decrease_cart_item(tg_id, product_id):
    cursor.execute('select id, quantity from cart where user_tg_id = %s and product_id = %s', (str(tg_id), product_id))
    item = cursor.fetchone()
    if item:
        if item[1] > 1:
            cursor.execute('update cart set quantity = quantity - 1 where id = %s', (item[0],))
        else:
            cursor.execute('delete from cart where id = %s', (item[0],))
        connection.commit()

  
# получение корзины пользователя
def get_cart(tg_id):
    cursor.execute('''
select cart.id, products.title, products.price, cart.quantity, (products.price * cart.quantity) as total_price, products.id
from cart join products on cart.product_id = products.id
where cart.user_tg_id = %s''', (str(tg_id),))
    return cursor.fetchall()

def delete_cart_item(cart_id):
    cursor.execute('delete from cart where id = %s', (cart_id,))
    connection.commit()

def clear_cart(tg_id):
    cursor.execute('delete from cart where user_tg_id = %s', (str(tg_id),))
    connection.commit()

# создание заказа
def create_order(tg_id, items_summary, total_price, address):
    cursor.execute('''
insert into orders(user_tg_id, items_summary, total_price, address) values (%s, %s, %s, %s) returning id''',
(str(tg_id), items_summary, total_price, address))

    order_id = cursor.fetchone()[0]
    connection.commit()

    return order_id

def get_user_orders(tg_id):
    cursor.execute('select id, items_summary, total_price, status, address from orders where user_tg_id = %s order by id desc', (str(tg_id),))
    return cursor.fetchall()

def get_all_orders():
    cursor.execute('select id, user_tg_id, items_summary, total_price, status, address from orders order by id desc limit 10')
    return cursor.fetchall()

# обновление статуса заказа
def update_order_status(order_id, status):
    cursor.execute('update orders set status = %s where id = %s returning user_tg_id', (status, order_id))
    user_tg_id = cursor.fetchone()[0]
    connection.commit()
    return user_tg_id

# получение статистики за 1 запрос
def get_stats():
    cursor.execute('select count(*) from orders')
    total_orders = cursor.fetchone()[0]
    cursor.execute('select count(*) from users')
    total_users = cursor.fetchone()[0]
    cursor.execute('select count(*) from products')
    total_products = cursor.fetchone()[0]
    return total_orders, total_users, total_products


def add_user(tg_id, username, full_name):
    try:
        cursor.execute('select 1 from users where tg_id = %s', (str(tg_id),))
        user_exists = cursor.fetchone()

        if user_exists:
            cursor.execute('''
update users set username = %s, full_name = %s where tg_id = %s''', 
(username, full_name, str(tg_id)))
        else:
            cursor.execute('''
insert into users (tg_id, username, full_name) values (%s, %s, %s)''',
(str(tg_id), username, full_name))
        connection.commit()
    except Exception as e:
        connection.rollback()  # СБРОС ТЕКУЩЕГО ЗАПУСКА БОТА ТЕКУЩЕЙ ТРАНЗАКЦИИ
        print(f"Ошибка в add_user: {e}")