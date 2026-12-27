from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Problem, Topic, UserProgress


class TopicSerializer(serializers.ModelSerializer):
    total_problems = serializers.IntegerField(read_only=True)
    solved_count = serializers.IntegerField(read_only=True, required=False, default=0)

    class Meta:
        model = Topic
        fields = (
            'id',
            'title',
            'slug',
            'description',
            'order_index',
            'total_problems',
            'solved_count',
        )


class ProblemTopicMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ('id', 'title', 'slug')


class UserProgressSerializer(serializers.ModelSerializer):
    problem = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = UserProgress
        fields = (
            'id',
            'problem',
            'status',
            'notes',
            'code_snippet',
            'solved_at',
        )
        read_only_fields = ('id', 'problem', 'solved_at')


class ProblemSerializer(serializers.ModelSerializer):
    """
    Public serializer for DSA problems.
    Explicitly excludes `hidden_cases` so judge test cases are never leaked.
    """

    topic = ProblemTopicMiniSerializer(read_only=True)
    user_progress = serializers.SerializerMethodField()

    class Meta:
        model = Problem
        fields = (
            'id',
            'topic',
            'title',
            'sub_topic',
            'difficulty',
            'platform',
            'problem_url',
            'is_battle_ready',
            'statement',
            'sample_cases',
            'user_progress',
        )

    @extend_schema_field(UserProgressSerializer(allow_null=True))
    def get_user_progress(self, obj):
        entries = getattr(obj, 'prefetched_progress', None)
        if not entries:
            return None
        return UserProgressSerializer(entries[0]).data