---
name: firecrawl-scraper
description: |
  Скрапинг и краулинг через Firecrawl API v2. Возвращает чистый markdown,
  пригодный для LLM (без HTML-мусора). Использует JS-рендеринг, обходит
  большинство анти-бот защит. Поддерживает 4 режима: scrape (одна страница),
  crawl (обход сайта), map (карта URL), extract (структурированные данные
  по JSON-схеме). Используй когда: WebFetch вернул мало контента или
  JS-страницу; нужен чистый markdown сайта для анализа; нужно извлечь
  структурированные данные с одной или нескольких страниц; нужна карта
  ссылок сайта; нужно обойти раздел сайта целиком. Триггеры: firecrawl,
  скрапинг сайта, скачать страницу как markdown, обойти сайт, карта сайта,
  извлечь данные со страницы по схеме, structured extraction, site crawl.
---

# Firecrawl Web Scraper

Скрапинг через Firecrawl API v2. Лучше WebFetch для JS-страниц и LLM-задач:
возвращает чистый markdown с `onlyMainContent=true` (без навигации, футеров,
рекламы).

## Когда использовать какой режим

- **scrape** — одна страница, нужен текст/markdown. Аналог WebFetch, но
  с рендерингом JS и обходом блокировок.
- **map** — нужен список URL раздела сайта. Самый дешёвый режим, не парсит
  контент. Хорош для инвентаризации.
- **crawl** — нужно скачать N страниц сайта целиком (для аудита, переноса
  контента, агрегатных анализов). Долгая операция, поллинг статуса.
- **extract** — нужны структурированные данные (цены, контакты, характеристики)
  с одной или нескольких страниц по JSON-схеме. LLM сам разберёт страницу.

## CLI

```bash
# Базовый скрапинг → markdown
python scripts/firecrawl.py scrape https://example.com

# С HTML
python scripts/firecrawl.py scrape https://example.com --format html

# Карта сайта (все URL)
python scripts/firecrawl.py map https://example.com

# Карта с поиском по подстроке
python scripts/firecrawl.py map https://example.com --search "blog"

# Обход сайта (до 25 страниц по умолчанию)
python scripts/firecrawl.py crawl https://example.com --limit 50

# Structured extraction
python scripts/firecrawl.py extract https://example.com \
  --prompt "Извлеки название компании, email и телефон" \
  --schema '{"type":"object","properties":{"company":{"type":"string"},"email":{"type":"string"},"phone":{"type":"string"}}}'
```

## Из Python

```python
from scripts.firecrawl import scrape, crawl, map_site, extract

# Scrape
res = scrape('https://example.com', formats=['markdown'])
print(res['data']['markdown'])

# Map
urls = map_site('https://example.com', search='blog')
print(urls['links'])

# Crawl (синхронно ждёт завершения)
res = crawl('https://example.com', limit=20)
for page in res['data']:
    print(page['markdown'])

# Extract
schema = {"type":"object","properties":{"price":{"type":"number"}}}
res = extract(['https://example.com/product'], prompt='Извлеки цену', schema=schema)
print(res['data'])
```

## Настройка токена

Положи Firecrawl API-ключ (формат `fc-...`) в `config/token.txt`:

```bash
echo 'fc-XXXXXXXX' > config/token.txt
```

Или через переменную окружения `FIRECRAWL_API_KEY`.

Получить ключ: https://www.firecrawl.dev (есть бесплатный тариф).

## Результат

- **Успех** (CLI): печатает markdown / JSON в stdout, код выхода 0.
- **Ошибка**: понятное сообщение в stderr, код выхода 1 (нет токена /
  лимит / payment required / таргет недоступен).

## Подсказки

- Для медленных JS-страниц увеличь `--wait` (миллисекунды).
- Crawl на бесплатном тарифе обычно ограничен ~500 кредитов/мес; одна
  страница ≈ 1 кредит, enhanced proxy — до 5.
- Если страница защищена Cloudflare, добавь `--proxy enhanced`.
