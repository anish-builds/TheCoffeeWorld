from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.contrib import messages


def staff_login(request):
    """
    Staff login view. Redirects to this page if user tries to access
    ordering system without authentication or staff status.
    
    Only allows login for users with is_staff=True.
    """
    if request.user.is_authenticated and request.user.is_staff:
        # Already logged in as staff, redirect to table selection
        return redirect('orders:select_table')
    
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_staff:
                messages.error(request, 'This account does not have staff access.')
                return render(request, 'registration/staff_login.html', {'form': form})
            login(request, user)
            # Redirect to next page if specified, otherwise to table selection
            next_page = request.GET.get('next', 'orders:select_table')
            return redirect(next_page)
    else:
        form = AuthenticationForm()
    
    return render(request, 'registration/staff_login.html', {'form': form})


def staff_logout(request):
    """
    Logout view. Accepts POST (preferred) or GET for backwards compatibility
    with existing anchor links. Always redirects to homepage.
    """
    logout(request)
    return redirect('home')
