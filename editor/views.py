from django.shortcuts import render, redirect
from django.utils.text import slugify
from django.http import Http404
from .models import Room

def home(request):
    if request.method == "POST":
        raw_name = request.POST.get("room_name", "").strip()
        name = slugify(raw_name)
        if not name:
            return render(request, "editor/home.html", {"error": "نام اتاق معتبر نیست."})
        Room.objects.get_or_create(name=name)
        return redirect("room", room_name=name)
    return render(request, "editor/home.html")

def room(request, room_name):
    if not Room.objects.filter(name=room_name).exists():
        Room.objects.create(name=room_name)
    return render(request, "editor/room.html", {"room_name": room_name})
