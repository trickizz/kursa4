from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError


def _limit_size(file, mb):
    if file.size > mb * 1024 * 1024:
        raise ValidationError(f'Файл слишком большой (максимум {mb} МБ).')


def validate_cover_size(file):
    _limit_size(file, 5)


def validate_document_size(file):
    _limit_size(file, 10)


ALLOWED_DOC_EXT = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'csv',
                   'png', 'jpg', 'jpeg', 'gif', 'webp', 'zip', 'rar', '7z']


def validate_document_ext(file):
    ext = file.name.rsplit('.', 1)[-1].lower() if '.' in file.name else ''
    if ext not in ALLOWED_DOC_EXT:
        raise ValidationError('Недопустимый тип файла. Разрешены: ' + ', '.join(ALLOWED_DOC_EXT))


class Contest(models.Model):
    """Конкурс: сроки приёма заявок, этапы и критерии оценки с весами. После подведения итогов голоса и оценки замораживаются, результат фиксируется в ResultSnapshot."""
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание')
    start_date = models.DateField('Дата начала')
    end_date = models.DateField('Дата окончания')
    is_active = models.BooleanField('Активен', default=True)
    cover = models.ImageField('Обложка', upload_to='covers/', blank=True, null=True,
                              validators=[validate_cover_size])
    cover_thumb = models.ImageField('Миниатюра', upload_to='covers/thumbs/', blank=True, null=True)
    results_finalized = models.BooleanField('Итоги подведены', default=False)
    finalized_at = models.DateTimeField('Дата подведения итогов', blank=True, null=True)
    organizer = models.ForeignKey(User, on_delete=models.CASCADE,
                                  related_name='organized_contests',
                                  verbose_name='Организатор')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Конкурс'
        verbose_name_plural = 'Конкурсы'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('contest_detail', args=[self.pk])

    @property
    def is_open(self):
        return self.is_active and not self.results_finalized and self.end_date >= timezone.localdate()

    @property
    def days_left(self):
        return (self.end_date - timezone.localdate()).days

    def evaluation_progress(self):
        projects = list(self.projects.exclude(status='draft'))
        total = len(projects)
        done = sum(1 for p in projects if p.is_fully_evaluated())
        return {'done': done, 'total': total,
                'percent': round(done / total * 100) if total else 0}

    @property
    def can_finalize(self):
        progress = self.evaluation_progress()
        return (not self.results_finalized and progress['total'] > 0
                and progress['done'] == progress['total'])


class Stage(models.Model):
    """Этап конкурса с порядком и дедлайном (приём заявок, экспертиза, финал)."""
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE,
                                related_name='stages', verbose_name='Конкурс')
    name = models.CharField('Название этапа', max_length=100)
    order = models.PositiveIntegerField('Порядок')
    deadline = models.DateField('Дедлайн')
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Этап'
        verbose_name_plural = 'Этапы'
        ordering = ['order']

    def __str__(self):
        return f'{self.contest.name} — {self.name}'


class Project(models.Model):
    """Проект участника: жизненный цикл статусов, команда (M2M), теги, голоса. Счётчик votes денормализован для быстрого рейтинга и синхронизируется при голосовании."""
    STATUS_CHOICES = [
        ('draft', 'Черновик'),
        ('submitted', 'Подана'),
        ('under_review', 'На рассмотрении'),
        ('selected', 'Отобран'),
        ('in_progress', 'В работе'),
        ('completed', 'Завершён'),
        ('rejected', 'Отклонён'),
    ]

    title = models.CharField('Название проекта', max_length=200)
    summary = models.TextField('Краткое описание')
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE,
                                related_name='projects', verbose_name='Конкурс')
    participant = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='projects', verbose_name='Участник')
    mentor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True,
                               blank=True, related_name='mentored_projects',
                               verbose_name='Наставник')
    team = models.ManyToManyField(User, related_name='team_projects', blank=True,
                                  verbose_name='Команда')
    cover = models.ImageField('Обложка', upload_to='covers/', blank=True, null=True,
                              validators=[validate_cover_size])
    cover_thumb = models.ImageField('Миниатюра', upload_to='covers/thumbs/', blank=True, null=True)
    tags = models.ManyToManyField('Tag', related_name='projects', blank=True, verbose_name='Теги')
    status = models.CharField('Статус', max_length=20,
                              choices=STATUS_CHOICES, default='draft')
    votes = models.PositiveIntegerField('Голоса', default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Проект'
        verbose_name_plural = 'Проекты'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['contest', 'status']),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('project_detail', args=[self.pk])

    def average_score(self):
        evaluations = self.evaluations.all()
        if evaluations:
            return round(sum(e.score for e in evaluations) / evaluations.count(), 2)
        return 0

    def evaluations_count(self):
        return self.evaluations.count()

    def score_percent(self):
        evaluations = self.evaluations.select_related('criterion')
        if not evaluations:
            return 0
        total = sum(e.score / e.criterion.max_score * 100 for e in evaluations if e.criterion.max_score)
        return round(total / len(evaluations), 1)

    def weighted_score_percent(self):
        """Взвешенный итоговый балл проекта в процентах: оценка нормируется на max_score критерия, умножается на вес; сумма делится на сумму весов."""
        evaluations = self.evaluations.select_related('criterion')
        if not evaluations:
            return 0
        total_w = sum(e.criterion.weight for e in evaluations)
        if not total_w:
            return 0
        s = sum(e.score / e.criterion.max_score * e.criterion.weight
                for e in evaluations if e.criterion.max_score)
        return round(s / total_w * 100, 1)

    def is_fully_evaluated(self):
        """Гейт полноты: все критерии конкурса оценены всеми закреплёнными экспертами."""
        criteria_ids = set(self.contest.criteria.values_list('id', flat=True))
        if not criteria_ids:
            return False
        evaluated = set(self.evaluations.values_list('criterion_id', flat=True))
        if not criteria_ids.issubset(evaluated):
            return False
        for assignment in self.expert_assignments.all():
            done = set(self.evaluations.filter(expert=assignment.expert)
                       .values_list('criterion_id', flat=True))
            if not criteria_ids.issubset(done):
                return False
        return True

    def all_members(self):
        return [self.participant] + list(self.team.all())

    def is_member(self, user):
        return user.is_authenticated and (self.participant_id == user.pk or self.team.filter(pk=user.pk).exists())

    def is_editable_by_participant(self):
        """Участник может редактировать/подавать только черновик или отклонённый проект."""
        return self.status in ('draft', 'rejected')


class Criterion(models.Model):
    """Критерий оценки с весом: итоговый балл проекта — взвешенное среднее оценок."""
    contest = models.ForeignKey(Contest, on_delete=models.CASCADE,
                                related_name='criteria', verbose_name='Конкурс')
    name = models.CharField('Название критерия', max_length=100)
    max_score = models.PositiveIntegerField('Максимальный балл')
    weight = models.PositiveIntegerField('Вес', default=1)

    class Meta:
        verbose_name = 'Критерий'
        verbose_name_plural = 'Критерии'

    def __str__(self):
        return f'{self.contest.name} — {self.name} ({self.max_score})'


class Evaluation(models.Model):
    """Оценка эксперта по критерию. Уникальна в разрезе (проект, эксперт, критерий) — повторная оценка невозможна (unique_together)."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='evaluations', verbose_name='Проект')
    expert = models.ForeignKey(User, on_delete=models.CASCADE,
                               related_name='evaluations', verbose_name='Эксперт')
    criterion = models.ForeignKey(Criterion, on_delete=models.CASCADE,
                                  verbose_name='Критерий')
    score = models.PositiveIntegerField('Оценка')
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Оценка'
        verbose_name_plural = 'Оценки'
        unique_together = ['project', 'expert', 'criterion']
        indexes = [models.Index(fields=['project'])]

    def __str__(self):
        return f'{self.project.title} — {self.criterion.name}: {self.score}'


class Comment(models.Model):
    """Комментарий с ветками ответов (parent) и @упоминаниями пользователей."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='comments', verbose_name='Проект')
    author = models.ForeignKey(User, on_delete=models.CASCADE,
                               verbose_name='Автор')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, blank=True, null=True,
                               related_name='replies', verbose_name='Ответ на')
    text = models.TextField('Текст')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author.username} — {self.project.title[:20]}'


class Document(models.Model):
    """Документ проекта; whitelist расширений задаётся в forms.DocumentForm."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='documents', verbose_name='Проект')
    file = models.FileField(upload_to='documents/%Y/%m/%d/', verbose_name='Файл',
                            validators=[validate_document_size, validate_document_ext])
    description = models.CharField('Описание', max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Документ'
        verbose_name_plural = 'Документы'

    def __str__(self):
        return f'{self.project.title} — {self.description}'

class ProjectVote(models.Model):
    """Голос пользователя за проект: один пользователь — один голос."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='project_votes', verbose_name='Проект')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='project_votes', verbose_name='Пользователь')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'
        unique_together = ['project', 'user']

    def __str__(self):
        return f'{self.user.username} → {self.project.title}'


class Notification(models.Model):
    """Уведомление: колокольчик в шапке, живой счётчик по SSE, e-mail-дубль."""
    recipient = models.ForeignKey(User, on_delete=models.CASCADE,
                                  related_name='notifications', verbose_name='Получатель')
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True,
                              related_name='+', verbose_name='Инициатор')
    text = models.CharField('Текст', max_length=300)
    url = models.CharField('Ссылка', max_length=300, blank=True, default='')
    is_read = models.BooleanField('Прочитано', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['recipient', 'is_read'])]

    def __str__(self):
        return f'{self.recipient.username}: {self.text}'


class StatusChange(models.Model):
    """Журнал аудита смены статусов: кто, когда и с какого на какой изменил."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='status_history', verbose_name='Проект')
    old_status = models.CharField('Было', max_length=20, blank=True, default='')
    new_status = models.CharField('Стало', max_length=20)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True,
                                   related_name='+', verbose_name='Кто изменил')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Смена статуса'
        verbose_name_plural = 'История статусов'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['project'])]

    def get_old_display(self):
        return dict(Project.STATUS_CHOICES).get(self.old_status, '—')

    def get_new_display(self):
        return dict(Project.STATUS_CHOICES).get(self.new_status, self.new_status)


class ExpertAssignment(models.Model):
    """Назначение эксперта на проект; гейт полноты требует оценок всех закреплённых экспертов."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='expert_assignments', verbose_name='Проект')
    expert = models.ForeignKey(User, on_delete=models.CASCADE,
                               related_name='expert_assignments', verbose_name='Эксперт')
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True,
                                    related_name='+', verbose_name='Назначил')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Назначение эксперта'
        verbose_name_plural = 'Назначения экспертов'
        unique_together = ['project', 'expert']

    def progress(self):
        total = self.project.contest.criteria.count()
        done = Evaluation.objects.filter(project=self.project, expert=self.expert).count()
        return {'done': done, 'total': total,
                'percent': round(done / total * 100) if total else 0}


class TeamInvite(models.Model):
    """Приглашение в команду проекта: pending → accepted/declined."""
    STATUS_CHOICES = [('pending', 'Ожидает'), ('accepted', 'Принято'), ('declined', 'Отклонено')]
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='team_invites', verbose_name='Проект')
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='team_invites', verbose_name='Приглашённый')
    invited_by = models.ForeignKey(User, on_delete=models.CASCADE,
                                   related_name='+', verbose_name='Пригласил')
    status = models.CharField('Статус', max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Приглашение в команду'
        verbose_name_plural = 'Приглашения в команду'
        unique_together = ['project', 'user']


class Achievement(models.Model):
    """Справочник достижений; выдаются автоматически за действия на платформе."""
    code = models.SlugField('Код', unique=True)
    title = models.CharField('Название', max_length=100)
    description = models.CharField('Описание', max_length=200)
    icon = models.CharField('Иконка', max_length=40, default='bi-star')

    class Meta:
        verbose_name = 'Достижение'
        verbose_name_plural = 'Достижения'

    def __str__(self):
        return self.title


class UserAchievement(models.Model):
    """Выданное достижение пользователя; учитывается в очках рейтинга."""
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='achievements', verbose_name='Пользователь')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE,
                                    related_name='earned', verbose_name='Достижение')
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Достижение пользователя'
        verbose_name_plural = 'Достижения пользователей'
        unique_together = ['user', 'achievement']


class Tag(models.Model):
    """Тег проекта для фильтрации каталога."""
    name = models.CharField('Тег', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'
        ordering = ['name']

    def __str__(self):
        return self.name


class Appeal(models.Model):
    """Апелляция на оценку: open → accepted/rejected; решение принимает организатор."""
    STATUS_CHOICES = [('open', 'Открыта'), ('accepted', 'Удовлетворена'), ('rejected', 'Отклонена')]
    evaluation = models.ForeignKey(Evaluation, on_delete=models.CASCADE,
                                   related_name='appeals', verbose_name='Оценка')
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='appeals', verbose_name='Проект')
    author = models.ForeignKey(User, on_delete=models.CASCADE,
                               related_name='appeals', verbose_name='Автор')
    reason = models.TextField('Причина')
    status = models.CharField('Статус', max_length=10, choices=STATUS_CHOICES, default='open')
    resolution = models.TextField('Решение', blank=True, default='')
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True,
                                    related_name='+', verbose_name='Рассмотрел')
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = 'Апелляция'
        verbose_name_plural = 'Апелляции'
        ordering = ['-created_at']

    def __str__(self):
        return f'Апелляция #{self.pk} ({self.get_status_display()})'


class MentorTask(models.Model):
    """Задача чек-листа наставника для подопечного проекта."""
    project = models.ForeignKey(Project, on_delete=models.CASCADE,
                                related_name='mentor_tasks', verbose_name='Проект')
    mentor = models.ForeignKey(User, on_delete=models.CASCADE,
                               related_name='mentor_tasks', verbose_name='Наставник')
    text = models.CharField('Задача', max_length=200)
    done = models.BooleanField('Выполнено', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Задача наставника'
        verbose_name_plural = 'Задачи наставника'
        ordering = ['created_at']

    def __str__(self):
        return self.text


class ResultSnapshot(models.Model):
    """Неизменяемый снимок итогов конкурса (JSON) — «замороженный» протокол результатов."""
    contest = models.OneToOneField(Contest, on_delete=models.CASCADE,
                                   related_name='result_snapshot', verbose_name='Конкурс')
    data = models.JSONField('Результаты', default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Снапшот результатов'
        verbose_name_plural = 'Снапшоты результатов'
