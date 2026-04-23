import re
import secrets
import string
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from people.models import Mentor

User = get_user_model()


class Command(BaseCommand):
    help = 'Генерирует учётные данные (логин/пароль) для всех менторов без User'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Показать что будет сделано, без реальных изменений'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        mentors_without_user = Mentor.objects.filter(
            django_user__isnull=True
        )

        count = mentors_without_user.count()
        if count == 0:
            self.stdout.write(self.style.SUCCESS('Все менторы уже имеют учётные записи'))
            return

        self.stdout.write(f'Найдено {count} менторов без учётной записи\n')

        translit_map = {
            'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd',
            'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
            'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n',
            'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
            'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch',
            'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '',
            'э': 'e', 'ю': 'yu', 'я': 'ya',
        }

        def transliterate(text):
            return ''.join(translit_map.get(ch.lower(), ch) for ch in text)

        created = 0
        skipped = 0

        for mentor in mentors_without_user:
            full_name = mentor.full_name.strip()
            parts = full_name.split()

            if len(parts) >= 2:
                last_name_part = transliterate(parts[0])
                first_initial = transliterate(parts[1][0]) if len(parts[1]) > 0 else ''
                base_username = f"{last_name_part}_{first_initial}".lower()
            else:
                base_username = full_name[:20].lower()

            username = re.sub(r'[^a-zA-Z0-9_.@+-]', '', base_username)
            if not username:
                username = f"mentor_{mentor.id.hex[:8]}"

            original_username = username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{original_username}_{counter}"
                counter += 1

            password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))

            if dry_run:
                self.stdout.write(f'[DRY RUN] {mentor.full_name} -> username: {username}')
                created += 1
                continue

            user = User.objects.create_user(
                username=username,
                password=password,
                first_name=parts[1] if len(parts) > 1 else '',
                last_name=parts[0] if len(parts) > 0 else '',
                role=User.Role.MENTOR,
                mentor_profile=mentor
            )

            mentor.generated_password = password
            mentor.save(update_fields=['generated_password'])

            self.stdout.write(
                self.style.SUCCESS(
                    f'[OK] {mentor.full_name} -> username: {username}, password: {password}'
                )
            )
            created += 1

        if dry_run:
            self.stdout.write(self.style.WARNING(f'\n[DRY RUN] Будет создано {created} записей'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\nСоздано {created} учётных записей'))
