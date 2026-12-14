from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .forms import CustomerRegistrationForm

from accounts.decorators import admin_required

# Create your views here.

def register(request):
    if request.method == "POST":
        form = CustomerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful.")
            return redirect("home")  # Redirect to a success page
        else:
            messages.error(request, "Unsuccessful registration. Invalid information.")
    else:
        form = CustomerRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})

@require_POST
def user_logout(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect("login")  # Redirect to a success page
@login_required
def profile(request):
    return render(request, "accounts/profile.html")
