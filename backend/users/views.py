
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics
from rest_framework import status

from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from premailer import transform
from pathlib import Path
from django.conf import settings

from .serializer import UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [AllowAny]
    
    # Override the create method to send a registration confirmation email after user creation
    # Django REST framework already has a create() method, but we are overrriding it to customize the registration 
    # process
    def create(self, request, *args, **kwargs):
        # This three lines habdle user creation
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Send registration confirmation email
        try:
            # Template context. This containes information that django can insert into an HTML template
            context = {
                "first_name": user.first_name or user.username,
                "login_url": "http://localhost:3000/login",
            }

            # Load HTML template
            html_content = render_to_string(
                "users/welcome_email.html",
                context
            )

            # Load external CSS
            css_path = (
                Path(settings.BASE_DIR)
                / "users"
                / "templates"
                / "users"
                / "welcome_email.css"
            )
            
            # Here we open the CSS file and read its contents
            with open(css_path, encoding="utf-8") as css_file:
                css_content = css_file.read()

            '''
                This is where Premailer comes in. Most emails clients, include Gamial, have restriction on how CSS is loaded
                For example, an external stylesheet might not work reliable inside an email.
                Premailer takes your HTML and separates CSS and converts teh CSS rule into inlines styles.
            '''
            html_content = transform(
                html_content,
                css_text=css_content
            )

            # Create plain-text fallback. It removes HTML tags
            text_content = strip_tags(html_content)

            # EmailMultiAlternatives is  Django class that allows us to send emails containing multiple content formats
            email = EmailMultiAlternatives(
                subject="Welcome to Study-Grid!",
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email],
            )

            email.attach_alternative(html_content, "text/html")
            email.send(fail_silently=False)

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