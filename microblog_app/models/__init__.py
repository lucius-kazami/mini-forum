from datetime import datetime
from bson import ObjectId
from db import users_col, posts_col, likes_col, reposts_col, follows_col, comments_col, images_col

# Папка для хранения изображений
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_user(username: str):
    return users_col.find_one({"username": username})


def create_post(author_id: ObjectId, content: str, image_filename=None):
    post_data = {
        "author_id": author_id,
        "content": content,
        "hashtags": [],
        "mentions": [],
        "stats": {"likes_count": 0, "reposts_count": 0, "comments_count": 0},
        "visibility": "public",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    if image_filename:
        post_data["image_filename"] = image_filename

    return posts_col.insert_one(post_data)


def get_feed(limit=10):
    return posts_col.find().sort("created_at", -1).limit(limit)


def like_post(user_id: ObjectId, post_id: ObjectId):
    if likes_col.find_one({"user_id": user_id, "post_id": post_id}):
        return False
    likes_col.insert_one({
        "user_id": user_id,
        "post_id": post_id,
        "created_at": datetime.utcnow()
    })
    posts_col.update_one({"_id": post_id}, {"$inc": {"stats.likes_count": 1}})
    return True


def repost_post(user_id: ObjectId, post_id: ObjectId, comment="Поделился постом"):
    reposts_col.insert_one({
        "user_id": user_id,
        "original_post_id": post_id,
        "comment": comment,
        "created_at": datetime.utcnow()
    })
    posts_col.update_one({"_id": post_id}, {"$inc": {"stats.reposts_count": 1}})
    return True


def add_comment(user_id: ObjectId, post_id: ObjectId, content: str):
    comment_data = {
        "user_id": user_id,
        "post_id": post_id,
        "content": content,
        "created_at": datetime.utcnow()
    }

    result = comments_col.insert_one(comment_data)
    posts_col.update_one({"_id": post_id}, {"$inc": {"stats.comments_count": 1}})

    return result.inserted_id


def get_comments_for_post(post_id: ObjectId, limit=10):
    return comments_col.find({"post_id": post_id}).sort("created_at", 1).limit(limit)


def get_user_posts(user_id):
    """Получить все посты пользователя"""
    return posts_col.find({
        'author_id': user_id,
        'is_repost': False
    }).sort('created_at', -1)


def get_user_stats(user_id):
    """Получить статистику пользователя"""
    posts_count = posts_col.count_documents({
        'author_id': user_id,
        'is_repost': False
    })

    # Получаем общее количество лайков на постах пользователя
    total_likes = 0
    user_posts = posts_col.find({'author_id': user_id})
    for post in user_posts:
        total_likes += len(post.get('likes', []))

    # Получаем количество комментариев пользователя
    comments_count = comments_col.count_documents({'user_id': user_id})

    return {
        'posts_count': posts_count,
        'total_likes': total_likes,
        'comments_count': comments_count
    }