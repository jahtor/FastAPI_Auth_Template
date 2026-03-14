# Шаблон RestAPI для регистрации/авторизации пользователей по email и GoogleID, YandexID

## Используемые библиотеки:

FastAPI, aiosqlite, SQLAlchemy, Fastapi-sso, pwdlib, itsdangerous

## Настройки в файле .env:

`GOOGLE_CLIENT_ID=your-google-client-id`

`GOOGLE_CLIENT_SECRET=your-google-secret`

`GOOGLE_REDIRECT_URI=http://your-host:8000/auth/google/callback`

`YANDEX_CLIENT_ID=your-yandex-client-id`

`YANDEX_CLIENT_SECRET=your-yandex-secret`

`YANDEX_REDIRECT_URI=http://your-host:8000/auth/yandex/callback`

`SECRET_KEY=your-secret-key-for-jwt-tokens`


## Эндпоинты:

### Email

`POST /auth/local/` - добавление пользователя по email

`POST /auth/local/token` - логин пользователя по email/password

`GET /auth/local/me` - проверка пользователя по токену

`GET /auth/local/activate` - Проверяет токен активации пользователя

### Google

`GET /auth/google/login` - Инициирует процесс входа через Google

`GET /auth/google/callback` - Обрабатывает callback от Google и возвращает токен доступа или активации

### Yandex

`GET /auth/yandex/login` - Инициирует процесс входа через Yandex

`GET /auth/yandex/callback` - Обрабатывает callback от Yandex и возвращает токен доступа или активации
