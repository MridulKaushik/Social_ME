from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy, reverse
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import CreateView, DetailView, UpdateView

from . import forms
from .models import User, Profile

# Create your views here.

class SignUp(CreateView):
    form_class = forms.UserCreateForm
    success_url = reverse_lazy('login')
    template_name = 'accounts/signup.html'


class ProfileView(DetailView):
    model = User
    template_name = 'accounts/profile.html'
    context_object_name = 'profile_user'

    def get_object(self):
        return get_object_or_404(User, username=self.kwargs.get('username'))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile_user = self.get_object()
        # Ensure profile exists
        Profile.objects.get_or_create(user=profile_user)
        context['user_posts'] = profile_user.posts.all()[:5]
        context['post_count'] = profile_user.posts.count()
        context['group_count'] = profile_user.user_groups.count()
        return context


class EditProfile(LoginRequiredMixin, UpdateView):
    model = Profile
    fields = ('bio', 'location', 'website')
    template_name = 'accounts/edit_profile.html'

    def get_object(self):
        profile, _ = Profile.objects.get_or_create(user=self.request.user)
        return profile

    def get_success_url(self):
        return reverse('accounts:profile', kwargs={'username': self.request.user.username})