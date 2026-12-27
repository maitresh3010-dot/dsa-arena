from django.core.cache import cache
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import ProblemFilter
from .models import Problem, Topic, UserProgress
from .serializers import ProblemSerializer, TopicSerializer, UserProgressSerializer

TOPICS_CACHE_TTL = 60 * 10  # 10 minutes


def _topics_cache_key(user) -> str:
    if user and user.is_authenticated:
        return f'dsa:topics:user:{user.id}'
    return 'dsa:topics:anon'


class TopicListView(APIView):
    """
    GET /api/dsa/topics/
    Cached in Redis for 10 minutes, ordered by order_index, annotated with
    total_problems (and solved_count for authenticated users).
    """

    permission_classes = [AllowAny]

    @extend_schema(responses={200: TopicSerializer(many=True)})
    def get(self, request):
        cache_key = _topics_cache_key(request.user)
        try:
            cached_data = cache.get(cache_key)
        except Exception:
            cached_data = None
        if cached_data is not None:
            return Response(cached_data, status=status.HTTP_200_OK)

        queryset = Topic.objects.annotate(
            total_problems=Count('problems', distinct=True),
        )
        if request.user.is_authenticated:
            queryset = queryset.annotate(
                solved_count=Count(
                    'problems__user_progress',
                    filter=Q(
                        problems__user_progress__user=request.user,
                        problems__user_progress__status=UserProgress.Status.SOLVED,
                    ),
                    distinct=True,
                )
            )

        queryset = queryset.order_by('order_index', 'id')
        data = TopicSerializer(queryset, many=True).data
        try:
            cache.set(cache_key, data, timeout=TOPICS_CACHE_TTL)
        except Exception:
            pass
        return Response(data, status=status.HTTP_200_OK)


class ProblemListView(generics.ListAPIView):
    """
    GET /api/dsa/problems/
    Filterable by topic__slug, difficulty, platform, is_battle_ready, and search.
    Uses select_related('topic') to avoid N+1 queries and excludes hidden_cases.
    """

    permission_classes = [AllowAny]
    serializer_class = ProblemSerializer
    filterset_class = ProblemFilter
    search_fields = ['title', 'sub_topic']
    ordering_fields = ['id', 'title', 'difficulty']

    def get_queryset(self):
        qs = Problem.objects.select_related('topic').all()
        user = self.request.user
        if user.is_authenticated:
            qs = qs.prefetch_related(
                Prefetch(
                    'user_progress',
                    queryset=UserProgress.objects.filter(user=user),
                    to_attr='prefetched_progress',
                )
            )
        return qs


class UserProgressUpsertView(APIView):
    """
    PUT/PATCH /api/dsa/progress/<int:problem_id>/
    Authenticated only. Strictly binds user=request.user to prevent IDOR.
    """

    permission_classes = [IsAuthenticated]

    def _upsert(self, request, problem_id: int, partial: bool):
        problem = get_object_or_404(Problem, pk=problem_id)
        instance = UserProgress.objects.filter(
            user=request.user,
            problem=problem,
        ).first()

        if instance is None:
            serializer = UserProgressSerializer(data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            solved_at = (
                timezone.now()
                if serializer.validated_data.get('status') == UserProgress.Status.SOLVED
                else None
            )
            progress = serializer.save(
                user=request.user,
                problem=problem,
                solved_at=solved_at,
            )
            response_status = status.HTTP_201_CREATED
        else:
            previous_status = instance.status
            serializer = UserProgressSerializer(
                instance,
                data=request.data,
                partial=partial,
            )
            serializer.is_valid(raise_exception=True)
            new_status = serializer.validated_data.get('status', previous_status)
            extra_kwargs = {}
            if new_status == UserProgress.Status.SOLVED and previous_status != UserProgress.Status.SOLVED:
                extra_kwargs['solved_at'] = timezone.now()
            elif new_status != UserProgress.Status.SOLVED and previous_status == UserProgress.Status.SOLVED:
                extra_kwargs['solved_at'] = None
            progress = serializer.save(**extra_kwargs)
            response_status = status.HTTP_200_OK

        # Invalidate this user's cached topics so solved_count stays fresh
        try:
            cache.delete(_topics_cache_key(request.user))
        except Exception:
            pass
        return Response(UserProgressSerializer(progress).data, status=response_status)

    @extend_schema(request=UserProgressSerializer, responses={200: UserProgressSerializer, 201: UserProgressSerializer})
    def put(self, request, problem_id: int):
        return self._upsert(request, problem_id, partial=False)

    @extend_schema(request=UserProgressSerializer, responses={200: UserProgressSerializer, 201: UserProgressSerializer})
    def patch(self, request, problem_id: int):
        return self._upsert(request, problem_id, partial=True)
