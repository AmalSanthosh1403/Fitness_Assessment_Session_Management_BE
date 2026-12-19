from django.db import transaction
from rest_framework import serializers

from apps.users.models import ClientProfile, TrainerAvailability, TrainerProfile, User


class UserSerializer(serializers.ModelSerializer):
    trainer_profile_id = serializers.SerializerMethodField()
    client_profile_id = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "phone_number",
            "trainer_profile_id",
            "client_profile_id",
        ]
        read_only_fields = ["id", "role", "trainer_profile_id", "client_profile_id"]

    def get_trainer_profile_id(self, obj: User) -> int | None:
        return obj.trainer_profile.id if hasattr(obj, "trainer_profile") else None

    def get_client_profile_id(self, obj: User) -> int | None:
        return obj.client_profile.id if hasattr(obj, "client_profile") else None


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(
        choices=[User.Role.CLIENT, User.Role.TRAINER],
        default=User.Role.CLIENT,
    )
    specialization = serializers.CharField(required=False, allow_blank=True, write_only=True)
    experience_years = serializers.IntegerField(required=False, min_value=0, write_only=True)
    height_cm = serializers.DecimalField(
        required=False, max_digits=5, decimal_places=2, write_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "specialization",
            "experience_years",
            "height_cm",
        ]
        read_only_fields = ["id"]

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        password = validated_data.pop("password")
        specialization = validated_data.pop("specialization", "")
        experience_years = validated_data.pop("experience_years", 0)
        height_cm = validated_data.pop("height_cm", None)

        user = User.objects.create_user(password=password, **validated_data)
        if user.role == User.Role.TRAINER:
            TrainerProfile.objects.create(
                user=user,
                specialization=specialization,
                experience_years=experience_years,
            )
        else:
            ClientProfile.objects.create(user=user, height_cm=height_cm)
        return user


class TrainerProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = TrainerProfile
        fields = [
            "id",
            "user",
            "specialization",
            "experience_years",
            "bio",
            "is_active",
            "created_at",
        ]
        read_only_fields = ["id", "user", "created_at"]


class ClientProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = ClientProfile
        fields = [
            "id",
            "user",
            "date_of_birth",
            "gender",
            "height_cm",
            "emergency_contact",
            "created_at",
        ]
        read_only_fields = ["id", "user", "created_at"]


class TrainerAvailabilitySerializer(serializers.ModelSerializer):
    day_name = serializers.CharField(source="get_day_of_week_display", read_only=True)

    class Meta:
        model = TrainerAvailability
        fields = [
            "id",
            "trainer",
            "day_of_week",
            "day_name",
            "start_time",
            "end_time",
            "is_active",
        ]
        read_only_fields = ["id", "day_name"]

    def validate(self, attrs: dict) -> dict:
        instance = self.instance
        trainer = attrs.get("trainer", instance.trainer if instance else None)
        day_of_week = attrs.get("day_of_week", instance.day_of_week if instance else None)
        start_time = attrs.get("start_time", instance.start_time if instance else None)
        end_time = attrs.get("end_time", instance.end_time if instance else None)

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError(
                {"end_time": "Availability end_time must be after start_time."}
            )

        if trainer is not None and day_of_week is not None and start_time and end_time:
            overlapping = TrainerAvailability.objects.filter(
                trainer=trainer,
                day_of_week=day_of_week,
                is_active=True,
                start_time__lt=end_time,
                end_time__gt=start_time,
            )
            if instance:
                overlapping = overlapping.exclude(pk=instance.pk)
            if overlapping.exists():
                raise serializers.ValidationError(
                    "This availability window overlaps with an existing active slot."
                )

        return attrs
