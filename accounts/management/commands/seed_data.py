import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from accounts.models import User
from people.models import Student, Mentor
from catalog.models import Course, Room
from groups.models import Group, Enrollment
from finance.models import Invoice, Payment, Expense, Income
from attendance.models import Attendance
from audit.models import ActionLog


class Command(BaseCommand):
    help = 'Заполняет базу данных тестовыми данными для демонстрации'

    def handle(self, *args, **kwargs):
        self.stdout.write('🚀 Начинаем заполнение базы данных...')

        # ==================== ПОЛЬЗОВАТЕЛИ ====================
        self.stdout.write('📝 Создаём пользователей...')
        
        users_data = [
            {'username': 'director', 'email': 'director@itruncoursar.kg', 'role': User.Role.DIRECTOR,
             'first_name': 'Айчүрөк', 'last_name': 'Директорова'},
            {'username': 'admin', 'email': 'admin@itruncoursar.kg', 'role': User.Role.ADMIN,
             'first_name': 'Админ', 'last_name': 'Админов'},
            {'username': 'manager1', 'email': 'manager1@itruncoursar.kg', 'role': User.Role.MANAGER,
             'first_name': 'Айгерим', 'last_name': 'Менеджеровна'},
            {'username': 'manager2', 'email': 'manager2@itruncoursar.kg', 'role': User.Role.MANAGER,
             'first_name': 'Бакыт', 'last_name': 'Менеджеров'},
        ]

        users = {}
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={
                    'email': user_data['email'],
                    'role': user_data['role'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                }
            )
            if created:
                user.set_password('123456')
                user.save()
            users[user_data['username']] = user
        
        self.stdout.write(f'   ✓ Создано {len(users)} пользователей')

        # ==================== КУРСЫ ====================
        self.stdout.write('📚 Создаём курсы...')
        
        courses_data = [
            {'name': 'Python Developer', 'category': Course.Category.IT, 'default_price': 5000, 'duration_months': 8},
            {'name': 'Frontend Developer', 'category': Course.Category.IT, 'default_price': 4500, 'duration_months': 6},
            {'name': 'Java Developer', 'category': Course.Category.IT, 'default_price': 5500, 'duration_months': 8},
            {'name': '1C Программист', 'category': Course.Category.IT, 'default_price': 4000, 'duration_months': 4},
            {'name': 'Робототехника для детей', 'category': Course.Category.KIDS, 'default_price': 3500, 'duration_months': 6},
            {'name': 'Scratch программирование', 'category': Course.Category.KIDS, 'default_price': 3000, 'duration_months': 4},
            {'name': 'Английский язык Beginner', 'category': Course.Category.LANGUAGE, 'default_price': 3500, 'duration_months': 6},
            {'name': 'Английский язык Intermediate', 'category': Course.Category.LANGUAGE, 'default_price': 3500, 'duration_months': 6},
            {'name': 'Немецкий язык A1', 'category': Course.Category.LANGUAGE, 'default_price': 4000, 'duration_months': 6},
        ]

        courses = {}
        for course_data in courses_data:
            course, _ = Course.objects.get_or_create(name=course_data['name'], defaults=course_data)
            courses[course_data['name']] = course
        
        self.stdout.write(f'   ✓ Создано {len(courses)} курсов')

        # ==================== КАБИНЕТЫ ====================
        self.stdout.write('🚪 Создаём кабинеты...')
        
        rooms_data = [
            {'name': 'Room 101 (IT)', 'capacity': 12},
            {'name': 'Room 102 (IT)', 'capacity': 15},
            {'name': 'Room 201 (Language)', 'capacity': 10},
            {'name': 'Room 202 (Language)', 'capacity': 12},
            {'name': 'Room 301 (Kids)', 'capacity': 8},
            {'name': 'Room 302 (Kids)', 'capacity': 10},
            {'name': 'Компьютерный класс 1', 'capacity': 15},
            {'name': 'Компьютерный класс 2', 'capacity': 12},
        ]

        rooms = {}
        for room_data in rooms_data:
            room, _ = Room.objects.get_or_create(name=room_data['name'], defaults=room_data)
            rooms[room_data['name']] = room
        
        self.stdout.write(f'   ✓ Создано {len(rooms)} кабинетов')

        # ==================== МЕНТОРЫ ====================
        self.stdout.write('👨‍🏫 Создаём менторов...')
        
        mentors_data = [
            {'full_name': 'Алексей Иванов', 'phone': '+996555001001', 'specializations': ['Python', 'Django', 'PostgreSQL']},
            {'full_name': 'Мария Петрова', 'phone': '+996555001002', 'specializations': ['Frontend', 'React', 'JavaScript']},
            {'full_name': 'Азамат Уметалиев', 'phone': '+996555001003', 'specializations': ['Java', 'Spring', 'Microservices']},
            {'full_name': 'Елена Сидорова', 'phone': '+996555001004', 'specializations': ['1C', 'Бухгалтерия', 'Автоматизация']},
            {'full_name': 'Данияр Асанов', 'phone': '+996555001005', 'specializations': ['Робототехника', 'Arduino', 'Scratch']},
            {'full_name': 'Ольга Ким', 'phone': '+996555001006', 'specializations': ['Английский язык', 'IELTS', 'TOEFL']},
            {'full_name': 'Виктор Цой', 'phone': '+996555001007', 'specializations': ['Немецкий язык', 'Goethe-Zertifikat']},
            {'full_name': 'Айсулуу Токтогулова', 'phone': '+996555001008', 'specializations': ['Scratch', 'Детское программирование']},
        ]

        mentors = {}
        for mentor_data in mentors_data:
            mentor, _ = Mentor.objects.get_or_create(full_name=mentor_data['full_name'], defaults=mentor_data)
            mentors[mentor_data['full_name']] = mentor
        
        self.stdout.write(f'   ✓ Создано {len(mentors)} менторов')

        # ==================== СТУДЕНТЫ ====================
        self.stdout.write('👨‍🎓 Создаём студентов...')
        
        first_names = [
            'Айбек', 'Бакыт', 'Виктор', 'Гульнара', 'Данияр', 'Елена', 'Жанар', 'Айчүрөк',
            'Каныбек', 'Людмила', 'Максат', 'Нуржан', 'Ольга', 'Перизат', 'Рустам', 'Светлана',
            'Тимур', 'Улан', 'Фаррух', 'Хадича', 'Чыңгыз', 'Эльмира', 'Жамиля', 'Алина'
        ]
        
        last_names = [
            'Абдыкадыров', 'Бекмуратов', 'Васильев', 'Григорьев', 'Джумабеков', 'Евгеньев',
            'Жээнбеков', 'Иманалиев', 'Касымов', 'Лепесов', 'Мамытов', 'Нурланов', 'Омаров',
            'Пономарев', 'Рыскулбеков', 'Сатыбалдиев', 'Токтогулов', 'Усенов', 'Федоров',
            'Халилов', 'Чынтемиров', 'Шаршенов', 'Эшенкулов', 'Якубов'
        ]

        students_data = []
        for i in range(60):
            students_data.append({
                'last_name': random.choice(last_names),
                'first_name': random.choice(first_names),
                'middle_name': random.choice(['', 'Уланович', 'Бакытович', 'Асанович', 'Каныбекович']),
                'phone': f'+996{random.randint(550000000, 779999999)}',
                'parent_phone': f'+996{random.randint(550000000, 779999999)}',
                'birth_date': now().date() - timedelta(days=random.randint(365*10, 365*25)),
                'source': random.choice(['', 'instagram', 'recommendation', 'signage', 'website', 'other']),
                'comment': random.choice(['', 'Хочет изучать программирование', 'Рекомендован другом', 'Пробовал другие курсы']),
            })

        students = []
        for student_data in students_data:
            student, _ = Student.objects.get_or_create(
                phone=student_data['phone'],
                defaults={
                    'last_name': student_data['last_name'],
                    'first_name': student_data['first_name'],
                    'middle_name': student_data['middle_name'],
                    'parent_phone': student_data['parent_phone'],
                    'birth_date': student_data['birth_date'],
                    'source': student_data['source'],
                    'comment': student_data['comment'],
                    'created_by': users['manager1'],
                }
            )
            students.append(student)
        
        self.stdout.write(f'   ✓ Создано {len(students)} студентов')

        # ==================== ГРУППЫ ====================
        self.stdout.write('📋 Создаём группы...')
        
        groups_data = [
            # ACTIVE группы
            {'name': 'Python-2401', 'course': 'Python Developer', 'mentor': 'Алексей Иванов', 
             'room': 'Компьютерный класс 1', 'max_students': 12, 'schedule': [
                 {'day': 'monday', 'time': '18:00'}, {'day': 'wednesday', 'time': '18:00'}
             ], 'started_at': now().date() - timedelta(days=30), 'status': Group.Status.ACTIVE},
            
            {'name': 'Python-2402', 'course': 'Python Developer', 'mentor': 'Алексей Иванов',
             'room': 'Компьютерный класс 2', 'max_students': 12, 'schedule': [
                 {'day': 'tuesday', 'time': '19:00'}, {'day': 'thursday', 'time': '19:00'}
             ], 'started_at': now().date() - timedelta(days=15), 'status': Group.Status.ACTIVE},
            
            {'name': 'Frontend-2401', 'course': 'Frontend Developer', 'mentor': 'Мария Петрова',
             'room': 'Компьютерный класс 1', 'max_students': 15, 'schedule': [
                 {'day': 'monday', 'time': '19:00'}, {'day': 'wednesday', 'time': '19:00'}
             ], 'started_at': now().date() - timedelta(days=45), 'status': Group.Status.ACTIVE},
            
            {'name': 'Java-2401', 'course': 'Java Developer', 'mentor': 'Азамат Уметалиев',
             'room': 'Компьютерный класс 2', 'max_students': 12, 'schedule': [
                 {'day': 'tuesday', 'time': '18:00'}, {'day': 'thursday', 'time': '18:00'}
             ], 'started_at': now().date() - timedelta(days=20), 'status': Group.Status.ACTIVE},
            
            {'name': '1C-2401', 'course': '1C Программист', 'mentor': 'Елена Сидорова',
             'room': 'Room 102 (IT)', 'max_students': 10, 'schedule': [
                 {'day': 'saturday', 'time': '14:00'}, {'day': 'sunday', 'time': '14:00'}
             ], 'started_at': now().date() - timedelta(days=10), 'status': Group.Status.ACTIVE},
            
            {'name': 'Робототехника Kids-1', 'course': 'Робототехника для детей', 'mentor': 'Данияр Асанов',
             'room': 'Room 301 (Kids)', 'max_students': 8, 'schedule': [
                 {'day': 'saturday', 'time': '11:00'}
             ], 'started_at': now().date() - timedelta(days=25), 'status': Group.Status.ACTIVE},
            
            {'name': 'Scratch-2401', 'course': 'Scratch программирование', 'mentor': 'Айсулуу Токтогулова',
             'room': 'Room 302 (Kids)', 'max_students': 10, 'schedule': [
                 {'day': 'sunday', 'time': '12:00'}
             ], 'started_at': now().date() - timedelta(days=35), 'status': Group.Status.ACTIVE},
            
            {'name': 'English-Beginner-1', 'course': 'Английский язык Beginner', 'mentor': 'Ольга Ким',
             'room': 'Room 201 (Language)', 'max_students': 10, 'schedule': [
                 {'day': 'monday', 'time': '17:00'}, {'day': 'wednesday', 'time': '17:00'}
             ], 'started_at': now().date() - timedelta(days=40), 'status': Group.Status.ACTIVE},
            
            {'name': 'English-Intermediate-1', 'course': 'Английский язык Intermediate', 'mentor': 'Ольга Ким',
             'room': 'Room 202 (Language)', 'max_students': 12, 'schedule': [
                 {'day': 'tuesday', 'time': '17:00'}, {'day': 'thursday', 'time': '17:00'}
             ], 'started_at': now().date() - timedelta(days=50), 'status': Group.Status.ACTIVE},
            
            {'name': 'German-A1', 'course': 'Немецкий язык A1', 'mentor': 'Виктор Цой',
             'room': 'Room 201 (Language)', 'max_students': 10, 'schedule': [
                 {'day': 'saturday', 'time': '16:00'}, {'day': 'sunday', 'time': '16:00'}
             ], 'started_at': now().date() - timedelta(days=5), 'status': Group.Status.ACTIVE},
            
            # FINISHED группы (завершённые)
            {'name': 'Python-2301', 'course': 'Python Developer', 'mentor': 'Алексей Иванов',
             'room': 'Компьютерный класс 1', 'max_students': 12, 'schedule': [
                 {'day': 'monday', 'time': '18:00'}, {'day': 'wednesday', 'time': '18:00'}
             ], 'started_at': now().date() - timedelta(days=240), 'ended_at': now().date() - timedelta(days=10),
             'status': Group.Status.FINISHED},
            
            {'name': 'Frontend-2301', 'course': 'Frontend Developer', 'mentor': 'Мария Петрова',
             'room': 'Компьютерный класс 2', 'max_students': 15, 'schedule': [
                 {'day': 'tuesday', 'time': '18:00'}, {'day': 'thursday', 'time': '18:00'}
             ], 'started_at': now().date() - timedelta(days=180), 'ended_at': now().date() - timedelta(days=15),
             'status': Group.Status.FINISHED},
            
            {'name': 'English-2301', 'course': 'Английский язык Beginner', 'mentor': 'Ольга Ким',
             'room': 'Room 201 (Language)', 'max_students': 10, 'schedule': [
                 {'day': 'monday', 'time': '17:00'}, {'day': 'wednesday', 'time': '17:00'}
             ], 'started_at': now().date() - timedelta(days=200), 'ended_at': now().date() - timedelta(days=20),
             'status': Group.Status.FINISHED},
            
            # RECRUITING группы (набор)
            {'name': 'Python-2403', 'course': 'Python Developer', 'mentor': 'Алексей Иванов',
             'room': 'Компьютерный класс 1', 'max_students': 12, 'schedule': [
                 {'day': 'monday', 'time': '19:00'}, {'day': 'wednesday', 'time': '19:00'}
             ], 'started_at': now().date() + timedelta(days=14),
             'status': Group.Status.RECRUITING},
            
            {'name': 'Java-2402', 'course': 'Java Developer', 'mentor': 'Азамат Уметалиев',
             'room': 'Компьютерный класс 2', 'max_students': 12, 'schedule': [
                 {'day': 'tuesday', 'time': '19:00'}, {'day': 'thursday', 'time': '19:00'}
             ], 'started_at': now().date() + timedelta(days=21),
             'status': Group.Status.RECRUITING},
            
            {'name': 'Scratch-2402', 'course': 'Scratch программирование', 'mentor': 'Айсулуу Токтогулова',
             'room': 'Room 301 (Kids)', 'max_students': 10, 'schedule': [
                 {'day': 'saturday', 'time': '13:00'}
             ], 'started_at': now().date() + timedelta(days=10),
             'status': Group.Status.RECRUITING},
            
            # CANCELLED группа (отменённая)
            {'name': '1C-2301', 'course': '1C Программист', 'mentor': 'Елена Сидорова',
             'room': 'Room 102 (IT)', 'max_students': 10, 'schedule': [
                 {'day': 'saturday', 'time': '15:00'}, {'day': 'sunday', 'time': '15:00'}
             ], 'started_at': now().date() - timedelta(days=60), 'ended_at': now().date() - timedelta(days=30),
             'status': Group.Status.CANCELLED},
        ]

        groups = {}
        for group_data in groups_data:
            group, _ = Group.objects.get_or_create(
                name=group_data['name'],
                defaults={
                    'course': courses[group_data['course']],
                    'mentor': mentors[group_data['mentor']],
                    'room': rooms[group_data['room']],
                    'max_students': group_data['max_students'],
                    'schedule': group_data['schedule'],
                    'started_at': group_data['started_at'],
                    'ended_at': group_data.get('ended_at'),
                    'status': group_data.get('status', Group.Status.ACTIVE),
                }
            )
            groups[group_data['name']] = group
        
        self.stdout.write(f'   ✓ Создано {len(groups)} групп')

        # ==================== ЗАЧИСЛЕНИЯ ====================
        self.stdout.write('📝 Создаём зачисления...')
        
        enrollments_count = 0
        random.shuffle(students)
        
        for group_name, group in groups.items():
            # Для FINISHED групп - больше зачислений со статусом COMPLETED
            if group.status == Group.Status.FINISHED:
                num_students = random.randint(8, min(group.max_students, 12))
                group_students = random.sample(students, num_students)
                
                for student in group_students:
                    if Enrollment.objects.filter(student=student, group=group).exists():
                        continue
                    
                    custom_price = group.course.default_price
                    if random.random() < 0.3:
                        custom_price = int(custom_price * random.uniform(0.8, 0.95))
                    
                    enrollment = Enrollment.objects.create(
                        student=student,
                        group=group,
                        custom_price=custom_price,
                        first_month_price=custom_price,
                        enrolled_at=group.started_at + timedelta(days=random.randint(0, 10)),
                        exited_at=group.ended_at - timedelta(days=random.randint(5, 20)),
                        status=Enrollment.Status.COMPLETED,
                        exit_reason=Enrollment.ExitReason.COMPLETED,
                        contract_status=Enrollment.ContractStatus.SIGNED,
                        created_by=users['manager1'],
                    )
                    enrollments_count += 1
            
            # Для RECRUITING групп - мало зачислений
            elif group.status == Group.Status.RECRUITING:
                num_students = random.randint(1, 3)
                group_students = random.sample(students, num_students)
                
                for student in group_students:
                    if Enrollment.objects.filter(student=student, group=group).exists():
                        continue
                    
                    custom_price = group.course.default_price
                    enrollment = Enrollment.objects.create(
                        student=student,
                        group=group,
                        custom_price=custom_price,
                        first_month_price=custom_price,
                        enrolled_at=now().date() - timedelta(days=random.randint(1, 5)),
                        status=Enrollment.Status.ACTIVE,
                        contract_status=Enrollment.ContractStatus.PENDING,
                        created_by=users['manager1'],
                    )
                    enrollments_count += 1
            
            # Для CANCELLED групп - зачисления со статусом EXPELLED
            elif group.status == Group.Status.CANCELLED:
                num_students = random.randint(3, 6)
                group_students = random.sample(students, num_students)
                
                for student in group_students:
                    if Enrollment.objects.filter(student=student, group=group).exists():
                        continue
                    
                    custom_price = group.course.default_price
                    enrollment = Enrollment.objects.create(
                        student=student,
                        group=group,
                        custom_price=custom_price,
                        first_month_price=custom_price,
                        enrolled_at=group.started_at + timedelta(days=random.randint(0, 10)),
                        exited_at=group.ended_at,
                        status=Enrollment.Status.EXPELLED,
                        exit_reason=Enrollment.ExitReason.OTHER,
                        exit_comment='Группа отменена',
                        contract_status=Enrollment.ContractStatus.NONE,
                        created_by=users['manager1'],
                    )
                    enrollments_count += 1
            
            # Для ACTIVE групп - обычная логика
            else:
                num_students = random.randint(5, min(group.max_students, 12))
                group_students = random.sample(students, num_students)
                
                for student in group_students:
                    if Enrollment.objects.filter(student=student, group=group).exists():
                        continue
                    
                    custom_price = group.course.default_price
                    if random.random() < 0.3:
                        custom_price = int(custom_price * random.uniform(0.8, 0.95))
                    
                    enrollment = Enrollment.objects.create(
                        student=student,
                        group=group,
                        custom_price=custom_price,
                        first_month_price=custom_price,
                        enrolled_at=group.started_at + timedelta(days=random.randint(0, 10)),
                        status=random.choice([
                            Enrollment.Status.ACTIVE,
                            Enrollment.Status.ACTIVE,
                            Enrollment.Status.ACTIVE,
                            Enrollment.Status.FROZEN,
                        ]),
                        contract_status=random.choice([
                            Enrollment.ContractStatus.NONE,
                            Enrollment.ContractStatus.SIGNED,
                            Enrollment.ContractStatus.SIGNED,
                        ]),
                        created_by=users['manager1'],
                    )
                    enrollments_count += 1
        
        self.stdout.write(f'   ✓ Создано {enrollments_count} зачислений')

        # ==================== СЧЕТА И ПЛАТЕЖИ ====================
        self.stdout.write('💰 Создаём счета и платежи...')

        invoices_count = 0
        payments_count = 0

        active_enrollments = Enrollment.objects.filter(status=Enrollment.Status.ACTIVE)

        for enrollment in active_enrollments:
            # Создаём 1-3 счёта для каждого активного зачисления
            num_invoices = random.randint(1, 3)

            for i in range(num_invoices):
                period_start = enrollment.enrolled_at + timedelta(days=30*i)
                period_end = period_start + timedelta(days=30)
                due_date = period_start + timedelta(days=10)

                invoice = Invoice.objects.create(
                    enrollment=enrollment,
                    student=enrollment.student,
                    type=Invoice.Type.MONTHLY,
                    amount=enrollment.custom_price or enrollment.group.course.default_price,
                    period_start=period_start,
                    period_end=period_end,
                    due_date=due_date,
                    note=f'Оплата за месяц {i+1}',
                    created_by=users['manager1'],
                )
                invoices_count += 1

                # Создаём платежи с разной логикой
                invoice_status = random.random()
                
                if invoice_status < 0.5:  # 50% - полностью оплачены
                    payment_amount = invoice.amount
                    Payment.objects.create(
                        invoice=invoice,
                        student=enrollment.student,
                        amount=payment_amount,
                        paid_at=due_date - timedelta(days=random.randint(0, 5)),
                        accepted_by=users['manager1'],
                    )
                    payments_count += 1
                    
                elif invoice_status < 0.7:  # 20% - частичная оплата
                    payment_amount = int(invoice.amount * random.uniform(0.3, 0.7))
                    Payment.objects.create(
                        invoice=invoice,
                        student=enrollment.student,
                        amount=payment_amount,
                        paid_at=due_date - timedelta(days=random.randint(0, 3)),
                        accepted_by=users['manager1'],
                    )
                    payments_count += 1
                # 30% - не оплачены (должники)

        self.stdout.write(f'   ✓ Создано {invoices_count} счетов')
        self.stdout.write(f'   ✓ Создано {payments_count} платежей')

        # ==================== РАСХОДЫ ====================
        self.stdout.write('💸 Создаём расходы...')
        
        expenses_count = 0
        today = now().date()
        
        # Расходы за текущий и предыдущий месяц
        for month_offset in range(2):
            if month_offset == 0:
                month_start = today.replace(day=1)
            else:
                if today.month == 1:
                    month_start = today.replace(year=today.year - 1, month=12, day=1)
                else:
                    month_start = today.replace(month=today.month - 1, day=1)
            
            # Зарплата ментором
            for mentor in mentors.values():
                salary_amount = random.randint(15000, 30000)
                Expense.objects.create(
                    category=Expense.Category.SALARY,
                    amount=salary_amount,
                    description=f'Зарплата {mentor.full_name}',
                    expense_date=month_start + timedelta(days=25),
                    created_by=users['director'],
                )
                expenses_count += 1
            
            # Аренда
            Expense.objects.create(
                category=Expense.Category.RENT,
                amount=random.randint(40000, 60000),
                description='Аренда помещения за месяц',
                expense_date=month_start + timedelta(days=1),
                created_by=users['director'],
            )
            expenses_count += 1
            
            # Коммунальные
            Expense.objects.create(
                category=Expense.Category.UTILITY,
                amount=random.randint(3000, 8000),
                description='Коммунальные услуги',
                expense_date=month_start + timedelta(days=15),
                created_by=users['director'],
            )
            expenses_count += 1
            
            # Маркетинг
            Expense.objects.create(
                category=Expense.Category.MARKETING,
                amount=random.randint(5000, 15000),
                description='Реклама в Instagram и таргет',
                expense_date=month_start + timedelta(days=5),
                created_by=users['director'],
            )
            expenses_count += 1
            
            # Налоги
            Expense.objects.create(
                category=Expense.Category.TAXES,
                amount=random.randint(8000, 15000),
                description='Налоговые отчисления',
                expense_date=month_start + timedelta(days=20),
                created_by=users['director'],
            )
            expenses_count += 1
            
            # Прочие расходы (случайные)
            other_categories = [
                (Expense.Category.SUPPLY, 'Расходные материалы', 2000, 5000),
                (Expense.Category.SOFTWARE, 'Подписка на сервисы', 1000, 3000),
                (Expense.Category.TRAINING, 'Обучение сотрудников', 5000, 10000),
                (Expense.Category.MAINTENANCE, 'Техническое обслуживание', 2000, 4000),
                (Expense.Category.BOOKS, 'Учебные материалы', 1000, 3000),
            ]
            
            for category, desc, min_amt, max_amt in other_categories:
                if random.random() < 0.5:  # 50% вероятность
                    Expense.objects.create(
                        category=category,
                        amount=random.randint(min_amt, max_amt),
                        description=desc,
                        expense_date=month_start + timedelta(days=random.randint(1, 28)),
                        created_by=users['director'],
                    )
                    expenses_count += 1
        
        self.stdout.write(f'   ✓ Создано {expenses_count} расходов')

        # ==================== ДОХОДЫ ====================
        self.stdout.write('💵 Создаём прочие доходы...')
        
        incomes_count = 0
        
        # Продажа книг и материалов
        for i in range(random.randint(5, 15)):
            income_date = today - timedelta(days=random.randint(0, 60))
            student = random.choice(students)
            
            Income.objects.create(
                type=random.choice([Income.Type.BOOK_SALE, Income.Type.MATERIAL_SALE]),
                amount=random.randint(500, 2000),
                description='Продажа учебных материалов',
                income_date=income_date,
                student=student,
                created_by=users['manager1'],
            )
            incomes_count += 1
        
        # Индивидуальные консультации
        for i in range(random.randint(3, 8)):
            income_date = today - timedelta(days=random.randint(0, 60))
            student = random.choice(students)
            
            Income.objects.create(
                type=Income.Type.INDIVIDUAL_CONSULTATION,
                amount=random.randint(1000, 3000),
                description='Индивидуальная консультация',
                income_date=income_date,
                student=student,
                created_by=users['manager1'],
            )
            incomes_count += 1
        
        self.stdout.write(f'   ✓ Создано {incomes_count} доходов')

        # ==================== ПОСЕЩАЕМОСТЬ ====================
        self.stdout.write('📅 Создаём посещаемость...')
        
        attendance_count = 0
        today = now().date()
        
        # Посещаемость за последние 30 дней
        active_enrollments = Enrollment.objects.filter(
            status__in=[Enrollment.Status.ACTIVE, Enrollment.Status.FROZEN]
        )
        
        for enrollment in active_enrollments:
            group = enrollment.group
            schedule_days = group.schedule if group.schedule else []
            
            if not schedule_days:
                continue
            
            # Определяем дни занятий по расписанию
            weekday_map = {
                'monday': 0, 'tuesday': 1, 'wednesday': 2,
                'thursday': 3, 'friday': 4, 'saturday': 5, 'sunday': 6
            }
            
            lesson_weekdays = [weekday_map.get(day['day']) for day in schedule_days]
            
            for days_ago in range(30):
                check_date = today - timedelta(days=days_ago)
                
                if check_date.weekday() in lesson_weekdays:
                    status_choice = random.random()
                    
                    if status_choice < 0.7:  # 70% присутствовали
                        status = 'present'
                    elif status_choice < 0.85:  # 15% опоздали
                        status = 'late'
                    elif status_choice < 0.95:  # 10% отсутствовали
                        status = 'absent'
                    else:  # 5% пробные
                        status = 'trial'
                    
                    Attendance.objects.create(
                        enrollment=enrollment,
                        student=enrollment.student,
                        group=group,
                        lesson_date=check_date,
                        status=status,
                        note='' if status in ['present', 'late'] else random.choice(['', 'Болеет', 'Семейные обстоятельства', '']),
                        marked_by=users['manager1'],
                    )
                    attendance_count += 1
        
        self.stdout.write(f'   ✓ Создано {attendance_count} записей посещаемости')

        # ==================== ACTION LOGS ====================
        self.stdout.write('📝 Создаём логи действий...')
        
        logs_count = 0
        actions = [
            'enrollment_created', 'status_changed', 'invoice_created',
            'payment_accepted', 'price_changed', 'freeze_set'
        ]
        entity_types = ['student', 'group', 'enrollment', 'invoice', 'payment']
        
        for i in range(random.randint(100, 200)):
            user = random.choice(list(users.values()))
            action = random.choice(actions)
            entity_type = random.choice(entity_types)
            
            # Находим случайную сущность для лога
            if entity_type == 'student' and students:
                entity = random.choice(students)
            elif entity_type == 'group' and groups:
                entity = random.choice(list(groups.values()))
            elif entity_type == 'enrollment':
                entity = Enrollment.objects.order_by('?').first()
            elif entity_type == 'invoice':
                entity = Invoice.objects.order_by('?').first()
            elif entity_type == 'payment':
                entity = Payment.objects.order_by('?').first()
            else:
                continue
            
            ActionLog.objects.create(
                user=user,
                action=action,
                entity_type=entity_type,
                entity_id=entity.id,
                payload={'note': 'Автоматически созданный лог'},
            )
            logs_count += 1
        
        self.stdout.write(f'   ✓ Создано {logs_count} логов действий')

        # ==================== ИТОГИ ====================
        self.stdout.write(self.style.SUCCESS('\n✅ База данных успешно заполнена!'))
        self.stdout.write(f'\n📊 Итого создано:')
        self.stdout.write(f'   • Пользователей: {len(users)}')
        self.stdout.write(f'   • Курсов: {len(courses)}')
        self.stdout.write(f'   • Кабинетов: {len(rooms)}')
        self.stdout.write(f'   • Менторов: {len(mentors)}')
        self.stdout.write(f'   • Студентов: {len(students)}')
        self.stdout.write(f'   • Групп: {len(groups)} ({Group.Status.ACTIVE}, {Group.Status.FINISHED}, {Group.Status.RECRUITING}, {Group.Status.CANCELLED})')
        self.stdout.write(f'   • Зачислений: {enrollments_count}')
        self.stdout.write(f'   • Счетов: {invoices_count}')
        self.stdout.write(f'   • Платежей: {payments_count}')
        self.stdout.write(f'   • Расходов: {expenses_count}')
        self.stdout.write(f'   • Доходов: {incomes_count}')
        self.stdout.write(f'   • Записей посещаемости: {attendance_count}')
        self.stdout.write(f'   • Логов действий: {logs_count}')

        self.stdout.write(self.style.WARNING('\n🔐 Данные для входа:'))
        self.stdout.write('   • director / 123456 (Директор)')
        self.stdout.write('   • admin / 123456 (Администратор)')
        self.stdout.write('   • manager1 / 123456 (Менеджер)')
        self.stdout.write('   • manager2 / 123456 (Менеджер)')
