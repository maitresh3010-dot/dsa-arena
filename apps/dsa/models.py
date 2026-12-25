from django.conf import settings
from django.db import models


class Topic(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order_index', 'id']

    def __str__(self) -> str:
        return self.title


class Problem(models.Model):
    class Difficulty(models.TextChoices):
        BASIC = 'BASIC', 'Basic'
        EASY = 'EASY', 'Easy'
        MEDIUM = 'MEDIUM', 'Medium'
        HARD = 'HARD', 'Hard'
        ADVANCED = 'ADVANCED', 'Advanced'

    class Platform(models.TextChoices):
        LEETCODE = 'LEETCODE', 'LeetCode'
        CODEFORCES = 'CODEFORCES', 'Codeforces'
        GFG = 'GFG', 'GeeksforGeeks'
        CSES = 'CSES', 'CSES'
        CUSTOM = 'CUSTOM', 'Custom'

    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name='problems',
    )
    title = models.CharField(max_length=200)
    sub_topic = models.CharField(max_length=120, blank=True)
    difficulty = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.EASY,
    )
    platform = models.CharField(
        max_length=20,
        choices=Platform.choices,
        default=Platform.LEETCODE,
    )
    problem_url = models.URLField(max_length=500, blank=True)
    is_battle_ready = models.BooleanField(default=False)
    statement = models.TextField(blank=True)
    sample_cases = models.JSONField(default=list, blank=True)
    hidden_cases = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ['topic__order_index', 'id']
        indexes = [
            models.Index(fields=['topic', 'difficulty'], name='idx_problem_topic_diff'),
            models.Index(fields=['platform', 'difficulty'], name='idx_problem_plat_diff'),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.difficulty})"


class UserProgress(models.Model):
    class Status(models.TextChoices):
        TODO = 'TODO', 'To Do'
        SOLVED = 'SOLVED', 'Solved'
        REVISION = 'REVISION', 'Needs Revision'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='progress_entries',
    )
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='user_progress',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
    )
    notes = models.TextField(blank=True)
    code_snippet = models.TextField(blank=True)
    solved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'problem'],
                name='unique_user_problem',
            )
        ]

    def __str__(self) -> str:
        return f"{self.user.username} - {self.problem.title} ({self.status})"
