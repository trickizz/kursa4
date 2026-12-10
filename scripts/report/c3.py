
add(heading("2 Средства разработки"))
add(empty())
add(normal("Для реализации информационной системы выбраны следующие технологии и инструменты (таблица 7):"))
add(tcap("Таблица 7 – Технологии и инструменты"))
add(make_table([["Технология","Назначение","Обоснование выбора"],
 ["Python 3.10+","Язык серверной части","Выразительный синтаксис, богатая экосистема"],
 ["Django 5","Серверный фреймворк","ORM, миграции, аутентификация, CSRF-защита, админ-панель"],
 ["Django REST Framework","JSON API","Стандартизированный API, сериализаторы, ViewSet"],
 ["drf-spectacular","Документация API","Автогенерация OpenAPI-схемы и Swagger UI"],
 ["django-filter","Фильтрация API","Полноценные фильтры и пагинация в API"],
 ["PostgreSQL","СУБД","Надёжная промышленная СУБД для многопользовательской эксплуатации в Docker"],
 ["fpdf2","Генерация PDF","PDF-протокол итогов с кириллицей (DejaVu Sans)"],
 ["Bootstrap 5.3","Вёрстка интерфейса","Адаптивная сетка, готовые компоненты, иконки"],
 ["jQuery + Chart.js","Интерактивность, графики","AJAX-запросы, дашборд с диаграммами"],
 ["openpyxl","Экспорт XLSX","Выгрузка проектов и оценок в Excel"],
 ["Pillow","Изображения","Обложки проектов и автогенерация миниатюр"],
 ["django-ratelimit","Защита AJAX","Лимиты частоты голосов и комментариев"],
 ["Gunicorn","WSGI-сервер","Продакшен-запуск приложения, статика раздаётся Whitenoise внутри Django"],
 ["Docker","Развёртывание","Воспроизводимая среда, healthcheck сервисов"],
 ["ruff / coverage","Качество кода","Линтинг и измерение покрытия тестами"],
 ["Git / VS Code","Версии / среда разработки","Контроль изменений, бесплатная кроссплатформенная IDE"]],[2835,3402,3118]))
add(empty())
add(normal("Обоснование выбора Django: фреймворк предоставляет готовую админ-панель (с темой Jazzmin), что позволяет организаторам работать с данными без навыков программирования. Встроенная ORM и система миграций упрощают проектирование и изменение структуры базы данных. Django обеспечивает безопасность «из коробки»: CSRF-защита, экранирование HTML, защита от SQL-инъекций, хеширование паролей. По сравнению с микрофреймворками (Flask, FastAPI) Django даёт целостный набор компонентов, что сокращает время разработки и количество сторонних зависимостей."))
add(normal("Обоснование выбора DRF: единый JSON API необходим для интеграций и потенциального мобильного клиента; drf-spectacular автоматически строит интерактивную документацию Swagger, а django-filter и throttling обеспечивают фильтрацию и защиту от злоупотреблений. Сериализаторы DRF позволяют декларативно описывать представление моделей и валидацию входных данных."))
add(normal("Обоснование выбора PostgreSQL: промышленная СУБД обеспечивает надёжную многопользовательскую работу, транзакции и целостность данных при параллельных оценках и голосованиях. Подключение задаётся переменной окружения DATABASE_URL, а развёртывание выполняется командой docker compose up, поднимающей связку web + PostgreSQL. В отличие от файловых СУБД, PostgreSQL корректно обрабатывает конкурентные записи и поддерживает полнотекстовый поиск и JSON-поля на уровне СУБД."))
add(normal("Обоснование выбора Docker: контейнеризация гарантирует одинаковое окружение при разработке, тестировании и защите проекта; docker-compose поднимает связку web + PostgreSQL с проверками здоровья сервисов. Это устраняет расхождения между машиной разработчика и сервером и упрощает развёртывание."))
add(normal("Клиентские библиотеки выбраны по критерию простоты и распространённости: Bootstrap 5.3 даёт адаптивную сетку и готовые компоненты без сборки, jQuery упрощает AJAX-запросы, Chart.js используется для диаграмм дашборда. Такой набор не требует тяжёлого фронтенд-инструментария и собирается напрямую в шаблонах Django."))
add(empty())
add(heading("3 Разработка ИС"))
add(heading("3.1 Разработка БД"))
add(empty())
add(normal("База данных реализована средствами Django ORM: классы моделей описаны в файле contests/models.py, физическая схема создаётся миграциями. Подключение к СУБД PostgreSQL выполняется через django-environ по переменной окружения DATABASE_URL."))
add(normal("Листинг 1. Настройка подключения к базе данных в settings.py:"))
add(listing("DATABASES = {\n    'default': env.db('DATABASE_URL')\n}\n# .env: DATABASE_URL=postgres://kursa4:kursa4@db:5432/kursa4"))
add(normal("Листинг 2. Модель критерия оценки с весом (contests/models.py):"))
add(listing("class Criterion(models.Model):\n    contest = models.ForeignKey(Contest, on_delete=models.CASCADE,\n                                related_name='criteria')\n    name = models.CharField('Название критерия', max_length=100)\n    max_score = models.PositiveIntegerField('Максимальный балл')\n    weight = models.PositiveIntegerField('Вес', default=1)"))
add(normal("Листинг 3. Ограничение уникальности оценки в модели Evaluation:"))
add(listing("class Meta:\n    unique_together = ['project', 'expert', 'criterion']\n    indexes = [models.Index(fields=['project'])]"))
add(normal("Листинг 4. Модель снапшота итогов (contests/models.py):"))
add(listing("class ResultSnapshot(models.Model):\n    contest = models.OneToOneField(Contest, on_delete=models.CASCADE,\n                                   related_name='result_snapshot')\n    data = models.JSONField('Результаты', default=list)\n    created_at = models.DateTimeField(auto_now_add=True)"))
add(normal("Миграции создаются командой python manage.py makemigrations и применяются командой python manage.py migrate. Физическая модель разворачивается в PostgreSQL; при контейнерном запуске миграции применяются автоматически. Начальное наполнение демо-данными выполняет команда python manage.py seed_demo, создающая конкурсы, проекты, оценки, команды и достижения для демонстрации."))
add(empty())
add(heading("3.2 Разработка серверной части"))
add(empty())
add(normal("Серверная часть реализована на Django 5 и организована в два пакета: contest_project (настройки, корневые маршруты, WSGI) и contests (прикладная логика). Прикладной пакет разделён на модули: models.py (модели данных), views.py (представления), forms.py (формы с валидацией), api.py (REST API), services.py (бизнес-логика уведомлений, смены статусов, достижений), signals.py (инвалидация кэша и генерация миниатюр), pdf.py (PDF-протокол), utils.py (импорт/экспорт CSV), mixins.py и roles.py (разграничение прав по ролям), management/commands (служебные команды)."))
add(normal("Взвешенный итоговый балл проекта вычисляется методом модели: сумма оценок, нормированных на максимальный балл критерия и умноженных на вес критерия, делится на сумму весов и приводится к процентам."))
add(normal("Листинг 5. Расчёт взвешенного балла проекта (contests/models.py):"))
add(listing("def weighted_score_percent(self):\n    evaluations = self.evaluations.select_related('criterion')\n    if not evaluations:\n        return 0\n    total_w = sum(e.criterion.weight for e in evaluations)\n    if not total_w:\n        return 0\n    s = sum(e.score / e.criterion.max_score * e.criterion.weight\n            for e in evaluations if e.criterion.max_score)\n    return round(s / total_w * 100, 1)"))
add(normal("Подведение итогов защищено «гейтом полноты»: итоги можно подвести, только когда каждый проект конкурса оценён по всем критериям всеми закреплёнными экспертами. После подведения итогов создаётся снапшот результатов, а голоса и оценки замораживаются — как в веб-интерфейсе, так и в API."))
add(normal("Листинг 6. Возврат замороженных результатов в API (contests/api.py):"))
add(listing("@action(detail=True)\ndef results(self, request, pk=None):\n    contest = self.get_object()\n    if contest.results_finalized:\n        snapshot = getattr(contest, 'result_snapshot', None)\n        if snapshot is not None:\n            return Response({'contest': contest.name,\n                             'finalized': True,\n                             'results': snapshot.data})\n    ..."))
add(normal("Бизнес-логика вынесена в services.py: функция notify создаёт уведомления и отправляет e-mail, set_project_status меняет статус с записью в журнал аудита StatusChange, award выдаёт достижения. Инвалидация кэша дашборда и рейтинга выполняется сигналами post_save/post_delete, что гарантирует актуальность статистики."))
add(normal("Безопасность серверной части включает: разграничение прав по ролям (миксины и декораторы), CSRF-защиту форм и AJAX, лимиты частоты голосов и комментариев (django-ratelimit), throttling API (60 запросов/мин для анонимов, 240 для авторизованных), whitelist расширений загружаемых файлов, отдачу медиафайлов с заголовками Content-Disposition: attachment для не-растровых типов, X-Content-Type-Options: nosniff и защитой от обхода каталога."))
add(normal("REST API построен на ViewSet конкурсов, проектов и оценок; доступны голосование через API, профиль /api/me/, токен-аутентификация и интерактивная документация Swagger по адресу /api/docs/. Служебные команды close_expired, send_deadline_reminders и backup запускаются по расписанию (cron) для автозакрытия конкурсов, напоминаний о дедлайнах и резервного копирования."))
add(normal("Листинг 7. Ограничение частоты голосования (contests/views.py):"))
add(listing("@ratelimit(key='user', rate='10/m', method='POST', block=True)\n@require_POST\ndef vote_project(request, pk):\n    project = get_object_or_404(Project, pk=pk)\n    if project.contest.results_finalized:\n        return JsonResponse({'success': False,\n                             'message': 'Итоги подведены'}, status=400)\n    ..."))
add(empty())
