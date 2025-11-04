from django.urls import path
from . import views

app_name = 'jobs'

urlpatterns = [
    path('', views.job_list, name='job_list'),
    path('update-status/', views.update_job_status, name='update_status'),
    path('delete-job/', views.delete_job, name='delete_job'),
]
