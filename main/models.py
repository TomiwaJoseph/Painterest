from uuid import uuid4
from django.conf import settings
from django.urls import reverse
from taggit.managers import TaggableManager
from io import BytesIO
from django.core.files.uploadedfile import InMemoryUploadedFile, UploadedFile
from PIL import Image
from django.db import models


class Paintings(models.Model):
    adder = models.ForeignKey(settings.AUTH_USER_MODEL,
                              on_delete=models.CASCADE, related_name='painter')
    painting = models.ImageField(upload_to='paintings', blank=True)
    title = models.CharField(max_length=50, blank=False)
    slug = models.SlugField(max_length=50)
    artist_name = models.CharField(max_length=50, blank=True)
    date_painted = models.DateTimeField(auto_now_add=True, db_index=True)
    tags = TaggableManager()

    def __str__(self):
        return "{}'s {}".format(self.adder, self.title)

    class Meta:
        verbose_name_plural = 'Paintings'
        ordering = ('-date_painted',)

    def get_absolute_url(self):
        return reverse('view_paint', args=[self.pk, self.slug])

    def save(self, *args, **kwargs):
        # Only process the image when a new image has actually been uploaded.
        new_image = isinstance(
            getattr(self.painting, '_file', None), UploadedFile)

        if new_image:
            img = Image.open(self.painting)

            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, 'white')
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.getchannel('A'))
                img = background
            else:
                img = img.convert('RGB')

            output = BytesIO()
            img.save(output, format='JPEG', quality=95, optimize=True)
            output.seek(0)

            # Only generate a slug for a new painting.
            if not self.pk:
                self.slug = uuid4().hex

            image_name = f'{self.slug}.jpg'

            self.painting = InMemoryUploadedFile(
                output,
                'ImageField',
                image_name,
                'image/jpeg',
                output.getbuffer().nbytes,
                None
            )

        elif not self.pk and self.painting:
            # Safety fallback for a new painting.
            self.slug = uuid4().hex

        super().save(*args, **kwargs)


class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL,
                               on_delete=models.CASCADE, related_name='message_sender')
    recepient = models.ForeignKey(settings.AUTH_USER_MODEL,
                                  on_delete=models.CASCADE, related_name='message_recepient')
    subject = models.CharField(default='Some subject', max_length=100)
    message = models.TextField(blank=False)
    read = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return '{} sent {} a message'.format(self.sender, self.recepient)

    class Meta:
        ordering = ('-timestamp',)


class Comment(models.Model):
    painting = models.ForeignKey(Paintings,
                                 on_delete=models.CASCADE, related_name='paint_comments')
    body = models.CharField(max_length=255)
    commenter = models.ForeignKey(settings.AUTH_USER_MODEL,
                                  on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return '{} commented on {}'.format(self.commenter, self.painting)


class PaintTries(models.Model):
    painting = models.ForeignKey(
        Paintings,
        on_delete=models.CASCADE,
        related_name='painted'
    )
    tryer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    tries = models.ImageField(upload_to='painting-tries')
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return '{} tried {}'.format(self.tryer, self.painting)

    def save(self, *args, **kwargs):
        img = Image.open(self.tries)

        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, 'white')

            if img.mode == 'P':
                img = img.convert('RGBA')

            background.paste(img, mask=img.getchannel('A'))
            img = background
        else:
            img = img.convert('RGB')

        output = BytesIO()
        img.save(output, format='JPEG', quality=95, optimize=True)
        output.seek(0)

        the_hex = uuid4().hex

        self.tries = InMemoryUploadedFile(
            output,
            'ImageField',
            f'{the_hex}.jpg',
            'image/jpeg',
            output.getbuffer().nbytes,
            None
        )

        super().save(*args, **kwargs)

    class Meta:
        verbose_name_plural = 'Paint Tries'
        verbose_name = 'Paint Try'
        ordering = ('-created',)


class Folder(models.Model):
    name = models.CharField(max_length=50, blank=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             related_name='folder_owner', on_delete=models.CASCADE)
    saved_painting = models.ManyToManyField(
        Paintings, through="FolderMember", blank=True)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user}'s folder -> {self.name}"

    class Meta:
        ordering = ('-date_created',)
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'name'],
                name='unique_folder_name_per_user'
            ),
        ]


class FolderMember(models.Model):
    painting = models.ForeignKey(Paintings, on_delete=models.CASCADE)
    folder = models.ForeignKey(Folder, on_delete=models.CASCADE)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.painting.title}"

    class Meta:
        ordering = ('-date_added',)
        constraints = [
            models.UniqueConstraint(
                fields=['folder', 'painting'],
                name='unique_painting_per_folder',
            ),
        ]
