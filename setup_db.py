import sqlite3
import os

DB = 'demo.db'
if os.path.exists(DB):
    os.remove(DB)

conn = sqlite3.connect(DB)
c = conn.cursor()

c.execute(
    '''CREATE TABLE users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT)'''
)

c.execute('''
    CREATE TABLE products(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          title TEXT
          )'''
)

c.execute('INSERT INTO users(username, password) VALUES(?, ?)', ('alice', 'wonderland123'))
c.execute('INSERT INTO users(username, password) VALUES(?, ?)', ('bob', 'builder'))

products = [
    'Red widget',
    'Blue widget',
    'Green widget',
    'SQL Injection Demo Kit',
    'Widget pro'
]
for p in products:
    c.execute('INSERT INTO PRODUCTS(title) VALUES(?)', (p,))

conn.commit()
conn.close()
print("Created demo.db with sample users and products.")
