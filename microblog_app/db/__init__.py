from pymongo import MongoClient

# Подключение к локальной базе MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["mf"]

# Коллекции
users_col = db["users"]
posts_col = db["posts"]
likes_col = db["likes"]
reposts_col = db["reposts"]
follows_col = db["follows"]
comments_col = db["comments"]
images_col = db["images"]