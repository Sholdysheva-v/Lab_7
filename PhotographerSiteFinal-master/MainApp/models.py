from django.db import models
from django.utils.text import slugify
from django.urls import reverse
from enum import Enum


class PhotoSessionType(models.TextChoices):
    """Перечисление типов фотосессий"""
    PET = 'pet', 'Съемка питомца'
    LANDSCAPE = 'landscape', 'Ландшафтная съемка'
    PRODUCT = 'product', 'Предметная съемка'
    PORTRAIT = 'portrait', 'Портретная съемка'
    WEDDING = 'wedding', 'Свадебная съемка'
    EVENT = 'event', 'Событийная съемка'


class PhotoSessionStatus(models.TextChoices):
    """Перечисление статусов фотосессий"""
    PLANNED = 'planned', 'Запланирована'
    IN_PROGRESS = 'in_progress', 'В процессе'
    PROCESSING = 'processing', 'Обработка фотографий'
    COMPLETED = 'completed', 'Завершена'
    CANCELLED = 'cancelled', 'Отменена'


class PhotoSessionManager(models.Manager):
    """Пользовательский менеджер для модели PhotoSession"""
    
    def active(self):
        """Возвращает активные фотосессии (не отмененные)"""
        return self.exclude(status=PhotoSessionStatus.CANCELLED)
    
    def by_type(self, session_type):
        """Фильтрация по типу фотосессии"""
        return self.filter(session_type=session_type)
    
    def completed(self):
        """Возвращает завершенные фотосессии"""
        return self.filter(status=PhotoSessionStatus.COMPLETED)
    
    def in_progress(self):
        """Возвращает фотосессии в процессе"""
        return self.filter(status__in=[
            PhotoSessionStatus.PLANNED,
            PhotoSessionStatus.IN_PROGRESS,
            PhotoSessionStatus.PROCESSING
        ])
    
    def by_price_range(self, min_price=None, max_price=None):
        """Фильтрация по диапазону цен"""
        queryset = self.get_queryset()
        if min_price is not None:
            queryset = queryset.filter(price__gte=min_price)
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)
        return queryset


class PhotoSession(models.Model):
    """Модель фотосессии"""
    
    title = models.CharField(
        max_length=200, 
        verbose_name='Название фотосессии',
        help_text='Краткое название фотосессии'
    )
    
    slug = models.SlugField(
        max_length=200, 
        unique=True, 
        verbose_name='Слаг',
        help_text='URL-адрес фотосессии (генерируется автоматически)'
    )
    
    description = models.TextField(
        verbose_name='Описание',
        help_text='Подробное описание фотосессии'
    )
    
    session_type = models.CharField(
        max_length=20,
        choices=PhotoSessionType.choices,
        default=PhotoSessionType.PORTRAIT,
        verbose_name='Тип фотосессии'
    )
    
    status = models.CharField(
        max_length=20,
        choices=PhotoSessionStatus.choices,
        default=PhotoSessionStatus.PLANNED,
        verbose_name='Статус'
    )
    
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        verbose_name='Цена',
        help_text='Стоимость фотосессии в рублях'
    )
    
    duration_hours = models.PositiveIntegerField(
        verbose_name='Длительность (часы)',
        help_text='Продолжительность фотосессии в часах'
    )
    
    location = models.CharField(
        max_length=300,
        verbose_name='Место проведения',
        help_text='Адрес или описание места проведения фотосессии'
    )
    
    photographer_name = models.CharField(
        max_length=100,
        verbose_name='Имя фотографа'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )
    
    is_featured = models.BooleanField(
        default=False,
        verbose_name='Рекомендуемая',
        help_text='Отображать на главной странице'
    )
    
    # Пользовательский менеджер
    objects = PhotoSessionManager()
    
    class Meta:
        verbose_name = 'Фотосессия'
        verbose_name_plural = 'Фотосессии'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['session_type']),
            models.Index(fields=['status']),
            models.Index(fields=['slug']),
        ]
    
    def __str__(self):
        return f'{self.title} ({self.get_session_type_display()})'
    
    def save(self, *args, **kwargs):
        """Автоматическое создание слага при сохранении"""
        if not self.slug:
            from django.utils.text import slugify
            import re
            
            # Преобразуем русский текст в латиницу
            translit_dict = {
                'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'e',
                'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
                'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
                'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch',
                'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
                ' ': '-'
            }
            
            title_lower = self.title.lower()
            translit_title = ''.join(translit_dict.get(char, char) for char in title_lower)
            self.slug = re.sub(r'[^\w\s-]', '', translit_title).strip().replace(' ', '-')
            
            # Обеспечиваем уникальность слага
            counter = 1
            original_slug = self.slug
            while PhotoSession.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f'{original_slug}-{counter}'
                counter += 1
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        """Получение URL для объекта"""
        return reverse('photo_session_detail', kwargs={'slug': self.slug})
    
    def get_status_color(self):
        """Возвращает цвет для статуса (для использования в шаблонах)"""
        status_colors = {
            PhotoSessionStatus.PLANNED: 'blue',
            PhotoSessionStatus.IN_PROGRESS: 'yellow',
            PhotoSessionStatus.PROCESSING: 'orange',
            PhotoSessionStatus.COMPLETED: 'green',
            PhotoSessionStatus.CANCELLED: 'red',
        }
        return status_colors.get(self.status, 'gray')
