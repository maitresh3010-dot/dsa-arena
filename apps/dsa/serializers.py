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


class ProblemSerializer(serializers.ModelSerializer):
    """
    Public serializer for DSA problems.
    Explicitly excludes `hidden_cases` so judge test cases are never leaked.
    """

    topic = ProblemTopicMiniSerializer(read_only=True)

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
        )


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
