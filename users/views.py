from django.contrib.auth import views as auth_views
from django.shortcuts import render, redirect, get_object_or_404
from .forms import (LoginForm, RegisterForm, UserUpdateForm,
                    ProfileUpdateForm)
from django.contrib.auth import logout, login
from .models import CustomUser, UserFollowing, Category, Profile
from django.contrib import messages
from main.models import Message, Paintings
from django.http import Http404
# import random
# from taggit.models import Tag
from django.contrib.auth.decorators import login_required
# from actions.models import Action
from actions.utils import create_action
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

# = = = = = = = = = = = =
# Create your views here.
# = = = = = = = = = = = =


def following_and_follower(request, painter):
    try:
        profile_user = get_object_or_404(
            CustomUser,
            username=painter
        )
    except Http404:
        return render(
            request,
            'main/404.html',
            status=404
        )

    all_followers = (
        UserFollowing.objects
        .filter(user_to=profile_user)
        .select_related('user_from', 'user_from__profile')
    )

    all_following = (
        UserFollowing.objects
        .filter(user_from=profile_user)
        .select_related('user_to', 'user_to__profile')
    )

    context = {
        'profile_user': profile_user,
        'users_follower': all_followers,
        'users_following': all_following,
        'followers_count': all_followers.count(),
        'following_count': all_following.count(),
    }

    return render(
        request,
        'users/following_and_follower.html',
        context
    )


class MyLoginView(auth_views.LoginView):
    form_class = LoginForm
    template_name = 'registration/login.html'


def register(request):
    if request.user.is_authenticated:
        return redirect('profile')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
@require_POST
def follow(request, to_follow):
    user_to_follow = get_object_or_404(
        CustomUser,
        username=to_follow
    )
    if request.user in user_to_follow.followers.all():
        messages.info(request, "You are already following this user.")
    elif request.user.username == to_follow:
        messages.info(request, "You can't follow yourself.")
    else:
        UserFollowing.objects.create(
            user_from=request.user, user_to=user_to_follow)
        create_action(request.user, 'started following',
                      user_to_follow, user_to_follow)

    return redirect('painter_profile', painter=to_follow)


@login_required
@require_POST
def unfollow(request, to_unfollow):
    user_to_unfollow = get_object_or_404(
        CustomUser,
        username=to_unfollow
    )
    if request.user.username == to_unfollow:
        messages.info(request, "You can't unfollow yourself.")
    elif request.user not in user_to_unfollow.followers.all():
        messages.info(request, "You are not following this user.")
    else:
        UserFollowing.objects.filter(
            user_from=request.user, user_to=user_to_unfollow).delete()

    return redirect('painter_profile', painter=to_unfollow)


@login_required
def profile_view(request):
    return render(request, 'users/profile.html')


def painter_profile_view(request, painter):
    try:
        painter = get_object_or_404(
            CustomUser,
            username=painter
        )
    except Http404:
        return render(
            request,
            'main/404.html',
            status=404
        )

    context = {
        'painter': painter,
    }

    return render(request, 'users/painter_profile.html', context)


# def logout_view(request):
#     logout(request)
#     return redirect('index')


@login_required
@require_POST
def logout_view(request):
    logout(request)
    return redirect('index')


@login_required
def settings_view(request):
    if request.method == 'POST':
        user_update_form = UserUpdateForm(request.POST, instance=request.user)
        profile_update_form = ProfileUpdateForm(request.POST,
                                                request.FILES, instance=request.user.profile)
        if user_update_form.is_valid() and profile_update_form.is_valid():
            user_update_form.save()
            profile_update_form.save()

            return redirect('profile')
    else:
        user_update_form = UserUpdateForm(instance=request.user)
        profile_update_form = ProfileUpdateForm(instance=request.user.profile)

    # all_categories = [i.slug for i in Category.objects.all()]
    # picture_for_each_category = []
    # for i in range(len(all_categories)):
    #     tagg = get_object_or_404(Tag, slug=all_categories[i])
    #     object_list = Paintings.objects.filter(tags__in=[tagg])
    #     urls = random.choice(object_list).painting.url
    #     picture_for_each_category.append(urls)

    categories = list(Category.objects.all())
    picture_for_each_category = []

    for category in categories:
        painting = (
            Paintings.objects
            .filter(tags__slug=category.slug)
            .order_by('?')
            .first()
        )

        image_url = (
            painting.painting.url
            if painting and painting.painting
            else None
        )

        picture_for_each_category.append(image_url)

    # user_categories = Profile.objects.get(user=request.user).feed_tuner.all()

    context = {
        'user_categories': request.user.profile.feed_tuner.all(),
        'cat_pictures': picture_for_each_category,
        'categories': categories,
        'cat_number': range(len(categories)),
        'user_update_form': user_update_form,
        'profile_update_form': profile_update_form,
    }
    return render(request, 'users/settings.html', context)


@login_required
@require_POST
def feed_tuner(request):
    selected = request.POST.getlist('category')

    profile = Profile.objects.get(user=request.user)
    profile.feed_tuner.clear()

    profile_obj = Profile.objects.get(user=request.user)
    for option in selected:
        category_obj = Category.objects.filter(name=option).first()
        if category_obj:
            profile_obj.feed_tuner.add(category_obj)

    messages.info(
        request,
        "Your feed preferences have been saved successfully."
    )

    return redirect('profile')


@require_POST
def login_demo_user(request):
    user = CustomUser.objects.get(email='demouser@gmail.com')
    next_url = request.POST.get('next_path')
    login(request, user)

    if next_url is None:
        return redirect('profile')
    elif not url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure()):
        return redirect('/profile')
    else:
        return redirect(next_url)
