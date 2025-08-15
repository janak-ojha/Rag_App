from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UserProfile,UploadedPDF,QAHistory,UploadedPDFp

class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = UserProfile
        fields = ['username', 'email', 'password', 'address', 'photo']

    def create(self, validated_data):
        username = validated_data.pop('username')
        email = validated_data.pop('email')
        password = validated_data.pop('password')

        # Create user
        user = User.objects.create_user(username=username, email=email, password=password)

        # Create UserProfile
        profile = UserProfile.objects.create(user=user, **validated_data)
        return profile

class UploadedPDFSerializerp(serializers.ModelSerializer):
    class Meta:
        model = UploadedPDFp
        fields = ['id', 'file', 'uploaded_at']



class UploadedPDFSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedPDF
        fields = ['id', 'title', 'upload', 'uploaded_at']


class QAHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = QAHistory
        fields = '__all__'
