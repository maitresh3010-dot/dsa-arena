from django.contrib import admin

from .models import BattleRatingHistory, BattleRoom, BattleSubmission


@admin.register(BattleRoom)
class BattleRoomAdmin(admin.ModelAdmin):
    list_display = ('room_code', 'problem', 'player1', 'player2', 'status', 'winner', 'created_at')
    list_filter = ('status',)
    search_fields = ('room_code', 'player1__username', 'player2__username', 'problem__title')
    readonly_fields = ('room_code', 'created_at')


@admin.register(BattleSubmission)
class BattleSubmissionAdmin(admin.ModelAdmin):
    list_display = ('room', 'user', 'language', 'verdict', 'passed_test_cases', 'total_test_cases', 'execution_time', 'created_at')
    list_filter = ('language', 'verdict')
    search_fields = ('room__room_code', 'user__username')
    readonly_fields = ('created_at',)


@admin.register(BattleRatingHistory)
class BattleRatingHistoryAdmin(admin.ModelAdmin):
    list_display = ('room', 'user', 'old_rating', 'new_rating', 'rating_change', 'created_at')
    search_fields = ('room__room_code', 'user__username')
    readonly_fields = ('room', 'user', 'old_rating', 'new_rating', 'rating_change', 'created_at')

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
