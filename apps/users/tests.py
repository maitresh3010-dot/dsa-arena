from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.dsa.models import Problem, Topic

User = get_user_model()


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': ('apps.users.authentication.CookieJWTAuthentication',),
        'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.IsAuthenticatedOrReadOnly',),
        'DEFAULT_THROTTLE_CLASSES': (),
    },
)
class AuthSecurityAndCSRFTests(APITestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.topic = Topic.objects.create(title='Arrays', slug='arrays', order_index=1)
        self.problem = Problem.objects.create(
            topic=self.topic,
            title='Two Sum',
            difficulty=Problem.Difficulty.EASY,
            platform=Problem.Platform.LEETCODE,
        )

    def _get_csrf_token(self) -> str:
        res = self.client.get(reverse('auth-csrf'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('csrftoken', res.cookies)
        return res.cookies['csrftoken'].value

    def test_csrf_required_on_register_login_refresh_and_logout(self):
        # Register without CSRF -> 403
        reg_res = self.client.post(
            reverse('auth-register'),
            {'username': 'nocsrf', 'email': 'nocsrf@example.com', 'password': 'StrongPassword!123'},
            format='json',
        )
        self.assertEqual(reg_res.status_code, status.HTTP_403_FORBIDDEN)

        # Login without CSRF -> 403
        login_res = self.client.post(
            reverse('auth-login'),
            {'username': 'nocsrf', 'password': 'StrongPassword!123'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_403_FORBIDDEN)

        # Refresh without CSRF -> 403
        refresh_res = self.client.post(reverse('auth-refresh'))
        self.assertEqual(refresh_res.status_code, status.HTTP_403_FORBIDDEN)

        # Logout without CSRF -> 403
        logout_res = self.client.post(reverse('auth-logout'))
        self.assertEqual(logout_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_register_login_refresh_logout_with_valid_csrf(self):
        csrf_token = self._get_csrf_token()
        csrf_headers = {'HTTP_X_CSRFTOKEN': csrf_token}

        # Register sets HttpOnly SameSite=Lax JWT cookies
        reg_res = self.client.post(
            reverse('auth-register'),
            {'username': 'coder1', 'email': 'coder1@example.com', 'password': 'StrongPassword!123'},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(reg_res.data['elo_rating'], 1200)
        self.assertEqual(reg_res.data['current_streak'], 0)
        self.assertTrue(reg_res.cookies['access_token']['httponly'])
        self.assertEqual(reg_res.cookies['access_token']['samesite'], 'Lax')
        self.assertTrue(reg_res.cookies['refresh_token']['httponly'])
        self.assertEqual(reg_res.cookies['refresh_token']['samesite'], 'Lax')

        old_refresh = reg_res.cookies['refresh_token'].value

        # GET /api/auth/me/ works via cookie
        me_res = self.client.get(reverse('auth-me'))
        self.assertEqual(me_res.status_code, status.HTTP_200_OK)
        self.assertEqual(me_res.data['username'], 'coder1')

        # Cookie-authenticated unsafe request without CSRF fails -> 403
        progress_url = reverse('dsa-progress-upsert', args=[self.problem.id])
        no_csrf_put = self.client.put(progress_url, {'status': 'SOLVED'}, format='json')
        self.assertEqual(no_csrf_put.status_code, status.HTTP_403_FORBIDDEN)

        # Cookie-authenticated unsafe request WITH valid CSRF succeeds
        with_csrf_put = self.client.put(
            progress_url,
            {'status': 'SOLVED'},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(with_csrf_put.status_code, status.HTTP_201_CREATED)

        # Refresh with valid cookie rotates refresh token & issues a new access_token cookie
        refresh_res = self.client.post(reverse('auth-refresh'), **csrf_headers)
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', refresh_res.cookies)
        self.assertIn('refresh_token', refresh_res.cookies)
        self.assertTrue(refresh_res.cookies['access_token']['httponly'])
        self.assertEqual(refresh_res.cookies['access_token']['samesite'], 'Lax')
        rotated_refresh = refresh_res.cookies['refresh_token'].value
        self.assertNotEqual(rotated_refresh, old_refresh)
        self.assertTrue(BlacklistedToken.objects.filter(token__token=old_refresh).exists())

        # Replaying rotated old refresh token fails -> 401
        self.client.cookies['refresh_token'] = old_refresh
        self.assertEqual(
            self.client.post(reverse('auth-refresh'), **csrf_headers).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Logout with the active rotated refresh token blacklists it and clears cookies
        self.client.cookies['refresh_token'] = rotated_refresh
        logout_res = self.client.post(reverse('auth-logout'), **csrf_headers)
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.assertEqual(logout_res.cookies['access_token'].value, '')
        self.assertEqual(logout_res.cookies['refresh_token'].value, '')
        self.assertTrue(BlacklistedToken.objects.filter(token__token=rotated_refresh).exists())

        # Replaying blacklisted refresh token after logout fails -> 401
        self.client.cookies['refresh_token'] = rotated_refresh
        replay_res = self.client.post(reverse('auth-refresh'), **csrf_headers)
        self.assertEqual(replay_res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_and_expired_access_and_refresh_tokens(self):
        user = User.objects.create_user(
            username='tokentester',
            email='token@example.com',
            password='StrongPassword!123',
        )
        csrf_token = self._get_csrf_token()
        csrf_headers = {'HTTP_X_CSRFTOKEN': csrf_token}

        # Invalid access token
        self.client.cookies['access_token'] = 'not-a-valid-jwt'
        self.assertEqual(self.client.get(reverse('auth-me')).status_code, status.HTTP_401_UNAUTHORIZED)

        # Expired access token
        expired_access = AccessToken.for_user(user)
        expired_access.set_exp(lifetime=-timedelta(minutes=5))
        self.client.cookies['access_token'] = str(expired_access)
        self.assertEqual(self.client.get(reverse('auth-me')).status_code, status.HTTP_401_UNAUTHORIZED)

        # Missing refresh cookie
        del self.client.cookies['access_token']
        self.assertEqual(
            self.client.post(reverse('auth-refresh'), **csrf_headers).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Invalid refresh token
        self.client.cookies['refresh_token'] = 'invalid-refresh-jwt'
        self.assertEqual(
            self.client.post(reverse('auth-refresh'), **csrf_headers).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Expired refresh token
        expired_refresh = RefreshToken.for_user(user)
        expired_refresh.set_exp(lifetime=-timedelta(days=1))
        self.client.cookies['refresh_token'] = str(expired_refresh)
        self.assertEqual(
            self.client.post(reverse('auth-refresh'), **csrf_headers).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_inactive_user_rejected_everywhere(self):
        user = User.objects.create_user(
            username='inactive_u',
            email='inactive@example.com',
            password='StrongPassword!123',
        )
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        # Deactivate user after tokens were issued
        user.is_active = False
        user.save(update_fields=['is_active'])

        csrf_token = self._get_csrf_token()
        csrf_headers = {'HTTP_X_CSRFTOKEN': csrf_token}

        # Login rejected
        login_res = self.client.post(
            reverse('auth-login'),
            {'username': 'inactive_u', 'password': 'StrongPassword!123'},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(login_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Existing access cookie rejected on /me/
        self.client.cookies['access_token'] = str(access)
        self.assertEqual(self.client.get(reverse('auth-me')).status_code, status.HTTP_401_UNAUTHORIZED)

        # Existing refresh cookie rejected on /refresh/
        del self.client.cookies['access_token']
        self.client.cookies['refresh_token'] = str(refresh)
        self.assertEqual(
            self.client.post(reverse('auth-refresh'), **csrf_headers).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_authentication_failures(self):
        User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword!123',
        )
        csrf_token = self._get_csrf_token()
        csrf_headers = {'HTTP_X_CSRFTOKEN': csrf_token}

        # Unauthenticated /me/ -> 401
        self.assertEqual(self.client.get(reverse('auth-me')).status_code, status.HTTP_401_UNAUTHORIZED)

        # Wrong password -> 401
        bad_login = self.client.post(
            reverse('auth-login'),
            {'username': 'alice', 'password': 'wrong'},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(bad_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Missing credentials -> 400
        missing_creds = self.client.post(
            reverse('auth-login'),
            {},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(missing_creds.status_code, status.HTTP_400_BAD_REQUEST)


    def test_duplicate_email_and_password_validators(self):
        csrf_token = self._get_csrf_token()
        csrf_headers = {'HTTP_X_CSRFTOKEN': csrf_token}

        User.objects.create_user(
            username='existing',
            email='dup@example.com',
            password='StrongPassword!123',
        )

        # Case-insensitive duplicate email rejected
        dup_res = self.client.post(
            reverse('auth-register'),
            {'username': 'other', 'email': 'DUP@example.com', 'password': 'UniqueStrong!987'},
            format='json',
            **csrf_headers,
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', dup_res.data)

        # Common, numeric, short, and similar passwords rejected
        for bad_username, bad_password in [
            ('u_common', 'password123'),
            ('u_numeric', '9876543210'),
            ('u_short', 'Ab1!'),
            ('superunique', 'superunique123'),
        ]:
            res = self.client.post(
                reverse('auth-register'),
                {
                    'username': bad_username,
                    'email': f'{bad_username}@example.com',
                    'password': bad_password,
                },
                format='json',
                **csrf_headers,
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST, msg=f'Failed for {bad_password}')
            self.assertIn('password', res.data)


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
)
class ThrottleRuntimeTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def tearDown(self):
        from django.core.cache import cache

        cache.clear()

    def test_throttle_rates_match_specification(self):
        rates = settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']
        self.assertEqual(rates['anon'], '20/min')
        self.assertEqual(rates['user'], '100/min')

    def test_anon_throttle_returns_429_after_20_requests(self):
        url = reverse('auth-csrf')
        for _ in range(20):
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_200_OK)
        blocked = self.client.get(url)
        self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_user_throttle_returns_429_after_100_requests(self):
        user = User.objects.create_user(
            username='throttled_u',
            email='throttled@example.com',
            password='StrongPassword!123',
        )
        self.client.force_authenticate(user=user)
        url = reverse('auth-me')
        for _ in range(100):
            res = self.client.get(url)
            self.assertEqual(res.status_code, status.HTTP_200_OK)
        blocked = self.client.get(url)
        self.assertEqual(blocked.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
