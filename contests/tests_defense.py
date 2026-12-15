"""Тесты требований защиты: фильтр дат дашборда, пагинация личных разделов и рейтинга."""
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import Contest, Project, Criterion, Evaluation
from .roles import set_role, ROLE_PARTICIPANT, ROLE_EXPERT, ROLE_ORGANIZER, ROLE_MENTOR


def make_user(username, role=None):
    u = User.objects.create_user(username, password='TestPass123!', email=f'{username}@x.com')
    if role:
        set_role(u, role)
    return u


@override_settings(RATELIMIT_ENABLE=False,
                   CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}})
class DefenseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = make_user('orgD', ROLE_ORGANIZER)
        cls.exp = make_user('expD', ROLE_EXPERT)
        cls.mentor = make_user('mentorD', ROLE_MENTOR)
        cls.stud = make_user('studD', ROLE_PARTICIPANT)
        cls.contest = Contest.objects.create(name='CD', description='d',
            start_date=date.today(), end_date=date.today() + timedelta(days=30), organizer=cls.org)
        cls.cr = Criterion.objects.create(contest=cls.contest, name='K', max_score=10, weight=1)
        cls.proj = Project.objects.create(title='PD', summary='s', contest=cls.contest,
                                          participant=cls.stud, status='submitted')

    def setUp(self):
        cache.clear()

    def test_dashboard_date_filter(self):
        # старый проект вне диапазона: сдвигаем created_at на 400 дней назад
        old = Project.objects.create(title='OldD', summary='s', contest=self.contest,
                                     participant=self.stud, status='submitted')
        Project.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=400))
        self.client.force_login(self.org)
        df = date.today().isoformat()
        r = self.client.get(reverse('dashboard') + f'?date_from={df}')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['date_from'], df)
        self.assertEqual(r.context['stats']['projects'], 1)  # только свежий проект
        self.assertIsNone(cache.get('dashboard_stats'))     # при фильтре кэш не используется

    def test_dashboard_cache_without_filter(self):
        self.client.force_login(self.org)
        self.client.get(reverse('dashboard'))
        self.assertIsNotNone(cache.get('dashboard_stats'))

    def test_my_projects_pagination(self):
        for i in range(12):
            Project.objects.create(title=f'P{i}', summary='s', contest=self.contest,
                                   participant=self.stud, status='draft')
        self.client.force_login(self.stud)
        r = self.client.get(reverse('my_projects'))
        self.assertTrue(r.context['is_paginated'])
        self.assertEqual(len(r.context['projects']), 10)
        r2 = self.client.get(reverse('my_projects') + '?page=2')
        self.assertEqual(len(r2.context['projects']), 3)

    def test_my_evaluations_pagination(self):
        for i in range(12):
            cr = Criterion.objects.create(contest=self.contest, name=f'K{i}', max_score=10)
            Evaluation.objects.create(project=self.proj, expert=self.exp, criterion=cr, score=5)
        self.client.force_login(self.exp)
        r = self.client.get(reverse('my_evaluations'))
        self.assertTrue(r.context['is_paginated'])
        self.assertEqual(len(r.context['evaluations']), 10)

    def test_my_mentored_pagination(self):
        for i in range(11):
            Project.objects.create(title=f'M{i}', summary='s', contest=self.contest,
                                   participant=self.stud, mentor=self.mentor, status='submitted')
        self.client.force_login(self.mentor)
        r = self.client.get(reverse('my_mentored'))
        self.assertTrue(r.context['is_paginated'])
        self.assertEqual(len(r.context['projects']), 9)
        r2 = self.client.get(reverse('my_mentored') + '?page=2')
        self.assertEqual(len(r2.context['projects']), 2)

    def test_rating_pagination_and_cache(self):
        for i in range(12):
            u = make_user(f'ruser{i}', ROLE_PARTICIPANT)
            Project.objects.create(title=f'R{i}', summary='s', contest=self.contest,
                                   participant=u, status='submitted')
        r = self.client.get(reverse('rating'))
        self.assertTrue(r.context['is_paginated'])
        self.assertEqual(len(r.context['rows']), 10)
        self.assertIsNotNone(cache.get('rating_rows'))  # кэш заполнен
        r2 = self.client.get(reverse('rating') + '?page=2')
        self.assertEqual(r2.status_code, 200)
        self.assertGreaterEqual(len(r2.context['rows']), 1)
