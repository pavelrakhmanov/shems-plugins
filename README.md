# shems-plugins

Личный marketplace плагинов для Claude Code / Cowork.

## Установка пользователям

В Claude Code / Cowork:

```
/plugin marketplace add digital-kusto/shems-plugins
/plugin install firecrawl-scraper@shems-plugins
```

(после публикации на GitHub под именем `digital-kusto/shems-plugins` —
поменяй на свой логин/имя репозитория).

Обновить marketplace и плагины:

```
/plugin marketplace update shems-plugins
```

## Плагины в маркетплейсе

| Плагин | Назначение | Версия |
|---|---|---|
| `firecrawl-scraper` | Скрапинг через Firecrawl API v2 (scrape/crawl/map/extract) | 0.1.0 |

## Структура репозитория

```
shems-plugins/
├── .claude-plugin/
│   └── marketplace.json          # каталог плагинов
├── plugins/
│   └── firecrawl-scraper/        # отдельный плагин
│       ├── .claude-plugin/
│       │   └── plugin.json       # манифест плагина
│       └── skills/
│           └── firecrawl-scraper/
│               ├── SKILL.md
│               ├── scripts/...
│               └── config/...
└── README.md
```

## Как опубликовать на GitHub

```bash
cd shems-plugins
git init
git add .
git commit -m "Initial commit: firecrawl-scraper plugin"
git branch -M main

# Создай пустой публичный репозиторий на github.com (без README/license — мы их уже добавили)
# Имя репозитория должно совпадать с тем, что ты укажешь в /plugin marketplace add

git remote add origin https://github.com/<твой-логин>/shems-plugins.git
git push -u origin main
```

После push маркетплейс доступен по адресу `https://github.com/<твой-логин>/shems-plugins`.

## Локальная проверка перед публикацией

В Claude Code (если установлен):

```bash
claude plugin validate ./shems-plugins
claude plugin marketplace add ./shems-plugins
claude plugin install firecrawl-scraper@shems-plugins
```

Или внутри сессии Claude Code:

```
/plugin marketplace add ./shems-plugins
/plugin install firecrawl-scraper@shems-plugins
```

## Как добавить новый плагин

1. Создай папку `plugins/новый-плагин/` со структурой:
   ```
   plugins/новый-плагин/
   ├── .claude-plugin/plugin.json
   └── skills/ (или commands/, agents/, hooks/, mcpServers/...)
   ```
2. Добавь запись в `.claude-plugin/marketplace.json`:
   ```json
   {
     "name": "новый-плагин",
     "source": "./новый-плагин",
     "description": "...",
     "version": "0.1.0",
     "author": {"name": "Shems"}
   }
   ```
3. Подними версию маркетплейса в коммите, и `git push`.

## Версионирование

- В `plugin.json` или в записи маркетплейса можно указать `version`. Тогда обновления
  получат только при бампе версии.
- Без `version` каждый коммит = новая версия (по SHA). Удобно для активной разработки.

## Лицензия

MIT (или укажи свою).
