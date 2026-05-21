from django.core.management.base import BaseCommand

from theater.models import Category, Employee, Rank, RoleType, Voice


class Command(BaseCommand):
    help = 'Обновление справочников категорий, званий и голосов'

    def handle(self, *args, **options):
        default_cat, _ = Category.objects.get_or_create(name='Артист высшей категории')
        for name in (
            'Артист первой категории',
            'Артист второй категории',
        ):
            Category.objects.get_or_create(name=name)

        old_drama = Category.objects.filter(name='Драма').first()
        if old_drama:
            Employee.objects.filter(category=old_drama).update(category=default_cat)
            old_drama.delete()

        for name in ('Заслуженный артист', 'Народный артист', 'Артист'):
            Rank.objects.get_or_create(name=name)

        for name in ('Сопрано', 'Меццо-сопрано', 'Тенор', 'Баритон', 'Бас'):
            Voice.objects.get_or_create(name=name)

        for name in ('Главная', 'Второстепенная'):
            RoleType.objects.get_or_create(name=name)

        self.stdout.write(self.style.SUCCESS('Reference data updated.'))
