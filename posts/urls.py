from django.urls import path
from . import views

app_name='posts'

urlpatterns = [
    path('', views.PostList.as_view(), name="all"),
    path("new/", views.CreatePost.as_view(), name="create"),
    path("by/<username>/",views.UserPosts.as_view(),name="for_user"),
    path("by/<username>/<int:pk>/",views.PostDetail.as_view(),name="single"),
    path("edit/<int:pk>/",views.EditPost.as_view(),name="edit"),
    path("delete/<int:pk>/",views.DeletePost.as_view(),name="delete"),
    path("like/<int:pk>/",views.ToggleLike.as_view(),name="like"),
    path("comment/<int:pk>/",views.AddComment.as_view(),name="comment"),
    path("comment/delete/<int:pk>/",views.DeleteComment.as_view(),name="delete_comment"),
]
