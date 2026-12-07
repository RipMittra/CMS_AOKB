# AOKB CMS

Прототип сайта и редактора страниц АОКБ. Бэкенд Django находится в `backend/`, фронтенд Nuxt — в `frontend/`.

## Локальный запуск

Понадобятся Docker и Docker Compose. В корне репозитория создайте `.env` из шаблона.

```powershell
Copy-Item .env.example .env
```

Для Bash используйте `cp .env.example .env`. Впишите в `.env` пароль для локальной PostgreSQL в поле `POSTGRES_PASSWORD`. При использовании существующего тома укажите данные, с которыми PostgreSQL была инициализирована. Необходимый для сохранения подписанных сессий между перезапусками `DJANGO_SECRET_KEY` можно задать отдельно. При пустом значении Django создаёт временный ключ.

```sh
docker compose up --build
```

Откройте [конструктор страниц](http://localhost:3001/builder). При первом запуске Django применяет миграции и создаёт демонстрационную запись в локальном API `/api/pages/`. У чистой базы нет опубликованной главной страницы, поэтому [сайт](http://localhost:3001/) возвращает 404 до публикации главной через CMS.

Для входа в CMS создайте администратора командой Django внутри контейнера. Введите собственные имя пользователя и пароль по приглашению оболочки.

```sh
docker compose exec backend sh -c 'printf "CMS username: "; read -r CMS_BOOTSTRAP_USERNAME; printf "CMS password: "; stty -echo; read -r CMS_BOOTSTRAP_PASSWORD; stty echo; printf "\n"; export CMS_BOOTSTRAP_USERNAME CMS_BOOTSTRAP_PASSWORD; python manage.py create_cms_admin'
```

Compose предназначен для локальной демонстрации. PostgreSQL хранит данные в томе Compose. Для остановки контейнеров используйте `docker compose down`.

## Медиафайлы

Логотипы, шрифты и изображения, которые поставляются с сайтом, хранятся в `frontend/public/` и входят в репозиторий.

Django записывает файлы, загруженные через CMS, в `/app/media` внутри контейнера. Compose подключает к нему каталог на компьютере. По умолчанию это `./storage/media`, каталог исключён из Git.

Для проверки существующего наполнения подключите соответствующие данные PostgreSQL и задайте в `.env` путь к их каталогу медиа. Например, на Windows:

```dotenv
AOKB_MEDIA_DIR="C:/Projects/WebProject_V1/storage/media"
```

Для новых загрузок каталог должен быть доступен контейнеру на запись. Адреса изображений на сайте сохраняют префикс `/media/`.
