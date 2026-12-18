from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = 'Проверяет таблицы core и исправляет случай, когда миграция отмечена применённой, но таблиц нет.'

    def handle(self, *args, **options):
        expected = {'core_branch', 'core_employeeprofile', 'core_product', 'core_stock', 'core_sale', 'core_saleitem', 'core_attendance', 'core_shift', 'core_expense', 'core_payrollpayment', 'core_shiftclosing'}
        with connection.cursor() as cursor:
            existing = set(connection.introspection.table_names(cursor))
        missing = expected - existing
        if not missing:
            call_command('migrate', interactive=False, verbosity=1)
            self.stdout.write(self.style.SUCCESS('Таблицы core на месте; миграции проверены.'))
            return
        present = expected & existing
        recorder = MigrationRecorder(connection)
        applied = recorder.applied_migrations()
        if not present:
            if ('core', '0001_initial') in applied:
                self.stdout.write(self.style.WARNING('Миграция 0001 отмечена применённой, но таблиц core нет. Сбрасываю только записи о миграциях core и создаю таблицы заново.'))
                recorder.migration_qs.filter(app='core').delete()
            call_command('migrate', interactive=False, verbosity=1)
            self.stdout.write(self.style.SUCCESS('Таблицы core созданы и миграции применены.'))
            return
        base_tables = expected - {'core_shiftclosing'}
        if base_tables.issubset(existing) and 'core_shiftclosing' in missing:
            if ('core', '0002_shiftclosing') in applied:
                self.stdout.write(self.style.WARNING('Таблица закрытия смен отсутствует, хотя миграция 0002 отмечена применённой. Переприменяю её.'))
                recorder.migration_qs.filter(app='core', name='0002_shiftclosing').delete()
            call_command('migrate', interactive=False, verbosity=1)
            self.stdout.write(self.style.SUCCESS('Таблица отчётов закрытия смен создана.'))
            return
        raise CommandError('Обнаружены отсутствующие таблицы: ' + ', '.join(sorted(missing)) + '. При этом часть таблиц core существует. Автоматически менять такую БД небезопасно. Сделайте резервную копию db.sqlite3 и пришлите этот список разработчику.')
