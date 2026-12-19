from rest_framework import serializers

from apps.assessments.models import FitnessAssessment


class FitnessAssessmentSerializer(serializers.ModelSerializer):
    bmi_category = serializers.CharField(read_only=True)

    class Meta:
        model = FitnessAssessment
        fields = [
            "id",
            "client",
            "trainer",
            "session",
            "assessed_at",
            "weight_kg",
            "height_cm",
            "bmi",
            "bmi_category",
            "body_fat_percentage",
            "muscle_mass_kg",
            "resting_heart_rate",
            "blood_pressure_systolic",
            "blood_pressure_diastolic",
            "vo2_max",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "bmi_category", "created_at", "updated_at"]

    def validate(self, attrs: dict) -> dict:
        weight = attrs.get("weight_kg", getattr(self.instance, "weight_kg", None))
        height = attrs.get("height_cm", getattr(self.instance, "height_cm", None))
        body_fat = attrs.get("body_fat_percentage")
        muscle_mass = attrs.get("muscle_mass_kg")
        session = attrs.get("session", getattr(self.instance, "session", None))
        client = attrs.get("client", getattr(self.instance, "client", None))
        trainer = attrs.get("trainer", getattr(self.instance, "trainer", None))

        if weight is not None and weight <= 0:
            raise serializers.ValidationError({"weight_kg": "weight_kg must be greater than 0."})
        if height is not None and height <= 0:
            raise serializers.ValidationError({"height_cm": "height_cm must be greater than 0."})
        if body_fat is not None and not (0 <= body_fat <= 100):
            raise serializers.ValidationError(
                {"body_fat_percentage": "body_fat_percentage must be between 0 and 100."}
            )
        if muscle_mass is not None and muscle_mass <= 0:
            raise serializers.ValidationError(
                {"muscle_mass_kg": "muscle_mass_kg must be greater than 0."}
            )
        if session is not None:
            if client and session.client_id != client.id:
                raise serializers.ValidationError(
                    {"session": "Linked session belongs to a different client."}
                )
            if trainer and session.trainer_id != trainer.id:
                raise serializers.ValidationError(
                    {"session": "Linked session belongs to a different trainer."}
                )

        # Auto-calculate BMI if omitted or if weight/height changed without an explicit BMI override
        if weight and height and "bmi" not in attrs:
            attrs["bmi"] = FitnessAssessment.calculate_bmi(weight, height)

        return attrs
