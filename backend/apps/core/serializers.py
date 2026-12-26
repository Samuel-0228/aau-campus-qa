from rest_framework import serializers

from .models import Course, Department, Tag


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["department_id", "department_code", "department_name", "is_active"]


class CourseSerializer(serializers.ModelSerializer):
    department_code = serializers.CharField(source="department.department_code", read_only=True)
    department_name = serializers.CharField(source="department.department_name", read_only=True)

    class Meta:
        model = Course
        fields = [
            "course_id",
            "course_code",
            "course_name",
            "department_id",
            "department_code",
            "department_name",
        ]


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ["tag_id", "tag_name"]
