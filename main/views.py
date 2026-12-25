from django.db import IntegrityError
from django.shortcuts import render, redirect, get_object_or_404
from .forms import AddPainting, AddPaintingTry
from django.views.generic import DetailView
from .models import Paintings, Message, Comment, Folder
from users.models import CustomUser, Profile, UserFollowing
from django.contrib import messages as django_messages
import random
from django.db.models import Count
from taggit.models import Tag
# from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
import os
from django.http import HttpResponse, Http404, HttpResponseBadRequest
from actions.utils import create_action
from actions.models import Action
# from django.core.mail import send_mail
# from django.conf import settings
from django.views.decorators.http import require_POST
from django.http import Http404


# GLOBAL VARIABLES
# no_category_selected = []
# auth_all_painting = []
# all_similar_paintings = []
# all_actions = []


# = = = = = = = = = = = = = =
# Ajax requests starts here
# = = = = = = = = = = = = = =


@login_required
def notification_fetch(request):
    try:
        each_load = max(1, int(request.GET.get('each_load', 15)))
        start_from = max(0, int(request.GET.get('start_from', 0)))
    except (TypeError, ValueError):
        return HttpResponseBadRequest("Invalid pagination parameters.")

    actions = Action.objects.filter(
        action_for=request.user
    )[start_from:start_from + each_load]

    context = {
        'actions': actions,
    }

    return render(request, 'main/more_notifications.html', context)


def get_similar_paintings(painting):
    painting_tag_ids = painting.tags.values_list('id', flat=True)

    return (
        Paintings.objects
        .filter(tags__in=painting_tag_ids)
        .exclude(id=painting.id)
        .annotate(same_tags=Count('tags', distinct=True))
        .order_by('-same_tags', '-date_painted')
        .distinct()
    )


def similar_fetch(request, pk, paint):
    try:
        each_load = max(1, int(request.GET.get('each_load', 5)))
        start_from = max(0, int(request.GET.get('start_from', 0)))
    except (TypeError, ValueError):
        return HttpResponseBadRequest("Invalid pagination parameters.")

    painting = get_object_or_404(Paintings, pk=pk, slug=paint)

    similar_paintings = get_similar_paintings(painting)[
        start_from:start_from + each_load
    ]

    context = {
        'similar_paintings': similar_paintings,
    }

    return render(request, 'main/similar_paintings.html', context)


def category_fetch(request):
    try:
        each_load = max(1, int(request.GET.get('each_load', 15)))
        start_from = max(0, int(request.GET.get('start_from', 0)))
    except (TypeError, ValueError):
        return HttpResponseBadRequest("Invalid pagination parameters.")

    # Retrieve the exact feed created for this session.
    feed_ids = request.session.get('homepage_feed_ids', [])

    # Select only the IDs belonging to this batch.
    batch_ids = feed_ids[start_from:start_from + each_load]

    # in_bulk() avoids returning duplicate records.
    paintings_by_id = Paintings.objects.in_bulk(batch_ids)

    # Restore the original shuffled feed order.
    painting_list = [
        paintings_by_id[painting_id]
        for painting_id in batch_ids
        if painting_id in paintings_by_id
    ]

    context = {
        'object_list': painting_list,
    }

    return render(request, 'main/more_index_pics.html', context)


@login_required
@require_POST
def mark_single_as_read(request):
    notif_id = request.POST.get('notif_id')

    get_notif = get_object_or_404(
        Action,
        id=notif_id,
        action_for=request.user
    )

    get_notif.read = True
    get_notif.save(update_fields=['read'])

    return HttpResponse('Success')


@login_required
@require_POST
def mark_all_as_read(request):
    Action.objects.filter(
        action_for=request.user,
        read=False
    ).update(read=True)

    return HttpResponse('Success')


# = = = = = = = = = = = =
# Ajax requests ends here
# = = = = = = = = = = = =


def index(request):
    selected_category = request.GET.get('category', '').strip()

    # Validate the selected category against existing tags.
    selected_tag = Tag.objects.filter(
        slug=selected_category
    ).first() if selected_category else None

    # Only retain valid category selections.
    selected_category = selected_tag.slug if selected_tag else ""

    if selected_tag:
        painting_ids = list(
            Paintings.objects.filter(
                tags__slug=selected_tag.slug
            ).distinct().values_list('pk', flat=True)
        )

    elif request.user.is_authenticated:
        logged_user = Profile.objects.get(
            user=request.user
        ).feed_tuner.all()

        all_slugs = list(
            logged_user.values_list('slug', flat=True)
        )

        if all_slugs:
            painting_ids = list(
                Paintings.objects.filter(
                    tags__slug__in=all_slugs
                ).distinct().values_list('pk', flat=True)
            )
        else:
            painting_ids = list(
                Paintings.objects.values_list('pk', flat=True)
            )

    else:
        painting_ids = list(
            Paintings.objects.values_list('pk', flat=True)
        )

    random.shuffle(painting_ids)

    request.session['homepage_feed_ids'] = painting_ids

    categories = Tag.objects.filter(
        pk__in=Paintings.tags.through.objects.values_list(
            'tag_id', flat=True
        )
    ).distinct().order_by('name')

    # Determine the active category explicitly.
    for category in categories:
        category.is_active = (
            selected_tag is not None
            and category.pk == selected_tag.pk
        )

    print()
    print(
        f"DEBUG: Selected Category: {selected_category}, "
        f"Selected Tag: {selected_tag}, "
    )
    print()

    return render(request, 'main/index.html', {
        'categories': categories,
        'selected_category': selected_category,
    })


def about(request):
    return render(request, 'main/about.html')


def contact(request):
    return render(request, 'main/contact.html')


@login_required
@require_POST
def delete_message(request, message_id):
    single_message = get_object_or_404(
        Message,
        id=message_id,
        recepient=request.user
    )
    single_message.delete()
    return redirect('view_messages')


@login_required
def show_message(request, message_id):
    try:
        get_message = get_object_or_404(
            Message,
            id=message_id,
            recepient=request.user
        )
    except Http404:
        return render(
            request,
            'main/404.html',
            status=404
        )

    get_message.read = True
    get_message.save()

    context = {
        'single_message': get_message,
    }
    return render(request, 'main/single_message.html', context)


@login_required
@require_POST
def send_message(request):
    receiver = request.POST.get('painter_name')
    message = request.POST.get('message')
    subject = request.POST.get('subject')
    # try:
    #     painter = get_object_or_404(
    #         CustomUser,
    #         username=receiver
    #     )

    #     Message.objects.create(
    #         sender=request.user,
    #         recepient=painter,
    #         message=message,
    #         subject=subject
    #     )
    #     django_messages.success(request, "Message sent successfully.")
    #     return redirect('painter_profile', painter=receiver)
    # except:
    #     django_messages.error(request, "Message not sent successfully.")
    #     return redirect('profile')

    painter = get_object_or_404(
        CustomUser,
        username=receiver
    )

    Message.objects.create(
        sender=request.user,
        recepient=painter,
        message=message,
        subject=subject
    )
    django_messages.success(request, "Message sent successfully.")
    return redirect('painter_profile', painter=receiver)


@login_required
def notifications(request):
    return render(request, 'main/notifications.html')


@login_required
def view_messages(request):
    all_messages = Message.objects.filter(recepient=request.user)
    context = {
        'all_messages': all_messages,
    }
    return render(request, 'main/messages.html', context)


@login_required
@require_POST
def add_comment(request):
    get_painting = get_object_or_404(
        Paintings,
        id=request.POST.get('painting_id')
    )
    get_comment = request.POST.get('comment')
    new_comment = Comment(painting=get_painting, body=get_comment,
                          commenter=request.user)
    new_comment.save()
    all_followers = UserFollowing.objects.filter(user_to=CustomUser.objects.filter(
        username=request.user.username).first())
    for user in all_followers:
        create_action(request.user, 'commented on',
                      get_painting, user.user_from)

    return redirect('view_paint', pk=get_painting.id,
                    paint=get_painting.slug)


# class PaintingDetailView(DetailView):
#     model = Paintings
#     template_name = 'main/view_paint.html'

#     def get_context_data(self, **kwargs):
#         context = super().get_context_data(**kwargs)
#         similar_paintings = get_similar_paintings(self.object)
#         context['has_similar_paintings'] = similar_paintings.exists()
#         context['form'] = AddPaintingTry()
#         return context


class PaintingDetailView(DetailView):
    model = Paintings
    template_name = 'main/view_paint.html'

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except Http404:
            return render(
                request,
                'main/404.html',
                status=404
            )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        similar_paintings = get_similar_paintings(self.object)
        context['has_similar_paintings'] = similar_paintings.exists()
        context['form'] = AddPaintingTry()
        return context


@login_required
@require_POST
def add_paint_try(request):
    get_redirect = request.POST.get('redir')
    redirect_to = get_object_or_404(
        Paintings,
        id=get_redirect
    )
    form = AddPaintingTry(request.POST, request.FILES)
    if request.method == 'POST':
        if form.is_valid():
            paint = form.save(commit=False)
            paint.painting = redirect_to
            paint.tryer = request.user
            paint.save()
    return redirect('view_paint', pk=redirect_to.id,
                    paint=redirect_to.slug)


@login_required
def view_folders(request):
    all_folders = Folder.objects.filter(user=request.user)
    context = {
        'all_folders': all_folders,
    }
    return render(request, 'main/view_folders.html', context)


def download_painting(request, paint_pk):
    try:
        paint_image = get_object_or_404(
            Paintings,
            id=paint_pk
        )
    except Http404:
        return render(
            request,
            'main/404.html',
            status=404
        )

    file_path = paint_image.painting.path

    # To view image before download like artstation use this...
    # response = FileResponse(open(file_path, 'rb'))
    # return response

    if os.path.exists(file_path):
        with open(file_path, 'rb') as fh:
            response = HttpResponse(
                fh.read(),
                content_type="application/vnd.ms-excel"
            )
            response['Content-Disposition'] = (
                'inline; filename=' + os.path.basename(file_path)
            )
            return response

    return render(
        request,
        'main/404.html',
        status=404
    )


@login_required
def folder_content(request, folder):
    try:
        folder_pics = get_object_or_404(
            Folder,
            id=folder,
            user=request.user
        )
    except Http404:
        return render(
            request,
            'main/404.html',
            status=404
        )

    context = {
        # 'folder_pics': folder_pics.saved_painting.all().order_by('foldermember'),
        'folder_pics': folder_pics.saved_painting.all(),
        'folder_name': folder_pics.name,
        'folder_id': folder_pics.id,
    }

    return render(request, 'main/folder_content.html', context)


@login_required
@require_POST
def delete_folder(request, folder_pk):
    folder = get_object_or_404(
        Folder,
        id=folder_pk,
        user=request.user
    )
    folder.delete()
    return redirect('view_folders')


# @login_required
# @require_POST
# def delete_folder_paint(request, folder_id, paint_pk):
#     painting = Paintings.objects.get(id=paint_pk)
#     folder = Folder.objects.get(id=folder_id, user=request.user)
#     if folder.user == request.user:
#         folder.saved_painting.remove(painting)

#     return redirect('folder_content', folder_id)

@login_required
@require_POST
def delete_folder_paint(request, folder_id, paint_pk):
    folder = get_object_or_404(
        Folder,
        id=folder_id,
        user=request.user
    )

    painting = get_object_or_404(
        Paintings,
        id=paint_pk,
        foldermember__folder=folder
    )

    folder.saved_painting.remove(painting)

    return redirect('folder_content', folder_id)


@login_required
def save_to_folder(request, paint_pk):
    redirect_to = get_object_or_404(Paintings, id=paint_pk)
    if request.method == 'POST':
        folder_name = request.POST.get('folder')
        folder = get_object_or_404(
            Folder,
            name=folder_name,
            user=request.user
        )
        folder.saved_painting.add(redirect_to)

        django_messages.success(request, 'Paint saved successfully')
        return redirect('view_paint', pk=redirect_to.id,
                        paint=redirect_to.slug)

    context = {
        'folders_list': Folder.objects.filter(user=request.user),
        'paint_pk': paint_pk,
    }
    return render(request, 'main/create_or_save.html', context)


@login_required
@require_POST
def create_folder(request):
    paint_pk = request.POST.get('paint_id')
    name = request.POST.get('name')

    if name:
        try:
            folder = Folder.objects.create(
                user=request.user,
                name=name
            )

            if paint_pk:
                painting = get_object_or_404(Paintings, id=paint_pk)
                folder.saved_painting.add(painting)

                django_messages.success(
                    request,
                    'Collection created and painting saved successfully.'
                )

                return redirect(
                    'view_paint',
                    pk=painting.id,
                    paint=painting.slug
                )

            django_messages.success(
                request,
                'Collection created successfully.'
            )

        except IntegrityError:
            django_messages.info(
                request,
                'A folder with this name already exists.'
            )

    else:
        django_messages.warning(
            request,
            'Empty folder name is not allowed'
        )

    return redirect('view_folders')


@login_required
def add_painting(request):
    form = AddPainting()
    if request.method == 'POST':
        form = AddPainting(request.POST, request.FILES)
        if form.is_valid():
            new_paint = form.save(commit=False)
            new_paint.adder = request.user
            new_paint.save()
            all_followers = UserFollowing.objects.filter(user_to=CustomUser.objects.filter(
                username=request.user.username).first())
            for user in all_followers:
                create_action(request.user, 'added', new_paint, user.user_from)
            return redirect(new_paint.get_absolute_url())

    context = {
        'form': form,
    }
    return render(request, 'main/add_paint.html', context)


def custom_404(request, exception):
    return render(request, 'main/404.html', status=404)
