from django.contrib import admin

from .models import Problem, Topic, UserProgress


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'order_index')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ('order_index',)


@admin.register(Problem)
class ProblemAdmin(admin.ModelAdmin):
    list_display = ('title', 'topic', 'sub_topic', 'difficulty', 'platform', 'is_battle_ready')
    list_filter = ('topic', 'difficulty', 'platform', 'is_battle_ready')
    search_fields = ('title', 'sub_topic')


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'problem', 'status', 'solved_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'problem__title')
