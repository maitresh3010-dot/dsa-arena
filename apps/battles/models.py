import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

# Unambiguous uppercase alphanumeric alphabet (excludes 0/O and 1/I)
_ROOM_CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
_ROOM_CODE_LENGTH = 10


def generate_room_code() -> str:
    """Generate a cryptographically unpredictable 10-character room code."""
    return ''.join(secrets.choice(_ROOM_CODE_ALPHABET) for _ in range(_ROOM_CODE_LENGTH))


class BattleRoom(models.Model):
    """Represents a 1v1 DSA battle room referencing an existing battle-ready Problem."""

    class Status(models.TextChoices):
        WAITING = 'WAITING', 'Waiting'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    ALLOWED_STATUS_TRANSITIONS = {
        Status.WAITING: {Status.IN_PROGRESS, Status.CANCELLED},
        Status.IN_PROGRESS: {Status.COMPLETED, Status.CANCELLED},
        Status.COMPLETED: set(),
        Status.CANCELLED: set(),
    }

    room_code = models.CharField(
        max_length=16,
        unique=True,
        db_index=True,
        default=generate_room_code,
        editable=False,
    )
    player1 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='battles_as_player1',
    )
    player2 = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='battles_as_player2',
    )
    problem = models.ForeignKey(
        'dsa.Problem',
        on_delete=models.PROTECT,
        related_name='battle_rooms',
        limit_choices_to={'is_battle_ready': True},
    )
    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='battles_won',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WAITING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.CheckConstraint(
                condition=Q(player2__isnull=True) | ~Q(player1=F('player2')),
                name='battle_room_distinct_players',
            ),
        ]
        indexes = [
            models.Index(fields=['status', 'created_at'], name='idx_battle_status_created'),
            models.Index(fields=['created_at'], name='idx_battle_created_at'),
        ]

    def clean(self):
        errors = {}

        # A room must reference a battle-ready Problem.
        if self.problem_id and not self.problem.is_battle_ready:
            errors['problem'] = 'Selected problem is not marked as battle-ready.'

        # Prevent a user from joining their own room.
        if self.player1_id and self.player2_id and self.player1_id == self.player2_id:
            errors['player2'] = 'Player 2 must be a different user from Player 1.'

        # Validate status transitions against business rules.
        if not self._state.adding and self.pk:
            previous = (
                BattleRoom.objects.filter(pk=self.pk)
                .values('status')
                .first()
            )
            if previous and previous['status'] != self.status:
                allowed = self.ALLOWED_STATUS_TRANSITIONS.get(previous['status'], set())
                if self.status not in allowed:
                    errors['status'] = (
                        f"Cannot transition battle room from {previous['status']} to {self.status}."
                    )

        # Starting a room requires two distinct players.
        if self.status == self.Status.IN_PROGRESS and not self.player2_id:
            errors['player2'] = 'A second player must join before starting the battle.'

        # Winner is only valid for completed rooms and must be a participant.
        if self.winner_id:
            if self.status != self.Status.COMPLETED:
                errors['winner'] = 'Winner can only be set when the battle is COMPLETED.'
            elif self.winner_id not in {self.player1_id, self.player2_id}:
                errors['winner'] = 'Winner must be one of the players in this battle room.'

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"Battle {self.room_code} ({self.status})"


class BattleSubmission(models.Model):
    """Stores a single code submission made by a participant inside a BattleRoom."""

    class Language(models.TextChoices):
        PYTHON = 'PYTHON', 'Python'
        CPP = 'CPP', 'C++'
        JAVA = 'JAVA', 'Java'
        JAVASCRIPT = 'JAVASCRIPT', 'JavaScript'

    class Verdict(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        ACCEPTED = 'ACCEPTED', 'Accepted'
        WRONG_ANSWER = 'WRONG_ANSWER', 'Wrong Answer'
        TIME_LIMIT_EXCEEDED = 'TIME_LIMIT_EXCEEDED', 'Time Limit Exceeded'
        RUNTIME_ERROR = 'RUNTIME_ERROR', 'Runtime Error'
        COMPILATION_ERROR = 'COMPILATION_ERROR', 'Compilation Error'

    room = models.ForeignKey(
        BattleRoom,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='battle_submissions',
    )
    language = models.CharField(
        max_length=20,
        choices=Language.choices,
    )
    source_code = models.TextField()
    verdict = models.CharField(
        max_length=30,
        choices=Verdict.choices,
        default=Verdict.PENDING,
    )
    passed_test_cases = models.PositiveIntegerField(default=0)
    total_test_cases = models.PositiveIntegerField(default=0)
    execution_time = models.FloatField(
        null=True,
        blank=True,
        help_text='Execution time in seconds.',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.CheckConstraint(
                condition=Q(passed_test_cases__lte=F('total_test_cases')),
                name='battle_sub_passed_lte_total',
            ),
        ]
        indexes = [
            models.Index(
                fields=['room', 'user', 'created_at'],
                name='idx_bsub_room_user_created',
            ),
            models.Index(
                fields=['room', 'created_at'],
                name='idx_bsub_room_created',
            ),
        ]

    def clean(self):
        errors = {}
        if self.passed_test_cases > self.total_test_cases:
            errors['passed_test_cases'] = 'Passed test cases cannot exceed total test cases.'
        if self.execution_time is not None and self.execution_time < 0:
            errors['execution_time'] = 'Execution time cannot be negative.'
        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.user_id} in {self.room.room_code} [{self.verdict}]"


class BattleRatingHistory(models.Model):
    """Immutable audit log of a user's ELO rating change from a BattleRoom."""

    room = models.ForeignKey(
        BattleRoom,
        on_delete=models.CASCADE,
        related_name='rating_history',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='battle_rating_history',
    )
    old_rating = models.IntegerField()
    new_rating = models.IntegerField()
    rating_change = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['room', 'user'],
                name='unique_battle_rating_per_user',
            ),
        ]
        indexes = [
            models.Index(
                fields=['user', 'created_at'],
                name='idx_brating_user_created',
            ),
        ]

    def clean(self):
        if not self._state.adding and self.pk:
            raise ValidationError('BattleRatingHistory records are immutable and cannot be modified.')
        if (
            self.old_rating is not None
            and self.new_rating is not None
            and self.rating_change is not None
            and self.rating_change != self.new_rating - self.old_rating
        ):
            raise ValidationError({'rating_change': 'rating_change must equal new_rating - old_rating.'})

    def save(self, *args, **kwargs):
        if not self._state.adding and self.pk:
            raise ValidationError('BattleRatingHistory records are immutable and cannot be modified.')
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('BattleRatingHistory records are immutable and cannot be deleted.')

    def __str__(self) -> str:
        sign = '+' if self.rating_change >= 0 else ''
        return f"User {self.user_id} in {self.room.room_code}: {self.old_rating} -> {self.new_rating} ({sign}{self.rating_change})"
