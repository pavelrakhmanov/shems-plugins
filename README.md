# shems-plugins

Личный marketplace плагинов для Claude Code / Cowork.

## Установка

В Claude Code или Cowork:

```
/plugin marketplace add pavelrakhmanov/shems-plugins
/plugin install firecrawl-scraper@shems-plugins
```

Обновить маркетплейс и подтянуть новые версии плагинов:

```
/plugin marketplace update shems-plugins
```

### Ручная установка без маркетплейса

Если не хочешь подключать весь каталог — склонируй репо и скопируй
нужный скилл в `~/.claude/skills/`:

```bash
git clone https://github.com/pavelrakhmanov/shems-plugins
cp -r shems-plugins/plugins/firecrawl-scraper/skills/firecrawl-scraper ~/.claude/skills/
```

Для конкретного проекта вместо домашней директории — `.claude/skills/`
в корне проекта.

Claude Code подхватит скилл при следующем запуске. Манифест плагина
(`plugin.json`) при этом не используется — ставится только сам скилл.
Обновления — вручную через `git pull` и повторный `cp`.

## Плагины

| Плагин | Назначение | Версия |
|---|---|---|
| `firecrawl-scraper` | Скрапинг через Firecrawl API v2 — scrape, crawl, map, extract | 0.1.0 |

### firecrawl-scraper

Чистый markdown из веб-страниц с JS-рендерингом, обходом блокировок и
LLM-extraction в JSON-схему. Подробности: [SKILL.md](plugins/firecrawl-scraper/skills/firecrawl-scraper/SKILL.md).

Перед использованием положи Firecrawl API-ключ в `config/token.txt`
внутри установленного плагина (или в `FIRECRAWL_API_KEY`). Ключ можно
получить на https://www.firecrawl.dev (есть бесплатный тариф).

## Структура репозитория

```
shems-plugins/
├── .claude-plugin/
│   └── marketplace.json          # каталог плагинов
├── plugins/
│   └── firecrawl-scraper/        # один плагин = одна папка
│       ├── .claude-plugin/plugin.json
│       └── skills/firecrawl-scraper/
│           ├── SKILL.md
│           ├── scripts/firecrawl.py
│           └── config/
└── README.md
```

## Добавить новый плагин

1. Создай папку `plugins/<имя>/` со структурой:

   ```
   plugins/<имя>/
   ├── .claude-plugin/plugin.json
   └── skills/      # или commands/, agents/, hooks/, mcpServers/
   ```

2. Добавь запись в `.claude-plugin/marketplace.json`:

   ```json
   {
     "name": "<имя>",
     "source": "./<имя>",
     "description": "...",
     "version": "0.1.0",
     "author": {"name": "Shems"}
   }
   ```

3. Коммит и push — пользователи получат обновление через
   `/plugin marketplace update shems-plugins`.

## Версионирование

- С `version` в `plugin.json` — обновление приходит только при бампе
  строки. Пиши `0.1.0` → `0.1.1` на каждом релизе.
- Без `version` — каждый коммит считается новой версией (по SHA). Удобно
  при активной разработке.

## Лицензия

[MIT](LICENSE)
