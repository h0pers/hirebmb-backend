from django.contrib.auth import get_user_model
from wagtail.users.forms import UserCreationForm, UserEditForm

User = get_user_model()


class WagtailUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username", None)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["email", "first_name", "last_name"]


class WagtailUserEditForm(UserEditForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username", None)

    class Meta(UserEditForm.Meta):
        model = User
        fields = [
            "email",
            "first_name",
            "last_name",
            "is_active",
            "is_superuser",
            "groups",
        ]
