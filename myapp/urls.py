from rest_framework.authtoken.views import obtain_auth_token
from .views import create_user_profile,login_user,verify_email,reset_password,send_reset_email,upload_pdf
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from .views import upload_pdfs, ask_question, qa_history



urlpatterns = [
    path('create/', create_user_profile, name='create-profile'),
    path('verify-email/<uidb64>/<token>/', verify_email, name='verify-email'),
    path('login/', login_user, name='login'),
    path('forgot-password/', send_reset_email,name='send-forgot-password'),
    path('reset-password/<uidb64>/<token>/', reset_password,name='reset-passowrd'),
    path('upload-pdf/', upload_pdf ,name='upload-pdf'),
    path('upload/', upload_pdfs ,name='upload_pdfs'),
    path('ask/', ask_question,name='askQuestion'),
    path('history/', qa_history ,name='qa_history')
]