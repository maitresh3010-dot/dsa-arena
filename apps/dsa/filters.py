import django_filters

from .models import Problem


class ProblemFilter(django_filters.FilterSet):
    """FilterSet for GET /api/dsa/problems/."""

    topic__slug = django_filters.CharFilter(field_name='topic__slug', lookup_expr='exact')

    class Meta:
        model = Problem
        fields = ['topic__slug', 'difficulty', 'platform', 'is_battle_ready']
