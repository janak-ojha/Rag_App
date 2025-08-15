from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    photo = models.ImageField(upload_to='user_photos/', null=True, blank=True)
    address = models.TextField()

    def __str__(self):
        return self.user.username
    


class UploadedPDF(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='uploaded_pdfs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.file.name}"


class UploadedPDFp(models.Model):
    title = models.CharField(max_length=255)
    upload = models.FileField(upload_to='pdfs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)


class PDFChunk(models.Model):
    pdf = models.ForeignKey(UploadedPDFp, on_delete=models.CASCADE, related_name='chunks')
    chunk_text = models.TextField()
    chunk_index = models.IntegerField()


class QAHistory(models.Model):
    question = models.TextField()
    answer = models.TextField()
    pdf_id = models.CharField(max_length=100, null=True)
    context_used = models.IntegerField(default=0)
    search_score = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
