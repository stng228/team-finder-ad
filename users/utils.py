import hashlib
import re
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile

AVATAR_SIZE = 200
AVATAR_FONT_SIZE = 120
AVATAR_COLORS = ["#3498db", "#e74c3c", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c"]


def validate_phone(phone, instance=None):
    if not phone:
        return phone

    phone = re.sub(r"[\s\-\(\)]", "", phone)
    if phone.startswith("8"):
        phone = "+7" + phone[1:]
    if not re.match(r"^\+7\d{10}$", phone):
        raise ValidationError(
            "Телефон должен быть в формате +7XXXXXXXXXX или 8XXXXXXXXXX"
        )

    # Импорт внутри функции, чтобы избежать циклического импорта
    from .models import User

    queryset = User.objects.filter(phone=phone)
    if instance and instance.pk:
        queryset = queryset.exclude(pk=instance.pk)
    if queryset.exists():
        raise ValidationError("Пользователь с таким телефоном уже существует")

    return phone


def validate_github_url(url):
    if url and "github.com" not in url:
        raise ValidationError("Ссылка должна вести на GitHub")
    return url


def generate_avatar(user):
    first_letter = user.name[0].upper() if user.name else "?"
    size = (AVATAR_SIZE, AVATAR_SIZE)
    image = Image.new("RGB", size, _get_avatar_color(user))
    draw = ImageDraw.Draw(image)
    font = _get_font()
    bbox = draw.textbbox((0, 0), first_letter, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    position = ((size[0] - text_width) // 2, (size[1] - text_height) // 2)
    draw.text(position, first_letter, fill="white", font=font)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(
        buffer.getvalue(),
        name=f"avatar_{hashlib.md5(user.email.encode()).hexdigest()[:8]}.png",
    )


def _get_avatar_color(user):
    return AVATAR_COLORS[hash(user.email) % len(AVATAR_COLORS)]


def _get_font():
    try:
        return ImageFont.truetype("arial.ttf", AVATAR_FONT_SIZE)
    except:
        return ImageFont.load_default()
