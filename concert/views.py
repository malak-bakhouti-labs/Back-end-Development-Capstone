import os
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.views.decorators.http import require_POST
from concert.forms import LoginForm
from concert.models import Concert, ConcertAttending
import requests


def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("index")
    return render(request, "signup.html", {"form": form})


def index(request):
    return render(request, "index.html")


def _records(url, key, demo):
    if not url:
        return demo
    response = requests.get(url, timeout=5)
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict):
        data = data.get(key, [])
    return data if isinstance(data, list) else []


def songs(request):
    demo = [{"id": 1, "title": "Capstone demo song", "lyrics": "Original demonstration text for the song modal."}]
    try:
        records = _records(os.getenv("SONGS_URL"), "songs", demo)
    except (requests.RequestException, ValueError):
        return render(request, "songs.html", {"songs": []}, status=503)
    return render(request, "songs.html", {"songs": records})


def photos(request):
    demo = [{"id": 1, "pic_url": static("images/img.jpeg"), "event_date": "2023-04-14", "event_city": "Indio", "event_state": "California"}]
    try:
        records = _records(os.getenv("PICTURES_URL"), "pictures", demo)
    except (requests.RequestException, ValueError):
        return render(request, "photos.html", {"photos": []}, status=503)
    return render(request, "photos.html", {"photos": records})


def login_view(request):
    form = LoginForm(request, data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("index")
    return render(request, "login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("index")


def concerts(request):
    records = []
    for item in Concert.objects.all().order_by("date"):
        attendee = item.attendee.filter(user=request.user).first() if request.user.is_authenticated else None
        records.append({"concert": item, "status": attendee.attending if attendee else "-"})
    return render(request, "concerts.html", {"concerts": records})


@login_required(login_url="login")
def concert_detail(request, id):
    obj = get_object_or_404(Concert, pk=id)
    attendee = obj.attendee.filter(user=request.user).first()
    return render(request, "concert_detail.html", {"concert_details": obj, "status": attendee.attending if attendee else "-", "attending_choices": ConcertAttending.AttendingChoices.choices})


@login_required(login_url="login")
@require_POST
def concert_attendee(request):
    choice = request.POST.get("attendee_choice")
    if choice not in ConcertAttending.AttendingChoices.values:
        return HttpResponseBadRequest("Invalid attendance choice")
    concert = get_object_or_404(Concert, pk=request.POST.get("concert_id"))
    ConcertAttending.objects.update_or_create(concert=concert, user=request.user, defaults={"attending": choice})
    return redirect("concerts")
