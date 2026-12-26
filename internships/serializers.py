from django.db import transaction
from rest_framework import serializers

from .models import InternshipRequest, StudentProfile


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'student_id', 'full_name', 'email', 'gpa', 'major']

    def validate_gpa(self, value):
        if value < 2:
            raise serializers.ValidationError("GPA must be at least 2.00 to apply for an internship.")
        return value


class NestedStudentProfileSerializer(StudentProfileSerializer):
    class Meta(StudentProfileSerializer.Meta):
        # The default unique check would reject a student's own, unchanged student_id.
        # InternshipRequestSerializer.validate() checks it instead.
        extra_kwargs = {'student_id': {'validators': []}}


class InternshipRequestSerializer(serializers.ModelSerializer):
    """Accepts a 'student' ID, a nested 'student_detail' object, or both.

    Students always act on their own profile, so for them 'student' is optional.
    'student_detail' creates that profile, or updates it if it already exists.
    """
    student = serializers.PrimaryKeyRelatedField(queryset=StudentProfile.objects.all(), required=False)
    student_detail = NestedStudentProfileSerializer(required=False, write_only=True)

    class Meta:
        model = InternshipRequest
        fields = [
            'id', 'student', 'student_detail', 'company_name',
            'position', 'start_date', 'end_date', 'status', 'created_at',
        ]
        read_only_fields = ['status', 'created_at']

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['student_detail'] = StudentProfileSerializer(instance.student).data
        return data

    def validate(self, data):
        # On PATCH, compare against the saved value of whichever date was not sent.
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))
        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })

        profile = self.get_profile(data)
        detail = data.get('student_detail')
        if profile is None and detail is None:
            raise serializers.ValidationError({
                "student_detail": "You have no student profile yet, so send student_detail to create one."
            })
        if detail and 'student_id' in detail:
            others = StudentProfile.objects.filter(student_id=detail['student_id'])
            if profile:
                others = others.exclude(pk=profile.pk)
            if others.exists():
                raise serializers.ValidationError({
                    "student_detail": {"student_id": ["This student ID is already in use."]}
                })
        data['student'] = profile
        return data

    def get_profile(self, data):
        """The profile this request belongs to, or None if the student has none yet."""
        user = self.context['request'].user
        chosen = data.get('student')
        if user.role == 'Admin':
            profile = chosen or getattr(self.instance, 'student', None)
            if profile is None:
                raise serializers.ValidationError({"student": "Admins must choose a student."})
            return profile
        own = StudentProfile.objects.select_related('user').filter(user=user).first()
        if chosen and chosen != own:
            raise serializers.ValidationError({"student": "You can only use your own student profile."})
        return own

    def save_profile(self, validated_data):
        """Create or update the nested profile, then link it to the request."""
        detail = validated_data.pop('student_detail', None)
        if detail is None:
            return
        profile = validated_data['student'] or StudentProfile(user=self.context['request'].user)
        for field, value in detail.items():
            setattr(profile, field, value)
        profile.save()
        validated_data['student'] = profile

    @transaction.atomic
    def create(self, validated_data):
        self.save_profile(validated_data)
        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        self.save_profile(validated_data)
        return super().update(instance, validated_data)
