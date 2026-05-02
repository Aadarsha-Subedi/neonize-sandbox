from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Tenant


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = [
            'id',
            'name',
            'description',
            'domain_url',
            'schema_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TenantDetailSerializer(TenantSerializer):
    """Extended serializer for detailed tenant information"""
    
    class Meta(TenantSerializer.Meta):
        fields = TenantSerializer.Meta.fields


class TenantSignupSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new tenant with single user account.
    
    Creates a Tenant in the public schema along with its dedicated schema.
    The user credentials are stored directly in the Tenant model.
    """
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Password must be at least 8 characters long'
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Enter the same password as before'
    )
    domain_url = serializers.CharField(
        required=True,
        help_text='Domain URL for this tenant (e.g., tenant1.example.com)'
    )
    schema_name = serializers.CharField(
        required=True,
        help_text='Database schema name (e.g., tenant_1)'
    )

    class Meta:
        model = Tenant
        fields = ['name', 'email', 'password', 'password2', 'domain_url', 'schema_name', 'description']
        extra_kwargs = {
            'description': {'required': False},
        }

    def validate_password(self, value):
        """Validate password strength"""
        if len(value) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters long."
            )
        return value

    def validate(self, data):
        """Validate that the passwords match"""
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {"password": "Passwords must match."}
            )
        return data

    def validate_email(self, value):
        """Validate that email is unique across all tenants"""
        if Tenant.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return value

    def validate_domain_url(self, value):
        """Validate that domain_url is unique"""
        if Tenant.objects.filter(domain_url=value).exists():
            raise serializers.ValidationError(
                "A tenant with this domain URL already exists."
            )
        return value

    def validate_schema_name(self, value):
        """Validate that schema_name is unique"""
        if Tenant.objects.filter(schema_name=value).exists():
            raise serializers.ValidationError(
                "A tenant with this schema name already exists."
            )
        return value

    def create(self, validated_data):
        """Create a new tenant with schema and user credentials"""
        validated_data.pop('password2')
        password = validated_data.pop('password')
        
        # Create tenant in public schema
        tenant = Tenant.objects.create(**validated_data)
        
        # Set and hash password
        tenant.set_password(password)
        tenant.save()
        
        return tenant


class TenantLoginSerializer(serializers.Serializer):
    """
    Serializer for tenant-scoped user login.
    
    This is used when a user logs in to their tenant via their domain/subdomain.
    The tenant is identified automatically from the request context.
    """
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, data):
        """Validate email and password against tenant"""
        email = data.get('email')
        password = data.get('password')
        
        # Get tenant from the request (should be set by middleware)
        request = self.context.get('request')
        tenant = getattr(request, 'tenant', None)
        
        if not tenant:
            raise serializers.ValidationError(
                "Unable to identify tenant. Please access via your tenant domain."
            )
        
        # Verify email matches tenant
        if tenant.email != email:
            raise serializers.ValidationError(
                "Invalid email or password."
            )
        
        # Verify password
        if not tenant.check_password(password):
            raise serializers.ValidationError(
                "Invalid email or password."
            )
        
        data['tenant'] = tenant
        return data


class SignupSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Password must be at least 8 characters long'
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Enter the same password as before'
    )

    class Meta:
        model = User
        fields = ['email', 'password', 'password2', 'first_name', 'last_name']
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
        }

    def validate(self, data):
        """Validate that the passwords match"""
        if data['password'] != data['password2']:
            raise serializers.ValidationError(
                {"password": "Passwords must match."}
            )
        return data

    def validate_email(self, value):
        """Validate that email is unique"""
        if User.objects.filter(email=value, username=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )
        return value

    def create(self, validated_data):
        """Create and return a new user"""
        validated_data.pop('password2')
        password = validated_data.pop('password')
        
        # Use email as username
        user = User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            password=password,
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for user login"""
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate(self, data):
        """Validate email and password"""
        email = data.get('email')
        password = data.get('password')

        try:
            user = User.objects.get(email=email, username=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                "Invalid email or password."
            )

        # Check if password is correct
        if not user.check_password(password):
            raise serializers.ValidationError(
                "Invalid email or password."
            )

        data['user'] = user
        return data
