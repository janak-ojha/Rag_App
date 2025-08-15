from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import UserProfileSerializer
from django.contrib.auth import authenticate
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.models import User
from .utils import generate_verification_token
from django.conf import settings
from django.core.mail import send_mail
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import UploadedPDFSerializer
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import UploadedPDFp, PDFChunk
from .serializers import UploadedPDFSerializer
from PyPDF2 import PdfReader
from .pinecone import upsert_to_pinecone
import textwrap
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .qa_utils import answer_query
from .serializers import QAHistorySerializer
from .models import QAHistory


@api_view(['POST'])
def create_user_profile(request):
    serializer = UserProfileSerializer(data=request.data)
    if serializer.is_valid():
        profile = serializer.save()
        user = profile.user
        user.is_active = False  # deactivate until verified
        user.save()

        # Generate token
        uid, token = generate_verification_token(user)

        activation_link = f"http://localhost:8004/api/verify-email/{uid}/{token}/"

        # Send email
        send_mail(
            'Verify your email',
            f'Hi {user.username}, please verify your account by clicking the link:\n\n{activation_link}',
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )

        return Response({
            "message": "Registration successful. Please check your email to verify your account."
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(['GET'])
def verify_email(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (User.DoesNotExist, ValueError):
        return Response({"error": "Invalid activation link"}, status=400)

    if default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        return Response({"message": "Email verified successfully. You can now log in."})
    else:
        return Response({"error": "Invalid or expired token"}, status=400)




@api_view(['POST'])
def login_user(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)

    if user is not None:
        # Regenerate token each login if desired (optional)
        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)
        
        return Response({
            "message": "Login successful",
            "token": token.key,
            "user_id": user.id,
            "username": user.username,
            "email": user.email
        })
    else:
        return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
def send_reset_email(request):
    email = request.data.get('email')
    try:
        user = User.objects.get(email=email)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_link = f"http://localhost:8004/api/reset-password/{uid}/{token}/"

        send_mail(
            subject='Reset your password',
            message=f'Hi {user.username}, click the link below to reset your password:\n\n{reset_link}',
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
        )
        return Response({'message': 'Password reset email sent'})
    except User.DoesNotExist:
        return Response({'error': 'User with this email does not exist'}, status=400)
    




@api_view(['POST'])
def reset_password(request, uidb64, token):
    password = request.data.get('password')
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)

        if default_token_generator.check_token(user, token):
            user.set_password(password)
            user.save()
            return Response({'message': 'Password reset successful'})
        else:
            return Response({'error': 'Invalid or expired token'}, status=400)

    except (User.DoesNotExist, ValueError):
        return Response({'error': 'Invalid link'}, status=400)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def upload_pdf(request):
    serializer = UploadedPDFSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(user=request.user)
        return Response({'message': 'PDF uploaded successfully', 'data': serializer.data}, status=201)
    return Response(serializer.errors, status=400)





# @api_view(['POST'])
# def upload_pdfs(request):
#     pdf_file = request.FILES['upload']
#     title = request.data.get('title', 'Untitled')

#     # Save the uploaded PDF
#     pdf_instance = UploadedPDFp.objects.create(title=title, upload=pdf_file)

#     # Extract full text from PDF
#     reader = PdfReader(pdf_instance.upload)
#     full_text = "\n".join(page.extract_text() for page in reader.pages if page.extract_text())

#     # Call embedding + upsert (this will clean, chunk, embed, and insert)
#     chunks, _ = upsert_chunks_to_pinecone(pdf_instance.id, full_text)

#     # Save chunks in your DB
#     for idx, chunk in enumerate(chunks):
#         PDFChunk.objects.create(pdf=pdf_instance, chunk_text=chunk, chunk_index=idx)

#     return Response({"message": "PDF uploaded and processed successfully"})

@api_view(['POST'])
def upload_pdfs(request):
    pdf_file = request.FILES['upload']
    title = request.data.get('title', 'Untitled')

    # Save the uploaded PDF
    pdf_instance = UploadedPDFp.objects.create(title=title, upload=pdf_file)

    # Extract full text from PDF
    reader = PdfReader(pdf_instance.upload)
    full_text = "\n".join(page.extract_text() for page in reader.pages if page.extract_text())

    # Call embedding + upsert
    chunks, _ = upsert_to_pinecone(pdf_instance.id, full_text)

    # Save chunks in your DB
    for idx, chunk in enumerate(chunks):
        PDFChunk.objects.create(pdf=pdf_instance, chunk_text=chunk, chunk_index=idx)

    # ✅ Return the pdf_id in the response
    return Response({
        "message": "PDF uploaded and processed successfully",
        "pdf_id": pdf_instance.id
    })




@api_view(['POST'])
def ask_question(request):
    query = request.data.get("question")
    pdf_id = request.data.get("pdf_id")

    if not query or not pdf_id:
        return Response({"error": "Both question and pdf_id are required"}, status=400)

    answer = answer_query(query, pdf_id)
    return Response({"question": query, "answer": answer})


@api_view(['GET'])
def qa_history(request):
    queryset = QAHistory.objects.all().order_by('-asked_at')
    serializer = QAHistorySerializer(queryset, many=True)
    return Response(serializer.data)
