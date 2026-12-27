from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Problem, Topic, UserProgress

User = get_user_model()


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': ('apps.users.authentication.CookieJWTAuthentication',),
        'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.IsAuthenticatedOrReadOnly',),
        'DEFAULT_FILTER_BACKENDS': (
            'django_filters.rest_framework.DjangoFilterBackend',
            'rest_framework.filters.SearchFilter',
            'rest_framework.filters.OrderingFilter',
        ),
        'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
        'PAGE_SIZE': 20,
        'DEFAULT_THROTTLE_CLASSES': (),
    },
)
class DsaMilestone1Tests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_dsa')
        cls.user1 = User.objects.create_user(username='u1', email='u1@test.com', password='Password!123')
        cls.user2 = User.objects.create_user(username='u2', email='u2@test.com', password='Password!123')

    def test_seed_dsa_is_idempotent(self):
        call_command('seed_dsa')
        self.assertEqual(Topic.objects.count(), 6)
        self.assertEqual(Problem.objects.count(), 24)
        self.assertEqual(Problem.objects.filter(is_battle_ready=True).count(), 4)

    def test_topics_endpoint_returns_annotations(self):
        res = self.client.get(reverse('dsa-topics'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 6)
        self.assertEqual(res.data[0]['slug'], 'arrays')
        self.assertEqual(res.data[0]['total_problems'], 4)

    def test_problems_endpoint_filters_and_hides_hidden_cases(self):
        res = self.client.get(reverse('dsa-problems'), {'is_battle_ready': 'true'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['count'], 4)
        for problem in res.data['results']:
            self.assertNotIn('hidden_cases', problem)
            self.assertIn('sample_cases', problem)
            self.assertIn('topic', problem)

        filtered = self.client.get(
            reverse('dsa-problems'),
            {'topic__slug': 'arrays', 'search': 'Two Sum'},
        )
        self.assertEqual(filtered.status_code, status.HTTP_200_OK)
        self.assertEqual(filtered.data['count'], 1)
        self.assertEqual(filtered.data['results'][0]['title'], 'Two Sum')

    def test_progress_upsert_requires_auth_and_prevents_idor(self):
        problem = Problem.objects.get(title='Two Sum')
        url = reverse('dsa-progress-upsert', args=[problem.id])

        # Anonymous denied
        self.assertEqual(self.client.put(url, {'status': 'SOLVED'}, format='json').status_code, status.HTTP_401_UNAUTHORIZED)

        # Authenticated as user1; attempts to spoof user2 id in body
        self.client.force_authenticate(user=self.user1)
        res = self.client.put(
            url,
            {'user': self.user2.id, 'status': 'SOLVED', 'notes': 'Used hash map'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(res.data['solved_at'])

        # Progress belongs strictly to user1, never user2
        self.assertTrue(UserProgress.objects.filter(user=self.user1, problem=problem, status='SOLVED').exists())
        self.assertFalse(UserProgress.objects.filter(user=self.user2, problem=problem).exists())

        # PATCH updates notes without clearing solved_at
        patch_res = self.client.patch(url, {'notes': 'O(n) time'}, format='json')
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['notes'], 'O(n) time')
        self.assertIsNotNone(patch_res.data['solved_at'])

        # Authenticated topics view shows solved_count = 1 for arrays
        topics_res = self.client.get(reverse('dsa-topics'))
        self.assertEqual(topics_res.data[0]['solved_count'], 1)

    def test_pagination_across_two_pages(self):
        page1 = self.client.get(reverse('dsa-problems'))
        self.assertEqual(page1.status_code, status.HTTP_200_OK)
        self.assertEqual(page1.data['count'], 24)
        self.assertEqual(len(page1.data['results']), 20)
        self.assertIsNotNone(page1.data['next'])

        page2 = self.client.get(reverse('dsa-problems'), {'page': 2})
        self.assertEqual(page2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(page2.data['results']), 4)
        self.assertIsNone(page2.data['next'])

    def test_authenticated_problems_include_user_progress_without_n_plus_one(self):
        problem = Problem.objects.get(title='Two Sum')
        UserProgress.objects.create(
            user=self.user1,
            problem=problem,
            status=UserProgress.Status.SOLVED,
            notes='Hash map',
        )
        self.client.force_authenticate(user=self.user1)

        # Expect: 1 count + 1 problems+topic JOIN + 1 prefetched progress = 3 queries
        with self.assertNumQueries(3):
            res = self.client.get(reverse('dsa-problems'))

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        two_sum = next(p for p in res.data['results'] if p['title'] == 'Two Sum')
        self.assertEqual(two_sum['user_progress']['status'], 'SOLVED')
        self.assertEqual(two_sum['user_progress']['notes'], 'Hash map')

    def test_topics_cache_hit_and_invalidation(self):
        from django.core.cache import cache

        cache.clear()
        self.client.force_authenticate(user=self.user1)

        # First call populates cache
        res1 = self.client.get(reverse('dsa-topics'))
        self.assertEqual(res1.status_code, status.HTTP_200_OK)
        self.assertEqual(res1.data[0]['solved_count'], 0)

        # Second call hits cache (0 DB queries)
        with self.assertNumQueries(0):
            res2 = self.client.get(reverse('dsa-topics'))
        self.assertEqual(res2.data[0]['solved_count'], 0)

        # Updating progress invalidates the user's cache
        problem = Problem.objects.get(title='Two Sum')
        self.client.put(
            reverse('dsa-progress-upsert', args=[problem.id]),
            {'status': 'SOLVED'},
            format='json',
        )
        res3 = self.client.get(reverse('dsa-topics'))
        self.assertEqual(res3.data[0]['solved_count'], 1)

    def test_progress_invalid_problem_returns_404(self):
        self.client.force_authenticate(user=self.user1)
        res = self.client.put(
            reverse('dsa-progress-upsert', args=[999999]),
            {'status': 'SOLVED'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
