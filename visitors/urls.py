"""
URL routing for the visitors application.
"""

from django.urls import path

from . import views

app_name = 'visitors'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    path('visits/', views.visit_list_view, name='visit_list'),
    path('visits/new/', views.visit_create_view, name='visit_create'),
    path('visits/<int:pk>/', views.visit_detail_view, name='visit_detail'),
    path('visits/<int:pk>/edit/', views.visit_update_view, name='visit_update'),
    path('visits/<int:pk>/delete/', views.visit_delete_view, name='visit_delete'),
    path('visits/<int:pk>/check-in/', views.visit_check_in_view, name='visit_check_in'),
    path('visits/<int:pk>/check-out/', views.visit_check_out_view, name='visit_check_out'),

    path('visitors/', views.visitor_list_view, name='visitor_list'),
    path('visitors/new/', views.visitor_create_view, name='visitor_create'),
    path('visitors/<int:pk>/', views.visitor_detail_view, name='visitor_detail'),
    path('visitors/<int:pk>/edit/', views.visitor_update_view, name='visitor_update'),
    path('visitors/<int:pk>/delete/', views.visitor_delete_view, name='visitor_delete'),

    path('hosts/', views.host_list_view, name='host_list'),
    path('hosts/new/', views.host_create_view, name='host_create'),
    path('hosts/<int:pk>/edit/', views.host_update_view, name='host_update'),
    path('hosts/<int:pk>/delete/', views.host_delete_view, name='host_delete'),
]
