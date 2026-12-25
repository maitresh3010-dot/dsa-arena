from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


@override_settings(
    CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}},
    REST_FRAMEWORK={
        'DEFAULT_AUTHENTICATION_CLASSES': ('apps.users.authentication.CookieJWTAuthentication',),
        'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.IsAuthenticatedOrReadOnly',),
        'DEFAULT_THROTTLE_CLASSES': (),
    },
)
class AuthCookieTests(APITestCase):
    def test_register_sets_httponly_cookies_and_allows_me(self):
        response = self.client.post(
            reverse('auth-register'),
            {
                'username': 'coder1',
                'email': 'coder1@example.com',
                'password': 'StrongPassword!123',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['elo_rating'], 1200)
        self.assertEqual(response.data['current_streak'], 0)

        self.assertIn('access_token', response.cookies)
        self.assertIn('refresh_token', response.cookies)
        self.assertTrue(response.cookies['access_token']['httponly'])
        self.assertEqual(response.cookies['access_token']['samesite'], 'Lax')
        self.assertTrue(response.cookies['refresh_token']['httponly'])
        self.assertEqual(response.cookies['refresh_token']['samesite'], 'Lax')

        me_response = self.client.get(reverse('auth-me'))
        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data['username'], 'coder1')

    def test_login_and_logout_flow(self):
        User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='StrongPassword!123',
        )

        # Unauthenticated /me/ returns 401
        unauth_me = self.client.get(reverse('auth-me'))
        self.assertEqual(unauth_me.status_code, status.HTTP_401_UNAUTHORIZED)

        # Bad password fails
        bad_login = self.client.post(
            reverse('auth-login'),
            {'username': 'alice', 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(bad_login.status_code, status.HTTP_401_UNAUTHORIZED)

        # Good login sets cookies
        login_res = self.client.post(
            reverse('auth-login'),
            {'username': 'alice', 'password': 'StrongPassword!123'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', login_res.cookies)

        # Logout clears cookies
        logout_res = self.client.post(reverse('auth-logout'))
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.assertEqual(logout_res.cookies['access_token'].value, '')
        self.assertEqual(logout_res.cookies['refresh_token'].value, '')
