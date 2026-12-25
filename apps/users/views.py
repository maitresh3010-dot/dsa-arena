from django.conf import settings
from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer


def _set_auth_cookies(response: Response, refresh: RefreshToken) -> None:
    """Attach JWT access and refresh tokens as HttpOnly, SameSite=Lax cookies."""
    jwt_settings = settings.SIMPLE_JWT
    access_cookie = jwt_settings['AUTH_COOKIE_ACCESS']
    refresh_cookie = jwt_settings['AUTH_COOKIE_REFRESH']
    common_kwargs = {
        'httponly': jwt_settings['AUTH_COOKIE_HTTP_ONLY'],
        'samesite': jwt_settings['AUTH_COOKIE_SAMESITE'],
        'secure': jwt_settings['AUTH_COOKIE_SECURE'],
        'path': '/',
    }
    response.set_cookie(
        key=access_cookie,
        value=str(refresh.access_token),
        max_age=int(jwt_settings['ACCESS_TOKEN_LIFETIME'].total_seconds()),
        **common_kwargs,
    )
    response.set_cookie(
        key=refresh_cookie,
        value=str(refresh),
        max_age=int(jwt_settings['REFRESH_TOKEN_LIFETIME'].total_seconds()),
        **common_kwargs,
    )


def _clear_auth_cookies(response: Response) -> None:
    jwt_settings = settings.SIMPLE_JWT
    response.delete_cookie(jwt_settings['AUTH_COOKIE_ACCESS'], path='/', samesite=jwt_settings['AUTH_COOKIE_SAMESITE'])
    response.delete_cookie(jwt_settings['AUTH_COOKIE_REFRESH'], path='/', samesite=jwt_settings['AUTH_COOKIE_SAMESITE'])


class RegisterView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=RegisterSerializer, responses={201: UserSerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        response = Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        _set_auth_cookies(response, refresh)
        return response


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=LoginSerializer, responses={200: UserSerializer})
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request=request,
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        response = Response(UserSerializer(user).data, status=status.HTTP_200_OK)
        _set_auth_cookies(response, refresh)
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={200: None})
    def post(self, request):
        refresh_cookie = settings.SIMPLE_JWT['AUTH_COOKIE_REFRESH']
        raw_refresh = request.COOKIES.get(refresh_cookie)
        if raw_refresh:
            try:
                token = RefreshToken(raw_refresh)
                token.blacklist()
            except TokenError:
                pass

        response = Response({'detail': 'Logged out successfully.'}, status=status.HTTP_200_OK)
        _clear_auth_cookies(response)
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
