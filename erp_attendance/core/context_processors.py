def user_permissions(request):
    return {
        'is_hr': request.user.is_authenticated and request.user.groups.filter(name='HR').exists()
    }
