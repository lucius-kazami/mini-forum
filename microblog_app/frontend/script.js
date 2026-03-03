// API функции для связи с бэкендом
const API_BASE = 'http://127.0.0.1:8000/api';
// API функции для связи с бэкендом
// API функции для связи с бэкендом
async function apiRequest(endpoint, options = {}) {
    try {
        console.log(`🔄 API request: ${endpoint}`);

        // Всегда добавляем /api если endpoint не начинается с него
        if (!endpoint.startsWith('/api/') &&
            !endpoint.startsWith('/uploads/') &&
            !endpoint.startsWith('/login') &&
            !endpoint.startsWith('/user') &&
            !endpoint.startsWith('/feed') &&
            !endpoint.startsWith('/posts/') &&
            !endpoint.startsWith('/logout')) {
            endpoint = '/api' + endpoint;
        }

        const url = `http://127.0.0.1:8000${endpoint}`;
        console.log(`🔗 Full URL: ${url}`);

        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        });

        if (!response.ok) {
            const errorText = await response.text();
            console.error('❌ API error:', errorText);
            let errorData;
            try {
                errorData = JSON.parse(errorText);
            } catch {
                errorData = { error: errorText };
            }
            throw new Error(errorData.error || `HTTP error! status: ${response.status}`);
        }

        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            const result = await response.json();
            console.log('✅ API response:', result);
            return result;
        } else {
            return { success: true };
        }
    } catch (error) {
        console.error('❌ API request failed:', error);
        throw error;
    }
}

// Функции для работы с пользователями
async function loginUser(username) {
    return await apiRequest('/login', {
        method: 'POST',
        body: JSON.stringify({ username })
    });
}

async function getCurrentUser() {
    return await apiRequest('/user');
}

async function logoutUser() {
    return await apiRequest('/logout', {
        method: 'POST'
    });
}

// Функции для работы с постами
async function createPost(content, imageFile = null) {
    if (imageFile) {
        // Если есть файл, используем FormData
        const formData = new FormData();
        formData.append('content', content);
        formData.append('image', imageFile);

        try {
            console.log('📝 Creating post with image...');
            const response = await fetch('http://127.0.0.1:8000/api/posts', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(errorText);
            }

            return await response.json();
        } catch (error) {
            console.error('❌ Error creating post with image:', error);
            throw error;
        }
    } else {
        // Без файла - используем обычный запрос
        if (!content.trim()) {
            throw new Error('Жазба мазмұны бос болмауы керек');
        }

        return await apiRequest('/posts', {
            method: 'POST',
            body: JSON.stringify({ content })
        });
    }
}

async function getFeed() {
    return await apiRequest('/feed');
}

async function likePost(postId) {
    return await apiRequest(`/posts/${postId}/like`, {
        method: 'POST'
    });
}

async function repostPost(postId) {
    return await apiRequest(`/posts/${postId}/repost`, {
        method: 'POST'
    });
}

// Функции для работы с комментариями
async function getComments(postId) {
    return await apiRequest(`/posts/${postId}/comments`);
}

async function addComment(postId, content) {
    return await apiRequest(`/posts/${postId}/comments`, {
        method: 'POST',
        body: JSON.stringify({ content })
    });
}
// Переменные состояния
let currentUser = null;
let posts = [];
let currentTheme = localStorage.getItem('theme') || 'light';
let currentImageFile = null;

// Элементы DOM
const loginScreen = document.getElementById('login-screen');
const mainScreen = document.getElementById('main-screen');
const usernameInput = document.getElementById('username');
const loginBtn = document.getElementById('login-btn');
const logoutBtn = document.getElementById('logout-btn');
const userAvatar = document.getElementById('user-avatar');
const userName = document.getElementById('user-name');
const userUsername = document.getElementById('user-username');
const postContent = document.getElementById('post-content');
const createPostBtn = document.getElementById('create-post-btn');
const feed = document.getElementById('feed');
const themeToggle = document.getElementById('theme-toggle');
const imageInput = document.getElementById('image-input');
const imagePreview = document.getElementById('image-preview');
const uploadBtn = document.getElementById('upload-btn');
const removeImageBtn = document.getElementById('remove-image-btn');

// Функции для работы с UI
function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    document.body.appendChild(notification);

    setTimeout(() => {
        notification.remove();
    }, 3000);
}

function showMainScreen() {
    loginScreen.classList.add('hidden');
    mainScreen.classList.remove('hidden');
}

function showLoginScreen() {
    mainScreen.classList.add('hidden');
    loginScreen.classList.remove('hidden');
}

function updateUserInfo() {
    if (currentUser) {
        const displayName = currentUser.profile?.display_name || currentUser.username;
        userAvatar.textContent = displayName.charAt(0).toUpperCase();
        userName.textContent = displayName;
        userUsername.textContent = `@${currentUser.username}`;
    }
}

function toggleTheme() {
    const newTheme = currentTheme === 'light' ? 'dark' : 'light';
    applyTheme(newTheme);
}

function handleImageUpload(event) {
    const file = event.target.files[0];
    if (file) {
        if (file.size > 5 * 1024 * 1024) {
            showNotification('Сурет 5MB-тан аз болуы керек', 'error');
            return;
        }

        const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'];
        if (!allowedTypes.includes(file.type)) {
            showNotification('Тек суреттер рұқсат етілген: JPG, PNG, GIF', 'error');
            return;
        }

        currentImageFile = file;

        const reader = new FileReader();
        reader.onload = function(e) {
            imagePreview.src = e.target.result;
            imagePreview.style.display = 'block';
            if (removeImageBtn) {
                removeImageBtn.style.display = 'inline-block';
            }
        };
        reader.readAsDataURL(file);

        showNotification('Сурет жүктелді', 'success');
    }
}

function clearImagePreview() {
    imagePreview.style.display = 'none';
    imagePreview.src = '';
    currentImageFile = null;
    imageInput.value = '';
    if (removeImageBtn) {
        removeImageBtn.style.display = 'none';
    }
}

async function renderPosts() {
    feed.innerHTML = '';

    if (posts.length === 0) {
        feed.innerHTML = '<p style="text-align: center; color: var(--text-secondary);">Көрсету үшін жазбалар жоқ</p>';
        return;
    }

    for (const post of posts) {
        const postElement = document.createElement('div');
        postElement.className = 'post';
        const postDate = new Date(post.created_at).toLocaleString('kk-KZ');

        // Рендерим пост без комментариев сначала
        postElement.innerHTML = `
            <div class="post-header">
                <div class="avatar">${post.author_name?.charAt(0) || 'П'}</div>
                <div>
                    <div class="post-author">${post.author_name || 'Белгісіз автор'}</div>
                    <div class="post-time">${postDate}</div>
                </div>
            </div>
            ${post.content ? `<div class="post-content">${post.content}</div>` : ''}
            ${post.image_url ? `
                <img src="http://127.0.0.1:8000${post.image_url}" class="post-image">
            ` : ''}
            <div class="post-stats">
                <span>❤️ ${post.stats?.likes_count || 0}</span>
                <span>🔄 ${post.stats?.reposts_count || 0}</span>
                <span>💬 ${post.stats?.comments_count || 0}</span>
            </div>
            <div class="post-actions">
                <button class="action-btn" onclick="handleLike('${post._id}')">❤️ Ұнату</button>
                <button class="action-btn" onclick="handleRepost('${post._id}')">🔄 Репост</button>
                <button class="action-btn" onclick="toggleComments('${post._id}')">💬 Пікір</button>
            </div>
            <div id="comments-${post._id}" class="comments-section" style="display: none;">
                <div class="add-comment">
                    <input type="text" id="comment-input-${post._id}" class="comment-input" placeholder="Пікіріңізді жазыңыз...">
                    <button class="action-btn" onclick="submitComment('${post._id}')">Жіберу</button>
                </div>
                <div id="comments-list-${post._id}" class="comments-list">
                    <!-- Комментарии будут загружены позже -->
                </div>
            </div>
        `;

        feed.appendChild(postElement);
    }
}

// Функции для комментариев
async function toggleComments(postId) {
    const commentsSection = document.getElementById(`comments-${postId}`);
    const commentsList = document.getElementById(`comments-list-${postId}`);

    if (commentsSection.style.display === 'none') {
        commentsSection.style.display = 'block';

        try {
            const comments = await getComments(postId);

            if (comments.length === 0) {
                commentsList.innerHTML = '<p style="text-align: center; color: var(--text-secondary);">Әлі пікірлер жоқ</p>';
                return;
            }

            commentsList.innerHTML = comments.map(comment => `
                <div class="comment">
                    <div class="comment-header">
                        <strong>${comment.author_name || 'Пайдаланушы'}</strong>
                        <span class="comment-time">${new Date(comment.created_at).toLocaleString('kk-KZ')}</span>
                    </div>
                    <div class="comment-content">${comment.content}</div>
                </div>
            `).join('');
        } catch (error) {
            console.error('Комментарийлерді жүктеу қатесі:', error);
            commentsList.innerHTML = '<p style="text-align: center; color: var(--error-color);">Пікірлерді жүктеу қатесі</p>';
        }
    } else {
        commentsSection.style.display = 'none';
    }
}

async function submitComment(postId) {
    const commentInput = document.getElementById(`comment-input-${postId}`);
    const content = commentInput.value.trim();

    if (!content) {
        showNotification('Пікір бос болмауы керек', 'error');
        return;
    }

    if (!currentUser) {
        showNotification('Алдымен жүйеге кіріңіз', 'error');
        return;
    }

    try {
        await addComment(postId, content);
        commentInput.value = '';
        showNotification('Пікір қосылды!', 'success');

        // Перезагружаем комментарии
        const commentsList = document.getElementById(`comments-list-${postId}`);
        const comments = await getComments(postId);

        if (comments.length === 0) {
            commentsList.innerHTML = '<p style="text-align: center; color: var(--text-secondary);">Әлі пікірлер жоқ</p>';
            return;
        }

        commentsList.innerHTML = comments.map(comment => `
            <div class="comment">
                <div class="comment-header">
                    <strong>${comment.author_name || 'Пайдаланушы'}</strong>
                    <span class="comment-time">${new Date(comment.created_at).toLocaleString('kk-KZ')}</span>
                </div>
                <div class="comment-content">${comment.content}</div>
            </div>
        `).join('');

        // Обновляем список постов
        posts = await getFeed();
        await renderPosts();
    } catch (error) {
        showNotification(error.message || 'Пікір қосу қатесі', 'error');
    }
}

// Основные обработчики событий
loginBtn.addEventListener('click', async () => {
    const username = usernameInput.value.trim();

    if (!username) {
        showNotification('Пайдаланушы атын енгізіңіз', 'error');
        return;
    }

    try {
        showNotification('Жүйеге кіру...', 'success');
        const user = await loginUser(username);
        currentUser = user;
        updateUserInfo();
        showMainScreen();
        posts = await getFeed();
        await renderPosts();
        usernameInput.value = '';
        showNotification(`Қош келдіңіз, ${user.profile.display_name}!`, 'success');
    } catch (error) {
        showNotification(error.message || 'Кіру қатесі', 'error');
    }
});

usernameInput.addEventListener('keypress', (event) => {
    if (event.key === 'Enter') {
        loginBtn.click();
    }
});

createPostBtn.addEventListener('click', async () => {
    const content = postContent.value.trim();

    if (!content && !currentImageFile) {
        showNotification('Жазба бос болмауы керек', 'error');
        return;
    }

    try {
        await createPost(content, currentImageFile);
        postContent.value = '';
        clearImagePreview();
        posts = await getFeed();
        await renderPosts();
        showNotification('Жазба жарияланды!', 'success');
    } catch (error) {
        showNotification(error.message || 'Жазба жасау қатесі', 'error');
    }
});

logoutBtn.addEventListener('click', async () => {
    try {
        await logoutUser();
        currentUser = null;
        posts = [];
        showLoginScreen();
        showNotification('Сіз жүйеден шықтыңыз', 'success');
    } catch (error) {
        showNotification('Шығу қатесі', 'error');
    }
});

themeToggle.addEventListener('click', toggleTheme);
uploadBtn.addEventListener('click', () => imageInput.click());
imageInput.addEventListener('change', handleImageUpload);
removeImageBtn.addEventListener('click', clearImagePreview);

// Глобальные функции
window.handleLike = async (postId) => {
    if (!currentUser) {
        showNotification('Алдымен жүйеге кіріңіз', 'error');
        return;
    }
    try {
        const result = await likePost(postId);
        showNotification(result.message, 'success');
        posts = await getFeed();
        await renderPosts();
    } catch (error) {
        showNotification(error.message || 'Ұнату қатесі', 'error');
    }
};

window.handleRepost = async (postId) => {
    if (!currentUser) {
        showNotification('Алдымен жүйеге кіріңіз', 'error');
        return;
    }
    try {
        await repostPost(postId);
        posts = await getFeed();
        await renderPosts();
        showNotification('Жазба репостталды!', 'success');
    } catch (error) {
        showNotification(error.message || 'Репост қатесі', 'error');
    }
};

window.toggleComments = toggleComments;
window.submitComment = submitComment;

// Инициализация
document.addEventListener('DOMContentLoaded', async () => {
    applyTheme(currentTheme);
    try {
        const user = await getCurrentUser();
        if (user) {
            currentUser = user;
            updateUserInfo();
            showMainScreen();
            posts = await getFeed();
            await renderPosts();
        }
    } catch (error) {
        console.log('Белсенді пайдаланушы сессиясы жоқ');
    }
});