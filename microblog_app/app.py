from flask import Flask, render_template, jsonify, request, send_file, send_from_directory, session
from flask_cors import CORS
from models import get_user, create_post, get_feed, like_post, repost_post, add_comment, get_comments_for_post, \
    allowed_file
from db import users_col, posts_col, comments_col
from bson import ObjectId
import os
from datetime import datetime
import base64
from io import BytesIO
from werkzeug.utils import secure_filename
import json

app = Flask(__name__, static_folder='frontend', template_folder='frontend')
app.secret_key = 'your-secret-key-here'
CORS(app)

# Конфигурация для загрузки файлов
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Создаем папку для загрузок, если её нет
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Глобальная переменная для хранения текущего пользователя
current_user = None


def initialize_test_users():
    """Создать тестовых пользователей если база пустая"""
    if users_col.count_documents({}) == 0:
        print("Creating test users...")
        test_users = [
            {
                "username": "alex",
                "profile": {
                    "display_name": "Alex Johnson",
                    "bio": "Software developer"
                },
                "created_at": datetime.utcnow()
            },
            {
                "username": "maria",
                "profile": {
                    "display_name": "Maria Ivanova",
                    "bio": "Designer and artist"
                },
                "created_at": datetime.utcnow()
            },
            {
                "username": "demo",
                "profile": {
                    "display_name": "Demo User",
                    "bio": "Test account"
                },
                "created_at": datetime.utcnow()
            }
        ]

        for user in test_users:
            users_col.insert_one(user)
            print(f"Created user: {user['username']}")

        print("Test users created successfully!")
    else:
        users_count = users_col.count_documents({})
        print(f"Database already contains {users_count} users")


def get_user_by_id(user_id):
    """Получить пользователя по ID"""
    try:
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
        return users_col.find_one({'_id': user_id})
    except:
        return None


# Кастомный JSON encoder для обработки ObjectId и datetime
class JSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super(JSONEncoder, self).default(obj)


app.json_encoder = JSONEncoder


# Serve frontend
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Обработка GET и POST запросов на /login"""
    if request.method == 'POST':
        global current_user
        data = request.get_json()
        username = data.get('username', '').strip()

        print(f"🔍 Login attempt for username: '{username}'")

        if not username:
            return jsonify({'error': 'Username is required'}), 400

        user = get_user(username)

        if user:
            # Convert ObjectId to string for JSON serialization
            user['_id'] = str(user['_id'])
            current_user = user
            session['user_id'] = str(user['_id'])
            session['username'] = user['username']
            print(f"✅ User logged in: {user['username']}")
            return jsonify(user)
        else:
            print(f"❌ User not found: {username}")
            return jsonify({'error': 'User not found'}), 404

    # GET запрос - показываем страницу входа
    return render_template('login.html')


@app.route('/profile')
def profile():
    return render_template('profile.html')


@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('frontend', path)


# Serve uploaded images
@app.route('/uploads/<filename>')
def serve_uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.before_request
def log_request_info():
    print(f"\n📨 Request: {request.method} {request.path}")
    if request.method == 'POST':
        print(f"   Content-Type: {request.content_type}")


# API endpoints
@app.route('/api/login', methods=['POST'])
def api_login():
    """API endpoint для входа (альтернатива /login POST)"""
    global current_user
    data = request.get_json()
    username = data.get('username', '').strip()

    print(f"🔍 API Login attempt for username: '{username}'")

    if not username:
        return jsonify({'error': 'Username is required'}), 400

    user = get_user(username)

    if user:
        # Convert ObjectId to string for JSON serialization
        user['_id'] = str(user['_id'])
        current_user = user
        session['user_id'] = str(user['_id'])
        session['username'] = user['username']
        print(f"✅ User logged in via API: {user['username']}")
        return jsonify(user)
    else:
        print(f"❌ User not found: {username}")
        return jsonify({'error': 'User not found'}), 404


@app.route('/api/logout', methods=['POST'])
def api_logout():
    global current_user
    current_user = None
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'})


@app.route('/api/user', methods=['GET'])
def api_get_current_user():
    global current_user
    if current_user:
        return jsonify(current_user)
    return jsonify({'error': 'No active session'}), 401


@app.route('/api/user_info/<user_id>')
def api_user_info(user_id):
    try:
        user = get_user_by_id(user_id)
        if user:
            return jsonify({
                'success': True,
                'user': {
                    'id': str(user['_id']),
                    'name': user['profile']['display_name'],
                    'username': user['username'],
                    'role': 'Қатысушы'
                }
            })
        else:
            return jsonify({'success': False, 'message': 'Пайдаланушы табылмады'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Жарамсыз пайдаланушы ID: {str(e)}'})


@app.route('/api/posts', methods=['POST'])
def api_create_post():
    global current_user
    if not current_user:
        return jsonify({'error': 'Please login first'}), 401

    try:
        # Всегда используем form data для загрузки файлов
        content = request.form.get('content', '').strip()
        image_file = request.files.get('image')

        print(f"📝 Creating post: content='{content[:50]}...', has_image={image_file is not None}")

        if not content and not image_file:
            return jsonify({'error': 'Post content or image is required'}), 400

        image_filename = None
        if image_file and image_file.filename:
            print(f"📸 Processing image: {image_file.filename}")
            if not allowed_file(image_file.filename):
                return jsonify({'error': 'Invalid file type. Allowed: png, jpg, jpeg, gif'}), 400

            filename = secure_filename(image_file.filename)
            # Добавляем timestamp чтобы избежать конфликтов имен
            import time
            name, ext = os.path.splitext(filename)
            filename = f"{name}_{int(time.time())}{ext}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image_file.save(filepath)
            image_filename = filename
            print(f"✅ Image saved: {filename}")

        result = create_post(ObjectId(current_user['_id']), content, image_filename)
        print(f"✅ Post created successfully: {result.inserted_id}")
        return jsonify({'success': True, 'message': 'Post published successfully', 'post_id': str(result.inserted_id)})
    except Exception as e:
        print(f"❌ Error creating post: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/feed', methods=['GET'])
def api_get_feed():
    try:
        posts = list(get_feed())
        print(f"📨 Found {len(posts)} posts")

        # Convert all ObjectId and datetime objects to strings for JSON serialization
        processed_posts = []
        for post in posts:
            processed_post = {}
            for key, value in post.items():
                if isinstance(value, ObjectId):
                    processed_post[key] = str(value)
                elif isinstance(value, datetime):
                    processed_post[key] = value.isoformat()
                else:
                    processed_post[key] = value

            # Get author name from users collection
            author = get_user_by_id(processed_post['author_id'])
            if author:
                processed_post['author_name'] = author['profile']['display_name']
                processed_post['author_username'] = author['username']
            else:
                processed_post['author_name'] = 'Unknown User'
                processed_post['author_username'] = 'unknown'

            # Add image URL if post has image
            if 'image_filename' in processed_post and processed_post['image_filename']:
                processed_post['image_url'] = f"/uploads/{processed_post['image_filename']}"
                print(f"🖼️ Post has image: {processed_post['image_url']}")

            processed_posts.append(processed_post)

        return jsonify(processed_posts)
    except Exception as e:
        print(f"❌ Error getting feed: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/posts/<post_id>/like', methods=['POST'])
def api_like_post(post_id):
    global current_user
    if not current_user:
        return jsonify({'error': 'Please login first'}), 401

    try:
        success = like_post(ObjectId(current_user['_id']), ObjectId(post_id))
        if success:
            return jsonify({'success': True, 'message': 'Post liked successfully'})
        else:
            return jsonify({'success': False, 'message': 'You already liked this post'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/posts/<post_id>/repost', methods=['POST'])
def api_repost_post(post_id):
    global current_user
    if not current_user:
        return jsonify({'error': 'Please login first'}), 401

    try:
        repost_post(ObjectId(current_user['_id']), ObjectId(post_id))
        return jsonify({'success': True, 'message': 'Post reposted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/posts/<post_id>/comments', methods=['GET'])
def api_get_comments(post_id):
    try:
        comments = list(get_comments_for_post(ObjectId(post_id)))
        print(f"💬 Found {len(comments)} comments for post {post_id}")

        # Convert ObjectId to string and add author info
        processed_comments = []
        for comment in comments:
            processed_comment = {}
            for key, value in comment.items():
                if isinstance(value, ObjectId):
                    processed_comment[key] = str(value)
                elif isinstance(value, datetime):
                    processed_comment[key] = value.isoformat()
                else:
                    processed_comment[key] = value

            # Get author name
            author = get_user_by_id(processed_comment['user_id'])
            if author:
                processed_comment['author_name'] = author['profile']['display_name']
                processed_comment['author_username'] = author['username']
            else:
                processed_comment['author_name'] = 'Unknown User'
                processed_comment['author_username'] = 'unknown'

            processed_comments.append(processed_comment)

        return jsonify(processed_comments)
    except Exception as e:
        print(f"❌ Error getting comments: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/posts/<post_id>/comments', methods=['POST'])
def api_add_comment(post_id):
    global current_user
    if not current_user:
        return jsonify({'error': 'Please login first'}), 401

    try:
        data = request.get_json()
        content = data.get('content', '').strip()

        if not content:
            return jsonify({'error': 'Comment content cannot be empty'}), 400

        comment_id = add_comment(ObjectId(current_user['_id']), ObjectId(post_id), content)
        print(f"✅ Comment added: {comment_id}")
        return jsonify({'success': True, 'message': 'Comment added successfully'})
    except Exception as e:
        print(f"❌ Error adding comment: {str(e)}")
        return jsonify({'error': str(e)}), 500


# Debug endpoint to see all users
@app.route('/api/debug/users')
def api_debug_users():
    users = list(users_col.find({}))
    for user in users:
        user['_id'] = str(user['_id'])
    return jsonify(users)


if __name__ == '__main__':
    # Ensure frontend and uploads directories exist
    if not os.path.exists('frontend'):
        os.makedirs('frontend')
        print("Created frontend directory")

    # Initialize test users
    initialize_test_users()

    print("Starting Flask server...")
    print("Access the application at: http://0.0.0.0:8000")
    print("Uploads folder:", os.path.abspath(UPLOAD_FOLDER))

    app.run(debug=True, host='0.0.0.0', port=8000, use_reloader=False)