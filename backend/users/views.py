
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics
from rest_framework import status

from django.core.mail import send_mail
from django.conf import settings

from .serializer import UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        # Create the new user account
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Send registration confirmation email
        try:
            send_mail(
                subject="Welcome to Study-Grid!",
                message=(
                    f"Hello {user.first_name or user.username},\n\n"
                    "Your Study-Grid account has been successfully registered.\n\n"
                    "You can now log in and start creating quizzes "
                    "from your study notes.\n\n"
                    "Thank you for joining Study-Grid!\n\n"
                    "The Study-Grid Team"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

        except Exception as error:
            print(f"Registration email failed: {error}")

        headers = self.get_success_headers(serializer.data)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=headers,
        )


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "email": user.email,
        })