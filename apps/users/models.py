from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model extending Django's AbstractUser with DSA Arena stats."""

    elo_rating = models.IntegerField(default=1200, db_index=True)
    current_streak = models.IntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.username} (ELO {self.elo_rating})"
