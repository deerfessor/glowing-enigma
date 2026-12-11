from django.db import models
from typing import Dict, List, Set, Tuple
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

# Виды контроля
CT_EXAM = 'Эк'
CT_CREDIT_GRADE = 'ЗаО'
CT_CREDIT = 'За'
CT_COURSEWORK = 'КП'

HOURS_PER_CREDIT = 36

WORK_TYPES = {
    'Лек': 'lectures',
    'Лаб': 'labworks',
    'Пр': 'practices',
    'СР': 'homeworks',
    'КСР': 'controls',
    'Контроль': 'exams',
}

class Base:
    """ Базовый класс данных """
    def __init__(self, _: Element = None, key: str = '', code: str = ''):
        self.key = key
        self.code = code

    @classmethod
    def get_dicts(cls, elem_name: str, elem: Element) -> 'Tuple[Dict[str, Base], Dict[str, Base]]':
        """ Получить словари с доступом по коду и шифру """
        dict1, dict2 = {}, {}

        path = f'./{{*}}{elem_name}'
        for sub_elem in elem.findall(path):

            # Пропустим группу дисциплин
            if sub_elem.get('ТипОбъекта') == '5':
                continue

            obj = cls(sub_elem)
            dict1[obj.key] = obj
            dict2[obj.code] = obj

        return dict1, dict2

class Subject(Base):
    """ Дисциплина """
    def __init__(self, elem: Element):
        super().__init__(key=elem.get('Код'), code=elem.get('ДисциплинаКод'))
        self.name: str = elem.get('Дисциплина')
        self.parent: str = elem.get('КодРодителя')
        #self.semesters: Dict[int, SemesterWork] = dict()
        self.competencies: Set[str] = set()

    def get_controls(self) -> str:
        """ Формы контроля для печати """
        result = set()
        for semester in self.semesters.values():
            for control in semester.control:
                if control == CT_COURSEWORK:
                    result.add('курсовой проект')
                if control == CT_EXAM:
                    result.add('экзамен')
                if control == CT_CREDIT:
                    result.add('зачет')
                if control == CT_CREDIT_GRADE:
                    result.add('зачет с оценкой')
        return (', '.join(result)).capitalize()

    @staticmethod
    def repr(subject: 'Subject'):
        """ Для передачи в качестве ключа сортировки """
        return subject.code.replace('.О.', '.0.').replace('.ОД.', '.0Д.')


# Create your models here.
class Kurs(models.Model): 
    title = models.CharField(max_length=100, verbose_name="название",
                             help_text="Внутренне название предмета")
    name = models.JSONField(default=list, verbose_name="ключевые слова",
                            help_text="Ключевые слова для поиска дисциплины в РУП")
    authors = models.JSONField(default=list)
    year = models.IntegerField()
    objective = models.CharField(max_length=100)
    knowledge = models.CharField(max_length=100)
    ability = models.CharField(max_length=100)
    skill = models.CharField(max_length=100)
    link = "a" #models.JSONField(default=list)
    themes = models.JSONField(default=dict)
    controll = models.JSONField(default=dict)
    books = models.JSONField(default=dict)
    additional_books = models.JSONField(default=dict)
    resources = models.JSONField(default=dict)
    software = models.JSONField(default=dict)
    libraries = models.JSONField(default=dict)

    def __str__(self):
        return self.title

class EducationPlan():
    pass
    # competence_keys: Dict[str, Competence]
    # competence_codes: Dict[str, Competence]
    subject_keys: Dict[str, Subject]
    subject_codes: Dict[str, Subject]

    def __init__(self, filename: str):
        root = ElementTree.parse(filename).getroot()
        plan = root.find('./{*}diffgram/{*}dsMMISDB')
    #     oop1 = plan.find('./{*}ООП')
    #     oop2 = oop1.find('./{*}ООП')
    #     self.code: str = oop1.get('Шифр')
    #     self.name: str = oop1.get('Название')
    #     self.degree = int(oop1.get('Квалификация'))
    #     self.program: str = '' if oop2 is None else oop2.get('Название')
    #     self.competence_keys, self.competence_codes = Competence.get_dicts('ПланыКомпетенции', plan)
        self.subject_keys, self.subject_codes = Subject.get_dicts('ПланыСтроки', plan) # нужно это <
    #     self.read_hours(plan)
    #     self.read_links(plan)

    def find_subject(self, course_names: List[Set[str]]) -> Subject:
            """ Ищем дисциплину в учебном плане """
            result = None
            for subject in self.subject_keys.values():
                subject_names = set(subject.name.lower().split())
                for names in course_names:
                    if names <= subject_names:
                        result = subject
                        break
            return result
    def read_hours(self, plan: Element) -> None:
        """ Прочитать часы по дисциплинам """

        # Читаем справочник видов работ
        wt_abbr = {}
        path = './{*}СправочникВидыРабот'
        for work in plan.findall(path):
            wt_abbr[work.get('Код')] = work.get('Аббревиатура')

        path = './{*}ПланыНовыеЧасы'
        for hours in plan.findall(path):

            # Ищем предмет
            subj_key = hours.get('КодОбъекта')
            subject = self.subject_keys.get(subj_key)
            if not subject:
                continue

            sem_num = 2 * (int(hours.get('Курс')) - 1) + int(hours.get('Семестр'))
            hours_num = int(hours.get('Количество'))
            hours_type = hours.get('КодТипаЧасов')
            work_type = wt_abbr[hours.get('КодВидаРаботы')]
            attr = WORK_TYPES.get(work_type)

            # if work_type in (CT_CREDIT, CT_CREDIT_GRADE, CT_EXAM, CT_COURSEWORK):
            #     # Форма контроля
            #     sem_work = subject.semesters.setdefault(sem_num, SemesterWork())
            #     sem_work.control.add(work_type)
            # elif hours_type == HT_REGULAR and attr:
            #     # Обычные часы
            #     sem_work = subject.semesters.setdefault(sem_num, SemesterWork())
            #     sem_work.__setattr__(attr, hours_num)
            # elif hours_type == HT_PRACTICAL and attr:
            #     # Практическая подготовка
            #     sem_work = subject.semesters.setdefault(sem_num, SemesterWork())
            #     sem_work.__setattr__(attr + '_pp', hours_num)

    def read_links(self, elem: Element) -> None:
        """ Прочитать связи дисциплин с компетенциями """
        path = './{*}ПланыКомпетенцииДисциплины'
        for sub_elem in elem.findall(path):
            k = sub_elem.get('КодСтроки')
            subjects = [
                s for s in self.subject_keys.values()
                if s.key == k or s.parent == k
            ]

            k = sub_elem.get('КодКомпетенции')
            competences = [
                c for c in self.competence_keys.values()
                if c.key == k or k in c.indicator_keys
            ]

            for subj in subjects:
                for comp in competences:
                    comp.subjects.add(subj.code)
                    subj.competencies.add(comp.code)

    def find_subject(self, course_names: List[Set[str]]) -> Subject:
        """ Ищем дисциплину в учебном плане """
        result = None
        for subject in self.subject_keys.values():
            subject_names = set(subject.name.lower().split())
            for names in course_names:
                if names <= subject_names:
                    result = subject
                    break
        return result

    def find_dependencies(self, subject: Subject, course: Kurs) -> Tuple[str, str]:
        """ Ищем зависимости """
        semesters = subject.semesters.keys()
        first, last = min(semesters), max(semesters)
        before, after = set(), set()
        for cur_subj in self.subject_keys.values():
            subject_names = set(cur_subj.name.lower().split())
            for names in course.links:
                if names <= subject_names:
                    semesters = cur_subj.semesters.keys()
                    if max(semesters) < first:
                        before.add('%s %s' % (cur_subj.code, cur_subj.name))
                    if last < min(semesters):
                        after.add('%s %s' % (cur_subj.code, cur_subj.name))
        return ', '.join(before), ', '.join(after)
    

class Rup(models.Model): #plx

    title = models.CharField(max_length=100)
    description = models.TextField()
    file = models.FileField(upload_to="documents")

    def save(self, *args, **kwargs):
        res = super().save(*args, **kwargs)
        #TODO  прочитать руп и создать новый subject 

        return res
    #TODO печать subject'ов
class Subject(models.Model):
    #rup = models.ForeignKey("Rup")
    title = models.CharField(max_length=100)
    semesters = models.CharField()
    competencies = models.CharField()
    hours = models.IntegerField()
    controls = models.JSONField()
    credits = models.IntegerField()
#TODO создать таблицу для дисциплин учебного плана