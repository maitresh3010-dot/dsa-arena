from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.dsa.models import Problem, Topic

from .models import BattleRatingHistory, BattleRoom, BattleSubmission

User = get_user_model()


class BattleDomainModelsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.player1 = User.objects.create_user(
            username='player1',
            email='p1@example.com',
            password='StrongPassword!123',
        )
        cls.player2 = User.objects.create_user(
            username='player2',
            email='p2@example.com',
            password='StrongPassword!123',
        )
        cls.outsider = User.objects.create_user(
            username='outsider',
            email='out@example.com',
            password='StrongPassword!123',
        )
        cls.topic = Topic.objects.create(
            title='Arrays',
            slug='arrays',
            order_index=1,
        )
        cls.battle_problem = Problem.objects.create(
            topic=cls.topic,
            title='Two Sum',
            difficulty=Problem.Difficulty.EASY,
            platform=Problem.Platform.LEETCODE,
            is_battle_ready=True,
            statement='Find two indices summing to target.',
            sample_cases=[{'input': '4 9\n2 7 11 15', 'output': '0 1'}],
            hidden_cases=[{'input': '2 6\n3 3', 'output': '0 1'}],
        )
        cls.practice_problem = Problem.objects.create(
            topic=cls.topic,
            title='Maximum Subarray',
            difficulty=Problem.Difficulty.MEDIUM,
            platform=Problem.Platform.LEETCODE,
            is_battle_ready=False,
        )

    def test_room_creation_defaults_and_relationships(self):
        room = BattleRoom.objects.create(
            player1=self.player1,
            problem=self.battle_problem,
        )
        self.assertEqual(room.status, BattleRoom.Status.WAITING)
        self.assertIsNone(room.player2)
        self.assertIsNone(room.winner)
        self.assertIsNotNone(room.created_at)
        self.assertEqual(len(room.room_code), 10)
        self.assertIn(room, self.player1.battles_as_player1.all())
        self.assertIn(room, self.battle_problem.battle_rooms.all())

    def test_room_codes_are_unique(self):
        codes = {
            BattleRoom.objects.create(
                player1=self.player1,
                problem=self.battle_problem,
            ).room_code
            for _ in range(25)
        }
        self.assertEqual(len(codes), 25)

        first_room = BattleRoom.objects.first()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BattleRoom.objects.bulk_create([
                    BattleRoom(
                        room_code=first_room.room_code,
                        player1=self.player1,
                        problem=self.battle_problem,
                    )
                ])

    def test_prevent_user_from_joining_own_room(self):
        # Model-level validation
        with self.assertRaises(ValidationError) as ctx:
            BattleRoom.objects.create(
                player1=self.player1,
                player2=self.player1,
                problem=self.battle_problem,
            )
        self.assertIn('player2', ctx.exception.message_dict)

        # Database-level CheckConstraint (bypassing save/full_clean)
        room = BattleRoom.objects.create(
            player1=self.player1,
            problem=self.battle_problem,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BattleRoom.objects.filter(pk=room.pk).update(player2=self.player1)

    def test_reject_non_battle_ready_problem(self):
        with self.assertRaises(ValidationError) as ctx:
            BattleRoom.objects.create(
                player1=self.player1,
                problem=self.practice_problem,
            )
        self.assertIn('problem', ctx.exception.message_dict)

    def test_status_transition_and_winner_business_rules(self):
        room = BattleRoom.objects.create(
            player1=self.player1,
            problem=self.battle_problem,
        )

        # Cannot jump WAITING -> COMPLETED
        room.status = BattleRoom.Status.COMPLETED
        with self.assertRaises(ValidationError):
            room.save()

        # Cannot start IN_PROGRESS without player2
        room.refresh_from_db()
        room.status = BattleRoom.Status.IN_PROGRESS
        with self.assertRaises(ValidationError):
            room.save()

        # Valid transition: join player2 -> IN_PROGRESS
        room.refresh_from_db()
        room.player2 = self.player2
        room.status = BattleRoom.Status.IN_PROGRESS
        room.started_at = timezone.now()
        room.save()

        # Winner must be a participant
        room.status = BattleRoom.Status.COMPLETED
        room.winner = self.outsider
        with self.assertRaises(ValidationError):
            room.save()

        # Valid completion
        room.winner = self.player1
        room.ended_at = timezone.now()
        room.save()

        # Terminal state cannot transition back
        room.status = BattleRoom.Status.WAITING
        with self.assertRaises(ValidationError):
            room.save()

    def test_submission_relationships_and_multiple_submissions(self):
        room = BattleRoom.objects.create(
            player1=self.player1,
            player2=self.player2,
            problem=self.battle_problem,
            status=BattleRoom.Status.IN_PROGRESS,
        )
        sub1 = BattleSubmission.objects.create(
            room=room,
            user=self.player1,
            language=BattleSubmission.Language.PYTHON,
            source_code='print("wrong")',
            verdict=BattleSubmission.Verdict.WRONG_ANSWER,
            passed_test_cases=1,
            total_test_cases=5,
            execution_time=0.05,
        )
        sub2 = BattleSubmission.objects.create(
            room=room,
            user=self.player1,
            language=BattleSubmission.Language.CPP,
            source_code='int main() { return 0; }',
            verdict=BattleSubmission.Verdict.ACCEPTED,
            passed_test_cases=5,
            total_test_cases=5,
            execution_time=0.01,
        )

        self.assertEqual(room.submissions.count(), 2)
        self.assertEqual(self.player1.battle_submissions.count(), 2)
        self.assertIn(sub1, room.submissions.all())
        self.assertIn(sub2, room.submissions.all())

        # Database CheckConstraint: passed_test_cases <= total_test_cases
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BattleSubmission.objects.create(
                    room=room,
                    user=self.player2,
                    language=BattleSubmission.Language.PYTHON,
                    source_code='pass',
                    passed_test_cases=6,
                    total_test_cases=5,
                )

    def test_rating_history_uniqueness_and_immutability(self):
        room = BattleRoom.objects.create(
            player1=self.player1,
            player2=self.player2,
            problem=self.battle_problem,
            status=BattleRoom.Status.IN_PROGRESS,
        )
        room.status = BattleRoom.Status.COMPLETED
        room.winner = self.player1
        room.save()

        # Inconsistent rating_change rejected
        with self.assertRaises(ValidationError):
            BattleRatingHistory.objects.create(
                room=room,
                user=self.player1,
                old_rating=1200,
                new_rating=1220,
                rating_change=10,
            )

        entry = BattleRatingHistory.objects.create(
            room=room,
            user=self.player1,
            old_rating=1200,
            new_rating=1220,
            rating_change=20,
        )
        self.assertEqual(room.rating_history.count(), 1)
        self.assertEqual(self.player1.battle_rating_history.count(), 1)

        # Duplicate (room, user) blocked by DB UniqueConstraint
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BattleRatingHistory.objects.bulk_create([
                    BattleRatingHistory(
                        room=room,
                        user=self.player1,
                        old_rating=1200,
                        new_rating=1220,
                        rating_change=20,
                    )
                ])

        # Immutable: cannot update or delete
        entry.new_rating = 1300
        with self.assertRaises(ValidationError):
            entry.save()

        with self.assertRaises(ValidationError):
            entry.delete()
