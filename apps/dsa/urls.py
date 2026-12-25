from django.urls import path

from .views import ProblemListView, TopicListView, UserProgressUpsertView

urlpatterns = [
    path('topics/', TopicListView.as_view(), name='dsa-topics'),
    path('problems/', ProblemListView.as_view(), name='dsa-problems'),
    path('progress/<int:problem_id>/', UserProgressUpsertView.as_view(), name='dsa-progress-upsert'),
]
