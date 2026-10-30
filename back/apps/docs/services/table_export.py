from django.db.models import QuerySet, ManyToOneRel, ManyToManyRel, OneToOneRel, CharField, TextField, IntegerField, \
    PositiveIntegerField, FloatField, EmailField, DateField, DateTimeField, ForeignKey, BooleanField
from django.db.models.fields.related import ManyToManyField
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from apps.commons.models import BaseTable
from apps.docs.utils.excel_utils import set_cell_value, set_model_fields_name_to_sheet, set_cells_width


class TableExport:
    """
    Класс для выгрузки данных из таблиц в Excel
    """

    # Список полей, исключенные из фиксации в Excel файле
    _exclude_fields = [
        'object_id',
        'django_user',
        'date_create',
        'old_id',
        'kug_edit',
        'survey_show'
    ]

    def __init__(self, model: BaseTable, queryset: QuerySet):
        """
        Инициализация класса - установка модели (таблицы БД) и queryset с данными выгрузки
        :param model: Модель БД
        :param queryset: Данные
        """
        self._records = None
        self._fields = []
        self.model = model
        self.queryset = queryset

    def _set_fields(self):
        """
        Установка столбцов (поля таблицы БД)
        :return:
        """
        for field in self.model._meta.get_fields():
            if field.name not in self._exclude_fields\
                    and not isinstance(field, (ManyToOneRel, ManyToManyRel, OneToOneRel)):
                self._fields.append(field)
        if self.model.__name__ == 'StudentProfile':
            self._fields.append('django_user_email')

    def _create_records_generator(self):
        """
        Создание генератора записей
        :return:
        """
        self._records = (rec for rec in self.queryset)

    def _generate_wb(self) -> Workbook:
        """
        Генерация workbook
        :return:
        """
        wb = Workbook()
        ws = wb.create_sheet(self.model._meta.verbose_name_plural, -1)
        set_model_fields_name_to_sheet(ws, self._fields)
        self._add_content_to_sheet(sheet=ws)
        set_cells_width(ws, 50)
        if 'Sheet' in wb.sheetnames:
            wb.remove(wb['Sheet'])
        return wb

    def _add_content_to_sheet(self, sheet):
        """
        Добавление данных на лист книги
        :param sheet: лист книги Excel
        :return:
        """
        for row, record in enumerate(self._records, start=2):
            for col, field in enumerate(self._fields, start=1):
                cell = sheet.cell(row=row, column=col)
                set_cell_value(
                    cell,
                    self._get_value_by_field(record, field) if field != 'django_user_email' else record.django_user.email,
                    True,
                    False,
                    True
                )

    @staticmethod
    def _get_value_by_field(record, field):
        """
        Получение значения поля записи
        :param record: Запись с данными
        :param field: Поле таблицы в БД
        :return: значение
        """
        value = getattr(record, field.name)

        if value is None:
            return '-'

        field_type_map = {
            CharField: lambda v: dict(field.choices)[v] if field.choices else v,
            TextField: lambda v: v,
            IntegerField: lambda v: v,
            PositiveIntegerField: lambda v: v,
            FloatField: lambda v: int(v) if float(v).is_integer() else v,
            EmailField: lambda v: v,
            BooleanField: lambda v: 'М' if v else 'Ж' if field.name == 'sex' else '+' if v else '-',
            DateField: lambda v: v.strftime('%d.%m.%Y'),
            DateTimeField: lambda v: v.strftime('%d.%m.%Y %H:%M'),
            ForeignKey: lambda v: str(v),
            ManyToManyField: lambda v: '; '.join(str(obj) for obj in v.all()),
        }

        field_type = type(field)

        if field_type in field_type_map:
            return field_type_map[field_type](value)

        return f'Неизвестный тип - {repr(field)}'

    def get_excel(self) -> HttpResponse:
        """
        Получение excel файла с данными
        :return:
        """
        self._set_fields()
        self._create_records_generator()

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{self.model._meta.verbose_name_plural}.xlsx"'
        wb = self._generate_wb()
        wb.save(response)

        return response
