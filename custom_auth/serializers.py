from rest_framework import serializers
from django.contrib.auth import authenticate
from custom_auth.models import User, AccessRule, Role

class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_repeat = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('email', 'first_name', 'last_name', 'patronymic', 'password', 'password_repeat')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_repeat']:
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_repeat')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            email=validated_data['email'],
            password=password,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            patronymic=validated_data.get('patronymic', '')
        )
        return user

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'patronymic', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'email', 'is_active', 'created_at', 'updated_at')

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                raise serializers.ValidationError("Incorrect email or password.")

            if not user.is_active:
                raise serializers.ValidationError("User account is deleted or inactive.")

            if not user.check_password(password):
                raise serializers.ValidationError("Incorrect email or password.")

            attrs['user'] = user
        else:
            raise serializers.ValidationError("Must include both 'email' and 'password'.")

        return attrs

class AccessRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccessRule
        fields = '__all__'

    def validate(self, attrs):
        user = attrs.get('user')
        role = attrs.get('role')

        if not user and not role:
            raise serializers.ValidationError("Either 'user' or 'role' must be specified.")
        if user and role:
            raise serializers.ValidationError("Specify either 'user' or 'role', not both.")
        
        return attrs
