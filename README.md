# АОКБ CMS: запуск из VS Code

В `backend/` находится Django, в `frontend/` — сайт и редактор Nuxt.
Команды ниже выполняются в терминале VS Code из папки `aokb-cms`.
Нужен запущенный Docker Desktop; Python, PyCharm и активация `.venv` не требуются.

## Настройки

Если `.env` ещё нет, скопируйте шаблон (не перезаписывайте существующие настройки):

```powershell
Copy-Item .env.example .env
```

Заполните `POSTGRES_PASSWORD` и постоянный случайный `DJANGO_SECRET_KEY`.
Пароль и ключ не коммитятся. Для генерации ключа можно использовать:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Если Python не установлен, задайте длинный случайный ключ через менеджер паролей.
`.env.example` содержит только шаблон, настоящие учётные данные хранятся в `.env`.

## Сейчас: существующая Website_BD на Windows

По умолчанию `compose.yaml` запускает только backend и frontend и подключается
к PostgreSQL на компьютере через `host.docker.internal:5432`.
В `.env` укажите существующие параметры, например:

```dotenv
POSTGRES_HOST=host.docker.internal
POSTGRES_PORT=5432
POSTGRES_DB=Website_BD
POSTGRES_USER=postgres
POSTGRES_PASSWORD=пароль_существующей_базы
AOKB_MEDIA_DIR=./backend/media
```

Уточните путь `AOKB_MEDIA_DIR`: он должен вести к фактической папке загруженных
изображений и документов этой базы. Для другой папки допускается абсолютный путь
с прямыми слешами, например `C:/Projects/WebProject_V1/storage/media`.
Дамп PostgreSQL не содержит эти файлы.

PostgreSQL должен быть запущен и разрешать подключение из Docker Desktop.
Если получена ошибка доступа, проверьте `listen_addresses`, правила `pg_hba.conf`
и брандмауэр. Разрешайте доступ только необходимой сети, с проверкой пароля;
не включайте `trust` и не открывайте базу всему интернету.

```powershell
docker compose up -d --build
```

При старте НЕ выполняются миграции, импорт или демонстрационное наполнение.
Если код требует новых миграций, сначала сделайте резервную копию базы,
посмотрите план и отдельно примените изменения:

```powershell
docker compose run --rm backend python manage.py migrate --plan
docker compose run --rm backend python manage.py migrate --noinput
```

При необходимости после этого выполните `docker compose restart backend`.
Если таблицы ещё не готовы, frontend может ожидать успешной проверки backend;
для первоначальной подготовки используйте команды `run`, приведённые ниже.

## Организация: отдельный сервер PostgreSQL

Используйте обычный `compose.yaml`. В `.env` задайте адрес сервера, порт,
имя базы и выделенного пользователя вместо параметров Windows.
Базу и права заранее готовит администратор PostgreSQL.
Для новой пустой базы примените миграции командой выше, затем запустите стенд.
Для восстановления существующих данных сначала выполните восстановление дампа,
затем проверьте и примените миграции соответствующей версии кода.

## Организация: новая PostgreSQL внутри Docker

Дополнительный файл `compose.database.yaml` добавляет PostgreSQL 16 и автоматически
переключает backend на `db:5432`. Внешний порт базы не публикуется.
В `.env` задайте имя новой базы, пользователя, пароль и папку для новых медиа,
например `AOKB_MEDIA_DIR=./storage/media`.

```powershell
docker compose -f compose.yaml -f compose.database.yaml up -d db
docker compose -f compose.yaml -f compose.database.yaml run --build --rm backend python manage.py migrate --noinput
docker compose -f compose.yaml -f compose.database.yaml up -d --build
```

В этом режиме добавляйте оба `-f` ко всем командам Compose, включая `logs`, `exec`
и `down`. Данные сохраняются в томе `aokb_pgdata`. Изменение пароля в `.env`
не меняет пароль в уже инициализированном томе: это отдельная операция в PostgreSQL.
Не используйте `down -v`, если данные нужно сохранить.

## Восстановление вашего дампа

Восстанавливайте дамп в отдельную пустую базу, до миграций и запуска приложения.
Сохраните исходный дамп и используйте совместимую версию PostgreSQL:
образ здесь — PostgreSQL 16; дамп более новой версии требует отдельной проверки
и, как правило, такой же или более новой версии сервера.
Не восстанавливайте поверх рабочей Website_BD.

Для PostgreSQL в Docker сначала выполните `up -d db` из предыдущего раздела.
Пример для custom-format дампа (замените путь и имя файла):

```powershell
docker compose -f compose.yaml -f compose.database.yaml cp "C:/Backups/Website_BD.dump" db:/tmp/restore.dump
docker compose -f compose.yaml -f compose.database.yaml exec db sh -c 'pg_restore --exit-on-error --no-owner --no-acl -U "$POSTGRES_USER" -d "$POSTGRES_DB" /tmp/restore.dump'
```

Для обычного SQL-файла скопируйте его аналогично и используйте:

```powershell
docker compose -f compose.yaml -f compose.database.yaml exec db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /tmp/restore.sql'
```

При ошибке остановитесь и выясните причину; не продолжайте миграции после
частичного восстановления. Внешнюю PostgreSQL восстанавливает администратор
через `pg_restore` или `psql` с параметрами целевого сервера.
После восстановления перенесите медиа, задайте `AOKB_MEDIA_DIR`, проверьте план
миграций, примените необходимые миграции и запустите приложение.
Учётные записи из полного дампа сохраняются; создание нового администратора
не требуется, если есть действующий доступ.

## Вход и работа

Сайт: http://localhost:3001/ — конструктор: http://localhost:3001/builder.
Пустая база не содержит опубликованной главной страницы: до её создания и
публикации сайт может возвращать 404. Автоматического `seed_demo` больше нет.

Для новой базы создайте администратора CMS после запуска backend. Команда
запрашивает данные внутри контейнера; пароль не записывается в историю терминала:

```powershell
docker compose exec backend sh -c 'printf "CMS username: "; read -r CMS_BOOTSTRAP_USERNAME; printf "CMS password: "; stty -echo; read -r CMS_BOOTSTRAP_PASSWORD; stty echo; printf "\n"; export CMS_BOOTSTRAP_USERNAME CMS_BOOTSTRAP_PASSWORD; python manage.py create_cms_admin'
```

В режиме базы Docker добавьте оба `-f`, как описано выше.
Просмотр журналов и остановка для внешней базы:

```powershell
docker compose logs --tail 100 backend
docker compose down
```

Этот Compose предназначен для локального стенда: Django работает через
`runserver`, включён DEBUG, сайт доступен только на localhost. Для публичного
сервера организации потребуется отдельная настройка промышленного запуска,
HTTPS, адресов сайта и отключение отладочного режима.

## Что хранить в Git

Коммитьте Compose-файлы, Dockerfile, `.env.example` и инструкции.
Не добавляйте `.env`, дампы, ключи и медиа. Дампы передавайте отдельно защищённым
способом. Полные резервные копии включают базу и загруженные файлы.

История интеграции конструктора: [отчёт](docs/BUILDER_INTEGRATION_2026-12-11.md).

Если порт 3001 занят, задайте AOKB_HTTP_PORT=3002 в .env и укажите порт 3002 в DJANGO_CSRF_TRUSTED_ORIGINS. После пересоздания контейнеров сайт будет доступен на http://localhost:3002/.

## Структура и хранение данных

См. [структуру рабочего проекта](docs/REPOSITORY_LAYOUT.md): исходники, локальное окружение, внешние данные и архив служебных материалов.

## Доступ к черновикам и демонстрационные данные

Docker работает с настроенной базой без демонстрационного режима и автоматического
наполнения. Команды `seed_demo` и `seed_centers_pilot` исключены из backend-образа.
Существующие данные не удаляются при запуске или пересборке.

Редактор использует `/api/cms/pages/` с сессией пользователя, проверкой ролей и CSRF.
Старые `/api/pages/` и `/api/pages/<id>/` доступны только для чтения с теми же
правами и форматом ответа CMS: автор видит собственные страницы, редактор — все.
Загрузка изображений и PDF требует входа и роли Editor или Administrator.
После обновления пересоберите образы: `docker compose up -d --build`.
