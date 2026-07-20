from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy, reverse
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.views import generic

from braces.views import SelectRelatedMixin

from . import forms
from . import models

from django.contrib.auth import get_user_model
User = get_user_model()


class PostList(SelectRelatedMixin, generic.ListView):
    model = models.Post
    select_related = ('user', 'group')
    paginate_by = 10

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            context['get_user_groups'] = user.user_groups.all()
            # Track which posts the user has liked for the template
            context['liked_posts'] = set(
                models.Like.objects.filter(user=user).values_list('post_id', flat=True)
            )
        else:
            context['liked_posts'] = set()
        context['get_other_groups'] = models.Group.objects.all()
        return context


class UserPosts(generic.ListView):
    model = models.Post
    template_name = 'posts/user_post_list.html'

    def get_queryset(self):
        try:
            self.post_user = User.objects.prefetch_related('posts').get(username__iexact=self.kwargs.get('username'))
        except User.DoesNotExist:
            raise Http404
        else:
            return self.post_user.posts.all()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['post_user'] = self.post_user
        if self.request.user.is_authenticated:
            context['liked_posts'] = set(
                models.Like.objects.filter(user=self.request.user).values_list('post_id', flat=True)
            )
        else:
            context['liked_posts'] = set()
        return context


class PostDetail(SelectRelatedMixin, generic.DetailView):
    model = models.Post
    select_related = ('user', 'group')

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(user__username__iexact=self.kwargs.get('username'))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context['liked_posts'] = set(
                models.Like.objects.filter(user=self.request.user).values_list('post_id', flat=True)
            )
        else:
            context['liked_posts'] = set()
        context['comments'] = self.object.comments.select_related('user').all()
        return context


class CreatePost(LoginRequiredMixin, SelectRelatedMixin, generic.CreateView):
    form_class = forms.PostForm
    model = models.Post

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.user = self.request.user
        self.object.save()
        return super().form_valid(form)


class EditPost(LoginRequiredMixin, generic.UpdateView):
    model = models.Post
    fields = ('message',)
    template_name = 'posts/post_edit.html'

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(user=self.request.user)


class DeletePost(LoginRequiredMixin, SelectRelatedMixin, generic.DeleteView):
    model = models.Post
    select_related = ('user', 'group')
    success_url = reverse_lazy('posts:all')

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(user_id = self.request.user.id)

    def delete(self,*args,**kwargs):
        messages.success(self.request, 'Post Deleted')
        return super().delete(*args, **kwargs)


class ToggleLike(LoginRequiredMixin, generic.View):

    def post(self, request, pk):
        post = get_object_or_404(models.Post, pk=pk)
        like, created = models.Like.objects.get_or_create(user=request.user, post=post)

        if not created:
            like.delete()
            messages.info(request, "Like removed.")
        else:
            messages.success(request, "Post liked!")

        # Redirect back to the referring page
        next_url = request.POST.get('next', reverse('posts:all'))
        return redirect(next_url)


class AddComment(LoginRequiredMixin, generic.View):

    def post(self, request, pk):
        post = get_object_or_404(models.Post, pk=pk)
        message_text = request.POST.get('comment_text', '').strip()

        if message_text:
            models.Comment.objects.create(
                user=request.user,
                post=post,
                message=message_text
            )
            messages.success(request, "Comment added!")
        else:
            messages.warning(request, "Comment cannot be empty.")

        return redirect(reverse('posts:single', kwargs={'username': post.user.username, 'pk': post.pk}))


class DeleteComment(LoginRequiredMixin, generic.View):

    def post(self, request, pk):
        comment = get_object_or_404(models.Comment, pk=pk)
        post = comment.post

        if comment.user != request.user:
            messages.warning(request, "You can't delete this comment.")
        else:
            comment.delete()
            messages.success(request, "Comment deleted.")

        return redirect(reverse('posts:single', kwargs={'username': post.user.username, 'pk': post.pk}))
