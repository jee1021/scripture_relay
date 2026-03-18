from typing import Any

from django.contrib.auth.base_user import AbstractBaseUser
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.translation import gettext_lazy as _
from datetime import date

from apps.scripture_relay.models.invitation_code import InvitationCode

class SignUp_User(AbstractBaseUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "교회 임원진"
        LEADER = "LEADER","교회리더"
        MEMBER = "MEMBER","교회 청년"
        NEWBELIEVER = "NEWBELIEVER", "새신자/새친구"
        DEACON = "DEACON", "집사님 (장년부)"
        ELDER = "ELDER", "권사님 (장년부)"

    class Gender(models.TextChoices):
        MALE = "MALE", _("남성")
        FEMALE = "FEMALE", _("여성")
        OTHER = "OTHER", _("기타 / 비공개")

    username = models.CharField(
        _("아이디(사용자명)"),
        max_length=14,
        unique=True,
        db_index=True,
        help_text=_("로그인아이디로 사용/영문,숫자조합 추전"),
        error_messages={"unique": _("이미 사용중인 아이디 입니다.")},
    )

    email = models.EmailField(
        _("이메일"),
        unique=True,
        db_index=True,
        error_messages={"unique":_("이미 사용중인 이메일입니다.")}
    )
    nickname = models.CharField(
        _("닉네임"),
        max_length=20,
        blank=True,
        help_text=_("미입력시 아이디(username)사용"),
    )
    birth_date = models.DateField(
        _("생년월일"),
        null=True,
        blank=True,
        help_text=_("나이기반부서/역할자동배정에 사용"),
    )
    phone_number = models.CharField(
        max_length=15,
        blank=True,
        help_text=_("'-'없이 숫자만입력(예: 01012345678)"),
    )
    gender = models.CharField(
        _("성별"),
        max_length=12,
        choices=Gender.choices,
        default=Gender.OTHER,
        help_text=_("역할 자동 배정 시 참고 (예: 장년부 DEACON/ELDER)"),
    )

    role = models.CharField(
        max_length=12,
        choices=Role.choices,
        default=Role.MEMBER,
        db_index=True,
    )
    address = models.CharField(
        _("주소"),
        max_length=280,
        blank=True,
        help_text=_("거주지,교회근처 주소(선택사항)"),
    )
    generation = models.CharField(
        _("부서"),
        max_length=20,
        blank=True,
        null=True,
        help_text=_("청년부(20~39세) 또는 장년부(40세~) 자동 배정"),
    )
    invitation_code = models.ForeignKey(
        InvitationCode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="used_by",
        help_text=_("사용한 초대코드")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
            verbose_name = _("청년부 회원")
            verbose_name_plural = _("청년부 회원")
            ordering = ["-date_joined"]
    def __init__(self,*args: Any, **kwargs:Any):
        super().__init__(*args,**kwargs)

    def __str__(self):
        name =self.nickname or self.username
    @property
    def display_name(self):
        return {self.nickname or ""}.strip() or self.username

    def calculate_age(self) -> int | None:
        if not self.birth_date:
            return None
        today = date.today()
        age = today.year - self.birth_date.year
        if (today.month, today.day) < (self.birth_date.month, self.birth_date.day):
            age -= 1
        return age


def assign_role_and_generation_by_age(self):
        age = self.calculate_age()
        if age is None:
            return
        if 20 <= age <= 39:
            self.generation = "청년부"
            if self.role in(self.Role.DEACON, self.Role.ELDER):
                self.role = self.Role.MEMBER
        elif age >= 40:
            self.generation = "장년부"

        if self.gender == self.Gender.MALE:
            self.role = self.Role.DEACON
        else:
            self.role = self.Role.MEMBER


def clean(self):
        super.clean()
        if self.invitation_code:
            if self.invitation_code.is_used:
                raise ValidationError(
                    {"invitation_code":"이미사용된 초대코드입니다."}
                )
            if hasattr(self.invitation_code, "is_valid")and not self.invitation_code.is_valid:
                raise ValidationError(
                    {"invitation_code":"유효하지 않거나 이미 만료된 초대코드입니다"}
                )
def save(self, *args, **kwargs):
        self.assign_role_and_generation_by_age()

        if self._state.adding:
            with transaction.atomic():
                if self.invitation_code:
                    code = InvitationCode.objects_select_for_update().get(
                        pk= self.invitation_code.pk
                    )
                if code.is_used:
                    raise ValidationError(
                        "이미 사용된 초재코드입니다"
                    )
                self.role = code.assigned_role
                if code.generation:
                    self.generation = code.generation
                code.is_used = True
                code.save(update_fields=["is_used"])
        super().save(*args, **kwargs)


