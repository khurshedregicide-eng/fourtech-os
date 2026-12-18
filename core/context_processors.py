from django.db.models import Q
from .models import Branch, EmployeeProfile



def branch_context(request):
    if not request.user.is_authenticated: return {}
    p=getattr(request.user, 'profile', None)
    if request.user.is_superuser or (p and p.role in ['owner','admin']): qs=Branch.objects.filter(is_active=True)
    elif p: qs=Branch.objects.filter(Q(employees__user=request.user)|Q(assigned_employees__user=request.user), is_active=True).distinct()
    else: qs=Branch.objects.none()
    return {'available_branches':qs, 'active_branch_id':request.session.get('active_branch_id') or (p.branch_id if p else None)}
