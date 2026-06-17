from django.contrib import admin
from custom_auth.models import User, Role, UserRole, AccessRule, UserSession

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'last_name', 'first_name', 'patronymic', 'is_active', 'is_staff')
    list_filter = ('is_active', 'is_staff')
    search_fields = ('email', 'first_name', 'last_name')

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')

@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    list_filter = ('role',)

@admin.register(AccessRule)
class AccessRuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_subject', 'resource_name', 'action_name', 'is_allowed')
    list_filter = ('is_allowed', 'resource_name', 'action_name')
    
    def get_subject(self, obj):
        if obj.user:
            return f"User: {obj.user.email}"
        if obj.role:
            return f"Role: {obj.role.name}"
        return "None"
    get_subject.short_description = "Subject"

@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'token', 'created_at', 'expires_at')
    search_fields = ('user__email', 'token')
