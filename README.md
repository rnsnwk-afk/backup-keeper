<a id="top"></a>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/backup-keeper/"><picture><source media="(max-width: 576px) and (prefers-color-scheme: light)" srcset="docs/look/compact-light.svg"><source media="(max-width: 576px)" srcset="docs/look/compact.svg"><source media="(prefers-color-scheme: light)" srcset="docs/look/cover-light.svg"><img src="docs/look/cover.svg" alt="Резервные копии. Папки и базы SQLite" width="100%"></picture></a>
</p>

<p align="center">
  <a href="#start"><img src="docs/look/open.svg" alt="Установка" height="42"></a> &nbsp;
  <a href="#usage"><img src="docs/look/start.svg" alt="Примеры" height="42"></a> &nbsp;
  <a href="#more"><img src="docs/look/all.svg" alt="Другие скрипты" height="42"></a>
</p>

<p align="center">
  <strong>Делает копии папок и баз SQLite, сразу проверяет, что из них можно восстановиться, и сам убирает старые.</strong>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/backup-keeper/actions/workflows/tests.yml"><img src="https://github.com/rnsnwk-afk/backup-keeper/actions/workflows/tests.yml/badge.svg" alt="Тесты"></a>
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&amp;logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-0b668d?logo=sqlite&amp;logoColor=white" alt="SQLite">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="MIT"></a>
</p>

<p align="center">
  <picture><source media="(prefers-color-scheme: light)" srcset="docs/look/flow-light.svg"><img src="docs/look/flow.svg" alt="Выбери папки · Создай архив · Проверь копию" width="100%"></picture>
</p>

<a id="demo"></a>

<p align="center">
  <img width="100%" src="docs/screen.webp" alt="Терминал: копия сделана, проверена и восстановлена">
</p>

## <a><img src="docs/look/star.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Что умеет

- **Проверка каждой копии.** Архив перечитывается, контрольные суммы SHA-256 сверяются. Только потом он получает своё имя.
- **Живая база SQLite** копируется целой, даже если бот или сайт в это время в неё пишет.
- **Чистка старых:** остаются копии за последние дни, недели и месяцы, сколько вы укажете.
- **Восстановление** идёт в новую папку и не затирает рабочие файлы.
- **Сообщение в Telegram**, если копия не удалась.

<a id="start"></a>

## <a><img src="docs/look/terminal.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Установка

<p align="center">
  <picture><source media="(prefers-color-scheme: light)" srcset="docs/look/terminal-light.svg"><img src="docs/look/terminal.svg" alt="Как склонировать репозиторий" width="100%"></picture>
</p>

Нужен Python 3.12 или новее, сторонние библиотеки не требуются.

```bash
git clone https://github.com/rnsnwk-afk/backup-keeper
cd backup-keeper
```

<a id="usage"></a>

## <a><img src="docs/look/keys.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Как пользоваться

Скопируйте `backup.example.toml` в `backup.toml` и впишите свои пути.

```bash
python backup.py run
python backup.py list
python backup.py verify АРХИВ
python backup.py restore АРХИВ НОВАЯ_ПАПКА
```

Каждую ночь в 3:00, строка для `crontab -e`:

```
0 3 * * * cd /путь/backup-keeper && python3 backup.py run
```

### Уведомления в Telegram

Создайте бота у [@BotFather](https://t.me/BotFather), напишите ему любое сообщение и задайте две переменные окружения:

```bash
export BACKUP_TG_TOKEN="токен бота"
export BACKUP_TG_CHAT="ваш id"
```

Токен не хранится в настройках и не попадает в сообщения об ошибках.

Копии на том же диске не спасут, если сломается сам диск. Укажите в `target` другой диск или сетевую папку.

## <a><img src="docs/look/check.svg" width="34" alt="" align="absmiddle"></a>&nbsp; Тесты

```bash
python -m unittest discover -s tests
```

Лицензия MIT.

<p align="center">
  <img src="docs/look/line.svg" alt="" width="100%">
</p>

<details>

<summary><strong>Статистика проекта</strong></summary>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/backup-keeper/commits/main"><img src="https://img.shields.io/github/last-commit/rnsnwk-afk/backup-keeper?style=flat&amp;color=368de4" alt="Последний коммит"></a>
  <a href="https://github.com/rnsnwk-afk/backup-keeper/stargazers"><img src="https://img.shields.io/github/stars/rnsnwk-afk/backup-keeper?style=flat&amp;color=368de4" alt="Звёзды"></a>
  <a href="https://github.com/rnsnwk-afk/backup-keeper/forks"><img src="https://img.shields.io/github/forks/rnsnwk-afk/backup-keeper?style=flat&amp;color=368de4" alt="Форки"></a>
  <a href="https://github.com/rnsnwk-afk/backup-keeper/issues"><img src="https://img.shields.io/github/issues/rnsnwk-afk/backup-keeper?style=flat&amp;color=368de4" alt="Открытые задачи"></a>
  <a href="https://github.com/rnsnwk-afk/backup-keeper/"><img src="https://img.shields.io/github/repo-size/rnsnwk-afk/backup-keeper?style=flat&amp;color=368de4" alt="Размер репозитория"></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/backup-keeper/graphs/contributors"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/chart-light.svg"><img src="docs/showcase/chart.svg" alt="Языки и коммиты проекта" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/backup-keeper/commits/main/"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/events-light.svg"><img src="docs/showcase/events.svg" alt="Коммиты за 30 дней" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/backup-keeper/commits/main/"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/grid-light.svg"><img src="docs/showcase/grid.svg" alt="Календарь коммитов" width="100%"></picture></a>
</p>

<p align="center">
  <sub>Графики на 23.12.2026 · <a href="docs/showcase/">Галерея оформления</a></sub>
</p>

</details>

<a id="more"></a>

<h3 align="center">Другие скрипты</h3>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/bank-report"><img src="docs/look/tile-bank-report.svg" alt="Отчёт по выписке" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/table-cleaner"><img src="docs/look/tile-table-cleaner.svg" alt="Чистые таблицы" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/photo-batch"><img src="docs/look/tile-photo-batch.svg" alt="Фото пачкой" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/invoice-maker"><img src="docs/look/tile-invoice-maker.svg" alt="Счета и акты" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/site-checker"><img src="docs/look/tile-site-checker.svg" alt="Проверка сайта" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/price-watch"><img src="docs/look/tile-price-watch.svg" alt="Слежение за ценами" width="114"></a>
  <a href="https://github.com/rnsnwk-afk/file-tidy"><img src="docs/look/tile-file-tidy.svg" alt="Порядок в папке" width="114"></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/backup-keeper/">Страница проекта</a> &nbsp;·&nbsp; <a href="https://rnsnwk-afk.github.io/rnsnwk-afk/?category=scripts#catalog">Скрипты</a> &nbsp;·&nbsp; <a href="https://github.com/rnsnwk-afk/backup-keeper/discussions">Обсуждения</a> &nbsp;·&nbsp; <a href="https://github.com/rnsnwk-afk/backup-keeper/releases/tag/showcase-2026.12">Скачать оформление</a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk">Все проекты</a> · <a href="https://github.com/rnsnwk-afk/backup-keeper/issues">Сообщить об ошибке</a> · <a href="LICENSE">MIT</a>
</p>

<p align="center">
  <a href="#top"><picture><source media="(prefers-color-scheme: light)" srcset="docs/look/footer-light.svg"><img src="docs/look/footer.svg" alt="Наверх" width="100%"></picture></a>
</p>
