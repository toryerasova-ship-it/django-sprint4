# Блогикум. Часть 3. Доработка

Финальная версия учебного Django-проекта. Реализованы регистрация, вход и выход, профили, публикации, комментарии, изображения, пагинация, отложенные записи, страницы ошибок, статические страницы и файловая отправка писем.

## Запуск (Python 3.12)

Из корня репозитория:

```bash
python -m venv venv
```

Активируйте окружение: macOS/Linux — `source venv/bin/activate`, Windows PowerShell — `venv\Scripts\Activate.ps1`.

```bash
python -m pip install -r requirements.txt
python blogicum/manage.py migrate
python blogicum/manage.py loaddata db.json
python blogicum/manage.py createsuperuser
python blogicum/manage.py runserver
```

Загрузка учебных фикстур необязательна; выполняйте её один раз в новой базе. Адрес сайта: http://127.0.0.1:8000/. Админ-панель: http://127.0.0.1:8000/admin/. Создайте категорию и локацию в админке, если не загружали фикстуры.

## Проверка

```bash
python -m pytest
python blogicum/manage.py check
python blogicum/manage.py makemigrations --check --dry-run
```

В `tests/` сохранены исходные тесты Практикума и добавлен файл `test_exam_requirements.py` для требований зачёта. В приложении `blogicum/templates/` сохранены готовые HTML-шаблоны платформы без изменения. Отдельный шаблон `blogicum/template_overrides/includes/category_link.html` безопасно отображает публикацию после удаления её категории (SET_NULL). Фильтрация и подсчёт комментариев объединены в `posts_with_details`, а `post_detail` непосредственно выполняет два запроса при проверке доступности неавтору. Файлы CSS и изображений хранятся в `blogicum/assets/`; Django находит их через `STATICFILES_DIRS`. Собранная статика (`static/`), служебная статика (`static-dev/`), заготовка `html/`, база данных, загруженные изображения и письма исключены из Git.

Проект настроен для локальной учебной демонстрации, не для публичного развёртывания сервера.
