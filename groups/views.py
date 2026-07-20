from django.contrib import messages
from django.contrib.auth.mixins import(
    LoginRequiredMixin,
    PermissionRequiredMixin
)
from django.urls import reverse
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from django.views import generic
from django.http import Http404
from groups.models import Group, GroupMember
from . import models

# Create your views here.

class CreateGroup(LoginRequiredMixin, generic.CreateView):
    fields = ('name', 'description')
    model = Group

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.creator = self.request.user
        self.object.save()
        # Auto-add creator as a member
        GroupMember.objects.get_or_create(user=self.request.user, group=self.object)
        return super().form_valid(form)


class SingleGroup(generic.DetailView):
    model = Group


class ListGroups(generic.ListView):
    model = Group
    paginate_by = 10


class JoinGroup(LoginRequiredMixin, generic.View):

    def post(self, request, *args, **kwargs):
        group = get_object_or_404(Group, slug=self.kwargs.get('slug'))

        try:
            GroupMember.objects.create(user=self.request.user, group=group)

        except IntegrityError:
            messages.warning(self.request, "Warning, already a member of {}.".format(group.name))

        else:
            messages.success(self.request, "You are now a member of the {} group.".format(group.name))

        return redirect(reverse('groups:single', kwargs={'slug': self.kwargs.get('slug')}))


class LeaveGroup(LoginRequiredMixin, generic.View):

    def post(self, request, *args, **kwargs):
        try:
            membership = models.GroupMember.objects.filter(user=self.request.user, group__slug=self.kwargs.get('slug')).get()
        except models.GroupMember.DoesNotExist:
            messages.warning(self.request, "You can't leave this group because you aren't in it.")
        else:
            membership.delete()
            messages.success(self.request, "You have successfully left this group.")

        return redirect(reverse('groups:single', kwargs={'slug': self.kwargs.get('slug')}))


class EditGroup(LoginRequiredMixin, generic.UpdateView):
    model = Group
    fields = ('name', 'description')
    template_name = 'groups/group_edit.html'

    def get_object(self, queryset=None):
        group = get_object_or_404(Group, slug=self.kwargs.get('slug'))
        if group.creator != self.request.user:
            raise Http404("You don't have permission to edit this group.")
        return group


class DeleteGroup(LoginRequiredMixin, generic.DeleteView):
    model = Group
    template_name = 'groups/group_confirm_delete.html'

    def get_object(self, queryset=None):
        group = get_object_or_404(Group, slug=self.kwargs.get('slug'))
        if group.creator != self.request.user:
            raise Http404("You don't have permission to delete this group.")
        return group

    def get_success_url(self):
        messages.success(self.request, "Group deleted successfully.")
        return reverse('groups:all')
