from repositories.title_repository import create_title, update_title


def save_title(form, user_id, title_id=None):
    title = form.get("title", "").strip()
    content_type = form.get("content_type", "")

    if not title:
        return False, "Укажите название."

    if content_type not in ("Фильм", "Сериал"):
        return False, "Выберите тип контента."

    def optional_int(value, low, high):
        if not value:
            return None

        try:
            return max(low, min(high, int(value)))
        except ValueError:
            return None

    year = optional_int(form.get("release_year", ""), 1888, 2100)
    rating = optional_int(form.get("rating", ""), 1, 10)

    seasons = (
        optional_int(form.get("seasons", ""), 1, 100)
        if content_type == "Сериал"
        else None
    )

    status = form.get("status", "Запланировано")

    if status not in ("Запланировано", "Смотрю", "Просмотрено"):
        status = "Запланировано"

    values = (
        title,
        content_type,
        year,
        form.get("genre", "").strip(),
        form.get("director", "").strip(),
        form.get("description", "").strip(),
        rating,
        status,
        seasons
    )

    if title_id is None:
        create_title(values, user_id)
    else:
        update_title(title_id, user_id, values)

    return True, None