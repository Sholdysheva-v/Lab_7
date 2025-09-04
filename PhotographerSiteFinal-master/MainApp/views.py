from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from datetime import datetime
from .models import PhotoSession, PhotoSessionType, PhotoSessionStatus



def index(request):
    # Получаем рекомендуемые фотосессии из БД
    featured_sessions = PhotoSession.objects.filter(is_featured=True)[:6]
    return render(request, 'index.html', {
        'title': 'Фотоуслуги',
        'current_year': datetime.now().year,
        'featured_sessions': featured_sessions,
    })

def order(request, order_id):
    if order_id == 1:
        order_data = {
            'order_id': order_id,
            'order_exists': True,
            'order_date': '25.04.2025',
            'order_status': 'Фотографии в обработке',
            'delivery_address': 'г. Новосибирск, ул. Фрунзе, д. 19',
            'items': [
                {'name': 'Фотосессия питомца', 'quantity': 1, 'price': 4000},
                {'name': 'Ландшафтная съемка"', 'quantity': 1, 'price': 2000},
            ],
            'total_price': 6000,
        }
    else:
        raise Http404("Заказ не найден")
    return render(request, 'order.html', order_data)


def date_delivery(request, year, month, day):
    delivery_date = datetime(year, month, day)
    min_date = datetime(2023, 5, 10)  # Минимальная дата доставки
    
    if delivery_date < min_date:
        return redirect('index')
    
    return HttpResponse(f"Фотосъемка назначена на {day}.{month}.{year}")

def page_not_found(request, exception):
    return render(request, '404.html', {
        'error_message': str(exception)
    }, status=404)


# Новые views для работы с фотосессиями

def photo_sessions_list(request):
    """Список всех фотосессий"""
    sessions = PhotoSession.objects.active()
    
    # Фильтрация по типу
    session_type = request.GET.get('type')
    if session_type and session_type in [choice[0] for choice in PhotoSessionType.choices]:
        sessions = sessions.filter(session_type=session_type)
    
    # Фильтрация по статусу
    status = request.GET.get('status')
    if status and status in [choice[0] for choice in PhotoSessionStatus.choices]:
        sessions = sessions.filter(status=status)
    
    # Сортировка
    sort_by = request.GET.get('sort', '-created_at')  # По умолчанию сортировка по дате создания
    
    # Допустимые варианты сортировки
    allowed_sorts = {
        'price_asc': 'price',           # Цена по возрастанию
        'price_desc': '-price',         # Цена по убыванию
        'title_asc': 'title',           # Название по алфавиту
        'title_desc': '-title',         # Название по алфавиту (убывание)
        'date_asc': 'created_at',       # Дата по возрастанию
        'date_desc': '-created_at',     # Дата по убыванию (новые сначала)
        'duration_asc': 'duration_hours',   # Длительность по возрастанию
        'duration_desc': '-duration_hours', # Длительность по убыванию
    }
    
    if sort_by in allowed_sorts:
        sessions = sessions.order_by(allowed_sorts[sort_by])
    else:
        sessions = sessions.order_by('-created_at')  # Значение по умолчанию
    
    # Варианты сортировки для шаблона
    sort_options = [
        ('date_desc', 'Новые сначала'),
        ('date_asc', 'Старые сначала'),
        ('price_asc', 'Цена: по возрастанию'),
        ('price_desc', 'Цена: по убыванию'),
        ('title_asc', 'Название: А-Я'),
        ('title_desc', 'Название: Я-А'),
        ('duration_asc', 'Длительность: короткие сначала'),
        ('duration_desc', 'Длительность: длинные сначала'),
    ]
    
    context = {
        'sessions': sessions,
        'session_types': PhotoSessionType.choices,
        'session_statuses': PhotoSessionStatus.choices,
        'sort_options': sort_options,
        'current_type': session_type,
        'current_status': status,
        'current_sort': sort_by,
    }
    
    return render(request, 'photo_sessions_list.html', context)


def photo_session_detail(request, slug):
    """Детальная информация о фотосессии по слагу"""
    session = get_object_or_404(PhotoSession, slug=slug)
    
    # Похожие фотосессии того же типа
    related_sessions = PhotoSession.objects.filter(
        session_type=session.session_type
    ).exclude(id=session.id).filter(is_featured=True)[:3]
    
    context = {
        'session': session,
        'related_sessions': related_sessions,
    }
    
    return render(request, 'photo_session_detail.html', context)


def photo_sessions_by_type(request, session_type):
    """Фотосессии определенного типа"""
    if session_type not in [choice[0] for choice in PhotoSessionType.choices]:
        raise Http404("Тип фотосессии не найден")
    
    sessions = PhotoSession.objects.by_type(session_type)
    type_display = dict(PhotoSessionType.choices)[session_type]
    
    context = {
        'sessions': sessions,
        'session_type': session_type,
        'type_display': type_display,
    }
    
    return render(request, 'photo_sessions_by_type.html', context)

