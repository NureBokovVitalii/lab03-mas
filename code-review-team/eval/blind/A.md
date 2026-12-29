# Звіт рев'ю коду Python

Рядків коду: 14; зауважень: 6 (critical 2, major 1, minor 3).

## Підсумок
Код містить критичні вразливості безпеки, такі як SQL-ін'єкція, а також потенційні помилки часу виконання через доступ до порожнього списку. Крім того, є проблеми з витоком ресурсів та порушенням стандартів стилю PEP 8. Необхідно виправити запити на параметризовані, додати перевірку результатів та керування з'єднаннями.

## Зауваження за пріоритетом

| Пріоритет | Рядок | Серйозність | Джерело | Правило | Опис | Виправлення |
|---|---|---|---|---|---|---|
| 1 | 8 | critical | security | CWE-89 | Рядок містить вразливість SQL injection через форматування рядка в SQL-запиті. | Використовуйте параметризовані запити, наприклад: cur.execute('SELECT id, name, email FROM users WHERE name = ?', (name,)) |
| 1 | 10 | critical | bug | BUG-INDEX-ERROR | Звернення до порожнього списку rows[0] спричинить IndexError, якщо користувача не знайдено в базі даних. | Повертайте rows[0] лише якщо rows не порожній, інакше повертайте None. |
| 2 | 14 | major | bug | RESOURCE-LEAK | Зєднання з базою даних не закривається після виконання запиту, що призводить до витоку ресурсу. | Використовуйте конструкцію контекстного менеджера with sqlite3.connect(DB_PATH) as conn: |
| 3 | 5 | minor | style | PEP8-E302 | Expected 2 blank lines before function definition, found 1. | Add an extra blank line before def find_user(name): |
| 3 | 8 | minor | style | PEP8-E501 | Line length exceeds standard PEP 8 limits or uses string formatting instead of parameters. | Use parameterized queries like cur.execute("SELECT id, name, email FROM users WHERE name = ?", (name,)) |
| 3 | 12 | minor | style | PEP8-E302 | Expected 2 blank lines before function definition, found 1. | Add an extra blank line before def count_users(): |

