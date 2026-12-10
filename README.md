# AOKB CMS

Прототип сайта АОКБ с конструктором страниц. В `backend/` находится Django, в `frontend/` — сайт и редактор на Nuxt.

## Локальный запуск

Запустите Docker и откройте терминал в корне репозитория. Скопируйте шаблон настроек в `.env`.

```powershell
Copy-Item .env.example .env
```

В Bash та же команда выглядит так: `cp .env.example .env`.

Откройте `.env` и задайте пароль в `POSTGRES_PASSWORD`. Если у вас уже есть том PostgreSQL, укажите имя базы, имя пользователя и пароль, с которыми он был создан. Чтобы вход в CMS сохранялся после перезапуска Django, задайте свой `DJANGO_SECRET_KEY`. При пустом значении Django создаёт временный ключ.

```sh
docker compose up --build
```

В первый раз Django подготовит базу и добавит демонстрационную запись в `/api/pages/`. С чистой базой главная страница возвращает 404, пока вы не опубликуете её через CMS. [Открыть сайт](http://localhost:3001/)

### Вход в CMS

После запуска контейнеров откройте второй терминал в корне проекта. Выполните команду и введите логин и пароль, которые хотите использовать для входа.

```sh
docker compose exec backend sh -c 'printf "CMS username: "; read -r CMS_BOOTSTRAP_USERNAME; printf "CMS password: "; stty -echo; read -r CMS_BOOTSTRAP_PASSWORD; stty echo; printf "\n"; export CMS_BOOTSTRAP_USERNAME CMS_BOOTSTRAP_PASSWORD; python manage.py create_cms_admin'
```

Войдите с этими данными в [конструктор страниц](http://localhost:3001/builder).

Если меняете адрес или порт стенда, укажите в `.env` адрес из браузера без пути `/builder`. Например, для `http://cms.local:3010/builder`:

```dotenv
DJANGO_CSRF_TRUSTED_ORIGINS=http://cms.local:3010
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,backend,cms.local
```

Для CSRF важны схема, имя хоста и порт. В `DJANGO_ALLOWED_HOSTS` указываются только имена хостов, без схемы и порта. После изменения `.env` выполните `docker compose up -d backend`, чтобы Compose применил настройки.

Чтобы остановить стенд, выполните `docker compose down`. Учётная запись и страницы сохранятся в томе PostgreSQL.

## Медиафайлы

Логотипы, шрифты и другие файлы, которые поставляются с сайтом, лежат в `frontend/public/`.

Загрузки из CMS по умолчанию сохраняются в `storage/media/`. Compose подключает эту папку к `/app/media` внутри контейнера Django. Git её игнорирует.

Если нужно посмотреть уже наполненный сайт, подключите его базу PostgreSQL и укажите в `.env` путь к папке с её медиа. Пример для Windows:

```dotenv
AOKB_MEDIA_DIR="C:/Projects/WebProject_V1/storage/media"
```

Для новых загрузок каталог должен быть доступен контейнеру на запись. Адреса изображений на сайте сохраняют префикс `/media/`.
