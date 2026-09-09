from apps.applications.selectors.event_application import event_application_orm
from apps.applications.services.event_application import event_application_service
from apps.authen.services.profile import profile_service
from apps.commons.services.ad.ad_centre import ad_centre_service
from apps.edu.consts.student_group.statuses import STATEMENT
from apps.edu.services.student_group import student_group_service
from apps.users.selectors.event import events_queryset


class EventService:
    """Класс методов для работы с курсами"""

    @staticmethod
    def get_departments_events(user_id: int) -> list:
        """
        Получение списка мероприятий для регистрации по подразделениям
        :param user_id: ID пользователя Django
        :return: список словарей с подразделением и его группами
        """
        group_queryset = events_queryset()
        res = []
        profile = profile_service.get_profile_or_info_by_attribute('django_user_id', user_id, 'profile')
        user_apps = event_application_orm.get_filter_records(filter_by={'profile_id': profile.object_id})
        apps_group_ids = list(user_apps.values_list('group__object_id', flat=True))
        not_apps_group = group_queryset.exclude(object_id__in=apps_group_ids)
        for group in not_apps_group:
            if group.plan_seats_number <= event_application_service.get_count_group_apps(group.object_id):
                student_group_service.change_group_status(group.object_id, STATEMENT)
                continue
            dep = group.iku.department_id
            if len(list(filter(lambda el: el['department_id'] == dep, res))) > 0:
                list(filter(lambda el: el['department_id'] == dep, res))[0]['services'].append(group)
            else:
                res.append({
                    'department': ad_centre_service.get_ad_centre('object_id', dep).display_name,
                    'department_id': dep,
                    'services': [group, ]
                })
        for dep in res:
            del dep['department_id']
        return res


event_service = EventService()
